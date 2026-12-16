# Hive dashboard

Dark command center for the paper-only Hive ledger. There are no order buttons. The process that feeds it (`hive serve`) does not accept `POST`.

By default the page runs a seeded **DEMO DATA** book in the same JSON shape as `docs/API.md`. Those rows are illustrative. They are not a backtest and not the engine.

## Run

```bash
cd dashboard
npm install
npm run dev
```

Open http://localhost:5173. **Flow** opens the decision map: signal, consensus, risk gate, paper fill, ledger. Joins are timestamp or run-id matches. Demo motion is labeled. Press **Flow** or open `/?view=flow`.

Showcase mode cycles the hive, the decision map, the equity curve, the latest indicator prints, the paper book, and the run registry. Press **Showcase**, `S`, or open `/?showcase=1`. Arrows step, space pauses, Escape exits. `/?showcase=1&slide=equity` holds one frame (`hive`, `equity`, `prints`, `book`, `ledger`).

| Script | What it does |
| --- | --- |
| `npm run dev` | Vite dev server |
| `npm run test` | Adapter tests against the ledger shapes |
| `npm run typecheck` | `tsc --noEmit` |
| `npm run build` | Typecheck and production bundle |
| `npm run preview` | Serve the production bundle |

## Demo and the engine

| `VITE_HIVE_MODE` | Source |
| --- | --- |
| `demo` (default) | Seeded desk. The UI says **DEMO DATA**. |
| `live` | HTTP client. Base URL is `VITE_HIVE_API_BASE` (default `http://127.0.0.1:8000`). |

```bash
hive serve --demo
```

Then `VITE_HIVE_MODE=live npm run dev`. A failed live fetch shows an error and does not swap in the seed. When the engine itself is in `--demo`, the badge reads **DEMO LEDGER**.

Copy `.env.example` to `.env.local` to change the mode. `?mode=demo` forces the local seed for one session.

The client loads `GET /api/v1/snapshot`, plus `runs`, `orders`, `benchmark`, and `candles/BTC|ETH|SOL` (those are not inside the snapshot). It listens on `WS /api/v1/ws` and falls back to the SSE stream at `GET /api/v1/stream` (`event: snapshot`). Symbol paths keep the slash: `/api/v1/indicators/BTC/USD` and `/api/v1/candles/BTC/USD`.

Wire types live in [`src/types/hive.ts`](src/types/hive.ts) and follow [docs/API.md](../docs/API.md).

## What the desk shows

- Six owner cells. Manus, Claude, and Copilot carry the participating votes. Cursor, Grok, and Kronos are weight zero and drawn on probation. Agreement is long-side `weight × strength` over participating weight, against the 60% gate.
- Risk shield: killswitch, daily-loss halt, and the 3% halt limit. Nothing on this page can arm or clear them.
- Equity against the buy-and-hold marks stored on each row. The benchmark block is shown even when some of its fields are null.
- Candlesticks for BTC, ETH, and SOL from `GET /api/v1/candles/{symbol}`, with EMA50/200, ATR stop, VWAP, Bollinger/Keltner, Supertrend, and RSI/MACD/ADX panes. Entries and exits are the ledger markers. Latest prints stay on the desk.
- Vibe (Look) and Rooster (Jarvis, chief of staff) sit outside the ring as crew. They are not votes and do not move the gauge.
- Kronos and Grok are labeled stubs at weight zero. They are not live connections.
- Filled paper orders, closed trades, open positions, and the run registry with in-sample and out-of-sample badges.
- A ledger tape of vote reasons. In demo mode it is labeled DEMO DATA.
- Below the desk, the research workflow from `docs/HIVE_DASHBOARD_SPEC.md`: safety header (run id, completed bar, UTC, data source, no-orders notice), portfolio and risk, the ETF and crypto universe, correlation and changes since the prior run, the agent room, the audit trail, the architecture lab, the methodology panel, and the research-only footer. Missing inputs stay blank. They are not filled with a flat signal.
