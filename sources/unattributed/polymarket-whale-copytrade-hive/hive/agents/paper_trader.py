"""Step-1 'execution' stand-in: NEVER places real orders. For each whale
signal it records the price we could actually have gotten (from the live
book), so we can measure copy lag and slippage before risking money.
"""
import asyncio
import sqlite3
import time

from hive import bus, config

SCHEMA = """
CREATE TABLE IF NOT EXISTS paper_trades (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts REAL, wallet TEXT, tracked INTEGER, asset TEXT, side TEXT,
  title TEXT, outcome TEXT, whale_price REAL, our_price REAL,
  slippage REAL, whale_usd REAL, lag_s REAL
);
"""


def db():
    con = sqlite3.connect(config.DB_PATH)
    con.execute(SCHEMA)
    return con


async def main():
    r = bus.client()
    con = db()
    last_id = "$"
    last_report = time.time()
    print("[paper_trader] listening on 'signals' (paper only)", flush=True)
    while True:
        resp = await r.xread({"signals": last_id}, block=5000, count=100)
        for _, entries in resp or []:
            for entry_id, fields in entries:
                last_id = entry_id
                s = bus.decode(fields)
                book = await r.hgetall(f"book:{s['asset']}") if s.get("asset") else {}
                key = "ask" if s["side"] == "BUY" else "bid"
                our = float(book[key]) if key in book else None
                slip = (our - s["price"]) if our is not None else None
                if slip is not None and s["side"] == "SELL":
                    slip = -slip  # selling lower than the whale is worse
                lag = time.time() - (s.get("trade_ts") or s["ts"])
                con.execute(
                    "INSERT INTO paper_trades (ts,wallet,tracked,asset,side,title,outcome,"
                    "whale_price,our_price,slippage,whale_usd,lag_s) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (time.time(), s["wallet"], int(s["tracked"]), s["asset"], s["side"],
                     s["title"], s["outcome"], s["price"], our, slip, s["usd"], lag),
                )
                con.commit()
        if time.time() - last_report > 60:
            last_report = time.time()
            n, avg_slip, avg_lag = con.execute(
                "SELECT COUNT(*), AVG(slippage), AVG(lag_s) FROM paper_trades").fetchone()
            print(f"[paper_trader] trades={n} avg_slippage={avg_slip} avg_lag_s={avg_lag}", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
