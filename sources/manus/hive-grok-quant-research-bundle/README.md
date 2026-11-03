# Hive / Grok Quant Research Bundle

This bundle contains the QQQ and broader technology-basket research indicators, backtest runners, trade-log analyzers, reports, datasets, and outputs created in the Hive project.

## Safety boundary

Everything in this bundle is **research-only**. There is no live-trading bot, broker connector, order router, credential, or code that submits orders. Grok should orchestrate these components as offline research modules unless the user separately designs, reviews, tests, and explicitly authorizes a production execution layer.

## Indicators and strategy modules

1. **QQQ 20/80 moving-average momentum:** `scripts/qqq_momentum_backtest.py` default strategy. Completed-bar signal, next-bar fill, ATR stop, position sizing, commission, slippage, and gap-stop handling.
2. **10/40 moving-average perturbation:** Run through `scripts/qqq_momentum_backtest.py --fast 10 --slow 40`.
3. **50/200 moving-average crossover:** Run through `scripts/qqq_momentum_backtest.py --fast 50 --slow 200`, and across the technology basket through `scripts/tech_basket_research.py`.
4. **RSI(20) trend filter:** `scripts/qqq_momentum_variants.py` and `results/rsi20_results.json`.
5. **ATR stop-loss:** Initial stop distance is a configurable multiple of ATR; the basket research grid evaluates 1.5, 2.0, 2.5, 3.0, 3.5, and 4.0×ATR.
6. **MAE/MFE excursion metrics:** Serialized in the trade logs as `mae_price`, `mfe_price`, `mae_r`, and `mfe_r`.
7. **Buy-and-hold benchmark:** QQQ and basket comparisons are included in the JSON summaries and reports.
8. **Chronological walk-forward selection:** `scripts/tech_basket_walkforward.py` splits train/validation/test chronologically and selects the stop multiplier using validation data before one untouched test evaluation.
9. **Daily versus weekly signal timing:** `scripts/tech_basket_research.py` uses the final completed bar of each period and next-bar execution.

## Research bots / automation modules

- `scripts/qqq_momentum_backtest.py`: single-instrument QQQ backtest runner; can use local CSV or yfinance download path.
- `scripts/qqq_momentum_variants.py`: QQQ variant runner for RSI(20), 50/200, and benchmark comparisons.
- `scripts/tech_basket_research.py`: downloads the eight-symbol basket when requested, runs stop grids, daily/weekly comparisons, and exports trade logs.
- `scripts/tech_basket_walkforward.py`: chronological train/validation/test runner and corrected daily/weekly comparison.
- `scripts/analyze_trade_logs.py`: pandas analyzer for per-asset trade count, win rate, profit factor, average/median MAE and MFE.

These are offline research bots, not live execution bots.

## Basket universe

`QQQ, XLK, SMH, IGV, SOXX, VGT, FDN, CIBR`

## Data and execution assumptions

- Adjusted hourly OHLCV data, UTC timestamps, regular-session selection where supplied by the downloader.
- Signals use completed bars and fill at the next bar open.
- Base QQQ tests: 0.03% commission and 0.02% slippage per side.
- Stressed basket tests: 0.10% commission and 0.05% slippage per side.
- Initial ATR stops; long-only, no pyramiding, whole-share sizing, maximum allocation controls.
- Gap-through stops exit at the open; intrabar stop conflicts use a conservative convention.

## Reproducible commands

Install dependencies:

```powershell
py -m pip install -r .\requirements-backtest.txt
```

Run QQQ base case:

```powershell
py .\scripts\qqq_momentum_backtest.py --csv .\data\qqq_2y_hourly.csv --cash 100000 --commission 0.0003 --slippage 0.0002 --output .\results\qqq_base.json
```

Run 50/200 QQQ:

```powershell
py .\scripts\qqq_momentum_backtest.py --csv .\data\qqq_2y_hourly.csv --fast 50 --slow 200 --cash 100000 --commission 0.0003 --slippage 0.0002 --output .\results\qqq_50_200.json
```

Run the basket research using included data:

```powershell
py .\scripts\tech_basket_research.py --data-dir .\data\tech_basket_data --outdir .\results\basket
```

Run chronological selection:

```powershell
py .\scripts\tech_basket_walkforward.py --data-dir .\data\tech_basket_data --outdir .\results\walkforward
```

Analyze a serialized trade log:

```powershell
py .\scripts\analyze_trade_logs.py .\results\walkforward\full_daily_trade_logs.csv --output .\results\walkforward\per_asset_metrics.csv
```

## Grok orchestration contract

Grok should orchestrate in this order:

1. Validate file schemas, timestamp timezone, duplicates, OHLC validity, and data date ranges.
2. Run the single-asset QQQ baseline and buy-and-hold benchmark.
3. Run the basket with fixed parameters and stressed costs.
4. Run the stop grid only on the training/validation design; select parameters without inspecting the final test metrics.
5. Run the corrected final-bar daily and weekly comparisons.
6. Analyze trade logs by asset, including MAE/MFE, win rate, profit factor, expectancy, drawdown, and turnover measured as traded notional divided by equity.
7. Produce a report that separates observed facts, assumptions, limitations, and recommendations.
8. Never place live orders or claim a strategy is deployable from these backtests alone.

## Important findings already observed

- QQQ buy-and-hold gained 41.81% in the original QQQ sample, far above the active variants.
- In the initial full-sample basket grid, 1.5×ATR had the highest observed stressed-cost return, but this was selection-biased.
- In the chronological workflow, 2.0×ATR was selected on validation; its untouched test return was −0.15% with −0.69 Sharpe.
- Corrected full-period stressed-cost comparison: daily +11.16% versus weekly +1.68%, but evidence was sparse and concentrated in SMH.
- These findings are not investment advice and should not be treated as proof of an edge.

## Contents

- `scripts/`: reusable Python research modules.
- `data/`: saved QQQ and technology-basket hourly CSV inputs.
- `results/`: JSON summaries, stop grids, per-asset metrics, serialized trade logs, and walk-forward outputs.
- `reports/`: QQQ reports and presentation scripts.
- `slides/`: a copy of the authored tech-basket HTML slide pages where available.

## Reusable Manus skill

The bundle now includes `skill/hive-tech-momentum-orchestration.skill`, validated with the skill-creator validator. It packages the research workflow plus `market_commentary.py`, which defaults to a local prompt artifact and supports an explicitly enabled Grok-compatible API mode through `XAI_API_KEY` or `GROK_API_KEY`. The adapter is descriptive only and refuses to act as a live-trading or order-execution bot.

## New analysis artifacts

- `reports/walkforward_oos_analysis.md`: train/validation/test interpretation of the ATR stop grid.
- `reports/tech_basket_presentation_script.md`: detailed speaker script for the six-slide tech-basket deck.
- `commentary/market_commentary_prompt.md`: generated prompt template using the walk-forward summary.
