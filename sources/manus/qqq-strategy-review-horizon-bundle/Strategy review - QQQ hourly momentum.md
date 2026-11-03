# Strategy review: QQQ hourly momentum

## Main issues in the original prompt

1. **Ambiguous execution.** “Enter when” and “latest move” do not specify whether the signal uses the closing price or intrabar data, or whether the fill occurs at the close or next open. Using the same close for both signal and fill creates look-ahead bias. The implementation uses completed-bar signals and next-bar-open orders.
2. **No portfolio sizing rule.** A 0.5% risk limit is incomplete without a stop-distance formula, integer-share rounding, an equity basis, and a maximum notional allocation. The implementation sizes from the initial `2 × ATR` stop and caps notional exposure.
3. **Stop behavior is underspecified.** A trailing stop can be loosened accidentally, and hourly OHLC cannot reveal the order in which a stop and exit signal were touched within a bar. The code only ratchets the stop upward and lets the backtesting engine process intrabar stop data; gap-through-stop and spread assumptions still need sensitivity testing.
4. **“Improve win rate” is a dangerous objective.** Raising win rate alone can worsen expectancy by accepting small wins and large losses. Optimize risk-adjusted metrics and drawdown robustness instead.
5. **Costs are easy to understate.** Hourly QQQ results can be sensitive to spread, commission, slippage, and market-impact assumptions. The example defaults to a combined 3 bps per side; replace it with observed broker and venue costs and test a worse-cost case.

## Likely overfitting channels

- The exact values `10`, `50`, `200`, `0.8`, `2.0`, `0.5%`, and `40 bars` can all become free parameters if repeatedly tuned against the same history.
- Adding EMA, ROC, ATR, RSI, volume, volatility, time-stop, and multiple exit rules increases degrees of freedom and correlation among signals.
- Hourly data creates many observations but not necessarily independent evidence; regimes, market-hours effects, and volatility clustering can make apparent sample size misleading.
- QQQ is a single, survivorship-light instrument but still represents one market regime and one asset. A strategy that only works on QQQ is not broadly validated.
- Repeatedly looking at the test period turns it into training data. Preserve a final untouched period or use nested walk-forward testing.

## Required robustness checks

- Chronological train/validation/test split; never shuffle time series.
- Walk-forward re-estimation using only data available at each rebalance point.
- Parameter perturbation around each fixed value; look for a plateau rather than a sharp optimum.
- Costs and slippage stress cases, including at least 2x the base assumption.
- Trade-count and exposure checks; report results with and without the best few trades.
- Subperiod analysis by year, volatility regime, and market trend.
- Compare with buy-and-hold QQQ and a simple EMA trend baseline.
- Bootstrap or block-bootstrap confidence intervals for expectancy and drawdown; do not treat a single Sharpe ratio as definitive.
- Verify that all timestamps, corporate-action adjustments, regular/extended hours choices, and missing bars are documented.

## Risk-management gaps still requiring a user decision

- Whether extended-hours bars are included.
- The actual commission, spread, and slippage schedule.
- Maximum portfolio heat if other strategies are run concurrently.
- Whether a gap below the stop is filled at the open or at a simulated stop price.
- Whether the 0.5% risk limit applies to initial stop only or also to aggregate correlated positions.

## Bottom line

The revised version is a cleaner research hypothesis, not a proven improvement. It should not be traded live until it passes a pre-declared walk-forward protocol, realistic cost stress, and an untouched out-of-sample test. The supplied Python script is read-only and does not place orders.

## Observed two-year execution results

The implementation was run twice on adjusted QQQ hourly data from yfinance: once through the script's `--ticker QQQ --period 2y` download path and once against the saved local CSV. The two runs matched, covering 2024-10-31 through 2026-10-30 UTC with 3,487 hourly bars. This is an execution consistency check, not independent validation, because both runs use the same downloaded dataset.

With $100,000 starting cash and a combined 3 bps per-side commission/slippage assumption, the strategy produced a final equity of $99,766.67, a total return of -0.23%, annualized return of -0.12%, annualized volatility of 3.19%, Sharpe ratio of -0.037, Sortino ratio of -0.058, maximum drawdown of -3.95%, and Calmar ratio of -0.030. It held positions 23.57% of the time across 86 trades, with a 32.56% win rate, 1.039 profit factor, 0.012% expectancy per trade, and $2,887.01 in modeled commissions. Buy-and-hold QQQ returned 30.78% over the same sample in this run.

The result does not support a claim of improved risk-adjusted returns for this period. The low win rate is not itself the core problem—the near-one profit factor, negative expectancy after costs, negative Sharpe, and long 526-day maximum drawdown duration are more material. The modeled commissions equal roughly 2.9% of starting capital, so cost sensitivity is a first-order issue for this high-turnover hourly design. The low beta and limited exposure reduce absolute drawdown but did not compensate for the opportunity cost of remaining out of the market.

## Execution-specific risk findings

The test exposed and corrected a loader compatibility issue: the input loader normalized columns to lowercase while `backtesting.py` requires canonical `Open`, `High`, `Low`, `Close`, and `Volume` names. Both paths now execute successfully. The script still uses a combined commission parameter rather than separately modeling spread, explicit slippage, and gap-through-stop fills; those assumptions should be stressed before interpreting the results.

The 0.5% initial-stop risk target is not a guarantee of 0.5% realized loss. Gaps, next-bar execution, whole-share rounding, and intrabar ordering can produce larger losses. The strategy also limits a single position's notional exposure but does not enforce portfolio heat across concurrent strategies, correlation limits, daily loss limits, or a kill switch for stale or malformed data.

## Updated conclusion

The reproducible two-year run is presently a negative research result: it underperformed buy-and-hold QQQ and did not generate attractive risk-adjusted performance after modeled costs. Do not tune the parameters against this same sample and then treat the sample as evidence. Freeze the current specification, reserve a genuinely untouched test period, run walk-forward analysis, and test at least doubled costs and gap-sensitive stop handling before considering any further conclusion. The code remains research-only and does not place live trades.
