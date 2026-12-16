"""Out-of-sample check for the weight-zero Kronos signal generator.

The generator sees history through the completed bar only. A long label
fills at the next open. Sells and neutrals are flat: Hive does not open
shorts. Costs match the Mae cost model. This book is not the baseline,
and it does not change baseline weights.

A weight proposal is recorded only when the test window beats both the
baseline and buy-and-hold under base and stressed costs, with at least
30 closed trades. ``accepted`` stays 0. The engine weight stays 0.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from hive.config import CRYPTO_SYMBOLS, CostModel, mae_config
from hive.data.ccxt_feed import cache_path, fetch_ohlcv, save_cache
from hive.data.ohlcv import load_ohlcv
from hive.engine.metrics import buy_and_hold, summarize
from hive.engine.sizing import size_position
from hive.engine.walkforward import walk_forward
from hive.indicators.library import atr_wilder
from hive.ledger.store import Store
from hive.signals.kronos_voter import KronosSignalVoter, kronos_model_available
from hive.util import json_ready

MIN_TRADES = 30


def evidence_supports(test_base: dict, test_stressed: dict) -> tuple[bool, str]:
    """Return whether a weight proposal is allowed. This does not apply one."""
    notes = []
    for label, row in (("base", test_base), ("stressed", test_stressed)):
        trades = int(row.get("signal_trades") or 0)
        signal = row.get("signal_total_return")
        baseline = row.get("baseline_total_return")
        hold = row.get("slice_buy_hold_price_return")
        if trades < MIN_TRADES:
            notes.append(f"{label} has {trades} closed trades, under {MIN_TRADES}")
        if signal is None or baseline is None or hold is None:
            notes.append(f"{label} is missing a return")
            continue
        if not (float(signal) > float(baseline) and float(signal) > float(hold)):
            notes.append(
                f"{label} signal {float(signal):.6f} vs baseline {float(baseline):.6f} "
                f"vs buy-and-hold {float(hold):.6f}"
            )
    if notes:
        return False, "; ".join(notes)
    return True, (
        "test window beat the baseline and buy-and-hold under base and stressed costs "
        f"with at least {MIN_TRADES} trades; proposal only, weight stays 0"
    )


def signal_directions(frame: pd.DataFrame, voter: KronosSignalVoter | None = None) -> list[str]:
    """One direction per bar. Bar t uses ``frame.iloc[: t + 1]`` and nothing later."""
    model = voter or KronosSignalVoter()
    directions = []
    for end in range(len(frame)):
        payload = model.predict_bar(frame.iloc[: end + 1])
        asof = pd.Timestamp(payload["asof"])
        if asof != pd.Timestamp(frame.index[end]):
            raise RuntimeError("signal as-of moved off the completed bar")
        directions.append(str(payload["direction"]))
    return directions


def simulate_signal_book(
    frame: pd.DataFrame,
    directions: list[str],
    cfg,
    entry_start=None,
) -> dict:
    """Long/flat research book. The signal on bar t fills at bar t+1 open."""
    if len(directions) != len(frame):
        raise ValueError("directions must align with bars")
    atr = atr_wilder(frame, cfg.atr_period)
    cash = float(cfg.cash)
    qty = 0.0
    entry_price = 0.0
    entry_fee = 0.0
    stop = None
    entry_index = None
    trades: list[dict] = []
    equity_values = [cash]
    equity_index = [frame.index[0]]
    day = None
    day_start = cash
    halted = False
    bars_in_market = 0
    start_ts = pd.Timestamp(entry_start) if entry_start is not None else None
    if start_ts is not None and frame.index.tz is not None and start_ts.tzinfo is None:
        start_ts = start_ts.tz_localize(frame.index.tz)

    def _close(ts, price, reason):
        nonlocal cash, qty, stop, entry_index
        exit_px = price * (1.0 - cfg.slippage)
        fee = qty * exit_px * cfg.commission
        pnl = qty * (exit_px - entry_price) - fee - entry_fee
        cash += qty * exit_px - fee
        trades.append({
            "pnl": pnl,
            "reason": reason,
            "exit_time": pd.Timestamp(ts).isoformat(),
            "qty": qty,
            "entry_price": entry_price,
            "exit_price": price * (1.0 - cfg.slippage),
            "mae_r": None,
            "mfe_r": None,
        })
        qty = 0.0
        stop = None
        entry_index = None

    for i in range(1, len(frame)):
        ts = frame.index[i]
        bar = frame.iloc[i]
        signal_ts = frame.index[i - 1]
        direction = directions[i - 1]
        day_key = pd.Timestamp(ts).strftime("%Y-%m-%d")
        if day != day_key:
            day = day_key
            day_start = cash + (qty * float(bar["open"]) if qty else 0.0)
            halted = False
        if qty:
            bars_in_market += 1
            if float(bar["open"]) <= float(stop):
                _close(ts, float(bar["open"]), "gap_stop")
            elif float(bar["low"]) <= float(stop):
                _close(ts, float(stop), "stop")
            elif direction != "long":
                _close(ts, float(bar["open"]), "flat_signal")
            elif cfg.max_hold is not None and entry_index is not None and (i - entry_index) >= cfg.max_hold:
                _close(ts, float(bar["open"]), "time")
        allowed = start_ts is None or pd.Timestamp(signal_ts) >= start_ts
        if qty == 0.0 and direction == "long" and allowed and not halted:
            signal_atr = float(atr.iloc[i - 1]) if i - 1 < len(atr) else float("nan")
            size, _px, stop_dist = size_position(cash, float(bar["open"]), signal_atr, cfg)
            if size > 0 and stop_dist > 0:
                entry_price = float(bar["open"]) * (1.0 + cfg.slippage)
                entry_fee = size * entry_price * cfg.commission
                cash -= size * entry_price + entry_fee
                qty = size
                stop = entry_price - stop_dist
                entry_index = i
                if cfg.check_stop_on_entry and float(bar["low"]) <= stop:
                    _close(ts, stop if float(bar["open"]) > stop else float(bar["open"]), "stop")
        mark = cash + (qty * float(bar["close"]) if qty else 0.0)
        if cfg.daily_loss_halt is not None and day_start > 0 and mark <= day_start * (1.0 - cfg.daily_loss_halt):
            halted = True
        equity_values.append(mark)
        equity_index.append(ts)
    if qty:
        last = frame.iloc[-1]
        _close(frame.index[-1], float(last["close"]), "end")
        equity_values[-1] = cash
    equity = pd.Series(equity_values, index=pd.DatetimeIndex(equity_index), dtype=float)
    equity = equity[~equity.index.duplicated(keep="last")]
    bh_stats, bh_curve = buy_and_hold(frame, cfg)
    metrics = summarize(
        equity,
        trades,
        bars_in_market=bars_in_market,
        decision_bars=max(len(frame) - 1, 1),
        cash=cfg.cash,
        timeframe=cfg.timeframe,
        market=cfg.market,
        benchmark=bh_stats,
    )
    metrics["benchmark_curve_bars"] = int(len(bh_curve))
    return metrics


def evaluate_symbol(
    frame: pd.DataFrame,
    symbol: str,
    *,
    cost_name: str,
    voter: KronosSignalVoter | None = None,
    directions: list[str] | None = None,
) -> dict:
    cost = CostModel.named(cost_name)
    cfg = mae_config(
        cash=100_000.0,
        commission=cost.commission,
        slippage=cost.slippage,
        cost_name=cost.name,
        symbol=symbol,
        timeframe="1h",
        market="crypto",
        venue="coinbaseexchange",
        whole_units=False,
    )
    report = walk_forward(frame, cfg, rolling=False)
    directions = directions if directions is not None else signal_directions(frame, voter)
    test_start = report["test_start"]
    validation_start = report["train_end"]
    return {
        "symbol": symbol,
        "cost_name": cost_name,
        "bars": int(len(frame)),
        "first": pd.Timestamp(frame.index[0]).isoformat(),
        "last": pd.Timestamp(frame.index[-1]).isoformat(),
        "model_installed": kronos_model_available(),
        "forecast_source": "causal_drift_fallback" if not kronos_model_available() else "kronos_model_if_injected",
        "validation": _window(frame, directions, cfg, validation_start, report["validation"]),
        "test": _window(frame, directions, cfg, test_start, report["test"]),
        "baseline_chosen_stop": report["chosen_stop"],
        "baseline_selection_note": report["selection_note"],
    }


def _window(frame, directions, cfg, entry_start, baseline: dict) -> dict:
    metrics = simulate_signal_book(frame, directions, cfg, entry_start=entry_start)
    start = pd.Timestamp(entry_start)
    if frame.index.tz is not None and start.tzinfo is None:
        start = start.tz_localize(frame.index.tz)
    slice_frame = frame.loc[frame.index >= start]
    if len(slice_frame) >= 2:
        slice_price = float(slice_frame["close"].iloc[-1]) / float(slice_frame["close"].iloc[0]) - 1.0
        slice_net = buy_and_hold(slice_frame, cfg)[0]["buy_hold_net_return"]
    else:
        slice_price = None
        slice_net = None
    return {
        "signal_total_return": metrics.get("total_return"),
        "signal_trades": metrics.get("trades"),
        "signal_max_drawdown": metrics.get("max_drawdown"),
        "signal_sharpe": metrics.get("sharpe"),
        "signal_final_equity": metrics.get("final_equity"),
        "baseline_total_return": baseline.get("total_return"),
        "baseline_trades": baseline.get("trades"),
        "baseline_max_drawdown": baseline.get("max_drawdown"),
        "engine_buy_hold_price_return_includes_warmup": baseline.get("buy_hold_price_return"),
        "slice_buy_hold_price_return": slice_price,
        "slice_buy_hold_net_return": slice_net,
        "entry_start": pd.Timestamp(entry_start).isoformat(),
    }


def run_oos(frames: dict[str, pd.DataFrame], ledger: Path | None = None) -> dict:
    voter = KronosSignalVoter()
    symbols = {}
    for symbol, frame in frames.items():
        directions = signal_directions(frame, voter)
        base = evaluate_symbol(frame, symbol, cost_name="base", voter=voter, directions=directions)
        stressed = evaluate_symbol(frame, symbol, cost_name="stressed", voter=voter, directions=directions)
        symbols[symbol] = {"base": base, "stressed": stressed}
    # The support rule is per symbol, using that symbol's base and stressed test windows.
    proposals = []
    for symbol, row in symbols.items():
        ok, note = evidence_supports(row["base"]["test"], row["stressed"]["test"])
        row["proposal"] = {"supported": ok, "note": note, "weight_applied": 0.0}
        if ok and ledger is not None:
            proposals.append((symbol, note, row))
    if ledger is not None and proposals:
        store = Store(ledger)
        for symbol, note, row in proposals:
            run_id = store.insert_run(
                kind="walkforward",
                symbol=symbol,
                timeframe="1h",
                venue="coinbaseexchange",
                cost_mode="stressed",
                split="test",
                params={"profile": "mae", "kronos_weight": 0.0, "paper_only": True},
                metrics=row["stressed"]["test"],
                notes=note,
            )
            proposal_id = store.propose_weight("kronos", 0.2, run_id, note=note)
            row["proposal"]["proposal_id"] = proposal_id
            row["proposal"]["evidence_run_id"] = run_id
            row["proposal"]["accepted"] = 0
        store.close()
    elif ledger is not None:
        store = Store(ledger)
        store.close()
    supported = any(row["proposal"]["supported"] for row in symbols.values())
    return {
        "paper_only": True,
        "weight": 0.0,
        "weight_changed": False,
        "model_installed": kronos_model_available(),
        "forecast": "causal drift from completed bars only; the Kronos model package was not installed"
        if not kronos_model_available()
        else "kronos model package imported; predictor still has to be injected or the causal fallback is used",
        "proposal_recorded": supported,
        "symbols": symbols,
    }


def load_frames(cache: Path, venue: str, symbols: list[str], *, allow_network: bool) -> dict[str, pd.DataFrame]:
    frames = {}
    for symbol in symbols:
        path = cache_path(cache, venue, symbol, "1h")
        if path.exists():
            frames[symbol] = load_ohlcv(path)
            continue
        if not allow_network:
            raise FileNotFoundError(f"missing cache {path}")
        frame = fetch_ohlcv(venue, symbol, "1h")
        save_cache(frame, path)
        frames[symbol] = frame
    return frames


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kronos signal generator out-of-sample check. Paper only.")
    parser.add_argument("--cache", type=Path, default=Path("data/cache"))
    parser.add_argument("--venue", default="coinbaseexchange")
    parser.add_argument("--symbols", default=",".join(CRYPTO_SYMBOLS))
    parser.add_argument("--out", type=Path, default=Path("results/kronos_signal_oos.json"))
    parser.add_argument("--ledger", type=Path, default=Path("results/kronos_signal_oos.sqlite"))
    parser.add_argument("--no-network", action="store_true")
    args = parser.parse_args(argv)
    symbols = [part.strip() for part in args.symbols.split(",") if part.strip()]
    frames = load_frames(args.cache, args.venue, symbols, allow_network=not args.no_network)
    report = run_oos(frames, ledger=args.ledger)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(json_ready(report), indent=2), encoding="utf-8")
    print(json.dumps(json_ready({
        "out": str(args.out),
        "model_installed": report["model_installed"],
        "proposal_recorded": report["proposal_recorded"],
        "weight": report["weight"],
    }), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
