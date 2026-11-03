# QQQ momentum backtesting research report

## Executive summary

This research compares hourly QQQ momentum variants against a passive buy-and-hold benchmark over 3,478 regular-session bars (2024–2026). While some active filters achieved slight nominal gains, all variants significantly underperformed the benchmark and showed extreme sensitivity to transaction costs and parameter choice.

## Performance comparison

| Strategy | Total Return | Max Drawdown | Sharpe | Trades |
|---|---|---|---|---|
| **QQQ Buy-and-Hold** | **+41.81%** | -- | -- | -- |
| 50/200 MA Crossover | +3.43% | −10.41% | 0.25 | 177 |
| RSI(20) Trend Filter | +2.57% | −11.89% | 0.19 | 62 |
| 20/80 MA (Base) | −2.02% | −15.26% | −0.09 | 185 |
| 10/40 MA Crossover | −13.49% | −19.01% | −0.93 | 204 |

## Key findings

1. **Benchmark underperformance:** Active momentum rules failed to capture the strong trend-following environment as effectively as simple holding, primarily due to "whipsaw" entries and cost drag.
2. **Cost sensitivity:** Under a stressed model (0.1% commission, 0.05% slippage per side), all active strategies lost over 25% of equity. Lowering signal frequency (e.g., RSI filter) helped but did not solve the profitability gap.
3. **Parameter robustness:** Moving from a 20/80 to a 10/40 crossover turned a small loss into a significant one, indicating the strategy is not robust to small parameter shifts in this timeframe.

## Artifacts and reproduction

- [QQQ Hourly Momentum Backtest Presentation](manus-resource://manus-slides/deck/qqq-hourly-momentum-backtest-mvz8wkpl-4047edcd)
- `qqq_momentum_backtest.py` & `qqq_momentum_variants.py`: strategy research scripts.
- `qqq_2y_hourly.csv`: adjusted QQQ historical dataset.
- `csv_base_results.json`, `rsi20_results.json`, `ma_50_200_results.json`, `buy_hold_results.json`: raw metric exports.

## Conclusion

The active variants are not viable in their current form for live deployment. Future research should focus on multi-asset cross-sectional momentum, daily/weekly timeframes to reduce cost drag, and out-of-sample validation on a broader historical range.
