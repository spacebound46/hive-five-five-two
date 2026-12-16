#!/usr/bin/env python3
"""
Example usage of the Technical Indicators Library.

This script demonstrates how to:
1. Load OHLCV data
2. Compute technical indicators
3. Generate trading signals
4. Visualize indicators and signals
5. Integrate with Kronos AI predictions

Usage:
    python example_indicators.py [csv_path] [--no-ai]

Example:
    python example_indicators.py data/cache/coinbaseexchange/BTC_USD_1h.csv
    python example_indicators.py data/cache/kraken/ETH_USD_1h.csv --no-ai
"""

import sys
import argparse
import pandas as pd
import numpy as np
from datetime import datetime
from indicators import TechnicalIndicators, Signal, SignalType, IndicatorConfig
from visualize_indicators import IndicatorVisualizer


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
        use_ai: Whether to include AI-based indicators
    """
    print("=" * 60)
    print("Technical Indicators Library - Example Usage")
    print("=" * 60)
    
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
    
    # Initialize indicators
    print("\n" + "=" * 60)
    print("Initializing Technical Indicators")
    print("=" * 60)
    
    config = IndicatorConfig(
        rsi_period=14,
        rsi_overbought=70,
        rsi_oversold=30,
        macd_fast=12,
        macd_slow=26,
        macd_signal=9,
        bb_period=20,
        bb_std_dev=2.0,
        sma_short=20,
        sma_long=50,
        stoch_k_period=14,
        stoch_d_period=3
    )
    
    indicators = TechnicalIndicators(config)
    visualizer = IndicatorVisualizer(config)
    
    # Compute all indicators
    print("\nComputing all technical indicators...")
    df_with_indicators = indicators.compute_all_indicators(df)
    
    print(f"\nAdded {len(df_with_indicators.columns) - len(df.columns)} indicator columns")
    print(f"\nIndicator columns:")
    indicator_cols = [col for col in df_with_indicators.columns if col not in df.columns]
    for col in indicator_cols:
        print(f"  - {col}")
    
    # Show last few rows with indicators
    print(f"\nLast few rows with indicators:")
    print(df_with_indicators.tail())
    
    # Generate predictions if AI is enabled
    pred_df = None
    if use_ai:
        print("\n" + "=" * 60)
        print("Generating Sample AI Predictions")
        print("=" * 60)
        pred_df = generate_sample_predictions(df)
        print(f"\nGenerated {len(pred_df)} prediction points")
        print(f"\nFirst few predictions:")
        print(pred_df.head())
        
        # Compute AI indicators
        print("\nComputing AI-powered indicators...")
        df_with_indicators = indicators.compute_all_indicators(df, pred_df)
        
        # Show AI indicators
        ai_cols = ['ai_trend', 'ai_volatility', 'ai_momentum', 'ai_support', 'ai_resistance']
        print(f"\nAI Indicator values:")
        for col in ai_cols:
            if col in df_with_indicators.columns:
                val = df_with_indicators[col].iloc[-1]
                print(f"  - {col}: {val}")
    
    # Generate signals
    print("\n" + "=" * 60)
    print("Generating Trading Signals")
    print("=" * 60)
    
    all_signals = indicators.generate_all_signals(df, pred_df)
    
    print(f"\nGenerated signals from {len(all_signals)} indicator groups:")
    for indicator_name, signal_list in all_signals.items():
        print(f"\n  {indicator_name}:")
        print(f"    - Total signals: {len(signal_list)}")
        if signal_list:
            # Count by type
            type_counts = {}
            for signal in signal_list:
                sig_type = signal.signal_type.value
                type_counts[sig_type] = type_counts.get(sig_type, 0) + 1
            print(f"    - Signal types: {type_counts}")
            
            # Show most recent signal
            latest = signal_list[-1]
            print(f"    - Latest signal: {latest.signal_type.value} "
                  f"(strength: {latest.strength:.2f})")
    
    # Get consensus signal
    consensus = indicators.get_consensus_signal(df, pred_df)
    if consensus:
        print(f"\n  Consensus Signal:")
        print(f"    - Type: {consensus.signal_type.value}")
        print(f"    - Strength: {consensus.strength:.2f}")
        print(f"    - Description: {consensus.description}")
    
    # Visualize
    print("\n" + "=" * 60)
    print("Creating Visualizations")
    print("=" * 60)
    
    # Plot 1: Price with indicators
    print("\n1. Creating price with indicators plot...")
    fig1 = visualizer.plot_price_with_indicators(
        df_with_indicators,
        indicators_to_plot=['sma_short', 'sma_long', 'bb_upper', 'bb_lower'],
        signals=all_signals.get('rsi', []) + all_signals.get('macd', []),
        title="Price with Moving Averages and Bollinger Bands",
        save_path="plots/price_with_indicators.png"
    )
    print("   Saved to: plots/price_with_indicators.png")
    
    # Plot 2: RSI
    print("\n2. Creating RSI plot...")
    fig2 = visualizer.plot_rsi(
        df_with_indicators,
        signals=all_signals.get('rsi', []),
        title="RSI Indicator",
        save_path="plots/rsi.png"
    )
    print("   Saved to: plots/rsi.png")
    
    # Plot 3: MACD
    print("\n3. Creating MACD plot...")
    fig3 = visualizer.plot_macd(
        df_with_indicators,
        signals=all_signals.get('macd', []),
        title="MACD Indicator",
        save_path="plots/macd.png"
    )
    print("   Saved to: plots/macd.png")
    
    # Plot 4: Bollinger Bands
    print("\n4. Creating Bollinger Bands plot...")
    fig4 = visualizer.plot_bollinger_bands(
        df_with_indicators,
        signals=all_signals.get('bollinger', []),
        title="Bollinger Bands",
        save_path="plots/bollinger_bands.png"
    )
    print("   Saved to: plots/bollinger_bands.png")
    
    # Plot 5: All indicators dashboard
    print("\n5. Creating comprehensive dashboard...")
    fig5 = visualizer.plot_all_indicators(
        df_with_indicators,
        pred_df if use_ai else None,
        save_path="plots/all_indicators.png"
    )
    print("   Saved to: plots/all_indicators.png")
    
    # Plot 6: Signal summary
    print("\n6. Creating signal summary plot...")
    flat_signals = []
    for signal_list in all_signals.values():
        flat_signals.extend(signal_list)
    
    fig6 = visualizer.plot_signal_summary(
        flat_signals,
        title="Trading Signals Summary",
        save_path="plots/signal_summary.png"
    )
    print("   Saved to: plots/signal_summary.png")
    
    # Save data
    print("\n" + "=" * 60)
    print("Saving Data")
    print("=" * 60)
    
    df_with_indicators.to_csv("data/indicators_output.csv")
    print("\nIndicators saved to: data/indicators_output.csv")
    
    if pred_df is not None:
        pred_df.to_csv("data/predictions_output.csv")
        print("Predictions saved to: data/predictions_output.csv")
    
    print("\n" + "=" * 60)
    print("Example Complete!")
    print("=" * 60)
    print("\nCheck the 'plots/' directory for generated visualizations.")
    print("Check the 'data/' directory for saved data files.")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Technical Indicators Library - Example Usage"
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
        help="Disable AI-based indicators"
    )
    
    args = parser.parse_args()
    
    # Create directories if they don't exist
    import os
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
