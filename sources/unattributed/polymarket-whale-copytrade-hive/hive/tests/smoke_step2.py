"""Offline logic check (no network): pip install fakeredis ; python -m tests.smoke_step2"""
import asyncio, json, time
import fakeredis.aioredis as fr
from agents import conviction_scorer as cs, risk_agent as ra, paper_executor as pe

async def main():
    r = fr.FakeRedis(decode_responses=True)
    A = "tok1"
    await r.hset(f"book:{A}", mapping={"bid": 0.50, "ask": 0.52, "ts": time.time()})
    await r.hset("wallet:0xabc", mapping={"pnl": 40000})
    await r.sadd("watchlist", "0xabc")
    await r.set(f"meta:{A}", json.dumps({"market": "m1"}))
    now = time.time()
    sig = {"type": "whale_trade", "wallet": "0xabc", "tracked": True, "side": "BUY", "asset": A,
           "price": 0.51, "usd": 6000, "title": "Test mkt", "outcome": "Yes", "trade_ts": now - 5, "ts": now}
    sc, why = await cs.score(r, sig); print("score", round(sc, 1), why); assert sc >= 60
    await cs.handle(r, sig)
    msgs = await r.xrange("proposals"); assert msgs, "no proposal"
    p = json.loads(msgs[0][1]["d"])
    ok, reason, order = await ra.decide(r, p); print("risk:", ok, reason, order); assert ok

    # vetoes
    bad = {**p, "ts": now - 999}; assert not (await ra.decide(r, bad))[0]
    await r.hset(f"book:{A}", mapping={"ask": 0.70}); assert not (await ra.decide(r, p))[0]  # slippage/spread
    await r.hset(f"book:{A}", mapping={"ask": 0.52})
    await r.set("killswitch", 1); assert not (await ra.decide(r, p))[0]; await r.delete("killswitch")

    # paper fill + exit + pnl
    import sqlite3; con = sqlite3.connect(":memory:"); con.execute(pe.SCHEMA)
    await pe.fill(r, con, order); assert await r.exists(f"pos:{A}")
    assert not (await ra.decide(r, p))[0]  # already holding
    await r.hset(f"book:{A}", mapping={"bid": 0.30, "ask": 0.32, "ts": time.time()})
    ex = (await ra.decide(r, {**p, "type": "exit", "side": "SELL"}))[2]
    await pe.fill(r, con, ex)
    print("pnl total", await r.get("pnl:total")); assert float(await r.get("pnl:total")) < 0
    print("SMOKE OK")
asyncio.run(main())
