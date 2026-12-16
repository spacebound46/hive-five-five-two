# Technical Indicators Library

A comprehensive **Technical Indicators Library** for cryptocurrency trading research, designed to integrate seamlessly with the Kronos AI model predictions.

## Overview

This library provides:

- **Traditional Technical Indicators**: RSI, MACD, Bollinger Bands, Moving Averages, Stochastic Oscillator, ATR, Volume-based indicators
- **AI-Powered Indicators**: Trend, volatility, and momentum indicators based on Kronos model predictions
- **Signal Generation**: Automatic trading signal generation from all indicators
- **Consensus Signals**: Combined signals from multiple indicators for higher confidence
- **Visualization**: Comprehensive plotting capabilities for indicators and signals

## Features

### Traditional Indicators

| Indicator | Description | Parameters |
|-----------|-------------|------------|
| **RSI** | Relative Strength Index (0-100) | period=14, overbought=70, oversold=30 |
| **MACD** | Moving Average Convergence Divergence | fast=12, slow=26, signal=9 |
| **Bollinger Bands** | Volatility bands around SMA | period=20, std_dev=2.0 |
| **SMA** | Simple Moving Average | short=20, long=50 |
| **EMA** | Exponential Moving Average | short=12, long=26 |
| **Stochastic** | Stochastic Oscillator | k_period=14, d_period=3 |
| **ATR** | Average True Range | period=14 |
| **Volume SMA** | Volume moving average | period=20 |
| **OBV** | On-Balance Volume | - |
| **%B** | Percent B (Bollinger position) | - |
| **Bandwidth** | Bollinger Band width | - |

### AI-Powered Indicators

| Indicator | Description | Uses |
|-----------|-------------|------|
| **AI Trend** | Predicted price trend direction | Kronos predictions |
| **AI Volatility** | Predicted volatility vs historical | Kronos predictions |
| **AI Momentum** | Predicted momentum vs historical | Kronos predictions |
| **AI Support/Resistance** | Identified support and resistance levels | Kronos predictions |

### Signal Types

- `BULLISH` - Mild bullish signal
- `STRONG_BULLISH` - Strong bullish signal
- `BEARISH` - Mild bearish signal
- `STRONG_BEARISH` - Strong bearish signal
- `NEUTRAL` - No clear direction

## Installation

The indicators library is self-contained and only requires standard Python packages:

```bash
pip install pandas numpy matplotlib
```

## Usage

### Basic Usage

```python
import pandas as pd
from indicators import TechnicalIndicators, IndicatorConfig

# Load your OHLCV data
df = pd.read_csv('data/cache/coinbaseexchange/BTC_USD_1h.csv')
df['timestamps'] = pd.to_datetime(df['timestamps'])
df = df.set_index('timestamps')

# Initialize indicators
config = IndicatorConfig()
indicators = TechnicalIndicators(config)

# Compute all indicators
df_with_indicators = indicators.compute_all_indicators(df)

# Generate signals
signals = indicators.generate_all_signals(df)

# Get consensus signal
consensus = indicators.get_consensus_signal(df)
print(f"Consensus: {consensus.signal_type.value}")
```

### With AI Predictions

```python
from model import Kronos, KronosTokenizer, KronosPredictor

# Load Kronos model
tokenizer = KronosTokenizer.from_pretrained("NeoQuasar/Kronos-Tokenizer-base")
model = Kronos.from_pretrained("NeoQuasar/Kronos-small")
predictor = KronosPredictor(model, tokenizer, max_context=512)

# Generate predictions
pred_df = predictor.predict(
    df=df[['open', 'high', 'low', 'close', 'volume', 'amount']],
    x_timestamp=df.index[:400],
    y_timestamp=df.index[400:520],
    pred_len=120,
    T=1.0,
    top_p=0.9,
    sample_count=1,
)

# Compute indicators with AI predictions
df_with_indicators = indicators.compute_all_indicators(df, pred_df)

# Generate AI signals
all_signals = indicators.generate_all_signals(df, pred_df)
```

