# Multi-Strategy Backtesting Framework

A comprehensive **Multi-Strategy Backtesting Framework** for comparing trading strategies using technical indicators and AI predictions.

## Overview

This framework provides:

- **Strategy Base Class**: Foundation for creating custom trading strategies
- **Pre-built Strategies**: 7 ready-to-use strategies (RSI, MACD, Bollinger Bands, SMA Crossover, Mean Reversion, Multi-Indicator, AI)
- **Backtesting Engine**: Robust backtesting with realistic market conditions
- **Performance Metrics**: Comprehensive analysis of strategy performance
- **Visualization**: Professional charts and dashboards for comparison
- **Portfolio Analysis**: Run and compare multiple strategies simultaneously

## Features

### Strategy Types

| Strategy | Description | Indicators Used |
|----------|-------------|-----------------|
| **RSI** | Buys when RSI is oversold, sells when overbought | RSI |
| **MACD** | Uses MACD crossovers for signals | MACD, Signal Line, Histogram |
| **Bollinger Bands** | Buys at lower band, sells at upper band | Bollinger Bands |
| **SMA Crossover** | Golden cross/death cross signals | Short SMA, Long SMA |
| **Mean Reversion** | Buys when price is below mean, sells above | Bollinger %B |
| **Multi-Indicator** | Combines signals from multiple indicators | RSI, MACD, Bollinger, SMA |
| **AI** | Uses Kronos predictions for signals | AI Trend, AI Support/Resistance |

### Performance Metrics

| Metric | Description |
|--------|-------------|
| Total Return | Overall return percentage |
| Annualized Return | Return per year |
| Max Drawdown | Maximum peak-to-trough decline |
| Sharpe Ratio | Risk-adjusted return (return/volatility) |
| Sortino Ratio | Risk-adjusted return (downside only) |
| Win Rate | Percentage of winning trades |
| Profit Factor | Gross profit / gross loss |
| Avg Win | Average winning trade return |
| Avg Loss | Average losing trade return |
| Total Fees | Sum of all trading fees |
| Total Slippage | Sum of all slippage costs |

### Backtesting Features

- **Realistic Market Conditions**: Fees, slippage, price precision
- **Risk Management**: Stop loss, take profit, max drawdown limits
- **Position Sizing**: Configurable position sizes
- **Trade Logging**: Complete trade history
- **Equity Curves**: Track portfolio value over time
- **Drawdown Analysis**: Measure and visualize drawdowns

## Installation

```bash
pip install pandas numpy matplotlib
```

## Usage

### Basic Usage

```python
import pandas as pd
from strategies import RSIStrategy, MACDStrategy, BollingerBandStrategy
from backtest import BacktestEngine, BacktestConfig
from visualize_backtest import BacktestVisualizer

# Load your OHLCV data
df = pd.read_csv('data/cache/coinbaseexchange/BTC_USD_1h.csv')
df['timestamps'] = pd.to_datetime(df['timestamps'])
df = df.set_index('timestamps')

# Define strategies
strategies = [
    RSIStrategy(),
    MACDStrategy(),
    BollingerBandStrategy()
]

# Configure backtest
config = BacktestConfig(
    initial_capital=10000.0,
    fee_rate=0.001,  # 0.1%
    slippage_rate=0.0005  # 0.05%
)

# Run backtests
engine = BacktestEngine(config)
results = engine.run_multi_strategy_backtest(strategies, df)

# Get comparison
comparison_df = engine.get_comparison_dataframe()
print(comparison_df)

# Visualize
visualizer = BacktestVisualizer()
fig = visualizer.plot_multi_equity(engine)
fig.savefig('plots/equity_comparison.png')
```

### With AI Predictions

```python
from model import Kronos, KronosTokenizer, KronosPredictor
from strategies import AIStrategy, MultiIndicatorStrategy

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

# Add AI strategies
strategies = [
    RSIStrategy(),
    MACDStrategy(),
    AIStrategy(),
    MultiIndicatorStrategy()
]

# Run backtests with predictions
results = engine.run_multi_strategy_backtest(strategies, df, pred_df)
```

