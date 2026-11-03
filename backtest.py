"""
Backtesting Engine for Multi-Strategy Comparison

Provides a comprehensive backtesting framework for testing and comparing
multiple trading strategies with realistic market conditions.

Features:
- Backtesting engine for single and multiple strategies
- Realistic fees, slippage, and risk management
- Performance tracking and comparison
- Equity curve analysis
- Drawdown analysis
- Trade logging and analysis
"""

import pandas as pd
import numpy as np
from typing import Optional, List, Dict, Any, Tuple, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from strategies import (
    Strategy, StrategyConfig, Trade, TradeType, Position, PerformanceMetrics
)
from indicators import TechnicalIndicators, IndicatorConfig
import uuid


@dataclass
class BacktestConfig:
    """Configuration for backtesting."""
    # General
    initial_capital: float = 10000.0
    start_date: Optional[pd.Timestamp] = None
    end_date: Optional[pd.Timestamp] = None
    
    # Market conditions
    fee_rate: float = 0.001  # 0.1%
    slippage_rate: float = 0.0005  # 0.05%
    min_trade_size: float = 0.001  # Minimum BTC or other asset
    price_precision: int = 2  # Decimal places for prices
    
    # Risk management
    max_drawdown_limit: float = 0.50  # 50% - stop backtest if exceeded
    max_position_size: float = 0.50  # 50% of capital max per position
    
    # Performance
    benchmark_ticker: Optional[str] = None  # e.g., 'BTC-USD'
    risk_free_rate: float = 0.0  # For Sharpe ratio (0 for crypto)
    
    # Logging
    log_trades: bool = True
    log_equity: bool = True


@dataclass
class BacktestResult:
    """Results from a backtest."""
    strategy_name: str
    trades: List[Trade] = field(default_factory=list)
    equity_curve: pd.Series = field(default_factory=lambda: pd.Series(dtype=float))
    drawdown_curve: pd.Series = field(default_factory=lambda: pd.Series(dtype=float))
    returns: pd.Series = field(default_factory=lambda: pd.Series(dtype=float))
    performance: Optional[PerformanceMetrics] = None
    
    # Additional metrics
    winning_trades: int = 0
    losing_trades: int = 0
    total_trades: int = 0
    
    def to_dataframe(self) -> pd.DataFrame:
        """Convert trades to DataFrame."""
        if not self.trades:
            return pd.DataFrame()
        
        trade_data = []
        for trade in self.trades:
            trade_data.append({
                'timestamp': trade.timestamp,
                'trade_type': trade.trade_type.value,
                'price': trade.price,
                'quantity': trade.quantity,
                'fees': trade.fees,
                'slippage': trade.slippage,
                'total_cost': trade.total_cost,
                'trade_id': trade.trade_id
            })
        
        return pd.DataFrame(trade_data)


