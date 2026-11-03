"""
Strategy Backtester - Focused Single-Strategy Testing Framework

A streamlined framework for backtesting individual trading strategies
with Kronos AI predictions, realistic market conditions, and comprehensive
performance analysis.

Features:
- Single-strategy backtesting with clean API
- Direct integration with Kronos model predictions
- Realistic fees, slippage, and risk management
- Comprehensive performance metrics
- Trade-by-trade analysis
- Equity curve and drawdown tracking
- Easy integration with existing strategies
"""

import pandas as pd
import numpy as np
from typing import Optional, List, Dict, Any, Tuple, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import uuid


class TradeType(Enum):
    """Types of trades."""
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"


@dataclass
class Trade:
    """Represents a single trade execution."""
    trade_id: str
    trade_type: TradeType
    timestamp: pd.Timestamp
    price: float
    quantity: float
    fees: float = 0.0
    slippage: float = 0.0
    
    @property
    def total_cost(self) -> float:
        """Total cost including fees and slippage."""
        if self.trade_type == TradeType.BUY:
            return self.price * self.quantity + self.fees + self.slippage
        elif self.trade_type == TradeType.SELL:
            return self.price * self.quantity - self.fees - self.slippage
        return 0.0


@dataclass
class Position:
    """Represents an open position."""
    entry_timestamp: pd.Timestamp
    entry_price: float
    quantity: float
    entry_fees: float = 0.0
    entry_slippage: float = 0.0
    
    def value(self, current_price: float) -> float:
        """Current value of the position."""
        return current_price * self.quantity


@dataclass
class PerformanceMetrics:
    """Performance metrics for a backtest."""
    # Basic metrics
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    
    # Return metrics
    total_return: float = 0.0
    annualized_return: float = 0.0
    
    # Risk metrics
    max_drawdown: float = 0.0
    sharpe_ratio: float = 0.0
    sortino_ratio: float = 0.0
    
    # Profitability metrics
    gross_profit: float = 0.0
    gross_loss: float = 0.0
    net_profit: float = 0.0
    profit_factor: float = 0.0
    
    # Trade quality
    avg_win: float = 0.0
    avg_loss: float = 0.0
    win_rate: float = 0.0
    
    # Position metrics
    max_position_size: float = 0.0
    avg_position_size: float = 0.0
    
    # Fees and slippage
    total_fees: float = 0.0
    total_slippage: float = 0.0
    
    # Timing
    start_time: Optional[pd.Timestamp] = None
    end_time: Optional[pd.Timestamp] = None
    duration_days: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'total_trades': self.total_trades,
            'winning_trades': self.winning_trades,
            'losing_trades': self.losing_trades,
            'total_return': self.total_return,
            'annualized_return': self.annualized_return,
            'max_drawdown': self.max_drawdown,
            'sharpe_ratio': self.sharpe_ratio,
            'sortino_ratio': self.sortino_ratio,
            'gross_profit': self.gross_profit,
            'gross_loss': self.gross_loss,
            'net_profit': self.net_profit,
            'profit_factor': self.profit_factor,
            'avg_win': self.avg_win,
            'avg_loss': self.avg_loss,
            'win_rate': self.win_rate,
            'max_position_size': self.max_position_size,
            'avg_position_size': self.avg_position_size,
            'total_fees': self.total_fees,
            'total_slippage': self.total_slippage,
            'duration_days': self.duration_days
        }


