"""Known-value tests for the indicator library."""

import numpy as np
import pandas as pd
import pytest

from hive.indicators.library import (
    adx_dmi,
    atr_wilder,
    bollinger,
    chandelier,
    compute_indicators,
    donchian,
    ema,
    keltner,
    macd,
    market_regime,
    on_balance_volume,
    roc,
    rsi_wilder,
    session_vwap,
    sma,
    squeeze,
    stochastic_rsi,
    supertrend,
)


def test_sma_and_ema_known_values():
    series = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
    assert sma(series, 3).tolist()[2:] == pytest.approx([2.0, 3.0, 4.0])
    # period 3, alpha 0.5, seed is the mean of the first three: 2, then 3, then 4
    assert ema(series, 3).tolist() == pytest.approx([np.nan, np.nan, 2.0, 3.0, 4.0], nan_ok=True)


def test_rsi_wilder_known_values():
    close = pd.Series([10.0, 11.0, 12.0, 11.0, 12.0, 13.0])
    values = rsi_wilder(close, 3)
    assert values.iloc[3] == pytest.approx(100.0 - 100.0 / (1.0 + 2.0))
    assert values.iloc[4] == pytest.approx(100.0 - 100.0 / (1.0 + 3.5))
    assert values.iloc[5] == pytest.approx(100.0 - 100.0 / (1.0 + 5.75))


def test_roc_and_obv_known_values():
    assert roc(pd.Series([1.0, 2.0, 3.0, 6.0]), 2).tolist()[2:] == pytest.approx([2.0, 2.0])
    obv = on_balance_volume(pd.Series([1.0, 2.0, 2.0, 1.0]), pd.Series([10.0, 5.0, 5.0, 7.0]))
    assert obv.tolist() == pytest.approx([0.0, 5.0, 5.0, -2.0])


def test_atr_and_directional_indexes():
    frame = pd.DataFrame(
        {
            "open": [4.0, 5.0, 6.0, 5.0, 6.0],
            "high": [5.0, 6.0, 7.0, 6.0, 7.0],
            "low": [2.0, 3.0, 4.0, 3.0, 4.0],
            "close": [4.0, 5.0, 6.0, 5.0, 6.0],
            "volume": [1.0, 1.0, 1.0, 1.0, 1.0],
        }
    )
    assert atr_wilder(frame, 3).iloc[3] == pytest.approx(3.0)
    plus, minus, adx = adx_dmi(frame, 3)
    assert plus.iloc[3] == pytest.approx(100.0 * 2.0 / 9.0)
    assert minus.iloc[3] == pytest.approx(100.0 * 1.0 / 9.0)
    assert plus.iloc[4] == pytest.approx(100.0 * (7.0 / 3.0) / 9.0)
    assert minus.iloc[4] == pytest.approx(100.0 * (2.0 / 3.0) / 9.0)
    # ADX seed is the mean of the first `period` DX values, which this
    # five-bar sample does not yet contain. A longer constant-range series does.
    longer = pd.DataFrame(
        {
            "open": np.arange(40, dtype=float) + 10,
            "high": np.arange(40, dtype=float) + 11,
            "low": np.arange(40, dtype=float) + 9,
            "close": np.arange(40, dtype=float) + 10.4,
            "volume": np.ones(40),
        }
    )
    plus_l, minus_l, adx_l = adx_dmi(longer, 5)
    dx = 100.0 * (plus_l - minus_l).abs() / (plus_l + minus_l)
    finite = dx.dropna()
    assert adx_l.loc[finite.index[4]] == pytest.approx(finite.iloc[:5].mean())
    assert ((adx_l.dropna() >= 0) & (adx_l.dropna() <= 100)).all()


def test_bollinger_population_std_and_macd_wiring():
    close = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
    upper, middle, lower = bollinger(close, 3, 2.0)
    sigma = (2.0 / 3.0) ** 0.5
    assert middle.iloc[2] == pytest.approx(2.0)
    assert upper.iloc[2] == pytest.approx(2.0 + 2.0 * sigma)
    assert lower.iloc[2] == pytest.approx(2.0 - 2.0 * sigma)
    line, _signal, _hist = macd(close, fast=3, slow=5, signal=3)
    assert line.dropna().iloc[-1] == pytest.approx((ema(close, 3) - ema(close, 5)).dropna().iloc[-1])
    longer = pd.Series(np.linspace(10, 20, 40))
    line_l, signal_l, hist_l = macd(longer, 3, 8, 3)
    assert signal_l.dropna().iloc[-1] == pytest.approx(ema(line_l, 3).dropna().iloc[-1])
    assert hist_l.dropna().iloc[-1] == pytest.approx((line_l - signal_l).dropna().iloc[-1])


