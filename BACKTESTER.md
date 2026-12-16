# Strategy Backtester - Single-Strategy Testing Framework

A **focused, streamlined framework** for backtesting individual trading strategies with Kronos AI predictions, realistic market conditions, and comprehensive performance analysis.

## Overview

This framework provides a **clean, simple API** for testing single trading strategies with:

- **Easy Integration**: Simple signal function interface
- **Kronos AI Support**: Direct integration with AI predictions
- **Realistic Conditions**: Fees, slippage, risk management
- **Comprehensive Metrics**: 15+ performance metrics
- **Visualization**: Built-in plotting functions
- **Trade Analysis**: Detailed trade-by-trade breakdown

## Features

### Core Components

| Component | Description |
|-----------|-------------|
| **StrategyBacktester** | Main backtesting engine |
| **BacktestConfig** | Configuration for market conditions and risk |
| **BacktestResult** | Results container with trades and metrics |
| **PerformanceMetrics** | 15+ performance metrics |

### Pre-built Signal Functions

| Function | Strategy | Description |
|----------|----------|-------------|
| `create_rsi_signal_function()` | RSI | Buys oversold, sells overbought |
| `create_macd_signal_function()` | MACD | Uses MACD crossovers |
| `create_ai_signal_function()` | AI | Uses Kronos predictions |
| `create_combined_signal_function()` | Combined | Multi-indicator with AI |

### Performance Metrics

| Metric | Description |
|--------|-------------|
| Total Return | Overall return percentage |
| Annualized Return | Return per year |
| Max Drawdown | Maximum peak-to-trough decline |
| Sharpe Ratio | Risk-adjusted return |
| Sortino Ratio | Downside risk-adjusted return |
| Win Rate | Percentage of winning trades |
| Profit Factor | Gross profit / gross loss |
| Avg Win | Average winning trade return |
| Avg Loss | Average losing trade return |
| Total Fees | Sum of all trading fees |
| Total Slippage | Sum of all slippage costs |

## Installation

```bash
pip install pandas numpy matplotlib
```

## Quick Start

### Basic Usage

```python
import pandas as pd
from strategy_backtester import StrategyBacktester, BacktestConfig, TradeType

# Load your data
df = pd.read_csv('data/cache/coinbaseexchange/BTC_USD_1h.csv')
df['timestamps'] = pd.to_datetime(df['timestamps'])
df = df.set_index('timestamps')

# Define a simple signal function
def my_signal_function(df, pred_df, current_time):
    # Your trading logic here
    current_price = df['close'].iloc[-1]
    sma_20 = df['close'].iloc[-20:].mean()
    
    if current_price > sma_20:
        return TradeType.BUY
    elif current_price < sma_20:
        return TradeType.SELL
    return TradeType.HOLD

# Configure backtest
config = BacktestConfig(
    initial_capital=10000.0,
    fee_rate=0.001,  # 0.1%
    slippage_rate=0.0005,  # 0.05%
    position_size=0.1,  # 10% of capital per trade
    stop_loss_pct=0.05,  # 5%
    take_profit_pct=0.10  # 10%
)

# Run backtest
backtester = StrategyBacktester(config)
result = backtester.run(df, my_signal_function, "MyStrategy")

# Get results
print(result.get_summary())
print(f"Total Return: {result.performance.total_return*100:.2f}%")
```

### With Kronos AI Predictions

```python
from model import Kronos, KronosTokenizer, KronosPredictor
from strategy_backtester import create_ai_signal_function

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

# Create AI signal function
signal_func = create_ai_signal_function(
    trend_threshold=0.02,
    stop_loss_pct=0.05,
    take_profit_pct=0.10
)

# Run backtest with AI
result = backtester.run(df, signal_func, "AIStrategy", pred_df)
```

### Using Pre-built Strategies

```python
from strategy_backtester import (
    create_rsi_signal_function,
    create_macd_signal_function,
    create_combined_signal_function
)

# RSI Strategy
rsi_func = create_rsi_signal_function(
    rsi_period=14,
    overbought=70,
    oversold=30,
    stop_loss_pct=0.05,
    take_profit_pct=0.10
)
result = backtester.run(df, rsi_func, "RSI")

# MACD Strategy
macd_func = create_macd_signal_function(
    fast=12,
    slow=26,
    signal=9,
    stop_loss_pct=0.05,
    take_profit_pct=0.10
)
result = backtester.run(df, macd_func, "MACD")

# Combined Strategy (RSI + MACD + AI)
combined_func = create_combined_signal_function(
    rsi_weight=0.4,
    macd_weight=0.3,
    ai_weight=0.3,
    stop_loss_pct=0.05,
    take_profit_pct=0.10
)
result = backtester.run(df, combined_func, "Combined", pred_df)
```

