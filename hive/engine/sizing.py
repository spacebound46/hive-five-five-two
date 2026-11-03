"""Position size from the stop distance.

Slippage is inside the fill price. It is not subtracted a second time.
For the Mae profile the share count is solved so a stop-out, including
that one slippage adjustment and both commissions, spends about the
configured fraction of equity. A gap through the stop can still lose more.
"""

from __future__ import annotations

import math

import numpy as np

from hive.config import StrategyConfig


def size_position(
    cash: float,
    raw_price: float,
    atr: float,
    cfg: StrategyConfig,
    *,
    already_slipped: bool = False,
) -> tuple[float, float, float]:
    """Return ``(qty, fill_price, stop_distance)``. ``qty`` is 0 when no trade fits."""
    if cash <= 0 or not np.isfinite(raw_price) or raw_price <= 0:
        return 0.0, float(raw_price) if np.isfinite(raw_price) else 0.0, 0.0
    if not np.isfinite(atr) or atr <= 0:
        return 0.0, float(raw_price), 0.0
    slip = 0.0 if already_slipped else cfg.slippage
    px = float(raw_price) if already_slipped else float(raw_price) * (1.0 + cfg.slippage)
    stop_dist = cfg.stop_atr * float(atr)
    if stop_dist <= 0 or px <= stop_dist:
        return 0.0, px, stop_dist
    if cfg.profile == "manus_sma":
        by_risk = int((cash * cfg.risk_fraction) / stop_dist)
        by_alloc = int((cash * cfg.max_alloc) / px) if px > 0 else 0
        qty = float(max(0, min(by_risk, by_alloc)))
        return qty, px, stop_dist
    per_unit = stop_dist + slip * (px - stop_dist)
    per_unit += cfg.commission * (px + (px - stop_dist) * (1.0 - slip))
    if per_unit <= 0:
        return 0.0, px, stop_dist
    by_risk = (cash * cfg.risk_fraction) / per_unit
    by_alloc = (cash * cfg.max_alloc) / px
    by_cash = cash / (px * (1.0 + cfg.commission))
    qty = min(by_risk, by_alloc, by_cash)
    if cfg.whole_units:
        qty = float(math.floor(qty + 1e-9))
    if qty < 1e-12:
        qty = 0.0
    return qty, px, stop_dist
