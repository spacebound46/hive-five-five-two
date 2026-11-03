# Hive: review of Mae's uploads and build plan

*Prepared Nov 3, 2026, from 124 uploaded files (46 unique). Research and paper trading only. Nothing in this repo places live orders.*

## 1. What Mae has

| # | Piece | Built by | What it is | Status |
|---|---|---|---|---|
| 1 | `sources/manus/hive-grok-quant-research-bundle` | **Manus**: its Windows output path shows `...\Manus\2026-11-02\...`, and the README contains a "Grok orchestration contract" | QQQ + 8-ETF tech-basket momentum research. Scripts: `qqq_momentum_backtest.py`, `qqq_momentum_variants.py`, `tech_basket_research.py`, `tech_basket_walkforward.py`, `analyze_trade_logs.py`. Also 9 hourly CSVs, 23 result files, reports, 6 HTML slides, and the `hive-tech-momentum-orchestration` skill | Most rigorous piece. Equities, not crypto |
| 2 | `sources/manus/qqq-momentum-demo-bundle` | Manus | Earlier, smaller cut of #1: demo report, base and stressed results, data | Superseded by #1 |
| 3 | `sources/manus/qqq-strategy-review-horizon-bundle` | Manus, reviewing a strategy Mae first prompted in **Horizon 1.0 Max** (screenshot included) | backtesting.py implementation of Mae's ROC/EMA/ATR momentum idea, a written strategy review, the `qqq-momentum-backtesting` skill, and a nested `horizon_backtest_bundle.zip` | Strategy is about flat after costs |
| 4 | `sources/manus/crypto-research-indicator-bot-starter` | Probably Manus (same style and safety language) | `indicator_bot.py` (crypto trend/breakout signals, execution disabled), `crypto_collaboration_architecture.md` (multi-AI lanes), config, README. Includes a screenshot of the @rugikk X article on running PUMPFUN/Solana terminals with Claude, kept as inspiration | Only crypto-native strategy code |
| 5 | `sources/unattributed/polymarket-whale-copytrade-hive` | Not stated in the files. Most likely Claude or Copilot | Dockerized multi-agent system on a Redis Streams bus: market feed, wallet scanner, conviction scorer, risk agent with veto, paper executor, SQLite, FastAPI "hive" dashboard with a killswitch, and tests | Best agent architecture and dashboard. Weakest edge evidence |
| 6 | `archive/multi_ai_hive_starter` (already in the repo) | Probably ChatGPT; it mentions a "ChatGPT subscription" adapter | `hive.py` routes tasks to CLI tools: code to Claude, research to Gemini, everything else to Grok | Routing only, no trading logic |
| 7 | Repo root, from before these uploads | Earlier repo work | Kronos forecasting, `indicators.py`, `signal_generator.py` (consensus), `strategies.py`, `backtest.py`, `strategy_backtester.py`, visualizers | Broadest indicator and signal library |
| 8 | Copilot `hive.zip` (chat notes only) | **Copilot** | Binance.US feed with a simulated fallback, paper engine with a 3% daily-loss halt, a 6-agent roster, `dashboard.html` | **The code was not uploaded.** Ask for it again |
| 9 | Chat critiques | Pasted AI replies | Whale-README critique; critique of an EMA+RSI+MACD Binance USD-M futures bot | See `chat-notes/` |
| 10 | Grok | **Grok** | Voice of `market_commentary.py` (xAI `grok-3-mini`, opt-in, descriptive only) and the default route in the starter | Narrator/analyst role |
| — | Not trading code | — | Grok Bot desktop installer (.exe), a 40 s video (.mov), skill-creator reference PDFs, and an off-topic feedback-triage example skill | See BINARIES.md and MEDIA.md |

**Vibe and Cursor.** Nothing in the uploads is clearly theirs. Cursor is the IDE where the repo code is built and maintained.

## 2. Mae's trading principles

These appear consistently across Manus's skills, her Horizon prompt, the indicator bot and the critiques. Hive should enforce them in code, not just in docs.

