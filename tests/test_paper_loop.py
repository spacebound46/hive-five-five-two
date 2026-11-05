"""Paper loop timing, ledger writes, and launcher checks. No network."""

import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from hive.ledger.store import Store
from hive.paper.loop import backoff_seconds, run_paper_loop, seconds_until_bar_close

ROOT = Path(__file__).resolve().parents[1]


def _frame(n=80):
    index = pd.date_range("2024-06-01", periods=n, freq="h", tz="UTC")
    close = np.linspace(100.0, 130.0, n)
    return pd.DataFrame(
        {
            "open": close,
            "high": close + 1.0,
            "low": close - 1.0,
            "close": close,
            "volume": np.full(n, 1_000.0),
        },
        index=index,
    )


def test_bar_wait_and_backoff():
    step = 3600
    # Ten seconds before the hour: wait out the ten seconds, then the buffer.
    now = 10 * step - 10
    assert seconds_until_bar_close("1h", now, buffer=15) == 25
    assert seconds_until_bar_close("1h", 10 * step, buffer=15) == step + 15
    assert [backoff_seconds(i) for i in range(1, 7)] == [5, 10, 20, 40, 60, 60]


def test_cycle_writes_the_ledger_once_per_bar(tmp_path, monkeypatch):
    frame = _frame()
    calls = {"n": 0}

    def fetch(venue, symbol, timeframe, **_kwargs):
        calls["n"] += 1
        return frame.copy()

    def book(venue, symbol, **_kwargs):
        return {"bids": [(129.0, 2.0)], "asks": [(129.2, 2.0)], "ts": 1_000.0}

    def decide(frame, cfg, cash, book=None, now=None, position=None):
        ts = pd.Timestamp(frame.index[-1]).isoformat()
        votes = [
            {"voter": "trend", "long": True},
            {"voter": "momentum", "long": True},
            {"voter": "breakout_volume", "long": False},
            {"voter": "kronos", "long": False},
        ]
        if position:
            return {"action": "hold", "reason": "position_open", "signal_ts": ts, "votes": votes, "paper_only": True}
        return {
            "action": "buy",
            "reason": "test",
            "signal_ts": ts,
            "votes": votes,
            "qty": 1.0,
            "price": 100.0,
            "stop": 90.0,
            "commission": 0.001,
            "stressed": False,
            "paper_only": True,
            "live_order": False,
        }

    monkeypatch.setattr("hive.paper.loop.decide_latest", decide)
    sleeps = []
    ledger = tmp_path / "ledger.sqlite"
    code = run_paper_loop(
        ledger=ledger,
        symbols=["BTC/USD"],
        timeframe="1h",
        venue="coinbaseexchange",
        cache=tmp_path / "cache",
        log_dir=tmp_path / "logs",
        cash=100_000.0,
        max_cycles=2,
        sleep=lambda _seconds: sleeps.append(_seconds),
        clock=lambda: 1_000.0,
        fetch_candles=fetch,
        fetch_book=book,
    )
    assert code == 0
    store = Store(ledger)
    assert store.runs()[0]["kind"] == "paper"
    positions = store.conn.execute("SELECT * FROM positions WHERE status='open'").fetchall()
    assert len(positions) == 1
    assert store.equity(store.latest_run_id())
    assert len(store.equity(store.latest_run_id())) == 1
    text = (tmp_path / "logs" / "paper.log").read_text(encoding="utf-8")
    assert "No API keys" in text
    assert "no live orders" in text.lower() or "No live orders" in text
    # The second cycle sees the same closed bar and does not buy again.
    assert len(positions) == 1
    store.close()


def test_network_error_backs_off_then_continues(tmp_path):
    frame = _frame()
    state = {"n": 0}

    def fetch(venue, symbol, timeframe, **_kwargs):
        state["n"] += 1
        if state["n"] == 1:
            raise RuntimeError("offline")
        return frame.copy()

    sleeps = []
    run_paper_loop(
        ledger=tmp_path / "ledger.sqlite",
        symbols=["ETH/USD"],
        cache=tmp_path / "cache",
        log_dir=tmp_path / "logs",
        max_cycles=1,
        sleep=lambda seconds: sleeps.append(seconds),
        clock=lambda: 2_000.0,
        fetch_candles=fetch,
        fetch_book=lambda *args, **kwargs: None,
    )
    assert sleeps == [5]
    assert state["n"] == 2
    assert "Retrying in 5 seconds" in (tmp_path / "logs" / "paper.log").read_text(encoding="utf-8")


def test_killswitch_blocks_a_new_paper_buy(tmp_path, monkeypatch):
    frame = _frame()

    def decide(*_args, **_kwargs):
        ts = pd.Timestamp(frame.index[-1]).isoformat()
        return {
            "action": "buy",
            "reason": "test",
            "signal_ts": ts,
            "votes": [{"voter": "trend", "long": True}],
            "qty": 1.0,
            "price": 100.0,
            "stop": 90.0,
            "commission": 0.0,
            "paper_only": True,
            "live_order": False,
        }

    monkeypatch.setattr("hive.paper.loop.decide_latest", decide)
    ledger = tmp_path / "ledger.sqlite"
    Store(ledger).set_killswitch(True)
    run_paper_loop(
        ledger=ledger,
        symbols=["SOL/USD"],
        cache=tmp_path / "cache",
        log_dir=tmp_path / "logs",
        max_cycles=1,
        sleep=lambda _seconds: None,
        clock=lambda: 3_000.0,
        fetch_candles=lambda *args, **kwargs: frame.copy(),
        fetch_book=lambda *args, **kwargs: None,
    )
    store = Store(ledger)
    assert store.killswitch() is True
    assert store.positions(store.latest_run_id()) == []
    assert any(event["kind"] == "killswitch" for event in store.risk(store.latest_run_id())["latest_events"])
    store.close()


def test_shell_launchers_and_live_commands():
    for name in ("start-hive.sh", "stop-hive.sh", "kill-hive.sh", "unkill-hive.sh"):
        subprocess.run(["bash", "-n", str(ROOT / name)], check=True)
    check = subprocess.run(["bash", "start-hive.sh", "--check"], cwd=ROOT, check=True, text=True, capture_output=True)
    assert "Ready to install Hive." in check.stdout
    dry = subprocess.run(["bash", "start-hive.sh", "--dry-run"], cwd=ROOT, check=True, text=True, capture_output=True)
    assert "paper --loop" in dry.stdout
    assert "data/ledger.sqlite" in dry.stdout
    assert "VITE_HIVE_MODE=live" in dry.stdout
    assert "does not place real orders" in dry.stdout
    assert "1h,6h,1d" in dry.stdout
    assert "1h,4h" not in dry.stdout
    paper = (ROOT / "hive" / "paper" / "loop.py").read_text(encoding="utf-8")
    assert "create_order" not in paper
    assert "apiKey" not in paper