### Using Strategy Portfolio

```python
from strategies import StrategyPortfolio

# Create portfolio
portfolio = StrategyPortfolio(
    strategies=[RSIStrategy(), MACDStrategy(), BollingerBandStrategy()],
    config=config
)

# Run backtests
results = portfolio.backtest(df)

# Get results
comparison = portfolio.get_comparison()
best_strategy = portfolio.get_best_strategy('sharpe_ratio')
combined_equity = portfolio.get_combined_equity()

print(f"Best strategy: {best_strategy}")
```

### Custom Strategy

```python
from strategies import Strategy, StrategyConfig, TradeType

class MyCustomStrategy(Strategy):
    def __init__(self, config: Optional[StrategyConfig] = None):
        if config is None:
            config = StrategyConfig(
                strategy_name="MyCustomStrategy",
                position_size=0.1,
                stop_loss_pct=0.05,
                take_profit_pct=0.10
            )
        super().__init__(config)
    
    def generate_signal(self, df: pd.DataFrame, 
                        pred_df: Optional[pd.DataFrame] = None,
                        current_time: Optional[pd.Timestamp] = None) -> TradeType:
        # Your custom logic here
        if some_condition:
            return TradeType.BUY
        elif another_condition:
            return TradeType.SELL
        return TradeType.HOLD

# Use the custom strategy
strategy = MyCustomStrategy()
engine.run_backtest(strategy, df)
```

## Configuration

### Strategy Configuration

```python
from strategies import StrategyConfig
from indicators import IndicatorConfig

config = StrategyConfig(
    # General
    strategy_name="MyStrategy",
    initial_capital=10000.0,
    position_size=0.1,  # 10% of capital per trade
    max_positions=1,
    
    # Risk management
    stop_loss_pct=0.05,  # 5%
    take_profit_pct=0.10,  # 10%
    trailing_stop_pct=None,
    max_drawdown_limit=0.20,  # 20%
    
    # Fees and slippage
    fee_rate=0.001,  # 0.1%
    slippage_rate=0.0005,  # 0.05%
    
    # Indicator configuration
    indicator_config=IndicatorConfig(
        rsi_period=14,
        rsi_overbought=70,
        rsi_oversold=30,
        macd_fast=12,
        macd_slow=26,
        macd_signal=9,
        bb_period=20,
        bb_std_dev=2.0
    )
)
```

### Backtest Configuration

```python
from backtest import BacktestConfig

config = BacktestConfig(
    initial_capital=10000.0,
    start_date=None,  # Use all data
    end_date=None,
    
    fee_rate=0.001,  # 0.1%
    slippage_rate=0.0005,  # 0.05%
    min_trade_size=0.001,
    price_precision=2,
    
    max_drawdown_limit=0.50,  # 50%
    max_position_size=0.50,  # 50% of capital
    
    benchmark_ticker=None,
    risk_free_rate=0.0,  # For Sharpe ratio
    
    log_trades=True,
    log_equity=True
)
```

## Visualization

### Available Plots

1. **Equity Curve**: Track portfolio value over time
2. **Multi-Strategy Equity**: Compare multiple strategies
3. **Returns Distribution**: Histogram and time series of returns
4. **Drawdown Analysis**: Visualize drawdowns over time
5. **Performance Comparison**: Bar charts of key metrics
6. **Trade History**: Plot buy/sell signals on price chart
7. **Rolling Metrics**: Rolling returns, volatility, Sharpe ratio
8. **Correlation Matrix**: Correlation between strategy returns
9. **Dashboard**: Comprehensive overview of all strategies

### Example Visualizations