## Configuration

### BacktestConfig Parameters

```python
config = BacktestConfig(
    # Capital
    initial_capital=10000.0,  # Starting capital
    
    # Market conditions
    fee_rate=0.001,  # 0.1% trading fee
    slippage_rate=0.0005,  # 0.05% slippage
    min_trade_size=0.001,  # Minimum trade size
    
    # Position sizing
    position_size=0.1,  # 10% of capital per trade
    
    # Risk management
    stop_loss_pct=0.05,  # 5% stop loss
    take_profit_pct=0.10,  # 10% take profit
    max_drawdown_limit=0.50,  # 50% max drawdown before stopping
    max_positions=1,  # Maximum open positions
    
    # Performance
    risk_free_rate=0.0,  # Risk-free rate for Sharpe ratio
    
    # Logging
    log_trades=True,
    log_equity=True
)
```

## Custom Signal Functions

### Simple Moving Average Crossover

```python
def sma_crossover_signal(df, pred_df, current_time):
    if len(df) < 50:
        return TradeType.HOLD
    
    short_sma = df['close'].iloc[-20:].mean()
    long_sma = df['close'].iloc[-50:].mean()
    current_price = df['close'].iloc[-1]
    
    # Check if we're in a position (simplified state tracking)
    # In production, use a state variable or class
    in_position = False  # Would need to track this
    
    if short_sma > long_sma and not in_position:
        return TradeType.BUY
    elif short_sma < long_sma and in_position:
        return TradeType.SELL
    
    return TradeType.HOLD
```

### Bollinger Bands Strategy

```python
def bollinger_signal(df, pred_df, current_time):
    if len(df) < 20:
        return TradeType.HOLD
    
    close_prices = df['close'].iloc[-20:]
    mean = close_prices.mean()
    std = close_prices.std()
    upper_band = mean + (std * 2)
    lower_band = mean - (std * 2)
    current_price = df['close'].iloc[-1]
    
    in_position = False  # Would need to track this
    
    if current_price <= lower_band and not in_position:
        return TradeType.BUY
    elif current_price >= upper_band and in_position:
        return TradeType.SELL
    
    return TradeType.HOLD
```

### State Tracking (Advanced)

For strategies that need to track state (like open positions), use a closure:

```python
def create_stateful_signal_function():
    """Create a signal function with state tracking."""
    state = {'in_position': False, 'entry_price': 0.0}
    
    def signal_function(df, pred_df, current_time):
        current_price = df['close'].iloc[-1]
        
        # Check stop loss and take profit
        if state['in_position']:
            entry_price = state['entry_price']
            if (entry_price - current_price) / entry_price > 0.05:  # 5% stop loss
                state['in_position'] = False
                return TradeType.SELL
            if (current_price - entry_price) / entry_price > 0.10:  # 10% take profit
                state['in_position'] = False
                return TradeType.SELL
        
        # Your trading logic
        if some_condition and not state['in_position']:
            state['in_position'] = True
            state['entry_price'] = current_price
            return TradeType.BUY
        
        return TradeType.HOLD
    
    return signal_function

# Usage
signal_func = create_stateful_signal_function()
result = backtester.run(df, signal_func, "StatefulStrategy")
```

## Results Analysis

### Accessing Results

```python
result = backtester.run(df, signal_func, "MyStrategy")

# Get summary
print(result.get_summary())

# Get performance dictionary
perf = result.get_performance_dict()
print(f"Total Return: {perf['total_return']*100:.2f}%")

# Get trades DataFrame
trades_df = result.to_dataframe()
print(trades_df.head())

# Access individual metrics
if result.performance:
    print(f"Sharpe Ratio: {result.performance.sharpe_ratio:.4f}")
    print(f"Max Drawdown: {result.performance.max_drawdown*100:.2f}%")
    print(f"Win Rate: {result.performance.win_rate*100:.2f}%")
```

### Equity Curve Analysis

```python
# Plot equity curve
import matplotlib.pyplot as plt

plt.figure(figsize=(12, 6))
plt.plot(result.equity_curve.index, result.equity_curve, label='Equity')
plt.title('Equity Curve')
plt.ylabel('Equity ($)')
plt.grid(True)
plt.legend()
plt.show()
```

### Drawdown Analysis

```python
# Plot drawdown
plt.figure(figsize=(12, 6))
plt.plot(result.drawdown_curve.index, result.drawdown_curve * 100, label='Drawdown')
plt.title('Drawdown')
plt.ylabel('Drawdown (%)')
plt.grid(True)
plt.legend()
plt.show()
```

## Visualization

### Using Built-in Plotting

