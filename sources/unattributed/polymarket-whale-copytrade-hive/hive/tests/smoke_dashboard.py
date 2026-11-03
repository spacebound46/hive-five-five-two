"""Offline check of the dashboard backend: python -m tests.smoke_dashboard"""
import asyncio, json, time
import fakeredis.aioredis as fr
from dashboard import app as d
from hive import bus

async def main():
    r = fr.FakeRedis(decode_responses=True); d.r = r
    await bus.beat(r, "risk_agent")
    await r.hset("pos:tok1", mapping={"shares": 10, "avg": 0.5, "usd": 5, "ts": time.time(), "title": "Test <b>mkt</b>", "outcome": "Yes"})
    await r.hset("book:tok1", mapping={"bid": 0.6, "ask": 0.62})
    await bus.publish(r, "scores", {"title": "T", "score": 72.5, "why": "x", "passed": True, "usd": 3000})
    await bus.publish(r, "vetoes", {"id": "a", "reason": "spread 0.09 too wide", "title": "T", "score": 70})
    await r.hincrby("veto_counts", "Spread too wide", 2)
    s = await d.state()
    assert s["positions"][0]["pnl"] == 1.0, s["positions"]
    assert s["agents"]["risk_agent"] is not None and s["agents"]["market_feed"] is None
    assert {f["kind"] for f in s["feed"]} == {"score", "veto"}
    assert s["bankroll"] == 50.0 and s["killswitch"] is False
    assert (await d.killswitch(True))["killswitch"] and (await d.state())["killswitch"]
    json.dumps(s)
    print("DASHBOARD BACKEND OK")
asyncio.run(main())
