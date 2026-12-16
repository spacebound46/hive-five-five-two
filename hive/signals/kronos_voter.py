"""Weight-zero Kronos voter.

The signal generator's consensus is logged. It does not enter the
agreement math, and a buy label is routed to ``execute_buy_trade``, which
writes a log record and places nothing.

History passed to ``predict_bar`` is the completed signal bar and earlier
bars only. When the Kronos package is not installed, the voter uses a
causal drift forecast built from that history, or skips cleanly.
"""

from __future__ import annotations

import math

import pandas as pd

from signal_generator import SignalConfig, SignalGenerator, SignalType, execute_buy_trade

_BUY = {SignalType.STRONG_BUY, SignalType.BUY, SignalType.WEAK_BUY}
_MIN_HISTORY = 30
_MODEL_READY: bool | None = None


def kronos_model_available() -> bool:
    """True only when the optional ``model`` package imports. No download."""
    global _MODEL_READY
    if _MODEL_READY is None:
        try:
            import model  # noqa: F401
        except Exception:
            _MODEL_READY = False
        else:
            _MODEL_READY = True
    return bool(_MODEL_READY)


def paper_signal_config() -> SignalConfig:
    return SignalConfig(
        lookback_period=20,
        forecast_horizon=24,
        min_confidence=0.0,
        momentum_period=10,
        mean_reversion_period=20,
        trend_period_short=10,
        trend_period_long=20,
    )


class KronosSignalVoter:
    """``predict_bar`` matches the NullKronos interface. Weight stays 0."""

    name = "kronos"
    weight = 0.0

    def __init__(self, predictor=None, config: SignalConfig | None = None):
        self.predictor = predictor
        self.generator = SignalGenerator(config or paper_signal_config())

    def predict_bar(self, history: pd.DataFrame) -> dict:
        if history is None or len(history) == 0:
            raise ValueError("Kronos requires history through the completed bar")
        asof = pd.Timestamp(history.index[-1])
        if len(history) < _MIN_HISTORY:
            return _skip(asof, len(history), "insufficient history through the completed bar")
        forecast, source = self._forecast(history)
        if forecast is None or len(forecast) == 0:
            return _skip(asof, len(history), "signal generator skipped; no forecast")
        if forecast.index.min() <= asof:
            raise RuntimeError("Kronos forecast overlaps the completed signal bar")
        batch = self.generator.generate_all_signals(history, forecast, asof)
        consensus = batch.consensus_signal
        if consensus is None:
            raw = "neutral"
            direction = "flat"
            strength = 0.0
            confidence = 0.0
            routed = "not_a_buy"
        else:
            raw = consensus.signal_type.value
            direction = "long" if consensus.signal_type in _BUY else "flat"
            strength = _finite(consensus.strength)
            confidence = _finite(consensus.confidence)
            routed = "not_a_buy"
        if consensus is not None and consensus.signal_type in _BUY:
            route = execute_buy_trade(consensus, source=source, asof=asof.isoformat())
            if route.get("executed") or route.get("live_order") or route.get("routed") != "log_only":
                raise RuntimeError("Kronos buy path must stay log-only")
            routed = "log_only"
        note = (
            "kronos signal generator; stub; weight 0; not a live connection; "
            f"source={source}; consensus={raw}; strength={strength:.4f}; "
            f"confidence={confidence:.4f}; routed={routed}"
        )
        return {
            "direction": direction,
            "strength": strength,
            "confidence": confidence,
            "consensus": raw,
            "source": source,
            "note": note,
            "asof": asof.isoformat(),
            "bars": int(len(history)),
            "weight": 0.0,
        }

    def _forecast(self, history: pd.DataFrame) -> tuple[pd.DataFrame | None, str]:
        if self.predictor is not None:
            try:
                frame = _from_predictor(self.predictor, history, self.generator.config.forecast_horizon)
            except Exception:
                frame = None
            if frame is not None and len(frame):
                return frame, "kronos_model"
        if not kronos_model_available() or self.predictor is None:
            return causal_drift_forecast(history, self.generator.config.forecast_horizon), "causal_drift_fallback"
        return None, "kronos_model_unavailable"


