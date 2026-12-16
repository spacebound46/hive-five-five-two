#!/usr/bin/env python3
"""
Example usage of the Multi-Strategy Backtesting Framework.

This script demonstrates how to:
1. Define and configure multiple trading strategies
2. Run backtests on historical data
3. Compare strategy performance
4. Visualize results
5. Integrate with AI predictions

Usage:
    python example_backtest.py [csv_path] [--no-ai]

Example:
    python example_backtest.py data/cache/coinbaseexchange/BTC_USD_1h.csv
    python example_backtest.py --no-ai
"""

import sys
import argparse
import pandas as pd
import numpy as np
from datetime import datetime
from strategies import (
    Strategy, StrategyConfig, Trade, TradeType, Position,
    RSIStrategy, MACDStrategy, BollingerBandStrategy,
    SMACrossoverStrategy, MeanReversionStrategy,
    AIStrategy, MultiIndicatorStrategy
)
from backtest import BacktestEngine, BacktestConfig, BacktestResult, StrategyPortfolio
from visualize_backtest import BacktestVisualizer
from indicators import TechnicalIndicators, IndicatorConfig
import os


def generate_sample_data(num_points: int = 1000) -> pd.DataFrame:
    """
    Generate sample OHLCV data for demonstration.
    
    Creates synthetic cryptocurrency data with trends, volatility, and volume.
    
    Args:
        num_points: Number of data points to generate
        
    Returns:
        DataFrame with OHLCV data
    """
    np.random.seed(42)
    
    # Generate timestamps (5-minute intervals)
    timestamps = pd.date_range(
        end=datetime.now(),
        periods=num_points,
        freq='5min'
    )
    
    # Generate synthetic price data with trend and noise
    base_price = 50000.0
    trend = np.linspace(0, 0.2, num_points)  # 20% upward trend
    noise = np.random.normal(0, 0.01, num_points).cumsum()
    volatility = np.random.normal(0, 0.02, num_points).cumsum()
    
    close = base_price * (1 + trend + noise + volatility)
    close = np.maximum(close, base_price * 0.8)  # Floor at 80% of base
    
    # Generate OHLC from close
    open_p = close * (1 + np.random.normal(0, 0.001, num_points))
    high = close * (1 + np.abs(np.random.normal(0, 0.005, num_points)))
    low = close * (1 - np.abs(np.random.normal(0, 0.005, num_points)))
    
    # Generate volume (higher volume during trends)
    volume = np.random.randint(100, 1000, num_points) * (1 + np.abs(trend * 10))
    amount = volume * close
    
    # Create DataFrame
    df = pd.DataFrame({
        'timestamps': timestamps,
        'open': open_p,
        'high': high,
        'low': low,
        'close': close,
        'volume': volume.astype(int),
        'amount': amount
    })
    
    df = df.set_index('timestamps')
    
    return df


def generate_sample_predictions(df: pd.DataFrame, horizon: int = 120) -> pd.DataFrame:
    """
    Generate sample predictions for demonstration.
    
    Creates synthetic predictions based on the last data points.
    
    Args:
        df: Historical OHLCV DataFrame
        horizon: Number of points to predict
        
    Returns:
        DataFrame with predicted data
    """
    np.random.seed(42)
    
    # Get last price
    last_close = df['close'].iloc[-1]
    last_open = df['open'].iloc[-1]
    last_high = df['high'].iloc[-1]
    last_low = df['low'].iloc[-1]
    
    # Generate synthetic predictions with upward trend
    trend = np.linspace(0, 0.05, horizon)  # 5% upward trend over horizon
    noise = np.random.normal(0, 0.005, horizon).cumsum()
    
    pred_close = last_close * (1 + trend + noise)
    pred_open = pred_close * (1 + np.random.normal(0, 0.001, horizon))
    pred_high = pred_close * (1 + np.abs(np.random.normal(0, 0.005, horizon)))
    pred_low = pred_close * (1 - np.abs(np.random.normal(0, 0.005, horizon)))
    pred_volume = df['volume'].iloc[-1] * (1 + np.random.normal(0, 0.1, horizon))
    pred_amount = pred_volume * pred_close
    
    # Generate timestamps (continuing from last)
    last_timestamp = df.index[-1]
    freq = pd.infer_freq(df.index)
    if freq is None:
        freq = '5min'
    pred_timestamps = pd.date_range(
        start=last_timestamp,
        periods=horizon,
        freq=freq
    )[1:]  # Skip first to avoid overlap
    
    pred_df = pd.DataFrame({
        'timestamps': pred_timestamps,
        'open': pred_open,
        'high': pred_high,
        'low': pred_low,
        'close': pred_close,
        'volume': pred_volume.astype(int),
        'amount': pred_amount
    })
    
    pred_df = pred_df.set_index('timestamps')
    
    return pred_df


