"""Tiny Redis Streams helper. Every agent talks only through this bus."""
import json
import time
import redis.asyncio as redis
from . import config


def client():
    return redis.from_url(config.REDIS_URL, decode_responses=True)


async def publish(r, stream: str, payload: dict, maxlen: int = 20000):
    await r.xadd(stream, {"d": json.dumps(payload)}, maxlen=maxlen, approximate=True)


def decode(fields: dict) -> dict:
    return json.loads(fields["d"])


async def beat(r, name: str):
    """Heartbeat so the dashboard can show which agents are alive."""
    await r.set(f"hb:{name}", time.time(), ex=300)
