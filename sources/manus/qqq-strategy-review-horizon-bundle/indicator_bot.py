#!/usr/bin/env python3
"""Explainable OHLCV indicator scanner.

This program is deliberately read-only. It reads a CSV file and writes signal
rows; it contains no exchange SDK, credentials, wallet, or order submission.

Required CSV columns: timestamp,open,high,low,close,volume
Timestamp is preserved as text and should be UTC or explicitly documented.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, List, Optional


@dataclass
class Candle:
    timestamp: str
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass
class Signal:
    timestamp: str
    action: str
    close: float
    ema20: Optional[float]
    ema50: Optional[float]
    ema200: Optional[float]
    rsi14: Optional[float]
    atr14: Optional[float]
    prior_high20: Optional[float]
    volume_ratio: Optional[float]
    stop_reference: Optional[float]
    target_reference: Optional[float]
    reasons: List[str]


def finite(value: float) -> Optional[float]:
    return value if math.isfinite(value) else None


def ema(values: List[float], period: int) -> List[Optional[float]]:
    out: List[Optional[float]] = [None] * len(values)
    if len(values) < period:
        return out
    seed = sum(values[:period]) / period
    out[period - 1] = seed
    alpha = 2.0 / (period + 1.0)
    prior = seed
    for i in range(period, len(values)):
        prior = alpha * values[i] + (1 - alpha) * prior
        out[i] = prior
    return out


def sma(values: List[float], period: int) -> List[Optional[float]]:
    out: List[Optional[float]] = [None] * len(values)
    running = 0.0
    for i, value in enumerate(values):
        running += value
        if i >= period:
            running -= values[i - period]
        if i >= period - 1:
            out[i] = running / period
    return out


def rsi(closes: List[float], period: int = 14) -> List[Optional[float]]:
    out: List[Optional[float]] = [None] * len(closes)
    if len(closes) <= period:
        return out
    gains = [max(closes[i] - closes[i - 1], 0.0) for i in range(1, len(closes))]
    losses = [max(closes[i - 1] - closes[i], 0.0) for i in range(1, len(closes))]
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    out[period] = 100.0 if avg_loss == 0 else 100 - (100 / (1 + avg_gain / avg_loss))
    for i in range(period + 1, len(closes)):
        avg_gain = ((avg_gain * (period - 1)) + gains[i - 1]) / period
        avg_loss = ((avg_loss * (period - 1)) + losses[i - 1]) / period
        out[i] = 100.0 if avg_loss == 0 else 100 - (100 / (1 + avg_gain / avg_loss))
    return out


def atr(candles: List[Candle], period: int = 14) -> List[Optional[float]]:
    out: List[Optional[float]] = [None] * len(candles)
    if len(candles) <= period:
        return out
    true_ranges: List[float] = []
    for i, candle in enumerate(candles):
        if i == 0:
            true_ranges.append(candle.high - candle.low)
        else:
            previous_close = candles[i - 1].close
            true_ranges.append(max(candle.high - candle.low, abs(candle.high - previous_close), abs(candle.low - previous_close)))
    value = sum(true_ranges[1: period + 1]) / period
    out[period] = value
    for i in range(period + 1, len(candles)):
        value = ((value * (period - 1)) + true_ranges[i]) / period
        out[i] = value
    return out


def rolling_prior_high(candles: List[Candle], period: int) -> List[Optional[float]]:
    out: List[Optional[float]] = [None] * len(candles)
    for i in range(period, len(candles)):
        out[i] = max(c.high for c in candles[i - period:i])
    return out


def load_candles(path: Path) -> List[Candle]:
    required = {"timestamp", "open", "high", "low", "close", "volume"}
    candles: List[Candle] = []
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            raise ValueError(f"CSV must contain columns: {', '.join(sorted(required))}")
        for line_no, row in enumerate(reader, start=2):
            try:
                candle = Candle(
                    timestamp=str(row["timestamp"]),
                    open=float(row["open"]),
                    high=float(row["high"]),
                    low=float(row["low"]),
                    close=float(row["close"]),
                    volume=float(row["volume"]),
                )
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Invalid numeric value at CSV line {line_no}: {exc}") from exc
            if not (candle.low <= candle.open <= candle.high and candle.low <= candle.close <= candle.high):
                raise ValueError(f"OHLC relationship invalid at CSV line {line_no}")
            if candle.volume < 0:
                raise ValueError(f"Negative volume at CSV line {line_no}")
            candles.append(candle)
    if len(candles) < 220:
        raise ValueError("At least 220 candles are required for EMA200 warm-up and signal evaluation")
    return candles


def generate_signals(candles: List[Candle], stop_atr: float = 2.0, target_atr: float = 3.0) -> Iterable[Signal]:
    closes = [c.close for c in candles]
    volumes = [c.volume for c in candles]
    ema20, ema50, ema200 = ema(closes, 20), ema(closes, 50), ema(closes, 200)
    rsi14, atr14 = rsi(closes, 14), atr(candles, 14)
    prior_high20, volume_sma20 = rolling_prior_high(candles, 20), sma(volumes, 20)

    for i, candle in enumerate(candles):
        fields = [ema20[i], ema50[i], ema200[i], rsi14[i], atr14[i], prior_high20[i], volume_sma20[i]]
        if any(value is None for value in fields):
            continue
        assert ema20[i] is not None and ema50[i] is not None and ema200[i] is not None
        assert rsi14[i] is not None and atr14[i] is not None and prior_high20[i] is not None and volume_sma20[i] is not None
        volume_ratio = candle.volume / volume_sma20[i] if volume_sma20[i] else None
        reasons: List[str] = []
        buy_conditions = [
            ema50[i] > ema200[i],
            candle.close > ema20[i],
            50.0 <= rsi14[i] <= 70.0,
            candle.close > prior_high20[i],
            volume_ratio is not None and volume_ratio >= 1.2,
        ]
        if all(buy_conditions):
            action = "BUY_CANDIDATE"
            reasons = ["EMA50 above EMA200", "close above EMA20", "RSI14 in 50-70", "close above prior 20-candle high", "volume at least 1.2x SMA20"]
        elif candle.close < ema20[i] or rsi14[i] < 45.0:
            action = "EXIT_CANDIDATE"
            if candle.close < ema20[i]:
                reasons.append("close below EMA20")
            if rsi14[i] < 45.0:
                reasons.append("RSI14 below 45")
        else:
            action = "HOLD_NO_ACTION"
            reasons = ["entry and exit conditions not met"]
        yield Signal(
            timestamp=candle.timestamp,
            action=action,
            close=candle.close,
            ema20=finite(ema20[i]), ema50=finite(ema50[i]), ema200=finite(ema200[i]),
            rsi14=finite(rsi14[i]), atr14=finite(atr14[i]), prior_high20=finite(prior_high20[i]),
            volume_ratio=finite(volume_ratio) if volume_ratio is not None else None,
            stop_reference=finite(candle.close - stop_atr * atr14[i]),
            target_reference=finite(candle.close + target_atr * atr14[i]),
            reasons=reasons,
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only crypto indicator scanner")
    parser.add_argument("csv", type=Path, help="OHLCV CSV path")
    parser.add_argument("--output", type=Path, help="Optional JSONL output path; stdout otherwise")
    parser.add_argument("--stop-atr", type=float, default=2.0)
    parser.add_argument("--target-atr", type=float, default=3.0)
    args = parser.parse_args()
    try:
        signals = [asdict(signal) for signal in generate_signals(load_candles(args.csv), args.stop_atr, args.target_atr)]
        lines = "\n".join(json.dumps(signal, separators=(",", ":")) for signal in signals) + ("\n" if signals else "")
        if args.output:
            args.output.write_text(lines, encoding="utf-8")
        else:
            sys.stdout.write(lines)
        return 0
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