1. **Research and paper first. No live orders** until a separately reviewed and explicitly approved execution layer exists. The required progression is self-test → backtest → paper → testnet → minimal real money.
2. **No look-ahead.** Signals come from completed bars only, and fills happen at the **next bar's open**.
3. **Trend filter:** EMA50 > EMA200, and price above the fast MA.
4. **Momentum confirmation:** ROC > 0 and/or RSI between 50 and 70.
5. **Volatility sanity:** an ATR filter (ATR/close between 0.2% and 5%) and a move greater than 0.8×ATR.
6. **Volume confirmation:** volume at least 1.2× its 20-bar average.
7. **ATR stops that never loosen:** 2×ATR initial stop, a trailing stop, a 2–3×ATR target, and a time exit.
8. **Fixed-fractional risk** of 0.5–1% of equity per trade, with an allocation cap and no pyramiding.
9. **Honest costs:** a base case (3 bps commission + 2 bps slippage) **and** a stressed case (10 + 5 bps).
10. **Always benchmark against buy-and-hold.**
11. **Chronological train/validation/test.** Parameters are chosen without looking at the test results.
12. **Guardrails:** risk-agent veto, killswitch, daily-loss halt, staleness and spread checks, exposure caps.
13. **Adversarial review:** one AI's job is to try to break every result.
14. **US-legal venues only.** Mae is in Rome, GA.

## 3. Overlaps and conflicts

| Area | Competing pieces | Conflict | Decision |
|---|---|---|---|
| Backtester | Repo `backtest.py` and `strategy_backtester.py`; Manus `qqq_momentum_backtest.py` (custom); Manus Horizon (backtesting.py); `tech_basket_research.py`; Copilot `engine.py` (missing) | Five engines with different fill timing and cost models | **One canonical engine** (§4) |
| Fill timing | Repo engines fill at the **signal bar's close**; Manus fills at the **next bar's open** | Repo engines are optimistic and break principle 2 | Use the next-bar-open convention |
| Costs | Repo: 0.1% fee + 0.05% slippage, applied twice (adjusted price **and** a separate slippage cost). Manus: 3+2 bps base, 10+5 bps stressed | Slippage is counted twice in the repo | Use Manus's cost model with both base and stressed scenarios |
| MA pairs | 20/80 (Manus QQQ), 10/40, 50/200, 20/50 (Copilot), EMA20/50/200 (indicator bot) | Many variants were tried on the same 2-year sample, so there's a data-snooping risk | Freeze one trend definition (EMA50 > EMA200) and validate it out of sample |
| Agent bus | Whale hive: Redis Streams + Docker. Copilot: in-process agents. Starter: CLI routing | Different runtimes | Use the whale hive's bus pattern and keep the starter's routing idea for AI tasks |
| Dashboard | Whale hive FastAPI + honey theme; Copilot `dashboard.html` (missing); Manus HTML slides | — | Build on the whale hive's FastAPI and theme |
| Orchestrator | Manus's README makes **Grok** the research orchestrator. Mae wants **Manus** as maestro | Role naming | Manus plans and delegates. Grok narrates and reviews (§5) |
| Asset class | Manus research is QQQ/ETFs; indicator bot and Copilot are crypto; whale hive is Polymarket | Three markets | Crypto spot is the target. The ETF code becomes the validation harness for the engine |

## 4. Canonical engine

- **Backtest core.** Base it on **Manus `qqq_momentum_backtest.py` / `tech_basket_research.py`**. They have the right conventions: completed-bar signals, next-open fills, gap-through stop handling, conservative intrabar handling, MAE/MFE, and whole-unit sizing. Generalize them into a single `hive/engine/backtest.py` and add:
  - fractional crypto sizing
  - 24/7 bars (annualize with `sqrt(365*24)` for hourly crypto)
  - the stressed-cost switch
- **Indicators.** Use repo `indicators.py`, which is the broadest library. Port in Manus's ATR, ROC, MAE/MFE and the indicator bot's rule set.
- **Signals and consensus.** Use repo `signal_generator.py` `SignalBatch.get_consensus(min_agreement=0.6)` as the voting layer.
- **Walk-forward.** Use Manus `tech_basket_walkforward.py` for its design, after fixing its bugs (§6).
- **Retire** repo `backtest.py` and `strategy_backtester.py` as engines. Keep them for reference until their tests are ported.
- **Paper runtime.** Use the whale hive's agent and bus pattern: risk veto, killswitch, SQLite ledger, slippage and lag logging.

## 5. AI role map

