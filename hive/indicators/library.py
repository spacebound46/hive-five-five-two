"""Indicator library.

Formulas follow the repo indicator module and Manus's ATR/ROC definitions,
with the standard SMA-seeded EMA (the seed is the first window's mean) and
Wilder smoothing for RSI, ATR, and ADX. Bollinger standard deviation is
the population statistic (ddof=0). Nothing here is centered or shifted
forward.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

OHLC = ("open", "high", "low", "close", "volume")


def sma(series: pd.Series, period: int) -> pd.Series:
    if period < 1:
        raise ValueError("period must be positive")
    return series.rolling(period, min_periods=period).mean()


def ema(series: pd.Series, period: int) -> pd.Series:
    """SMA-seeded exponential moving average. Leading values are NaN."""
    if period < 1:
        raise ValueError("period must be positive")
    values = series.to_numpy(dtype=float)
    out = np.full(len(values), np.nan)
    if len(values) < period:
        return pd.Series(out, index=series.index, name=series.name)
    alpha = 2.0 / (period + 1.0)
    seed_at = None
    prev = np.nan
    for i in range(period - 1, len(values)):
        window = values[i - period + 1 : i + 1]
        if np.isfinite(window).all():
            seed_at = i
            prev = float(window.mean())
            out[i] = prev
            break
    if seed_at is None:
        return pd.Series(out, index=series.index, name=series.name)
    for i in range(seed_at + 1, len(values)):
        if not np.isfinite(values[i]) or not np.isfinite(prev):
            prev = np.nan
            continue
        prev = alpha * float(values[i]) + (1.0 - alpha) * prev
        out[i] = prev
    return pd.Series(out, index=series.index, name=series.name)


def roc(close: pd.Series, period: int = 10) -> pd.Series:
    previous = close.shift(period)
    return close / previous - 1.0


def true_range(df: pd.DataFrame, first: str = "range") -> pd.Series:
    high = df["high"]
    low = df["low"]
    prev_close = df["close"].shift(1)
    tr = pd.concat(
        [high - low, (high - prev_close).abs(), (low - prev_close).abs()],
        axis=1,
    ).max(axis=1)
    if len(tr):
        if first == "nan":
            tr.iloc[0] = np.nan
        elif first == "range":
            tr.iloc[0] = float(high.iloc[0] - low.iloc[0])
        else:
            raise ValueError("first must be 'range' or 'nan'")
    return tr


def atr_wilder(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Wilder ATR. The seed at index ``period`` is the mean of TR[1:period+1]."""
    tr = true_range(df, first="range").to_numpy(dtype=float)
    out = np.full(len(tr), np.nan)
    if len(tr) <= period:
        return pd.Series(out, index=df.index)
    seed = float(np.mean(tr[1 : period + 1]))
    out[period] = seed
    prev = seed
    for i in range(period + 1, len(tr)):
        prev = (prev * (period - 1) + tr[i]) / period
        out[i] = prev
    return pd.Series(out, index=df.index)


def atr_sma(df: pd.DataFrame, period: int = 20) -> pd.Series:
    """SMA of true range, including the first bar's high-low.

    That matches ``Series.rolling().mean()`` on the true-range column in
    Manus's QQQ engine: pandas ``max`` skips a missing previous close, so
    the first true range is just high-low.
    """
    tr = true_range(df, first="range")
    return tr.rolling(period, min_periods=period).mean()


