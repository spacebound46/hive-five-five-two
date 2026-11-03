"""Brain: turns raw whale signals into scored trade PROPOSALS (0-100).
It never trades. The risk agent decides what happens to a proposal.

Score = wallet quality (35) + trade size (20) + price band (15)
        + freshness (15) + executability (15) + cluster bonus (15), capped at 100.
"""
import asyncio
import json
import math
import time
import uuid

from hive import bus, config


def _f(x, d=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return d


async def score(r, s: dict) -> tuple[float, list[str]]:
    sc, why = 0.0, []

    w = await r.hgetall(f"wallet:{s['wallet']}")
    pnl = _f(w.get("pnl"))
    if s.get("tracked"):
        sc += 20
        why.append("watchlisted wallet")
    if pnl > 0:
        q = min(15.0, 15 * math.log10(1 + pnl) / math.log10(1 + 100000))
        sc += q
        why.append(f"wallet pnl ${pnl:,.0f}")

    ratio = max(s["usd"] / config.WHALE_USD, 1.0)
    sc += min(20.0, 10 + 5 * math.log2(ratio))
    why.append(f"size ${s['usd']:,.0f}")

    p = s["price"]
    if 0.15 <= p <= 0.85:
        sc += 15
    elif 0.05 <= p <= 0.95:
        sc += 7
        why.append("extreme price")
    else:
        why.append("price too extreme")

    lag = time.time() - (s.get("trade_ts") or s["ts"])
    sc += max(0.0, 15 * (1 - max(lag - 10, 0) / 110))
    why.append(f"lag {lag:.0f}s")

    book = await r.hgetall(f"book:{s['asset']}")
    if "ask" in book and "bid" in book:
        ask, bid = _f(book["ask"]), _f(book["bid"])
        slip, spread = ask - p, ask - bid
        sc += max(0.0, 15 - max(slip, 0) * 300 - spread * 150)
        why.append(f"slip {slip:+.3f} spread {spread:.3f}")
    else:
        why.append("no live book")

    key = f"cluster:{s['asset']}"
    now = time.time()
    await r.zadd(key, {s["wallet"]: now})
    await r.zremrangebyscore(key, 0, now - 600)
    await r.expire(key, 900)
    n = await r.zcard(key)
    if n > 1:
        sc += min(15.0, 7.5 * (n - 1))
        why.append(f"{n} wallets buying")

    return min(sc, 100.0), why


async def handle(r, s: dict):
    if s.get("type") != "whale_trade" or not s.get("asset"):
        return
    meta = json.loads(await r.get(f"meta:{s['asset']}") or "{}")
    base = {"id": uuid.uuid4().hex[:8], "asset": s["asset"], "wallet": s["wallet"],
            "title": s.get("title"), "outcome": s.get("outcome"),
            "market": meta.get("market"), "whale_price": s["price"], "ts": s["ts"]}

    if s["side"] == "SELL":
        if await r.exists(f"pos:{s['asset']}") and (s.get("tracked") or s["usd"] >= config.WHALE_USD):
            await bus.publish(r, "proposals", {**base, "type": "exit", "side": "SELL",
                                               "score": 100, "reasons": ["whale selling what we hold"]})
        return

    sc, why = await score(r, s)
    print(f"[conviction] {sc:5.1f} {s.get('title','')[:40]} | {', '.join(why)}", flush=True)
    await bus.publish(r, "scores", {"title": s.get("title"), "outcome": s.get("outcome"), "score": round(sc, 1),
                                    "why": ", ".join(why), "passed": sc >= config.MIN_SCORE, "usd": s["usd"]}, maxlen=2000)
    if sc >= config.MIN_SCORE:
        await bus.publish(r, "proposals", {**base, "type": "entry", "side": "BUY",
                                           "score": round(sc, 1), "reasons": why})


async def main():
    r = bus.client()
    last = "$"
    print("[conviction] scoring whale signals", flush=True)
    while True:
        resp = await r.xread({"signals": last}, block=5000, count=100)
        await bus.beat(r, "conviction_scorer")
        for _, entries in resp or []:
            for eid, fields in entries:
                last = eid
                try:
                    await handle(r, bus.decode(fields))
                except Exception as e:
                    print(f"[conviction] error: {e!r}", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
