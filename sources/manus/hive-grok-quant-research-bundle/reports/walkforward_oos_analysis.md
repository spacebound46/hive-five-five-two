# Out-of-Sample Walk-Forward Analysis — Tech Basket Stop Grid

## Execution summary

The eight-ETF technology basket was evaluated with a 50/200 moving-average crossover and ATR-based initial stops. The tested stop multipliers were 1.5, 2.0, 2.5, 3.0, 3.5, and 4.0 times ATR. Signals used completed bars and next-bar execution. The corrected implementation evaluates daily or weekly signals at the final completed bar of the period. Stressed costs were 0.10% commission and 0.05% slippage per side.

The chronological split was approximately 60% train, 20% validation, and 20% test:

- Train: 2024-11-04 through 2026-01-15 UTC
- Validation: 2026-01-15 through 2026-06-10 UTC
- Test: 2026-06-10 through 2026-11-02 UTC

## Selection procedure

The training grid produced positive returns for all six candidates. Validation selected 2.0×ATR because it had the highest validation Sharpe, 2.84, among the positive-return candidates. This avoids choosing the stop solely because it had the highest test-period return.

## Validation results

| Stop | Return | Max Drawdown | Sharpe | Trades |
|---:|---:|---:|---:|---:|
| 1.5×ATR | +2.92% | −1.99% | 2.81 | 2 |
| 2.0×ATR | +2.42% | −1.62% | **2.84** | 2 |
| 2.5×ATR | +1.93% | −1.30% | 2.83 | 2 |
| 3.0×ATR | +1.61% | −1.09% | 2.83 | 2 |
| 3.5×ATR | +1.38% | −0.94% | 2.83 | 2 |
| 4.0×ATR | +1.21% | −0.82% | 2.82 | 2 |

The validation sample contained only two trades for each candidate. Therefore, the small Sharpe differences are not statistically meaningful and should not be overinterpreted.

## Untouched test results

The selected 2.0×ATR stop returned **−0.15%** on the untouched test split, with **−0.37%** maximum drawdown, **−0.69** Sharpe, and **one trade**.

For context, every candidate was negative on the test split:

| Stop | Return | Max Drawdown | Sharpe | Trades |
|---:|---:|---:|---:|---:|
| 1.5×ATR | −0.15% | −0.45% | −0.56 | 1 |
| 2.0×ATR | **−0.15%** | −0.37% | −0.69 | 1 |
| 2.5×ATR | −0.14% | −0.32% | −0.84 | 1 |
| 3.0×ATR | −0.14% | −0.29% | −0.94 | 1 |
| 3.5×ATR | −0.14% | −0.27% | −1.05 | 1 |
| 4.0×ATR | −0.14% | −0.25% | −1.15 | 1 |

The tiny return differences are not evidence that one multiplier is better. The entire test grid has only one trade per candidate, making the test effectively uninformative for statistical inference.

## Interpretation

The principal conclusion is not that 2.0×ATR failed dramatically; it is that the strategy produced too few out-of-sample trades to support a reliable conclusion. The validation-to-test degradation is consistent with regime dependence, parameter noise, and the danger of selecting among many stop values on short samples.

The full-period daily result was +11.16% under stressed costs, but that result includes the train, validation, and test periods and was driven heavily by a large SMH outlier trade. It must not be used as a substitute for the untouched test result.

The full-period weekly result was +1.68% after correcting the weekly signal timing to use the final completed bar of each week. It generated two trades and is also too sparse for strong inference.

## Recommended next tests

1. Run rolling or expanding walk-forward windows rather than one split.
2. Extend the history and add a broader, predeclared asset universe.
3. Measure true traded-notional turnover and portfolio exposure.
4. Evaluate subperiods and regime conditions.
5. Use multiple independent data sources and confirm adjustment/session conventions.
6. Reserve a final untouched holdout after all research decisions.
7. Treat the basket result as a research hypothesis, not a deployment signal.

Research-only; not investment advice; historical backtests do not establish future performance.