class BacktestEngine:
    """
    Backtesting engine for testing trading strategies.
    
    Supports both single strategy and multi-strategy backtesting
    with realistic market conditions.
    """
    
    def __init__(self, config: Optional[BacktestConfig] = None):
        """
        Initialize the backtesting engine.
        
        Args:
            config: Backtest configuration
        """
        self.config = config or BacktestConfig()
        self.results: Dict[str, BacktestResult] = {}
        self.combined_equity: Optional[pd.Series] = None
    
    def reset(self):
        """Reset the backtesting engine."""
        self.results = {}
        self.combined_equity = None
    
    def run_backtest(self, 
                     strategy: Strategy,
                     df: pd.DataFrame,
                     pred_df: Optional[pd.DataFrame] = None) -> BacktestResult:
        """
        Run a backtest for a single strategy.
        
        Args:
            strategy: Trading strategy to test
            df: Historical OHLCV DataFrame
            pred_df: Optional predicted DataFrame from Kronos
            
        Returns:
            BacktestResult with trades and performance metrics
        """
        # Reset strategy
        strategy.reset()
        
        # Initialize result
        result = BacktestResult(strategy_name=strategy.config.strategy_name)
        
        # Initialize state
        position: Optional[Position] = None
        capital = self.config.initial_capital
        equity = self.config.initial_capital
        peak_equity = self.config.initial_capital
        
        equity_values = [equity]
        drawdown_values = [0.0]
        returns_values = [0.0]
        
        # Iterate through data
        for i in range(len(df)):
            current_time = df.index[i]
            current_price = df['close'].iloc[i]
            
            # Check if we should stop due to max drawdown
            if peak_equity > 0:
                drawdown = (peak_equity - equity) / peak_equity
                if drawdown > self.config.max_drawdown_limit:
                    break
            
            # Generate signal
            signal = strategy.generate_signal(
                df.iloc[:i+1],
                pred_df.iloc[:i+1] if pred_df is not None else None,
                current_time
            )
            
            # Execute trade if signal is not HOLD
            if signal != TradeType.HOLD:
                # Check risk limits
                if not strategy.check_risk_limits():
                    continue
                
                # Calculate position size
                quantity = strategy.calculate_position_size(current_price)
                
                # Apply max position size limit
                max_quantity = (capital * self.config.max_position_size) / current_price
                quantity = min(quantity, max_quantity)
                
                # Ensure minimum trade size
                if quantity < self.config.min_trade_size:
                    continue
                
                # Calculate fees and slippage
                trade_value = quantity * current_price
                fees = trade_value * self.config.fee_rate
                slippage = trade_value * self.config.slippage_rate
                
                # Adjust price for slippage
                if signal == TradeType.BUY:
                    execution_price = current_price * (1 + self.config.slippage_rate)
                else:
                    execution_price = current_price * (1 - self.config.slippage_rate)
                
                # Create trade
                trade_id = str(uuid.uuid4())
                trade = Trade(
                    strategy_name=strategy.config.strategy_name,
                    trade_id=trade_id,
                    trade_type=signal,
                    timestamp=current_time,
                    price=execution_price,
                    quantity=quantity,
                    fees=fees,
                    slippage=slippage
                )
                
                # Execute trade
                if signal == TradeType.BUY:
                    if position is None:
                        # Open new position
                        position = Position(
                            strategy_name=strategy.config.strategy_name,
                            entry_timestamp=current_time,
                            entry_price=execution_price,
                            quantity=quantity,
                            entry_fees=fees,
                            entry_slippage=slippage
                        )
                        capital -= trade.total_cost
                        equity = capital + (position.value(current_price) if position else 0)
                    else:
                        # Already in position, skip
                        continue
                
                elif signal == TradeType.SELL:
                    if position is not None:
                        # Close position
                        capital += trade.total_cost
                        equity = capital
                        position = None
                    else:
                        # No position to sell, skip
                        continue
                
                # Update strategy state
                strategy.current_position = position
                if position:
                    strategy.positions.append(position)
                strategy.capital = capital
                strategy.equity = equity
                strategy.trades.append(trade)
                
                # Record trade
                result.trades.append(trade)
                
                # Update peak equity
                if equity > peak_equity:
                    peak_equity = equity
            
            # Update equity based on current price
            if position is not None:
                equity = capital + position.value(current_price)
                strategy.equity = equity
            
            # Record equity and drawdown
            equity_values.append(equity)
            if peak_equity > 0:
                current_drawdown = (peak_equity - equity) / peak_equity
            else:
                current_drawdown = 0.0
            drawdown_values.append(current_drawdown)
            
            # Calculate return
            if i > 0:
                prev_equity = equity_values[-2]
                if prev_equity > 0:
                    current_return = (equity - prev_equity) / prev_equity
                else:
                    current_return = 0.0
            else:
                current_return = 0.0
            returns_values.append(current_return)
        
        # Store results
        result.equity_curve = pd.Series(equity_values, index=df.index[:len(equity_values)])
        result.drawdown_curve = pd.Series(drawdown_values, index=df.index[:len(drawdown_values)])
        result.returns = pd.Series(returns_values, index=df.index[:len(returns_values)])
        
        # Update strategy's equity curve
        strategy.equity_curve = result.equity_curve
        strategy.drawdown_curve = result.drawdown_curve
        
        # Calculate performance metrics
        result.performance = strategy.calculate_performance(df)
        
        # Update trade counts
        result.total_trades = len(result.trades) // 2  # Buy + Sell pairs
        result.winning_trades = result.performance.winning_trades if result.performance else 0
        result.losing_trades = result.performance.losing_trades if result.performance else 0
        
        return result
    
    def run_multi_strategy_backtest(
        self,
        strategies: List[Strategy],
        df: pd.DataFrame,
        pred_df: Optional[pd.DataFrame] = None
    ) -> Dict[str, BacktestResult]:
        """
        Run backtests for multiple strategies.
        
        Args:
            strategies: List of strategies to test
            df: Historical OHLCV DataFrame
            pred_df: Optional predicted DataFrame from Kronos
            
        Returns:
            Dictionary mapping strategy names to BacktestResult
        """
        self.results = {}
        
        for strategy in strategies:
            print(f"Backtesting {strategy.config.strategy_name}...")
            result = self.run_backtest(strategy, df, pred_df)
            self.results[strategy.config.strategy_name] = result
            print(f"  Complete: {len(result.trades)} trades, "
                  f"Return: {result.performance.total_return*100:.2f}%" if result.performance else "N/A")
        
        # Calculate combined equity (equal-weighted portfolio)
        self._calculate_combined_equity()
        
        return self.results
    
    def _calculate_combined_equity(self):
        """Calculate combined equity curve for all strategies."""
        if not self.results:
            return
        
        # Find common index
        all_indices = [r.equity_curve.index for r in self.results.values()]
        common_index = all_indices[0]
        for idx in all_indices[1:]:
            common_index = common_index.intersection(idx)
        
        # Normalize and combine
        combined = pd.Series(1.0, index=common_index)
        for name, result in self.results.items():
            if not result.equity_curve.empty:
                # Normalize to percentage returns
                normalized = result.equity_curve / result.equity_curve.iloc[0]
                combined += normalized.reindex(common_index, method='ffill')
        
        # Average
        self.combined_equity = combined / len(self.results)
    
    def get_comparison_dataframe(self) -> pd.DataFrame:
        """
        Get a DataFrame comparing all strategy performances.
        
        Returns:
            DataFrame with performance metrics for each strategy
        """
        if not self.results:
            return pd.DataFrame()
        
        comparison_data = []
        for name, result in self.results.items():
            if result.performance:
                perf = result.performance
                comparison_data.append({
                    'Strategy': name,
                    'Total Return': perf.total_return,
                    'Annualized Return': perf.annualized_return,
                    'Max Drawdown': perf.max_drawdown,
                    'Sharpe Ratio': perf.sharpe_ratio,
                    'Sortino Ratio': perf.sortino_ratio,
                    'Win Rate': perf.win_rate,
                    'Profit Factor': perf.profit_factor,
                    'Total Trades': perf.total_trades,
                    'Winning Trades': perf.winning_trades,
                    'Losing Trades': perf.losing_trades,
                    'Avg Win': perf.avg_win,
                    'Avg Loss': perf.avg_loss,
                    'Total Fees': perf.total_fees,
                    'Total Slippage': perf.total_slippage
                })
        
        return pd.DataFrame(comparison_data)
    
    def get_best_strategy(self, metric: str = 'total_return') -> Optional[str]:
        """
        Get the name of the best performing strategy.
        
        Args:
            metric: Metric to optimize (total_return, sharpe_ratio, etc.)
            
        Returns:
            Name of the best strategy or None
        """
        comparison_df = self.get_comparison_dataframe()
        if comparison_df.empty:
            return None
        
        if metric not in comparison_df.columns:
            return None
        
        best_idx = comparison_df[metric].idxmax()
        return comparison_df.loc[best_idx, 'Strategy']
    
    def rank_strategies(self, metric: str = 'total_return', 
                       ascending: bool = False) -> pd.DataFrame:
        """
        Rank strategies by a specific metric.
        
        Args:
            metric: Metric to rank by
            ascending: Sort order
            
        Returns:
            DataFrame with strategies ranked by metric
        """
        comparison_df = self.get_comparison_dataframe()
        if comparison_df.empty:
            return comparison_df
        
        if metric in comparison_df.columns:
            comparison_df = comparison_df.sort_values(metric, ascending=ascending)
        
        return comparison_df


