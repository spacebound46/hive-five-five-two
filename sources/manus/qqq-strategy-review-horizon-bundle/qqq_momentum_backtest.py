#!/usr/bin/env python3
"""Backtest a long-only QQQ hourly momentum strategy.

The strategy is intentionally conservative about look-ahead bias:
- indicators use completed bars only;
- orders are submitted at a signal close and filled on the next bar open;
- stops are updated from completed bars and may be hit intrabar on later bars;
- position size risks a fixed fraction of equity at the initial ATR stop;
- no live orders, broker credentials, or exchange APIs are used.

Input CSV columns: timestamp, open, high, low, close, volume.
Use UTC timestamps or document the source timezone. If --csv is omitted,
--ticker/--period use yfinance to download an adjusted hourly series.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
from backtesting import Backtest, Strategy


REQUIRED = {"open", "high", "low", "close", "volume"}


def load_ohlcv(csv_path: Optional[Path], ticker: str, period: str) -> pd.DataFrame:
    if csv_path:
        frame = pd.read_csv(csv_path)
    else:
        try:
            import yfinance as yf
        except ImportError as exc:
            raise SystemExit("Install dependencies with: pip install -r requirements.txt") from exc
        frame = yf.download(ticker, period=period, interval="1h", auto_adjust=True, progress=False)
        if isinstance(frame.columns, pd.MultiIndex):
            frame.columns = frame.columns.get_level_values(0)
        frame = frame.reset_index().rename(columns={"Datetime": "timestamp", "Date": "timestamp"})

    frame.columns = [str(c).strip().lower().replace(" ", "_") for c in frame.columns]
    missing = REQUIRED - set(frame.columns)
    if missing:
        raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")
    if "timestamp" in frame.columns:
        frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True, errors="coerce")
        frame = frame.set_index("timestamp")
    else:
        frame.index = pd.to_datetime(frame.index, utc=True, errors="coerce")
    frame = frame.sort_index()[["open", "high", "low", "close", "volume"]].apply(pd.to_numeric, errors="coerce")
    frame = frame.dropna()
    frame = frame[~frame.index.duplicated(keep="first")]
    if len(frame) < 250:
        raise ValueError("At least 250 hourly bars are required for the EMA200 warm-up.")
    if (frame[["high", "low", "open", "close"]].min(axis=1) < 0).any():
        raise ValueError("Price data contains negative values.")
    if (frame["low"] > frame[["open", "close", "high"]].min(axis=1)).any() or (frame["high"] < frame[["open", "close", "low"]].max(axis=1)).any():
        raise ValueError("Invalid OHLC relationships found.")
    # backtesting.py requires canonical title-case OHLCV names.
    return frame.rename(columns={column: column.title() for column in frame.columns})


def ema(values: np.ndarray, period: int) -> np.ndarray:
    return pd.Series(values).ewm(span=period, adjust=False, min_periods=period).mean().to_numpy()


def atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int) -> np.ndarray:
    previous = np.roll(close, 1)
    previous[0] = np.nan
    true_range = np.maximum(high - low, np.maximum(np.abs(high - previous), np.abs(low - previous)))
    return pd.Series(true_range).ewm(alpha=1 / period, adjust=False, min_periods=period).mean().to_numpy()


def roc(values: np.ndarray, period: int) -> np.ndarray:
    return pd.Series(values).pct_change(periods=period).to_numpy()


def valid(value: float) -> bool:
    return bool(np.isfinite(value))


class QQQHourlyMomentum(Strategy):
    # These are deliberately explicit and easy to audit rather than optimized in code.
    roc_period = 10
    ema_fast = 50
    ema_slow = 200
    atr_period = 14
    move_atr = 0.8
    stop_atr = 2.0
    trail_atr = 2.0
    risk_fraction = 0.005
    max_allocation = 1.0
    max_bars_in_trade = 40
    min_atr_pct = 0.002
    max_atr_pct = 0.05

    def init(self) -> None:
        close = np.asarray(self.data.Close, dtype=float)
        high = np.asarray(self.data.High, dtype=float)
        low = np.asarray(self.data.Low, dtype=float)
        self.ema50 = self.I(ema, close, self.ema_fast, name="EMA50")
        self.ema200 = self.I(ema, close, self.ema_slow, name="EMA200")
        self.atr14 = self.I(atr, high, low, close, self.atr_period, name="ATR14")
        self.roc10 = self.I(roc, close, self.roc_period, name="ROC10")
        self._highest_since_entry = math.nan
        self._entry_bar = -1
        self._entry_atr = math.nan

    def next(self) -> None:
        i = len(self.data.Close) - 1
        close = float(self.data.Close[-1])
        atr_now = float(self.atr14[-1])
        ema50_now = float(self.ema50[-1])
        ema200_now = float(self.ema200[-1])
        roc_now = float(self.roc10[-1])
        previous_close = float(self.data.Close[-2])
        if not all(valid(x) for x in (close, atr_now, ema50_now, ema200_now, roc_now, previous_close)):
            return

        if self.position:
            trade = self.trades[0]
            self._highest_since_entry = max(self._highest_since_entry, float(self.data.High[-1]))
            trail = self._highest_since_entry - self.trail_atr * atr_now
            # Keep the stop from moving lower; the initial stop is based on entry ATR.
            proposed_stop = max(float(trade.sl or -np.inf), trail)
            trade.sl = proposed_stop
            bars_held = i - self._entry_bar
            momentum_reversal = roc_now <= 0 or close < ema50_now
            volatility_exit = atr_now / close > self.max_atr_pct
            time_exit = bars_held >= self.max_bars_in_trade
            if momentum_reversal or volatility_exit or time_exit:
                self.position.close()
            return

        # Signal is evaluated on the completed bar; backtesting.py fills this order
        # at the next bar's open because trade_on_close=False below.
        latest_move = close - previous_close
        trend_ok = close > ema50_now and ema50_now > ema200_now
        momentum_ok = roc_now > 0 and latest_move > self.move_atr * atr_now
        volatility_ok = self.min_atr_pct <= atr_now / close <= self.max_atr_pct
        if not (trend_ok and momentum_ok and volatility_ok):
            return

        initial_stop_distance = self.stop_atr * atr_now
        risk_cash = self.equity * self.risk_fraction
        units_by_risk = math.floor(risk_cash / initial_stop_distance)
        units_by_allocation = math.floor((self.equity * self.max_allocation) / close)
        units = min(units_by_risk, units_by_allocation)
        if units < 1:
            return

        self._highest_since_entry = close
        self._entry_bar = i
        self._entry_atr = atr_now
        self.buy(size=units, sl=close - initial_stop_distance)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="OHLCV CSV; omit to download with yfinance")
    parser.add_argument("--ticker", default="QQQ", help="Ticker used when --csv is omitted")
    parser.add_argument("--period", default="2y", help="yfinance period when --csv is omitted")
    parser.add_argument("--cash", type=float, default=100_000.0)
    parser.add_argument("--commission", type=float, default=0.0003, help="Combined fee + slippage per side; default 3 bps")
    parser.add_argument("--output", type=Path, help="Optional JSON summary path")
    parser.add_argument("--plot", action="store_true", help="Open backtesting.py's interactive plot")
    args = parser.parse_args()

    data = load_ohlcv(args.csv, args.ticker, args.period)
    bt = Backtest(
        data,
        QQQHourlyMomentum,
        cash=args.cash,
        commission=args.commission,
        exclusive_orders=True,
        trade_on_close=False,
        hedging=False,
    )
    stats = bt.run()
    print(stats.to_string())
    print("\nAssumptions: next-bar-open entries; commission parameter combines estimated fees and slippage; no live execution.")
    if args.output:
        summary = {k: (v.item() if hasattr(v, "item") else str(v)) for k, v in stats.items() if not isinstance(v, pd.DataFrame)}
        args.output.write_text(pd.Series(summary).to_json(indent=2), encoding="utf-8")
    if args.plot:
        bt.plot()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
