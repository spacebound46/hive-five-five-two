# Critique: EMA + RSI + MACD bot on Binance USD-M futures via ccxt

- **The good:** dry-run by default, and it uses native exchange trailing stops.
- **Blocker (jurisdiction).** Binance.com is not available to US retail, and Binance.US has **no USD-M futures**. Mae is in Rome, GA, so this bot cannot legally run as written.
- **Alternatives to evaluate:**
  - Kraken Futures. US availability is limited and needs eligibility checks.
  - Bybit. Not available to US residents either, so verify before suggesting it.
  - Spot-only on a US venue: Coinbase Advanced, Kraken spot, or Binance.US spot.
  - Coinbase Financial Markets / CFTC-regulated futures, for US-legal derivatives.
- **Progression:** self-test → backtest → paper → exchange testnet → minimal real money. Each stage gates the next.
