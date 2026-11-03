# Copilot: "hive.zip" Binance.US paper-trading engine (notes)

Source: Copilot's description of a `hive.zip` it produced. That zip is **not** among the uploaded files. The whale copy-trading zip is a different project; see `sources/unattributed/`.

| File | Role |
|---|---|
| `feed.py` | Binance.US market data feed, with a **simulated fallback** when the feed is unavailable |
| `engine.py` | Paper engine: 0.1% fees, slippage, position sizing, stop-loss/take-profit, **3% daily-loss halt** |
| `agents.py` | Agent roles (below) |
| `dashboard.html` | Dashboard with sample panels |
| Run | `uvicorn server:app --port 8000`; `HIVE_BAR_SECS=1` (1-second bars for demoing) |

Agent roles in `agents.py`:
- **Scanner** (universe and watchlist)
- **Quant**: MA 20/50 crossover
- **Macro**: volatility-based risk-off switch
- **Risk**: veto
- **Executor**: paper fills
- **Arb**: a stub that needs a Polymarket feed

Review notes:
- `HIVE_BAR_SECS=1` is a demo speed. Real signals need real bar intervals.
- The simulated fallback has to be clearly labeled on the dashboard, so simulated P&L is never mistaken for live-feed P&L.
- Binance.US spot is legal for US residents, but Georgia availability and the asset list need checking.
