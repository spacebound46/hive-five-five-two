"""Signal agent: watches Polymarket's public trade feed, tracks wallets, and
emits 'whale_trade' signals for big trades or watchlisted wallets.

Redis keys:
  wallet:{addr}  -> hash {count, vol, pnl, ranked_at}
  watchlist      -> set of wallets whose realized PnL passed MIN_WALLET_PNL
  stream 'signals'
"""
import asyncio
import time
from collections import deque

import httpx

from hive import bus, config


def _f(x, default=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


async def rank_wallet(http, r, addr: str):
    """Best-effort PnL estimate from public position endpoints."""
    pnl = 0.0
    for path in ("positions", "closed-positions"):
        try:
            resp = await http.get(f"{config.DATA}/{path}", params={"user": addr, "limit": 500})
            if resp.status_code != 200:
                continue
            for p in resp.json():
                pnl += _f(p.get("realizedPnl")) or _f(p.get("cashPnl"))
        except Exception:
            continue
        await asyncio.sleep(0.3)
    await r.hset(f"wallet:{addr}", mapping={"pnl": pnl, "ranked_at": time.time()})
    if pnl >= config.MIN_WALLET_PNL:
        await r.sadd("watchlist", addr)
        print(f"[wallet_scanner] watchlisted {addr[:10]}.. pnl=${pnl:,.0f}", flush=True)


async def ranker(http, r):
    """Rank the highest-volume unranked wallets, a few per cycle."""
    while True:
        await asyncio.sleep(60)
        try:
            cands = []
            async for key in r.scan_iter("wallet:*", count=500):
                h = await r.hgetall(key)
                if "ranked_at" not in h and _f(h.get("vol")) >= config.WHALE_USD:
                    cands.append((_f(h.get("vol")), key.split(":", 1)[1]))
            for _, addr in sorted(cands, reverse=True)[:15]:
                await rank_wallet(http, r, addr)
        except Exception as e:
            print(f"[wallet_scanner] ranker error: {e!r}", flush=True)


async def poll(http, r):
    seen: deque = deque(maxlen=50000)
    seen_set: set = set()
    while True:
        try:
            resp = await http.get(f"{config.DATA}/trades", params={"limit": 500})
            resp.raise_for_status()
            trades = resp.json()
            for t in reversed(trades):  # oldest first
                key = f"{t.get('transactionHash')}:{t.get('asset')}:{t.get('timestamp')}:{t.get('size')}"
                if key in seen_set:
                    continue
                seen.append(key)
                seen_set.add(key)
                if len(seen_set) > len(seen):
                    seen_set = set(seen)

                addr = t.get("proxyWallet")
                if not addr:
                    continue
                size, price = _f(t.get("size")), _f(t.get("price"))
                usd = size * price
                await r.hincrby(f"wallet:{addr}", "count", 1)
                await r.hincrbyfloat(f"wallet:{addr}", "vol", usd)

                tracked = await r.sismember("watchlist", addr)
                if usd >= config.WHALE_USD or tracked:
                    await bus.publish(r, "signals", {
                        "type": "whale_trade",
                        "wallet": addr,
                        "tracked": bool(tracked),
                        "side": t.get("side"),
                        "asset": t.get("asset"),
                        "price": price,
                        "usd": round(usd, 2),
                        "title": t.get("title"),
                        "outcome": t.get("outcome"),
                        "trade_ts": _f(t.get("timestamp")),
                        "ts": time.time(),
                    })
        except Exception as e:
            print(f"[wallet_scanner] poll error: {e!r}", flush=True)
        await bus.beat(r, "wallet_scanner")
        await asyncio.sleep(config.POLL_SECONDS)


async def main():
    r = bus.client()
    async with httpx.AsyncClient(timeout=30) as http:
        await asyncio.gather(poll(http, r), ranker(http, r))


if __name__ == "__main__":
    asyncio.run(main())
