# Refined Horizon strategy prompt

Build a **long-only QQQ momentum strategy on completed 1-hour bars**. Treat every rule below as a hypothesis to validate—not as a guarantee of a higher win rate or return.

## Entry

- Evaluate signals only after an hourly candle closes; enter at the next bar's open.
- Require `ROC(10) > 0`.
- Require close above `EMA(50)` and `EMA(50) > EMA(200)` to avoid taking long signals against the broad trend.
- Require the latest close-to-close move to be greater than `0.8 × ATR(14)`.
- Require normalized volatility `ATR(14) / close` to be between 0.2% and 5%; skip abnormally quiet or stressed conditions.
- Hold at most one position; do not pyramid or average down.

## Exits and risk

- Set the initial stop at `entry price − 2 × ATR(14)` using the ATR measured at the signal.
- After entry, maintain a long-only trailing stop at the highest observed high since entry minus `2 × ATR(14)`; never loosen the stop.
- Exit at the next available execution when `ROC(10) ≤ 0`, close falls below `EMA(50)`, volatility exceeds the defined ceiling, or the position has been held for 40 bars.
- Risk no more than 0.5% of current equity at the initial stop, with position size rounded down to whole shares and capped at 100% of equity.
- Include realistic, user-specified commissions, bid/ask spread, slippage, and gap-through-stop handling. Do not assume fills at the signal close.

## Validation and reporting

- Use adjusted OHLCV data with a documented timezone, source, and observation window.
- Report trade count, exposure, CAGR, annualized volatility, Sharpe and Sortino ratios, maximum drawdown, Calmar ratio, profit factor, expectancy, win rate, average win/loss, turnover, and the largest single loss.
- Split the sample chronologically into train, validation, and untouched test periods. Select no parameters using the test period.
- Compare against buy-and-hold QQQ and a simple EMA trend baseline.
- Run sensitivity tests around the fixed values, for example ROC 8–12, EMA 40–60, stop 1.5–2.5 ATR, trail 1.5–2.5 ATR, and move threshold 0.6–1.0 ATR. Prefer broad stable regions over the best single setting.
- Include a trade-by-trade audit table and clearly label results as hypothetical backtest results, not investment advice.
- Do not claim improved win rate or risk-adjusted returns unless the result survives costs, walk-forward validation, and an untouched out-of-sample test.
