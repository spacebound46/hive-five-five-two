"""Paper fills from a public book, or from stressed slippage when there is no book.

A book fill is the size-weighted price of the walked levels. Stressed
slippage is not added on top of that price.
"""

from __future__ import annotations

import time

from hive.config import STRESSED_COMMISSION, STRESSED_SLIPPAGE


def walk_book(levels: list[tuple[float, float]], qty: float) -> tuple[float, float] | None:
    """Walk best-first levels. Returns ``(filled_qty, vwap)``."""
    if qty <= 0:
        return None
    filled = 0.0
    cost = 0.0
    for level in levels:
        if len(level) < 2:
            continue
        price, size = float(level[0]), float(level[1])
        if price <= 0 or size <= 0:
            continue
        take = min(size, qty - filled)
        if take <= 0:
            break
        cost += take * float(price)
        filled += take
        if filled >= qty - 1e-12:
            break
    if filled <= 0:
        return None
    return filled, cost / filled


def paper_fill(
    side: str,
    qty: float,
    mid: float,
    book: dict | None,
    *,
    now: float | None = None,
    max_spread: float = 0.005,
    max_age_seconds: float = 120.0,
    stressed_slippage: float = STRESSED_SLIPPAGE,
    stressed_commission: float = STRESSED_COMMISSION,
    book_commission: float = 0.0003,
) -> dict:
    """Return a fill quote or a veto. This does not contact an exchange."""
    if side not in {"buy", "sell"}:
        raise ValueError("side must be buy or sell")
    if mid <= 0 or qty <= 0:
        return _veto("bad_price")
    clock = time.time() if now is None else now
    if not book:
        slipped = mid * (1.0 + stressed_slippage) if side == "buy" else mid * (1.0 - stressed_slippage)
        return {
            "ok": True,
            "veto": None,
            "side": side,
            "qty": qty,
            "price": slipped,
            "commission": stressed_commission,
            "stressed": True,
            "reason": "stressed_slippage_no_book",
        }
    age = clock - float(book.get("ts") or 0)
    if age > max_age_seconds:
        return _veto("stale_book")
    bids = list(book.get("bids") or [])
    asks = list(book.get("asks") or [])
    if not bids or not asks:
        return _veto("empty_book")
    best_bid = float(bids[0][0])
    best_ask = float(asks[0][0])
    spread = (best_ask - best_bid) / mid
    if spread > max_spread:
        return _veto("spread")
    levels = asks if side == "buy" else bids
    walked = walk_book(levels, qty)
    if walked is None:
        return _veto("insufficient_depth")
    filled, vwap = walked
    return {
        "ok": True,
        "veto": None,
        "side": side,
        "qty": filled,
        "price": vwap,
        "commission": book_commission,
        "stressed": False,
        "reason": "book_depth",
        "best_bid": best_bid,
        "best_ask": best_ask,
    }


def _veto(reason: str) -> dict:
    return {
        "ok": False,
        "veto": reason,
        "side": None,
        "qty": 0.0,
        "price": None,
        "commission": None,
        "stressed": False,
        "reason": reason,
    }
