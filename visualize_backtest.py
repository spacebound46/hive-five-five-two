"""
Visualization module for backtesting results and strategy comparison.

Provides comprehensive visualization tools for analyzing and comparing
trading strategy performance.
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import numpy as np
from typing import Optional, List, Dict, Any, Tuple
from backtest import BacktestEngine, BacktestResult, StrategyPortfolio
from strategies import Strategy, Trade, TradeType


class BacktestVisualizer:
    """
    Visualization class for backtesting results.
    """
    
    def __init__(self):
        """Initialize the visualizer."""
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
    
    def plot_equity_curve(self, result: BacktestResult,
                         title: str = "Equity Curve",
                         save_path: Optional[str] = None):
        """
        Plot equity curve for a single strategy.
        
        Args:
            result: Backtest result
            title: Plot title
            save_path: Optional path to save the figure
            
        Returns:
            matplotlib figure
        """
        if result.equity_curve.empty:
            raise ValueError("No equity curve data to plot")
        
        fig, ax = self._setup_plot(title, subplots=1)
        
        # Plot equity curve
        ax.plot(result.equity_curve.index, result.equity_curve, 
               label='Equity', color='blue', linewidth=2)
        
        # Plot drawdown
        ax2 = ax.twinx()
        ax2.plot(result.drawdown_curve.index, result.drawdown_curve * 100, 
                label='Drawdown (%)', color='red', linewidth=1.5, alpha=0.7)
        ax2.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
        
        # Format plot
        ax.set_title(f"{title} - {result.strategy_name}", fontsize=16, fontweight='bold')
        ax.set_ylabel('Equity', fontsize=12, color='blue')
        ax2.set_ylabel('Drawdown (%)', fontsize=12, color='red')
        ax.legend(loc='upper left', fontsize=10)
        ax2.legend(loc='upper right', fontsize=10)
        self._format_xaxis(ax, result.equity_curve)
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        return fig
    
    def plot_multi_equity(self, engine: BacktestEngine,
                         title: str = "Multi-Strategy Equity Comparison",
                         save_path: Optional[str] = None):
        """
        Plot equity curves for multiple strategies.
        
        Args:
            engine: Backtest engine with results
            title: Plot title
            save_path: Optional path to save the figure
            
        Returns:
            matplotlib figure
        """
        if not engine.results:
            raise ValueError("No backtest results to plot")
        
        fig, ax = self._setup_plot(title, subplots=1)
        
        colors = ['blue', 'green', 'red', 'orange', 'purple', 'brown', 'pink', 'gray']
        
        for i, (name, result) in enumerate(engine.results.items()):
            if not result.equity_curve.empty:
                color = colors[i % len(colors)]
                ax.plot(result.equity_curve.index, result.equity_curve, 
                       label=name, color=color, linewidth=2, alpha=0.8)
        
        # Plot combined equity if available
        if engine.combined_equity is not None:
            ax.plot(engine.combined_equity.index, engine.combined_equity, 
                   label='Combined (Equal-Weight)', color='black', 
                   linewidth=3, linestyle='--', alpha=0.7)
        
        # Format plot
        ax.set_title(title, fontsize=16, fontweight='bold')
        ax.set_ylabel('Equity', fontsize=12)
        ax.legend(fontsize=10, loc='best')
        ax.grid(True, alpha=0.3)
        
        # Format x-axis
        if engine.results:
            first_result = next(iter(engine.results.values()))
            self._format_xaxis(ax, first_result.equity_curve)
        
        plt.tight_layout()
        
        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        return fig
    
    def plot_returns_distribution(self, result: BacktestResult,
                                 title: str = "Returns Distribution",
                                 save_path: Optional[str] = None):
        """
        Plot returns distribution for a strategy.
        
        Args:
            result: Backtest result
            title: Plot title
            save_path: Optional path to save the figure
            
        Returns:
            matplotlib figure
        """
        if result.returns.empty:
            raise ValueError("No returns data to plot")
        
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=self.figsize, 
                                       dpi=self.dpi, sharex=True)
        plt.style.use(self.style)
        
        # Plot returns over time
        ax1.plot(result.returns.index, result.returns * 100, 
                color='blue', linewidth=1, alpha=0.7)
        ax1.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
        ax1.set_ylabel('Return (%)', fontsize=12)
        ax1.set_title(f"{title} - {result.strategy_name}", fontsize=14, fontweight='bold')
        ax1.grid(True, alpha=0.3)
        self._format_xaxis(ax1, result.returns)
        
        # Plot histogram
        n, bins, patches = ax2.hist(result.returns * 100, bins=50, 
                                    color='blue', alpha=0.7, edgecolor='black')
        ax2.axvline(x=0, color='red', linestyle='--', linewidth=2)
        ax2.set_ylabel('Frequency', fontsize=12)
        ax2.set_xlabel('Return (%)', fontsize=12)
        ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        return fig
    
    def plot_drawdown(self, result: BacktestResult,
                     title: str = "Drawdown Analysis",
                     save_path: Optional[str] = None):
        """
        Plot drawdown analysis for a strategy.
        
        Args:
            result: Backtest result
            title: Plot title
            save_path: Optional path to save the figure
            
        Returns:
            matplotlib figure
        """
        if result.drawdown_curve.empty:
            raise ValueError("No drawdown data to plot")
        
        fig, ax = self._setup_plot(title, subplots=1)
        
        # Plot drawdown
        ax.plot(result.drawdown_curve.index, result.drawdown_curve * 100, 
               color='red', linewidth=2)
        
        # Highlight max drawdown
        max_dd = result.drawdown_curve.max() * 100
        if max_dd > 0:
            ax.axhline(y=max_dd, color='darkred', linestyle='--', 
                     label=f'Max Drawdown: {max_dd:.2f}%')
        
        # Format plot
        ax.set_title(f"{title} - {result.strategy_name}", fontsize=16, fontweight='bold')
        ax.set_ylabel('Drawdown (%)', fontsize=12)
        ax.set_xlabel('Time', fontsize=12)
        ax.legend(fontsize=10)
        self._format_xaxis(ax, result.drawdown_curve)
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        return fig
    
    def plot_performance_comparison(self, engine: BacktestEngine,
                                   title: str = "Performance Metrics Comparison",
                                   save_path: Optional[str] = None):
        """
        Plot comparison of performance metrics across strategies.
        
        Args:
            engine: Backtest engine with results
            title: Plot title
            save_path: Optional path to save the figure
            
        Returns:
            matplotlib figure
        """
        comparison_df = engine.get_comparison_dataframe()
        
        if comparison_df.empty:
            raise ValueError("No comparison data to plot")
        
        # Select metrics to plot
        metrics = ['Total Return', 'Annualized Return', 'Max Drawdown', 
                   'Sharpe Ratio', 'Sortino Ratio', 'Win Rate', 'Profit Factor']
        
        # Filter to only numeric metrics
        numeric_metrics = [m for m in metrics if m in comparison_df.columns]
        
        fig, axes = plt.subplots(len(numeric_metrics), 1, 
                               figsize=(14, 5 * len(numeric_metrics)), 
                               dpi=self.dpi, sharex=True)
        plt.style.use(self.style)
        
        if len(numeric_metrics) == 1:
            axes = [axes]
        
        colors = ['blue', 'green', 'red', 'orange', 'purple', 'brown']
        
        for i, metric in enumerate(numeric_metrics):
            ax = axes[i]
            
            # Sort by metric value
            sorted_df = comparison_df.sort_values(metric, ascending=False)
            
            # Determine if higher is better
            higher_is_better = metric not in ['Max Drawdown']
            
            values = sorted_df[metric]
            labels = sorted_df['Strategy']
            
            bar_colors = [colors[j % len(colors)] for j in range(len(labels))]
            
            ax.barh(labels, values, color=bar_colors, alpha=0.8)
            
            ax.set_xlabel(metric, fontsize=12)
            ax.set_title(f"{metric} Comparison", fontsize=14, fontweight='bold')
            ax.grid(True, alpha=0.3, axis='x')
            
            # Add value labels
            for j, (label, value) in enumerate(zip(labels, values)):
                ax.text(value, j, f'{value:.4f}', va='center', ha='left' if higher_is_better else 'right',
                       fontsize=10)
        
        fig.suptitle(title, fontsize=16, fontweight='bold', y=0.98)
        
        plt.tight_layout()
        
        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        return fig
    
    def plot_trades(self, result: BacktestResult,
                   title: str = "Trade History",
                   save_path: Optional[str] = None):
        """
        Plot trade history with buy and sell markers.
        
        Args:
            result: Backtest result
            title: Plot title
            save_path: Optional path to save the figure
            
        Returns:
            matplotlib figure
        """
        trades_df = result.to_dataframe()
        
        if trades_df.empty:
            raise ValueError("No trades to plot")
        
        fig, ax = self._setup_plot(title, subplots=1)
        
        # Get price data
        price_df = result.equity_curve.to_frame('equity')
        
        # Plot equity
        ax.plot(price_df.index, price_df['equity'], 
               label='Equity', color='blue', linewidth=2)
        
        # Plot buy trades
        buy_trades = trades_df[trades_df['trade_type'] == 'buy']
        if not buy_trades.empty:
            ax.scatter(buy_trades['timestamp'], buy_trades['price'], 
                      color='green', marker='^', s=100, 
                      label='Buy', alpha=0.8)
        
        # Plot sell trades
        sell_trades = trades_df[trades_df['trade_type'] == 'sell']
        if not sell_trades.empty:
            ax.scatter(sell_trades['timestamp'], sell_trades['price'], 
                      color='red', marker='v', s=100, 
                      label='Sell', alpha=0.8)
        
        # Format plot
        ax.set_title(f"{title} - {result.strategy_name}", fontsize=16, fontweight='bold')
        ax.set_ylabel('Price / Equity', fontsize=12)
        ax.legend(fontsize=10)
        self._format_xaxis(ax, price_df)
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        return fig
    
    def plot_rolling_metrics(self, result: BacktestResult,
                           window: int = 30,
                           title: str = "Rolling Metrics",
                           save_path: Optional[str] = None):
        """
        Plot rolling performance metrics.
        
        Args:
            result: Backtest result
            window: Rolling window size
            title: Plot title
            save_path: Optional path to save the figure
            
        Returns:
            matplotlib figure
        """
        if result.returns.empty:
            raise ValueError("No returns data to plot")
        
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, 
                                                     figsize=(16, 12), 
                                                     dpi=self.dpi)
        plt.style.use(self.style)
        
        # Rolling return
        rolling_return = result.returns.rolling(window=window).mean() * 100
        ax1.plot(rolling_return.index, rolling_return, 
                color='blue', linewidth=2)
        ax1.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
        ax1.set_title(f'Rolling {window}-Period Return (%)', fontsize=14, fontweight='bold')
        ax1.set_ylabel('Return (%)', fontsize=12)
        ax1.grid(True, alpha=0.3)
        self._format_xaxis(ax1, rolling_return)
        
        # Rolling volatility
        rolling_vol = result.returns.rolling(window=window).std() * 100
        ax2.plot(rolling_vol.index, rolling_vol, 
                color='red', linewidth=2)
        ax2.set_title(f'Rolling {window}-Period Volatility (%)', fontsize=14, fontweight='bold')
        ax2.set_ylabel('Volatility (%)', fontsize=12)
        ax2.grid(True, alpha=0.3)
        self._format_xaxis(ax2, rolling_vol)
        
        # Rolling Sharpe ratio
        rolling_sharpe = (rolling_return / rolling_vol) * np.sqrt(365.25)
        ax3.plot(rolling_sharpe.index, rolling_sharpe, 
                color='green', linewidth=2)
        ax3.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
        ax3.set_title(f'Rolling {window}-Period Sharpe Ratio', fontsize=14, fontweight='bold')
        ax3.set_ylabel('Sharpe Ratio', fontsize=12)
        ax3.grid(True, alpha=0.3)
        self._format_xaxis(ax3, rolling_sharpe)
        
        # Rolling max drawdown
        rolling_dd = result.drawdown_curve.rolling(window=window).max() * 100
        ax4.plot(rolling_dd.index, rolling_dd, 
                color='purple', linewidth=2)
        ax4.set_title(f'Rolling {window}-Period Max Drawdown (%)', fontsize=14, fontweight='bold')
        ax4.set_ylabel('Drawdown (%)', fontsize=12)
        ax4.grid(True, alpha=0.3)
        self._format_xaxis(ax4, rolling_dd)
        
        fig.suptitle(f"{title} - {result.strategy_name}", fontsize=16, fontweight='bold')
        
        plt.tight_layout()
        
        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        return fig
    
    def plot_correlation_matrix(self, engine: BacktestEngine,
                               title: str = "Strategy Correlation Matrix",
                               save_path: Optional[str] = None):
        """
        Plot correlation matrix of strategy returns.
        
        Args:
            engine: Backtest engine with results
            title: Plot title
            save_path: Optional path to save the figure
            
        Returns:
            matplotlib figure
        """
        if not engine.results:
            raise ValueError("No backtest results to plot")
        
        # Collect all returns
        returns_df = pd.DataFrame()
        for name, result in engine.results.items():
            if not result.returns.empty:
                returns_df[name] = result.returns
        
        if returns_df.empty:
            raise ValueError("No returns data to plot")
        
        # Calculate correlation
        corr_matrix = returns_df.corr()
        
        fig, ax = plt.subplots(figsize=(10, 8), dpi=self.dpi)
        plt.style.use(self.style)
        
        # Create heatmap
        cax = ax.matshow(corr_matrix, vmin=-1, vmax=1, cmap='coolwarm')
        
        # Add labels
        ax.set_xticks(range(len(corr_matrix.columns)))
        ax.set_yticks(range(len(corr_matrix.columns)))
        ax.set_xticklabels(corr_matrix.columns, rotation=45, ha='left')
        ax.set_yticklabels(corr_matrix.columns)
        
        # Add colorbar
        fig.colorbar(cax)
        
        # Add value annotations
        for i in range(len(corr_matrix.columns)):
            for j in range(len(corr_matrix.columns)):
                text = ax.text(j, i, f'{corr_matrix.iloc[i, j]:.2f}',
                              ha='center', va='center', color='black' if abs(corr_matrix.iloc[i, j]) < 0.7 else 'white')
        
        ax.set_title(title, fontsize=16, fontweight='bold')
        
        plt.tight_layout()
        
        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        return fig
    
    def plot_dashboard(self, engine: BacktestEngine,
                      title: str = "Backtest Dashboard",
                      save_path: Optional[str] = None):
        """
        Create a comprehensive dashboard with all visualizations.
        
        Args:
            engine: Backtest engine with results
            title: Plot title
            save_path: Optional path to save the figure
            
        Returns:
            matplotlib figure
        """
        if not engine.results:
            raise ValueError("No backtest results to plot")
        
        # Create subplots
        plt.style.use(self.style)
        
        n_strategies = len(engine.results)
        
        # Calculate grid size
        rows = min(n_strategies + 2, 6)
        cols = 2
        
        fig = plt.figure(figsize=(20, 5 * rows), dpi=self.dpi)
        
        # Plot 1: Multi-strategy equity
        ax1 = plt.subplot(rows, cols, (1, 2))
        colors = ['blue', 'green', 'red', 'orange', 'purple', 'brown']
        for i, (name, result) in enumerate(engine.results.items()):
            if not result.equity_curve.empty:
                color = colors[i % len(colors)]
                ax1.plot(result.equity_curve.index, result.equity_curve, 
                        label=name, color=color, linewidth=2, alpha=0.8)
        if engine.combined_equity is not None:
            ax1.plot(engine.combined_equity.index, engine.combined_equity, 
                    label='Combined', color='black', linewidth=3, linestyle='--')
        ax1.set_title('Multi-Strategy Equity Comparison', fontsize=14, fontweight='bold')
        ax1.set_ylabel('Equity', fontsize=12)
        ax1.legend(fontsize=10, loc='best')
        ax1.grid(True, alpha=0.3)
        
        # Plot 2: Performance comparison
        ax2 = plt.subplot(rows, cols, (3, 4))
        comparison_df = engine.get_comparison_dataframe()
        if not comparison_df.empty:
            metrics = ['Total Return', 'Annualized Return', 'Max Drawdown', 'Sharpe Ratio']
            for m in metrics:
                if m in comparison_df.columns:
                    sorted_df = comparison_df.sort_values(m, ascending=False)
                    values = sorted_df[m]
                    labels = sorted_df['Strategy']
                    ax2.barh(labels, values, alpha=0.8, label=m)
        ax2.set_title('Performance Metrics', fontsize=14, fontweight='bold')
        ax2.legend(fontsize=8)
        ax2.grid(True, alpha=0.3, axis='x')
        
        # Plot individual strategy metrics
        plot_idx = 5
        for name, result in engine.results.items():
            if plot_idx >= rows * cols:
                break
            
            # Equity curve
            ax = plt.subplot(rows, cols, plot_idx)
            if not result.equity_curve.empty:
                ax.plot(result.equity_curve.index, result.equity_curve, 
                       color='blue', linewidth=2)
                ax.set_title(f'{name} Equity', fontsize=12, fontweight='bold')
                ax.set_ylabel('Equity', fontsize=10)
                ax.grid(True, alpha=0.3)
            
            plot_idx += 1
            
            # Drawdown
            if plot_idx >= rows * cols:
                break
            ax = plt.subplot(rows, cols, plot_idx)
            if not result.drawdown_curve.empty:
                ax.plot(result.drawdown_curve.index, result.drawdown_curve * 100, 
                       color='red', linewidth=2)
                ax.set_title(f'{name} Drawdown', fontsize=12, fontweight='bold')
                ax.set_ylabel('Drawdown (%)', fontsize=10)
                ax.grid(True, alpha=0.3)
            
            plot_idx += 1
        
        fig.suptitle(title, fontsize=18, fontweight='bold')
        
        plt.tight_layout()
        
        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        return fig
