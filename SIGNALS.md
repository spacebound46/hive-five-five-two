# Signal Generator - Converting Kronos Predictions to Trading Signals

A **specialized module** for generating actionable trading signals from Kronos AI model predictions. This module focuses on converting forecasted price movements into clear buy/sell signals with confidence scoring.

## Overview

The Signal Generator provides:

- **6 Signal Types**: Momentum, Mean Reversion, Breakout, Trend, Volatility, AI Composite
- **Signal Strength**: 0-1 scale indicating signal intensity
- **Confidence Scoring**: 0-1 scale indicating reliability
- **Consensus Signals**: Combines multiple signal types for higher confidence
- **Direct Kronos Integration**: Works seamlessly with Kronos predictions
- **Visualization**: Built-in plotting functions for signal analysis

## Features

### Signal Types

| Signal Type | Category | Description | Best For |
|-------------|----------|-------------|----------|
| STRONG_BUY | All | Very bullish signal | Aggressive entries |
| BUY | All | Bullish signal | Standard entries |
| WEAK_BUY | All | Mildly bullish signal | Cautious entries |
| NEUTRAL | All | No clear direction | Avoid trading |
| WEAK_SELL | All | Mildly bearish signal | Cautious exits |
| SELL | All | Bearish signal | Standard exits |
| STRONG_SELL | All | Very bearish signal | Aggressive exits |

### Signal Categories

| Category | Description | Indicators Used |
|----------|-------------|-----------------|
| **MOMENTUM** | Trend-following signals based on price direction | Predicted price change, short-term momentum |
| **MEAN_REVERSION** | Counter-trend signals when prices are far from mean | Standard deviation, historical mean |
| **BREAKOUT** | Signals when prices break out of recent ranges | Price ranges, volatility expansion |
| **TREND** | Signals based on trend direction and strength | Short/long SMA slopes |
| **VOLATILITY** | Signals based on predicted volatility changes | Historical/predicted volatility |
| **AI** | Composite signal combining all categories | All prediction-based indicators |
| **COMPOSITE** | Consensus from multiple signals | All individual signals |

### Signal Attributes

| Attribute | Type | Range | Description |
|-----------|------|-------|-------------|
| signal_type | SignalType | Enum | Buy/Sell/Neutral with strength |
| category | SignalCategory | Enum | Type of analysis (momentum, etc.) |
| strength | float | 0-1 | Signal intensity |
| confidence | float | 0-1 | Signal reliability |
| timestamp | Timestamp | - | When signal was generated |
| description | str | - | Human-readable description |
| metadata | dict | - | Additional signal data |

## Installation

```bash
pip install pandas numpy matplotlib
```

## Quick Start

### Basic Usage

```python
import pandas as pd
from signal_generator import SignalGenerator, SignalConfig

# Load your data
df = pd.read_csv('data/cache/coinbaseexchange/BTC_USD_1h.csv')
df['timestamps'] = pd.to_datetime(df['timestamps'])
df = df.set_index('timestamps')

# Generate predictions (using Kronos or other model)
# pred_df = model.predict(...)

# Initialize signal generator
config = SignalConfig()
signal_gen = SignalGenerator(config)

# Generate all signals
batch = signal_gen.generate_all_signals(df, pred_df)

# Get consensus signal
consensus = batch.consensus_signal
print(f"Consensus: {consensus.signal_type.value}")
print(f"Strength: {consensus.strength:.2f}")
print(f"Confidence: {consensus.confidence:.2f}")
```

### With Kronos Predictions

```python
from model import Kronos, KronosTokenizer, KronosPredictor
from signal_generator import SignalGenerator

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

# Generate signals
signal_gen = SignalGenerator()
batch = signal_gen.generate_all_signals(df, pred_df)

# Get individual signals
for signal in batch.signals:
    print(f"{signal.category.value}: {signal.signal_type.value} "
          f"(strength={signal.strength:.2f}, confidence={signal.confidence:.2f})")
```

### Individual Signal Types

```python
# Momentum signal
momentum_signal = signal_gen.generate_momentum_signal(df, pred_df)

# Mean reversion signal
mean_rev_signal = signal_gen.generate_mean_reversion_signal(df, pred_df)

# Breakout signal
breakout_signal = signal_gen.generate_breakout_signal(df, pred_df)

# Trend signal
trend_signal = signal_gen.generate_trend_signal(df, pred_df)

# Volatility signal
volatility_signal = signal_gen.generate_volatility_signal(df, pred_df)

# AI composite signal (recommended)
ai_signal = signal_gen.generate_ai_signal(df, pred_df)
```

## Configuration

### SignalConfig Parameters