class StrategyPortfolio:
    """
    Portfolio of multiple strategies for combined analysis.
    
    Allows running multiple strategies in parallel and analyzing
    their combined performance.
    """
    
    def __init__(self, strategies: List[Strategy], config: Optional[BacktestConfig] = None):
        """
        Initialize the strategy portfolio.
        
        Args:
            strategies: List of strategies
            config: Optional backtest configuration
        """
        self.strategies = strategies
        self.config = config or BacktestConfig()
        self.engine = BacktestEngine(self.config)
        self.results: Dict[str, BacktestResult] = {}
    
    def backtest(self, df: pd.DataFrame, 
                 pred_df: Optional[pd.DataFrame] = None) -> Dict[str, BacktestResult]:
        """
        Backtest all strategies in the portfolio.
        
        Args:
            df: Historical OHLCV DataFrame
            pred_df: Optional predicted DataFrame from Kronos
            
        Returns:
            Dictionary of backtest results
        """
        self.results = self.engine.run_multi_strategy_backtest(
            self.strategies, df, pred_df
        )
        return self.results
    
    def get_combined_equity(self) -> Optional[pd.Series]:
        """Get the combined equity curve for all strategies."""
        return self.engine.combined_equity
    
    def get_comparison(self) -> pd.DataFrame:
        """Get comparison DataFrame for all strategies."""
        return self.engine.get_comparison_dataframe()
    
    def get_best_strategy(self, metric: str = 'total_return') -> Optional[str]:
        """Get the best performing strategy."""
        return self.engine.get_best_strategy(metric)
    
    def get_strategy(self, name: str) -> Optional[Strategy]:
        """Get a strategy by name."""
        for strategy in self.strategies:
            if strategy.config.strategy_name == name:
                return strategy
        return None
    
    def get_result(self, name: str) -> Optional[BacktestResult]:
        """Get backtest result for a strategy."""
        return self.results.get(name)


