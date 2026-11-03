"""Public OHLCV from US-legal venues. No credentials, no private endpoints."""

from __future__ import annotations

import time
from pathlib import Path

import pandas as pd

from hive.config import CRYPTO_SYMBOLS, US_VENUES

_TIMEFRAME_MS = {"1h": 3_600_000, "4h": 14_400_000, "1d": 86_400_000}


def public_exchange(venue: str):
    """Build a ccxt client that cannot authenticate.

    Keys are not read from the environment and are cleared if a library
    default ever set them. This function does not call private endpoints.
    """
    name = venue.lower().strip()
    if name not in US_VENUES:
        raise ValueError(
            "refusing venue "
            f"{venue!r}; public data is limited to {', '.join(US_VENUES)}"
        )
    import ccxt

    exchange = getattr(ccxt, name)({"enableRateLimit": True})
    exchange.apiKey = ""
    exchange.secret = ""
    exchange.password = ""
    if getattr(exchange, "apiKey", None):
        raise RuntimeError("public exchange client still has an api key")
    return exchange


def cache_path(root: str | Path, venue: str, symbol: str, timeframe: str) -> Path:
    safe = symbol.replace("/", "_")
    return Path(root) / venue.lower() / f"{safe}_{timeframe.lower()}.csv"


def fetch_ohlcv(
    venue: str,
    symbol: str,
    timeframe: str = "1h",
    *,
    since_ms: int | None = None,
    limit: int = 300,
    max_bars: int = 20_000,
    exchange=None,
) -> pd.DataFrame:
    """Page public candles. The in-progress candle is dropped."""
    if symbol not in CRYPTO_SYMBOLS:
        raise ValueError(f"{symbol} is outside the BTC/ETH/SOL universe")
    if timeframe not in _TIMEFRAME_MS:
        raise ValueError("timeframe must be 1h, 4h, or 1d")
    client = exchange or public_exchange(venue)
    if since_ms is None:
        since_ms = int(time.time() * 1000) - 730 * 24 * 60 * 60 * 1000
    rows: list[list] = []
    cursor = int(since_ms)
    while len(rows) < max_bars:
        batch = client.fetch_ohlcv(symbol, timeframe, since=cursor, limit=limit)
        if not batch:
            break
        fresh = [bar for bar in batch if not rows or bar[0] > rows[-1][0]]
        if not fresh:
            break
        rows.extend(fresh)
        cursor = int(fresh[-1][0]) + 1
        if len(batch) < 2 or cursor > int(time.time() * 1000):
            break
    if not rows:
        raise RuntimeError(f"no public candles for {symbol} {timeframe} on {venue}")
    frame = pd.DataFrame(rows[:max_bars], columns=["timestamp", "open", "high", "low", "close", "volume"])
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], unit="ms", utc=True)
    frame = frame.drop_duplicates("timestamp").set_index("timestamp").sort_index()
    duration = pd.Timedelta(milliseconds=_TIMEFRAME_MS[timeframe])
    now = pd.Timestamp.now(tz="UTC")
    if len(frame) and frame.index[-1] + duration > now:
        frame = frame.iloc[:-1]
    if frame.empty:
        raise RuntimeError("only a forming candle was returned")
    frame.attrs["venue"] = venue
    frame.attrs["symbol"] = symbol
    frame.attrs["timeframe"] = timeframe
    return frame


def fetch_order_book(venue: str, symbol: str, *, limit: int = 50, exchange=None) -> dict:
    """Public order book. Returns bids and asks as ``(price, size)`` lists."""
    if symbol not in CRYPTO_SYMBOLS:
        raise ValueError(f"{symbol} is outside the BTC/ETH/SOL universe")
    client = exchange or public_exchange(venue)
    book = client.fetch_order_book(symbol, limit=limit)
    return {
        "bids": [(float(price), float(size)) for price, size in book.get("bids", [])],
        "asks": [(float(price), float(size)) for price, size in book.get("asks", [])],
        "ts": float(book.get("timestamp") or time.time() * 1000) / 1000.0,
        "symbol": symbol,
        "venue": venue,
    }


def save_cache(frame: pd.DataFrame, path: str | Path) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    out = frame.copy()
    if isinstance(out.index, pd.DatetimeIndex):
        out.index.name = "timestamp"
        out = out.reset_index()
    elif "timestamp" not in out.columns:
        out = out.reset_index()
        out = out.rename(columns={out.columns[0]: "timestamp"})
    out["timestamp"] = pd.to_datetime(out["timestamp"], utc=True).map(lambda ts: ts.isoformat())
    out.to_csv(destination, index=False)
    return destination
