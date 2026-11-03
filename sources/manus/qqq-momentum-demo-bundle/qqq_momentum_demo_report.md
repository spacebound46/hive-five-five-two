# QQQ momentum backtesting demo

## Strategy review: hourly breakout plus trend filter

This is a research-only demonstration of the `qqq-momentum-backtesting` workflow. It does not place or route live orders.

## Execution summary

The demo downloaded two years of QQQ hourly OHLCV through `yfinance`, using adjusted prices (`auto_adjust=True`), regular-session data only (`prepost=False`), and UTC timestamps. The saved dataset contains 3,478 hourly bars covering 2024-10-31 through 2026-10-30.

The example rule is long-only and non-pyramiding. It enters on the next bar open when the completed bar closes above its prior hourly high and the 20-hour moving average is above the 80-hour moving average. It exits on the next bar open when the trend filter reverses or price closes below the fast average. It also uses a 2.5×ATR initial stop, risks up to 1% of current equity per trade, caps allocation at 100%, rounds down to whole shares, and models costs on both sides. The base case uses 0.03% commission and 0.02% slippage per side.

The download-path test was followed by a rerun against the exact saved CSV. The base metrics matched exactly, demonstrating data-path reproducibility after the environment was placed in a consistent interpreter context.

## Observed examples

### 1. Base case: realistic base costs

Starting with $100,000, the strategy finished at $97,975.81, for a total return of **−2.02%** and CAGR of **−1.02%**. Maximum drawdown was **−15.26%**, annualized volatility was 7.56%, Sharpe was −0.09, Sortino was −0.07, and profit factor was 1.06. There were 185 trades, a 39.46% win rate, $13.73 average expectancy per trade, and approximately 304.3 times starting equity in cumulative traded notional.

The useful lesson is that a rule can show a profit factor slightly above 1 while still failing to produce a positive portfolio return after sizing, costs, and drawdowns.

### 2. Cost stress: 0.10% commission and 0.05% slippage per side

Keeping the data and parameters fixed but increasing costs reduced final equity to $71,120.89. Total return became **−28.88%**, maximum drawdown **−31.29%**, Sharpe **−2.00**, profit factor **0.69**, and expectancy **−$84.79 per trade**.

This is a strong turnover warning. The strategy trades frequently enough that execution assumptions materially change the conclusion. Any future version should test broker-specific fees, spread assumptions, market-impact estimates, and less aggressive signal frequency.

### 3. Parameter perturbation: 10/40 averages

Changing only the moving-average pair from 20/80 to 10/40 produced 204 trades and final equity of $86,507.44 under the base cost assumptions. Total return was **−13.49%**, maximum drawdown **−19.01%**, Sharpe **−0.93**, and profit factor **0.81**.

The nearby parameter choice also fails. That does not prove the strategy has no viable parameter set, but it shows that the base result is not robust to this simple perturbation.

### 4. Buy-and-hold context

For context, adjusted QQQ close-to-close buy-and-hold over the same first-to-last sampled hourly prices gained **41.81%** before fees, taxes, and implementation differences. The momentum example therefore underperformed a simple passive benchmark by a wide margin in this sample.

## Risk-management flaws and research gaps

The strategy is intentionally small, but it still has important limitations. It uses one ETF and one historical sample, so regime dependence and single-asset dependence are unresolved. The stop is modeled conservatively for gaps and intrabar lows, but real fills can be worse. The regular-session hourly dataset omits overnight behavior, and the benchmark is not a full portfolio accounting comparison.

The results should not be treated as deployment evidence. Before any decision, use chronological train, validation, and test periods; walk-forward testing; a broader grid of nearby parameters evaluated without repeated test-set reuse; subperiod and volatility-regime analysis; higher and lower cost assumptions; and an independent data vendor. Add portfolio-level risk limits, liquidity checks, and explicit handling for missing bars, halts, and corporate-action discrepancies.

One operational issue was also visible during the demo: parallel shell sessions initially used different Python package contexts, causing the local rerun to fail with `numpy` missing. Installing the declared requirements and running the three CSV tests in one interpreter resolved it. Reproducible research therefore includes environment capture, not only strategy code.

## Files

- `qqq_momentum_backtest.py`: reusable research-only backtester.
- `requirements-backtest.txt`: declared Python dependencies.
- `qqq_2y_hourly.csv`: exact adjusted QQQ hourly dataset used for the local reruns.
- `yfinance_results.json`: download-path base result.
- `csv_base_results.json`: saved-CSV base result.
- `csv_stressed_cost_results.json`: stressed-cost result.
- `csv_10_40_results.json`: 10/40 parameter perturbation result.

## Conclusion

Observed fact: this particular hourly long-only example lost money in the tested sample, was much worse under stressed costs, and was inferior to buy-and-hold. Assumption: the stated signal, sizing, stop, fill, and cost conventions are a reasonable demonstration—not a claim about a production strategy. Recommendation: treat the code and outputs as a reproducible audit template, then require out-of-sample and walk-forward evidence before considering any further use.
