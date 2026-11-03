"""Paper execution: fills approved ORDERS against the live book and tracks positions
and realized P&L. NEVER places real orders. Fills are optimistic for large sizes
(assumes the full size fills at best ask/bid).
"""
import asyncio
import sqlite3
import time
from datetime import datetime, timezone

from hive import bus, config

SCHEMA = """
CREATE TABLE IF NOT EXISTS fills (
  id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, asset TEXT, title TEXT, outcome TEXT,
  side TEXT, shares REAL, price REAL, usd REAL, pnl REAL, reason TEXT
);
"""


def _f(x, d=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return d


async def fill(r, con, o: dict):
    asset = o["asset"]
    book = await r.hgetall(f"book:{asset}")
    now = time.time()
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    if o["side"] == "BUY":
        ask = _f(book.get("ask"), -1)
        if ask < 0 or ask > o["limit_price"] or await r.exists(f"pos:{asset}"):
            print(f"[paper_exec] BUY not filled {o.get('title','')[:35]} (ask {ask})", flush=True)
            return
        shares = o["shares"]
        usd = round(shares * ask, 2)
        await r.hset(f"pos:{asset}", mapping={
            "shares": shares, "avg": ask, "usd": usd, "ts": now,
            "title": o.get("title") or "", "outcome": o.get("outcome") or "", "market": o.get("market") or ""})
        con.execute("INSERT INTO fills (ts,asset,title,outcome,side,shares,price,usd,pnl,reason) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (now, asset, o.get("title"), o.get("outcome"), "BUY", shares, ask, usd, None, f"score {o.get('score')}"))
        print(f"[paper_exec] BOUGHT {shares} @ {ask} (${usd}) {o.get('title','')[:35]}", flush=True)
    else:
        pos = await r.hgetall(f"pos:{asset}")
        bid = _f(book.get("bid"), -1)
        if not pos or bid < 0:
            print(f"[paper_exec] SELL not filled (pos={bool(pos)} bid={bid})", flush=True)
            return
        shares, avg = _f(pos["shares"]), _f(pos["avg"])
        pnl = round(shares * (bid - avg), 2)
        await r.incrbyfloat(f"pnl:day:{day}", pnl)
        await r.incrbyfloat("pnl:total", pnl)
        await r.delete(f"pos:{asset}")
        con.execute("INSERT INTO fills (ts,asset,title,outcome,side,shares,price,usd,pnl,reason) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (now, asset, pos.get("title"), pos.get("outcome"), "SELL", shares, bid,
                     round(shares * bid, 2), pnl, str(o.get("reason"))))
        print(f"[paper_exec] SOLD {shares} @ {bid} pnl ${pnl:+.2f} {pos.get('title','')[:35]}", flush=True)
    con.commit()


async def main():
    r = bus.client()
    con = sqlite3.connect(config.DB_PATH)
    con.execute(SCHEMA)
    last = "$"
    print("[paper_exec] online (paper only)", flush=True)
    while True:
        resp = await r.xread({"orders": last}, block=5000, count=50)
        await bus.beat(r, "paper_executor")
        for _, entries in resp or []:
            for eid, fields in entries:
                last = eid
                try:
                    await fill(r, con, bus.decode(fields))
                except Exception as e:
                    print(f"[paper_exec] error: {e!r}", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
