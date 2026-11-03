# Hive — Steps 1-2 (data, signals, conviction, risk veto, paper execution)

Agents (all talk through Redis Streams, no direct calls):
- market_feed    → top Polymarket markets + live order books (Gamma + CLOB websocket)
- wallet_scanner → public trade feed, wallet stats, whale signals, PnL ranking → watchlist
- paper_trader   → records what a copy trade would have cost (slippage + lag). NO real orders.

## Run
    cp .env.example .env
    docker compose up --build

## Check results (after a few hours)
    sqlite3 data/hive.db "SELECT COUNT(*), AVG(slippage), AVG(lag_s) FROM paper_trades;"
    sqlite3 data/hive.db "SELECT title, outcome, side, whale_price, our_price, slippage FROM paper_trades ORDER BY id DESC LIMIT 20;"

## Decision rule before building more
If average slippage eats most of the typical whale edge, copy trading will not work
at your size/latency. Fix or abandon before adding execution.

## Next steps
2. conviction scorer + risk agent (veto)   3. speed-arb agent   4. dashboard   5. live execution (py-clob-client-v2)

Untested against the live APIs (built offline). Field names are read defensively; expect to adjust.


## Step 2 flow
signals -> conviction_scorer (0-100 score) -> proposals -> risk_agent (VETO) -> orders -> paper_executor -> fills/positions/PnL

- Risk limits live in .env (position %, exposure %, daily loss, spread, slippage, stop-loss).
- Emergency stop:   docker compose exec redis redis-cli set killswitch 1     (resume: del killswitch)
- See why trades are blocked: docker compose exec redis redis-cli hgetall veto_counts
- Results: sqlite3 data/hive.db "SELECT * FROM fills ORDER BY id DESC LIMIT 20;"
- Total paper PnL: docker compose exec redis redis-cli get pnl:total
- Offline logic test: pip install fakeredis redis && python -m tests.smoke_step2

Known gaps: resolved markets (no bids) won't auto-exit yet; fills assume full size at best ask/bid (optimistic);
score weights are first-guess and need tuning against paper results.

## Step 3: dashboard
    docker compose up --build        # then open http://localhost:8080
- Hive of agent cells (lit = reporting in), paper P&L, open positions, live feed, funnel, block reasons.
- "Pause new buys" sets the killswitch. Exits and stop-losses keep running.
- Bound to 127.0.0.1 only. To use it from your phone, put it behind Tailscale or an SSH tunnel
  (ssh -L 8080:localhost:8080 you@server). If you ever expose the port, set DASH_TOKEN in .env first.
