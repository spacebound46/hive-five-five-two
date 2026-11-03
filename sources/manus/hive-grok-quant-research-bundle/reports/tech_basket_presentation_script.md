# Tech Basket Momentum Test — Detailed Presentation Script

## Slide 1 — Tech basket momentum test

This presentation evaluates a 50/200 moving-average crossover across eight technology ETFs: QQQ, XLK, SMH, IGV, SOXX, VGT, FDN, and CIBR.

The test uses adjusted hourly OHLCV data, final-completed-bar signal timing, next-bar execution, and stressed transaction costs of 0.10% commission plus 0.05% slippage per side.

The objective is not to prove a trading edge. It is to test whether a diversified technology basket, corrected signal timing, and chronological validation produce a robust research result.

## Slide 2 — Method: corrected timing and walk-forward design

The basket uses the same execution assumptions across all assets. Signals are calculated from completed bars and filled at the next session open. Daily and weekly signals are evaluated at the final completed bar of the respective period; the earlier first-bar weekly implementation was corrected because it missed most intraweek crossovers.

The data is split chronologically: approximately 60% for training, 20% for validation, and 20% for the untouched test period. The ATR stop grid contains 1.5, 2.0, 2.5, 3.0, 3.5, and 4.0 times ATR.

The train phase rejects unstable candidates, validation selects the multiplier, and the test phase is evaluated once without further tuning.

## Slide 3 — Stop grid: full-sample optimism versus validation selection

On the validation split, 1.5 times ATR produced a 2.92% return and 2.81 Sharpe. The 2.0 times ATR stop produced a lower 2.42% return but the highest validation Sharpe at 2.84, so 2.0 times ATR was selected.

That selected stop did not generalize strongly. On the untouched test split, 2.0 times ATR returned negative 0.15%, with a negative 0.69 Sharpe, negative 0.37% maximum drawdown, and only one trade.

This gap between validation and test performance is the most important result in the study. It shows why selecting the best full-sample stop, such as 1.5 times ATR in the original grid, would overstate confidence.

## Slide 4 — Daily versus weekly evaluation after the timing fix

With the corrected final-bar timing and the validation-selected 2.0 times ATR stop, the full-period daily evaluation returned 11.16%, with an 8.82% maximum drawdown and 0.59 Sharpe across eight portfolio trades.

The corrected weekly evaluation returned 1.68%, with a 2.34% maximum drawdown and 0.51 Sharpe across two trades.

Daily evaluation captured more intermediate trend changes, while weekly evaluation reduced activity but was too sparse to provide strong statistical evidence. The earlier weekly result with only one trade should be discarded as an implementation artifact.

The next improvement is to measure actual traded notional turnover, rather than using trade count as a turnover proxy.

## Slide 5 — Trade-log audit: MAE/MFE and sparse evidence

The per-asset logs show that performance is highly concentrated. SMH produced three trades, one winner, a 23.11 profit factor, and an average MFE of 49.27 risk units because of a very large outlier trend trade.

QQQ had two trades and a zero win rate. IGV had three trades and a zero win rate. CIBR had four trades and a zero win rate. FDN had one trade and a zero win rate. XLK, SOXX, and VGT generated no trades in the daily run.

The losing trades generally experienced MAE beyond one initial risk unit, so the stop was being crossed under the modeled path. The tiny number of trades and the SMH outlier mean the apparent positive basket return is fragile and not statistically persuasive.

## Slide 6 — Conclusion: promising research signal, not deployment evidence

The corrected daily basket produced a positive full-period result under stressed costs, and weekly timing produced a smaller positive result with less activity. However, the out-of-sample stop-selected test was negative, had one trade, and had negative Sharpe.

The observed facts support a cautious conclusion: the basket may contain useful trend-following behavior in some regimes, but this experiment does not establish a stable edge.

Next steps are broader rolling walk-forward tests, more assets and longer histories, independent data validation, actual notional turnover, sensitivity to signal and stop parameters, subperiod analysis, and a separate paper-trading phase.

This is research-only; not investment advice; historical backtests do not establish future performance.
