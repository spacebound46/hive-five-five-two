# Coordinated Crypto Research + Indicator Bot

## Scope

This starter system covers two goals: (1) a coordinated research workflow in which multiple assistants contribute bounded, reviewable work, and (2) a deterministic indicator bot that produces explainable **analysis signals** from OHLCV data. It does not connect to an exchange account, create orders, sign transactions, or move funds.

The reference screenshot was treated as high-level inspiration for a multi-assistant workflow only. Its tiny text was not used as a source of trading rules.

## Operating model

The system has one shared research brief and one canonical strategy specification. Each assistant works in a defined lane and returns structured evidence; a reviewer reconciles conflicts before anything is accepted into the strategy spec.

| Lane | Responsibility | Output |
|---|---|---|
| Market-data analyst | Verify pair, venue, timezone, interval, missing candles, and source timestamps | Data inventory and quality flags |
| Technical analyst | Describe trend, momentum, volatility, volume, and market structure | Indicator observations with formulas |
| Crypto-mechanics analyst | Check spot/perpetual distinction, funding/open interest relevance, liquidity, and venue limitations | Mechanism/risk notes |
| Quant/research analyst | Translate rules into deterministic code and test protocol | Strategy spec, test plan, sensitivity grid |
| Adversarial reviewer | Search for look-ahead, survivorship, leakage, overfitting, and unsupported claims | Challenge log and go/no-go findings |
| Documentation/orchestration lead | Maintain versioned brief, decisions, assumptions, and artifacts | Research packet and changelog |

Suggested role mapping: use Grok/Copilot/Claude/Gemini/Codex/Perplexity/Cursor/Linear as interchangeable tools around these lanes, not as independent sources of truth. The canonical record should live in version-controlled files, not in chat history.

## Research packet contract

Every run should record:

- asset and exact pair, venue, market type, quote currency, and timezone;
- candle interval, observation window, retrieval timestamp, source URL/API, and data checksum when available;
- formulas and parameter values for every indicator;
- signal timestamp, whether the candle was closed, and the hypothetical next-candle fill convention;
- fee and slippage assumptions, liquidity exclusions, and missing-data handling;
- facts, model outputs, assumptions, and conclusions in separate fields;
- unresolved conflicts and a confidence label that is not treated as a probability of profit.

## Initial long/flat signal specification

The included bot is deliberately conservative and exchange-agnostic:

1. It reads closed OHLCV candles with columns `timestamp,open,high,low,close,volume`.
2. It calculates EMA20, EMA50, EMA200, RSI14, ATR14, rolling 20-candle high, and volume SMA20.
3. A **BUY_CANDIDATE** is emitted only when all are true on the current closed candle: `EMA50 > EMA200`, `close > EMA20`, `50 <= RSI14 <= 70`, `close > prior 20-candle high`, and `volume >= 1.2 * volume SMA20`.
4. An **EXIT_CANDIDATE** is emitted for an existing hypothetical long when `close < EMA20` or `RSI14 < 45`. The bot also reports ATR-based stop and target reference levels; these are analytical levels, not orders.
5. Otherwise it emits **HOLD / NO_ACTION**.
6. Signals are informational. The code never imports an exchange SDK, accepts API keys, or submits anything.

This is a research baseline, not a claim of an edge. The strategy must be tested out of sample, across regimes, with non-zero costs and parameter sensitivity before anyone relies on it.

## Review gates before paper trading

- Confirm the pair and venue; do not mix spot and perpetual data.
- Verify candle timestamps are monotonic, unique, timezone-normalized, and closed before signal evaluation.
- Keep the first 200 candles as warm-up and do not score them as tradable signals.
- Model entry on the first tradable timestamp after the signal, not at the signal candle's close.
- Use explicit fees, spread, slippage, minimum notional, and volume/liquidity rules.
- Compare against buy-and-hold over the same period and cost model.
- Split the history into development and out-of-sample periods; retain all parameter trials.
- Stress costs and test bull, bear, sideways, and high-volatility periods.
- Reject the strategy if conclusions depend on a single venue, a single asset, or a narrow parameter peak.

## Next safe increments

1. Add a CSV data-quality checker and source manifest.
2. Add a separate hypothetical backtest module with trade logs and equity curve.
3. Add multi-timeframe confirmation only after the single-timeframe baseline is validated.
4. Add read-only scheduled scans that publish signals to a local report; never add order-routing code.
5. Add a human review checklist and change log for every strategy revision.

## Explicit boundary

This project may analyze public or user-supplied market data and produce hypothetical signals. It must not place, modify, cancel, sign, broadcast, or settle cryptocurrency transactions, and it must not request private keys or exchange write credentials.
