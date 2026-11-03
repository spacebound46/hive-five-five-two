# Commentary schema

A commentary artifact should contain:

1. **Observed results** — quote supplied metrics exactly.
2. **Out-of-sample interpretation** — identify train/validation/test boundaries and whether the test was untouched.
3. **Risk and cost caveats** — drawdown, Sharpe, turnover, costs, gap stops, and concentration.
4. **Data-quality warnings** — missing bars, adjusted-price basis, timezone, session choice, and sparse trade counts.
5. **Next research checks** — walk-forward expansion, independent data validation, cost sensitivity, and regime/subperiod analysis.

Do not include personalized financial advice, buy/sell/hold calls, target prices, position sizing, broker/order instructions, or claims that a backtest proves future returns. Always include: `Research-only; not investment advice; historical backtests do not establish future performance.`
