# Critique of the Polymarket whale copy-trading "Hive" README

Code: `sources/unattributed/polymarket-whale-copytrade-hive/`

- **Status.** Steps 1–3 are built: data and wallet scanning, conviction scorer with risk veto and paper executor, and the dashboard. Steps 4–5 are not: the speed-arb agent and live execution.
- **Optimistic fills.** The paper executor assumes the full size fills at the best ask or bid. It should walk order-book depth.
- **Resolved markets don't auto-exit.** Once a market resolves there are no bids, so positions get stuck.
- **Live APIs untested.** It was built offline and field names are read defensively, so expect adjustments.
- **Weights untuned.** Conviction score weights are a first guess.
- **Decision rule.** Run paper mode for **at least a week**. Then check whether average slippage plus copy lag eats the whale's edge. If it does, copy trading doesn't work at Mae's size and latency; fix it or abandon it before adding execution.
