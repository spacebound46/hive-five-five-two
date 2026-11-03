"""SQLite ledger for trades, orders, votes, equity, risk events, and runs."""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

from hive.config import VOTER_OWNERS
from hive.engine.backtest import BacktestResult
from hive.util import json_ready

_OOS_SPLITS = {"validation", "test", "walkforward_oos"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    kind TEXT NOT NULL,
    symbol TEXT,
    timeframe TEXT,
    venue TEXT,
    cost_mode TEXT,
    split TEXT,
    params_json TEXT,
    metrics_json TEXT,
    notes TEXT,
    data_sha256 TEXT
);
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL,
    ts TEXT, symbol TEXT, side TEXT, qty REAL, price REAL,
    fee REAL, slippage REAL, reason TEXT, status TEXT
);
CREATE TABLE IF NOT EXISTS trades (
    id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL,
    symbol TEXT, entry_time TEXT, exit_time TEXT,
    entry_price REAL, exit_price REAL, qty REAL, pnl REAL, return_pct REAL,
    reason TEXT, mae_price REAL, mfe_price REAL, mae_r REAL, mfe_r REAL,
    bars_held INTEGER
);
CREATE TABLE IF NOT EXISTS votes (
    id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL,
    ts TEXT, symbol TEXT, voter TEXT, owner TEXT, role TEXT,
    direction TEXT, weight REAL, strength REAL, reason TEXT, participates INTEGER
);
CREATE TABLE IF NOT EXISTS equity (
    id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL,
    ts TEXT, equity REAL, benchmark REAL
);
CREATE TABLE IF NOT EXISTS risk_events (
    id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL,
    ts TEXT, symbol TEXT, kind TEXT, reason TEXT, approved INTEGER
);
CREATE TABLE IF NOT EXISTS consensus (
    id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL,
    ts TEXT, symbol TEXT, direction TEXT, agreement REAL, threshold REAL
);
CREATE TABLE IF NOT EXISTS indicators (
    id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL,
    ts TEXT, symbol TEXT, name TEXT, value REAL
);
CREATE TABLE IF NOT EXISTS positions (
    id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL,
    symbol TEXT, qty REAL, entry_price REAL, entry_time TEXT,
    stop REAL, target REAL, status TEXT
);
CREATE TABLE IF NOT EXISTS control (
    key TEXT PRIMARY KEY,
    value TEXT
);
CREATE TABLE IF NOT EXISTS weight_proposals (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    voter TEXT NOT NULL,
    weight REAL NOT NULL,
    evidence_run_id INTEGER NOT NULL,
    accepted INTEGER NOT NULL DEFAULT 0,
    note TEXT
);
"""


class Store:
    def __init__(self, path: str | Path = ":memory:"):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        with self._lock:
            self.conn.execute("PRAGMA busy_timeout=5000")
            self.conn.execute("PRAGMA journal_mode=WAL")
            self.conn.executescript(SCHEMA)
            self.conn.execute(
                "INSERT INTO control(key, value) VALUES('killswitch', '0') ON CONFLICT(key) DO NOTHING"
            )
            self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def set_killswitch(self, on: bool) -> None:
        with self._lock:
            self.conn.execute(
                "INSERT INTO control(key, value) VALUES('killswitch', ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                ("1" if on else "0",),
            )
            self.conn.commit()

    def killswitch(self) -> bool:
        row = self.conn.execute("SELECT value FROM control WHERE key='killswitch'").fetchone()
        return bool(row and row["value"] == "1")

    def insert_run(self, **fields) -> int:
        payload = {
            "created_at": _now(),
            "kind": fields["kind"],
            "symbol": fields.get("symbol"),
            "timeframe": fields.get("timeframe"),
            "venue": fields.get("venue"),
            "cost_mode": fields.get("cost_mode"),
            "split": fields.get("split"),
            "params_json": json.dumps(json_ready(fields.get("params") or {})),
            "metrics_json": json.dumps(json_ready(fields.get("metrics") or {})),
            "notes": fields.get("notes"),
            "data_sha256": fields.get("data_sha256"),
        }
        with self._lock:
            cursor = self.conn.execute(
                """INSERT INTO runs (created_at, kind, symbol, timeframe, venue, cost_mode,
                   split, params_json, metrics_json, notes, data_sha256)
                   VALUES (:created_at, :kind, :symbol, :timeframe, :venue, :cost_mode,
                   :split, :params_json, :metrics_json, :notes, :data_sha256)""",
                payload,
            )
            self.conn.commit()
            return int(cursor.lastrowid)

    def save_backtest(
        self,
        result: BacktestResult,
        *,
        kind: str,
        split: str,
        notes: str = "",
        data_sha256: str | None = None,
        indicators: dict | None = None,
    ) -> int:
        cfg = result.config
        run_id = self.insert_run(
            kind=kind,
            symbol=cfg.get("symbol"),
            timeframe=cfg.get("timeframe"),
            venue=cfg.get("venue"),
            cost_mode=cfg.get("cost_name"),
            split=split,
            params=cfg,
            metrics=result.metrics,
            notes=notes,
            data_sha256=data_sha256,
        )
        self._insert_children(run_id, result, indicators or {})
        return run_id

    def _insert_children(self, run_id: int, result: BacktestResult, indicators: dict) -> None:
        orders = [
            (
                run_id, row.get("ts"), row.get("symbol"), row.get("side"), row.get("qty"),
                row.get("price"), row.get("fee"), row.get("slippage"), row.get("reason"), row.get("status"),
            )
            for row in result.orders
        ]
        trades = [
            (
                run_id, row.get("symbol"), row.get("entry_time"), row.get("exit_time"),
                row.get("entry_price"), row.get("exit_price"), row.get("qty"), row.get("pnl"),
                row.get("return_pct"), row.get("reason"), row.get("mae_price"), row.get("mfe_price"),
                row.get("mae_r"), row.get("mfe_r"), row.get("bars_held"),
            )
            for row in result.trades
        ]
        votes = result.votes or result.latest_votes
        vote_rows = [
            (
                run_id, row.get("ts"), row.get("symbol"), row.get("voter"), row.get("owner"),
                row.get("role"), row.get("direction"), row.get("weight"), row.get("strength"),
                row.get("reason"), 1 if row.get("participates") else 0,
            )
            for row in votes
        ]
        equity_rows = []
        benchmark = result.benchmark.reindex(result.equity.index)
        for ts, value in result.equity.items():
            bh = benchmark.get(ts) if hasattr(benchmark, "get") else None
            try:
                bh_value = float(benchmark.loc[ts])
            except (KeyError, TypeError, ValueError):
                bh_value = None
            equity_rows.append((run_id, pd_iso(ts), float(value), bh_value))
        risk_rows = [
            (run_id, row.get("ts"), row.get("symbol"), row.get("kind"), row.get("reason"), row.get("approved"))
            for row in result.risk_events
        ]
        indicator_rows = [
            (run_id, indicators.get("ts"), result.config.get("symbol"), name, value)
            for name, value in indicators.items()
            if name != "ts" and _is_number(value)
        ]
        with self._lock:
            self.conn.executemany(
                """INSERT INTO orders (run_id, ts, symbol, side, qty, price, fee, slippage, reason, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                orders,
            )
            self.conn.executemany(
                """INSERT INTO trades (run_id, symbol, entry_time, exit_time, entry_price, exit_price,
                   qty, pnl, return_pct, reason, mae_price, mfe_price, mae_r, mfe_r, bars_held)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                trades,
            )
            self.conn.executemany(
                """INSERT INTO votes (run_id, ts, symbol, voter, owner, role, direction, weight,
                   strength, reason, participates) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                vote_rows,
            )
            self.conn.executemany(
                "INSERT INTO equity (run_id, ts, equity, benchmark) VALUES (?, ?, ?, ?)",
                equity_rows,
            )
            self.conn.executemany(
                """INSERT INTO risk_events (run_id, ts, symbol, kind, reason, approved)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                risk_rows,
            )
            if result.latest_votes:
                long_weight = sum(v["weight"] for v in result.latest_votes if v["direction"] == "long" and v["participates"])
                total = sum(v["weight"] for v in result.latest_votes if v["participates"])
                agreement = (long_weight / total) if total else 0.0
                direction = "long" if total and agreement >= result.config.get("min_agreement", 0.6) else "flat"
                ts = result.latest_votes[0]["ts"]
                self.conn.execute(
                    """INSERT INTO consensus (run_id, ts, symbol, direction, agreement, threshold)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (run_id, ts, result.config.get("symbol"), direction, agreement, result.config.get("min_agreement")),
                )
            if result.open_position:
                pos = result.open_position
                self.conn.execute(
                    """INSERT INTO positions (run_id, symbol, qty, entry_price, entry_time, stop, target, status)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        run_id, pos.get("symbol"), pos.get("qty"), pos.get("entry_price"),
                        pos.get("entry_time"), pos.get("stop"), pos.get("target"), pos.get("status", "open"),
                    ),
                )
            self.conn.executemany(
                "INSERT INTO indicators (run_id, ts, symbol, name, value) VALUES (?, ?, ?, ?, ?)",
                indicator_rows,
            )
            self.conn.commit()

    def propose_weight(self, voter: str, weight: float, evidence_run_id: int, note: str = "") -> int:
        """Record a weight change. The engine does not apply it by itself.

        Kronos, Grok, and the new indicator voters start at weight zero.
        A proposal is stored only when ``evidence_run_id`` is an
        out-of-sample run already in this ledger. ``accepted`` stays 0.
        """
        if voter not in VOTER_OWNERS:
            raise ValueError(f"unknown voter {voter}")
        run = self.get_run(evidence_run_id)
        if run is None:
            raise ValueError("evidence run not found")
        if run["split"] not in _OOS_SPLITS:
            raise ValueError(
                "weight changes require an out-of-sample run "
                "(validation, test, or walkforward_oos) in the registry"
            )
        with self._lock:
            cursor = self.conn.execute(
                """INSERT INTO weight_proposals
                   (created_at, voter, weight, evidence_run_id, accepted, note)
                   VALUES (?, ?, ?, ?, 0, ?)""",
                (_now(), voter, float(weight), int(evidence_run_id), note),
            )
            self.conn.commit()
            return int(cursor.lastrowid)

    def get_run(self, run_id: int) -> dict | None:
        row = self.conn.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
        return _row(row) if row else None

    def runs(self) -> list[dict]:
        rows = self.conn.execute("SELECT * FROM runs ORDER BY id").fetchall()
        return [_public_run(row) for row in rows]

    def latest_run_id(self) -> int | None:
        row = self.conn.execute("SELECT id FROM runs ORDER BY id DESC LIMIT 1").fetchone()
        return int(row["id"]) if row else None

    def equity(self, run_id: int) -> list[dict]:
        rows = self.conn.execute(
            "SELECT ts, equity, benchmark FROM equity WHERE run_id=? ORDER BY id", (run_id,)
        ).fetchall()
        return [_row(row) for row in rows]

    def trades(self, run_id: int) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM trades WHERE run_id=? ORDER BY id", (run_id,)
        ).fetchall()
        return [_row(row) for row in rows]

    def orders(self, run_id: int) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM orders WHERE run_id=? ORDER BY id", (run_id,)
        ).fetchall()
        return [_row(row) for row in rows]

    def positions(self, run_id: int, status: str = "open") -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM positions WHERE run_id=? AND status=? ORDER BY id",
            (run_id, status),
        ).fetchall()
        return [_row(row) for row in rows]

    def latest_votes(self, run_id: int) -> list[dict]:
        row = self.conn.execute(
            "SELECT MAX(ts) AS ts FROM votes WHERE run_id=?", (run_id,)
        ).fetchone()
        if not row or row["ts"] is None:
            return []
        rows = self.conn.execute(
            "SELECT * FROM votes WHERE run_id=? AND ts=? ORDER BY id",
            (run_id, row["ts"]),
        ).fetchall()
        return [_row(row) for row in rows]

    def latest_consensus(self, run_id: int) -> dict | None:
        row = self.conn.execute(
            "SELECT * FROM consensus WHERE run_id=? ORDER BY id DESC LIMIT 1", (run_id,)
        ).fetchone()
        return _row(row) if row else None

    def risk(self, run_id: int | None) -> dict:
        events = []
        if run_id is not None:
            rows = self.conn.execute(
                "SELECT * FROM risk_events WHERE run_id=? ORDER BY id DESC LIMIT 20",
                (run_id,),
            ).fetchall()
            events = [_row(row) for row in rows]
        halted = any(event["kind"] == "daily_loss_halt" for event in events[:1])
        return {
            "killswitch": self.killswitch(),
            "daily_loss_halt": halted,
            "halt_limit": 0.03,
            "paper_only": True,
            "live_orders_enabled": False,
            "latest_events": events,
        }

    def indicators(self, run_id: int, symbol: str) -> list[dict]:
        rows = self.conn.execute(
            "SELECT ts, symbol, name, value FROM indicators WHERE run_id=? AND symbol=? ORDER BY id",
            (run_id, symbol),
        ).fetchall()
        return [_row(row) for row in rows]

    def proposals(self) -> list[dict]:
        rows = self.conn.execute("SELECT * FROM weight_proposals ORDER BY id").fetchall()
        return [_row(row) for row in rows]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def pd_iso(value) -> str:
    return str(pd_timestamp(value))


def pd_timestamp(value):
    import pandas as pd

    return pd.Timestamp(value).isoformat()


def _is_number(value) -> bool:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return False
    return number == number


def _row(row: sqlite3.Row) -> dict:
    return {key: row[key] for key in row.keys()}


def _public_run(row: sqlite3.Row) -> dict:
    payload = _row(row)
    for field in ("params_json", "metrics_json"):
        if payload.get(field):
            payload[field.replace("_json", "")] = json.loads(payload[field])
    return payload