@dataclass
class BacktestConfig:
    """Configuration for backtesting."""
    # Capital
    initial_capital: float = 10000.0
    
    # Market conditions
    fee_rate: float = 0.001  # 0.1%
    slippage_rate: float = 0.0005  # 0.05%
    min_trade_size: float = 0.001
    
    # Risk management
    position_size: float = 0.1  # 10% of capital per trade
    stop_loss_pct: float = 0.05  # 5%
    take_profit_pct: float = 0.10  # 10%
    max_drawdown_limit: float = 0.50  # 50%
    max_positions: int = 1
    
    # Performance
    risk_free_rate: float = 0.0
    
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
    
    def to_dataframe(self) -> pd.DataFrame:
        """Convert trades to DataFrame."""
        if not self.trades:
            return pd.DataFrame()
        
        trade_data = []
        for trade in self.trades:
            trade_data.append({
                'trade_id': trade.trade_id,
                'trade_type': trade.trade_type.value,
                'timestamp': trade.timestamp,
                'price': trade.price,
                'quantity': trade.quantity,
                'fees': trade.fees,
                'slippage': trade.slippage,
                'total_cost': trade.total_cost
            })
        
        return pd.DataFrame(trade_data)
    
    def get_summary(self) -> str:
        """Get a text summary of the results."""
        if not self.performance:
            return "No performance data available"
        
        p = self.performance
        lines = [
            f"Strategy: {self.strategy_name}",
            f"Total Trades: {p.total_trades}",
            f"Winning: {p.winning_trades}, Losing: {p.losing_trades}",
            f"Win Rate: {p.win_rate*100:.2f}%",
            f"Total Return: {p.total_return*100:.2f}%",
            f"Annualized Return: {p.annualized_return*100:.2f}%",
            f"Max Drawdown: {p.max_drawdown*100:.2f}%",
            f"Sharpe Ratio: {p.sharpe_ratio:.4f}",
            f"Sortino Ratio: {p.sortino_ratio:.4f}",
            f"Profit Factor: {p.profit_factor:.4f}",
            f"Avg Win: {p.avg_win*100:.2f}%",
            f"Avg Loss: {p.avg_loss*100:.2f}%",
            f"Total Fees: ${p.total_fees:.2f}",
            f"Total Slippage: ${p.total_slippage:.2f}"
        ]
        return "\n".join(lines)


