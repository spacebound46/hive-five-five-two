"""Data checks, paper fills, the ledger, and the read-only API."""

import os
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from hive.config import mae_config
from hive.data.ccxt_feed import fetch_ohlcv, public_exchange
from hive.data.ohlcv import load_ohlcv, resample_ohlcv
from hive.engine.backtest import run_backtest, run_prepared
from hive.ledger.store import Store
from hive.data.ccxt_feed import fetch_order_book
from hive.paper.fills import paper_fill, walk_book
from hive.paper.runner import decide_latest, replay
from hive.signals.stubs import NullGrok

ROOT = Path(__file__).resolve().parents[1]
QQQ = ROOT / "sources/manus/hive-grok-quant-research-bundle/data/qqq_2y_hourly.csv"


def test_csv_load_and_resample_and_bad_ohlc(tmp_path):
    frame = load_ohlcv(QQQ)
    assert len(frame) == 3478
    assert frame.attrs["quality"]["rows"] == 3478
    index = pd.date_range("2024-01-01", periods=8, freq="h", tz="UTC")
    hours = pd.DataFrame(
        {
            "open": [1, 2, 3, 4, 5, 6, 7, 8],
            "high": [1, 2, 3, 4, 5, 6, 7, 9],
            "low": [1, 1, 1, 1, 5, 5, 5, 5],
            "close": [1, 2, 3, 4, 5, 6, 7, 8],
            "volume": [1, 1, 1, 1, 1, 1, 1, 1],
        },
        index=index,
    )
    four = resample_ohlcv(hours, "4h")
    assert list(four.index) == [index[0] + pd.Timedelta(hours=4), index[0] + pd.Timedelta(hours=8)]
    assert four.iloc[0]["open"] == 1
    assert four.iloc[0]["high"] == 4
    assert four.iloc[0]["low"] == 1
    assert four.iloc[0]["close"] == 4
    assert four.iloc[0]["volume"] == 4
    assert four.iloc[1]["high"] == 9
    bad = tmp_path / "bad.csv"
    bad.write_text("timestamp,open,high,low,close,volume\n2024-01-01T00:00:00Z,10,9,8,10,1\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_ohlcv(bad)


def test_public_venue_allowlist_and_fake_pagination():
    with pytest.raises(ValueError):
        public_exchange("binance")
    with pytest.raises(ValueError):
        public_exchange("bybit")

    class Fake:
        def __init__(self):
            self.apiKey = "should-be-ignored"
            self.calls = 0

        def fetch_ohlcv(self, symbol, timeframe, since=None, limit=None):
            self.calls += 1
            if self.calls > 1:
                return []
            now = int(pd.Timestamp.now(tz="UTC").timestamp() * 1000)
            hour = 3_600_000
            return [
                [now - 3 * hour, 10, 11, 9, 10.5, 5],
                [now - 2 * hour, 10.5, 12, 10, 11, 6],
                [now, 11, 12, 10, 11.5, 7],
            ]

    frame = fetch_ohlcv("kraken", "BTC/USD", "1h", exchange=Fake(), since_ms=0)
    assert len(frame) == 2
    assert frame.attrs["symbol"] == "BTC/USD"
    text = "\n".join(path.read_text(encoding="utf-8") for path in Path("hive").rglob("*.py"))
    assert "create_order" not in text
    assert "fetch_balance" not in text
    assert "XAI_API_KEY" not in text


def test_order_book_ignores_a_third_venue_field_and_can_walk():
    class Fake:
        def fetch_order_book(self, symbol, limit=None):
            return {
                "bids": [[100.0, 2.0, 4], [99.8, 1.0, 1]],
                "asks": [[100.2, 1.0, 2], [100.4, 3.0, 5]],
                "timestamp": 1_000_000,
            }

    book = fetch_order_book("coinbaseexchange", "BTC/USD", exchange=Fake())
    assert book["bids"][0] == (100.0, 2.0)
    assert book["asks"] == [(100.2, 1.0), (100.4, 3.0)]
    walked = walk_book([[100.2, 1.0, 2], [100.4, 3.0, 9]], 2.0)
    assert walked[0] == pytest.approx(2.0)
    assert walked[1] == pytest.approx(100.3)
    fill = paper_fill("buy", 2.0, mid=100.1, book=book, now=1_000.0)
    assert fill["ok"] is True
    assert fill["stressed"] is False
    assert fill["reason"] == "book_depth"
    assert fill["price"] == pytest.approx(100.3)


def test_book_walk_does_not_add_slippage_and_stale_books_veto():
    walked = walk_book([(100.0, 1.0), (101.0, 2.0)], 2.0)
    assert walked[0] == pytest.approx(2.0)
    assert walked[1] == pytest.approx(100.5)
    book = {
        "bids": [(99.9, 5.0)],
        "asks": [(100.0, 1.0), (101.0, 2.0)],
        "ts": 1_000.0,
    }
    fill = paper_fill("buy", 2.0, mid=99.95, book=book, now=1_010.0, book_commission=0.0003)
    assert fill["ok"]
    assert fill["price"] == pytest.approx(100.5)
    assert fill["stressed"] is False
    assert fill["reason"] == "book_depth"
    missing = paper_fill("buy", 1.0, mid=100.0, book=None, now=0)
    assert missing["price"] == pytest.approx(100.0 * 1.0005)
    assert missing["stressed"] is True
    stale = paper_fill("buy", 1.0, mid=100.0, book=book, now=10_000.0)
    assert stale["veto"] == "stale_book"
    wide = paper_fill(
        "buy",
        1.0,
        mid=100.0,
        book={"bids": [(90.0, 1.0)], "asks": [(110.0, 1.0)], "ts": 50.0},
        now=60.0,
    )
    assert wide["veto"] == "spread"


def test_decide_latest_is_paper_only_and_replay_matches_backtest():
    index = pd.date_range("2024-01-01", periods=5, freq="h", tz="UTC")
    frame = pd.DataFrame(
        {
            "open": [100, 100, 100, 100, 100],
            "high": [101, 101, 101, 101, 101],
            "low": [99, 99, 99, 99, 99],
            "close": [100, 100, 100, 100, 100],
            "volume": [10, 10, 10, 10, 10],
            "entry_ok": [True, False, False, False, False],
            "exit_ok": [False, False, False, False, False],
            "atr": [5, 5, 5, 5, 5],
            "exit_reason": ["", "", "", "", ""],
        },
        index=index,
    )
    cfg = mae_config(
        market="crypto", whole_units=False, timeframe="1h", trail=False,
        max_hold=None, daily_loss_halt=None, close_at_end=True, ema_fast=2, ema_slow=3,
    )
    clean = frame[["open", "high", "low", "close", "volume"]]
    assert replay(clean, cfg).trades == run_backtest(clean, cfg).trades
    os.environ["XAI_API_KEY"] = "super-secret"
    note = NullGrok().assess(clean)["note"]
    assert "super-secret" not in note
    decision = decide_latest(clean, mae_config(market="crypto", killswitch=True, timeframe="1h", ema_fast=2, ema_slow=3), 10_000)
    assert decision["action"] == "flat"
    assert decision["reason"] == "killswitch"
    assert decision["live_order"] is False


def test_weight_proposal_requires_an_out_of_sample_run(tmp_path):
    store = Store(tmp_path / "ledger.sqlite")
    full = store.insert_run(kind="backtest", symbol="QQQ", split="full", metrics={"trades": 1})
    with pytest.raises(ValueError):
        store.propose_weight("kronos", 0.2, full)
    oos = store.insert_run(kind="walkforward", symbol="QQQ", split="test", metrics={"trades": 1})
    proposal = store.propose_weight("kronos", 0.2, oos, note="not applied")
    assert store.proposals()[0]["id"] == proposal
    assert store.proposals()[0]["accepted"] == 0
    from hive.signals.prepare import prepare

    tiny = pd.DataFrame(
        {
            "open": [1, 2, 3, 4],
            "high": [1, 2, 3, 4],
            "low": [1, 2, 3, 4],
            "close": [1, 2, 3, 4],
            "volume": [1, 1, 1, 1],
        },
        index=pd.date_range("2024-01-01", periods=4, freq="h", tz="UTC"),
    )
    with pytest.raises(ValueError):
        prepare(tiny, mae_config(extra_weights={"grok_sentiment": 0.5}, ema_fast=2, ema_slow=3))


def test_ledger_round_trip_and_killswitch(tmp_path):
    index = pd.date_range("2024-01-01", periods=4, freq="h", tz="UTC")
    frame = pd.DataFrame(
        {
            "open": [100, 100, 110, 110],
            "high": [101, 101, 111, 111],
            "low": [99, 99, 109, 109],
            "close": [100, 100, 110, 110],
            "volume": [1, 1, 1, 1],
            "entry_ok": [True, False, False, False],
            "exit_ok": [False, True, False, False],
            "atr": [2, 2, 2, 2],
            "exit_reason": ["", "signal", "", ""],
        },
        index=index,
    )
    cfg = mae_config(
        symbol="ETH/USD", market="crypto", whole_units=False, timeframe="1h",
        trail=False, max_hold=None, daily_loss_halt=None, record_votes=True, close_at_end=False,
    )
    result = run_prepared(frame, cfg)
    store = Store(tmp_path / "h.sqlite")
    run_id = store.save_backtest(result, kind="backtest", split="full", indicators={"ts": index[-1].isoformat(), "rsi": 55.0})
    assert store.trades(run_id)
    assert store.latest_votes(run_id)
    assert store.indicators(run_id, "ETH/USD")[0]["name"] == "rsi"
    assert store.killswitch() is False
    store.set_killswitch(True)
    assert store.killswitch() is True


def test_demo_api_is_read_only():
    from hive.api.app import create_app

    app = create_app(demo=True)
    with TestClient(app) as client:
        health = client.get("/api/v1/health").json()
        assert health["paper_only"] is True
        assert health["live_orders_enabled"] is False
        assert health["mode"] == "demo"
        assert client.post("/api/v1/trades").status_code == 405
        trades = client.get("/api/v1/trades").json()
        assert trades["trades"]
        votes = client.get("/api/v1/votes/latest").json()["votes"]
        owners = {vote["owner"] for vote in votes}
        assert {"manus", "claude", "cursor", "copilot", "grok", "kronos"} <= owners
        consensus = client.get("/api/v1/consensus/latest").json()["consensus"]
        assert consensus["direction"] == "long"
        assert consensus["agreement"] >= 0.6
        risk = client.get("/api/v1/risk").json()
        assert risk["killswitch"] is False
        assert risk["live_orders_enabled"] is False
        positions = client.get("/api/v1/positions").json()["positions"]
        assert positions[0]["status"] == "open"
        indicators = client.get("/api/v1/indicators/BTC/USD").json()["indicators"]
        assert {row["name"] for row in indicators} >= {"rsi", "atr", "ema_50"}
        runs = client.get("/api/v1/runs").json()["runs"]
        assert runs[0]["kind"] == "demo"
        equity = client.get("/api/v1/equity").json()["equity"]
        assert equity[0]["benchmark"] == 100000.0
        snapshot = client.get("/api/v1/snapshot").json()
        assert snapshot["meta"]["paper_only"] is True
        assert snapshot["open_positions"]
        missing = client.get("/api/v1/equity", params={"run_id": 99})
        assert missing.status_code == 404
        with client.stream("GET", "/api/v1/stream") as response:
            assert response.status_code == 200
            assert "text/event-stream" in response.headers["content-type"]
            chunk = next(response.iter_text())
            assert "data:" in chunk
        with client.websocket_connect("/api/v1/ws") as socket:
            message = socket.receive_json()
            assert message["meta"]["live_orders_enabled"] is False
