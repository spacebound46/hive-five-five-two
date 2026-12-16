#!/usr/bin/env python3
"""
Example usage of the Signal Generator for converting Kronos predictions into trading signals.

This script demonstrates how to:
1. Generate predictions using Kronos (or sample data)
2. Create signals from predictions
3. Analyze signal strength and confidence
4. Get consensus signals
5. Visualize signals

Usage:
    python example_signals.py [csv_path] [--no-ai]

Example:
    python example_signals.py data/cache/coinbaseexchange/BTC_USD_1h.csv
    python example_signals.py --no-ai
"""

import sys
import argparse
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Optional, List
from signal_generator import (
    SignalGenerator, SignalConfig, Signal, SignalType, SignalCategory, SignalBatch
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
    
    # Generate volume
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
    
    # Generate synthetic predictions with different scenarios
    # First third: upward trend
    n1 = horizon // 3
    n2 = horizon // 3
    n3 = horizon - n1 - n2
    
    trend1 = np.linspace(0, 0.05, n1)
    noise1 = np.random.normal(0, 0.005, n1).cumsum()
    
    # Middle third: consolidation
    trend2 = np.zeros(n2)
    noise2 = np.random.normal(0, 0.002, n2).cumsum()
    
    # Last third: downward trend
    trend3 = np.linspace(0, -0.03, n3)
    noise3 = np.random.normal(0, 0.005, n3).cumsum()
    
    # Combine
    trend = np.concatenate([trend1, trend2, trend3])
    noise = np.concatenate([noise1, noise2, noise3])
    
    pred_close = last_close * (1 + trend + noise)
    pred_open = pred_close * (1 + np.random.normal(0, 0.001, horizon))
    pred_high = pred_close * (1 + np.abs(np.random.normal(0, 0.008, horizon)))
    pred_low = pred_close * (1 - np.abs(np.random.normal(0, 0.008, horizon)))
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
    )
    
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


def plot_signals_over_time(
    df: pd.DataFrame,
    signal_batches: List[SignalBatch],
    title: str = "Signals Over Time",
    save_path: Optional[str] = None
):
    """Plot signals over time."""
    if not signal_batches:
        print("No signal batches to plot")
        return
    
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(16, 12), dpi=120, sharex=True)
    
    # Plot price
    ax1.plot(df.index, df['close'], label='Price', color='black', linewidth=2)
    ax1.set_ylabel('Price', fontsize=12)
    ax1.set_title(title, fontsize=16, fontweight='bold')
    ax1.grid(True, alpha=0.3)
    
    # Plot signal strength by category
    categories = {}
    for batch in signal_batches:
        for signal in batch.signals:
            if signal.category.value not in categories:
                categories[signal.category.value] = []
            categories[signal.category.value].append((signal.timestamp, signal.strength))
    
    colors = ['blue', 'green', 'red', 'orange', 'purple', 'brown']
    for i, (category, values) in enumerate(categories.items()):
        if values:
            timestamps, strengths = zip(*values)
            ax2.plot(timestamps, strengths, 
                   label=category, color=colors[i % len(colors)], 
                   linewidth=2, alpha=0.8)
    
    ax2.set_ylabel('Signal Strength', fontsize=12)
    ax2.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
    ax2.legend(fontsize=10, loc='best')
    ax2.grid(True, alpha=0.3)
    
    # Plot consensus signals
    consensus_timestamps = []
    consensus_values = []
    for batch in signal_batches:
        if batch.consensus_signal:
            consensus_timestamps.append(batch.consensus_signal.timestamp)
            if batch.consensus_signal.signal_type in [SignalType.STRONG_BUY, SignalType.BUY, SignalType.WEAK_BUY]:
                consensus_values.append(1.0)
            elif batch.consensus_signal.signal_type in [SignalType.STRONG_SELL, SignalType.SELL, SignalType.WEAK_SELL]:
                consensus_values.append(-1.0)
            else:
                consensus_values.append(0.0)
    
    if consensus_timestamps:
        ax3.plot(consensus_timestamps, consensus_values, 
                label='Consensus', color='black', linewidth=3, marker='o', markersize=8)
        ax3.axhline(y=1.0, color='green', linestyle='--', alpha=0.5, label='Buy')
        ax3.axhline(y=-1.0, color='red', linestyle='--', alpha=0.5, label='Sell')
        ax3.axhline(y=0.0, color='gray', linestyle='--', alpha=0.5, label='Neutral')
        ax3.set_ylabel('Consensus', fontsize=12)
        ax3.set_yticks([-1, 0, 1])
        ax3.set_yticklabels(['Sell', 'Neutral', 'Buy'])
        ax3.legend(fontsize=10, loc='best')
        ax3.grid(True, alpha=0.3)
    
    # Format x-axis
    for ax in [ax1, ax2, ax3]:
        if isinstance(df.index, pd.DatetimeIndex):
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M'))
            ax.xaxis.set_major_locator(mdates.AutoDateLocator())
            plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
    
    plt.tight_layout()
    
    if save_path:
        fig.savefig(save_path, dpi=120, bbox_inches='tight')
        plt.close(fig)
    
    return fig


