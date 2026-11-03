"""Read-only candles for the dashboard.

Demo mode synthesizes a fixed book. Ledger mode reads the CSV cache written
by ``hive data pull`` and does not call the network.
"""

from __future__ import annotations

import math
import random
from pathlib import Path

import pandas as pd

from hive.config import CRYPTO_SYMBOLS
from hive.data.ccxt_feed import cache_path
from hive.data.ohlcv import load_ohlcv
from hive.indicators.library import chandelier, compute_indicators
from hive.ledger.store import Store

TIMEFRAMES = ("1h", "4h", "1d")
_STEP = {"1h": pd.Timedelta(hours=1), "4h": pd.Timedelta(hours=4), "1d": pd.Timedelta(days=1)}
_DEMO_BARS = {"1h": 420, "4h": 240, "1d": 180}
_DEMO_END = pd.Timestamp("2026-10-04T00:00:00+00:00")
_OVERLAYS = (
    "ema_50",
    "ema_200",
    "atr_stop",
    "vwap",
    "bb_upper",
    "bb_mid",
    "bb_lower",
    "kc_upper",
    "kc_mid",
    "kc_lower",
    "supertrend",
    "supertrend_dir",
    "rsi",
    "macd",
    "macd_signal",
    "macd_hist",
    "adx",
)

_DEMO = {
    "BTC/USD": {"seed": 11, "start": 61240.0, "vol": 0.0075},
    "ETH/USD": {"seed": 22, "start": 3240.0, "vol": 0.010},
    "SOL/USD": {"seed": 33, "start": 148.5, "vol": 0.016},
}


class CandleError(ValueError):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def stamp(value) -> str:
    parsed = pd.Timestamp(value)
    if parsed.tzinfo is None:
        parsed = parsed.tz_localize("UTC")
    else:
        parsed = parsed.tz_convert("UTC")
    return parsed.strftime("%Y-%m-%dT%H:%M:%S+00:00")


def demo_ohlcv(symbol: str, timeframe: str) -> pd.DataFrame:
    if symbol not in _DEMO:
        raise CandleError(f"demo candles are only seeded for {', '.join(CRYPTO_SYMBOLS)}", 404)
    if timeframe not in TIMEFRAMES:
        raise CandleError("timeframe must be 1h, 4h, or 1d")
    spec = _DEMO[symbol]
    count = _DEMO_BARS[timeframe]
    step = _STEP[timeframe]
    index = pd.date_range(end=_DEMO_END, periods=count, freq=step, tz="UTC")
    rng = random.Random(spec["seed"] + count)
    price = float(spec["start"])
    rows = []
    for i in range(count):
        phase = i / max(count - 1, 1)
        drift = 0.0008 if phase < 0.45 else (-0.0011 if phase < 0.7 else 0.0005)
        shock = (rng.random() - 0.5) * spec["vol"] * 2
        close = max(0.5, price * (1 + drift + shock))
        open_ = price
        wick = abs(rng.random() - 0.3) * spec["vol"] * close
        high = max(open_, close) + wick
        low = max(0.05, min(open_, close) - wick * 0.85)
        volume = 80 + rng.random() * (4000 if symbol != "BTC/USD" else 40)
        rows.append((open_, high, low, close, volume))
        price = close
    frame = pd.DataFrame(rows, columns=["open", "high", "low", "close", "volume"], index=index)
    frame.index.name = "timestamp"
    return frame


def cached_ohlcv(cache: Path, venue: str, symbol: str, timeframe: str) -> pd.DataFrame:
    if timeframe not in TIMEFRAMES:
        raise CandleError("timeframe must be 1h, 4h, or 1d")
    path = cache_path(cache, venue, symbol, timeframe)
    if not path.is_file():
        raise CandleError(
            f"no cached candles for {symbol} {timeframe} at {path}. Run hive data pull first.",
            404,
        )
    frame = load_ohlcv(path)
    frame.attrs["timeframe"] = timeframe
    return frame


def candle_payload(
    frame: pd.DataFrame,
    *,
    store: Store,
    run_id: int | None,
    symbol: str,
    timeframe: str,
    source: str,
    venue: str | None,
    limit: int,
) -> dict:
    if limit < 1 or limit > 5000:
        raise CandleError("limit must be between 1 and 5000")
    if frame.empty:
        raise CandleError(f"no candles for {symbol}", 404)
    indicators = compute_indicators(frame)
    long_stop, _short_stop = chandelier(frame, multiplier=2.0)
    indicators = indicators.copy()
    indicators["atr_stop"] = long_stop
    window = frame.iloc[-limit:]
    start = window.index[0]
    end = window.index[-1]
    overlays = {}
    for name in _OVERLAYS:
        series = indicators[name].reindex(window.index) if name in indicators.columns else long_stop.reindex(window.index)
        overlays[name] = _points(series)
    return {
        "run_id": run_id,
        "symbol": symbol,
        "timeframe": timeframe,
        "source": source,
        "venue": venue,
        "paper_only": True,
        "candles": [_bar(ts, row) for ts, row in window.iterrows()],
        "overlays": overlays,
        "markers": _markers(store, run_id, symbol, start, end),
    }


def _bar(ts, row) -> dict:
    return {
        "ts": stamp(ts),
        "open": float(row["open"]),
        "high": float(row["high"]),
        "low": float(row["low"]),
        "close": float(row["close"]),
        "volume": float(row["volume"]),
    }


def _points(series: pd.Series) -> list[dict]:
    rows = []
    for ts, value in series.items():
        try:
            number = float(value)
        except (TypeError, ValueError):
            continue
        if not math.isfinite(number):
            continue
        rows.append({"ts": stamp(ts), "value": number})
    return rows


def _markers(store: Store, run_id: int | None, symbol: str, start, end) -> list[dict]:
    if run_id is None:
        return []
    found: list[dict] = []
    for trade in store.trades(run_id):
        if trade.get("symbol") != symbol:
            continue
        found.append(_marker("entry", trade["entry_time"], trade["entry_price"], "buy", trade.get("id"), None, start, end))
        found.append(_marker("exit", trade["exit_time"], trade["exit_price"], "sell", trade.get("id"), None, start, end))
    for position in store.positions(run_id):
        if position.get("symbol") != symbol:
            continue
        found.append(
            _marker("entry", position["entry_time"], position["entry_price"], "buy", None, position.get("id"), start, end)
        )
    return [row for row in found if row is not None]


def _marker(kind, ts, price, side, trade_id, position_id, start, end):
    if ts is None or price is None:
        return None
    when = pd.Timestamp(ts)
    if when.tzinfo is None:
        when = when.tz_localize("UTC")
    else:
        when = when.tz_convert("UTC")
    if when < pd.Timestamp(start) or when > pd.Timestamp(end):
        return None
    return {
        "ts": stamp(when),
        "kind": kind,
        "price": float(price),
        "side": side,
        "trade_id": trade_id,
        "position_id": position_id,
    }
