"""
Multi-Strategy Trading Framework for Cryptocurrency Paper Trading

Provides a framework for defining, backtesting, and comparing multiple
trading strategies using technical indicators and AI predictions.

Features:
- Base Strategy class for custom strategy implementation
- Pre-built strategies using technical indicators
- AI-powered strategies using Kronos predictions
- Strategy portfolio for running multiple strategies
- Performance tracking and comparison
"""

import pandas as pd
import numpy as np
from typing import Optional, List, Dict, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
from indicators import TechnicalIndicators, Signal, SignalType, IndicatorConfig


class TradeType(Enum):
    """Types of trades."""
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"


class OrderType(Enum):
    """Types of orders."""
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"


@dataclass
class Trade:
    """Represents a single trade execution."""
    strategy_name: str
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
    strategy_name: str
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
    """Performance metrics for a strategy."""
    strategy_name: str
    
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
            'strategy_name': self.strategy_name,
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
class StrategyConfig:
    """Configuration for trading strategies."""
    # General
    strategy_name: str = "base"
    initial_capital: float = 10000.0
    position_size: float = 0.1  # Percentage of capital per trade (0-1)
    max_positions: int = 1
    
    # Risk management
    stop_loss_pct: float = 0.05  # 5%
    take_profit_pct: float = 0.10  # 10%
    trailing_stop_pct: Optional[float] = None
    max_drawdown_limit: float = 0.20  # 20%
    
    # Fees and slippage
    fee_rate: float = 0.001  # 0.1%
    slippage_rate: float = 0.0005  # 0.05%
    
    # Time-based
    trade_frequency: str = "every_bar"  # every_bar, daily, hourly
    
    # Indicator-specific
    indicator_config: Optional[IndicatorConfig] = None


