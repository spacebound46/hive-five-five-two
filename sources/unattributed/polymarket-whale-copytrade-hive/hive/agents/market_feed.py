"""Data agent: discovers top Polymarket markets (Gamma) and streams live
order-book / trade updates (CLOB websocket) into Redis.

Redis keys written:
  meta:{token_id}  -> json {question, outcome, market}
  book:{token_id}  -> hash {bid, ask, last, ts}
  stream 'ticks'   -> last-trade events
"""
import asyncio
import json
import time

import httpx
import websockets

from hive import bus, config


async def load_markets(r) -> list[str]:
    params = {
        "active": "true",
        "closed": "false",
        "order": "volume24hr",
        "ascending": "false",
        "limit": config.TOP_MARKETS,
    }
    async with httpx.AsyncClient(timeout=30) as http:
        resp = await http.get(f"{config.GAMMA}/markets", params=params)
        resp.raise_for_status()
        markets = resp.json()

    tokens: list[str] = []
    for m in markets:
        ids = m.get("clobTokenIds")
        outcomes = m.get("outcomes")
        if isinstance(ids, str):
            ids = json.loads(ids)
        if isinstance(outcomes, str):
            outcomes = json.loads(outcomes)
        if not ids:
            continue
        for i, tok in enumerate(ids):
            outcome = outcomes[i] if outcomes and i < len(outcomes) else str(i)
            await r.set(
                f"meta:{tok}",
                json.dumps({"question": m.get("question"), "outcome": outcome,
                            "market": m.get("conditionId")}),
            )
            tokens.append(tok)
    print(f"[market_feed] loaded {len(markets)} markets / {len(tokens)} tokens", flush=True)
    return tokens


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


async def handle(r, msg: dict):
    ev = msg.get("event_type")
    now = time.time()
    if ev == "book":
        bids = [_f(b.get("price")) for b in msg.get("bids", [])]
        asks = [_f(a.get("price")) for a in msg.get("asks", [])]
        bids = [b for b in bids if b is not None]
        asks = [a for a in asks if a is not None]
        mapping = {"ts": now}
        if bids:
            mapping["bid"] = max(bids)
        if asks:
            mapping["ask"] = min(asks)
        await r.hset(f"book:{msg['asset_id']}", mapping=mapping)
    elif ev == "price_change":
        for ch in msg.get("price_changes", []):
            mapping = {"ts": now}
            if _f(ch.get("best_bid")) is not None:
                mapping["bid"] = _f(ch["best_bid"])
            if _f(ch.get("best_ask")) is not None:
                mapping["ask"] = _f(ch["best_ask"])
            await r.hset(f"book:{ch['asset_id']}", mapping=mapping)
    elif ev == "last_trade_price":
        price = _f(msg.get("price"))
        await r.hset(f"book:{msg['asset_id']}", mapping={"last": price, "ts": now})
        await bus.publish(r, "ticks", {"asset": msg["asset_id"], "price": price, "ts": now})


async def run_once(r):
    tokens = await load_markets(r)
    async with websockets.connect(config.CLOB_WS, ping_interval=None) as ws:
        await ws.send(json.dumps({"assets_ids": tokens, "type": "market"}))

        async def pinger():
            while True:
                await asyncio.sleep(10)
                await ws.send("PING")

        ping_task = asyncio.create_task(pinger())
        refresh_at = time.time() + 1800  # reload market list every 30 min
        last_beat = 0.0
        try:
            while time.time() < refresh_at:
                raw = await asyncio.wait_for(ws.recv(), timeout=60)
                if time.time() - last_beat > 5:
                    await bus.beat(r, "market_feed")
                    last_beat = time.time()
                try:
                    data = json.loads(raw)
                except json.JSONDecodeError:
                    continue  # PONG etc.
                for msg in data if isinstance(data, list) else [data]:
                    await handle(r, msg)
        finally:
            ping_task.cancel()


async def main():
    r = bus.client()
    backoff = 1
    while True:
        try:
            await run_once(r)
            backoff = 1
        except Exception as e:  # reconnect on anything
            print(f"[market_feed] error: {e!r}; retry in {backoff}s", flush=True)
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 60)


if __name__ == "__main__":
    asyncio.run(main())
