"""Read-only OHLCV loading, validation, and resampling.

Bars are timestamped in UTC. A resampled bar is labeled at the time it
completes, so a signal on that bar cannot see inside an unfinished bucket.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd

REQUIRED = ("timestamp", "open", "high", "low", "close", "volume")


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_ohlcv(path: str | Path) -> pd.DataFrame:
    source = Path(path)
    frame = pd.read_csv(source)
    frame.columns = [str(column).strip().lower() for column in frame.columns]
    if "timestamp" not in frame.columns:
        for alias in ("time", "date", "datetime"):
            if alias in frame.columns:
                frame = frame.rename(columns={alias: "timestamp"})
                break
    missing = [name for name in REQUIRED if name not in frame.columns]
    if missing:
        raise ValueError(f"{source} is missing columns {missing}")
    raw_rows = len(frame)
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True)
    for name in REQUIRED[1:]:
        frame[name] = pd.to_numeric(frame[name], errors="coerce")
    frame = frame.dropna(subset=list(REQUIRED))
    duplicates = int(frame["timestamp"].duplicated().sum())
    frame = frame.sort_values("timestamp").drop_duplicates("timestamp", keep="last")
    frame = frame.set_index("timestamp")
    _reject_bad_ohlc(frame)
    deltas = frame.index.to_series().diff().dt.total_seconds()
    median = float(deltas.median()) if deltas.notna().any() else None
    gaps = int((deltas > median * 1.5).sum()) if median else 0
    frame.attrs["source"] = str(source)
    frame.attrs["sha256"] = file_sha256(source)
    frame.attrs["quality"] = {
        "rows": int(len(frame)),
        "raw_rows": int(raw_rows),
        "duplicate_timestamps_dropped": duplicates,
        "start": frame.index[0].isoformat() if len(frame) else None,
        "end": frame.index[-1].isoformat() if len(frame) else None,
        "median_spacing_seconds": median,
        "gaps_over_1_5x_median": gaps,
    }
    return frame


def _reject_bad_ohlc(frame: pd.DataFrame) -> None:
    if frame.empty:
        raise ValueError("OHLCV frame is empty")
    prices = frame[["open", "high", "low", "close"]]
    if (prices <= 0).any().any():
        raise ValueError("OHLC prices must be positive")
    if (frame["volume"] < 0).any():
        raise ValueError("volume cannot be negative")
    if (frame["high"] < prices.max(axis=1)).any() or (frame["low"] > prices.min(axis=1)).any():
        bad = frame.index[(frame["high"] < prices.max(axis=1)) | (frame["low"] > prices.min(axis=1))]
        raise ValueError(f"OHLC relationship invalid at {bad[0].isoformat()}")


def resample_ohlcv(frame: pd.DataFrame, timeframe: str) -> pd.DataFrame:
    """Aggregate open-timestamped bars into completed higher-timeframe bars.

    ``label='right'`` and ``closed='left'`` put the 00:00, 01:00, 02:00, and
    03:00 hourly bars into the four-hour bar timestamped 04:00, which is when
    that bar is first knowable.
    """
    rule = {"4h": "4h", "1h": "1h", "1d": "1D"}.get(timeframe.lower())
    if rule is None:
        raise ValueError("resample timeframe must be 1h, 4h, or 1d")
    if timeframe.lower() == "1h":
        return frame.copy()
    aggregated = frame.resample(rule, label="right", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    )
    aggregated = aggregated.dropna(subset=["open", "high", "low", "close"])
    aggregated.attrs["timeframe"] = timeframe
    return aggregated


def bars_per_year(timeframe: str, market: str) -> float:
    """Annualization factor for Sharpe and volatility.

    Crypto trades all week, so a 1h bar uses ``sqrt(24*365)`` and a 4h bar
    uses ``sqrt(6*365)``. The equity hourly files in this repo print 7
    regular-session bars a day, so equity 1h uses ``sqrt(7*252)`` rather than
    the 6.5-hour approximation in the older scripts.
    """
    key = (market, timeframe.lower())
    table = {
        ("crypto", "1h"): 365 * 24,
        ("crypto", "4h"): 365 * 6,
        ("crypto", "1d"): 365,
        ("equity", "1h"): 252 * 7,
        ("equity", "4h"): 252 * 2,
        ("equity", "1d"): 252,
    }
    if key not in table:
        raise ValueError(f"no annualization for {market} {timeframe}")
    return float(table[key])
