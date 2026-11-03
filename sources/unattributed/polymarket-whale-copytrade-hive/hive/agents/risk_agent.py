"""Risk agent: the veto. Every proposal passes through here. Approved ones become
ORDERS (sized by us, not by the whale); rejected ones go to 'vetoes' with a reason.
Exits are never blocked. Also runs the stop-loss / take-profit monitor.

Emergency stop:  redis-cli set killswitch 1   (clear with: redis-cli del killswitch)
"""
import asyncio
import time
from datetime import datetime, timezone

from hive import bus, config


def _f(x, d=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return d


def today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


async def exposure(r) -> tuple[float, int]:
    total, n = 0.0, 0
    async for key in r.scan_iter("pos:*", count=200):
        total += _f(await r.hget(key, "usd"))
        n += 1
    return total, n


_VETO_NAMES = [
    ("killswitch", "Killswitch on"), ("proposal stale", "Proposal too old"), ("daily loss", "Daily loss limit"),
    ("already holding", "Already holding"), ("no live book", "No live book"), ("book stale", "Stale book"),
    ("price", "Price outside 5-95 cents"), ("spread", "Spread too wide"), ("slippage", "Slippage too high"),
    ("max open", "Too many positions"), ("bankroll", "Bankroll depleted"), ("exposure", "Exposure cap reached"),
]


def veto_category(reason: str) -> str:
    for prefix, name in _VETO_NAMES:
        if reason.startswith(prefix):
            return name
    return reason


async def decide(r, p: dict) -> tuple[bool, str, dict | None]:
    asset = p["asset"]

    # ---- exits always pass ----
    if p["type"] == "exit":
        pos = await r.hgetall(f"pos:{asset}")
        if not pos:
            return False, "no position to exit", None
        return True, "exit approved", {"type": "exit", "asset": asset, "side": "SELL",
                                       "shares": _f(pos["shares"]), "reason": p.get("reasons"),
                                       "id": p["id"]}

    # ---- entry checks (cheapest/most important first) ----
    if await r.get("killswitch"):
        return False, "killswitch on", None
    if time.time() - p["ts"] > config.PROPOSAL_TTL:
        return False, "proposal stale", None
    if _f(await r.get(f"pnl:day:{today()}")) <= -config.MAX_DAILY_LOSS:
        return False, "daily loss limit hit", None
    if await r.exists(f"pos:{asset}"):
        return False, "already holding", None

    book = await r.hgetall(f"book:{asset}")
    if "ask" not in book or "bid" not in book:
        return False, "no live book", None
    ask, bid = _f(book["ask"]), _f(book["bid"])
    if time.time() - _f(book.get("ts")) > 300:
        return False, "book stale", None
    if not (0.05 <= ask <= 0.95):
        return False, f"price {ask:.2f} outside 0.05-0.95", None
    if ask - bid > config.MAX_SPREAD:
        return False, f"spread {ask - bid:.3f} too wide", None
    if ask - p["whale_price"] > config.MAX_SLIPPAGE:
        return False, f"slippage {ask - p['whale_price']:.3f} too high", None

    bankroll = config.BANKROLL + _f(await r.get("pnl:total"))
    if bankroll <= 0:
        return False, "bankroll depleted", None
    exp, n_open = await exposure(r)
    if n_open >= config.MAX_OPEN:
        return False, "max open positions", None

    size = bankroll * config.MAX_POS_PCT * (0.5 + 0.5 * p["score"] / 100)
    size = min(size, bankroll * config.MAX_EXPOSURE_PCT - exp)
    if size < config.MIN_ORDER_USD:
        return False, "exposure cap / size too small", None

    limit = round(min(0.99, ask + 0.01), 2)
    return True, "approved", {"type": "entry", "asset": asset, "side": "BUY",
                              "limit_price": limit, "size_usd": round(size, 2),
                              "shares": round(size / ask, 2), "score": p["score"],
                              "title": p.get("title"), "outcome": p.get("outcome"),
                              "market": p.get("market"), "id": p["id"], "ts": time.time()}


async def proposals_loop(r):
    last = "$"
    while True:
        resp = await r.xread({"proposals": last}, block=5000, count=50)
        await bus.beat(r, "risk_agent")
        for _, entries in resp or []:
            for eid, fields in entries:
                last = eid
                try:
                    p = bus.decode(fields)
                    ok, reason, order = await decide(r, p)
                    if ok:
                        await bus.publish(r, "orders", order)
                        print(f"[risk] APPROVE {p['type']} {p.get('title','')[:35]} "
                              f"${order.get('size_usd', '-')} score {p['score']}", flush=True)
                    else:
                        await r.hincrby("veto_counts", veto_category(reason), 1)
                        await bus.publish(r, "vetoes", {"id": p["id"], "reason": reason,
                                                        "title": p.get("title"), "score": p["score"]})
                        print(f"[risk] VETO    {p.get('title','')[:35]} -> {reason}", flush=True)
                except Exception as e:
                    print(f"[risk] error: {e!r}", flush=True)


async def monitor_loop(r):
    """Stop-loss / take-profit on open positions."""
    while True:
        await asyncio.sleep(30)
        try:
            async for key in r.scan_iter("pos:*", count=200):
                pos = await r.hgetall(key)
                asset = key.split(":", 1)[1]
                if time.time() - _f(pos.get("exiting_ts")) < 300:
                    continue
                bid = _f(await r.hget(f"book:{asset}", "bid"), -1)
                if bid < 0:
                    continue
                avg = _f(pos["avg"])
                why = None
                if bid <= avg * (1 - config.STOP_LOSS):
                    why = f"stop-loss ({bid:.2f} vs entry {avg:.2f})"
                elif bid >= config.TAKE_PROFIT:
                    why = f"take-profit ({bid:.2f})"
                if why:
                    await r.hset(key, "exiting_ts", time.time())
                    await bus.publish(r, "orders", {"type": "exit", "asset": asset, "side": "SELL",
                                                    "shares": _f(pos["shares"]), "reason": [why], "id": "monitor"})
                    print(f"[risk] EXIT {pos.get('title','')[:35]} -> {why}", flush=True)
        except Exception as e:
            print(f"[risk] monitor error: {e!r}", flush=True)


async def main():
    r = bus.client()
    print("[risk] online (veto authority)", flush=True)
    await asyncio.gather(proposals_loop(r), monitor_loop(r))


if __name__ == "__main__":
    asyncio.run(main())
