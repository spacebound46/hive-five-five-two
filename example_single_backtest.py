#!/usr/bin/env python3
"""
Example usage of the Strategy Backtester for single-strategy testing.

This script demonstrates how to:
1. Define a simple signal function
2. Backtest with realistic market conditions
3. Analyze performance metrics
4. Integrate with AI predictions
5. Visualize results

Usage:
    python example_single_backtest.py [csv_path] [--no-ai]

Example:
    python example_single_backtest.py data/cache/coinbaseexchange/BTC_USD_1h.csv
    python example_single_backtest.py --no-ai
"""

import sys
import argparse
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Optional
from strategy_backtester import (
    StrategyBacktester, BacktestConfig, BacktestResult,
    Trade, TradeType, create_rsi_signal_function,
    create_macd_signal_function, create_ai_signal_function,
    create_combined_signal_function
)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import os


def generate_sample_data(num_points: int = 1000) -> pd.DataFrame:
    """Generate sample OHLCV data for demonstration."""
    np.random.seed(42)
    
    # Generate timestamps (5-minute intervals)
    timestamps = pd.date_range(
        end=datetime.now(),
        periods=num_points,
        freq='5min'
    )
    
    # Generate synthetic price data with trend and volatility
    base_price = 50000.0
    
    # Create a trend with oscillations
    trend = np.linspace(0, 0.3, num_points)  # 30% upward trend
    
    # Add volatility cycles
    volatility_cycle = np.sin(np.linspace(0, 4 * np.pi, num_points)) * 0.05
    
    # Add noise
    noise = np.random.normal(0, 0.01, num_points).cumsum()
    
    close = base_price * (1 + trend + volatility_cycle + noise)
    close = np.maximum(close, base_price * 0.7)  # Floor at 70% of base
    
    # Generate OHLC from close
    open_p = close * (1 + np.random.normal(0, 0.001, num_points))
    high = close * (1 + np.abs(np.random.normal(0, 0.008, num_points)))
    low = close * (1 - np.abs(np.random.normal(0, 0.008, num_points)))
    
    # Generate volume (higher volume during trends)
    volume = np.random.randint(100, 1000, num_points) * (1 + np.abs(trend * 15))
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
    """Generate sample predictions for demonstration."""
    np.random.seed(42)
    
    # Get last price
    last_close = df['close'].iloc[-1]
    
    # Generate synthetic predictions with trend
    trend = np.linspace(0, 0.08, horizon)  # 8% upward trend
    noise = np.random.normal(0, 0.008, horizon).cumsum()
    
    pred_close = last_close * (1 + trend + noise)
    pred_open = pred_close * (1 + np.random.normal(0, 0.001, horizon))
    pred_high = pred_close * (1 + np.abs(np.random.normal(0, 0.005, horizon)))
    pred_low = pred_close * (1 - np.abs(np.random.normal(0, 0.005, horizon)))
    pred_volume = df['volume'].iloc[-1] * (1 + np.random.normal(0, 0.1, horizon))
    pred_amount = pred_volume * pred_close
    
    # Generate timestamps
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


def plot_equity_curve(result: BacktestResult, title: str = "Equity Curve",
                      save_path: Optional[str] = None):
    """Plot equity curve with drawdown."""
    if result.equity_curve.empty:
        print("No equity curve data to plot")
        return
    
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10), dpi=120, sharex=True)
    
    # Plot equity
    ax1.plot(result.equity_curve.index, result.equity_curve, 
            label='Equity', color='blue', linewidth=2)
    ax1.set_ylabel('Equity ($)', fontsize=12)
    ax1.set_title(f'{title} - {result.strategy_name}', fontsize=16, fontweight='bold')
    ax1.legend(fontsize=10)
    ax1.grid(True, alpha=0.3)
    
    # Plot drawdown
    ax2.plot(result.drawdown_curve.index, result.drawdown_curve * 100, 
            label='Drawdown (%)', color='red', linewidth=2)
    ax2.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
    ax2.set_ylabel('Drawdown (%)', fontsize=12)
    ax2.set_xlabel('Time', fontsize=12)
    ax2.legend(fontsize=10)
    ax2.grid(True, alpha=0.3)
    
    # Format x-axis
    if isinstance(result.equity_curve.index, pd.DatetimeIndex):
        for ax in [ax1, ax2]:
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M'))
            ax.xaxis.set_major_locator(mdates.AutoDateLocator())
            plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
    
    plt.tight_layout()
    
    if save_path:
        fig.savefig(save_path, dpi=120, bbox_inches='tight')
        plt.close(fig)
    
    return fig