def run_example(csv_path: str = None, use_ai: bool = True):
    """
    Run the example demonstration.
    
    Args:
        csv_path: Path to CSV file with OHLCV data (optional)
        use_ai: Whether to include AI-based strategies
    """
    print("=" * 70)
    print("Multi-Strategy Backtesting Framework - Example Usage")
    print("=" * 70)
    
    # Load or generate data
    if csv_path:
        try:
            print(f"\nLoading data from: {csv_path}")
            df = pd.read_csv(csv_path)
            if 'timestamps' in df.columns:
                df['timestamps'] = pd.to_datetime(df['timestamps'])
                df = df.set_index('timestamps')
            elif 'timestamp' in df.columns:
                df['timestamp'] = pd.to_datetime(df['timestamp'])
                df = df.set_index('timestamp')
            elif 'date' in df.columns:
                df['date'] = pd.to_datetime(df['date'])
                df = df.set_index('date')
            print(f"Loaded {len(df)} data points")
        except Exception as e:
            print(f"Error loading CSV: {e}")
            print("Generating sample data instead...")
            df = generate_sample_data()
    else:
        print("\nGenerating sample data...")
        df = generate_sample_data()
    
    # Ensure we have the required columns
    required_cols = ['open', 'high', 'low', 'close', 'volume']
    for col in required_cols:
        if col not in df.columns:
            raise ValueError(f"DataFrame must contain '{col}' column")
    
    # If no 'amount' column, create it
    if 'amount' not in df.columns:
        df['amount'] = df['volume'] * df['close']
    
    print(f"\nData shape: {df.shape}")
    print(f"Date range: {df.index[0]} to {df.index[-1]}")
    print(f"\nFirst few rows:")
    print(df.head())
    
    # Generate predictions if AI is enabled
    pred_df = None
    if use_ai:
        print("\n" + "=" * 70)
        print("Generating Sample AI Predictions")
        print("=" * 70)
        pred_df = generate_sample_predictions(df)
        print(f"\nGenerated {len(pred_df)} prediction points")
        print(f"\nFirst few predictions:")
        print(pred_df.head())
    
    # Initialize backtest configuration
    print("\n" + "=" * 70)
    print("Initializing Backtesting Engine")
    print("=" * 70)
    
    backtest_config = BacktestConfig(
        initial_capital=10000.0,
        fee_rate=0.001,  # 0.1%
        slippage_rate=0.0005,  # 0.05%
        max_drawdown_limit=0.50,  # 50%
        max_position_size=0.50,  # 50% of capital
        risk_free_rate=0.0,
        log_trades=True,
        log_equity=True
    )
    
    engine = BacktestEngine(backtest_config)
    visualizer = BacktestVisualizer()
    
    # Define strategies
    print("\n" + "=" * 70)
    print("Defining Trading Strategies")
    print("=" * 70)
    
    strategies = []
    
    # 1. RSI Strategy
    rsi_config = StrategyConfig(
        strategy_name="RSI",
        initial_capital=10000.0,
        position_size=0.1,
        stop_loss_pct=0.05,
        take_profit_pct=0.10,
        fee_rate=0.001,
        slippage_rate=0.0005,
        indicator_config=IndicatorConfig(
            rsi_period=14,
            rsi_overbought=70,
            rsi_oversold=30
        )
    )
    rsi_strategy = RSIStrategy(rsi_config)
    strategies.append(rsi_strategy)
    print("\n1. RSI Strategy")
    print(f"   - Position size: {rsi_config.position_size * 100}%")
    print(f"   - Stop loss: {rsi_config.stop_loss_pct * 100}%")
    print(f"   - Take profit: {rsi_config.take_profit_pct * 100}%")
    
    # 2. MACD Strategy
    macd_config = StrategyConfig(
        strategy_name="MACD",
        initial_capital=10000.0,
        position_size=0.1,
        stop_loss_pct=0.05,
        take_profit_pct=0.10,
        fee_rate=0.001,
        slippage_rate=0.0005,
        indicator_config=IndicatorConfig(
            macd_fast=12,
            macd_slow=26,
            macd_signal=9
        )
    )
    macd_strategy = MACDStrategy(macd_config)
    strategies.append(macd_strategy)
    print("\n2. MACD Strategy")
    print(f"   - Position size: {macd_config.position_size * 100}%")
    print(f"   - Stop loss: {macd_config.stop_loss_pct * 100}%")
    
    # 3. Bollinger Bands Strategy
    bb_config = StrategyConfig(
        strategy_name="BollingerBands",
        initial_capital=10000.0,
        position_size=0.1,
        stop_loss_pct=0.05,
        take_profit_pct=0.10,
        fee_rate=0.001,
        slippage_rate=0.0005,
        indicator_config=IndicatorConfig(
            bb_period=20,
            bb_std_dev=2.0
        )
    )
    bb_strategy = BollingerBandStrategy(bb_config)
    strategies.append(bb_strategy)
    print("\n3. Bollinger Bands Strategy")
    print(f"   - Position size: {bb_config.position_size * 100}%")
    
    # 4. SMA Crossover Strategy
    sma_config = StrategyConfig(
        strategy_name="SMACrossover",
        initial_capital=10000.0,
        position_size=0.1,
        stop_loss_pct=0.05,
        take_profit_pct=0.10,
        fee_rate=0.001,
        slippage_rate=0.0005,
        indicator_config=IndicatorConfig(
            sma_short=20,
            sma_long=50
        )
    )
    sma_strategy = SMACrossoverStrategy(sma_config)
    strategies.append(sma_strategy)
    print("\n4. SMA Crossover Strategy")
    print(f"   - SMA Short: {sma_config.indicator_config.sma_short}")
    print(f"   - SMA Long: {sma_config.indicator_config.sma_long}")
    
    # 5. Mean Reversion Strategy
    mr_config = StrategyConfig(
        strategy_name="MeanReversion",
        initial_capital=10000.0,
        position_size=0.1,
        stop_loss_pct=0.05,
        take_profit_pct=0.10,
        fee_rate=0.001,
        slippage_rate=0.0005,
        indicator_config=IndicatorConfig(
            bb_period=20,
            bb_std_dev=2.0
        )
    )
    mr_strategy = MeanReversionStrategy(mr_config)
    strategies.append(mr_strategy)
    print("\n5. Mean Reversion Strategy")
    print(f"   - Uses Bollinger Bands %B for signals")
    
    # 6. Multi-Indicator Strategy
    multi_config = StrategyConfig(
        strategy_name="MultiIndicator",
        initial_capital=10000.0,
        position_size=0.1,
        stop_loss_pct=0.05,
        take_profit_pct=0.10,
        fee_rate=0.001,
        slippage_rate=0.0005,
        indicator_config=IndicatorConfig()
    )
    multi_strategy = MultiIndicatorStrategy(multi_config)
    strategies.append(multi_strategy)
    print("\n6. Multi-Indicator Strategy")
    print(f"   - Combines signals from multiple indicators")
    
    # 7. AI Strategy (if enabled)
    if use_ai:
        ai_config = StrategyConfig(
            strategy_name="AI",
            initial_capital=10000.0,
            position_size=0.1,
            stop_loss_pct=0.05,
            take_profit_pct=0.10,
            fee_rate=0.001,
            slippage_rate=0.0005,
            indicator_config=IndicatorConfig(
                ai_forecast_horizon=120,
                ai_trend_threshold=0.02
            )
        )
        ai_strategy = AIStrategy(ai_config)
        strategies.append(ai_strategy)
        print("\n7. AI Strategy")
        print(f"   - Uses Kronos predictions for signals")
    
    # Run backtests
    print("\n" + "=" * 70)
    print("Running Backtests")
    print("=" * 70)
    
    results = engine.run_multi_strategy_backtest(strategies, df, pred_df)
    
    # Display results
    print("\n" + "=" * 70)
    print("Backtest Results Summary")
    print("=" * 70)
    
    comparison_df = engine.get_comparison_dataframe()
    print("\nPerformance Comparison:")
    print(comparison_df.to_string(index=False))
    
    # Get best strategy
    best_strategy = engine.get_best_strategy('total_return')
    print(f"\nBest Strategy by Total Return: {best_strategy}")
    
    best_sharpe = engine.get_best_strategy('sharpe_ratio')
    print(f"Best Strategy by Sharpe Ratio: {best_sharpe}")
    
    # Visualize
    print("\n" + "=" * 70)
    print("Creating Visualizations")
    print("=" * 70)
    
    # Create directories
    os.makedirs("plots", exist_ok=True)
    os.makedirs("data", exist_ok=True)
    
    # Plot 1: Multi-strategy equity comparison
    print("\n1. Creating multi-strategy equity comparison...")
    fig1 = visualizer.plot_multi_equity(
        engine,
        title="Multi-Strategy Equity Comparison",
        save_path="plots/multi_equity.png"
    )
    print("   Saved to: plots/multi_equity.png")
    
    # Plot 2: Performance comparison
    print("\n2. Creating performance metrics comparison...")
    fig2 = visualizer.plot_performance_comparison(
        engine,
        title="Performance Metrics Comparison",
        save_path="plots/performance_comparison.png"
    )
    print("   Saved to: plots/performance_comparison.png")
    
    # Plot 3: Correlation matrix
    print("\n3. Creating strategy correlation matrix...")
    try:
        fig3 = visualizer.plot_correlation_matrix(
            engine,
            title="Strategy Returns Correlation Matrix",
            save_path="plots/correlation_matrix.png"
        )
        print("   Saved to: plots/correlation_matrix.png")
    except Exception as e:
        print(f"   Skipped: {e}")
    
    # Plot 4: Dashboard
    print("\n4. Creating comprehensive dashboard...")
    fig4 = visualizer.plot_dashboard(
        engine,
        title="Backtest Dashboard",
        save_path="plots/dashboard.png"
    )
    print("   Saved to: plots/dashboard.png")
    
    # Plot individual strategy visualizations
    print("\n5. Creating individual strategy visualizations...")
    for name, result in results.items():
        # Equity curve
        fig = visualizer.plot_equity_curve(
            result,
            title=f"{name} Equity Curve",
            save_path=f"plots/{name}_equity.png"
        )
        print(f"   Saved: plots/{name}_equity.png")
        
        # Drawdown
        fig = visualizer.plot_drawdown(
            result,
            title=f"{name} Drawdown",
            save_path=f"plots/{name}_drawdown.png"
        )
        print(f"   Saved: plots/{name}_drawdown.png")
        
        # Returns distribution
        if len(result.returns) > 1:
            fig = visualizer.plot_returns_distribution(
                result,
                title=f"{name} Returns Distribution",
                save_path=f"plots/{name}_returns.png"
            )
            print(f"   Saved: plots/{name}_returns.png")
    
    # Save comparison data
    print("\n" + "=" * 70)
    print("Saving Data")
    print("=" * 70)
    
    comparison_df.to_csv("data/strategy_comparison.csv", index=False)
    print("\nStrategy comparison saved to: data/strategy_comparison.csv")
    
    for name, result in results.items():
        trades_df = result.to_dataframe()
        trades_df.to_csv(f"data/{name}_trades.csv", index=False)
        print(f"{name} trades saved to: data/{name}_trades.csv")
    
    # Display detailed results for each strategy
    print("\n" + "=" * 70)
    print("Detailed Strategy Results")
    print("=" * 70)
    
    for name, result in results.items():
        print(f"\n{name}:")
        print(f"  - Total Trades: {result.total_trades}")
        print(f"  - Winning Trades: {result.winning_trades}")
        print(f"  - Losing Trades: {result.losing_trades}")
        if result.performance:
            perf = result.performance
            print(f"  - Total Return: {perf.total_return * 100:.2f}%")
            print(f"  - Annualized Return: {perf.annualized_return * 100:.2f}%")
            print(f"  - Max Drawdown: {perf.max_drawdown * 100:.2f}%")
            print(f"  - Sharpe Ratio: {perf.sharpe_ratio:.4f}")
            print(f"  - Sortino Ratio: {perf.sortino_ratio:.4f}")
            print(f"  - Win Rate: {perf.win_rate * 100:.2f}%")
            print(f"  - Profit Factor: {perf.profit_factor:.4f}")
            print(f"  - Avg Win: {perf.avg_win * 100:.2f}%")
            print(f"  - Avg Loss: {perf.avg_loss * 100:.2f}%")
    
    print("\n" + "=" * 70)
    print("Example Complete!")
    print("=" * 70)
    print("\nCheck the 'plots/' directory for generated visualizations.")
    print("Check the 'data/' directory for saved data files.")
    
    # Return results for further analysis
    return engine, visualizer, results


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Multi-Strategy Backtesting Framework - Example Usage"
    )
    parser.add_argument(
        'csv_path',
        nargs='?',
        default=None,
        help="Path to CSV file with OHLCV data"
    )
    parser.add_argument(
        '--no-ai',
        action='store_true',
        help="Disable AI-based strategies"
    )
    
    args = parser.parse_args()
    
    # Create directories if they don't exist
    os.makedirs("plots", exist_ok=True)
    os.makedirs("data", exist_ok=True)
    
    # Run example
    try:
        run_example(args.csv_path, use_ai=not args.no_ai)
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