class StrategyBacktester:
    """
    Focused backtesting framework for single strategies.
    
    Provides a clean, simple API for backtesting trading strategies
    with Kronos AI predictions and realistic market conditions.
    """
    
    def __init__(self, config: Optional[BacktestConfig] = None):
        """
        Initialize the backtester.
        
        Args:
            config: Backtest configuration
        """
        self.config = config or BacktestConfig()
        self.result: Optional[BacktestResult] = None
    
    def run(
        self,
        df: pd.DataFrame,
        signal_function: Callable[[pd.DataFrame, Optional[pd.DataFrame], Optional[pd.Timestamp]], TradeType],
        strategy_name: str = "CustomStrategy",
        pred_df: Optional[pd.DataFrame] = None
    ) -> BacktestResult:
        """
        Run a backtest for a strategy defined by a signal function.
        
        Args:
            df: Historical OHLCV DataFrame
            signal_function: Function that takes (df, pred_df, current_time) and returns TradeType
            strategy_name: Name of the strategy
            pred_df: Optional predicted DataFrame from Kronos
            
        Returns:
            BacktestResult with trades and performance metrics
        """
        # Initialize result
        self.result = BacktestResult(strategy_name=strategy_name)
        result = self.result
        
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
            signal = signal_function(
                df.iloc[:i+1],
                pred_df.iloc[:i+1] if pred_df is not None else None,
                current_time
            )
            
            # Execute trade if signal is not HOLD
            if signal != TradeType.HOLD:
                # Check if we already have a position
                if signal == TradeType.BUY and position is not None:
                    # Already in position, skip
                    continue
                if signal == TradeType.SELL and position is None:
                    # No position to sell, skip
                    continue
                
                # Calculate position size
                quantity = (capital * self.config.position_size) / current_price
                
                # Apply max position size limit
                max_quantity = (capital * 0.5) / current_price  # 50% max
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
                    position = Position(
                        entry_timestamp=current_time,
                        entry_price=execution_price,
                        quantity=quantity,
                        entry_fees=fees,
                        entry_slippage=slippage
                    )
                    capital -= trade.total_cost
                    equity = capital + (position.value(current_price) if position else 0)
                
                elif signal == TradeType.SELL:
                    capital += trade.total_cost
                    equity = capital
                    position = None
                
                # Record trade
                result.trades.append(trade)
                
                # Update peak equity
                if equity > peak_equity:
                    peak_equity = equity
            
            # Update equity based on current price
            if position is not None:
                equity = capital + position.value(current_price)
            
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
        # We have N+1 values (initial + N bars), use df.index for all
        result.equity_curve = pd.Series(equity_values[1:], index=df.index)
        result.drawdown_curve = pd.Series(drawdown_values[1:], index=df.index)
        result.returns = pd.Series(returns_values[1:], index=df.index)
        
        # Calculate performance metrics
        result.performance = self._calculate_performance(result, df)
        
        return result
    
    def _calculate_performance(self, result: BacktestResult, df: pd.DataFrame) -> PerformanceMetrics:
        """Calculate performance metrics from trades."""
        if not result.trades:
            return PerformanceMetrics()
        
        # Calculate trade returns
        returns = []
        winning_trades = []
        losing_trades = []
        
        # Pair up buy and sell trades
        buy_trades = {t.trade_id: t for t in result.trades if t.trade_type == TradeType.BUY}
        sell_trades = {t.trade_id: t for t in result.trades if t.trade_type == TradeType.SELL}
        
        # Match trades by ID (assuming each buy has a corresponding sell)
        matched_trades = []
        for trade_id, buy in buy_trades.items():
            if trade_id in sell_trades:
                sell = sell_trades[trade_id]
                entry_price = buy.price
                exit_price = sell.price
                return_pct = (exit_price - entry_price) / entry_price
                returns.append(return_pct)
                matched_trades.append((buy, sell))
                
                if return_pct > 0:
                    winning_trades.append(return_pct)
                else:
                    losing_trades.append(return_pct)
        
        # Calculate metrics
        total_trades = len(matched_trades)
        winning_count = len(winning_trades)
        losing_count = len(losing_trades)
        
        gross_profit = sum(r for r in returns if r > 0)
        gross_loss = sum(abs(r) for r in returns if r < 0)
        net_profit = gross_profit - gross_loss
        
        # Calculate win rate and averages
        win_rate = winning_count / total_trades if total_trades > 0 else 0.0
        avg_win = sum(winning_trades) / winning_count if winning_count > 0 else 0.0
        avg_loss = sum(losing_trades) / losing_count if losing_count > 0 else 0.0
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        
        # Calculate total return
        final_equity = result.equity_curve.iloc[-1] if not result.equity_curve.empty else self.config.initial_capital
        initial_capital = self.config.initial_capital
        total_return = (final_equity - initial_capital) / initial_capital
        
        # Calculate duration
        if result.trades:
            start_time = result.trades[0].timestamp
            end_time = result.trades[-1].timestamp
            duration_days = (end_time - start_time).total_seconds() / (24 * 3600)
        else:
            start_time = None
            end_time = None
            duration_days = 0.0
        
        # Annualized return
        if duration_days > 0:
            annualized_return = (1 + total_return) ** (365.25 / duration_days) - 1
        else:
            annualized_return = 0.0
        
        # Calculate max drawdown
        if not result.drawdown_curve.empty:
            max_drawdown = result.drawdown_curve.max()
        else:
            max_drawdown = 0.0
        
        # Calculate Sharpe and Sortino ratios
        if returns:
            returns_std = np.std(returns)
            returns_mean = np.mean(returns)
            
            if returns_std > 0:
                sharpe_ratio = returns_mean / returns_std * np.sqrt(365.25)
            else:
                sharpe_ratio = 0.0
            
            # Sortino ratio (only downside deviation)
            downside_returns = [r for r in returns if r < 0]
            if downside_returns:
                downside_std = np.std(downside_returns)
                sortino_ratio = returns_mean / downside_std * np.sqrt(365.25)
            else:
                sortino_ratio = 0.0
        else:
            sharpe_ratio = 0.0
            sortino_ratio = 0.0
        
        # Calculate fees and slippage
        total_fees = sum(t.fees for t in result.trades)
        total_slippage = sum(t.slippage for t in result.trades)
        
        # Calculate position sizes
        position_sizes = [t.quantity * t.price for t in result.trades if t.trade_type == TradeType.BUY]
        max_position_size = max(position_sizes) if position_sizes else 0.0
        avg_position_size = np.mean(position_sizes) if position_sizes else 0.0
        
        return PerformanceMetrics(
            total_trades=total_trades,
            winning_trades=winning_count,
            losing_trades=losing_count,
            total_return=total_return,
            annualized_return=annualized_return,
            max_drawdown=max_drawdown,
            sharpe_ratio=sharpe_ratio,
            sortino_ratio=sortino_ratio,
            gross_profit=gross_profit,
            gross_loss=gross_loss,
            net_profit=net_profit,
            profit_factor=profit_factor,
            avg_win=avg_win,
            avg_loss=avg_loss,
            win_rate=win_rate,
            max_position_size=max_position_size,
            avg_position_size=avg_position_size,
            total_fees=total_fees,
            total_slippage=total_slippage,
            start_time=start_time,
            end_time=end_time,
            duration_days=duration_days
        )
    
    def get_result(self) -> Optional[BacktestResult]:
        """Get the last backtest result."""
        return self.result
    
    def get_summary(self) -> str:
        """Get a text summary of the last backtest."""
        if not self.result:
            return "No backtest results available"
        return self.result.get_summary()
    
    def get_performance_dict(self) -> Dict[str, Any]:
        """Get performance metrics as a dictionary."""
        if not self.result or not self.result.performance:
            return {}
        return self.result.performance.to_dict()