```python
config = SignalConfig(
    # General
    lookback_period=20,           # Bars to look back
    forecast_horizon=120,         # Prediction horizon
    min_confidence=0.5,           # Minimum confidence threshold
    
    # Momentum
    momentum_threshold=0.02,      # 2% for weak signals
    momentum_strong_threshold=0.05, # 5% for strong signals
    momentum_period=10,           # Short-term momentum period
    
    # Mean Reversion
    mean_reversion_threshold=0.03, # 3% deviation
    mean_reversion_period=20,     # Lookback for mean
    mean_reversion_std_multiplier=2.0, # 2σ threshold
    
    # Breakout
    breakout_threshold=0.03,      # 3% above/below range
    breakout_period=20,           # Range lookback period
    breakout_atr_multiplier=1.5,  # Volatility multiplier
    
    # Trend
    trend_period_short=10,        # Short SMA period
    trend_period_long=50,         # Long SMA period
    trend_slope_threshold=0.01,   # 1% slope threshold
    
    # Volatility
    volatility_period=20,         # Volatility lookback
    volatility_threshold=0.05,    # 5% volatility threshold
    
    # AI Weights
    ai_momentum_weight=0.4,       # Weight for momentum
    ai_trend_weight=0.3,          # Weight for trend
    ai_volatility_weight=0.3      # Weight for volatility
)
```

## Signal Generation Methods

### Momentum Signals

```python
signal = signal_gen.generate_momentum_signal(df, pred_df)
```

**Logic:**
- Calculates percentage change over forecast horizon
- Compares to threshold values
- Stronger signals for larger predicted moves
- Higher confidence when short-term and long-term momentum agree

**Use Case:** Trend-following strategies, breakout confirmation

### Mean Reversion Signals

```python
signal = signal_gen.generate_mean_reversion_signal(df, pred_df)
```

**Logic:**
- Calculates deviation from historical mean (in standard deviations)
- Checks if predictions show reversion toward mean
- Stronger signals for larger deviations
- Higher confidence when reversion is clear

**Use Case:** Counter-trend strategies, range-bound markets

### Breakout Signals

```python
signal = signal_gen.generate_breakout_signal(df, pred_df)
```

**Logic:**
- Identifies recent price range
- Checks if predictions break above/below range
- Considers volatility expansion (ATR multiplier)
- Stronger signals for clearer breakouts

**Use Case:** Breakout trading, volatility expansion strategies

### Trend Signals

```python
signal = signal_gen.generate_trend_signal(df, pred_df)
```

**Logic:**
- Compares short and long SMA slopes
- Historical vs predicted slope comparison
- Stronger signals for steeper trends
- Higher confidence when trend accelerates

**Use Case:** Trend-following, momentum strategies

### Volatility Signals

```python
signal = signal_gen.generate_volatility_signal(df, pred_df)
```

**Logic:**
- Compares historical vs predicted volatility
- Identifies volatility expansion/contraction
- Direction based on price trend during high volatility
- Stronger signals for larger volatility changes

**Use Case:** Volatility breakout, range-bound detection

### AI Composite Signal (Recommended)

```python
signal = signal_gen.generate_ai_signal(df, pred_df)
```

**Logic:**
- Combines all individual signals
- Weighted by category (configurable)
- Normalizes scores
- Calculates net bullish/bearish score
- Higher confidence when multiple signals agree

**Use Case:** General-purpose trading, multi-strategy confirmation

## Signal Batch and Consensus

### Generate All Signals

```python
batch = signal_gen.generate_all_signals(df, pred_df)

# Access individual signals
for signal in batch.signals:
    print(signal)

# Get consensus
consensus = batch.consensus_signal
print(f"Consensus: {consensus.signal_type.value}")
```

### Filtered Signals

```python
# Filter by minimum confidence
batch = signal_gen.generate_filtered_signals(df, pred_df, min_confidence=0.7)

# Only signals with confidence >= 0.7 will be included
```

### Consensus Calculation

The consensus signal is calculated by:
1. Weighting each signal by `strength * confidence`
2. Summing bullish and bearish scores separately
3. Normalizing by total weight
4. If bullish ratio >= 0.6 (configurable): BULL signal
5. If bearish ratio >= 0.6 (configurable): SELL signal
6. Otherwise: NEUTRAL signal

```python
# Custom consensus threshold
batch = signal_gen.generate_all_signals(df, pred_df)
consensus = batch.get_consensus(min_agreement=0.7)  # 70% agreement required
```

## Signal Conversion

### To Trade Type

```python
# Convert signal to simple trade type
trade_type = signal_gen.signal_to_trade_type(signal)
# Returns: 'BUY', 'SELL', or 'HOLD'

# From consensus
trade_type = signal_gen.get_consensus_trade_type(batch)
```

### Signal Strength Interpretation

| Strength Range | Interpretation |
|----------------|----------------|
| 0.0 - 0.3      | Weak signal |
| 0.3 - 0.7      | Moderate signal |
| 0.7 - 1.0      | Strong signal |

### Confidence Interpretation