def kronos_vote_record(history: pd.DataFrame, voter: KronosSignalVoter | None = None) -> dict:
    """One ledger vote. Weight is always 0. Failures skip instead of raising."""
    try:
        payload = (voter or KronosSignalVoter()).predict_bar(history)
    except Exception:
        payload = _skip(pd.Timestamp(history.index[-1]), len(history), "signal generator skipped")
    return {
        "voter": "kronos",
        "long": payload.get("direction") == "long",
        "strength": float(payload.get("strength") or 0.0),
        "weight": 0.0,
        "reason": str(payload.get("note") or "stub; weight 0"),
    }


def causal_drift_forecast(history: pd.DataFrame, horizon: int) -> pd.DataFrame:
    """Project the last completed close forward. No bar after ``history`` is read."""
    close = pd.to_numeric(history["close"], errors="coerce")
    last = float(close.iloc[-1]) if len(close) else float("nan")
    if not math.isfinite(last) or last <= 0:
        return pd.DataFrame()
    window = close.iloc[-20:]
    returns = window.pct_change().dropna()
    drift = float(returns.mean()) if len(returns) else 0.0
    if not math.isfinite(drift):
        drift = 0.0
    drift = max(-0.02, min(0.02, drift))
    steps = max(int(horizon), 1)
    path = [last]
    for _ in range(steps):
        path.append(path[-1] * (1.0 + drift))
    future = path[1:]
    index = _future_index(history.index, len(future))
    volume = float(history["volume"].iloc[-1]) if "volume" in history.columns else 0.0
    if not math.isfinite(volume) or volume < 0:
        volume = 0.0
    frame = pd.DataFrame(
        {
            "open": future,
            "high": [price * 1.001 for price in future],
            "low": [price * 0.999 for price in future],
            "close": future,
            "volume": [volume] * len(future),
        },
        index=index,
    )
    frame["amount"] = frame["volume"] * frame["close"]
    return frame


def _from_predictor(predictor, history: pd.DataFrame, horizon: int) -> pd.DataFrame | None:
    """Call an injected predictor with history only. Never downloads a model."""
    future_index = _future_index(history.index, horizon)
    columns = [name for name in ("open", "high", "low", "close", "volume") if name in history.columns]
    frame = history.loc[:, columns]
    if hasattr(predictor, "predict_bar"):
        payload = predictor.predict_bar(frame)
        if isinstance(payload, pd.DataFrame):
            return payload
        return None
    if not hasattr(predictor, "predict"):
        return None
    predicted = predictor.predict(
        df=frame,
        x_timestamp=pd.Series(frame.index, index=frame.index),
        y_timestamp=pd.Series(future_index, index=future_index),
        pred_len=horizon,
    )
    if not isinstance(predicted, pd.DataFrame) or "close" not in predicted.columns:
        return None
    return predicted


def _future_index(index: pd.Index, horizon: int) -> pd.DatetimeIndex:
    last = pd.Timestamp(index[-1])
    if len(index) >= 2:
        step = pd.Timestamp(index[-1]) - pd.Timestamp(index[-2])
    else:
        step = pd.Timedelta(hours=1)
    if step <= pd.Timedelta(0):
        step = pd.Timedelta(hours=1)
    start = last + step
    return pd.date_range(start, periods=horizon, freq=step)


def _skip(asof: pd.Timestamp, bars: int, why: str) -> dict:
    return {
        "direction": "flat",
        "strength": 0.0,
        "confidence": 0.0,
        "consensus": "neutral",
        "source": "skipped",
        "note": f"kronos signal generator; stub; weight 0; not a live connection; {why}",
        "asof": pd.Timestamp(asof).isoformat(),
        "bars": int(bars),
        "weight": 0.0,
    }


def _finite(value) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(number):
        return 0.0
    return number