# ==================== Pre-built Signal Functions ====================

def create_rsi_signal_function(
    rsi_period: int = 14,
    overbought: float = 70.0,
    oversold: float = 30.0,
    stop_loss_pct: float = 0.05,
    take_profit_pct: float = 0.10
) -> Callable[[pd.DataFrame, Optional[pd.DataFrame], Optional[pd.Timestamp]], TradeType]:
    """
    Create an RSI-based signal function.
    
    Args:
        rsi_period: RSI period
        overbought: RSI overbought threshold
        oversold: RSI oversold threshold
        stop_loss_pct: Stop loss percentage
        take_profit_pct: Take profit percentage
        
    Returns:
        Signal function
    """
    # Track position state
    state = {'in_position': False, 'entry_price': 0.0}
    
    def signal_function(df: pd.DataFrame, 
                       pred_df: Optional[pd.DataFrame],
                       current_time: Optional[pd.Timestamp]) -> TradeType:
        if len(df) < rsi_period:
            return TradeType.HOLD
        
        # Calculate RSI
        delta = df['close'].diff()
        gain = delta.where(delta > 0, 0)
        loss = (-delta).where(delta < 0, 0)
        avg_gain = gain.ewm(alpha=1/rsi_period, min_periods=rsi_period, adjust=False).mean()
        avg_loss = loss.ewm(alpha=1/rsi_period, min_periods=rsi_period, adjust=False).mean()
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        current_rsi = rsi.iloc[-1]
        
        current_price = df['close'].iloc[-1]
        
        # Check stop loss and take profit
        if state['in_position']:
            entry_price = state['entry_price']
            if (entry_price - current_price) / entry_price > stop_loss_pct:
                state['in_position'] = False
                return TradeType.SELL
            if (current_price - entry_price) / entry_price > take_profit_pct:
                state['in_position'] = False
                return TradeType.SELL
        
        # RSI signals
        if current_rsi <= oversold and not state['in_position']:
            state['in_position'] = True
            state['entry_price'] = current_price
            return TradeType.BUY
        elif current_rsi >= overbought and state['in_position']:
            state['in_position'] = False
            return TradeType.SELL
        
        return TradeType.HOLD
    
    return signal_function