| Confidence Range | Interpretation |
|------------------|----------------|
| 0.0 - 0.5      | Low confidence |
| 0.5 - 0.7      | Medium confidence |
| 0.7 - 1.0      | High confidence |

## Visualization

### Signals Over Time

```python
from example_signals import plot_signals_over_time

plot_signals_over_time(
    df,
    signal_batches,
    title="Signals Over Time",
    save_path="plots/signals.png"
)
```

### Signal Heatmap

```python
from example_signals import plot_signal_heatmap

plot_signal_heatmap(
    signal_batches,
    title="Signal Heatmap",
    save_path="plots/heatmap.png"
)
```

### Signal Distribution

```python
from example_signals import plot_signal_distribution

plot_signal_distribution(
    signal_batches,
    title="Signal Distribution",
    save_path="plots/distribution.png"
)
```

### Signal Confidence

```python
from example_signals import plot_signal_confidence

plot_signal_confidence(
    signal_batches,
    title="Signal Confidence Over Time",
    save_path="plots/confidence.png"
)
```

## Example Script

Run the example script to see all features in action:

```bash
# With sample data
python example_signals.py

# With your own CSV file
python example_signals.py data/cache/coinbaseexchange/BTC_USD_1h.csv
```

## Output

The example script generates:

- `plots/signals_over_time.png` - Signals plotted over price
- `plots/signal_heatmap.png` - Heatmap of signal types
- `plots/signal_distribution.png` - Distribution of signal types
- `plots/signal_confidence.png` - Confidence scores over time
- `data/all_signals.csv` - All generated signals
- `data/consensus_signals.csv` - Consensus signals only

## Integration with Trading Strategies

### Simple Integration

```python
from signal_generator import SignalGenerator, SignalType

# Initialize
signal_gen = SignalGenerator()

# In your trading loop
def generate_trade_signal(df, pred_df):
    batch = signal_gen.generate_all_signals(df, pred_df)
    consensus = batch.consensus_signal
    
    if consensus.signal_type in [SignalType.STRONG_BUY, SignalType.BUY]:
        return 'BUY'
    elif consensus.signal_type in [SignalType.STRONG_SELL, SignalType.SELL]:
        return 'SELL'
    return 'HOLD'
```

### With Confidence Filtering

```python
def generate_trade_signal(df, pred_df, min_confidence=0.6):
    batch = signal_gen.generate_filtered_signals(df, pred_df, min_confidence)
    
    if not batch.signals:
        return 'HOLD'
    
    consensus = batch.consensus_signal
    if consensus and consensus.confidence >= min_confidence:
        if consensus.signal_type in [SignalType.STRONG_BUY, SignalType.BUY]:
            return 'BUY'
        elif consensus.signal_type in [SignalType.STRONG_SELL, SignalType.SELL]:
            return 'SELL'
    
    return 'HOLD'
```

### Using Individual Signals

```python
def generate_trade_signal(df, pred_df):
    # Get AI composite signal
    signal = signal_gen.generate_ai_signal(df, pred_df)
    
    # Use strength and confidence
    if signal.signal_type in [SignalType.STRONG_BUY, SignalType.BUY]:
        if signal.strength > 0.5 and signal.confidence > 0.6:
            return 'BUY'
    elif signal.signal_type in [SignalType.STRONG_SELL, SignalType.SELL]:
        if signal.strength > 0.5 and signal.confidence > 0.6:
            return 'SELL'
    
    return 'HOLD'
```

## Data Requirements

Input DataFrames must contain:
- `open` - Opening price
- `high` - Highest price
- `low` - Lowest price
- `close` - Closing price
- `volume` - Trading volume
- `amount` - Trading amount (optional)

Index should be a DatetimeIndex for proper visualization.

## Best Practices

1. **Data Quality**: Ensure predictions are clean and properly formatted
2. **Parameter Tuning**: Adjust thresholds for your specific market
3. **Confidence Filtering**: Use minimum confidence to filter out weak signals
4. **Signal Combination**: Combine multiple signal types for higher confidence
5. **Risk Management**: Always use stop losses, even with high-confidence signals
6. **Backtesting**: Test signals on historical data before live use
7. **Monitoring**: Track signal performance over time

## Performance Considerations

- The signal generator caches calculations for efficiency
- For large datasets, consider generating signals at intervals rather than every bar
- Use `generate_filtered_signals()` to reduce the number of signals to process

## Comparison with Other Modules

| Feature | Signal Generator | Indicators Library | Strategy Backtester |
|---------|-----------------|-------------------|-------------------|
| Purpose | Convert predictions to signals | Technical analysis | Backtest strategies |
| Input | Kronos predictions | OHLCV data | OHLCV + predictions |
| Output | Trading signals | Indicator values | Performance metrics |
| AI Integration | Direct | Indirect | Direct |
| Use Case | Signal generation | Analysis | Testing |

## License

This module is part of the hive-five-five-two project and is intended for research and paper-trading purposes only.