```python
from example_single_backtest import plot_equity_curve, plot_returns_distribution, plot_trades

# Equity curve with drawdown
plot_equity_curve(result, "My Strategy Equity", "plots/equity.png")

# Returns distribution
plot_returns_distribution(result, "My Strategy Returns", "plots/returns.png")

# Trade history
plot_trades(result, df, "My Strategy Trades", "plots/trades.png")
```

### Custom Visualization

```python
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10))

# Equity curve
ax1.plot(result.equity_curve.index, result.equity_curve, color='blue', linewidth=2)
ax1.set_title('Equity Curve', fontsize=14, fontweight='bold')
ax1.set_ylabel('Equity ($)', fontsize=12)
ax1.grid(True, alpha=0.3)

# Drawdown
ax2.plot(result.drawdown_curve.index, result.drawdown_curve * 100, color='red', linewidth=2)
ax2.set_title('Drawdown', fontsize=14, fontweight='bold')
ax2.set_ylabel('Drawdown (%)', fontsize=12)
ax2.grid(True, alpha=0.3)

# Format x-axis
for ax in [ax1, ax2]:
    if isinstance(result.equity_curve.index, pd.DatetimeIndex):
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M'))
        ax.xaxis.set_major_locator(mdates.AutoDateLocator())
        plt.setp(ax.get_xticklabels(), rotation=45, ha='right')

plt.tight_layout()
plt.savefig('plots/equity_drawdown.png', dpi=120, bbox_inches='tight')
plt.close()
```

## Example Script

Run the example script to see all features in action:

```bash
# With sample data
python example_single_backtest.py

# With your own CSV file
python example_single_backtest.py data/cache/coinbaseexchange/BTC_USD_1h.csv

# Without AI strategies
python example_single_backtest.py --no-ai
```

## Output

The example script generates:

- `plots/{strategy}_equity.png` - Equity curve with drawdown
- `plots/{strategy}_returns.png` - Returns distribution
- `plots/{strategy}_trades.png` - Price with buy/sell markers
- `data/{strategy}_trades.csv` - Trade history
- `data/{strategy}_performance.csv` - Performance metrics

## Performance Metrics Explained

### Return Metrics

- **Total Return**: `(Final Equity - Initial Capital) / Initial Capital`
- **Annualized Return**: Geometric mean return scaled to one year

### Risk Metrics

- **Max Drawdown**: Maximum percentage loss from peak equity to lowest point
- **Sharpe Ratio**: `(Mean Return - Risk-Free Rate) / Standard Deviation of Returns`
- **Sortino Ratio**: Similar to Sharpe but only considers downside volatility

### Trade Quality Metrics

- **Win Rate**: `Winning Trades / Total Trades`
- **Profit Factor**: `Gross Profit / Gross Loss`
- **Avg Win**: Average return of winning trades
- **Avg Loss**: Average return of losing trades (negative value)

## Integration with Existing Strategies

If you have strategies from `strategies.py`, you can adapt them:

```python
from strategies import RSIStrategy

# Create strategy
rsi_strategy = RSIStrategy()

# Create signal function from strategy
def rsi_signal_function(df, pred_df, current_time):
    signal = rsi_strategy.generate_signal(df, pred_df, current_time)
    return signal

# Run backtest
result = backtester.run(df, rsi_signal_function, "RSI", pred_df)
```

## Best Practices

1. **Data Quality**: Ensure your data is clean and properly formatted
2. **Parameter Tuning**: Optimize parameters for your specific market
3. **Risk Management**: Always use stop losses and position sizing
4. **Realistic Conditions**: Include fees and slippage in backtests
5. **Out-of-Sample Testing**: Test on unseen data to avoid overfitting
6. **Multiple Metrics**: Don't just optimize for return - consider risk-adjusted metrics
7. **State Tracking**: Use closures or classes to track strategy state

## Data Requirements

Input DataFrame must contain:
- `open` - Opening price
- `high` - Highest price
- `low` - Lowest price
- `close` - Closing price
- `volume` - Trading volume
- `amount` - Trading amount (optional)

Index should be a DatetimeIndex for proper visualization.

## Comparison with Multi-Strategy Framework

| Feature | Single Backtester | Multi-Strategy Framework |
|---------|-------------------|-------------------------|
| Purpose | Test one strategy | Compare multiple strategies |
| API | Simple signal function | Strategy class inheritance |
| AI Integration | Direct | Through Strategy class |
| Performance Metrics | Full set | Full set |
| Visualization | Built-in | Comprehensive |
| Use Case | Quick testing, prototyping | Portfolio analysis, comparison |

## License

This framework is part of the hive-five-five-two project and is intended for research and paper-trading purposes only.