def plot_returns_distribution(result: BacktestResult, title: str = "Returns Distribution",
                             save_path: Optional[str] = None):
    """Plot returns distribution."""
    if result.returns.empty:
        print("No returns data to plot")
        return
    
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10), dpi=120, sharex=True)
    
    # Time series of returns
    ax1.plot(result.returns.index, result.returns * 100, 
            color='blue', linewidth=1, alpha=0.7)
    ax1.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
    ax1.set_ylabel('Return (%)', fontsize=12)
    ax1.set_title(f'{title} - {result.strategy_name}', fontsize=14, fontweight='bold')
    ax1.grid(True, alpha=0.3)
    
    # Histogram
    n, bins, patches = ax2.hist(result.returns * 100, bins=50, 
                                color='blue', alpha=0.7, edgecolor='black')
    ax2.axvline(x=0, color='red', linestyle='--', linewidth=2)
    ax2.set_ylabel('Frequency', fontsize=12)
    ax2.set_xlabel('Return (%)', fontsize=12)
    ax2.grid(True, alpha=0.3)
    
    # Format x-axis
    if isinstance(result.returns.index, pd.DatetimeIndex):
        ax1.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M'))
        ax1.xaxis.set_major_locator(mdates.AutoDateLocator())
        plt.setp(ax1.get_xticklabels(), rotation=45, ha='right')
    
    plt.tight_layout()
    
    if save_path:
        fig.savefig(save_path, dpi=120, bbox_inches='tight')
        plt.close(fig)
    
    return fig


def plot_trades(result: BacktestResult, df: pd.DataFrame, title: str = "Trade History",
                save_path: Optional[str] = None):
    """Plot price with buy/sell markers."""
    trades_df = result.to_dataframe()
    
    if trades_df.empty:
        print("No trades to plot")
        return
    
    fig, ax = plt.subplots(figsize=(14, 8), dpi=120)
    
    # Plot price
    ax.plot(df.index, df['close'], label='Price', color='black', linewidth=2, alpha=0.7)
    
    # Plot buy trades
    buy_trades = trades_df[trades_df['trade_type'] == 'buy']
    if not buy_trades.empty:
        ax.scatter(buy_trades['timestamp'], buy_trades['price'], 
                  color='green', marker='^', s=200, 
                  label='Buy', alpha=0.8, edgecolor='white', linewidth=2)
    
    # Plot sell trades
    sell_trades = trades_df[trades_df['trade_type'] == 'sell']
    if not sell_trades.empty:
        ax.scatter(sell_trades['timestamp'], sell_trades['price'], 
                  color='red', marker='v', s=200, 
                  label='Sell', alpha=0.8, edgecolor='white', linewidth=2)
    
    ax.set_title(f'{title} - {result.strategy_name}', fontsize=16, fontweight='bold')
    ax.set_ylabel('Price', fontsize=12)
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3)
    
    # Format x-axis
    if isinstance(df.index, pd.DatetimeIndex):
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M'))
        ax.xaxis.set_major_locator(mdates.AutoDateLocator())
        plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
    
    plt.tight_layout()
    
    if save_path:
        fig.savefig(save_path, dpi=120, bbox_inches='tight')
        plt.close(fig)
    
    return fig


