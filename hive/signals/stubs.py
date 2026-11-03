"""Kronos and Grok are voters with weight zero.

Neither stub reads API keys, downloads a model, or sees bars after the
timestamp it is asked about. Callers pass only history through the
completed signal bar.
"""

from __future__ import annotations

import pandas as pd


class NullKronos:
    """Walk-forward forecaster interface. The default model abstains."""

    name = "kronos"

    def predict_bar(self, history: pd.DataFrame) -> dict:
        if history is None or len(history) == 0:
            raise ValueError("Kronos requires history through the completed bar")
        return {
            "direction": "flat",
            "strength": 0.0,
            "note": "kronos stub; walk-forward only; weight 0 until validated",
            "asof": pd.Timestamp(history.index[-1]).isoformat(),
            "bars": int(len(history)),
        }


class NullGrok:
    """Narrator interface. Commentary is logged and not traded."""

    name = "grok_sentiment"

    def assess(self, history: pd.DataFrame) -> dict:
        if history is None or len(history) == 0:
            raise ValueError("Grok requires history through the completed bar")
        return {
            "direction": "flat",
            "strength": 0.0,
            "note": "grok sentiment stub; logged only; weight 0 until validated",
            "asof": pd.Timestamp(history.index[-1]).isoformat(),
            "bars": int(len(history)),
        }
