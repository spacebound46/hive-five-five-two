# Hive platform plan

## Recommended topology

```text
Hive dashboard
    -> research-run service
    -> LEAN / QuantConnect historical engine
    -> Hive paper-fill simulator
    -> SQLite ledger and audit log
    -> dashboard and reports
```

Hive should remain the research orchestrator and safety boundary. A backtesting engine can provide historical multi-asset modeling, while Hive owns completed-bar checks, regime and signal summaries, volatility-scaled exposure, portfolio heat, paper positions, change tracking, and auditability.

## Platform roles

### Historical engine

Use a deterministic engine for historical backtests, chronological walk-forward testing, sensitivity analysis, and out-of-sample evaluation. LEAN/QuantConnect is a candidate because its official materials describe support for multi-asset backtesting, ETFs, crypto, point-in-time data, fees, spread and slippage modeling, and paper workflows.

Official references:

- https://www.quantconnect.com/
- https://www.quantconnect.com/docs/v2/lean-cli/live-trading/brokerages/quantconnect-paper-trading

### Paper comparison adapter

A future adapter may compare Hive's own paper ledger with another paper environment. The adapter must be isolated from live order routes, label every fill as simulated, and record price-source and fill-model differences.

Alpaca's official paper-trading documentation is useful as a comparison reference because it describes real-time paper simulation for stocks, ETFs, and crypto and lists important differences from live outcomes, including market impact, latency slippage, queue position, price improvement, regulatory fees, and dividends:

- https://docs.alpaca.markets/docs/paper-trading

### Broker APIs

E*TRADE and OANDA may provide market data or account APIs, but they are not the core historical engine for Hive. E*TRADE's developer documentation describes separate sandbox and production keys and APIs that include order operations. OANDA's v20 documentation is oriented toward FX market data and trading operations.

- https://developer.etrade.com/getting-started
- https://developer.oanda.com/rest-live-v20/introduction/

These integrations are not needed for the research-only prototype. If a read-only data adapter is ever added, credentials must be held in an authorized secret store and never committed to Git.

## Paper-fill contract

A paper intent contains symbol, side, quantity, signal-bar timestamp, reference price, strategy version, and risk snapshot. A simulated fill contains the same identity plus modeled spread, slippage, fee, fill price, fill timestamp, and fill status. A fill may be rejected or partial. The model must never call a live order endpoint.

## Deployment stages

1. **Local deterministic stage:** replay preserved CSVs and run offline tests.
2. **Scheduled completed-bar stage:** process new completed bars and append snapshots.
3. **Read-only data stage:** optionally add a non-trading market-data adapter.
4. **Independent paper comparison:** compare Hive's ledger with an external simulator and explain discrepancies.

Do not move to any live-order stage as part of this research workflow.

## Validation gates

A run is reviewable only when it has a data-quality result, a fixed timezone, a completed-bar convention, explicit costs, a strategy version, a run ID, a trade count, and a clear statement of in-sample versus out-of-sample status. Missing or stale inputs must remain visible.

**Research-only; not investment advice; historical backtests do not establish future performance.**
