"""Build causal signal columns for the shared engine.

``entry_ok`` on bar t is a function of bars at or before t. The engine fills
that decision at the next bar's open.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from hive.config import StrategyConfig
from hive.indicators.library import compute_indicators


def prepare(frame: pd.DataFrame, cfg: StrategyConfig) -> pd.DataFrame:
    if cfg.profile == "manus_sma":
        return _prepare_manus(frame, cfg)
    if cfg.profile != "mae":
        raise ValueError(f"unknown profile {cfg.profile}")
    if cfg.extra_weights:
        for name in ("kronos", "grok_sentiment"):
            if float(cfg.extra_weights.get(name, 0) or 0) > 0:
                raise ValueError(
                    f"{name} stays at weight 0 until a walk-forward model is validated"
                )
    indicators = compute_indicators(
        frame,
        roc_period=cfg.roc_period,
        rsi_period=cfg.rsi_period,
        atr_period=cfg.atr_period,
        ema_fast=cfg.ema_fast,
        ema_slow=cfg.ema_slow,
        donchian_period=cfg.donchian,
        volume_window=cfg.volume_window,
    )
    out = frame.join(indicators)
    trend = (out["ema_fast"] > out["ema_slow"]) & (out["close"] > out["ema_fast"])
    roc_ok = out["roc"] > 0
    rsi_ok = (out["rsi"] >= 50.0) & (out["rsi"] <= 70.0)
    impulse = (out["close"] - out["close"].shift(1)) > (cfg.impulse_atr * out["atr"])
    volume_ok = out["volume"] >= (cfg.volume_mult * out["volume_sma"])
    vol_ok = (out["atr_pct"] >= cfg.atr_min) & (out["atr_pct"] <= cfg.atr_max)
    breakout = out["close"] > out["donchian_high"].shift(1)
    momentum = roc_ok & rsi_ok & impulse
    breakout_vote = breakout & volume_ok
    votes = {
        "trend": trend.fillna(False),
        "momentum": momentum.fillna(False),
        "breakout_volume": breakout_vote.fillna(False),
        "macd": (out["macd_hist"] > 0).fillna(False),
        "adx_regime": ((out["adx"] >= 25) & (out["plus_di"] > out["minus_di"])).fillna(False),
        "squeeze": ((out["squeeze"].shift(1) == 1) & (out["squeeze"] == 0)).fillna(False),
        "supertrend": (out["supertrend_dir"] > 0).fillna(False),
        "stoch_rsi": ((out["stoch_rsi_k"] > out["stoch_rsi_d"]) & (out["stoch_rsi_k"] < 80)).fillna(False),
        "obv": (out["obv"].diff() > 0).fillna(False),
        "vwap": (out["close"] > out["vwap"]).fillna(False),
    }
    weights = {"trend": 1.0, "momentum": 1.0, "breakout_volume": 1.0}
    if cfg.extra_weights:
        for name, weight in cfg.extra_weights.items():
            if name in votes and float(weight) > 0:
                weights[name] = float(weight)
    numerator = None
    denominator = 0.0
    for name, weight in weights.items():
        denominator += weight
        part = votes[name].astype(float) * weight
        numerator = part if numerator is None else numerator + part
    agreement = numerator / denominator if denominator else numerator * 0.0
    hard = trend & momentum & volume_ok & vol_ok
    entry = hard.fillna(False) & (agreement >= cfg.min_agreement)
    if cfg.entry_start is not None:
        entry = entry & (out.index >= _as_ts(cfg.entry_start, out.index))
    if cfg.entry_end is not None:
        entry = entry & (out.index < _as_ts(cfg.entry_end, out.index))
    roc_exit = (out["roc"] <= 0) & out["roc"].notna()
    trend_exit = (out["close"] < out["ema_fast"]) & out["ema_fast"].notna()
    vol_exit = (out["atr_pct"] > cfg.atr_max) & out["atr_pct"].notna()
    exit_ok = roc_exit | trend_exit | vol_exit
    roc_a = roc_exit.to_numpy()
    trend_a = trend_exit.to_numpy()
    vol_a = vol_exit.to_numpy()
    reasons = []
    for i in range(len(out)):
        bits = []
        if roc_a[i]:
            bits.append("roc")
        if trend_a[i]:
            bits.append("trend")
        if vol_a[i]:
            bits.append("volatility")
        reasons.append("+".join(bits))
    out["entry_ok"] = entry.fillna(False).astype(bool)
    out["exit_ok"] = exit_ok.fillna(False).astype(bool)
    out["exit_reason"] = reasons
    out["agreement"] = agreement.astype(float)
    for name, flag in votes.items():
        out[f"vote_{name}"] = flag.astype(bool)
    out["vote_kronos"] = False
    out["vote_grok_sentiment"] = False
    return out


def _as_ts(value, index: pd.DatetimeIndex) -> pd.Timestamp:
    stamp = pd.Timestamp(value)
    if index.tz is not None and stamp.tzinfo is None:
        return stamp.tz_localize(index.tz)
    if index.tz is not None and stamp.tzinfo is not None:
        return stamp.tz_convert(index.tz)
    if index.tz is None and stamp.tzinfo is not None:
        return stamp.tz_convert("UTC").tz_localize(None)
    return stamp


def _prepare_manus(frame: pd.DataFrame, cfg: StrategyConfig) -> pd.DataFrame:
    """Published QQQ 20/80 rules. Signals stay on the completed bar."""
    out = frame.copy()
    out["fast"] = out["close"].rolling(cfg.sma_fast, min_periods=cfg.sma_fast).mean()
    out["slow"] = out["close"].rolling(cfg.sma_slow).mean()
    previous = out["close"].shift(1)
    true_range = pd.concat(
        [
            out["high"] - out["low"],
            (out["high"] - previous).abs(),
            (out["low"] - previous).abs(),
        ],
        axis=1,
    ).max(axis=1)
    out["atr"] = true_range.rolling(cfg.atr_sma_period).mean()
    out["entry_ok"] = ((out["fast"] > out["slow"]) & (out["close"] > out["high"].shift(1))).fillna(False)
    out["exit_ok"] = ((out["fast"] < out["slow"]) | (out["close"] < out["fast"])).fillna(False)
    out["entry_ok"] = out["entry_ok"].astype(bool)
    out["exit_ok"] = out["exit_ok"].astype(bool)
    out["exit_reason"] = np.where(out["exit_ok"], "signal", "")
    out["agreement"] = np.where(out["entry_ok"], 1.0, 0.0)
    return out
