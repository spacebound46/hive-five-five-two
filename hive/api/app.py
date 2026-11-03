"""Read-only ledger API. There are no order routes."""

from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from hive.api.candles import CandleError, cached_ohlcv, candle_payload, demo_ohlcv
from hive.ledger.seed import seed_demo
from hive.ledger.store import Store
from hive.util import json_ready


def create_app(
    ledger: str | None = None,
    demo: bool = False,
    cache: str | None = None,
    venue: str = "coinbaseexchange",
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if demo or not ledger:
            app.state.store = Store(":memory:")
            app.state.mode = "demo"
            seed_demo(app.state.store)
        else:
            app.state.store = Store(ledger)
            app.state.mode = "ledger"
        app.state.cache = cache or "data/cache"
        app.state.venue = venue
        yield
        app.state.store.close()

    app = FastAPI(
        title="Hive ledger",
        version="0.2.0",
        summary="Read-only paper-trading ledger. This service cannot place orders.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET"],
        allow_headers=["*"],
    )

    @app.get("/api/v1/health")
    def health() -> dict:
        return {
            "ok": True,
            "mode": app.state.mode,
            "paper_only": True,
            "live_orders_enabled": False,
        }

    @app.get("/api/v1/meta")
    def meta() -> dict:
        return health() | {"service": "hive", "version": "0.2.0"}

    @app.get("/api/v1/runs")
    def runs() -> dict:
        return {"runs": json_ready(app.state.store.runs())}

    @app.get("/api/v1/equity")
    def equity(run_id: int | None = None) -> dict:
        resolved = _resolve(app, run_id)
        rows = app.state.store.equity(resolved) if resolved else []
        return {"run_id": resolved, "equity": json_ready(rows)}

    @app.get("/api/v1/trades")
    def trades(run_id: int | None = None) -> dict:
        resolved = _resolve(app, run_id)
        rows = app.state.store.trades(resolved) if resolved else []
        return {"run_id": resolved, "trades": json_ready(rows)}

    @app.get("/api/v1/orders")
    def orders(run_id: int | None = None) -> dict:
        resolved = _resolve(app, run_id)
        rows = app.state.store.orders(resolved) if resolved else []
        return {"run_id": resolved, "orders": json_ready(rows)}

    @app.get("/api/v1/positions")
    def positions(run_id: int | None = None) -> dict:
        resolved = _resolve(app, run_id)
        rows = app.state.store.positions(resolved) if resolved else []
        return {"run_id": resolved, "positions": json_ready(rows)}

    @app.get("/api/v1/votes/latest")
    def votes(run_id: int | None = None) -> dict:
        resolved = _resolve(app, run_id)
        rows = app.state.store.latest_votes(resolved) if resolved else []
        return {"run_id": resolved, "votes": json_ready(rows)}

    @app.get("/api/v1/consensus/latest")
    def consensus(run_id: int | None = None) -> dict:
        resolved = _resolve(app, run_id)
        row = app.state.store.latest_consensus(resolved) if resolved else None
        return {"run_id": resolved, "consensus": json_ready(row)}

    @app.get("/api/v1/risk")
    def risk(run_id: int | None = None) -> dict:
        resolved = _resolve(app, run_id)
        payload = app.state.store.risk(resolved)
        payload["run_id"] = resolved
        return json_ready(payload)

    @app.get("/api/v1/indicators/{symbol:path}")
    def indicators(symbol: str, run_id: int | None = None) -> dict:
        resolved = _resolve(app, run_id)
        rows = app.state.store.indicators(resolved, symbol) if resolved else []
        return {"run_id": resolved, "symbol": symbol, "indicators": json_ready(rows)}

    @app.get("/api/v1/benchmark")
    def benchmark(run_id: int | None = None) -> dict:
        resolved = _resolve(app, run_id)
        run = app.state.store.get_run(resolved) if resolved else None
        metrics = {}
        if run and run.get("metrics_json"):
            metrics = json.loads(run["metrics_json"])
        keys = (
            "buy_hold_price_return",
            "buy_hold_net_return",
            "buy_hold_final_equity",
            "excess_vs_buy_hold_price",
            "excess_vs_buy_hold_net",
            "total_return",
            "final_equity",
        )
        return {"run_id": resolved, "benchmark": {key: metrics.get(key) for key in keys}}

    @app.get("/api/v1/candles/{symbol:path}")
    def candles(
        symbol: str,
        timeframe: str = Query(default="1h"),
        limit: int = Query(default=300),
        run_id: int | None = None,
        venue: str | None = None,
    ) -> dict:
        resolved = _resolve(app, run_id)
        try:
            if app.state.mode == "demo":
                frame = demo_ohlcv(symbol, timeframe)
                source = "demo"
                used_venue = "demo"
            else:
                used_venue = venue or app.state.venue
                frame = cached_ohlcv(app.state.cache, used_venue, symbol, timeframe)
                source = "cache"
            payload = candle_payload(
                frame,
                store=app.state.store,
                run_id=resolved,
                symbol=symbol,
                timeframe=timeframe,
                source=source,
                venue=used_venue,
                limit=limit,
            )
        except CandleError as exc:
            raise HTTPException(status_code=exc.status, detail=str(exc)) from exc
        return json_ready(payload)

    @app.get("/api/v1/snapshot")
    def snapshot(run_id: int | None = Query(default=None)) -> dict:
        return json_ready(_snapshot(app, run_id))

    @app.get("/api/v1/stream")
    async def stream(request: Request, run_id: int | None = None) -> StreamingResponse:
        async def events():
            while True:
                if await request.is_disconnected():
                    break
                payload = json.dumps(json_ready(_snapshot(request.app, run_id)))
                yield f"event: snapshot\ndata: {payload}\n\n"
                await asyncio.sleep(15)

        return StreamingResponse(events(), media_type="text/event-stream")

    @app.websocket("/api/v1/ws")
    async def ws(websocket: WebSocket, run_id: int | None = None) -> None:
        await websocket.accept()
        try:
            while True:
                await websocket.send_json(json_ready(_snapshot(websocket.app, run_id)))
                await asyncio.sleep(15)
        except WebSocketDisconnect:
            return

    return app


def _resolve(app: FastAPI, run_id: int | None) -> int | None:
    store: Store = app.state.store
    if run_id is None:
        return store.latest_run_id()
    if store.get_run(run_id) is None:
        raise HTTPException(status_code=404, detail="run not found")
    return run_id


def _snapshot(app: FastAPI, run_id: int | None) -> dict:
    resolved = _resolve(app, run_id)
    store: Store = app.state.store
    run = store.get_run(resolved) if resolved else None
    symbol = run["symbol"] if run else None
    return {
        "meta": {"mode": app.state.mode, "paper_only": True, "live_orders_enabled": False},
        "run": _public(run),
        "equity": store.equity(resolved) if resolved else [],
        "trades": store.trades(resolved) if resolved else [],
        "open_positions": store.positions(resolved) if resolved else [],
        "votes": store.latest_votes(resolved) if resolved else [],
        "consensus": store.latest_consensus(resolved) if resolved else None,
        "risk": store.risk(resolved),
        "indicators": store.indicators(resolved, symbol) if resolved and symbol else [],
    }


def _public(run: dict | None) -> dict | None:
    if run is None:
        return None
    payload = dict(run)
    if payload.get("metrics_json"):
        payload["metrics"] = json.loads(payload["metrics_json"])
    if payload.get("params_json"):
        payload["params"] = json.loads(payload["params_json"])
    return payload