| AI | Role in Hive | Concretely owns |
|---|---|---|
| **Manus: Maestro** | Orchestrator, planner, idea generator | Breaks goals into tasks and delegates them. Writes research plans and specs. Owns the experiment registry (what was tested, on which split, with which result). Packages repeatable workflows as skills. Signs off on promoting a phase |
| **Grok: Analyst and narrator** | Market context and commentary; red team on narratives | `market_commentary.py`: descriptive market notes, X/news sentiment as a *feature* that is logged and not traded on until validated, and daily briefings on the dashboard |
| **Claude: Engineer and adversarial reviewer** | Code quality plus the "try to break it" lane | Reviews every strategy for look-ahead, overfitting and cost realism. Writes tests. Runs the adversarial-reviewer lane from Manus's crypto architecture doc |
| **Cursor: Builder** | Repo and IDE agent | Implements the canonical engine, refactors, keeps CI green, wires modules together |
| **Copilot: Execution and infrastructure** | Paper exchange adapter, feeds, ops | `feed.py`, the paper `engine.py`, the daily-loss halt, Docker/uvicorn plumbing. It already designed these; re-upload its `hive.zip` |
| **Vibe: Dashboard and UX** | Visual design | The "make 'em gawk" dashboard: theme, motion, layout, and shareable panels. Builds on the whale hive's honey/wax theme |
| **Kronos: Forecaster (model, not chat AI)** | One voter in the signal consensus | Forecasts the next N candles. It gets a vote only when the forecast was generated walk-forward from data up to bar *t* |
| **Jarvis / Grok Bot** | Chief of staff | Keeps files preserved in the repo, reviews deliverables, coordinates between the AIs |

## 6. Top issues found

**Bugs and look-ahead bias**

1. **Repo engines fill on the signal bar's close** (`backtest.py`, `strategy_backtester.py`). That is the same-bar price the signal used, which is optimistic. Slippage is also double-counted.
2. **Kronos signal look-ahead.** `create_ai_signal_function` slices a prediction frame by bar index and measures the trend from the first to the last forecast row. Unless forecasts are regenerated at each bar from past data only, that is future information. Its closure state also isn't reset between runs.
3. **`tech_basket_research.py` cross gating.** A 50/200 cross is a one-bar event, but entries only fire when the cross happened on the bar just before the final bar of a day or week. Crosses on any other bar are silently dropped, so the strategy trades only a handful of times. `tech_basket_walkforward.py` reuses this function, so the bug carries into the walk-forward.
4. **Daily signal with hourly ATR stops.** Entries fill near the day's close, with a 2.5×ATR(20) stop computed on hourly bars, which is far too tight for a daily holding. In `full_daily_trade_logs.csv` most losers were stopped or gap-stopped at the next morning's open (IGV, SOXX, VGT, FDN).
5. **Walk-forward rewarm.** Each split recomputes MA200 from scratch, so the validation and test windows produce only 1–2 trades. The selected 2.0×ATR stop and its −0.15% test result are statistically meaningless. Pass in prior history for indicator warm-up and trade only inside the split.
6. **Manus `qqq_momentum_backtest.py`** doesn't check the stop on the entry bar itself.
7. **Horizon bundle `yfinance_run.txt`** shows a `ValueError` crash on the yfinance download path. The local CSV path works.
8. **Inconsistent buy-and-hold figures:** +41.81% on 3,478 bars vs +30.78% on the 3,487-bar CSV. The second file appears to have different bars or adjustments. Reconcile them before quoting either number.
9. **Sharpe annualization** uses `sqrt(252×6.5)`, but the data has 7 bars per day. Minor for ETFs and wrong for 24/7 crypto.
10. **Bundle README path mismatch:** commands point to `data/tech_basket_data`, but the CSVs sit directly in `data/`.

**Overfitting and evidence**

11. The best stop (1.5×ATR) was picked on the full sample, which is selection-biased; the bundle itself admits this.
12. Results so far: **no active variant beats buy-and-hold.**

| Variant | Return |
|---|---|
| QQQ 20/80 | −2.02% (185 trades) |
| 20/80 under stressed costs | −28.88% |
| 10/40 | −13.49% |
| RSI20 | +2.57% |
| 50/200 | +3.43% |
| Horizon | −0.23% (PF 1.04, with commissions at 2.9% of capital) |
| **Buy-and-hold** | **+41.81%** |

The basket's "daily +11.16%" result is concentrated in SMH. **There is no proven edge yet.**

13. The whale hive's conviction weights and thresholds are untuned. Paper fills at full size at best ask/bid are optimistic, and positions in resolved markets never auto-exit.

**Unsafe live defaults and jurisdiction**

14. **Binance.com and USD-M futures are not available to US retail, and Binance.US has no futures.** The EMA+RSI+MACD futures bot can't legally run for Mae. Copilot's Binance.US *spot* feed is fine for data and paper trading. **Polymarket's** main exchange has restricted US users; its US access is through a separate CFTC-regulated venue. Check eligibility before any live use. **Bybit** is also not available to US residents.
15. **The whale dashboard killswitch** relies on `DASH_TOKEN` and binds to 127.0.0.1. Keep it local-only and never expose it publicly with a default token.
16. **Keys:** `market_commentary.py` reads `XAI_API_KEY`/`GROK_API_KEY` from the environment. Keep `.env` gitignored (it already is), and never give an AI exchange keys with withdrawal rights.

