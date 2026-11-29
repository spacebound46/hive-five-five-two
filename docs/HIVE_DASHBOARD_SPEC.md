# Hive dashboard workflow specification

The dashboard is a read-only research surface over the Hive ledger. It should make the following sections visible in every run.

## Header and safety state

Show paper-only status, the run ID, the completed-bar timestamp, timezone, data source, and a clear notice that no exchange, broker, or prediction-market orders are placed.

## Portfolio and risk

Show illustrative equity, current paper positions, cash, modeled costs, portfolio heat, volatility-scaled gross and net exposure, drawdown, daily halt state, and the number of trades behind the metrics. A small trade sample must be labeled as sparse.

## Research universe

The technology ETF basket is QQQ, XLK, SMH, IGV, SOXX, VGT, FDN, and CIBR. The crypto set is BTC-USD, ETH-USD, and SOL-USD. Each row should show regime, signal, volatility, scaled exposure, data-quality state, and change since the prior run.

## Relationships and changes

Provide a correlation view with the observation window and timestamp, plus a changes-since-prior-run view covering portfolio, signal, regime, exposure, and data-quality changes. The view should distinguish a real change from a missing-input artifact.

## Agent room

Show simulated research roles such as data quality, indicator calculation, risk review, backtest review, narrative synthesis, and audit. Record status, handoff, output, run ID, and skill/prompt version. Do not display an agent as having placed a trade.

## Audit trail

Use a chronological, append-only event list for data checks, indicator updates, signal changes, paper intents, simulated fills, risk halts, warnings, and report generation. Include enough identifiers to reconstruct a result without printing credentials.

## Architecture lab

Keep a visible comparison between skill refinement and pipeline orchestration:

```text
skill / rubric refinement -> improves instructions and evaluation traces
pipeline orchestration      -> sequences ingest, validation, calculation, and ledger stages
```

These are complementary but not interchangeable. Neither may bypass Hive's paper-only policy gate.

## Methodology panel

Keep assumptions next to results: completed bars only, UTC or explicitly disclosed timezone, costs, slippage, sparse trades, in-sample and out-of-sample windows, data freshness, and the distinction between a paper simulation and actual market execution.

## Required footer

> Research-only; not investment advice; historical backtests do not establish future performance.