def run_example(csv_path: str = None, use_ai: bool = True):
    """Run the example demonstration."""
    print("=" * 70)
    print("Strategy Backtester - Single-Strategy Testing Example")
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
    
    if 'amount' not in df.columns:
        df['amount'] = df['volume'] * df['close']
    
    print(f"\nData shape: {df.shape}")
    print(f"Date range: {df.index[0]} to {df.index[-1]}")
    
    # Generate predictions if AI is enabled
    pred_df = None
    if use_ai:
        print("\n" + "=" * 70)
        print("Generating Sample AI Predictions")
        print("=" * 70)
        pred_df = generate_sample_predictions(df)
        print(f"\nGenerated {len(pred_df)} prediction points")
    
    # Create backtester
    print("\n" + "=" * 70)
    print("Initializing Strategy Backtester")
    print("=" * 70)
    
    config = BacktestConfig(
        initial_capital=10000.0,
        fee_rate=0.001,  # 0.1%
        slippage_rate=0.0005,  # 0.05%
        position_size=0.1,  # 10% of capital per trade
        stop_loss_pct=0.05,  # 5%
        take_profit_pct=0.10,  # 10%
        max_drawdown_limit=0.50,  # 50%
        risk_free_rate=0.0
    )
    
    backtester = StrategyBacktester(config)
    
    # Create directories
    os.makedirs("plots", exist_ok=True)
    os.makedirs("data", exist_ok=True)
    
    # Test different strategies
    strategies = [
        ("RSI", create_rsi_signal_function(
            rsi_period=14, overbought=70, oversold=30,
            stop_loss_pct=0.05, take_profit_pct=0.10
        )),
        ("MACD", create_macd_signal_function(
            fast=12, slow=26, signal=9,
            stop_loss_pct=0.05, take_profit_pct=0.10
        )),
    ]
    
    if use_ai:
        strategies.append(("AI", create_ai_signal_function(
            trend_threshold=0.02,
            stop_loss_pct=0.05, take_profit_pct=0.10
        )))
        strategies.append(("Combined", create_combined_signal_function(
            rsi_weight=0.4, macd_weight=0.3, ai_weight=0.3,
            stop_loss_pct=0.05, take_profit_pct=0.10
        )))
    
    # Run backtests
    print("\n" + "=" * 70)
    print("Running Backtests")
    print("=" * 70)
    
    results = {}
    for name, signal_func in strategies:
        print(f"\nBacktesting {name} strategy...")
        result = backtester.run(df, signal_func, name, pred_df)
        results[name] = result
        
        print(f"  Trades: {len(result.trades)}")
        if result.performance:
            print(f"  Return: {result.performance.total_return*100:.2f}%")
            print(f"  Max Drawdown: {result.performance.max_drawdown*100:.2f}%")
            print(f"  Win Rate: {result.performance.win_rate*100:.2f}%")
    
    # Display detailed results
    print("\n" + "=" * 70)
    print("Detailed Results")
    print("=" * 70)
    
    for name, result in results.items():
        print(f"\n{name} Strategy:")
        print("-" * 50)
        if result.performance:
            p = result.performance
            print(f"  Total Trades: {p.total_trades}")
            print(f"  Winning: {p.winning_trades}, Losing: {p.losing_trades}")
            print(f"  Win Rate: {p.win_rate*100:.2f}%")
            print(f"  Total Return: {p.total_return*100:.2f}%")
            print(f"  Annualized Return: {p.annualized_return*100:.2f}%")
            print(f"  Max Drawdown: {p.max_drawdown*100:.2f}%")
            print(f"  Sharpe Ratio: {p.sharpe_ratio:.4f}")
            print(f"  Sortino Ratio: {p.sortino_ratio:.4f}")
            print(f"  Profit Factor: {p.profit_factor:.4f}")
            print(f"  Avg Win: {p.avg_win*100:.2f}%")
            print(f"  Avg Loss: {p.avg_loss*100:.2f}%")
            print(f"  Total Fees: ${p.total_fees:.2f}")
            print(f"  Total Slippage: ${p.total_slippage:.2f}")
        else:
            print("  No performance data")
    
    # Visualize
    print("\n" + "=" * 70)
    print("Creating Visualizations")
    print("=" * 70)
    
    for name, result in results.items():
        # Equity curve
        print(f"\nCreating visualizations for {name}...")
        plot_equity_curve(result, f"{name} Equity", f"plots/{name}_equity.png")
        print(f"  Saved: plots/{name}_equity.png")
        
        # Returns distribution
        plot_returns_distribution(result, f"{name} Returns", f"plots/{name}_returns.png")
        print(f"  Saved: plots/{name}_returns.png")
        
        # Trades
        plot_trades(result, df, f"{name} Trades", f"plots/{name}_trades.png")
        print(f"  Saved: plots/{name}_trades.png")
    
    # Save data
    print("\n" + "=" * 70)
    print("Saving Data")
    print("=" * 70)
    
    for name, result in results.items():
        trades_df = result.to_dataframe()
        trades_df.to_csv(f"data/{name}_trades.csv", index=False)
        print(f"  {name} trades saved to: data/{name}_trades.csv")
        
        if result.performance:
            perf_dict = result.performance.to_dict()
            perf_dict['strategy_name'] = name
            perf_df = pd.DataFrame([perf_dict])
            perf_df.to_csv(f"data/{name}_performance.csv", index=False)
            print(f"  {name} performance saved to: data/{name}_performance.csv")
    
    # Find best strategy
    print("\n" + "=" * 70)
    print("Summary")
    print("=" * 70)
    
    best_by_return = None
    best_return = -float('inf')
    best_by_sharpe = None
    best_sharpe = -float('inf')
    
    for name, result in results.items():
        if result.performance:
            if result.performance.total_return > best_return:
                best_return = result.performance.total_return
                best_by_return = name
            if result.performance.sharpe_ratio > best_sharpe:
                best_sharpe = result.performance.sharpe_ratio
                best_by_sharpe = name
    
    print(f"\nBest Strategy by Total Return: {best_by_return} ({best_return*100:.2f}%)")
    print(f"Best Strategy by Sharpe Ratio: {best_by_sharpe} ({best_sharpe:.4f})")
    
    print("\n" + "=" * 70)
    print("Example Complete!")
    print("=" * 70)
    print("\nCheck the 'plots/' directory for generated visualizations.")
    print("Check the 'data/' directory for saved data files.")
    
    return backtester, results


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Strategy Backtester - Single-Strategy Testing Example"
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
