# Datasets index

The CSVs live inside the kept bundles rather than being copied here a second time.

**Heads-up:** the repo `.gitignore` has a bare `data/` rule. That rule ignores **every** directory named `data`, including `sources/manus/hive-grok-quant-research-bundle/data/`. Before committing, either:
- add `!sources/**/data/` to `.gitignore`, or
- `git add -f` that folder.

This folder is named `datasets/` for the same reason.

| Dataset | Path | Rows | Range (UTC) | Notes |
|---|---|---:|---|---|
| QQQ hourly, 2y (adjusted) | sources/manus/hive-grok-quant-research-bundle/data/qqq_2y_hourly.csv | 3,478 | 2024-10-31 13:30 → 2026-10-30 19:30 | Same bytes in qqq-momentum-demo-bundle |
| QQQ hourly, 2y (alt pull) | sources/manus/qqq-strategy-review-horizon-bundle/qqq_2y_hourly.csv | 3,487 | same range | 9 more bars; used by the Horizon review |
| Tech basket hourly: QQQ, XLK, SMH, IGV, SOXX, VGT, FDN, CIBR | sources/manus/hive-grok-quant-research-bundle/data/<SYM>_hourly.csv | 3,470–3,471 each | 2024-11-04 14:30 → 2026-11-02 20:30 | yfinance, regular session, 7 bars/day |
| Backtest outputs (JSON metrics, stop grids, trade logs with MAE/MFE) | sources/manus/hive-grok-quant-research-bundle/results/ | | | |

All of these are equities and ETFs. There is no crypto dataset among the uploads yet; `indicator_bot.py` expects a user-supplied BTC/USDT CSV.
