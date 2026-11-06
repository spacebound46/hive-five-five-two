"""Public OHLCV from US-legal venues. No credentials, no private endpoints."""

from __future__ import annotations

import time
from pathlib import Path

import pandas as pd

from hive.config import CRYPTO_SYMBOLS, US_VENUES

_TIMEFRAME_MS = {
    "1m": 60_000,
    "5m": 300_000,
    "15m": 900_000,
    "1h": 3_600_000,
    "4h": 14_400_000,
    "6h": 21_600_000,
    "1d": 86_400_000,
}

# Native public candles. Coinbase Exchange has no 4h bar; 4h research bars
# are resampled from 1h. Asking Coinbase for 4h raises Unsupported granularity.
VENUE_TIMEFRAMES = {
    "coinbaseexchange": frozenset({"1m", "5m", "15m", "1h", "6h", "1d"}),
    "coinbase": frozenset({"1m", "5m", "15m", "1h", "6h", "1d"}),
    "kraken": frozenset({"1m", "5m", "15m", "30m", "1h", "4h", "6h", "1d"}),
}
DEFAULT_PULL_TIMEFRAMES = {
    "coinbaseexchange": ("1h", "6h", "1d"),
    "coinbase": ("1h", "6h", "1d"),
    "kraken": ("1h", "4h", "1d"),
}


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


def default_timeframes(venue: str) -> tuple[str, ...]:
    return DEFAULT_PULL_TIMEFRAMES.get(venue.lower(), ("1h", "1d"))


def filter_timeframes(venue: str, timeframes: list[str]) -> tuple[list[str], list[str]]:
    """Split a request into bars the venue can serve and bars it cannot."""
    allowed = VENUE_TIMEFRAMES.get(venue.lower())
    usable: list[str] = []
    skipped: list[str] = []
    for timeframe in timeframes:
        if timeframe not in _TIMEFRAME_MS:
            skipped.append(timeframe)
        elif allowed is not None and timeframe not in allowed:
            skipped.append(timeframe)
        else:
            usable.append(timeframe)
    return usable, skipped


def pull_candles(
    venue: str,
    symbols: list[str],
    timeframes: list[str],
    cache: str | Path,
    *,
    exchange=None,
    fetch=None,
) -> dict:
    """Download what the venue supports. One bad timeframe does not cancel the rest.

    Returns ``{"written": [...], "errors": [...]}``. ``errors`` includes
    skipped timeframes and per-symbol download failures.
    """
    loader = fetch or fetch_ohlcv
    usable, skipped = filter_timeframes(venue, timeframes)
    written: list[dict] = []
    errors: list[dict] = []
    for timeframe in skipped:
        errors.append(
            {
                "symbol": None,
                "timeframe": timeframe,
                "error": f"{venue} does not offer {timeframe} candles",
            }
        )
    for symbol in symbols:
        for timeframe in usable:
            try:
                frame = loader(venue, symbol, timeframe, exchange=exchange)
                path = save_cache(frame, cache_path(cache, venue, symbol, timeframe))
                written.append(
                    {
                        "path": str(path),
                        "rows": int(len(frame)),
                        "symbol": symbol,
                        "timeframe": timeframe,
                    }
                )
            except Exception as exc:
                errors.append({"symbol": symbol, "timeframe": timeframe, "error": str(exc)})
    return {"written": written, "errors": errors}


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
        raise ValueError(f"timeframe must be one of {', '.join(_TIMEFRAME_MS)}")
    allowed = VENUE_TIMEFRAMES.get(venue.lower())
    if allowed is not None and timeframe not in allowed:
        raise ValueError(
            f"{venue} does not offer {timeframe} candles "
            f"(supported: {', '.join(sorted(allowed))})"
        )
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


def _price_size(level) -> tuple[float, float] | None:
    """Keep price and size. Venues often add a third field, such as an order count."""
    try:
        if len(level) < 2:
            return None
        return float(level[0]), float(level[1])
    except (TypeError, ValueError):
        return None


def fetch_order_book(venue: str, symbol: str, *, limit: int = 50, exchange=None) -> dict:
    """Public order book. Returns bids and asks as ``(price, size)`` lists."""
    if symbol not in CRYPTO_SYMBOLS:
        raise ValueError(f"{symbol} is outside the BTC/ETH/SOL universe")
    client = exchange or public_exchange(venue)
    book = client.fetch_order_book(symbol, limit=limit)
    return {
        "bids": [row for row in (_price_size(level) for level in book.get("bids") or []) if row],
        "asks": [row for row in (_price_size(level) for level in book.get("asks") or []) if row],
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
