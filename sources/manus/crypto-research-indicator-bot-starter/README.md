# Crypto Research and Indicator Bot Starter

This folder contains a safe first implementation for the agreed goals: coordinated research architecture plus an explainable indicator scanner.

## Files

- `crypto_collaboration_architecture.md` — agent roles, research packet contract, signal rules, and review gates.
- `indicator_bot.py` — standard-library Python scanner for closed OHLCV candles.
- `config.example.json` — explicit venue/timeframe/cost assumptions template.

## Input CSV

The scanner expects at least 220 rows with these headers:

```csv
timestamp,open,high,low,close,volume
2026-01-01T00:00:00Z,100,101,99,100.5,1234
```

Use a documented, consistent venue and timezone. Do not mix spot and perpetual candles. The scanner rejects malformed OHLC relationships and short files.

## Run

From the project workspace:

```powershell
py .\outputs\indicator_bot.py .\path\to\ohlcv.csv --output .\path\to\signals.jsonl
```

Each JSONL row is a signal observation with the indicator values, explanatory reasons, and ATR-based reference levels. `BUY_CANDIDATE`, `EXIT_CANDIDATE`, and `HOLD_NO_ACTION` are analytical labels only.

## Important limitations

This is not financial advice, a profitability claim, or a production trading system. It has no exchange connector and cannot place, modify, cancel, sign, or broadcast transactions. Before relying on it, add a separate hypothetical backtest with non-zero fees/slippage, next-candle fills, out-of-sample testing, regime tests, and parameter sensitivity.
