"""Write one paper decision into the SQLite ledger. No exchange calls."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import pandas as pd

from hive.config import AI_ROLES, VOTER_OWNERS
from hive.costs import commission_fee
from hive.indicators.library import atr_wilder
from hive.ledger.store import Store
from hive.paper.fills import paper_fill

_CORE_WEIGHT = {"trend": 1.0, "momentum": 1.0, "breakout_volume": 1.0}
_PAPER_KIND = "paper"


def ensure_paper_run(store: Store, *, timeframe: str, venue: str, symbol: str, cash: float) -> int:
    row = store.conn.execute(
        "SELECT id FROM runs WHERE kind=? AND timeframe=? AND venue=? ORDER BY id LIMIT 1",
        (_PAPER_KIND, timeframe, venue),
    ).fetchone()
    if row:
        return int(row["id"])
    return store.insert_run(
        kind=_PAPER_KIND,
        symbol=symbol,
        timeframe=timeframe,
        venue=venue,
        cost_mode="base",
        split="paper",
        params={"paper_only": True, "live_orders": False, "symbols_start": symbol},
        metrics={"cash": cash, "note": "Paper session. No live orders."},
        notes="Continuous paper session. Simulated fills only.",
    )


def read_cash(store: Store, default: float) -> float:
    raw = _control(store, "paper_cash")
    if raw is None:
        write_cash(store, default)
        return float(default)
    return float(raw)


def write_cash(store: Store, cash: float) -> None:
    _set_control(store, "paper_cash", f"{cash:.10f}")


def seen_bar(store: Store, symbol: str) -> str | None:
    return _control(store, f"paper_seen:{symbol}")


def mark_seen(store: Store, symbol: str, signal_ts: str) -> None:
    _set_control(store, f"paper_seen:{symbol}", signal_ts)


def open_position(store: Store, run_id: int, symbol: str) -> dict | None:
    row = store.conn.execute(
        """SELECT * FROM positions
           WHERE run_id=? AND symbol=? AND status='open'
           ORDER BY id DESC LIMIT 1""",
        (run_id, symbol),
    ).fetchone()
    return dict(row) if row else None


def portfolio_equity(store: Store, run_id: int, cash: float, marks: dict[str, float]) -> float:
    total = float(cash)
    rows = store.conn.execute(
        "SELECT symbol, qty FROM positions WHERE run_id=? AND status='open'",
        (run_id,),
    ).fetchall()
    for row in rows:
        price = marks.get(row["symbol"])
        if price:
            total += float(row["qty"]) * float(price)
    return total


def day_halt(store: Store, equity: float, limit: float = 0.03, today: str | None = None) -> bool:
    """Block new entries after a UTC day is down `limit` from its open equity."""
    day = today or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    started = _control(store, "paper_day")
    anchor = _control(store, "paper_day_start")
    if started != day or anchor is None:
        _set_control(store, "paper_day", day)
        _set_control(store, "paper_day_start", f"{equity:.10f}")
        return False
    return equity <= float(anchor) * (1.0 - limit)


def apply_decision(
    store: Store,
    run_id: int,
    decision: dict,
    frame: pd.DataFrame,
    *,
    symbol: str,
    cash: float,
    book: dict | None,
    now: float | None,
    halted: bool,
    killswitch: bool,
) -> float:
    """Record the decision and return the new cash balance."""
    signal_ts = str(decision.get("signal_ts") or pd.Timestamp(frame.index[-1]).isoformat())
    action = decision.get("action")
    if action == "buy" and (killswitch or halted):
        decision = {**decision, "action": "flat", "reason": "killswitch" if killswitch else "daily_loss_halt"}
        action = "flat"
    if action == "sell":
        cash = _sell(store, run_id, symbol, decision, frame, cash, book, now, signal_ts)
    elif action == "buy":
        cash = _buy(store, run_id, symbol, decision, signal_ts, cash)
    elif action == "hold":
        _ratchet(store, run_id, symbol, frame)
    _votes_and_consensus(store, run_id, symbol, signal_ts, decision)
    _indicators(store, run_id, symbol, signal_ts, frame)
    if action in {"flat", "hold"} and decision.get("reason") in {"killswitch", "daily_loss_halt", "stale_book", "spread", "size_zero"}:
        _risk(store, run_id, symbol, signal_ts, str(decision.get("reason")))
    return cash


def record_equity(store: Store, run_id: int, ts: str, equity: float, benchmark: float) -> None:
    with store._lock:
        store.conn.execute(
            "INSERT INTO equity (run_id, ts, equity, benchmark) VALUES (?, ?, ?, ?)",
            (run_id, ts, float(equity), float(benchmark)),
        )
        store.conn.execute(
            "UPDATE runs SET metrics_json=? WHERE id=?",
            (
                json.dumps({"equity": equity, "benchmark": benchmark, "paper_only": True, "ts": ts}),
                run_id,
            ),
        )
        store.conn.commit()


def benchmark_value(store: Store, symbols: list[str], marks: dict[str, float], start_cash: float) -> float:
    ratios = []
    for symbol in symbols:
        price = marks.get(symbol)
        if not price:
            continue
        key = f"paper_anchor:{symbol}"
        anchor = _control(store, key)
        if anchor is None:
            _set_control(store, key, f"{price:.10f}")
            anchor = f"{price:.10f}"
        base = float(anchor)
        if base > 0:
            ratios.append(float(price) / base)
    if not ratios:
        return float(start_cash)
    return float(start_cash) * (sum(ratios) / len(ratios))


def bars_held(frame: pd.DataFrame, position: dict) -> int:
    entry = pd.Timestamp(position["entry_time"])
    if entry.tzinfo is None:
        entry = entry.tz_localize("UTC")
    else:
        entry = entry.tz_convert("UTC")
    return int((frame.index >= entry).sum())


def _buy(store: Store, run_id: int, symbol: str, decision: dict, signal_ts: str, cash: float) -> float:
    qty = float(decision["qty"])
    price = float(decision["price"])
    rate = float(decision.get("commission") or 0.0)
    fee = commission_fee(qty * price, rate)
    cash -= qty * price + fee
    with store._lock:
        store.conn.execute(
            """INSERT INTO orders (run_id, ts, symbol, side, qty, price, fee, slippage, reason, status)
               VALUES (?, ?, ?, 'buy', ?, ?, ?, ?, ?, 'filled')""",
            (run_id, signal_ts, symbol, qty, price, fee, 0.0 if not decision.get("stressed") else 0.0005, decision.get("reason") or "entry"),
        )
        store.conn.execute(
            """INSERT INTO positions (run_id, symbol, qty, entry_price, entry_time, stop, target, status)
               VALUES (?, ?, ?, ?, ?, ?, NULL, 'open')""",
            (run_id, symbol, qty, price, signal_ts, float(decision["stop"])),
        )
        store.conn.commit()
    return cash


def _sell(store, run_id, symbol, decision, frame, cash, book, now, signal_ts: str) -> float:
    position = open_position(store, run_id, symbol)
    if position is None:
        return cash
    mid = float(frame["close"].iloc[-1])
    quote = paper_fill(
        "sell",
        qty=float(position["qty"]),
        mid=mid,
        book=book,
        now=now,
        book_commission=float(decision.get("commission") or 0.0003),
    )
    if not quote["ok"]:
        price = mid * (1.0 - 0.0005)
        rate = 0.001
        reason = "stressed_slippage_no_book"
    else:
        price = float(quote["price"])
        rate = float(quote["commission"] or 0.0)
        reason = str(decision.get("reason") or quote["reason"])
    qty = float(position["qty"])
    fee = commission_fee(qty * price, rate)
    entry = float(position["entry_price"])
    entry_fee = commission_fee(qty * entry, rate)
    pnl = qty * (price - entry) - fee - entry_fee
    cash += qty * price - fee
    with store._lock:
        store.conn.execute(
            """INSERT INTO orders (run_id, ts, symbol, side, qty, price, fee, slippage, reason, status)
               VALUES (?, ?, ?, 'sell', ?, ?, ?, 0, ?, 'filled')""",
            (run_id, signal_ts, symbol, qty, price, fee, reason),
        )
        store.conn.execute(
            """INSERT INTO trades (run_id, symbol, entry_time, exit_time, entry_price, exit_price,
               qty, pnl, return_pct, reason, mae_price, mfe_price, mae_r, mfe_r, bars_held)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL, NULL, NULL, ?)""",
            (
                run_id, symbol, position["entry_time"], signal_ts, entry, price, qty, pnl,
                (pnl / (qty * entry)) if entry else None, reason, bars_held(frame, position),
            ),
        )
        store.conn.execute("UPDATE positions SET status='closed' WHERE id=?", (position["id"],))
        store.conn.commit()
    return cash


def _ratchet(store: Store, run_id: int, symbol: str, frame: pd.DataFrame) -> None:
    position = open_position(store, run_id, symbol)
    if position is None or position.get("stop") is None:
        return
    atr = atr_wilder(frame, 14)
    latest = atr.iloc[-1]
    if latest != latest:
        return
    entry = pd.Timestamp(position["entry_time"])
    if entry.tzinfo is None:
        entry = entry.tz_localize("UTC")
    peak = float(frame.loc[frame.index >= entry, "high"].max())
    tightened = max(float(position["stop"]), peak - 2.0 * float(latest))
    if tightened > float(position["stop"]):
        with store._lock:
            store.conn.execute("UPDATE positions SET stop=? WHERE id=?", (tightened, position["id"]))
            store.conn.commit()


def _votes_and_consensus(store: Store, run_id: int, symbol: str, signal_ts: str, decision: dict) -> None:
    rows = []
    long_weight = 0.0
    total = 0.0
    for item in decision.get("votes") or []:
        voter = item["voter"]
        if voter not in VOTER_OWNERS:
            continue
        is_long = bool(item.get("long"))
        weight = _CORE_WEIGHT.get(voter, 0.0)
        if voter not in _CORE_WEIGHT:
            weight = 0.0
        if weight:
            total += weight
            if is_long:
                long_weight += weight
        strength = item.get("strength", 1.0 if is_long else 0.0)
        try:
            strength = float(strength)
        except (TypeError, ValueError):
            strength = 0.0
        reason = str(item.get("reason") or "paper vote")
        owner = VOTER_OWNERS[voter]
        rows.append(
            (
                run_id, signal_ts, symbol, voter, owner, AI_ROLES[owner],
                "long" if is_long else "flat", weight, strength,
                reason, 1 if weight else 0,
            )
        )
    agreement = (long_weight / total) if total else float(decision.get("agreement") or 0.0)
    direction = "long" if total and agreement >= 0.6 else "flat"
    with store._lock:
        store.conn.executemany(
            """INSERT INTO votes (run_id, ts, symbol, voter, owner, role, direction, weight,
               strength, reason, participates) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            rows,
        )
        store.conn.execute(
            """INSERT INTO consensus (run_id, ts, symbol, direction, agreement, threshold)
               VALUES (?, ?, ?, ?, ?, 0.6)""",
            (run_id, signal_ts, symbol, direction, agreement),
        )
        store.conn.commit()


