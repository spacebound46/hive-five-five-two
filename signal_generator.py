"""
Signal Generator - Converts Kronos Predictions into Actionable Trading Signals

A specialized module for generating buy/sell signals from Kronos AI model
predictions. Focuses on converting forecasted price movements into
trading decisions with confidence scoring.

Features:
- Momentum-based signals (trend following)
- Mean-reversion signals (counter-trend)
- Breakout signals (volatility expansion)
- Multi-timeframe signals
- Signal strength and confidence scoring
- Signal filtering and validation
- Integration with Kronos predictions
"""

import pandas as pd
import numpy as np
from typing import Optional, List, Dict, Any, Tuple, Callable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta


class SignalType(Enum):
    """Types of trading signals."""
    STRONG_BUY = "strong_buy"
    BUY = "buy"
    WEAK_BUY = "weak_buy"
    NEUTRAL = "neutral"
    WEAK_SELL = "weak_sell"
    SELL = "sell"
    STRONG_SELL = "strong_sell"


class SignalCategory(Enum):
    """Categories of signals."""
    MOMENTUM = "momentum"
    MEAN_REVERSION = "mean_reversion"
    BREAKOUT = "breakout"
    TREND = "trend"
    VOLATILITY = "volatility"
    AI = "ai"
    COMPOSITE = "composite"


