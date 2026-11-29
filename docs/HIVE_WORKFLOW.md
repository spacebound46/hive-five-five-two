# Hive workflow

Hive is a research-only, paper-trading system. Its job is to ingest public market data, calculate causal indicators and signals on completed bars, simulate paper fills, persist an auditable ledger, and expose the resulting state through a local dashboard. It must not place, modify, cancel, or route live orders.

## End-to-end flow

```text
public market data
    -> data quality gate
    -> completed-bar snapshot
    -> indicators and signal voters
    -> regime / signal / volatility / correlation analysis
    -> volatility-scaled paper intent
    -> modeled paper fill
    -> SQLite ledger and audit journal
    -> read-only API
    -> dashboard and research report
```

The current repository implements this flow through `hive/data`, `hive/indicators`, `hive/signals`, `hive/engine`, `hive/paper`, `hive/ledger`, and `hive/api`. The command-line entry point is `hive`, and the dashboard lives under `dashboard/`.

## Research universe

The technology ETF basket is:

```text
QQQ, XLK, SMH, IGV, SOXX, VGT, FDN, CIBR
```

The crypto research set is:

```text
BTC-USD, ETH-USD, SOL-USD
```

The repository's existing paper loop currently focuses on BTC/USD, ETH/USD, and SOL/USD. The ETF basket should be added through a separate, documented equity data adapter rather than silently mixing ETF and crypto data conventions.

## Required data discipline

Every research run records the source, retrieval time, observed bar time, timezone, frequency, adjustment basis, and whether the latest bar is complete. Incomplete, stale, missing, or invalid data must be surfaced as warnings and must not be converted into false precision.

The default strategy convention is causal: a signal is calculated after a bar closes and a paper fill is modeled on the next bar's open. Costs, spread, and slippage assumptions are explicit. Backtests must keep training, validation, and test periods chronological; parameter selection must not use the final evaluation period.

## Risk and portfolio state

Hive reports regime, signal, volatility, portfolio heat, volatility-scaled exposure, correlation, changes since the previous run, data quality, modeled costs, sparse-trade context, and out-of-sample limitations. The current baseline includes a daily loss halt, one-position/no-pyramiding behavior, ATR-based stop logic, and a manual paper killswitch. These are research controls, not guarantees.

The ledger should remain the source of truth for paper positions, simulated fills, equity, risk events, voter decisions, and run metadata. The API and dashboard are read-only views over that ledger.

## Backtest to paper progression

1. Run a deterministic historical backtest on a frozen configuration.
2. Add fees, spread, and slippage assumptions and retain the assumptions with the result.
3. Run chronological walk-forward folds and reserve an untouched out-of-sample period.
4. Replay the same strategy through the paper-fill engine and compare paper results with the backtest's historical range.
5. Run the paper loop after each newly completed bar and append a research snapshot.
6. Review data-quality warnings, costs, drawdown, exposure, correlations, trade count, and execution differences before changing the strategy.

"Real-time backtesting" is better described as live-data paper simulation. New observations arrive over time, but future information is never available to the past portion of a backtest.

## AI team boundary

AI agents may review data quality, calculate research summaries, compare runs, inspect trade logs, propose hypotheses, and write reports. Agent outputs must be recorded with a run ID, source snapshot, prompt or skill version, and result status. No agent is permitted to call a live brokerage or exchange order endpoint.

A safe refinement loop is:

```text
trace -> rubric review -> proposed skill change -> replay -> out-of-sample check -> human review
```

A safe pipeline is:

```text
ingest -> validate -> calculate -> paper ledger -> report
```

Refinement can improve research instructions and diagnostics; it must not bypass the data-quality gate or the paper-only boundary.

## Platform layer

The preferred architecture is to keep Hive as the orchestration, ledger, risk, and dashboard layer while using a backtesting engine such as LEAN/QuantConnect for multi-asset historical tests. A brokerage or paper provider can be evaluated later as an independent paper-simulation comparison, not as the first backtest engine.

E*TRADE and OANDA expose APIs with capabilities that include market data and order operations, so they are not required for the research-only prototype. If a future read-only adapter is added, it must be unable to submit orders by design and must store any credentials outside the repository.

## Current repository entry points

- `hive backtest` — baseline historical testing.
- `hive walkforward` — chronological train/validation/test and rolling folds.
- `hive paper --replay` — deterministic replay into a paper ledger.
- `hive paper --loop` — completed-bar paper loop.
- `hive serve --demo` — read-only API over the seeded demo ledger.
- `hive serve --ledger ...` — read-only API over a real paper ledger.
- `start-hive.ps1`, `start-hive.bat`, `start-hive.sh` — platform launchers.
- `kill-hive.*` and `unkill-hive.*` — paper-entry killswitch controls.
- `dashboard/` — dashboard client.
- `tests/` — offline test suite.

## Hard stop

Never place or simulate a claim that a paper result is a forecast. Never claim that indicators establish future performance. Preserve the required footer in all reports:

> Research-only; not investment advice; historical backtests do not establish future performance.
