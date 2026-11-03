# Presentation script: QQQ hourly momentum backtest

## Slide 1 — QQQ hourly momentum backtest

This presentation summarizes a research-only backtest of hourly QQQ momentum rules. We compare moving-average and RSI-based variants with a passive adjusted QQQ buy-and-hold benchmark. Every active strategy uses the same saved dataset, next-bar execution, initial ATR stops, position sizing, commissions, and slippage.

The central result is simple: changing the momentum rule improved the active strategy modestly, but none of the tested variants came close to the passive benchmark.

## Slide 2 — Test design and execution rules

The sample contains 3,478 regular-session hourly bars from October 31, 2024 through October 30, 2026. Prices are adjusted, timestamps are UTC, and the exact downloaded CSV is reused for all comparisons.

Signals are generated from completed bars and filled at the next bar open. Each trade risks up to 1% of current equity, is capped at 100% allocation, and uses a 2.5-times-ATR initial stop. The base cost case applies 0.03% commission and 0.02% slippage per side. These assumptions are intended to reduce look-ahead and optimistic execution bias.

## Slide 3 — Passive benchmark set the bar high

The adjusted QQQ buy-and-hold benchmark gained 41.81% over the same first-to-last sampled hourly prices. A $100,000 starting balance would have grown to approximately $141,807 before taxes and implementation differences.

The original 20/80 hourly momentum strategy lost 2.02%, ending near $97,976. The active strategy therefore lagged the passive benchmark by roughly 43.83 percentage points. This is the key context for judging every parameter improvement that follows.

## Slide 4 — Parameter changes improved the active result

The faster 10/40 moving-average crossover lost 13.49%. The original 20/80 rule lost 2.02%. The RSI(20) trend filter returned 2.57%, and the slower 50/200 crossover returned 3.43%.

The slower or lower-frequency variants reduced trading activity and improved nominal performance. However, the gains are small relative to the 41.81% passive return, so they should be viewed as promising observations for further research rather than evidence of a deployable edge.

## Slide 5 — Risk and robustness

The 50/200 crossover had the best active risk profile in this sample: 3.43% return, 10.41% maximum drawdown, and a 0.25 Sharpe ratio. RSI(20) had 2.57% return, 11.89% drawdown, and a 0.19 Sharpe ratio, with only 62 trades.

The base 20/80 rule had a 15.26% drawdown and negative Sharpe. The 10/40 rule had a 19.01% drawdown and negative 0.93 Sharpe. Under stressed costs of 0.10% commission and 0.05% slippage per side, the base strategy fell to a 28.88% loss. That cost sensitivity is a major warning for hourly implementations.

## Slide 6 — Conclusion and next validation steps

The observed facts are that buy-and-hold dominated every active variant, and that slower filters improved the active result only modestly. The assumptions are the selected data source, regular-session window, fill model, and transaction-cost estimates.

Before any deployment decision, the next work should include chronological train, validation, and test splits; walk-forward testing; independent data validation; broader parameter perturbation; overnight and gap-risk analysis; and broker-specific cost stress. This code and presentation are a reproducible research template, not a live trading recommendation.