```python
from visualize_backtest import BacktestVisualizer

visualizer = BacktestVisualizer()

# Equity curve
fig = visualizer.plot_equity_curve(result, title="Equity Curve")
fig.savefig('plots/equity.png')

# Multi-strategy comparison
fig = visualizer.plot_multi_equity(engine, title="Multi-Strategy Comparison")
fig.savefig('plots/multi_equity.png')

# Performance comparison
fig = visualizer.plot_performance_comparison(engine, title="Performance Metrics")
fig.savefig('plots/performance.png')

# Correlation matrix
fig = visualizer.plot_correlation_matrix(engine, title="Strategy Correlation")
fig.savefig('plots/correlation.png')

# Dashboard
fig = visualizer.plot_dashboard(engine, title="Backtest Dashboard")
fig.savefig('plots/dashboard.png')
```

## Example Script

Run the example script to see all features in action:

```bash
# With sample data
python example_backtest.py

# With your own CSV file
python example_backtest.py data/cache/coinbaseexchange/BTC_USD_1h.csv

# Without AI strategies
python example_backtest.py --no-ai
```

## Output

The example script generates:

- `plots/multi_equity.png` - Multi-strategy equity comparison
- `plots/performance_comparison.png` - Performance metrics comparison
- `plots/correlation_matrix.png` - Strategy correlation matrix
- `plots/dashboard.png` - Comprehensive dashboard
- `plots/{strategy}_equity.png` - Individual strategy equity curves
- `plots/{strategy}_drawdown.png` - Individual strategy drawdowns
- `plots/{strategy}_returns.png` - Individual strategy returns distribution
- `data/strategy_comparison.csv` - Comparison DataFrame
- `data/{strategy}_trades.csv` - Trade history for each strategy

## Performance Analysis

### Key Metrics Explained

1. **Total Return**: `(Final Equity - Initial Capital) / Initial Capital`
2. **Annualized Return**: Geometric mean return scaled to one year
3. **Max Drawdown**: Maximum percentage loss from peak to trough
4. **Sharpe Ratio**: `(Mean Return - Risk-Free Rate) / Standard Deviation`
5. **Sortino Ratio**: Similar to Sharpe but only considers downside volatility
6. **Win Rate**: `Winning Trades / Total Trades`
7. **Profit Factor**: `Gross Profit / Gross Loss`

### Comparing Strategies

```python
# Get comparison DataFrame
comparison = engine.get_comparison_dataframe()

# Sort by total return
comparison.sort_values('Total Return', ascending=False)

# Sort by Sharpe ratio
comparison.sort_values('Sharpe Ratio', ascending=False)

# Get best strategy
best_return = engine.get_best_strategy('total_return')
best_sharpe = engine.get_best_strategy('sharpe_ratio')
best_win_rate = engine.get_best_strategy('win_rate')

# Rank strategies
ranked = engine.rank_strategies('sharpe_ratio', ascending=False)
```

## Integration with Paper Trading

```python
from strategies import Strategy, StrategyConfig, TradeType
from backtest import BacktestEngine

class PaperTradingStrategy(Strategy):
    """Custom strategy for paper trading."""
    
    def generate_signal(self, df: pd.DataFrame, 
                        pred_df: Optional[pd.DataFrame] = None,
                        current_time: Optional[pd.Timestamp] = None) -> TradeType:
        # Your trading logic here
        # Use indicators, AI predictions, etc.
        
        # Example: Use consensus signal
        consensus = self.indicators.get_consensus_signal(df, pred_df)
        
        if consensus:
            if consensus.signal_type in [SignalType.BULLISH, SignalType.STRONG_BULLISH]:
                return TradeType.BUY
            elif consensus.signal_type in [SignalType.BEARISH, SignalType.STRONG_BEARISH]:
                return TradeType.SELL
        
        return TradeType.HOLD

# Run in paper trading mode
engine = BacktestEngine()
result = engine.run_backtest(strategy, df, pred_df)

# Analyze results
print(f"Total Return: {result.performance.total_return * 100:.2f}%")
print(f"Max Drawdown: {result.performance.max_drawdown * 100:.2f}%")
```