@dataclass
class Signal:
    """
    Represents a trading signal with metadata.
    
    Attributes:
        signal_type: The type of signal (BUY, SELL, etc.)
        category: The category of signal (MOMENTUM, MEAN_REVERSION, etc.)
        strength: Signal strength (0-1)
        confidence: Confidence score (0-1)
        timestamp: When the signal was generated
        description: Human-readable description
        metadata: Additional signal data
    """
    signal_type: SignalType
    category: SignalCategory
    strength: float = 0.0
    confidence: float = 0.0
    timestamp: Optional[pd.Timestamp] = None
    description: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert signal to dictionary."""
        return {
            'signal_type': self.signal_type.value,
            'category': self.category.value,
            'strength': self.strength,
            'confidence': self.confidence,
            'timestamp': self.timestamp,
            'description': self.description,
            'metadata': self.metadata
        }
    
    def __str__(self) -> str:
        """String representation."""
        return f"{self.signal_type.value.upper()} ({self.category.value}): " \
               f"strength={self.strength:.2f}, confidence={self.confidence:.2f}"


@dataclass
class SignalConfig:
    """Configuration for signal generation."""
    # General
    lookback_period: int = 20
    forecast_horizon: int = 120
    min_confidence: float = 0.5
    
    # Momentum
    momentum_threshold: float = 0.02  # 2% price change
    momentum_strong_threshold: float = 0.05  # 5% for strong signals
    momentum_period: int = 10
    
    # Mean Reversion
    mean_reversion_threshold: float = 0.03  # 3% deviation from mean
    mean_reversion_period: int = 20
    mean_reversion_std_multiplier: float = 2.0
    
    # Breakout
    breakout_threshold: float = 0.03  # 3% above/below recent range
    breakout_period: int = 20
    breakout_atr_multiplier: float = 1.5
    
    # Trend
    trend_period_short: int = 10
    trend_period_long: int = 50
    trend_slope_threshold: float = 0.01
    
    # Volatility
    volatility_period: int = 20
    volatility_threshold: float = 0.05  # 5% volatility
    
    # AI-specific
    ai_trend_weight: float = 0.4
    ai_volatility_weight: float = 0.3
    ai_momentum_weight: float = 0.3


@dataclass
class SignalBatch:
    """A batch of signals from multiple generators."""
    signals: List[Signal] = field(default_factory=list)
    timestamp: Optional[pd.Timestamp] = None
    consensus_signal: Optional[Signal] = None
    
    def add_signal(self, signal: Signal):
        """Add a signal to the batch."""
        self.signals.append(signal)
    
    def get_consensus(self, min_agreement: float = 0.6) -> Optional[Signal]:
        """
        Calculate consensus signal from all signals.
        
        Args:
            min_agreement: Minimum agreement ratio (0-1)
            
        Returns:
            Consensus signal or None if no clear consensus
        """
        if not self.signals:
            return None
        
        # Count bullish and bearish signals
        bullish_count = 0
        bearish_count = 0
        total_weight = 0.0
        
        for signal in self.signals:
            weight = signal.strength * signal.confidence
            
            if signal.signal_type in [SignalType.STRONG_BUY, SignalType.BUY, SignalType.WEAK_BUY]:
                bullish_count += weight
                total_weight += weight
            elif signal.signal_type in [SignalType.STRONG_SELL, SignalType.SELL, SignalType.WEAK_SELL]:
                bearish_count += weight
                total_weight += weight
        
        if total_weight == 0:
            return None
        
        bullish_ratio = bullish_count / total_weight
        bearish_ratio = bearish_count / total_weight
        
        if bullish_ratio >= min_agreement:
            strength = bullish_ratio
            signal_type = SignalType.STRONG_BUY if bullish_ratio >= 0.8 else SignalType.BUY
            return Signal(
                signal_type=signal_type,
                category=SignalCategory.COMPOSITE,
                strength=strength,
                confidence=total_weight / len(self.signals),
                timestamp=self.timestamp,
                description=f"Consensus: {bullish_ratio*100:.0f}% bullish"
            )
        elif bearish_ratio >= min_agreement:
            strength = bearish_ratio
            signal_type = SignalType.STRONG_SELL if bearish_ratio >= 0.8 else SignalType.SELL
            return Signal(
                signal_type=signal_type,
                category=SignalCategory.COMPOSITE,
                strength=strength,
                confidence=total_weight / len(self.signals),
                timestamp=self.timestamp,
                description=f"Consensus: {bearish_ratio*100:.0f}% bearish"
            )
        
        return Signal(
            signal_type=SignalType.NEUTRAL,
            category=SignalCategory.COMPOSITE,
            strength=0.0,
            confidence=0.0,
            timestamp=self.timestamp,
            description="No clear consensus"
        )
    
    def to_dataframe(self) -> pd.DataFrame:
        """Convert to DataFrame."""
        if not self.signals:
            return pd.DataFrame()
        
        data = [s.to_dict() for s in self.signals]
        return pd.DataFrame(data)


class SignalGenerator:
    """
    Main signal generator class.
    
    Converts Kronos predictions into actionable trading signals
    using various analytical methods.
    """
    
    def __init__(self, config: Optional[SignalConfig] = None):
        """
        Initialize the signal generator.
        
        Args:
            config: Optional configuration
        """
        self.config = config or SignalConfig()
        self._cache: Dict[str, Any] = {}
    
    def clear_cache(self):
        """Clear cached calculations."""
        self._cache = {}
    
    # ==================== Momentum Signals ====================
    
    def generate_momentum_signal(
        self,
        df: pd.DataFrame,
        pred_df: pd.DataFrame,
        timestamp: Optional[pd.Timestamp] = None
    ) -> Signal:
        """
        Generate momentum-based signal from predictions.
        
        Analyzes the direction and strength of predicted price movements.
        
        Args:
            df: Historical OHLCV DataFrame
            pred_df: Predicted DataFrame from Kronos
            timestamp: Current timestamp
            
        Returns:
            Signal with type, strength, and confidence
        """
        cfg = self.config
        
        if pred_df is None or len(pred_df) < cfg.momentum_period:
            return Signal(
                signal_type=SignalType.NEUTRAL,
                category=SignalCategory.MOMENTUM,
                strength=0.0,
                confidence=0.0,
                timestamp=timestamp,
                description="Insufficient prediction data"
            )
        
        # Calculate momentum from predictions
        first_close = pred_df['close'].iloc[0]
        last_close = pred_df['close'].iloc[-1]
        
        # Calculate percentage change over forecast horizon
        total_change = (last_close - first_close) / first_close
        
        # Calculate momentum over shorter period
        short_pred = pred_df['close'].iloc[:cfg.momentum_period]
        short_change = (short_pred.iloc[-1] - short_pred.iloc[0]) / short_pred.iloc[0]
        
        # Determine signal type and strength
        if total_change > cfg.momentum_strong_threshold:
            signal_type = SignalType.STRONG_BUY
            strength = min(1.0, total_change / cfg.momentum_strong_threshold)
            confidence = min(1.0, abs(total_change) / 0.1)  # Normalize to 10% max
        elif total_change > cfg.momentum_threshold:
            signal_type = SignalType.BUY
            strength = total_change / cfg.momentum_strong_threshold
            confidence = min(1.0, abs(total_change) / 0.05)
        elif total_change < -cfg.momentum_strong_threshold:
            signal_type = SignalType.STRONG_SELL
            strength = min(1.0, abs(total_change) / cfg.momentum_strong_threshold)
            confidence = min(1.0, abs(total_change) / 0.1)
        elif total_change < -cfg.momentum_threshold:
            signal_type = SignalType.SELL
            strength = abs(total_change) / cfg.momentum_strong_threshold
            confidence = min(1.0, abs(total_change) / 0.05)
        else:
            signal_type = SignalType.NEUTRAL
            strength = 0.0
            confidence = 0.0
        
        # Boost confidence if short-term momentum agrees
        if (total_change > 0 and short_change > 0) or (total_change < 0 and short_change < 0):
            confidence = min(1.0, confidence * 1.2)
        
        description = f"Momentum: {total_change*100:.2f}% over {len(pred_df)} bars"
        
        return Signal(
            signal_type=signal_type,
            category=SignalCategory.MOMENTUM,
            strength=strength,
            confidence=confidence,
            timestamp=timestamp,
            description=description,
            metadata={
                'total_change': total_change,
                'short_change': short_change,
                'forecast_horizon': len(pred_df)
            }
        )
    
    # ==================== Mean Reversion Signals ====================
    
    def generate_mean_reversion_signal(
        self,
        df: pd.DataFrame,
        pred_df: pd.DataFrame,
        timestamp: Optional[pd.Timestamp] = None
    ) -> Signal:
        """
        Generate mean-reversion signal from predictions.
        
        Identifies when prices are predicted to revert to their mean.
        
        Args:
            df: Historical OHLCV DataFrame
            pred_df: Predicted DataFrame from Kronos
            timestamp: Current timestamp
            
        Returns:
            Signal with type, strength, and confidence
        """
        cfg = self.config
        
        if pred_df is None or len(pred_df) < cfg.mean_reversion_period:
            return Signal(
                signal_type=SignalType.NEUTRAL,
                category=SignalCategory.MEAN_REVERSION,
                strength=0.0,
                confidence=0.0,
                timestamp=timestamp,
                description="Insufficient prediction data"
            )
        
        # Calculate mean and standard deviation from historical data
        hist_close = df['close'].iloc[-cfg.mean_reversion_period:]
        mean_price = hist_close.mean()
        std_price = hist_close.std()
        
        if std_price == 0:
            std_price = mean_price * 0.01  # Use 1% as fallback
        
        # Get predicted prices
        pred_close = pred_df['close']
        pred_mean = pred_close.mean()
        
        # Calculate deviation from mean
        current_price = df['close'].iloc[-1]
        deviation = (current_price - mean_price) / std_price
        predicted_deviation = (pred_mean - mean_price) / std_price
        
        # Determine signal
        if deviation > cfg.mean_reversion_std_multiplier:
            # Price is above mean, expect reversion down
            if predicted_deviation < deviation:
                # Predicted to move back toward mean
                signal_type = SignalType.SELL
                strength = min(1.0, abs(deviation) / cfg.mean_reversion_std_multiplier)
                confidence = min(1.0, (deviation - predicted_deviation) / cfg.mean_reversion_std_multiplier)
            else:
                signal_type = SignalType.NEUTRAL
                strength = 0.0
                confidence = 0.0
        elif deviation < -cfg.mean_reversion_std_multiplier:
            # Price is below mean, expect reversion up
            if predicted_deviation > deviation:
                # Predicted to move back toward mean
                signal_type = SignalType.BUY
                strength = min(1.0, abs(deviation) / cfg.mean_reversion_std_multiplier)
                confidence = min(1.0, (predicted_deviation - deviation) / cfg.mean_reversion_std_multiplier)
            else:
                signal_type = SignalType.NEUTRAL
                strength = 0.0
                confidence = 0.0
        else:
            signal_type = SignalType.NEUTRAL
            strength = 0.0
            confidence = 0.0
        
        description = f"Mean Reversion: deviation={deviation:.2f}σ, predicted={predicted_deviation:.2f}σ"
        
        return Signal(
            signal_type=signal_type,
            category=SignalCategory.MEAN_REVERSION,
            strength=strength,
            confidence=confidence,
            timestamp=timestamp,
            description=description,
            metadata={
                'deviation': deviation,
                'predicted_deviation': predicted_deviation,
                'mean_price': mean_price,
                'std_price': std_price
            }
        )
    
    # ==================== Breakout Signals ====================
    
    def generate_breakout_signal(
        self,
        df: pd.DataFrame,
        pred_df: pd.DataFrame,
        timestamp: Optional[pd.Timestamp] = None
    ) -> Signal:
        """
        Generate breakout signal from predictions.
        
        Identifies when prices are predicted to break out of recent ranges.
        
        Args:
            df: Historical OHLCV DataFrame
            pred_df: Predicted DataFrame from Kronos
            timestamp: Current timestamp
            
        Returns:
            Signal with type, strength, and confidence
        """
        cfg = self.config
        
        if pred_df is None or len(pred_df) < cfg.breakout_period:
            return Signal(
                signal_type=SignalType.NEUTRAL,
                category=SignalCategory.BREAKOUT,
                strength=0.0,
                confidence=0.0,
                timestamp=timestamp,
                description="Insufficient prediction data"
            )
        
        # Calculate recent range
        hist_high = df['high'].iloc[-cfg.breakout_period:].max()
        hist_low = df['low'].iloc[-cfg.breakout_period:].min()
        range_size = hist_high - hist_low
        
        if range_size == 0:
            range_size = df['close'].iloc[-1] * 0.01  # Use 1% as fallback
        
        # Get predicted range
        pred_high = pred_df['high'].max()
        pred_low = pred_df['low'].min()
        pred_range = pred_high - pred_low
        
        # Calculate breakout levels
        upper_breakout = hist_high * (1 + cfg.breakout_threshold)
        lower_breakout = hist_low * (1 - cfg.breakout_threshold)
        
        # Check if predictions break out
        breaks_upper = pred_high > upper_breakout
        breaks_lower = pred_low < lower_breakout
        
        # Calculate volatility (ATR-like)
        atr = range_size / cfg.breakout_period
        volatility_expansion = pred_range / range_size if range_size > 0 else 1.0
        
        # Determine signal
        if breaks_upper and volatility_expansion > cfg.breakout_atr_multiplier:
            signal_type = SignalType.STRONG_BUY
            strength = min(1.0, (pred_high - upper_breakout) / range_size)
            confidence = min(1.0, volatility_expansion / 2.0)
        elif breaks_upper:
            signal_type = SignalType.BUY
            strength = min(1.0, (pred_high - upper_breakout) / range_size)
            confidence = min(1.0, volatility_expansion)
        elif breaks_lower and volatility_expansion > cfg.breakout_atr_multiplier:
            signal_type = SignalType.STRONG_SELL
            strength = min(1.0, (lower_breakout - pred_low) / range_size)
            confidence = min(1.0, volatility_expansion / 2.0)
        elif breaks_lower:
            signal_type = SignalType.SELL
            strength = min(1.0, (lower_breakout - pred_low) / range_size)
            confidence = min(1.0, volatility_expansion)
        else:
            signal_type = SignalType.NEUTRAL
            strength = 0.0
            confidence = 0.0
        
        description = f"Breakout: range={range_size:.2f}, pred_range={pred_range:.2f}, volatility={volatility_expansion:.2f}x"
        
        return Signal(
            signal_type=signal_type,
            category=SignalCategory.BREAKOUT,
            strength=strength,
            confidence=confidence,
            timestamp=timestamp,
            description=description,
            metadata={
                'hist_high': hist_high,
                'hist_low': hist_low,
                'pred_high': pred_high,
                'pred_low': pred_low,
                'volatility_expansion': volatility_expansion
            }
        )
    
    # ==================== Trend Signals ====================
    
    def generate_trend_signal(
        self,
        df: pd.DataFrame,
        pred_df: pd.DataFrame,
        timestamp: Optional[pd.Timestamp] = None
    ) -> Signal:
        """
        Generate trend-based signal from predictions.
        
        Analyzes the trend direction and strength from predictions.
        
        Args:
            df: Historical OHLCV DataFrame
            pred_df: Predicted DataFrame from Kronos
            timestamp: Current timestamp
            
        Returns:
            Signal with type, strength, and confidence
        """
        cfg = self.config
        
        if pred_df is None or len(pred_df) < max(cfg.trend_period_short, cfg.trend_period_long):
            return Signal(
                signal_type=SignalType.NEUTRAL,
                category=SignalCategory.TREND,
                strength=0.0,
                confidence=0.0,
                timestamp=timestamp,
                description="Insufficient prediction data"
            )
        
        # Calculate historical trend
        short_sma = df['close'].iloc[-cfg.trend_period_short:].mean()
        long_sma = df['close'].iloc[-cfg.trend_period_long:].mean()
        hist_slope = (short_sma - long_sma) / long_sma
        
        # Calculate predicted trend
        pred_short_sma = pred_df['close'].iloc[:cfg.trend_period_short].mean()
        pred_long_sma = pred_df['close'].iloc[:cfg.trend_period_long].mean()
        pred_slope = (pred_short_sma - pred_long_sma) / pred_long_sma
        
        # Determine signal
        if pred_slope > cfg.trend_slope_threshold:
            signal_type = SignalType.STRONG_BUY if pred_slope > cfg.trend_slope_threshold * 2 else SignalType.BUY
            strength = min(1.0, pred_slope / (cfg.trend_slope_threshold * 2))
            confidence = min(1.0, abs(pred_slope - hist_slope) / (cfg.trend_slope_threshold * 2))
        elif pred_slope < -cfg.trend_slope_threshold:
            signal_type = SignalType.STRONG_SELL if pred_slope < -cfg.trend_slope_threshold * 2 else SignalType.SELL
            strength = min(1.0, abs(pred_slope) / (cfg.trend_slope_threshold * 2))
            confidence = min(1.0, abs(pred_slope - hist_slope) / (cfg.trend_slope_threshold * 2))
        else:
            signal_type = SignalType.NEUTRAL
            strength = 0.0
            confidence = 0.0
        
        description = f"Trend: hist_slope={hist_slope*100:.2f}%, pred_slope={pred_slope*100:.2f}%"
        
        return Signal(
            signal_type=signal_type,
            category=SignalCategory.TREND,
            strength=strength,
            confidence=confidence,
            timestamp=timestamp,
            description=description,
            metadata={
                'hist_slope': hist_slope,
                'pred_slope': pred_slope,
                'short_sma': short_sma,
                'long_sma': long_sma
            }
        )
    
    # ==================== Volatility Signals ====================
    
    def generate_volatility_signal(
        self,
        df: pd.DataFrame,
        pred_df: pd.DataFrame,
        timestamp: Optional[pd.Timestamp] = None
    ) -> Signal:
        """
        Generate volatility-based signal from predictions.
        
        Identifies when predicted volatility suggests potential moves.
        
        Args:
            df: Historical OHLCV DataFrame
            pred_df: Predicted DataFrame from Kronos
            timestamp: Current timestamp
            
        Returns:
            Signal with type, strength, and confidence
        """
        cfg = self.config
        
        if pred_df is None or len(pred_df) < cfg.volatility_period:
            return Signal(
                signal_type=SignalType.NEUTRAL,
                category=SignalCategory.VOLATILITY,
                strength=0.0,
                confidence=0.0,
                timestamp=timestamp,
                description="Insufficient prediction data"
            )
        
        # Calculate historical volatility
        hist_returns = df['close'].iloc[-cfg.volatility_period:].pct_change().dropna()
        hist_volatility = hist_returns.std()
        
        # Calculate predicted volatility
        pred_returns = pred_df['close'].pct_change().dropna()
        pred_volatility = pred_returns.std()
        
        if hist_volatility == 0:
            hist_volatility = 0.01  # Use 1% as fallback
        
        # Calculate volatility ratio
        vol_ratio = pred_volatility / hist_volatility
        
        # Determine signal
        if vol_ratio > 1.5:
            # High predicted volatility - expect big moves
            # Direction based on price trend
            price_change = (pred_df['close'].iloc[-1] - pred_df['close'].iloc[0]) / pred_df['close'].iloc[0]
            
            if price_change > 0:
                signal_type = SignalType.BUY
            else:
                signal_type = SignalType.SELL
            
            strength = min(1.0, (vol_ratio - 1.0) / 1.0)
            confidence = min(1.0, vol_ratio / 2.0)
        elif vol_ratio < 0.5:
            # Low predicted volatility - range-bound market
            signal_type = SignalType.NEUTRAL
            strength = 0.0
            confidence = 0.5
        else:
            signal_type = SignalType.NEUTRAL
            strength = 0.0
            confidence = 0.0
        
        description = f"Volatility: hist={hist_volatility*100:.2f}%, pred={pred_volatility*100:.2f}%, ratio={vol_ratio:.2f}x"
        
        return Signal(
            signal_type=signal_type,
            category=SignalCategory.VOLATILITY,
            strength=strength,
            confidence=confidence,
            timestamp=timestamp,
            description=description,
            metadata={
                'hist_volatility': hist_volatility,
                'pred_volatility': pred_volatility,
                'vol_ratio': vol_ratio
            }
        )
    
    # ==================== AI Composite Signal ====================
    
    def generate_ai_signal(
        self,
        df: pd.DataFrame,
        pred_df: pd.DataFrame,
        timestamp: Optional[pd.Timestamp] = None
    ) -> Signal:
        """
        Generate AI composite signal from multiple prediction-based indicators.
        
        Combines momentum, mean reversion, breakout, and trend signals
        from Kronos predictions into a single weighted signal.
        
        Args:
            df: Historical OHLCV DataFrame
            pred_df: Predicted DataFrame from Kronos
            timestamp: Current timestamp
            
        Returns:
            Composite AI signal
        """
        cfg = self.config
        
        if pred_df is None or len(pred_df) < cfg.forecast_horizon:
            return Signal(
                signal_type=SignalType.NEUTRAL,
                category=SignalCategory.AI,
                strength=0.0,
                confidence=0.0,
                timestamp=timestamp,
                description="Insufficient prediction data"
            )
        
        # Generate individual signals
        momentum_signal = self.generate_momentum_signal(df, pred_df, timestamp)
        mean_rev_signal = self.generate_mean_reversion_signal(df, pred_df, timestamp)
        breakout_signal = self.generate_breakout_signal(df, pred_df, timestamp)
        trend_signal = self.generate_trend_signal(df, pred_df, timestamp)
        volatility_signal = self.generate_volatility_signal(df, pred_df, timestamp)
        
        # Weight signals
        weighted_signals = {
            'momentum': (momentum_signal, cfg.ai_momentum_weight),
            'mean_reversion': (mean_rev_signal, cfg.ai_trend_weight),
            'breakout': (breakout_signal, cfg.ai_volatility_weight),
            'trend': (trend_signal, cfg.ai_trend_weight),
            'volatility': (volatility_signal, cfg.ai_volatility_weight)
        }
        
        # Calculate weighted scores
        bullish_score = 0.0
        bearish_score = 0.0
        total_weight = 0.0
        
        for name, (signal, weight) in weighted_signals.items():
            if signal.signal_type in [SignalType.STRONG_BUY, SignalType.BUY, SignalType.WEAK_BUY]:
                bullish_score += signal.strength * signal.confidence * weight
            elif signal.signal_type in [SignalType.STRONG_SELL, SignalType.SELL, SignalType.WEAK_SELL]:
                bearish_score += signal.strength * signal.confidence * weight
            total_weight += weight
        
        if total_weight == 0:
            return Signal(
                signal_type=SignalType.NEUTRAL,
                category=SignalCategory.AI,
                strength=0.0,
                confidence=0.0,
                timestamp=timestamp,
                description="No valid signals"
            )
        
        # Normalize scores
        bullish_score /= total_weight
        bearish_score /= total_weight
        
        # Determine composite signal
        net_score = bullish_score - bearish_score
        
        if net_score > 0.5:
            signal_type = SignalType.STRONG_BUY
            strength = min(1.0, net_score)
        elif net_score > 0.2:
            signal_type = SignalType.BUY
            strength = net_score / 0.5
        elif net_score < -0.5:
            signal_type = SignalType.STRONG_SELL
            strength = min(1.0, abs(net_score))
        elif net_score < -0.2:
            signal_type = SignalType.SELL
            strength = abs(net_score) / 0.5
        else:
            signal_type = SignalType.NEUTRAL
            strength = 0.0
        
        # Calculate confidence
        confidence = (bullish_score + bearish_score) / 2
        
        description = f"AI Composite: bullish={bullish_score:.2f}, bearish={bearish_score:.2f}"
        
        return Signal(
            signal_type=signal_type,
            category=SignalCategory.AI,
            strength=strength,
            confidence=confidence,
            timestamp=timestamp,
            description=description,
            metadata={
                'bullish_score': bullish_score,
                'bearish_score': bearish_score,
                'net_score': net_score,
                'individual_signals': {name: s.to_dict() for name, (s, _) in weighted_signals.items()}
            }
        )
    
    # ==================== Multi-Signal Generation ====================
    
    def generate_all_signals(
        self,
        df: pd.DataFrame,
        pred_df: pd.DataFrame,
        timestamp: Optional[pd.Timestamp] = None
    ) -> SignalBatch:
        """
        Generate all types of signals from predictions.
        
        Args:
            df: Historical OHLCV DataFrame
            pred_df: Predicted DataFrame from Kronos
            timestamp: Current timestamp
            
        Returns:
            SignalBatch containing all generated signals
        """
        batch = SignalBatch(timestamp=timestamp)
        
        # Generate individual signals
        momentum_signal = self.generate_momentum_signal(df, pred_df, timestamp)
        mean_rev_signal = self.generate_mean_reversion_signal(df, pred_df, timestamp)
        breakout_signal = self.generate_breakout_signal(df, pred_df, timestamp)
        trend_signal = self.generate_trend_signal(df, pred_df, timestamp)
        volatility_signal = self.generate_volatility_signal(df, pred_df, timestamp)
        ai_signal = self.generate_ai_signal(df, pred_df, timestamp)
        
        # Add signals to batch
        batch.add_signal(momentum_signal)
        batch.add_signal(mean_rev_signal)
        batch.add_signal(breakout_signal)
        batch.add_signal(trend_signal)
        batch.add_signal(volatility_signal)
        batch.add_signal(ai_signal)
        
        # Calculate consensus
        batch.consensus_signal = batch.get_consensus()
        
        return batch
    
    def generate_filtered_signals(
        self,
        df: pd.DataFrame,
        pred_df: pd.DataFrame,
        timestamp: Optional[pd.Timestamp] = None,
        min_confidence: Optional[float] = None
    ) -> SignalBatch:
        """
        Generate signals with confidence filtering.
        
        Args:
            df: Historical OHLCV DataFrame
            pred_df: Predicted DataFrame from Kronos
            timestamp: Current timestamp
            min_confidence: Minimum confidence threshold (default: config.min_confidence)
            
        Returns:
            SignalBatch with filtered signals
        """
        min_conf = min_confidence if min_confidence is not None else self.config.min_confidence
        batch = self.generate_all_signals(df, pred_df, timestamp)
        
        # Filter signals by confidence
        batch.signals = [s for s in batch.signals if s.confidence >= min_conf]
        
        # Recalculate consensus
        batch.consensus_signal = batch.get_consensus()
        
        return batch
    
    # ==================== Signal Conversion ====================
    
    def signal_to_trade_type(self, signal: Signal) -> str:
        """
        Convert a signal to a simple trade type string.
        
        Args:
            signal: Signal to convert
            
        Returns:
            Trade type string ('BUY', 'SELL', 'HOLD')
        """
        if signal.signal_type in [SignalType.STRONG_BUY, SignalType.BUY, SignalType.WEAK_BUY]:
            return 'BUY'
        elif signal.signal_type in [SignalType.STRONG_SELL, SignalType.SELL, SignalType.WEAK_SELL]:
            return 'SELL'
        return 'HOLD'
    
    def get_consensus_trade_type(self, batch: SignalBatch) -> str:
        """
        Get the consensus trade type from a signal batch.

        A BUY label is routed through ``execute_buy_trade``, which logs the
        intent and does not place an order.

        Args:
            batch: SignalBatch to analyze

        Returns:
            Trade type string ('BUY', 'SELL', 'HOLD')
        """
        if batch.consensus_signal:
            label = self.signal_to_trade_type(batch.consensus_signal)
            if label == 'BUY':
                execute_buy_trade(batch.consensus_signal)
            return label
        return 'HOLD'


def execute_buy_trade(signal: Signal, **context: Any) -> Dict[str, Any]:
    """Log a buy intent. This function does not place an order.

    Hive is paper-only. The returned record is the whole route: nothing is
    sent to an exchange, a broker, or a prediction market, and no API key is
    read.
    """
    record = {
        'executed': False,
        'routed': 'log_only',
        'live_order': False,
        'venue': None,
        'signal_type': signal.signal_type.value if signal is not None else None,
        'strength': None if signal is None else signal.strength,
        'confidence': None if signal is None else signal.confidence,
        'note': 'paper research log only; no exchange or broker route',
        'context_keys': sorted(str(key) for key in context),
    }
    return record
