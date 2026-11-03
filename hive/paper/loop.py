"""Continuous paper loop. Public candles only. No API keys and no live orders."""

from __future__ import annotations

import logging
import time
from pathlib import Path

import pandas as pd

from hive.config import CRYPTO_SYMBOLS, mae_config
from hive.data.ccxt_feed import cache_path, fetch_ohlcv, fetch_order_book, save_cache
from hive.ledger.store import Store
from hive.paper.journal import (
    apply_decision,
    bars_held,
    benchmark_value,
    day_halt,
    ensure_paper_run,
    mark_seen,
    open_position,
    portfolio_equity,
    read_cash,
    record_equity,
    seen_bar,
    write_cash,
)
from hive.paper.runner import decide_latest

_STEP = {"1h": 3600, "4h": 14400, "1d": 86400}


def seconds_until_bar_close(timeframe: str, now: float, buffer: float = 15.0) -> float:
    """Seconds from ``now`` until the next bar boundary, plus a small buffer."""
    step = _STEP[timeframe]
    nxt = (int(now) // step + 1) * step
    return max(0.0, nxt - now) + float(buffer)


def backoff_seconds(attempt: int) -> float:
    """5s, 10s, 20s, 40s, then 60s. ``attempt`` starts at 1."""
    if attempt < 1:
        attempt = 1
    return float(min(60, 5 * (2 ** (attempt - 1))))


def configure_logging(log_dir: Path) -> logging.Logger:
    log_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("hive.paper.loop")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    file_handler = logging.FileHandler(log_dir / "paper.log", encoding="utf-8")
    file_handler.setFormatter(formatter)
    stream = logging.StreamHandler()
    stream.setFormatter(formatter)
    logger.addHandler(file_handler)
    logger.addHandler(stream)
    logger.propagate = False
    return logger


def run_cycle(
    store: Store,
    *,
    symbols: list[str],
    timeframe: str,
    venue: str,
    cache: Path,
    cash_start: float,
    max_hold: int = 40,
    fetch_candles=fetch_ohlcv,
    fetch_book=fetch_order_book,
    now: float | None = None,
    logger: logging.Logger | None = None,
) -> list[dict]:
    """Refresh the public cache and write one closed bar per symbol."""
    log = logger or logging.getLogger("hive.paper.loop")
    log.info("paper cycle starting; paper only, no live orders, venue=%s", venue)
    run_id = ensure_paper_run(
        store, timeframe=timeframe, venue=venue, symbol=symbols[0], cash=cash_start
    )
    cash = read_cash(store, cash_start)
    frames: dict[str, pd.DataFrame] = {}
    books: dict[str, dict | None] = {}
    for symbol in symbols:
        if symbol not in CRYPTO_SYMBOLS:
            raise ValueError(f"{symbol} is outside BTC/USD, ETH/USD, SOL/USD")
        frame = fetch_candles(venue, symbol, timeframe)
        save_cache(frame, cache_path(cache, venue, symbol, timeframe))
        frames[symbol] = frame
        try:
            books[symbol] = fetch_book(venue, symbol)
        except Exception as exc:
            log.info("no public book for %s (%s); stressed slippage will be used", symbol, exc)
            books[symbol] = None
    marks = {symbol: float(frame["close"].iloc[-1]) for symbol, frame in frames.items()}
    equity = portfolio_equity(store, run_id, cash, marks)
    halted = day_halt(store, equity)
    killed = store.killswitch()
    cfg = mae_config(
        cash=cash,
        symbol=symbols[0],
        timeframe=timeframe,
        market="crypto",
        venue=venue,
        whole_units=False,
        killswitch=killed,
        max_hold=max_hold,
    )
    results = []
    focus = None
    for symbol in symbols:
        frame = frames[symbol]
        signal_ts = pd.Timestamp(frame.index[-1]).isoformat()
        if seen_bar(store, symbol) == signal_ts:
            log.info("%s bar %s already recorded", symbol, signal_ts)
            continue
        position = open_position(store, run_id, symbol)
        if position and bars_held(frame, position) >= max_hold:
            decision = {
                "action": "sell",
                "reason": "time",
                "signal_ts": signal_ts,
                "votes": [],
                "paper_only": True,
                "live_order": False,
                "commission": cfg.commission,
            }
        else:
            decision = decide_latest(
                frame,
                cfg,
                cash,
                books[symbol],
                now=now if now is not None else time.time(),
                position=position,
            )
        decision["symbol"] = symbol
        decision["live_order"] = False
        cash = apply_decision(
            store,
            run_id,
            decision,
            frame,
            symbol=symbol,
            cash=cash,
            book=books[symbol],
            now=now,
            halted=halted,
            killswitch=killed,
        )
        mark_seen(store, symbol, signal_ts)
        write_cash(store, cash)
        if decision.get("action") in {"buy", "sell"}:
            focus = decision
        results.append(decision)
        log.info("%s %s (%s)", symbol, decision.get("action"), decision.get("reason"))
    if results:
        equity = portfolio_equity(store, run_id, cash, marks)
        bench = benchmark_value(store, symbols, marks, cash_start)
        record_equity(store, run_id, results[-1]["signal_ts"], equity, bench)
    if focus:
        log.info("paper fill %s %s", focus.get("symbol"), focus.get("action"))
    return results


def run_paper_loop(
    *,
    ledger: Path,
    symbols: list[str],
    timeframe: str = "1h",
    venue: str = "coinbaseexchange",
    cache: Path = Path("data/cache"),
    log_dir: Path = Path("logs"),
    cash: float = 100_000.0,
    buffer: float = 15.0,
    max_cycles: int | None = None,
    sleep=time.sleep,
    clock=time.time,
    fetch_candles=fetch_ohlcv,
    fetch_book=fetch_order_book,
) -> int:
    logger = configure_logging(Path(log_dir))
    logger.info(
        "Hive paper loop. No API keys. No live orders. symbols=%s timeframe=%s",
        ",".join(symbols),
        timeframe,
    )
    store = Store(ledger)
    failures = 0
    cycles = 0
    try:
        while max_cycles is None or cycles < max_cycles:
            try:
                run_cycle(
                    store,
                    symbols=symbols,
                    timeframe=timeframe,
                    venue=venue,
                    cache=Path(cache),
                    cash_start=cash,
                    fetch_candles=fetch_candles,
                    fetch_book=fetch_book,
                    now=clock(),
                    logger=logger,
                )
                failures = 0
                cycles += 1
                if max_cycles is not None and cycles >= max_cycles:
                    break
                delay = seconds_until_bar_close(timeframe, clock(), buffer)
                logger.info("sleeping %.0f seconds until the next closed bar", delay)
                sleep(delay)
            except KeyboardInterrupt:
                raise
            except Exception as exc:
                failures += 1
                wait = backoff_seconds(failures)
                logger.exception("paper cycle failed (%s). Retrying in %.0f seconds.", exc, wait)
                sleep(wait)
    except KeyboardInterrupt:
        logger.info("paper loop stopped")
        return 0
    finally:
        store.close()
    return 0