### Individual Indicators

```python
# RSI
rsi = indicators.rsi(df)

# MACD
macd_line, signal_line, histogram = indicators.macd(df)

# Bollinger Bands
upper, middle, lower = indicators.bollinger_bands(df)

# Moving Averages
sma_20 = indicators.sma(df, 20)
ema_12 = indicators.ema(df, 12)

# AI Indicators
ai_trend = indicators.ai_trend_indicator(df, pred_df)
ai_volatility = indicators.ai_volatility_indicator(df, pred_df)
```

### Signal Generation

```python
# RSI signals
rsi_signals = indicators.generate_rsi_signals(df)

# MACD signals
macd_signals = indicators.generate_macd_signals(df)

# Bollinger signals
bb_signals = indicators.generate_bollinger_signals(df)

# SMA crossover signals
sma_signals = indicators.generate_sma_crossover_signals(df)

# AI signals
ai_signals = indicators.generate_ai_signals(df, pred_df)

# All signals
all_signals = indicators.generate_all_signals(df, pred_df)
```

### Visualization

```python
from visualize_indicators import IndicatorVisualizer

visualizer = IndicatorVisualizer()

# Plot price with indicators
fig = visualizer.plot_price_with_indicators(
    df_with_indicators,
    indicators_to_plot=['sma_short', 'sma_long', 'bb_upper', 'bb_lower'],
    signals=rsi_signals + macd_signals,
    save_path="plots/price_indicators.png"
)

# Plot RSI
fig = visualizer.plot_rsi(df_with_indicators, signals=rsi_signals)

# Plot MACD
fig = visualizer.plot_macd(df_with_indicators, signals=macd_signals)

# Plot Bollinger Bands
fig = visualizer.plot_bollinger_bands(df_with_indicators, signals=bb_signals)

# Plot all indicators dashboard
fig = visualizer.plot_all_indicators(df_with_indicators, pred_df)

# Plot signal summary
fig = visualizer.plot_signal_summary(flat_signals)
```

## Configuration

Customize indicator parameters:

```python
from indicators import IndicatorConfig

config = IndicatorConfig(
    # RSI
    rsi_period=14,
    rsi_overbought=75,
    rsi_oversold=25,
    
    # MACD
    macd_fast=12,
    macd_slow=26,
    macd_signal=9,
    
    # Bollinger Bands
    bb_period=20,
    bb_std_dev=2.0,
    
    # Moving Averages
    sma_short=20,
    sma_long=50,
    ema_short=12,
    ema_long=26,
    
    # Stochastic
    stoch_k_period=14,
    stoch_d_period=3,
    stoch_overbought=80,
    stoch_oversold=20,
    
    # ATR
    atr_period=14,
    
    # Volume
    volume_sma=20,
    
    # AI Indicators
    ai_forecast_horizon=120,
    ai_trend_threshold=0.02
)

indicators = TechnicalIndicators(config)
```

## Example Script

Run the example script to see all features in action:

```bash
# With sample data
python example_indicators.py

# With your own CSV file
python example_indicators.py data/cache/coinbaseexchange/BTC_USD_1h.csv

# Without AI indicators
python example_indicators.py --no-ai
```

## Output

The example script generates:

- `plots/price_with_indicators.png` - Price with moving averages and Bollinger Bands
- `plots/rsi.png` - RSI indicator
- `plots/macd.png` - MACD indicator
- `plots/bollinger_bands.png` - Bollinger Bands
- `plots/all_indicators.png` - Comprehensive dashboard
- `plots/signal_summary.png` - Signal summary
- `data/indicators_output.csv` - DataFrame with all indicators
- `data/predictions_output.csv` - Predictions (if AI enabled)

## Integration with Paper Trading

This library is designed to work with your existing paper-trading framework:

```python
# In your trading strategy
class TradingStrategy:
    def __init__(self):
        self.indicators = TechnicalIndicators()
    
    def generate_signals(self, df, pred_df):
        # Get consensus signal
        consensus = self.indicators.get_consensus_signal(df, pred_df)
        
        # Get all signals for detailed analysis
        all_signals = self.indicators.generate_all_signals(df, pred_df)
        
        # Your trading logic here
        if consensus and consensus.signal_type == SignalType.STRONG_BULLISH:
            return "BUY"
        elif consensus and consensus.signal_type == SignalType.STRONG_BEARISH:
            return "SELL"
        else:
            return "HOLD"
```

## API Reference

### TechnicalIndicators Class

#### Methods

- `sma(df, period, column='close')` - Simple Moving Average
- `ema(df, period, column='close')` - Exponential Moving Average
- `rsi(df, period=None)` - Relative Strength Index
- `macd(df)` - MACD (returns tuple of line, signal, histogram)
- `bollinger_bands(df, period=None, std_dev=None)` - Bollinger Bands (returns upper, middle, lower)
- `stochastic(df)` - Stochastic Oscillator (returns %K, %D)
- `atr(df, period=None)` - Average True Range
- `on_balance_volume(df)` - On-Balance Volume
- `volume_sma(df, period=None)` - Volume SMA
- `volume_ratio(df, period=None)` - Volume ratio to SMA
- `bollinger_bandwidth(df)` - Bollinger Band width
- `bollinger_percent_b(df)` - %B indicator
- `ai_trend_indicator(df, pred_df, horizon=None)` - AI trend indicator
- `ai_volatility_indicator(df, pred_df)` - AI volatility indicator
- `ai_momentum_indicator(df, pred_df, lookahead=10)` - AI momentum indicator
- `ai_support_resistance(df, pred_df, tolerance=0.01)` - AI support/resistance levels
- `compute_all_indicators(df, pred_df=None)` - Compute all indicators
- `generate_rsi_signals(df, config=None)` - Generate RSI signals
- `generate_macd_signals(df)` - Generate MACD signals
- `generate_bollinger_signals(df)` - Generate Bollinger signals
- `generate_sma_crossover_signals(df)` - Generate SMA crossover signals
- `generate_ai_signals(df, pred_df)` - Generate AI signals
- `generate_all_signals(df, pred_df=None)` - Generate all signals
- `get_consensus_signal(df, pred_df=None, min_agreement=0.6)` - Get consensus signal

### IndicatorVisualizer Class

#### Methods

- `plot_price_with_indicators(df, indicators_to_plot, signals, title, save_path)` - Price with indicators
- `plot_rsi(df, signals, title, save_path)` - RSI plot
- `plot_macd(df, signals, title, save_path)` - MACD plot
- `plot_bollinger_bands(df, signals, title, save_path)` - Bollinger Bands plot
- `plot_all_indicators(df, pred_df, save_path)` - All indicators dashboard
- `plot_signal_summary(signals, title, save_path)` - Signal summary plot

## Data Requirements

Input DataFrame must contain:
- `open` - Opening price
- `high` - Highest price
- `low` - Lowest price
- `close` - Closing price
- `volume` - Trading volume
- `amount` - Trading amount (optional, will be calculated if missing)

Index should be a DatetimeIndex for proper visualization.

## Performance Considerations

- The library caches computed indicators for efficiency
- For large datasets, consider computing indicators on a subset of data
- Use `clear_cache()` to reset the cache when needed

## Contributing

To add new indicators:

1. Add the indicator calculation method to `TechnicalIndicators` class
2. Add signal generation method if applicable
3. Add visualization method to `IndicatorVisualizer` class
4. Update `compute_all_indicators()` to include the new indicator
5. Update `generate_all_signals()` to include the new signals

## License

This library is part of the hive-five-five-two project and is intended for research and paper-trading purposes only.
