"""Paper decisions share sizing and signal code with the backtest.

``replay`` is the backtest. ``decide_latest`` is one live-style step: the
last closed bar is the signal, and the fill comes from the public book or
from stressed slippage. Nothing in this module places an order.
"""

from __future__ import annotations

from dataclasses import replace

import pandas as pd

from hive.config import StrategyConfig
from hive.engine.backtest import BacktestResult, run_backtest
from hive.engine.sizing import size_position
from hive.paper.fills import paper_fill
from hive.signals.kronos_voter import kronos_vote_record
from hive.signals.prepare import prepare


def replay(frame: pd.DataFrame, cfg: StrategyConfig) -> BacktestResult:
    """Historical paper replay. Same engine as ``hive backtest``."""
    return run_backtest(frame, cfg)


def decide_latest(
    frame: pd.DataFrame,
    cfg: StrategyConfig,
    cash: float,
    book: dict | None = None,
    *,
    now: float | None = None,
    position: dict | None = None,
) -> dict:
    """Decide from the last completed bar only.

    The caller has to drop a still-forming candle before calling this.
    """
    if len(frame) < 3:
        raise ValueError("need at least 3 closed bars")
    prepared = prepare(frame, cfg)
    signal = prepared.iloc[-1]
    signal_ts = pd.Timestamp(prepared.index[-1]).isoformat()
    votes = _latest_vote_summary(prepared)
    votes = [row for row in votes if row.get("voter") != "kronos"]
    votes.append(kronos_vote_record(frame))
    if position:
        exit_now, exit_reason = _exit_live(signal, position, book)
        if exit_now:
            return {
                "action": "sell",
                "reason": exit_reason,
                "signal_ts": signal_ts,
                "votes": votes,
                "agreement": float(signal["agreement"]) if "agreement" in prepared.columns else None,
                "paper_only": True,
            }
        return {
            "action": "hold",
            "reason": "position_open",
            "signal_ts": signal_ts,
            "stop": position.get("stop"),
            "votes": votes,
            "paper_only": True,
        }
    if cfg.killswitch:
        return _no("killswitch", signal_ts, votes)
    if not bool(signal["entry_ok"]):
        return _no("no_entry", signal_ts, votes)
    atr = float(signal["atr"])
    mid = float(signal["close"])
    quote = paper_fill(
        "buy",
        qty=max(cash / mid, 1e-9),
        mid=mid,
        book=book,
        now=now,
        book_commission=cfg.commission,
    )
    if not quote["ok"]:
        return _no(quote["veto"], signal_ts, votes)
    sizing_cfg = cfg
    if quote["stressed"]:
        sizing_cfg = replace(cfg, commission=quote["commission"], slippage=0.0)
    qty, px, stop_dist = size_position(
        cash, quote["price"], atr, sizing_cfg, already_slipped=True
    )
    if qty <= 0:
        return _no("size_zero", signal_ts, votes)
    qty = min(qty, quote["qty"])
    stop = px - stop_dist
    best_bid = quote.get("best_bid")
    if best_bid is not None and best_bid <= stop:
        return _no("stop_crossed", signal_ts, votes)
    return {
        "action": "buy",
        "reason": quote["reason"],
        "signal_ts": signal_ts,
        "qty": qty,
        "price": px,
        "stop": stop,
        "stop_distance": stop_dist,
        "commission": quote["commission"],
        "stressed": quote["stressed"],
        "votes": votes,
        "agreement": float(signal["agreement"]) if "agreement" in prepared.columns else None,
        "paper_only": True,
        "live_order": False,
    }


def _exit_live(signal, position: dict, book: dict | None) -> tuple[bool, str]:
    if bool(signal["exit_ok"]):
        return True, str(signal["exit_reason"] or "signal")
    bid = None
    if book and book.get("bids"):
        bid = float(book["bids"][0][0])
    elif signal.get("close") is not None:
        bid = float(signal["close"])
    stop = position.get("stop")
    if bid is not None and stop is not None and bid <= float(stop):
        return True, "stop"
    return False, ""


def _no(reason: str, signal_ts: str, votes: list[dict]) -> dict:
    return {
        "action": "flat",
        "reason": reason,
        "signal_ts": signal_ts,
        "votes": votes,
        "paper_only": True,
        "live_order": False,
    }


def _latest_vote_summary(prepared: pd.DataFrame) -> list[dict]:
    row = prepared.iloc[-1]
    summary = []
    for column, voter in (
        ("vote_trend", "trend"),
        ("vote_momentum", "momentum"),
        ("vote_breakout_volume", "breakout_volume"),
        ("vote_kronos", "kronos"),
        ("vote_grok_sentiment", "grok_sentiment"),
    ):
        if column not in prepared.columns:
            continue
        summary.append({"voter": voter, "long": bool(row[column])})
    return summary
