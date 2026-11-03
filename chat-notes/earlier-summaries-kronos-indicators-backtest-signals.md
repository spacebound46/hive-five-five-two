# Earlier summaries: Kronos, indicators, backtester, signals

These correspond to the code already on `main` in the repo root. That code was built before these uploads; it is listed here so the chat context is captured.

- **Kronos forecasting:** `load_models.py`, `predict_example.py`, `predict_batch_example.py`. A Kronos foundation model (K-line/OHLCV tokenizer + autoregressive predictor) that forecasts future candles.
- **Indicators:** `indicators.py` + `INDICATORS.md`. A TechnicalIndicators library: moving averages, RSI, MACD, Bollinger, ATR and so on, driven by an IndicatorConfig.
- **Signals:** `signal_generator.py` + `SIGNALS.md`:
  - momentum, mean-reversion, breakout, trend, volatility and Kronos "AI" signals
  - strength/confidence scoring
  - `SignalBatch.get_consensus(min_agreement=0.6)`
- **Strategies and backtesters:**
  - `strategies.py`
  - `backtest.py` (multi-strategy BacktestEngine, StrategyPortfolio, WalkForwardOptimizer; 0.1% fee, 0.05% slippage)
  - `strategy_backtester.py` (single-strategy, Kronos-aware; RSI, MACD, AI and combined signal functions)
  - `visualize_backtest.py`, `visualize_indicators.py`, `BACKTEST.md`, `BACKTESTER.md`, `example_*.py`

See `docs/HIVE_REVIEW.md` for how these overlap with the uploaded Manus engine and which pieces to keep.
