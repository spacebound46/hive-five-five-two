"""A fixed sample ledger so the read-only API can serve a dashboard with no feed."""

from __future__ import annotations

from hive.ledger.store import Store


def seed_demo(store: Store) -> int:
    run_id = store.insert_run(
        kind="demo",
        symbol="BTC/USD",
        timeframe="1h",
        venue="demo",
        cost_mode="base",
        split="demo",
        params={
            "profile": "mae",
            "paper_only": True,
            "min_agreement": 0.6,
            "risk_fraction": 0.005,
            "stop_atr": 2.0,
        },
        metrics={
            "total_return": 0.012,
            "buy_hold_price_return": 0.034,
            "max_drawdown": -0.021,
            "sharpe": 0.4,
            "trades": 1,
            "win_rate": 1.0,
            "profit_factor": None,
            "exposure": 0.4,
            "note": "Seeded sample. Not a live or backtest result.",
        },
        notes="Demo ledger for the dashboard. Numbers are illustrative.",
    )
    conn = store.conn
    symbol = "BTC/USD"
    with store._lock:
        conn.execute(
            """INSERT INTO trades (run_id, symbol, entry_time, exit_time, entry_price, exit_price,
               qty, pnl, return_pct, reason, mae_price, mfe_price, mae_r, mfe_r, bars_held)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                run_id, symbol, "2026-10-01T00:00:00+00:00", "2026-10-02T00:00:00+00:00",
                60000.0, 60600.0, 0.05, 28.5, 0.0095, "time", -120.0, 700.0, -0.5, 2.9, 24,
            ),
        )
        conn.execute(
            """INSERT INTO orders (run_id, ts, symbol, side, qty, price, fee, slippage, reason, status)
               VALUES (?, ?, ?, 'buy', 0.04, 61050.0, 0.73, 0.0002, 'entry', 'filled')""",
            (run_id, "2026-10-03T00:00:00+00:00", symbol),
        )
        conn.execute(
            """INSERT INTO positions (run_id, symbol, qty, entry_price, entry_time, stop, target, status)
               VALUES (?, ?, 0.04, 61050.0, '2026-10-03T00:00:00+00:00', 59800.0, NULL, 'open')""",
            (run_id, symbol),
        )
        equity = [
            ("2026-10-01T00:00:00+00:00", 100000.0, 100000.0),
            ("2026-10-02T00:00:00+00:00", 100028.5, 100200.0),
            ("2026-10-03T00:00:00+00:00", 100040.0, 100340.0),
            ("2026-10-04T00:00:00+00:00", 100120.0, 101000.0),
        ]
        conn.executemany(
            "INSERT INTO equity (run_id, ts, equity, benchmark) VALUES (?, ?, ?, ?)",
            [(run_id, ts, eq, bh) for ts, eq, bh in equity],
        )
        votes = [
            ("trend", "manus", "orchestrator", "long", 1.0, 1.0, "EMA50 above EMA200 and close above EMA50", 1),
            ("momentum", "claude", "reviewer", "long", 1.0, 1.0, "ROC positive and RSI between 50 and 70", 1),
            ("breakout_volume", "copilot", "feeds", "flat", 1.0, 0.0, "volume or breakout did not confirm", 1),
            ("macd", "cursor", "engine", "long", 0.0, 1.0, "weight 0 until validated", 0),
            ("adx_regime", "cursor", "engine", "long", 0.0, 1.0, "weight 0 until validated", 0),
            ("squeeze", "cursor", "engine", "flat", 0.0, 0.0, "weight 0 until validated", 0),
            ("supertrend", "cursor", "engine", "long", 0.0, 1.0, "weight 0 until validated", 0),
            ("stoch_rsi", "cursor", "engine", "flat", 0.0, 0.0, "weight 0 until validated", 0),
            ("obv", "cursor", "engine", "long", 0.0, 1.0, "weight 0 until validated", 0),
            ("vwap", "cursor", "engine", "long", 0.0, 1.0, "weight 0 until validated", 0),
            ("kronos", "kronos", "forecaster", "flat", 0.0, 0.0, "stub; weight 0; consensus=neutral; strength=0.00; confidence=0.00; not a live connection", 0),
            ("grok_sentiment", "grok", "narrator", "flat", 0.0, 0.0, "stub; weight 0; logged only; not a live connection", 0),
        ]
        conn.executemany(
            """INSERT INTO votes (run_id, ts, symbol, voter, owner, role, direction, weight, strength, reason, participates)
               VALUES (?, '2026-10-04T00:00:00+00:00', ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            [(run_id, symbol, *vote) for vote in votes],
        )
        conn.execute(
            """INSERT INTO consensus (run_id, ts, symbol, direction, agreement, threshold)
               VALUES (?, '2026-10-04T00:00:00+00:00', ?, 'long', 0.6666667, 0.6)""",
            (run_id, symbol),
        )
        conn.execute(
            """INSERT INTO risk_events (run_id, ts, symbol, kind, reason, approved)
               VALUES (?, '2026-10-04T00:00:00+00:00', ?, 'info', 'demo ledger; paper only', 1)""",
            (run_id, symbol),
        )
        indicators = {
            "ema_50": 60500.0,
            "ema_200": 58000.0,
            "rsi": 58.0,
            "roc": 0.012,
            "atr": 620.0,
            "atr_pct": 0.0101,
            "adx": 27.0,
            "macd_hist": 40.0,
            "volume_ratio": 1.05,
        }
        conn.executemany(
            "INSERT INTO indicators (run_id, ts, symbol, name, value) VALUES (?, '2026-10-04T00:00:00+00:00', ?, ?, ?)",
            [(run_id, symbol, name, value) for name, value in indicators.items()],
        )
        conn.commit()
    return run_id
