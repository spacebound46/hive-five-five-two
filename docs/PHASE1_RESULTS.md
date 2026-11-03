# Phase 1 results

Hypothetical backtests. Not trading results, and not evidence of an edge.

The baseline is the frozen Mae rule set: EMA50 above EMA200, close above EMA50, ROC(10) > 0, RSI(14) between 50 and 70, close-to-close move greater than 0.8×ATR(14), volume at least 1.2× its 20-bar average, ATR/close between 0.2% and 5%, a 2×ATR stop that never loosens and is checked on the entry bar, a 40-bar time stop, and 0.5% of equity at the initial stop. Fills are the next bar's open. Slippage is inside the fill price once. Base costs are 3 bps commission plus 2 bps slippage. Stressed costs are 10 bps plus 5 bps. Equity hourly Sharpe uses `sqrt(7×252)`. Crypto 1h uses `sqrt(24×365)` and 4h uses `sqrt(6×365)`.

The stop multiple was not searched on the full sample. The headline uses the pre-registered 2×ATR. A train-only grid is reported separately. Full precision is in `results/phase1/summary.json`.

## Engine check

`hive backtest --profile manus_sma` on `qqq_2y_hourly.csv` matches the published QQQ 20/80 base case (185 trades, −2.02% total return, final equity 97,975.81, buy-and-hold +41.81%). Max drawdown differs by one floating-point ulp. That profile still skips the entry-bar stop, which is the published behavior. The Mae baseline below does check it.

## QQQ headline

File: `sources/manus/hive-grok-quant-research-bundle/data/qqq_2y_hourly.csv`. 3,478 hourly bars, 2024-10-31 13:30 UTC through 2026-10-30 19:30 UTC. First close 486.97, last close 690.56. Cash $100,000. Whole shares.

| | Base costs | Stressed costs | Buy and hold |
|---|---:|---:|---:|
| Total return | +0.34% | −3.75% | +41.81% price, +39.91% net of base costs |
| Final equity | 100,341 | 96,255 | 141,808 price |
| Sharpe | 0.09 | −0.96 | |
| Max drawdown | −1.73% | −4.28% | |
| Trades | 48 | 48 | 1 |
| Win rate | 33% | 25% | |
| Profit factor | 1.05 | 0.58 | |
| Exposure | 14% | 14% | 100% |
| Avg MAE / MFE (R) | −0.61 / 0.89 | −0.64 / 0.86 | |

The active book does not beat buy-and-hold. The base profit factor is barely above 1 and the stressed book loses money. The small drawdown is mostly the 14% exposure: the rules sit in cash through most of a large uptrend. CAGR is about +0.17% base and −1.9% stressed. Largest loss is about −$588 base.

The other hourly QQQ file (`qqq-strategy-review-horizon-bundle/qqq_2y_hourly.csv`, 3,487 bars) has the same first and last closes, so the same +41.81% close-to-close return. Nine extra interior bars change the active result to 49 trades and −0.24% base (−4.3% stressed). The review's mention of a +30.78% buy-and-hold on that file is not what these closes produce.

## Tech basket

Same frozen rules on the basket hourly files. None beat their own buy-and-hold. Stressed costs make every symbol negative.

| Symbol | Bars | Base return | Stressed | Trades | Buy and hold |
|---|---:|---:|---:|---:|---:|
| QQQ | 3,471 | +0.69% | −3.39% | 47 | +39.5% |
| XLK | 3,470 | +2.26% | −1.03% | 42 | +55.1% |
| SMH | 3,471 | +1.17% | −1.30% | 44 | +106.3% |
| IGV | 3,470 | −0.76% | −2.83% | 38 | +10.7% |
| SOXX | 3,471 | −0.20% | −1.95% | 38 | +104.8% |
| VGT | 3,470 | +2.19% | −1.77% | 50 | +54.8% |
| FDN | 3,470 | −0.02% | −1.58% | 20 | +18.6% |
| CIBR | 3,471 | +0.86% | −1.50% | 37 | +60.6% |

This basket QQQ file is a different pull from the 3,478-bar headline file (it starts 2024-11-04). Both lose to buy-and-hold.

## Walk-forward

QQQ headline file, base costs. Stops 1.5, 2.0, 2.5, and 3.0 were scored on the first half only (1,739 bars, through 2025-10-31). 2.0×ATR had the highest training Sharpe (0.07, +0.13%, 30 trades). The other three were negative. Training buy-and-hold was +29.8%, so the "winner" still had no edge in sample.

| Slice | Bars | Strategy | Slice buy-and-hold | Trades |
|---|---:|---:|---:|---:|
| Train, chosen 2.0× | 1,739 | +0.13% | +29.8% | 30 |
| Validation | 869 | −0.63% | +7.9% | 8 |
| Test | 870 | +0.86% base, −0.10% stressed | +1.2% | 10 |

The strategy column is the profit on the starting $100,000 from trades opened inside that slice (earlier bars are warmup and stay in cash). It is not a claim of outperformance. Validation loses to a rising market. The test's +0.86% does not beat the test window's +1.2% and disappears under stressed costs. Ten test trades is not a sample.

Six rolling folds after a 40% warmup produced 1–8 trades each and returns from −0.90% to +0.66%. The first fold selected 3.0×ATR; the rest selected 2.0×. That is noise.

The JSON field `buy_hold_price_return` inside the validation and test blocks is the buy-and-hold of the frame that was handed to the engine, including warmup, not the slice return in the table. Slice returns are in `qqq_window_price_returns`.

## Crypto

Public Coinbase Exchange candles via ccxt, no API key. BTC/USD, ETH/USD, and SOL/USD, 17,509 one-hour bars from 2024-11-03 23:00 UTC through 2026-11-03 21:00 UTC (the in-progress hour was dropped). Four-hour bars are those hours aggregated and labeled at the time the four-hour bar completes (4,380 bars). Same frozen rules, fractional size, 0.5% risk. Parameters were not refit on these coins.

| | 1h base | 1h stressed | 4h base | 4h stressed | Buy and hold |
|---|---:|---:|---:|---:|---:|
| BTC | −9.0% (198 trades) | −21.0% | −4.2% (42) | −5.5% | +13.2% |
| ETH | +4.5% (154) | −4.1% | +9.1% (40) | +7.2% | −6.7% |
| SOL | +0.3% (167) | −7.2% | +2.5% (26) | +1.6% | −42.4% |

BTC loses to buy-and-hold at both bar sizes and both cost levels. ETH and SOL beat a falling buy-and-hold. Exposure is about 4–7%, so a large part of that "win" is sitting in cash during a decline. ETH 4h is the only book that is positive under stressed costs, on 40 trades, on one path, with no crypto walk-forward in this run. That is not an edge.

## What was fixed relative to the old engines

- Fills at the next open, not the signal close.
- Slippage is applied once.
- The entry bar is checked against the stop.
- Stops do not loosen.
- ATR stops use the signal timeframe, not a daily signal with an hourly ATR.
- Walk-forward keeps warmup history and only opens trades inside the split. The stop grid does not see the test window.
- Equity hourly Sharpe uses 7 bars a day, not 6.5.

## What this does not show

There is no evidence the baseline should be traded, on paper or otherwise. The equity results lose to buy-and-hold under both cost models. The crypto results are one two-year Coinbase window. Kronos was not run (the stub stays at weight 0; no model was downloaded). Grok sentiment was not called. New indicators are computed and logged at weight 0. They did not vote in these numbers.