def create_macd_signal_function(
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
    stop_loss_pct: float = 0.05,
    take_profit_pct: float = 0.10
) -> Callable[[pd.DataFrame, Optional[pd.DataFrame], Optional[pd.Timestamp]], TradeType]:
    """
    Create a MACD-based signal function.
    
    Args:
        fast: Fast EMA period
        slow: Slow EMA period
        signal: Signal line period
        stop_loss_pct: Stop loss percentage
        take_profit_pct: Take profit percentage
        
    Returns:
        Signal function
    """
    state = {'in_position': False, 'entry_price': 0.0}
    
    def signal_function(df: pd.DataFrame, 
                       pred_df: Optional[pd.DataFrame],
                       current_time: Optional[pd.Timestamp]) -> TradeType:
        if len(df) < max(fast, slow, signal):
            return TradeType.HOLD
        
        # Calculate MACD
        ema_fast = df['close'].ewm(span=fast, adjust=False).mean()
        ema_slow = df['close'].ewm(span=slow, adjust=False).mean()
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=signal, adjust=False).mean()
        histogram = macd_line - signal_line
        
        if len(histogram) < 2:
            return TradeType.HOLD
        
        current_price = df['close'].iloc[-1]
        prev_hist = histogram.iloc[-2]
        current_hist = histogram.iloc[-1]
        
        # Check stop loss and take profit
        if state['in_position']:
            entry_price = state['entry_price']
            if (entry_price - current_price) / entry_price > stop_loss_pct:
                state['in_position'] = False
                return TradeType.SELL
            if (current_price - entry_price) / entry_price > take_profit_pct:
                state['in_position'] = False
                return TradeType.SELL
        
        # MACD crossover signals
        if prev_hist < 0 and current_hist >= 0 and not state['in_position']:
            state['in_position'] = True
            state['entry_price'] = current_price
            return TradeType.BUY
        elif prev_hist > 0 and current_hist <= 0 and state['in_position']:
            state['in_position'] = False
            return TradeType.SELL
        
        return TradeType.HOLD
    
    return signal_function


def create_ai_signal_function(
    trend_threshold: float = 0.02,
    stop_loss_pct: float = 0.05,
    take_profit_pct: float = 0.10
) -> Callable[[pd.DataFrame, Optional[pd.DataFrame], Optional[pd.Timestamp]], TradeType]:
    """
    Create an AI-based signal function using Kronos predictions.
    
    Args:
        trend_threshold: Minimum trend strength for signals
        stop_loss_pct: Stop loss percentage
        take_profit_pct: Take profit percentage
        
    Returns:
        Signal function
    """
    state = {'in_position': False, 'entry_price': 0.0}
    
    def signal_function(df: pd.DataFrame, 
                       pred_df: Optional[pd.DataFrame],
                       current_time: Optional[pd.Timestamp]) -> TradeType:
        if pred_df is None or len(pred_df) < 10:
            return TradeType.HOLD
        
        current_price = df['close'].iloc[-1]
        
        # Check stop loss and take profit
        if state['in_position']:
            entry_price = state['entry_price']
            if (entry_price - current_price) / entry_price > stop_loss_pct:
                state['in_position'] = False
                return TradeType.SELL
            if (current_price - entry_price) / entry_price > take_profit_pct:
                state['in_position'] = False
                return TradeType.SELL
        
        # AI trend analysis
        first_close = pred_df['close'].iloc[0]
        last_close = pred_df['close'].iloc[-1]
        pct_change = (last_close - first_close) / first_close
        
        # AI volatility analysis
        pred_volatility = pred_df['close'].std()
        hist_volatility = df['close'].iloc[-len(pred_df):].std()
        volatility_ratio = pred_volatility / hist_volatility if hist_volatility > 0 else 1.0
        
        # Generate signals
        if pct_change > trend_threshold and not state['in_position']:
            state['in_position'] = True
            state['entry_price'] = current_price
            return TradeType.BUY
        elif pct_change < -trend_threshold and state['in_position']:
            state['in_position'] = False
            return TradeType.SELL
        
        # Volatility-based signals
        if volatility_ratio > 1.5 and state['in_position']:
            # High predicted volatility - take profits
            state['in_position'] = False
            return TradeType.SELL
        
        return TradeType.HOLD
    
    return signal_function