def plot_signal_heatmap(
    signal_batches: List[SignalBatch],
    title: str = "Signal Heatmap",
    save_path: Optional[str] = None
):
    """Plot a heatmap of signal types over time."""
    if not signal_batches:
        print("No signal batches to plot")
        return
    
    # Collect signal data
    data = {}
    for batch in signal_batches:
        if batch.consensus_signal:
            timestamp = batch.consensus_signal.timestamp
            signal_type = batch.consensus_signal.signal_type.value
            data[timestamp] = signal_type
    
    if not data:
        print("No consensus signals to plot")
        return
    
    # Create DataFrame
    signal_df = pd.DataFrame.from_dict(data, orient='index', columns=['signal'])
    
    # Map signal types to numeric values for heatmap
    signal_map = {
        'strong_buy': 3,
        'buy': 2,
        'weak_buy': 1,
        'neutral': 0,
        'weak_sell': -1,
        'sell': -2,
        'strong_sell': -3
    }
    signal_df['value'] = signal_df['signal'].map(signal_map)
    
    # Create heatmap
    fig, ax = plt.subplots(figsize=(16, 4), dpi=120)
    
    # Create a matrix for the heatmap
    # We'll use a simple approach: one row for signal values
    values = signal_df['value'].values.reshape(1, -1)
    
    # Create custom colormap
    cmap = plt.cm.RdYlGn
    
    # Plot heatmap
    im = ax.imshow(values, cmap=cmap, aspect='auto', vmin=-3, vmax=3)
    
    # Add colorbar with custom labels
    cbar = fig.colorbar(im, ax=ax, ticks=[-3, -2, -1, 0, 1, 2, 3])
    cbar.ax.set_yticklabels(['Strong Sell', 'Sell', 'Weak Sell', 'Neutral', 'Weak Buy', 'Buy', 'Strong Buy'])
    
    # Format x-axis
    if isinstance(signal_df.index, pd.DatetimeIndex):
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M'))
        ax.xaxis.set_major_locator(mdates.AutoDateLocator())
        plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
    
    ax.set_title(title, fontsize=16, fontweight='bold')
    ax.set_yticks([])  # Hide y-axis
    
    plt.tight_layout()
    
    if save_path:
        fig.savefig(save_path, dpi=120, bbox_inches='tight')
        plt.close(fig)
    
    return fig