## 7. Architecture

```
          ┌──────────────── Manus (maestro): plans, delegates, experiment registry ───────────────┐
          │                                                                                        │
[1] DATA FEED ──► [2] INDICATORS ──► [3] SIGNAL VOTERS ──► [4] CONSENSUS ──► [5] RISK VETO ──► [6] PAPER EXECUTION ──► [7] LEDGER ──► [8] DASHBOARD
 Binance.US/      repo indicators.py  • Trend (EMA50>200)   SignalBatch       killswitch,         next-bar-open fills,    SQLite/      FastAPI + WS
 Coinbase/Kraken  + Manus ATR/ROC     • Momentum (ROC,RSI)  .get_consensus    daily-loss 3%,      walk book depth,        Parquet      honey theme
 spot (ccxt,      + MAE/MFE           • Breakout+volume     (≥60% agree,      0.5–1% risk/trade,  base+stressed costs,                (Vibe)
 read-only),      completed bars only   (indicator_bot)      strength-        exposure cap,       ATR stop never                       Grok briefing
 Redis Streams                        • Kronos forecast     weighted)         staleness/spread,   loosens, time exit                   panel
 bus; simulated                         (walk-forward only)                   US-venue check
 fallback LABELED                     • Grok sentiment
                                        (logged, 0 weight
                                        until validated)
          │                                                                                        │
          └── Claude: adversarial review + tests on every change │ Cursor: builds │ Copilot: feeds/exec infra ┘

Backtest mode replays [1] from CSV/Parquet through the same [2]–[7] code, so backtest and paper share one engine.
```

- **Where Kronos fits:** it is one voter at [3]. It must be fed only data up to bar *t*, and its vote weight should be earned through walk-forward accuracy, not assumed.
- **Polymarket whale copy-trading** stays a separate research lane on the same bus. It reuses [5]–[8] and feeds the dashboard as a second strategy tab.

**Dashboard pitch (for the "make 'em gawk" ask).** Start from the whale hive's FastAPI and honey/wax theme. Panels:
- an animated honeycomb, one cell per agent, glowing when that agent votes
- consensus meter
- equity vs buy-and-hold line
- risk-veto feed with reasons
- killswitch
- trade tape with MAE/MFE
- Grok's daily brief

Every panel shows a **PAPER / SIMULATED** badge. Make it exportable as a shareable card for X.

## 8. Phased plan (backtest and paper only)

| Phase | Goal | Done when |
|---|---|---|
| 0. Preserve | Commit this staged tree; release the binaries | Every upload is accounted for in INVENTORY.md |
| 1. One engine | Build `hive/engine` from Manus conventions; fix bugs 1–6 and 9; port repo indicators and consensus | Unit tests pass. Replaying the Manus QQQ base case gives the same result (±rounding), with next-bar fills |
| 2. Crypto data | Read-only ccxt pulls of BTC/ETH spot (Binance.US / Coinbase / Kraken) to Parquet, hourly + daily; data validation | 2+ years of clean bars, gaps reported |
| 3. Honest research | Run principles 3–9 on crypto with one frozen parameter set; train/validation/test with warm-up history; stressed costs; buy-and-hold benchmark; Claude adversarial review | A report separating facts, assumptions and limitations. Go/no-go per strategy |
| 4. Kronos voter | Walk-forward Kronos forecasts; measure hit rate; set its vote weight | Kronos beats a naive forecast out of sample, or gets weight 0 |
| 5. Paper runtime | Bus + agents + risk veto + paper executor (book-depth fills) + dashboard v1 | It runs 24/7 for **at least 2–4 weeks** with no crashes and logs slippage and lag |
| 6. Dashboard v2 | Vibe polish, share cards, Grok briefings | Mae signs off on the look |
| 7. (Not started) Live | Only after a separate design review, testnet, a US-legal venue, no-withdrawal API keys, tiny size, and Mae's explicit approval | Out of scope for now |

## 9. Missing items to request

- Copilot's `hive.zip` (`feed.py`, `engine.py`, `agents.py`, `dashboard.html`, `server.py`)
- The EMA+RSI+MACD futures bot code (only the critique was pasted)
- Who built the whale copy-trade hive
- Anything from Vibe