def create_combined_signal_function(
    rsi_weight: float = 0.4,
    macd_weight: float = 0.3,
    ai_weight: float = 0.3,
    stop_loss_pct: float = 0.05,
    take_profit_pct: float = 0.10
) -> Callable[[pd.DataFrame, Optional[pd.DataFrame], Optional[pd.Timestamp]], TradeType]:
    """
    Create a combined signal function using multiple indicators.
    
    Args:
        rsi_weight: Weight for RSI signals
        macd_weight: Weight for MACD signals
        ai_weight: Weight for AI signals
        stop_loss_pct: Stop loss percentage
        take_profit_pct: Take profit percentage
        
    Returns:
        Signal function
    """
    state = {'in_position': False, 'entry_price': 0.0}
    
    def signal_function(df: pd.DataFrame, 
                       pred_df: Optional[pd.DataFrame],
                       current_time: Optional[pd.Timestamp]) -> TradeType:
        if len(df) < 50:  # Need enough data for all indicators
            return TradeType.HOLD
        
        current_price = df['close'].iloc[-1]
        
        # Check stop loss and take profit
        if state['in_position']:
            entry_price = state['entry_price']
            if (entry_price - current_price) / entry_price > stop_loss_pct:
                state['in_position'] = False
                return TradeType.SELL
            if (current_price - entry_price) / entry_price > take_profit_pct:
                state['in_position'] = False
                return TradeType.SELL
        
        # Calculate individual signals
        rsi_signal = 0.0
        macd_signal = 0.0
        ai_signal = 0.0
        
        # RSI signal
        if len(df) >= 14:
            delta = df['close'].diff()
            gain = delta.where(delta > 0, 0)
            loss = (-delta).where(delta < 0, 0)
            avg_gain = gain.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
            avg_loss = loss.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
            rs = avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))
            current_rsi = rsi.iloc[-1]
            
            if current_rsi <= 30:
                rsi_signal = 1.0  # Strong buy
            elif current_rsi <= 40:
                rsi_signal = 0.5  # Weak buy
            elif current_rsi >= 70:
                rsi_signal = -1.0  # Strong sell
            elif current_rsi >= 60:
                rsi_signal = -0.5  # Weak sell
        
        # MACD signal
        if len(df) >= 26:
            ema_fast = df['close'].ewm(span=12, adjust=False).mean()
            ema_slow = df['close'].ewm(span=26, adjust=False).mean()
            macd_line = ema_fast - ema_slow
            signal_line = macd_line.ewm(span=9, adjust=False).mean()
            histogram = macd_line - signal_line
            
            if len(histogram) >= 2:
                prev_hist = histogram.iloc[-2]
                current_hist = histogram.iloc[-1]
                
                if prev_hist < 0 and current_hist >= 0:
                    macd_signal = 1.0  # Bullish crossover
                elif prev_hist > 0 and current_hist <= 0:
                    macd_signal = -1.0  # Bearish crossover
        
        # AI signal
        if pred_df is not None and len(pred_df) >= 10:
            first_close = pred_df['close'].iloc[0]
            last_close = pred_df['close'].iloc[-1]
            pct_change = (last_close - first_close) / first_close
            
            if pct_change > 0.02:
                ai_signal = 1.0
            elif pct_change < -0.02:
                ai_signal = -1.0
        
        # Combined signal
        combined_signal = (rsi_signal * rsi_weight + 
                          macd_signal * macd_weight + 
                          ai_signal * ai_weight)
        
        # Generate trade signal
        if combined_signal > 0.5 and not state['in_position']:
            state['in_position'] = True
            state['entry_price'] = current_price
            return TradeType.BUY
        elif combined_signal < -0.5 and state['in_position']:
            state['in_position'] = False
            return TradeType.SELL
        
        return TradeType.HOLD
    
    return signal_function