def plot_signal_distribution(
    signal_batches: List[SignalBatch],
    title: str = "Signal Distribution",
    save_path: Optional[str] = None
):
    """Plot distribution of signal types."""
    if not signal_batches:
        print("No signal batches to plot")
        return
    
    # Count signal types
    signal_counts = {}
    for batch in signal_batches:
        for signal in batch.signals:
            signal_type = signal.signal_type.value
            signal_counts[signal_type] = signal_counts.get(signal_type, 0) + 1
    
    if not signal_counts:
        print("No signals to plot")
        return
    
    # Sort by signal type
    signal_order = ['strong_buy', 'buy', 'weak_buy', 'neutral', 'weak_sell', 'sell', 'strong_sell']
    counts = [signal_counts.get(st, 0) for st in signal_order]
    labels = ['Strong Buy', 'Buy', 'Weak Buy', 'Neutral', 'Weak Sell', 'Sell', 'Strong Sell']
    
    # Create colors
    colors = ['lime', 'green', 'lightgreen', 'gray', 'lightcoral', 'red', 'darkred']
    
    fig, ax = plt.subplots(figsize=(12, 6), dpi=120)
    
    bars = ax.bar(labels, counts, color=colors, alpha=0.8)
    
    # Add value labels
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
               f'{int(height)}', ha='center', va='bottom', fontsize=10)
    
    ax.set_title(title, fontsize=16, fontweight='bold')
    ax.set_ylabel('Count', fontsize=12)
    ax.set_xlabel('Signal Type', fontsize=12)
    ax.grid(True, alpha=0.3, axis='y')
    
    plt.tight_layout()
    
    if save_path:
        fig.savefig(save_path, dpi=120, bbox_inches='tight')
        plt.close(fig)
    
    return fig


