"""Command line. Paper and research only; there is no order command."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from hive.config import CRYPTO_SYMBOLS, CostModel, mae_config, manus_config
from hive.data.ohlcv import file_sha256, load_ohlcv, resample_ohlcv
from hive.engine.backtest import run_backtest
from hive.engine.walkforward import walk_forward
from hive.ledger.store import Store
from hive.paper.runner import decide_latest, replay
from hive.util import json_ready


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="hive",
        description="Hive paper-research engine. It does not place live orders or read exchange keys.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    backtest = sub.add_parser("backtest", help="Run the canonical engine on a CSV")
    _add_data_args(backtest)
    backtest.add_argument("--profile", choices=("mae", "manus_sma"), default="mae")
    backtest.add_argument("--ledger", type=Path)

    walk = sub.add_parser("walkforward", help="Train/validation/test plus rolling folds")
    _add_data_args(walk)
    walk.add_argument("--ledger", type=Path)

    paper = sub.add_parser("paper", help="Paper-trade a replay or one public-data step")
    paper.add_argument("--replay", type=Path, help="CSV to replay through the backtest engine")
    paper.add_argument("--symbol", default="BTC/USD")
    paper.add_argument("--symbols", default="", help="Comma-separated symbols for --loop")
    paper.add_argument("--timeframe", default="1h", choices=("1h", "4h"))
    paper.add_argument("--market", default="crypto", choices=("crypto", "equity"))
    paper.add_argument("--venue", default="coinbaseexchange")
    paper.add_argument("--once", action="store_true", help="Fetch the latest closed bars and decide once")
    paper.add_argument("--loop", action="store_true", help="Keep paper-trading each new closed bar")
    paper.add_argument("--buffer", type=float, default=15.0, help="Seconds to wait after a bar closes")
    paper.add_argument("--cache", type=Path, default=Path("data/cache"))
    paper.add_argument("--log-dir", type=Path, default=Path("logs"))
    paper.add_argument("--max-cycles", type=int, default=None, help="Stop after N bars (tests and smoke runs)")
    paper.add_argument("--cash", type=float, default=100_000.0)
    paper.add_argument("--ledger", type=Path, default=Path("data/ledger.sqlite"))
    paper.add_argument("--kill", action="store_true", help="Set the manual killswitch before the step")

    data = sub.add_parser("data", help="Cache public OHLCV")
    data_sub = data.add_subparsers(dest="data_command", required=True)
    pull = data_sub.add_parser("pull", help="Download public candles. No API key is read.")
    pull.add_argument("--venue", default="coinbaseexchange")
    pull.add_argument("--symbols", default=",".join(CRYPTO_SYMBOLS))
    pull.add_argument(
        "--timeframes",
        default="",
        help="Comma-separated bars. Coinbase Exchange defaults to 1h,6h,1d (it has no 4h).",
    )
    pull.add_argument("--cache", type=Path, default=Path("data/cache"))

    serve = sub.add_parser("serve", help="Read-only ledger API")
    serve.add_argument("--ledger", type=Path)
    serve.add_argument("--demo", action="store_true", help="Serve the seeded sample ledger")
    serve.add_argument("--cache", type=Path, default=Path("data/cache"), help="OHLCV cache from hive data pull")
    serve.add_argument("--venue", default="coinbaseexchange", help="Venue folder inside the candle cache")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)

    kill = sub.add_parser("kill", help="Set the manual killswitch on a ledger")
    kill.add_argument("--ledger", type=Path, default=Path("data/ledger.sqlite"))
    unkill = sub.add_parser("unkill", help="Clear the manual killswitch")
    unkill.add_argument("--ledger", type=Path, default=Path("data/ledger.sqlite"))

    phase = sub.add_parser("phase1", help="Write the Phase 1 results JSON")
    phase.add_argument("--out", type=Path, default=Path("results/phase1/summary.json"))
    phase.add_argument("--no-network", action="store_true")

    args = parser.parse_args(argv)
    try:
        if args.command == "backtest":
            return _backtest(args)
        if args.command == "walkforward":
            return _walk(args)
        if args.command == "paper":
            return _paper(args)
        if args.command == "data":
            return _pull(args)
        if args.command == "serve":
            return _serve(args)
        if args.command == "kill":
            Store(args.ledger).set_killswitch(True)
            print(f"killswitch set on {args.ledger}")
            return 0
        if args.command == "unkill":
            Store(args.ledger).set_killswitch(False)
            print(f"killswitch cleared on {args.ledger}")
            return 0
        if args.command == "phase1":
            from hive.phase1 import run_phase1, write_summary

            summary = run_phase1(network=not args.no_network)
            write_summary(summary, args.out)
            print(args.out)
            return 0
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}")
        return 2
    return 2


def _add_data_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--symbol", default="QQQ")
    parser.add_argument("--timeframe", default="1h", choices=("1h", "4h", "1d"))
    parser.add_argument("--market", default="equity", choices=("equity", "crypto"))
    parser.add_argument("--costs", default="base", choices=("base", "stressed", "both"))
    parser.add_argument("--cash", type=float, default=100_000.0)


def _load(args) -> object:
    frame = load_ohlcv(args.csv)
    if args.timeframe != "1h":
        frame = resample_ohlcv(frame, args.timeframe)
    return frame


def _configs(args):
    names = ["base", "stressed"] if args.costs == "both" else [args.costs]
    configs = []
    for name in names:
        cost = CostModel.named(name)
        common = dict(
            cash=args.cash,
            commission=cost.commission,
            slippage=cost.slippage,
            cost_name=cost.name,
            symbol=args.symbol,
            timeframe=args.timeframe,
            market=args.market,
            venue="csv",
        )
        if getattr(args, "profile", "mae") == "manus_sma":
            configs.append(manus_config(**common))
        else:
            configs.append(mae_config(**common))
    return configs


def _attach_kronos(cfg):
    """Log the signal generator. Weight stays 0 inside the engine."""
    if cfg.kronos_model is None and cfg.profile != "manus_sma":
        from hive.signals.kronos_voter import KronosSignalVoter

        cfg.kronos_model = KronosSignalVoter()
    return cfg


def _backtest(args) -> int:
    frame = _load(args)
    digest = file_sha256(args.csv)
    store = Store(args.ledger) if args.ledger else None
    reports = []
    for cfg in _configs(args):
        cfg.record_votes = store is not None
        if store is not None:
            _attach_kronos(cfg)
        result = run_backtest(frame, cfg)
        if store is not None:
            store.save_backtest(result, kind="backtest", split="full", data_sha256=digest)
        reports.append(result.metrics)
    print(json.dumps(json_ready(reports if len(reports) > 1 else reports[0]), indent=2))
    return 0


def _walk(args) -> int:
    frame = _load(args)
    cfg = _configs(args)[0]
    report = walk_forward(frame, cfg)
    if args.ledger:
        store = Store(args.ledger)
        store.insert_run(
            kind="walkforward",
            symbol=cfg.symbol,
            timeframe=cfg.timeframe,
            venue="csv",
            cost_mode=cfg.cost_name,
            split="walkforward_oos",
            params=cfg.to_public_dict(),
            metrics=report,
            data_sha256=file_sha256(args.csv),
        )
    print(json.dumps(json_ready(report), indent=2))
    return 0


def _paper(args) -> int:
    if args.loop:
        if args.kill:
            Store(args.ledger).set_killswitch(True)
        from hive.paper.loop import run_paper_loop

        symbols = [part.strip() for part in (args.symbols or args.symbol).split(",") if part.strip()]
        return run_paper_loop(
            ledger=args.ledger,
            symbols=symbols,
            timeframe=args.timeframe,
            venue=args.venue,
            cache=args.cache,
            log_dir=args.log_dir,
            cash=args.cash,
            buffer=args.buffer,
            max_cycles=args.max_cycles,
        )
    store = Store(args.ledger)
    if args.kill:
        store.set_killswitch(True)
    if args.replay:
        frame = load_ohlcv(args.replay)
        if args.timeframe != "1h":
            frame = resample_ohlcv(frame, args.timeframe)
        cost = CostModel.named("base")
        cfg = mae_config(
            cash=args.cash,
            commission=cost.commission,
            slippage=cost.slippage,
            symbol=args.symbol,
            timeframe=args.timeframe,
            market=args.market,
            record_votes=True,
            killswitch=store.killswitch(),
        )
        _attach_kronos(cfg)
        result = replay(frame, cfg)
        store.save_backtest(
            result,
            kind="paper_replay",
            split="full",
            notes="Paper replay. Simulated fills, no exchange order.",
            data_sha256=file_sha256(args.replay),
        )
        print(json.dumps(json_ready(result.metrics), indent=2))
        return 0
    if not args.once:
        raise ValueError("pass --replay CSV or --once")
    from hive.data.ccxt_feed import fetch_ohlcv, fetch_order_book

    frame = fetch_ohlcv(args.venue, args.symbol, args.timeframe)
    book = None
    book_error = None
    try:
        book = fetch_order_book(args.venue, args.symbol)
    except Exception as exc:  # public book is optional; stressed slippage is the fallback
        book_error = str(exc)
        book = None
    cfg = mae_config(
        cash=args.cash,
        symbol=args.symbol,
        timeframe=args.timeframe,
        market="crypto",
        venue=args.venue,
        killswitch=store.killswitch(),
        whole_units=False,
    )
    decision = decide_latest(frame, cfg, args.cash, book)
    decision["book_error"] = book_error
    decision["bars"] = int(len(frame))
    print(json.dumps(json_ready(decision), indent=2))
    return 0


def _pull(args) -> int:
    from hive.data.ccxt_feed import default_timeframes, pull_candles

    symbols = [part.strip() for part in args.symbols.split(",") if part.strip()]
    if args.timeframes.strip():
        timeframes = [part.strip() for part in args.timeframes.split(",") if part.strip()]
    else:
        timeframes = list(default_timeframes(args.venue))
    report = pull_candles(args.venue, symbols, timeframes, args.cache)
    print(json.dumps(json_ready(report), indent=2))
    if not report["written"]:
        print("error: no candles were saved", flush=True)
        return 2
    for item in report["errors"]:
        print(f"warning: {item.get('symbol') or args.venue} {item.get('timeframe')}: {item.get('error')}", flush=True)
    return 0


def _serve(args) -> int:
    import uvicorn

    from hive.api.app import create_app

    demo = args.demo or args.ledger is None
    if not demo:
        print(
            f"Hive paper ledger {args.ledger} (read-only). "
            f"Candles from {args.cache}/{args.venue}. No live orders."
        )
    app = create_app(
        None if demo else str(args.ledger),
        demo=demo,
        cache=str(args.cache),
        venue=args.venue,
    )
    uvicorn.run(app, host=args.host, port=args.port)
    return 0