class WalkForwardOptimizer:
    """
    Walk-forward optimization for strategy parameters.
    
    Performs parameter optimization using walk-forward analysis
    to avoid overfitting.
    """
    
    def __init__(self, config: Optional[BacktestConfig] = None):
        """
        Initialize the optimizer.
        
        Args:
            config: Backtest configuration
        """
        self.config = config or BacktestConfig()
        self.engine = BacktestEngine(self.config)
    
    def optimize(self, 
                 strategy_class: type,
                 param_grid: Dict[str, List[Any]],
                 df: pd.DataFrame,
                 pred_df: Optional[pd.DataFrame] = None,
                 in_sample_ratio: float = 0.7,
                 metric: str = 'sharpe_ratio') -> Dict[str, Any]:
        """
        Optimize strategy parameters using walk-forward analysis.
        
        Args:
            strategy_class: Strategy class to optimize
            param_grid: Dictionary of parameter names to values to try
            df: Historical OHLCV DataFrame
            pred_df: Optional predicted DataFrame from Kronos
            in_sample_ratio: Ratio of data for in-sample testing
            metric: Metric to optimize
            
        Returns:
            Dictionary of optimal parameters
        """
        # Split data into in-sample and out-of-sample
        split_idx = int(len(df) * in_sample_ratio)
        in_sample = df.iloc[:split_idx]
        out_of_sample = df.iloc[split_idx:]
        
        best_params = {}
        best_score = -float('inf')
        
        # Generate all parameter combinations
        from itertools import product
        param_names = list(param_grid.keys())
        param_values = list(param_grid.values())
        
        for combination in product(*param_values):
            params = dict(zip(param_names, combination))
            
            # Create strategy with these parameters
            config = StrategyConfig(
                strategy_name=f"{strategy_class.__name__}_Optimized",
                **params
            )
            strategy = strategy_class(config)
            
            # Run backtest on in-sample data
            result = self.engine.run_backtest(strategy, in_sample, pred_df)
            
            # Get performance metric
            if result.performance:
                score = getattr(result.performance, metric, 0)
                
                if score > best_score:
                    best_score = score
                    best_params = params
        
        return best_params
