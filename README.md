# Hive

Paper-only research engine for Mae's multi-AI crypto process. Backtests and paper trading go through one package, `hive/`. The engine does not place live orders and does not read exchange API keys.

Hive installs on Python 3.13, 3.12, or 3.11. Python 3.14 is a last resort. Python 3.15 is not supported: a dependency has no Windows wheel there and the source build fails.

To run the paper desk on your own computer, follow [docs/RUN_HIVE.md](docs/RUN_HIVE.md). On Windows, double-click `start-hive.bat`. On macOS or Linux, run `./start-hive.sh`.

`backtest.py` and `strategy_backtester.py` are **deprecated**. They remain in the tree as history. Do not use them for new results: they fill on the signal bar's close and count slippage twice. The replacement is `hive backtest`.

Research notes and the preserved uploads are indexed in [docs/HIVE_REVIEW.md](docs/HIVE_REVIEW.md) and [INVENTORY.md](INVENTORY.md). `sources/` and `archive/` are read-only history.

The end-to-end workflow is documented in [docs/HIVE_WORKFLOW.md](docs/HIVE_WORKFLOW.md), the platform and paper-simulation plan is in [docs/HIVE_PLATFORM_PLAN.md](docs/HIVE_PLATFORM_PLAN.md), and the dashboard requirements are in [docs/HIVE_DASHBOARD_SPEC.md](docs/HIVE_DASHBOARD_SPEC.md). Mobile handoff helpers live under [`tools/mobile/`](tools/mobile/); they do not contain credentials or share links.

## Quickstart

```bash
pip install -e ".[dev]"
pytest
```

Baseline backtest on the preserved QQQ hourly file, base costs and stressed costs:

```bash
hive backtest \
  --csv sources/manus/hive-grok-quant-research-bundle/data/qqq_2y_hourly.csv \
  --symbol QQQ --market equity --timeframe 1h --costs both
```

Chronological train / validation / test, then rolling folds. The stop multiple is chosen on the training window only:

```bash
hive walkforward \
  --csv sources/manus/hive-grok-quant-research-bundle/data/qqq_2y_hourly.csv \
  --symbol QQQ --market equity --timeframe 1h
```

Replay that file through the same engine and write a ledger:

```bash
hive paper --replay sources/manus/hive-grok-quant-research-bundle/data/qqq_2y_hourly.csv \
  --symbol QQQ --market equity --ledger data/ledger.sqlite
```

Read-only API on the seeded demo ledger (no market data required):

```bash
hive serve --demo
```

The real paper ledger, with candles from the `hive data pull` cache:

```bash
hive serve --ledger data/ledger.sqlite
```

Leave that running, and in another terminal keep the paper book updated after every closed hour:

```bash
hive paper --loop --symbols BTC/USD,ETH/USD,SOL/USD --timeframe 1h --venue coinbaseexchange --ledger data/ledger.sqlite
```

That loop is paper-only. It does not read API keys. Notes go to `logs/paper.log`. Pause new trades with `hive kill --ledger data/ledger.sqlite`.

The process binds to `127.0.0.1:8000`. Endpoint shapes are in [docs/API.md](docs/API.md). The dashboard in [`dashboard/`](dashboard/README.md) reads that API (`VITE_HIVE_MODE=live`) or a seeded copy of the same JSON. The Phase 1 numbers are in [docs/PHASE1_RESULTS.md](docs/PHASE1_RESULTS.md) and `results/phase1/summary.json`.

Public candles, still with no API key:

```bash
hive data pull --venue coinbaseexchange --symbols BTC/USD,ETH/USD,SOL/USD --timeframes 1h,6h,1d
hive paper --once --symbol BTC/USD --timeframe 1h --venue coinbaseexchange
```

Manual killswitch (blocks new paper entries; exits still run):

```bash
hive kill --ledger data/ledger.sqlite
hive unkill --ledger data/ledger.sqlite
```

`hive phase1` rewrites `results/phase1/summary.json`. It will try a public Coinbase pull unless you pass `--no-network`.

## Baseline rules

These are the defaults in `hive.config.mae_config`. They are long-only.

- Signals use a completed bar. The fill is the next bar's open.
- Trend: EMA50 above EMA200 and close above EMA50.
- Momentum: ROC(10) > 0, RSI(14) between 50 and 70, and a close-to-close move greater than 0.8×ATR(14).
- Volume at least 1.2× its 20-bar average.
- ATR/close between 0.2% and 5%, or the entry is skipped. A close above 5% is also an exit.
- Stop at entry − 2×ATR from the signal bar. The stop is checked on the entry bar. After the bar closes, the stop ratchets to the high since entry minus 2×ATR and never moves down. Time exit at 40 bars. Exit when ROC ≤ 0 or close falls below EMA50.
- Risk 0.5% of equity at the stop (configurable up to 1%). One position, no pyramiding.
- Daily loss halt at 3% of that UTC day's starting equity. Manual killswitch.
- Base costs are 3 bps commission and 2 bps slippage. Stressed costs are 10 bps and 5 bps. Slippage is applied once, inside the fill price.
- Every run reports buy-and-hold on the same bars, plus Sharpe scaled to the bar size (`sqrt(24×365)` for 1h crypto, `sqrt(6×365)` for 4h crypto, `sqrt(7×252)` for these equity hourly files).

Trend, momentum, and breakout+volume vote. A long needs the hard filters above and at least 60% weighted agreement. New indicators (MACD, ADX, squeeze, supertrend, stochastic RSI, OBV, VWAP) feed voters that stay at weight 0. Kronos and Grok are stub interfaces, also at weight 0, and are only shown history through the completed signal bar. A non-zero weight can be *recorded* with `Store.propose_weight` only when the evidence run is validation, test, or walk-forward out of sample. Phase 1 does not accept any of those proposals.

| Voter | Owner | Weight |
|---|---|---|
| Trend | Manus (orchestrator) | 1 |
| Momentum | Claude (reviewer) | 1 |
| Breakout + volume | Copilot (feeds) | 1 |
| MACD, ADX, squeeze, supertrend, stoch RSI, OBV, VWAP | Cursor (engine) | 0 |
| Kronos | Kronos (forecaster) | 0 |
| Grok sentiment | Grok (narrator) | 0 |

`hive backtest --profile manus_sma` replays the published QQQ 20/80 engine, including its choice not to test the stop on the entry bar, so that file's totals can be checked. It is not the baseline.

## Layout

```
hive/data          CSV load, resample, public ccxt (Kraken or Coinbase only)
hive/indicators    causal indicators
hive/signals       voters, 60% consensus, Kronos and Grok stubs
hive/engine        backtest and walk-forward
hive/paper         book-walk fills, or stressed slippage when there is no book
hive/ledger        SQLite: runs, orders, trades, votes, equity, risk, positions
hive/api           read-only FastAPI
```

Tests live in `tests/` and do not use the network. They read the repo CSVs and in-memory fixtures.
