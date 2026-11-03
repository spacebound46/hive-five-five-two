"""Hive dashboard backend: reads Redis + SQLite, serves one page. Read-only except the killswitch."""
import asyncio
import json
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path

import redis.asyncio as redis
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse

from hive import config

app = FastAPI(title="Hive dashboard")
r = redis.from_url(config.REDIS_URL, decode_responses=True)
STATIC = Path(__file__).parent / "static"
AGENT_KEYS = ["market_feed", "wallet_scanner", "conviction_scorer", "risk_agent", "paper_executor"]
STREAMS = ["signals", "scores", "proposals", "orders", "vetoes"]


def _f(x, d=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return d


def _ms(entry_id: str) -> float:
    return int(entry_id.split("-")[0]) / 1000


def read_db() -> dict:
    out = {"fills": [], "buys": 0, "closed": 0, "wins": 0, "curve": []}
    try:
        con = sqlite3.connect(f"file:{config.DB_PATH}?mode=ro", uri=True, timeout=2)
        con.row_factory = sqlite3.Row
        out["fills"] = [dict(x) for x in con.execute(
            "SELECT ts,title,outcome,side,shares,price,usd,pnl FROM fills ORDER BY id DESC LIMIT 20")]
        out["buys"] = con.execute("SELECT COUNT(*) FROM fills WHERE side='BUY'").fetchone()[0]
        cum = 0.0
        for ts, pnl in con.execute("SELECT ts,pnl FROM fills WHERE side='SELL' AND pnl IS NOT NULL ORDER BY id"):
            cum += pnl
            out["closed"] += 1
            out["wins"] += 1 if pnl > 0 else 0
            out["curve"].append([ts, round(cum, 2)])
        out["curve"] = out["curve"][-300:]
    except sqlite3.Error:
        pass  # db not created yet (executor hasn't started)
    return out


@app.get("/api/state")
async def state():
    now = time.time()
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    agents = {}
    for k in AGENT_KEYS:
        v = await r.get(f"hb:{k}")
        agents[k] = round(now - float(v), 1) if v else None

    pnl_total = _f(await r.get("pnl:total"))
    pnl_day = _f(await r.get(f"pnl:day:{day}"))

    positions, exposure = [], 0.0
    async for key in r.scan_iter("pos:*", count=200):
        pos = await r.hgetall(key)
        if not pos:
            continue
        asset = key.split(":", 1)[1]
        bid = await r.hget(f"book:{asset}", "bid")
        bid = _f(bid, None) if bid is not None else None
        shares, avg = _f(pos.get("shares")), _f(pos.get("avg"))
        exposure += _f(pos.get("usd"))
        positions.append({
            "title": pos.get("title"), "outcome": pos.get("outcome"), "avg": avg, "bid": bid,
            "shares": shares, "usd": _f(pos.get("usd")), "ts": _f(pos.get("ts")),
            "pnl": round(shares * (bid - avg), 2) if bid is not None else None,
            "pct": round(bid / avg - 1, 4) if bid is not None and avg else None,
        })
    positions.sort(key=lambda p: p["ts"], reverse=True)

    counts = {s: await r.xlen(s) for s in STREAMS}
    db = await asyncio.to_thread(read_db)

    feed = []
    for eid, f in await r.xrevrange("scores", count=30):
        d = json.loads(f["d"])
        feed.append({"t": _ms(eid), "kind": "score", **d})
    for eid, f in await r.xrevrange("vetoes", count=30):
        d = json.loads(f["d"])
        feed.append({"t": _ms(eid), "kind": "veto", **d})
    for x in db["fills"]:
        feed.append({"t": x["ts"], "kind": "fill", **x})
    feed.sort(key=lambda x: x["t"], reverse=True)

    return {
        "now": now,
        "paper_mode": True,
        "killswitch": bool(await r.get("killswitch")),
        "agents": agents,
        "pnl_total": round(pnl_total, 2), "pnl_day": round(pnl_day, 2),
        "bankroll": round(config.BANKROLL + pnl_total, 2), "exposure": round(exposure, 2),
        "positions": positions, "counts": counts, "buys": db["buys"],
        "closed": db["closed"], "wins": db["wins"], "curve": db["curve"],
        "veto_counts": await r.hgetall("veto_counts"),
        "watchlist": await r.scard("watchlist"),
        "min_score": config.MIN_SCORE,
        "feed": feed[:40],
    }


@app.post("/api/killswitch")
async def killswitch(on: bool, x_token: str | None = Header(default=None)):
    if config.DASH_TOKEN and x_token != config.DASH_TOKEN:
        raise HTTPException(status_code=401, detail="bad token")
    if on:
        await r.set("killswitch", 1)
    else:
        await r.delete("killswitch")
    return {"killswitch": on}


@app.get("/healthz")
async def healthz():
    await r.ping()
    return {"ok": True}


@app.get("/")
async def index():
    return FileResponse(STATIC / "index.html")