def _indicators(store: Store, run_id: int, symbol: str, signal_ts: str, frame: pd.DataFrame) -> None:
    from hive.indicators.library import compute_indicators

    values = compute_indicators(frame).iloc[-1]
    rows = []
    for name in ("ema_fast", "ema_slow", "rsi", "roc", "atr", "atr_pct", "adx", "macd_hist"):
        if name not in values.index:
            continue
        number = values[name]
        try:
            number = float(number)
        except (TypeError, ValueError):
            continue
        if number == number:
            rows.append((run_id, signal_ts, symbol, name, number))
    if not rows:
        return
    with store._lock:
        store.conn.executemany(
            "INSERT INTO indicators (run_id, ts, symbol, name, value) VALUES (?, ?, ?, ?, ?)",
            rows,
        )
        store.conn.commit()


def _risk(store: Store, run_id: int, symbol: str, signal_ts: str, kind: str) -> None:
    with store._lock:
        store.conn.execute(
            """INSERT INTO risk_events (run_id, ts, symbol, kind, reason, approved)
               VALUES (?, ?, ?, ?, ?, 0)""",
            (run_id, signal_ts, symbol, kind, kind),
        )
        store.conn.commit()


def _control(store: Store, key: str) -> str | None:
    row = store.conn.execute("SELECT value FROM control WHERE key=?", (key,)).fetchone()
    return None if row is None else str(row["value"])


def _set_control(store: Store, key: str, value: str) -> None:
    with store._lock:
        store.conn.execute(
            "INSERT INTO control(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value),
        )
        store.conn.commit()
