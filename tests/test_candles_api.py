"""Read-only candle route: seeded demo bars and the on-disk cache."""

from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient

from hive.api.app import create_app
from hive.data.ccxt_feed import cache_path, save_cache
from hive.ledger.store import Store


def test_demo_candles_include_overlays_and_ledger_markers():
    app = create_app(demo=True)
    with TestClient(app) as client:
        response = client.get("/api/v1/candles/BTC/USD", params={"timeframe": "1h", "limit": 80})
        assert response.status_code == 200
        body = response.json()
        assert body["source"] == "demo"
        assert body["paper_only"] is True
        assert body["symbol"] == "BTC/USD"
        assert len(body["candles"]) == 80
        bar = body["candles"][0]
        assert bar["high"] >= max(bar["open"], bar["close"])
        assert bar["low"] <= min(bar["open"], bar["close"])
        assert body["overlays"]["ema_50"]
        assert body["overlays"]["atr_stop"]
        assert "rsi" in body["overlays"] and "macd" in body["overlays"] and "adx" in body["overlays"]
        kinds = {marker["kind"] for marker in body["markers"]}
        assert "entry" in kinds
        assert "exit" in kinds
        assert client.post("/api/v1/candles/BTC/USD").status_code == 405
        missing = client.get("/api/v1/candles/DOGE/USD")
        assert missing.status_code == 404


def test_demo_candles_are_deterministic_and_cover_eth_and_sol():
    app = create_app(demo=True)
    with TestClient(app) as client:
        first = client.get("/api/v1/candles/ETH/USD", params={"limit": 20}).json()
        second = client.get("/api/v1/candles/ETH/USD", params={"limit": 20}).json()
        assert first["candles"] == second["candles"]
        sol = client.get("/api/v1/candles/SOL/USD", params={"timeframe": "4h", "limit": 10})
        assert sol.status_code == 200
        assert sol.json()["timeframe"] == "4h"
        assert len(sol.json()["candles"]) == 10
        bad = client.get("/api/v1/candles/BTC/USD", params={"timeframe": "2h"})
        assert bad.status_code == 400


def test_ledger_mode_reads_the_cache_and_404s_when_it_is_missing(tmp_path: Path):
    store = Store(tmp_path / "ledger.sqlite")
    store.insert_run(kind="paper_replay", symbol="BTC/USD", timeframe="1h", split="test", metrics={})
    index = pd.date_range("2026-01-01", periods=80, freq="h", tz="UTC")
    frame = pd.DataFrame(
        {
            "open": range(80, 160),
            "high": range(81, 161),
            "low": range(79, 159),
            "close": range(80, 160),
            "volume": [10.0] * 80,
        },
        index=index,
    )
    frame.index.name = "timestamp"
    cache = tmp_path / "cache"
    save_cache(frame, cache_path(cache, "coinbaseexchange", "BTC/USD", "1h"))
    app = create_app(str(tmp_path / "ledger.sqlite"), demo=False, cache=str(cache))
    with TestClient(app) as client:
        found = client.get("/api/v1/candles/BTC/USD", params={"limit": 15})
        assert found.status_code == 200
        body = found.json()
        assert body["source"] == "cache"
        assert body["venue"] == "coinbaseexchange"
        assert len(body["candles"]) == 15
        assert body["candles"][-1]["close"] == 159
        assert body["overlays"]["vwap"]
        missing = client.get("/api/v1/candles/ETH/USD")
        assert missing.status_code == 404