## API Reference

### Strategy Class

#### Methods

- `generate_signal(df, pred_df, current_time)` - Generate trading signal (must implement)
- `on_trade(trade)` - Called when a trade is executed
- `calculate_position_size(current_price)` - Calculate position size
- `check_risk_limits()` - Check if risk limits are exceeded
- `calculate_performance(df)` - Calculate performance metrics
- `reset()` - Reset strategy state

#### Properties

- `config` - Strategy configuration
- `indicators` - Technical indicators instance
- `trades` - List of executed trades
- `positions` - List of open positions
- `equity_curve` - Equity over time
- `drawdown_curve` - Drawdown over time
- `performance` - Performance metrics
- `current_position` - Current open position
- `capital` - Available capital
- `equity` - Total equity (capital + position value)

### BacktestEngine Class

#### Methods

- `run_backtest(strategy, df, pred_df)` - Run backtest for single strategy
- `run_multi_strategy_backtest(strategies, df, pred_df)` - Run backtests for multiple strategies
- `get_comparison_dataframe()` - Get comparison DataFrame
- `get_best_strategy(metric)` - Get best strategy by metric
- `rank_strategies(metric, ascending)` - Rank strategies by metric
- `reset()` - Reset engine state

### StrategyPortfolio Class

#### Methods

- `backtest(df, pred_df)` - Backtest all strategies
- `get_combined_equity()` - Get combined equity curve
- `get_comparison()` - Get comparison DataFrame
- `get_best_strategy(metric)` - Get best strategy
- `get_strategy(name)` - Get strategy by name
- `get_result(name)` - Get backtest result for strategy

### BacktestVisualizer Class

#### Methods

- `plot_equity_curve(result, title, save_path)` - Plot equity curve
- `plot_multi_equity(engine, title, save_path)` - Plot multi-strategy equity
- `plot_returns_distribution(result, title, save_path)` - Plot returns distribution
- `plot_drawdown(result, title, save_path)` - Plot drawdown
- `plot_performance_comparison(engine, title, save_path)` - Plot performance comparison
- `plot_trades(result, title, save_path)` - Plot trade history
- `plot_rolling_metrics(result, window, title, save_path)` - Plot rolling metrics
- `plot_correlation_matrix(engine, title, save_path)` - Plot correlation matrix
- `plot_dashboard(engine, title, save_path)` - Plot comprehensive dashboard

## Data Requirements

Input DataFrame must contain:
- `open` - Opening price
- `high` - Highest price
- `low` - Lowest price
- `close` - Closing price
- `volume` - Trading volume
- `amount` - Trading amount (optional)

Index should be a DatetimeIndex for proper visualization.

## Best Practices

1. **Data Quality**: Ensure your data is clean and properly formatted
2. **Parameter Tuning**: Optimize strategy parameters for your specific market
3. **Risk Management**: Always use stop losses and position sizing
4. **Realistic Conditions**: Include fees and slippage in backtests
5. **Out-of-Sample Testing**: Test on unseen data to avoid overfitting
6. **Multiple Metrics**: Don't just optimize for return - consider risk-adjusted metrics
7. **Diversification**: Combine multiple strategies for better risk-adjusted returns

## Walk-Forward Optimization

```python
from backtest import WalkForwardOptimizer

# Define parameter grid
param_grid = {
    'position_size': [0.05, 0.1, 0.15, 0.2],
    'stop_loss_pct': [0.02, 0.05, 0.10],
    'take_profit_pct': [0.05, 0.10, 0.15]
}

# Run optimization
optimizer = WalkForwardOptimizer()
best_params = optimizer.optimize(
    RSIStrategy,
    param_grid,
    df,
    in_sample_ratio=0.7,
    metric='sharpe_ratio'
)

print(f"Best parameters: {best_params}")
```

## License

This framework is part of the hive-five-five-two project and is intended for research and paper-trading purposes only.
