---
name: hive-tech-momentum-orchestration
description: Reproducible research workflow for QQQ and multi-asset technology momentum backtests, chronological stop-loss selection, MAE/MFE trade-log analysis, and safe automated market commentary. Use for Hive/Grok orchestration of offline indicators, research bots, reports, and commentary prompts; never for live order execution.
---

# Hive Tech Momentum Orchestration

Use this skill for research-only orchestration of the QQQ and technology-basket modules in the bundled scripts. Keep the workflow reproducible, chronological, and explicit about costs and limitations.

## Required workflow

1. Validate every OHLCV input: `timestamp,open,high,low,close,volume`; parse UTC; sort; reject duplicates, invalid OHLC, non-positive prices, and unexplained gaps.
2. Establish the basket universe and period before running code. Default basket: `QQQ, XLK, SMH, IGV, SOXX, VGT, FDN, CIBR`.
3. Run the QQQ baseline and buy-and-hold benchmark before variants.
4. Use completed-bar signals and next-bar-open fills. Record commission, slippage, adjustment basis, session convention, timezone, and gap-stop handling.
5. For stop-loss selection, split data chronologically into train, validation, and test. Use train to reject unstable candidates, validation to select the multiplier, and test exactly once for the headline out-of-sample result.
6. Run daily and weekly evaluations using the final completed bar of each period; execute at the next eligible bar. Never evaluate weekly signals on the first bar of the week.
7. Export serialized trade logs with entry/exit fields, reason, initial stop distance, MAE/MFE in price units, MAE/MFE in R units, and bars held when available.
8. Analyze return, CAGR, Sharpe/Sortino, drawdown, profit factor, expectancy, win rate, turnover, trade count, and concentration. Treat very small trade counts as insufficient evidence.
9. Generate market commentary only from supplied results and data. Use `scripts/market_commentary.py` for a prompt-only artifact or an explicitly enabled Grok-compatible API call.
10. Separate observed facts, assumptions, limitations, and recommendations. Do not issue orders, broker instructions, position recommendations, or claims of deployability.

## Bundled resources

- `scripts/market_commentary.py`: create a structured commentary prompt from JSON results, or call a compatible Grok endpoint when explicitly enabled with an API key.
- `references/commentary_schema.md`: output schema and prohibited content for automated commentary.

The QQQ and basket backtest scripts remain project-level research modules; this skill orchestrates their use and quality controls rather than duplicating them.

## Commentary safety contract

Market commentary must be descriptive and evidence-bound. It may summarize returns, drawdowns, trades, MAE/MFE, costs, regime observations, and data-quality warnings. It must not provide personalized investment advice, buy/sell/hold instructions, order sizes, execution instructions, or live-trading automation. Include the sentence: `Research-only; not investment advice; historical backtests do not establish future performance.`

## Output checklist

Deliver the raw JSON/CSV outputs, a concise research report, the exact commands/configuration, and the commentary prompt or response. Cite the data period and cost model. Flag multiple-comparison bias, sparse trades, outlier concentration, look-ahead risk, survivorship risk, and any test-set reuse.