class Strategy:
    """
    Base class for trading strategies.
    
    All strategies should inherit from this class and implement
    the generate_signal method.
    """
    
    def __init__(self, config: Optional[StrategyConfig] = None):
        """
        Initialize the strategy.
        
        Args:
            config: Strategy configuration
        """
        self.config = config or StrategyConfig(strategy_name=self.__class__.__name__)
        self.indicators = TechnicalIndicators(self.config.indicator_config)
        self.trades: List[Trade] = []
        self.positions: List[Position] = []
        self.equity_curve: pd.Series = pd.Series()
        self.drawdown_curve: pd.Series = pd.Series()
        self.performance: Optional[PerformanceMetrics] = None
        
        # Track state
        self.current_position: Optional[Position] = None
        self.capital: float = self.config.initial_capital
        self.equity: float = self.config.initial_capital
        self.peak_equity: float = self.config.initial_capital
    
    def reset(self):
        """Reset strategy state."""
        self.trades = []
        self.positions = []
        self.equity_curve = pd.Series()
        self.drawdown_curve = pd.Series()
        self.performance = None
        self.current_position = None
        self.capital = self.config.initial_capital
        self.equity = self.config.initial_capital
        self.peak_equity = self.config.initial_capital
    
    def generate_signal(self, df: pd.DataFrame, 
                        pred_df: Optional[pd.DataFrame] = None,
                        current_time: Optional[pd.Timestamp] = None) -> TradeType:
        """
        Generate a trading signal.
        
        This method must be implemented by subclasses.
        
        Args:
            df: Historical OHLCV DataFrame
            pred_df: Optional predicted DataFrame from Kronos
            current_time: Current timestamp
            
        Returns:
            TradeType: BUY, SELL, or HOLD
        """
        raise NotImplementedError("Subclasses must implement generate_signal")
    
    def on_trade(self, trade: Trade):
        """
        Called when a trade is executed.
        
        Args:
            trade: The executed trade
        """
        self.trades.append(trade)
        
        if trade.trade_type == TradeType.BUY:
            self.current_position = Position(
                strategy_name=self.config.strategy_name,
                entry_timestamp=trade.timestamp,
                entry_price=trade.price,
                quantity=trade.quantity,
                entry_fees=trade.fees,
                entry_slippage=trade.slippage
            )
            self.positions.append(self.current_position)
        elif trade.trade_type == TradeType.SELL:
            self.current_position = None
        
        # Update capital and equity
        if trade.trade_type == TradeType.BUY:
            self.capital -= trade.total_cost
        elif trade.trade_type == TradeType.SELL:
            self.capital += trade.total_cost
        
        # Update equity
        if self.current_position:
            self.equity = self.capital + self.current_position.value(trade.price)
        else:
            self.equity = self.capital
        
        # Track peak equity
        if self.equity > self.peak_equity:
            self.peak_equity = self.equity
    
    def calculate_position_size(self, current_price: float) -> float:
        """
        Calculate position size based on configuration.
        
        Args:
            current_price: Current asset price
            
        Returns:
            Quantity to trade
        """
        if self.config.position_size <= 0:
            return 0.0
        
        # Calculate quantity based on position size percentage
        risk_capital = self.capital * self.config.position_size
        quantity = risk_capital / current_price
        
        return quantity
    
    def check_risk_limits(self) -> bool:
        """
        Check if risk limits are exceeded.
        
        Returns:
            True if within risk limits, False otherwise
        """
        # Check max drawdown
        if self.peak_equity > 0:
            drawdown = (self.peak_equity - self.equity) / self.peak_equity
            if drawdown > self.config.max_drawdown_limit:
                return False
        
        # Check max positions
        if self.config.max_positions > 0 and len(self.positions) >= self.config.max_positions:
            return False
        
        return True
    
    def calculate_performance(self, df: pd.DataFrame) -> PerformanceMetrics:
        """
        Calculate performance metrics for the strategy.
        
        Args:
            df: DataFrame with price data
            
        Returns:
            PerformanceMetrics object
        """
        if not self.trades:
            return PerformanceMetrics(strategy_name=self.config.strategy_name)
        
        # Get trade returns
        returns = []
        winning_trades = []
        losing_trades = []
        
        for trade in self.trades:
            if trade.trade_type == TradeType.SELL and self.trades:
                # Find matching buy trade
                for i, prev_trade in enumerate(self.trades):
                    if prev_trade.trade_type == TradeType.BUY and prev_trade.trade_id == trade.trade_id:
                        entry_price = prev_trade.price
                        exit_price = trade.price
                        return_pct = (exit_price - entry_price) / entry_price
                        returns.append(return_pct)
                        
                        if return_pct > 0:
                            winning_trades.append(return_pct)
                        else:
                            losing_trades.append(return_pct)
                        break
        
        # Calculate metrics
        total_trades = len(self.trades) // 2  # Each trade pair (buy + sell)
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
        final_equity = self.equity
        initial_capital = self.config.initial_capital
        total_return = (final_equity - initial_capital) / initial_capital
        
        # Calculate duration
        if self.trades:
            start_time = self.trades[0].timestamp
            end_time = self.trades[-1].timestamp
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
        if self.equity_curve.empty and self.trades:
            # Build equity curve from trades
            equity_values = [self.config.initial_capital]
            for trade in self.trades:
                if trade.trade_type == TradeType.BUY:
                    equity_values.append(equity_values[-1] - trade.total_cost)
                elif trade.trade_type == TradeType.SELL:
                    equity_values.append(equity_values[-1] + trade.total_cost)
            
            equity_series = pd.Series(equity_values)
            peak = equity_series.cummax()
            drawdown = (equity_series - peak) / peak
            max_drawdown = drawdown.min()
        else:
            max_drawdown = 0.0
        
        # Calculate Sharpe and Sortino ratios
        if returns:
            returns_std = np.std(returns)
            returns_mean = np.mean(returns)
            
            # Assuming risk-free rate = 0 for crypto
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
        total_fees = sum(t.fees for t in self.trades)
        total_slippage = sum(t.slippage for t in self.trades)
        
        # Calculate position sizes
        position_sizes = [p.quantity * p.entry_price for p in self.positions]
        max_position_size = max(position_sizes) if position_sizes else 0.0
        avg_position_size = np.mean(position_sizes) if position_sizes else 0.0
        
        self.performance = PerformanceMetrics(
            strategy_name=self.config.strategy_name,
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
        
        return self.performance


# ==================== Pre-built Strategies ====================

class RSIStrategy(Strategy):
    """
    RSI-based trading strategy.
    
    Buys when RSI is oversold, sells when RSI is overbought.
    """
    
    def __init__(self, config: Optional[StrategyConfig] = None):
        if config is None:
            config = StrategyConfig(
                strategy_name="RSI",
                position_size=0.1,
                stop_loss_pct=0.05,
                take_profit_pct=0.10,
                fee_rate=0.001,
                slippage_rate=0.0005
            )
        config.indicator_config = config.indicator_config or IndicatorConfig(
            rsi_period=14,
            rsi_overbought=70,
            rsi_oversold=30
        )
        super().__init__(config)
    
    def generate_signal(self, df: pd.DataFrame, 
                        pred_df: Optional[pd.DataFrame] = None,
                        current_time: Optional[pd.Timestamp] = None) -> TradeType:
        """Generate signal based on RSI."""
        if len(df) < self.config.indicator_config.rsi_period:
            return TradeType.HOLD
        
        rsi = self.indicators.rsi(df)
        current_rsi = rsi.iloc[-1]
        
        # Check if we have an open position
        if self.current_position:
            current_price = df['close'].iloc[-1]
            entry_price = self.current_position.entry_price
            
            # Check stop loss
            if (entry_price - current_price) / entry_price > self.config.stop_loss_pct:
                return TradeType.SELL
            
            # Check take profit
            if (current_price - entry_price) / entry_price > self.config.take_profit_pct:
                return TradeType.SELL
        
        # RSI signals
        if current_rsi <= self.config.indicator_config.rsi_oversold:
            if not self.current_position:
                return TradeType.BUY
        elif current_rsi >= self.config.indicator_config.rsi_overbought:
            if self.current_position:
                return TradeType.SELL
        
        return TradeType.HOLD


class MACDStrategy(Strategy):
    """
    MACD-based trading strategy.
    
    Uses MACD crossovers for signals.
    """
    
    def __init__(self, config: Optional[StrategyConfig] = None):
        if config is None:
            config = StrategyConfig(
                strategy_name="MACD",
                position_size=0.1,
                stop_loss_pct=0.05,
                take_profit_pct=0.10,
                fee_rate=0.001,
                slippage_rate=0.0005
            )
        config.indicator_config = config.indicator_config or IndicatorConfig(
            macd_fast=12,
            macd_slow=26,
            macd_signal=9
        )
        super().__init__(config)
    
    def generate_signal(self, df: pd.DataFrame, 
                        pred_df: Optional[pd.DataFrame] = None,
                        current_time: Optional[pd.Timestamp] = None) -> TradeType:
        """Generate signal based on MACD."""
        if len(df) < max(self.config.indicator_config.macd_fast, 
                         self.config.indicator_config.macd_slow,
                         self.config.indicator_config.macd_signal):
            return TradeType.HOLD
        
        macd_line, signal_line, histogram = self.indicators.macd(df)
        
        # Need at least 2 points for crossover detection
        if len(histogram) < 2:
            return TradeType.HOLD
        
        current_macd = macd_line.iloc[-1]
        prev_macd = macd_line.iloc[-2]
        current_signal = signal_line.iloc[-1]
        prev_signal = signal_line.iloc[-2]
        current_hist = histogram.iloc[-1]
        prev_hist = histogram.iloc[-2]
        
        # Check if we have an open position
        if self.current_position:
            current_price = df['close'].iloc[-1]
            entry_price = self.current_position.entry_price
            
            # Check stop loss
            if (entry_price - current_price) / entry_price > self.config.stop_loss_pct:
                return TradeType.SELL
            
            # Check take profit
            if (current_price - entry_price) / entry_price > self.config.take_profit_pct:
                return TradeType.SELL
        
        # MACD crossover signals
        if prev_hist < 0 and current_hist >= 0:
            # Bullish crossover
            if not self.current_position:
                return TradeType.BUY
        elif prev_hist > 0 and current_hist <= 0:
            # Bearish crossover
            if self.current_position:
                return TradeType.SELL
        
        return TradeType.HOLD


class BollingerBandStrategy(Strategy):
    """
    Bollinger Bands trading strategy.
    
    Buys when price touches lower band, sells when price touches upper band.
    """
    
    def __init__(self, config: Optional[StrategyConfig] = None):
        if config is None:
            config = StrategyConfig(
                strategy_name="BollingerBands",
                position_size=0.1,
                stop_loss_pct=0.05,
                take_profit_pct=0.10,
                fee_rate=0.001,
                slippage_rate=0.0005
            )
        config.indicator_config = config.indicator_config or IndicatorConfig(
            bb_period=20,
            bb_std_dev=2.0
        )
        super().__init__(config)
    
    def generate_signal(self, df: pd.DataFrame, 
                        pred_df: Optional[pd.DataFrame] = None,
                        current_time: Optional[pd.Timestamp] = None) -> TradeType:
        """Generate signal based on Bollinger Bands."""
        if len(df) < self.config.indicator_config.bb_period:
            return TradeType.HOLD
        
        upper, middle, lower = self.indicators.bollinger_bands(df)
        current_price = df['close'].iloc[-1]
        
        # Check if we have an open position
        if self.current_position:
            entry_price = self.current_position.entry_price
            
            # Check stop loss
            if (entry_price - current_price) / entry_price > self.config.stop_loss_pct:
                return TradeType.SELL
            
            # Check take profit
            if (current_price - entry_price) / entry_price > self.config.take_profit_pct:
                return TradeType.SELL
        
        # Bollinger Bands signals
        if current_price <= lower.iloc[-1]:
            # Price at or below lower band - buy signal
            if not self.current_position:
                return TradeType.BUY
        elif current_price >= upper.iloc[-1]:
            # Price at or above upper band - sell signal
            if self.current_position:
                return TradeType.SELL
        
        return TradeType.HOLD


class SMACrossoverStrategy(Strategy):
    """
    SMA Crossover trading strategy.
    
    Uses golden cross (short SMA crosses above long SMA) for buy signals
    and death cross (short SMA crosses below long SMA) for sell signals.
    """
    
    def __init__(self, config: Optional[StrategyConfig] = None):
        if config is None:
            config = StrategyConfig(
                strategy_name="SMACrossover",
                position_size=0.1,
                stop_loss_pct=0.05,
                take_profit_pct=0.10,
                fee_rate=0.001,
                slippage_rate=0.0005
            )
        config.indicator_config = config.indicator_config or IndicatorConfig(
            sma_short=20,
            sma_long=50
        )
        super().__init__(config)
    
    def generate_signal(self, df: pd.DataFrame, 
                        pred_df: Optional[pd.DataFrame] = None,
                        current_time: Optional[pd.Timestamp] = None) -> TradeType:
        """Generate signal based on SMA crossover."""
        if len(df) < max(self.config.indicator_config.sma_short,
                         self.config.indicator_config.sma_long):
            return TradeType.HOLD
        
        sma_short = self.indicators.sma(df, self.config.indicator_config.sma_short)
        sma_long = self.indicators.sma(df, self.config.indicator_config.sma_long)
        
        # Need at least 2 points for crossover detection
        if len(sma_short) < 2:
            return TradeType.HOLD
        
        current_short = sma_short.iloc[-1]
        prev_short = sma_short.iloc[-2]
        current_long = sma_long.iloc[-1]
        prev_long = sma_long.iloc[-2]
        
        # Check if we have an open position
        if self.current_position:
            current_price = df['close'].iloc[-1]
            entry_price = self.current_position.entry_price
            
            # Check stop loss
            if (entry_price - current_price) / entry_price > self.config.stop_loss_pct:
                return TradeType.SELL
            
            # Check take profit
            if (current_price - entry_price) / entry_price > self.config.take_profit_pct:
                return TradeType.SELL
        
        # SMA crossover signals
        if prev_short <= prev_long and current_short > current_long:
            # Golden cross - buy signal
            if not self.current_position:
                return TradeType.BUY
        elif prev_short >= prev_long and current_short < current_long:
            # Death cross - sell signal
            if self.current_position:
                return TradeType.SELL
        
        return TradeType.HOLD


class MeanReversionStrategy(Strategy):
    """
    Mean Reversion trading strategy.
    
    Buys when price is below mean, sells when price is above mean.
    Uses Bollinger Bands %B indicator.
    """
    
    def __init__(self, config: Optional[StrategyConfig] = None):
        if config is None:
            config = StrategyConfig(
                strategy_name="MeanReversion",
                position_size=0.1,
                stop_loss_pct=0.05,
                take_profit_pct=0.10,
                fee_rate=0.001,
                slippage_rate=0.0005
            )
        config.indicator_config = config.indicator_config or IndicatorConfig(
            bb_period=20,
            bb_std_dev=2.0
        )
        super().__init__(config)
    
    def generate_signal(self, df: pd.DataFrame, 
                        pred_df: Optional[pd.DataFrame] = None,
                        current_time: Optional[pd.Timestamp] = None) -> TradeType:
        """Generate signal based on mean reversion."""
        if len(df) < self.config.indicator_config.bb_period:
            return TradeType.HOLD
        
        percent_b = self.indicators.bollinger_percent_b(df)
        current_percent_b = percent_b.iloc[-1]
        
        # Check if we have an open position
        if self.current_position:
            current_price = df['close'].iloc[-1]
            entry_price = self.current_position.entry_price
            
            # Check stop loss
            if (entry_price - current_price) / entry_price > self.config.stop_loss_pct:
                return TradeType.SELL
            
            # Check take profit
            if (current_price - entry_price) / entry_price > self.config.take_profit_pct:
                return TradeType.SELL
        
        # Mean reversion signals
        if current_percent_b <= 0.0:
            # Price below lower band - oversold, buy
            if not self.current_position:
                return TradeType.BUY
        elif current_percent_b >= 1.0:
            # Price above upper band - overbought, sell
            if self.current_position:
                return TradeType.SELL
        elif current_percent_b <= 0.2:
            # Price near lower band - buy
            if not self.current_position:
                return TradeType.BUY
        elif current_percent_b >= 0.8:
            # Price near upper band - sell
            if self.current_position:
                return TradeType.SELL
        
        return TradeType.HOLD


class AIStrategy(Strategy):
    """
    AI-powered trading strategy using Kronos predictions.
    
    Uses AI trend, volatility, and support/resistance indicators.
    """
    
    def __init__(self, config: Optional[StrategyConfig] = None):
        if config is None:
            config = StrategyConfig(
                strategy_name="AI",
                position_size=0.1,
                stop_loss_pct=0.05,
                take_profit_pct=0.10,
                fee_rate=0.001,
                slippage_rate=0.0005
            )
        config.indicator_config = config.indicator_config or IndicatorConfig(
            ai_forecast_horizon=120,
            ai_trend_threshold=0.02
        )
        super().__init__(config)
    
    def generate_signal(self, df: pd.DataFrame, 
                        pred_df: Optional[pd.DataFrame] = None,
                        current_time: Optional[pd.Timestamp] = None) -> TradeType:
        """Generate signal based on AI predictions."""
        if pred_df is None:
            return TradeType.HOLD
        
        # Check if we have an open position
        if self.current_position:
            current_price = df['close'].iloc[-1]
            entry_price = self.current_position.entry_price
            
            # Check stop loss
            if (entry_price - current_price) / entry_price > self.config.stop_loss_pct:
                return TradeType.SELL
            
            # Check take profit
            if (current_price - entry_price) / entry_price > self.config.take_profit_pct:
                return TradeType.SELL
        
        # AI trend indicator
        trend = self.indicators.ai_trend_indicator(df, pred_df)
        if not trend.empty:
            trend_val = trend.iloc[0]
            
            if trend_val >= 0.5:
                # Strong bullish trend
                if not self.current_position:
                    return TradeType.BUY
            elif trend_val <= -0.5:
                # Strong bearish trend
                if self.current_position:
                    return TradeType.SELL
        
        # AI support/resistance
        support, resistance = self.indicators.ai_support_resistance(df, pred_df)
        current_price = df['close'].iloc[-1]
        
        if support is not None and current_price <= support * 1.005:
            # Near support - buy
            if not self.current_position:
                return TradeType.BUY
        
        if resistance is not None and current_price >= resistance * 0.995:
            # Near resistance - sell
            if self.current_position:
                return TradeType.SELL
        
        return TradeType.HOLD


class MultiIndicatorStrategy(Strategy):
    """
    Multi-indicator strategy that combines signals from multiple indicators.
    
    Uses consensus signals from RSI, MACD, Bollinger Bands, and SMA crossover.
    """
    
    def __init__(self, config: Optional[StrategyConfig] = None):
        if config is None:
            config = StrategyConfig(
                strategy_name="MultiIndicator",
                position_size=0.1,
                stop_loss_pct=0.05,
                take_profit_pct=0.10,
                fee_rate=0.001,
                slippage_rate=0.0005
            )
        config.indicator_config = config.indicator_config or IndicatorConfig()
        super().__init__(config)
        self.min_agreement = 0.6  # Minimum agreement for consensus
    
    def generate_signal(self, df: pd.DataFrame, 
                        pred_df: Optional[pd.DataFrame] = None,
                        current_time: Optional[pd.Timestamp] = None) -> TradeType:
        """Generate signal based on consensus of multiple indicators."""
        if len(df) < 50:  # Need enough data for all indicators
            return TradeType.HOLD
        
        # Check if we have an open position
        if self.current_position:
            current_price = df['close'].iloc[-1]
            entry_price = self.current_position.entry_price
            
            # Check stop loss
            if (entry_price - current_price) / entry_price > self.config.stop_loss_pct:
                return TradeType.SELL
            
            # Check take profit
            if (current_price - entry_price) / entry_price > self.config.take_profit_pct:
                return TradeType.SELL
        
        # Get consensus signal
        consensus = self.indicators.get_consensus_signal(df, pred_df, self.min_agreement)
        
        if consensus:
            if consensus.signal_type in [SignalType.BULLISH, SignalType.STRONG_BULLISH]:
                if not self.current_position:
                    return TradeType.BUY
            elif consensus.signal_type in [SignalType.BEARISH, SignalType.STRONG_BEARISH]:
                if self.current_position:
                    return TradeType.SELL
        
        return TradeType.HOLD
