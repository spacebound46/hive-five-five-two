"""
Visualization module for technical indicators and trading signals.

Provides functions to plot indicators alongside price data and signals.
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import numpy as np
from typing import Optional, List, Dict, Any
from indicators import TechnicalIndicators, Signal, SignalType, IndicatorConfig


class IndicatorVisualizer:
    """
    Visualization class for technical indicators and trading signals.
    """
    
    def __init__(self, config: Optional[IndicatorConfig] = None):
        """
        Initialize the visualizer.
        
        Args:
            config: Optional indicator configuration
        """
        self.indicators = TechnicalIndicators(config)
        self.figsize = (14, 10)
        self.dpi = 120
        self.style = 'seaborn-v0_8-darkgrid'
    
    def _setup_plot(self, title: str = "", subplots: int = 1) -> tuple:
        """Setup matplotlib figure and axes."""
        plt.style.use(self.style)
        if subplots == 1:
            fig, ax = plt.subplots(figsize=self.figsize, dpi=self.dpi)
            return fig, ax
        else:
            fig, axes = plt.subplots(subplots, 1, figsize=self.figsize, 
                                   dpi=self.dpi, sharex=True)
            return fig, axes
    
    def _format_xaxis(self, ax, df: pd.DataFrame):
        """Format x-axis for datetime index."""
        if isinstance(df.index, pd.DatetimeIndex):
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M'))
            ax.xaxis.set_major_locator(mdates.AutoDateLocator())
            plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
    
    def _add_signal_markers(self, ax, signals: List[Signal], 
                           df: pd.DataFrame, color_map: Dict[SignalType, str]):
        """Add signal markers to the plot."""
        for signal in signals:
            if signal.timestamp is None:
                continue
            if signal.timestamp not in df.index:
                continue
            
            idx = df.index.get_loc(signal.timestamp)
            close_price = df['close'].iloc[idx]
            
            signal_type = signal.signal_type
            color = color_map.get(signal_type, 'gray')
            marker = '^' if 'BULLISH' in signal_type.value else 'v'
            
            ax.scatter(signal.timestamp, close_price, 
                      color=color, marker=marker, 
                      s=100, alpha=0.8, 
                      label=f'{signal.indicator_name}: {signal_type.value}')
    
    def plot_price_with_indicators(self, df: pd.DataFrame,
                                  indicators_to_plot: List[str] = None,
                                  signals: Optional[List[Signal]] = None,
                                  title: str = "Price with Indicators",
                                  save_path: Optional[str] = None):
        """
        Plot price with selected indicators.
        
        Args:
            df: OHLCV DataFrame (must have 'close' column)
            indicators_to_plot: List of indicator names to plot
            signals: Optional list of signals to mark on the chart
            title: Plot title
            save_path: Optional path to save the figure
            
        Returns:
            matplotlib figure
        """
        if indicators_to_plot is None:
            indicators_to_plot = ['sma_short', 'sma_long', 'bb_upper', 'bb_lower']
        
        fig, ax = self._setup_plot(title, subplots=1)
        
        # Plot price
        ax.plot(df.index, df['close'], label='Close Price', 
                color='black', linewidth=2, alpha=0.8)
        
        # Plot indicators
        colors = ['blue', 'orange', 'red', 'green', 'purple', 'brown', 'pink', 'gray']
        for i, indicator in enumerate(indicators_to_plot):
            if indicator in df.columns:
                color = colors[i % len(colors)]
                ax.plot(df.index, df[indicator], 
                       label=indicator, color=color, linewidth=1.5, alpha=0.7)
        
        # Add signals
        color_map = {
            SignalType.BULLISH: 'green',
            SignalType.STRONG_BULLISH: 'lime',
            SignalType.BEARISH: 'red',
            SignalType.STRONG_BEARISH: 'darkred',
            SignalType.NEUTRAL: 'gray'
        }
        
        if signals:
            self._add_signal_markers(ax, signals, df, color_map)
        
        # Format plot
        ax.set_title(title, fontsize=16, fontweight='bold')
        ax.set_ylabel('Price', fontsize=12)
        ax.legend(fontsize=10, loc='best')
        self._format_xaxis(ax, df)
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        return fig
    
    def plot_rsi(self, df: pd.DataFrame, 
                 signals: Optional[List[Signal]] = None,
                 title: str = "RSI Indicator",
                 save_path: Optional[str] = None):
        """
        Plot RSI indicator.
        
        Args:
            df: DataFrame with RSI column
            signals: Optional RSI signals to mark
            title: Plot title
            save_path: Optional path to save the figure
            
        Returns:
            matplotlib figure
        """
        if 'rsi' not in df.columns:
            df = df.copy()
            df['rsi'] = self.indicators.rsi(df)
        
        fig, ax = self._setup_plot(title, subplots=1)
        
        # Plot RSI
        ax.plot(df.index, df['rsi'], label='RSI', color='purple', linewidth=2)
        
        # Add overbought/oversold lines
        ax.axhline(y=70, color='red', linestyle='--', alpha=0.5, label='Overbought (70)')
        ax.axhline(y=30, color='green', linestyle='--', alpha=0.5, label='Oversold (30)')
        ax.axhline(y=50, color='gray', linestyle=':', alpha=0.3, label='Neutral (50)')
        
        # Add signals
        if signals:
            color_map = {
                SignalType.BULLISH: 'green',
                SignalType.STRONG_BULLISH: 'lime',
                SignalType.BEARISH: 'red',
                SignalType.STRONG_BEARISH: 'darkred',
                SignalType.NEUTRAL: 'gray'
            }
            for signal in signals:
                if signal.indicator_name == 'rsi' and signal.timestamp:
                    if signal.timestamp in df.index:
                        idx = df.index.get_loc(signal.timestamp)
                        rsi_val = df['rsi'].iloc[idx]
                        color = color_map.get(signal.signal_type, 'gray')
                        marker = '^' if 'BULLISH' in signal.signal_type.value else 'v'
                        ax.scatter(signal.timestamp, rsi_val, 
                                  color=color, marker=marker, 
                                  s=100, alpha=0.8)
        
        # Format plot
        ax.set_title(title, fontsize=16, fontweight='bold')
        ax.set_ylabel('RSI', fontsize=12)
        ax.set_ylim(0, 100)
        ax.legend(fontsize=10, loc='best')
        self._format_xaxis(ax, df)
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        return fig
    
    def plot_macd(self, df: pd.DataFrame,
                  signals: Optional[List[Signal]] = None,
                  title: str = "MACD Indicator",
                  save_path: Optional[str] = None):
        """
        Plot MACD indicator.
        
        Args:
            df: OHLCV DataFrame
            signals: Optional MACD signals to mark
            title: Plot title
            save_path: Optional path to save the figure
            
        Returns:
            matplotlib figure
        """
        macd_line, signal_line, histogram = self.indicators.macd(df)
        
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=self.figsize, 
                                       dpi=self.dpi, sharex=True)
        plt.style.use(self.style)
        
        # Plot MACD and signal lines
        ax1.plot(df.index, macd_line, label='MACD Line', color='blue', linewidth=2)
        ax1.plot(df.index, signal_line, label='Signal Line', color='orange', linewidth=2)
        ax1.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
        ax1.set_ylabel('MACD', fontsize=12)
        ax1.legend(fontsize=10, loc='best')
        ax1.grid(True, alpha=0.3)
        
        # Plot histogram
        colors = [('green' if h >= 0 else 'red') for h in histogram]
        ax2.bar(df.index, histogram, color=colors, alpha=0.7, width=0.8)
        ax2.axhline(y=0, color='black', linewidth=1)
        ax2.set_ylabel('Histogram', fontsize=12)
        ax2.grid(True, alpha=0.3)
        
        # Add signals
        if signals:
            color_map = {
                SignalType.BULLISH: 'green',
                SignalType.STRONG_BULLISH: 'lime',
                SignalType.BEARISH: 'red',
                SignalType.STRONG_BEARISH: 'darkred',
                SignalType.NEUTRAL: 'gray'
            }
            for signal in signals:
                if signal.indicator_name == 'macd' and signal.timestamp:
                    if signal.timestamp in df.index:
                        idx = df.index.get_loc(signal.timestamp)
                        macd_val = macd_line.iloc[idx]
                        color = color_map.get(signal.signal_type, 'gray')
                        marker = '^' if 'BULLISH' in signal.signal_type.value else 'v'
                        ax1.scatter(signal.timestamp, macd_val, 
                                   color=color, marker=marker, 
                                   s=100, alpha=0.8)
        
        # Format plot
        fig.suptitle(title, fontsize=16, fontweight='bold')
        self._format_xaxis(ax2, df)
        
        plt.tight_layout()
        
        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        return fig
    
    def plot_bollinger_bands(self, df: pd.DataFrame,
                             signals: Optional[List[Signal]] = None,
                             title: str = "Bollinger Bands",
                             save_path: Optional[str] = None):
        """
        Plot Bollinger Bands.
        
        Args:
            df: OHLCV DataFrame
            signals: Optional Bollinger signals to mark
            title: Plot title
            save_path: Optional path to save the figure
            
        Returns:
            matplotlib figure
        """
        upper, middle, lower = self.indicators.bollinger_bands(df)
        
        fig, ax = self._setup_plot(title, subplots=1)
        
        # Plot bands
        ax.plot(df.index, df['close'], label='Close Price', 
                color='black', linewidth=2, alpha=0.8)
        ax.plot(df.index, upper, label='Upper Band', 
                color='red', linestyle='--', linewidth=1.5)
        ax.plot(df.index, middle, label='Middle Band', 
                color='blue', linestyle='-', linewidth=1.5)
        ax.plot(df.index, lower, label='Lower Band', 
                color='green', linestyle='--', linewidth=1.5)
        
        # Fill between bands
        ax.fill_between(df.index, lower, upper, alpha=0.1, color='gray')
        
        # Add signals
        if signals:
            color_map = {
                SignalType.BULLISH: 'green',
                SignalType.STRONG_BULLISH: 'lime',
                SignalType.BEARISH: 'red',
                SignalType.STRONG_BEARISH: 'darkred',
                SignalType.NEUTRAL: 'gray'
            }
            for signal in signals:
                if signal.indicator_name in ['bollinger_bands', 'bollinger_percent_b']:
                    if signal.timestamp and signal.timestamp in df.index:
                        idx = df.index.get_loc(signal.timestamp)
                        close_price = df['close'].iloc[idx]
                        color = color_map.get(signal.signal_type, 'gray')
                        marker = '^' if 'BULLISH' in signal.signal_type.value else 'v'
                        ax.scatter(signal.timestamp, close_price, 
                                  color=color, marker=marker, 
                                  s=100, alpha=0.8)
        
        # Format plot
        ax.set_title(title, fontsize=16, fontweight='bold')
        ax.set_ylabel('Price', fontsize=12)
        ax.legend(fontsize=10, loc='best')
        self._format_xaxis(ax, df)
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        return fig
    
    def plot_all_indicators(self, df: pd.DataFrame,
                           pred_df: Optional[pd.DataFrame] = None,
                           save_path: Optional[str] = None):
        """
        Plot all indicators in a comprehensive dashboard.
        
        Args:
            df: OHLCV DataFrame
            pred_df: Optional predicted DataFrame from Kronos
            save_path: Optional path to save the figure
            
        Returns:
            matplotlib figure
        """
        # Compute all indicators
        df_with_indicators = self.indicators.compute_all_indicators(df, pred_df)
        
        # Create subplots
        plt.style.use(self.style)
        fig = plt.figure(figsize=(16, 20), dpi=self.dpi)
        
        # Plot 1: Price with SMAs and Bollinger Bands
        ax1 = plt.subplot(5, 1, 1)
        ax1.plot(df_with_indicators.index, df_with_indicators['close'], 
                label='Close', color='black', linewidth=2)
        ax1.plot(df_with_indicators.index, df_with_indicators['sma_short'], 
                label=f'SMA {self.indicators.config.sma_short}', color='blue', linewidth=1.5)
        ax1.plot(df_with_indicators.index, df_with_indicators['sma_long'], 
                label=f'SMA {self.indicators.config.sma_long}', color='orange', linewidth=1.5)
        ax1.plot(df_with_indicators.index, df_with_indicators['bb_upper'], 
                label='BB Upper', color='red', linestyle='--', linewidth=1)
        ax1.plot(df_with_indicators.index, df_with_indicators['bb_lower'], 
                label='BB Lower', color='green', linestyle='--', linewidth=1)
        ax1.set_title('Price with Moving Averages and Bollinger Bands', 
                     fontsize=14, fontweight='bold')
        ax1.set_ylabel('Price')
        ax1.legend(fontsize=8)
        ax1.grid(True, alpha=0.3)
        
        # Plot 2: MACD
        ax2 = plt.subplot(5, 1, 2)
        ax2.plot(df_with_indicators.index, df_with_indicators['macd'], 
                label='MACD', color='blue', linewidth=1.5)
        ax2.plot(df_with_indicators.index, df_with_indicators['macd_signal'], 
                label='Signal', color='orange', linewidth=1.5)
        colors = [('green' if h >= 0 else 'red') for h in df_with_indicators['macd_histogram']]
        ax2.bar(df_with_indicators.index, df_with_indicators['macd_histogram'], 
               color=colors, alpha=0.7, width=0.8)
        ax2.set_title('MACD', fontsize=14, fontweight='bold')
        ax2.set_ylabel('MACD')
        ax2.legend(fontsize=8)
        ax2.grid(True, alpha=0.3)
        
        # Plot 3: RSI
        ax3 = plt.subplot(5, 1, 3)
        ax3.plot(df_with_indicators.index, df_with_indicators['rsi'], 
                label='RSI', color='purple', linewidth=2)
        ax3.axhline(y=70, color='red', linestyle='--', alpha=0.5)
        ax3.axhline(y=30, color='green', linestyle='--', alpha=0.5)
        ax3.axhline(y=50, color='gray', linestyle=':', alpha=0.3)
        ax3.set_title('RSI', fontsize=14, fontweight='bold')
        ax3.set_ylabel('RSI')
        ax3.set_ylim(0, 100)
        ax3.grid(True, alpha=0.3)
        
        # Plot 4: Stochastic
        ax4 = plt.subplot(5, 1, 4)
        ax4.plot(df_with_indicators.index, df_with_indicators['stoch_k'], 
                label='%K', color='blue', linewidth=1.5)
        ax4.plot(df_with_indicators.index, df_with_indicators['stoch_d'], 
                label='%D', color='orange', linewidth=1.5)
        ax4.axhline(y=80, color='red', linestyle='--', alpha=0.5)
        ax4.axhline(y=20, color='green', linestyle='--', alpha=0.5)
        ax4.set_title('Stochastic Oscillator', fontsize=14, fontweight='bold')
        ax4.set_ylabel('Stoch')
        ax4.set_ylim(0, 100)
        ax4.legend(fontsize=8)
        ax4.grid(True, alpha=0.3)
        
        # Plot 5: Volume
        ax5 = plt.subplot(5, 1, 5)
        volume_colors = [('green' if df_with_indicators['close'].iloc[i] >= 
                         df_with_indicators['close'].iloc[i-1] else 'red') 
                        if i > 0 else 'gray' 
                        for i in range(len(df_with_indicators))]
        ax5.bar(df_with_indicators.index, df_with_indicators['volume'], 
               color=volume_colors, alpha=0.7, width=0.8)
        ax5.plot(df_with_indicators.index, df_with_indicators['volume_sma'], 
                label='Volume SMA', color='blue', linewidth=1.5)
        ax5.set_title('Volume', fontsize=14, fontweight='bold')
        ax5.set_ylabel('Volume')
        ax5.legend(fontsize=8)
        ax5.grid(True, alpha=0.3)
        
        # Format x-axes
        for ax in [ax1, ax2, ax3, ax4, ax5]:
            if isinstance(df_with_indicators.index, pd.DatetimeIndex):
                ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M'))
                ax.xaxis.set_major_locator(mdates.AutoDateLocator())
                plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
        
        plt.tight_layout()
        
        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        return fig
    
    def plot_signal_summary(self, signals: List[Signal],
                           title: str = "Signal Summary",
                           save_path: Optional[str] = None):
        """
        Plot a summary of all signals.
        
        Args:
            signals: List of Signal objects
            title: Plot title
            save_path: Optional path to save the figure
            
        Returns:
            matplotlib figure
        """
        if not signals:
            raise ValueError("No signals to plot")
        
        # Group signals by type
        signal_types = {}
        for signal in signals:
            if signal.signal_type.value not in signal_types:
                signal_types[signal.signal_type.value] = []
            signal_types[signal.signal_type.value].append(signal)
        
        # Create figure
        fig, ax = self._setup_plot(title, subplots=1)
        
        # Color mapping
        colors = {
            'bullish': 'green',
            'strong_bullish': 'lime',
            'bearish': 'red',
            'strong_bearish': 'darkred',
            'neutral': 'gray'
        }
        
        # Plot signals by type
        bottom = 0
        for signal_type, signal_list in signal_types.items():
            count = len(signal_list)
            color = colors.get(signal_type, 'gray')
            ax.bar(signal_type, count, color=color, alpha=0.8, 
                  bottom=bottom, label=signal_type)
            bottom += count
        
        # Format plot
        ax.set_title(title, fontsize=16, fontweight='bold')
        ax.set_ylabel('Number of Signals', fontsize=12)
        ax.set_xlabel('Signal Type', fontsize=12)
        ax.legend(fontsize=10)
        ax.grid(True, alpha=0.3, axis='y')
        
        plt.tight_layout()
        
        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        return fig