def test_donchian_vwap_and_supertrend():
    frame = pd.DataFrame(
        {
            "open": [4.0, 5.0, 6.0, 5.0, 6.0],
            "high": [5.0, 6.0, 7.0, 6.0, 7.0],
            "low": [2.0, 3.0, 4.0, 3.0, 4.0],
            "close": [4.0, 5.0, 6.0, 5.0, 6.0],
            "volume": [1.0, 1.0, 1.0, 1.0, 1.0],
        }
    )
    high, low = donchian(frame, 3)
    assert high.iloc[2] == pytest.approx(7.0)
    assert low.iloc[2] == pytest.approx(2.0)
    index = pd.date_range("2024-01-01", periods=3, freq="h", tz="UTC")
    bars = pd.DataFrame(
        {
            "open": [10.0, 20.0, 30.0],
            "high": [10.0, 20.0, 30.0],
            "low": [10.0, 20.0, 30.0],
            "close": [10.0, 20.0, 30.0],
            "volume": [1.0, 1.0, 2.0],
        },
        index=index,
    )
    assert session_vwap(bars).tolist() == pytest.approx([10.0, 15.0, 22.5])
    rising = pd.DataFrame(
        {
            "open": np.arange(30, dtype=float) + 100,
            "high": np.arange(30, dtype=float) + 101,
            "low": np.arange(30, dtype=float) + 99,
            "close": np.arange(30, dtype=float) + 100.5,
            "volume": np.full(30, 10.0),
        }
    )
    line, direction = supertrend(rising, period=3, multiplier=2)
    # Hand check: ATR seed is 2, hl2 at bar 3 is 103, first lower band is 99, close is above hl2.
    assert line.iloc[3] == pytest.approx(99.0)
    assert direction.iloc[3] == 1
    assert line.iloc[-1] == pytest.approx(125.0)
    assert direction.iloc[-1] == 1


def test_stochastic_rsi_chandelier_squeeze_and_regime():
    close = pd.Series(20 + np.sin(np.linspace(0, 12, 48)))
    k, d = stochastic_rsi(close, rsi_period=3, stoch_period=3, k_smooth=1, d_smooth=1)
    strength = rsi_wilder(close, 3)
    lowest = strength.rolling(3, min_periods=3).min()
    highest = strength.rolling(3, min_periods=3).max()
    raw = 100.0 * (strength - lowest) / (highest - lowest)
    assert k.dropna().iloc[-1] == pytest.approx(raw.dropna().iloc[-1])
    assert d.dropna().iloc[-1] == pytest.approx(k.dropna().iloc[-1])
    frame = pd.DataFrame(
        {
            "open": close,
            "high": close + 1,
            "low": close - 1,
            "close": close,
            "volume": np.ones(len(close)),
        }
    )
    long_stop, _short_stop = chandelier(frame, period=5, multiplier=2, atr_period=3)
    atr = atr_wilder(frame, 3)
    expected = frame["high"].rolling(5, min_periods=5).max() - 2 * atr
    assert long_stop.dropna().iloc[-1] == pytest.approx(expected.dropna().iloc[-1])
    upper, _middle, lower = keltner(frame, ema_period=5, atr_period=3, multiplier=1.5)
    bb_u, _bb_m, bb_l = bollinger(close, 5, 2)
    flag = squeeze(bb_u, bb_l, upper, lower)
    manual = (bb_u < upper) & (bb_l > lower)
    both = flag.dropna().index.intersection(manual.dropna().index)
    assert (flag.loc[both] == manual.loc[both].astype(float)).all()
    adx = pd.Series([10.0, 30.0] + [30.0] * 10)
    atr_pct = pd.Series([0.05] * 10 + [0.01, 0.01])
    trend, vol = market_regime(adx, atr_pct, adx_threshold=25, vol_window=10)
    assert trend.iloc[0] == "ranging"
    assert trend.iloc[1] == "trending"
    assert vol.iloc[-1] == "low"


def test_compute_indicators_aligns_to_the_index():
    index = pd.date_range("2024-01-01", periods=30, freq="h", tz="UTC")
    frame = pd.DataFrame(
        {
            "open": np.linspace(10, 12, 30),
            "high": np.linspace(10.2, 12.2, 30),
            "low": np.linspace(9.8, 11.8, 30),
            "close": np.linspace(10.1, 12.1, 30),
            "volume": np.full(30, 100.0),
        },
        index=index,
    )
    out = compute_indicators(frame, ema_fast=5, ema_slow=8, roc_period=4, rsi_period=5, atr_period=5)
    assert out.index.equals(frame.index)
    assert {"ema_fast", "ema_slow", "rsi", "atr", "macd", "adx", "vwap", "obv", "regime_trend"} <= set(out.columns)