def rsi_wilder(close: pd.Series, period: int = 14) -> pd.Series:
    values = close.to_numpy(dtype=float)
    out = np.full(len(values), np.nan)
    if len(values) <= period:
        return pd.Series(out, index=close.index)
    deltas = np.diff(values)
    gains = np.clip(deltas, 0, None)
    losses = np.clip(-deltas, 0, None)
    avg_gain = float(np.mean(gains[:period]))
    avg_loss = float(np.mean(losses[:period]))
    out[period] = _rsi_value(avg_gain, avg_loss)
    for i in range(period, len(deltas)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
        out[i + 1] = _rsi_value(avg_gain, avg_loss)
    return pd.Series(out, index=close.index)


def _rsi_value(avg_gain: float, avg_loss: float) -> float:
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100.0 - (100.0 / (1.0 + rs))


def macd(
    close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9
) -> tuple[pd.Series, pd.Series, pd.Series]:
    line = ema(close, fast) - ema(close, slow)
    signal_line = ema(line, signal)
    hist = line - signal_line
    return line, signal_line, hist


def stochastic(
    high: pd.Series, low: pd.Series, close: pd.Series, k_period: int = 14, d_period: int = 3
) -> tuple[pd.Series, pd.Series]:
    lowest = low.rolling(k_period, min_periods=k_period).min()
    highest = high.rolling(k_period, min_periods=k_period).max()
    span = (highest - lowest).replace(0, np.nan)
    percent_k = 100.0 * (close - lowest) / span
    percent_d = percent_k.rolling(d_period, min_periods=d_period).mean()
    return percent_k, percent_d


def stochastic_rsi(
    close: pd.Series,
    rsi_period: int = 14,
    stoch_period: int = 14,
    k_smooth: int = 3,
    d_smooth: int = 3,
) -> tuple[pd.Series, pd.Series]:
    strength = rsi_wilder(close, rsi_period)
    lowest = strength.rolling(stoch_period, min_periods=stoch_period).min()
    highest = strength.rolling(stoch_period, min_periods=stoch_period).max()
    span = (highest - lowest).replace(0, np.nan)
    raw = 100.0 * (strength - lowest) / span
    percent_k = raw.rolling(k_smooth, min_periods=k_smooth).mean() if k_smooth > 1 else raw
    percent_d = percent_k.rolling(d_smooth, min_periods=d_smooth).mean() if d_smooth > 1 else percent_k
    return percent_k, percent_d


def bollinger(
    close: pd.Series, period: int = 20, std_dev: float = 2.0
) -> tuple[pd.Series, pd.Series, pd.Series]:
    middle = sma(close, period)
    sigma = close.rolling(period, min_periods=period).std(ddof=0)
    upper = middle + std_dev * sigma
    lower = middle - std_dev * sigma
    return upper, middle, lower


def keltner(
    df: pd.DataFrame, ema_period: int = 20, atr_period: int = 14, multiplier: float = 1.5
) -> tuple[pd.Series, pd.Series, pd.Series]:
    middle = ema(df["close"], ema_period)
    width = atr_wilder(df, atr_period)
    return middle + multiplier * width, middle, middle - multiplier * width


def squeeze(bb_upper: pd.Series, bb_lower: pd.Series, kc_upper: pd.Series, kc_lower: pd.Series) -> pd.Series:
    """True when the Bollinger envelope sits inside the Keltner envelope."""
    flag = (bb_upper < kc_upper) & (bb_lower > kc_lower)
    return flag.astype("boolean").astype(float).where(bb_upper.notna() & kc_upper.notna())


def donchian(df: pd.DataFrame, period: int = 20) -> tuple[pd.Series, pd.Series]:
    """Channel of the last ``period`` bars, including the current bar.

    Breakout voters have to shift this by one bar. Comparing the close with
    a channel that includes the current high can never break out.
    """
    upper = df["high"].rolling(period, min_periods=period).max()
    lower = df["low"].rolling(period, min_periods=period).min()
    return upper, lower


def on_balance_volume(close: pd.Series, volume: pd.Series) -> pd.Series:
    direction = np.sign(close.diff()).fillna(0.0)
    signed = direction * volume
    if len(signed):
        signed.iloc[0] = 0.0
    return signed.cumsum()


def session_vwap(df: pd.DataFrame) -> pd.Series:
    """Volume-weighted typical price, reset on each UTC session date."""
    typical = (df["high"] + df["low"] + df["close"]) / 3.0
    pv = typical * df["volume"]
    sessions = pd.Series(df.index.floor("D"), index=df.index)
    cumulative_pv = pv.groupby(sessions).cumsum()
    cumulative_volume = df["volume"].groupby(sessions).cumsum().replace(0, np.nan)
    return cumulative_pv / cumulative_volume


def anchored_vwap(df: pd.DataFrame, anchor) -> pd.Series:
    """VWAP accumulated from ``anchor`` forward. Earlier bars are NaN."""
    anchor_ts = pd.Timestamp(anchor)
    if anchor_ts.tzinfo is None and df.index.tz is not None:
        anchor_ts = anchor_ts.tz_localize(df.index.tz)
    elif anchor_ts.tzinfo is not None and df.index.tz is None:
        anchor_ts = anchor_ts.tz_convert("UTC").tz_localize(None)
    typical = (df["high"] + df["low"] + df["close"]) / 3.0
    active = df.index >= anchor_ts
    pv = (typical * df["volume"]).where(active, 0.0)
    volume = df["volume"].where(active, 0.0)
    out = pv.cumsum() / volume.cumsum().replace(0, np.nan)
    return out.where(active)


def adx_dmi(df: pd.DataFrame, period: int = 14) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Wilder +DI, -DI, and ADX. ADX is seeded with the mean of the first ``period`` DX values."""
    high = df["high"].to_numpy(dtype=float)
    low = df["low"].to_numpy(dtype=float)
    close = df["close"].to_numpy(dtype=float)
    n = len(df)
    plus_dm = np.zeros(n)
    minus_dm = np.zeros(n)
    tr = np.zeros(n)
    tr[0] = high[0] - low[0] if n else 0.0
    for i in range(1, n):
        up = high[i] - high[i - 1]
        down = low[i - 1] - low[i]
        plus_dm[i] = up if up > down and up > 0 else 0.0
        minus_dm[i] = down if down > up and down > 0 else 0.0
        tr[i] = max(high[i] - low[i], abs(high[i] - close[i - 1]), abs(low[i] - close[i - 1]))
    plus_s = _wilder_seed(plus_dm, period)
    minus_s = _wilder_seed(minus_dm, period)
    tr_s = _wilder_seed(tr, period)
    plus_di = np.full(n, np.nan)
    minus_di = np.full(n, np.nan)
    dx = np.full(n, np.nan)
    for i in range(n):
        if not np.isfinite(tr_s[i]) or tr_s[i] == 0:
            continue
        plus_di[i] = 100.0 * plus_s[i] / tr_s[i]
        minus_di[i] = 100.0 * minus_s[i] / tr_s[i]
        denom = plus_di[i] + minus_di[i]
        dx[i] = 0.0 if denom == 0 else 100.0 * abs(plus_di[i] - minus_di[i]) / denom
    adx = _adx_from_dx(dx, period)
    index = df.index
    return (
        pd.Series(plus_di, index=index),
        pd.Series(minus_di, index=index),
        pd.Series(adx, index=index),
    )


def _wilder_seed(values: np.ndarray, period: int) -> np.ndarray:
    """Seed at ``period`` with the sum of values[1:period+1], then Wilder-smooth."""
    out = np.full(len(values), np.nan)
    if len(values) <= period:
        return out
    total = float(np.sum(values[1 : period + 1]))
    out[period] = total
    prev = total
    for i in range(period + 1, len(values)):
        prev = prev - (prev / period) + values[i]
        out[i] = prev
    return out


def _adx_from_dx(dx: np.ndarray, period: int) -> np.ndarray:
    out = np.full(len(dx), np.nan)
    finite = np.flatnonzero(np.isfinite(dx))
    if len(finite) < period:
        return out
    first = finite[:period]
    seed_at = int(first[-1])
    prev = float(np.mean(dx[first]))
    out[seed_at] = prev
    started = False
    for i in range(seed_at + 1, len(dx)):
        if not np.isfinite(dx[i]):
            continue
        if not started:
            started = True
        prev = (prev * (period - 1) + dx[i]) / period
        out[i] = prev
    return out


def supertrend(df: pd.DataFrame, period: int = 10, multiplier: float = 3.0) -> tuple[pd.Series, pd.Series]:
    """ATR supertrend. Direction is +1 for an up trend and -1 for a down trend."""
    atr = atr_wilder(df, period).to_numpy(dtype=float)
    high = df["high"].to_numpy(dtype=float)
    low = df["low"].to_numpy(dtype=float)
    close = df["close"].to_numpy(dtype=float)
    hl2 = (high + low) / 2.0
    basic_upper = hl2 + multiplier * atr
    basic_lower = hl2 - multiplier * atr
    n = len(df)
    final_upper = np.full(n, np.nan)
    final_lower = np.full(n, np.nan)
    line = np.full(n, np.nan)
    direction = np.full(n, np.nan)
    for i in range(n):
        if not np.isfinite(basic_upper[i]) or not np.isfinite(basic_lower[i]):
            continue
        if i == 0 or not np.isfinite(final_upper[i - 1]):
            final_upper[i] = basic_upper[i]
            final_lower[i] = basic_lower[i]
            direction[i] = 1.0 if close[i] >= hl2[i] else -1.0
        else:
            if basic_upper[i] < final_upper[i - 1] or close[i - 1] > final_upper[i - 1]:
                final_upper[i] = basic_upper[i]
            else:
                final_upper[i] = final_upper[i - 1]
            if basic_lower[i] > final_lower[i - 1] or close[i - 1] < final_lower[i - 1]:
                final_lower[i] = basic_lower[i]
            else:
                final_lower[i] = final_lower[i - 1]
            if direction[i - 1] < 0:
                if close[i] > final_upper[i]:
                    direction[i] = 1.0
                else:
                    direction[i] = -1.0
            else:
                if close[i] < final_lower[i]:
                    direction[i] = -1.0
                else:
                    direction[i] = 1.0
        line[i] = final_lower[i] if direction[i] > 0 else final_upper[i]
    return pd.Series(line, index=df.index), pd.Series(direction, index=df.index)


def chandelier(df: pd.DataFrame, period: int = 22, multiplier: float = 3.0, atr_period: int = 14) -> tuple[pd.Series, pd.Series]:
    """Rolling chandelier bands. The engine's stop uses the since-entry high instead."""
    width = atr_wilder(df, atr_period)
    long_stop = df["high"].rolling(period, min_periods=period).max() - multiplier * width
    short_stop = df["low"].rolling(period, min_periods=period).min() + multiplier * width
    return long_stop, short_stop


def market_regime(
    adx: pd.Series,
    atr_pct: pd.Series,
    adx_threshold: float = 25.0,
    vol_window: int = 100,
) -> tuple[pd.Series, pd.Series]:
    """Classify each bar as trending/ranging and high/low volatility.

    Volatility is high when ATR/close is at or above its trailing median.
    The median window is causal (it is not centered).
    """
    trend = pd.Series(np.where(adx >= adx_threshold, "trending", "ranging"), index=adx.index, dtype=object)
    trend = trend.where(adx.notna(), other=pd.NA)
    minimum = max(10, vol_window // 5)
    median = atr_pct.rolling(vol_window, min_periods=minimum).median()
    vol = pd.Series(np.where(atr_pct >= median, "high", "low"), index=atr_pct.index, dtype=object)
    vol = vol.where(atr_pct.notna() & median.notna(), other=pd.NA)
    return trend, vol


def compute_indicators(
    df: pd.DataFrame,
    *,
    roc_period: int = 10,
    rsi_period: int = 14,
    atr_period: int = 14,
    ema_fast: int = 50,
    ema_slow: int = 200,
    donchian_period: int = 20,
    volume_window: int = 20,
) -> pd.DataFrame:
    """Return indicator columns aligned to ``df.index``. The frame is not mutated."""
    missing = [name for name in OHLC if name not in df.columns]
    if missing:
        raise ValueError(f"OHLCV frame is missing {missing}")
    close = df["close"]
    out = pd.DataFrame(index=df.index)
    out["sma_20"] = sma(close, 20)
    out["sma_50"] = sma(close, 50)
    out["ema_20"] = ema(close, 20)
    out["ema_fast"] = ema(close, ema_fast)
    out["ema_slow"] = ema(close, ema_slow)
    out["ema_50"] = out["ema_fast"] if ema_fast == 50 else ema(close, 50)
    out["ema_200"] = out["ema_slow"] if ema_slow == 200 else ema(close, 200)
    out["rsi"] = rsi_wilder(close, rsi_period)
    out["roc"] = roc(close, roc_period)
    out["atr"] = atr_wilder(df, atr_period)
    out["atr_sma_20"] = atr_sma(df, 20)
    out["atr_pct"] = out["atr"] / close
    macd_line, macd_signal, macd_hist = macd(close)
    out["macd"] = macd_line
    out["macd_signal"] = macd_signal
    out["macd_hist"] = macd_hist
    percent_k, percent_d = stochastic(df["high"], df["low"], close)
    out["stoch_k"] = percent_k
    out["stoch_d"] = percent_d
    stoch_rsi_k, stoch_rsi_d = stochastic_rsi(close)
    out["stoch_rsi_k"] = stoch_rsi_k
    out["stoch_rsi_d"] = stoch_rsi_d
    bb_upper, bb_mid, bb_lower = bollinger(close)
    out["bb_upper"] = bb_upper
    out["bb_mid"] = bb_mid
    out["bb_lower"] = bb_lower
    kc_upper, kc_mid, kc_lower = keltner(df)
    out["kc_upper"] = kc_upper
    out["kc_mid"] = kc_mid
    out["kc_lower"] = kc_lower
    out["squeeze"] = squeeze(bb_upper, bb_lower, kc_upper, kc_lower)
    don_high, don_low = donchian(df, donchian_period)
    out["donchian_high"] = don_high
    out["donchian_low"] = don_low
    st_line, st_dir = supertrend(df)
    out["supertrend"] = st_line
    out["supertrend_dir"] = st_dir
    out["vwap"] = session_vwap(df)
    out["obv"] = on_balance_volume(close, df["volume"])
    ch_long, ch_short = chandelier(df)
    out["chandelier_long"] = ch_long
    out["chandelier_short"] = ch_short
    plus_di, minus_di, adx = adx_dmi(df)
    out["plus_di"] = plus_di
    out["minus_di"] = minus_di
    out["adx"] = adx
    trend, vol = market_regime(adx, out["atr_pct"])
    out["regime_trend"] = trend
    out["regime_vol"] = vol
    out["volume_sma"] = sma(df["volume"], volume_window)
    out["volume_ratio"] = df["volume"] / out["volume_sma"]
    return out