def plot_signal_confidence(
    signal_batches: List[SignalBatch],
    title: str = "Signal Confidence Over Time",
    save_path: Optional[str] = None
):
    """Plot signal confidence over time."""
    if not signal_batches:
        print("No signal batches to plot")
        return
    
    # Collect confidence data
    timestamps = []
    confidences = []
    
    for batch in signal_batches:
        for signal in batch.signals:
            timestamps.append(signal.timestamp)
            confidences.append(signal.confidence)
    
    if not timestamps:
        print("No signals with confidence to plot")
        return
    
    fig, ax = plt.subplots(figsize=(14, 6), dpi=120)
    
    # Plot all confidences
    ax.scatter(timestamps, confidences, alpha=0.5, s=50, label='Individual Signals')
    
    # Plot average confidence
    df_conf = pd.DataFrame({'timestamp': timestamps, 'confidence': confidences})
    df_conf = df_conf.sort_values('timestamp')
    df_conf['avg_confidence'] = df_conf['confidence'].rolling(window=10, min_periods=1).mean()
    ax.plot(df_conf['timestamp'], df_conf['avg_confidence'], 
           color='red', linewidth=2, label='10-Period Avg')
    
    ax.axhline(y=0.5, color='gray', linestyle='--', alpha=0.5, label='Min Threshold')
    
    ax.set_title(title, fontsize=16, fontweight='bold')
    ax.set_ylabel('Confidence', fontsize=12)
    ax.set_xlabel('Time', fontsize=12)
    ax.set_ylim(0, 1)
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3)
    
    # Format x-axis
    if isinstance(timestamps[0], pd.Timestamp):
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
    print("Signal Generator - Converting Kronos Predictions to Trading Signals")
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
    print(f"\nLast price: ${df['close'].iloc[-1]:.2f}")
    
    # Generate predictions
    print("\n" + "=" * 70)
    print("Generating Sample Predictions")
    print("=" * 70)
    
    pred_df = generate_sample_predictions(df)
    print(f"\nGenerated {len(pred_df)} prediction points")
    print(f"Prediction range: {pred_df.index[0]} to {pred_df.index[-1]}")
    print(f"\nFirst predicted close: ${pred_df['close'].iloc[0]:.2f}")
    print(f"Last predicted close: ${pred_df['close'].iloc[-1]:.2f}")
    print(f"Predicted change: {(pred_df['close'].iloc[-1] - pred_df['close'].iloc[0]) / pred_df['close'].iloc[0] * 100:.2f}%")
    
    # Initialize signal generator
    print("\n" + "=" * 70)
    print("Initializing Signal Generator")
    print("=" * 70)
    
    config = SignalConfig(
        lookback_period=20,
        forecast_horizon=120,
        min_confidence=0.5,
        momentum_threshold=0.02,
        momentum_strong_threshold=0.05,
        mean_reversion_threshold=0.03,
        mean_reversion_std_multiplier=2.0,
        breakout_threshold=0.03,
        breakout_atr_multiplier=1.5,
        trend_period_short=10,
        trend_period_long=50,
        trend_slope_threshold=0.01,
        ai_momentum_weight=0.4,
        ai_trend_weight=0.3,
        ai_volatility_weight=0.3
    )
    
    signal_gen = SignalGenerator(config)
    print("\nSignal Generator initialized with configuration:")
    print(f"  - Lookback period: {config.lookback_period}")
    print(f"  - Forecast horizon: {config.forecast_horizon}")
    print(f"  - Min confidence: {config.min_confidence}")
    print(f"  - Momentum threshold: {config.momentum_threshold*100:.2f}%")
    
    # Generate signals at multiple points
    print("\n" + "=" * 70)
    print("Generating Signals")
    print("=" * 70)
    
    # Generate signals at regular intervals
    signal_batches = []
    num_signals = min(20, len(df) // 10)  # Generate ~20 signals
    step = max(1, len(df) // num_signals)
    
    for i in range(0, len(df), step):
        current_df = df.iloc[:i+1]
        current_timestamp = df.index[i]
        
        # Generate all signals for this point
        batch = signal_gen.generate_all_signals(current_df, pred_df, current_timestamp)
        signal_batches.append(batch)
        
        # Print summary
        if batch.consensus_signal:
            print(f"\n{i:4d}. {current_timestamp} - "
                  f"Consensus: {batch.consensus_signal.signal_type.value.upper()} "
                  f"(strength: {batch.consensus_signal.strength:.2f}, "
                  f"confidence: {batch.consensus_signal.confidence:.2f})")
        else:
            print(f"\n{i:4d}. {current_timestamp} - No consensus")
        
        # Print individual signals
        for signal in batch.signals:
            print(f"      {signal.category.value}: {signal.signal_type.value} "
                  f"(s={signal.strength:.2f}, c={signal.confidence:.2f})")
    
    # Display detailed results for the last batch
    print("\n" + "=" * 70)
    print("Detailed Results (Last Signal Point)")
    print("=" * 70)
    
    last_batch = signal_batches[-1]
    print(f"\nTimestamp: {last_batch.timestamp}")
    print(f"Number of signals: {len(last_batch.signals)}")
    
    if last_batch.consensus_signal:
        print(f"\nConsensus Signal:")
        print(f"  Type: {last_batch.consensus_signal.signal_type.value}")
        print(f"  Category: {last_batch.consensus_signal.category.value}")
        print(f"  Strength: {last_batch.consensus_signal.strength:.2f}")
        print(f"  Confidence: {last_batch.consensus_signal.confidence:.2f}")
        print(f"  Description: {last_batch.consensus_signal.description}")
    
    print(f"\nIndividual Signals:")
    for signal in last_batch.signals:
        print(f"\n  {signal.category.value}:")
        print(f"    Type: {signal.signal_type.value}")
        print(f"    Strength: {signal.strength:.2f}")
        print(f"    Confidence: {signal.confidence:.2f}")
        print(f"    Description: {signal.description}")
        if signal.metadata:
            print(f"    Metadata: {signal.metadata}")
    
    # Visualize
    print("\n" + "=" * 70)
    print("Creating Visualizations")
    print("=" * 70)
    
    # Create directories
    os.makedirs("plots", exist_ok=True)
    os.makedirs("data", exist_ok=True)
    
    # Plot 1: Signals over time
    print("\n1. Creating signals over time plot...")
    fig1 = plot_signals_over_time(
        df,
        signal_batches,
        title="Signals Over Time",
        save_path="plots/signals_over_time.png"
    )
    print("   Saved to: plots/signals_over_time.png")
    
    # Plot 2: Signal heatmap
    print("\n2. Creating signal heatmap...")
    fig2 = plot_signal_heatmap(
        signal_batches,
        title="Signal Heatmap",
        save_path="plots/signal_heatmap.png"
    )
    print("   Saved to: plots/signal_heatmap.png")
    
    # Plot 3: Signal distribution
    print("\n3. Creating signal distribution plot...")
    fig3 = plot_signal_distribution(
        signal_batches,
        title="Signal Distribution",
        save_path="plots/signal_distribution.png"
    )
    print("   Saved to: plots/signal_distribution.png")
    
    # Plot 4: Signal confidence
    print("\n4. Creating signal confidence plot...")
    fig4 = plot_signal_confidence(
        signal_batches,
        title="Signal Confidence Over Time",
        save_path="plots/signal_confidence.png"
    )
    print("   Saved to: plots/signal_confidence.png")
    
    # Save data
    print("\n" + "=" * 70)
    print("Saving Data")
    print("=" * 70)
    
    # Save all signals
    all_signals = []
    for i, batch in enumerate(signal_batches):
        for signal in batch.signals:
            signal_dict = signal.to_dict()
            signal_dict['batch_index'] = i
            signal_dict['timestamp_str'] = str(signal.timestamp) if signal.timestamp else ''
            all_signals.append(signal_dict)
    
    signals_df = pd.DataFrame(all_signals)
    signals_df.to_csv("data/all_signals.csv", index=False)
    print("\nAll signals saved to: data/all_signals.csv")
    
    # Save consensus signals
    consensus_signals = []
    for i, batch in enumerate(signal_batches):
        if batch.consensus_signal:
            signal_dict = batch.consensus_signal.to_dict()
            signal_dict['batch_index'] = i
            signal_dict['timestamp_str'] = str(batch.consensus_signal.timestamp) if batch.consensus_signal.timestamp else ''
            consensus_signals.append(signal_dict)
    
    if consensus_signals:
        consensus_df = pd.DataFrame(consensus_signals)
        consensus_df.to_csv("data/consensus_signals.csv", index=False)
        print("Consensus signals saved to: data/consensus_signals.csv")
    
    # Display statistics
    print("\n" + "=" * 70)
    print("Signal Statistics")
    print("=" * 70)
    
    signal_counts = {}
    for batch in signal_batches:
        for signal in batch.signals:
            signal_type = signal.signal_type.value
            signal_counts[signal_type] = signal_counts.get(signal_type, 0) + 1
    
    print("\nSignal Type Counts:")
    for signal_type, count in sorted(signal_counts.items(), key=lambda x: x[1], reverse=True):
        print(f"  {signal_type}: {count}")
    
    # Average confidence by category
    category_confidence = {}
    for batch in signal_batches:
        for signal in batch.signals:
            category = signal.category.value
            if category not in category_confidence:
                category_confidence[category] = []
            category_confidence[category].append(signal.confidence)
    
    print("\nAverage Confidence by Category:")
    for category, confidences in category_confidence.items():
        avg_conf = np.mean(confidences)
        print(f"  {category}: {avg_conf:.3f}")
    
    # Average strength by category
    category_strength = {}
    for batch in signal_batches:
        for signal in batch.signals:
            category = signal.category.value
            if category not in category_strength:
                category_strength[category] = []
            category_strength[category].append(signal.strength)
    
    print("\nAverage Strength by Category:")
    for category, strengths in category_strength.items():
        avg_strength = np.mean(strengths)
        print(f"  {category}: {avg_strength:.3f}")
    
    print("\n" + "=" * 70)
    print("Example Complete!")
    print("=" * 70)
    print("\nCheck the 'plots/' directory for generated visualizations.")
    print("Check the 'data/' directory for saved signal data.")
    
    return signal_gen, signal_batches


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Signal Generator - Example Usage"
    )
    parser.add_argument(
        'csv_path',
        nargs='?',
        default=None,
        help="Path to CSV file with OHLCV data"
    )
    
    args = parser.parse_args()
    
    # Create directories if they don't exist
    os.makedirs("plots", exist_ok=True)
    os.makedirs("data", exist_ok=True)
    
    # Run example
    try:
        run_example(args.csv_path)
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
