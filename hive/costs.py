"""Fill prices. Slippage is applied once, inside the fill price.

The previous repo engines moved the fill by the slippage rate and then
subtracted slippage again as cash. This module does not do that. Commission
is a separate fee on the slipped notional.
"""

from __future__ import annotations


def slipped_price(raw_price: float, side: str, slippage: float) -> float:
    if raw_price <= 0:
        raise ValueError("fill price must be positive")
    if side == "buy":
        return raw_price * (1.0 + slippage)
    if side == "sell":
        return raw_price * (1.0 - slippage)
    raise ValueError("side must be buy or sell")


def commission_fee(notional: float, commission: float) -> float:
    return abs(notional) * commission
