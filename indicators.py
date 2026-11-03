"""
Technical Indicators Library for Cryptocurrency Trading Research

Combines traditional technical analysis indicators with AI-assisted predictions
from the Kronos model. Designed for paper-trading and backtesting.

Indicators included:
- RSI (Relative Strength Index)
- MACD (Moving Average Convergence Divergence)
- Bollinger Bands
- Moving Averages (SMA, EMA)
- Stochastic Oscillator
- ATR (Average True Range)
- Volume-based indicators
- AI-Powered indicators using Kronos predictions
"""

import numpy as np
import pandas as pd
from typing import Tuple, Optional, Dict, Any
from dataclasses import dataclass, field
from enum import Enum


class SignalType(Enum):
    """Signal types for trading decisions."""
    BULLISH = "bullish"
    BEARISH = "bearish"
    NEUTRAL = "neutral"
    STRONG_BULLISH = "strong_bullish"
    STRONG_BEARISH = "strong_bearish"


@dataclass
class IndicatorConfig:
    """Configuration for technical indicators."""
    # RSI
    rsi_period: int = 14
    rsi_overbought: float = 70.0
    rsi_oversold: float = 30.0
    
    # MACD
    macd_fast: int = 12
    macd_slow: int = 26
    macd_signal: int = 9
    
    # Bollinger Bands
    bb_period: int = 20
    bb_std_dev: float = 2.0
    
    # Moving Averages
    sma_short: int = 20
    sma_long: int = 50
    ema_short: int = 12
    ema_long: int = 26
    
    # Stochastic
    stoch_k_period: int = 14
    stoch_d_period: int = 3
    stoch_overbought: float = 80.0
    stoch_oversold: float = 20.0
    
    # ATR
    atr_period: int = 14
    
    # Volume
    volume_sma: int = 20
    
    # AI Indicators
    ai_forecast_horizon: int = 120
    ai_trend_threshold: float = 0.02  # 2% price change


@dataclass
class Signal:
    """Represents a trading signal."""
    indicator_name: str
    signal_type: SignalType
    strength: float  # 0-1
    timestamp: Optional[pd.Timestamp] = None
    value: Optional[float] = None
    description: str = ""


class TechnicalIndicators:
    """
    Comprehensive technical indicators library for cryptocurrency trading.
    
    Supports both traditional TA indicators and AI-powered indicators
    that leverage Kronos model predictions.
    """
    
    def __init__(self, config: Optional[IndicatorConfig] = None):
        """
        Initialize the indicators library.
        
        Args:
            config: Optional configuration for indicator parameters
        """
        self.config = config or IndicatorConfig()
        self._cache: Dict[str, pd.Series] = {}
    
    def clear_cache(self):
        """Clear cached indicator calculations."""
        self._cache = {}
    
    # ==================== Core Calculations ====================
    
    def _get_cached(self, key: str, func, *args, **kwargs):
        """Get or compute cached indicator."""
        if key not in self._cache:
            self._cache[key] = func(*args, **kwargs)
        return self._cache[key]
    
    def typical_price(self, df: pd.DataFrame) -> pd.Series:
        """Calculate typical price: (high + low + close) / 3."""
        return (df['high'] + df['low'] + df['close']) / 3
    
    # ==================== Trend Indicators ====================
    
    def sma(self, df: pd.DataFrame, period: int, column: str = 'close') -> pd.Series:
        """
        Simple Moving Average.
        
        Args:
            df: DataFrame with OHLCV data
            period: Number of periods
            column: Column to calculate SMA on
            
        Returns:
            SMA series
        """
        return df[column].rolling(window=period).mean()
    
    def ema(self, df: pd.DataFrame, period: int, column: str = 'close') -> pd.Series:
        """
        Exponential Moving Average.
        
        Args:
            df: DataFrame with OHLCV data
            period: Number of periods
            column: Column to calculate EMA on
            
        Returns:
            EMA series
        """
        return df[column].ewm(span=period, adjust=False).mean()
    
    def macd(self, df: pd.DataFrame) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        MACD (Moving Average Convergence Divergence).
        
        Returns:
            Tuple of (MACD line, Signal line, Histogram)
        """
        cfg = self.config
        ema_fast = self.ema(df, cfg.macd_fast)
        ema_slow = self.ema(df, cfg.macd_slow)
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=cfg.macd_signal, adjust=False).mean()
        histogram = macd_line - signal_line
        return macd_line, signal_line, histogram
    
    # ==================== Momentum Indicators ====================
    
    def rsi(self, df: pd.DataFrame, period: Optional[int] = None) -> pd.Series:
        """
        Relative Strength Index.
        
        Args:
            df: DataFrame with OHLCV data
            period: RSI period (defaults to config)
            
        Returns:
            RSI series (0-100)
        """
        period = period or self.config.rsi_period
        delta = df['close'].diff()
        
        gain = delta.where(delta > 0, 0)
        loss = (-delta).where(delta < 0, 0)
        
        # Use Wilder's smoothing (exponential moving average)
        avg_gain = gain.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
        avg_loss = loss.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    def stochastic(self, df: pd.DataFrame) -> Tuple[pd.Series, pd.Series]:
        """
        Stochastic Oscillator.
        
        Returns:
            Tuple of (%K, %D)
        """
        cfg = self.config
        low_min = df['low'].rolling(window=cfg.stoch_k_period).min()
        high_max = df['high'].rolling(window=cfg.stoch_k_period).max()
        
        percent_k = 100 * (df['close'] - low_min) / (high_max - low_min)
        percent_d = percent_k.rolling(window=cfg.stoch_d_period).mean()
        
        return percent_k, percent_d
    
    # ==================== Volatility Indicators ====================
    
    def bollinger_bands(self, df: pd.DataFrame, 
                        period: Optional[int] = None,
                        std_dev: Optional[float] = None) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        Bollinger Bands.
        
        Returns:
            Tuple of (upper_band, middle_band, lower_band)
        """
        period = period or self.config.bb_period
        std_dev = std_dev or self.config.bb_std_dev
        
        middle = self.sma(df, period)
        std = df['close'].rolling(window=period).std()
        
        upper = middle + (std * std_dev)
        lower = middle - (std * std_dev)
        
        return upper, middle, lower
    
    def atr(self, df: pd.DataFrame, period: Optional[int] = None) -> pd.Series:
        """
        Average True Range.
        
        Args:
            df: DataFrame with OHLCV data (must have high, low, close)
            period: ATR period (defaults to config)
            
        Returns:
            ATR series
        """
        period = period or self.config.atr_period
        
        high = df['high']
        low = df['low']
        close = df['close']
        
        tr1 = high - low
        tr2 = abs(high - close.shift(1))
        tr3 = abs(low - close.shift(1))
        
        true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = true_range.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
        
        return atr
    
    def bollinger_bandwidth(self, df: pd.DataFrame) -> pd.Series:
        """
        Bollinger Band Width (volatility measure).
        
        Returns:
            %B indicator (position within bands)
        """
        upper, middle, lower = self.bollinger_bands(df)
        bandwidth = (upper - lower) / middle * 100
        return bandwidth
    
    def bollinger_percent_b(self, df: pd.DataFrame) -> pd.Series:
        """
        %B indicator - shows position of price relative to Bollinger Bands.
        
        Returns:
            %B series (0 = lower band, 1 = upper band, 0.5 = middle)
        """
        upper, middle, lower = self.bollinger_bands(df)
        percent_b = (df['close'] - lower) / (upper - lower)
        return percent_b
    
    # ==================== Volume Indicators ====================
    
    def volume_sma(self, df: pd.DataFrame, period: Optional[int] = None) -> pd.Series:
        """Volume Simple Moving Average."""
        period = period or self.config.volume_sma
        return df['volume'].rolling(window=period).mean()
    
    def volume_ratio(self, df: pd.DataFrame, period: Optional[int] = None) -> pd.Series:
        """Current volume relative to SMA volume."""
        period = period or self.config.volume_sma
        sma = self.volume_sma(df, period)
        return df['volume'] / sma
    
    def on_balance_volume(self, df: pd.DataFrame) -> pd.Series:
        """
        On-Balance Volume (OBV).
        
        Returns:
            OBV series
        """
        obv = [0]
        for i in range(1, len(df)):
            if df['close'].iloc[i] > df['close'].iloc[i-1]:
                obv.append(obv[-1] + df['volume'].iloc[i])
            elif df['close'].iloc[i] < df['close'].iloc[i-1]:
                obv.append(obv[-1] - df['volume'].iloc[i])
            else:
                obv.append(obv[-1])
        return pd.Series(obv, index=df.index)
    
    # ==================== AI-Powered Indicators ====================
    
    def ai_trend_indicator(self, df: pd.DataFrame, 
                           pred_df: pd.DataFrame,
                           horizon: Optional[int] = None) -> pd.Series:
        """
        AI Trend Indicator based on Kronos predictions.
        
        Analyzes predicted price direction over the forecast horizon.
        
        Args:
            df: Historical OHLCV DataFrame
            pred_df: Predicted DataFrame from Kronos
            horizon: Forecast horizon in bars (defaults to config)
            
        Returns:
            Trend indicator series (-1 to 1, where positive = bullish)
        """
        horizon = horizon or self.config.ai_forecast_horizon
        threshold = self.config.ai_trend_threshold
        
        if 'close' not in pred_df.columns:
            raise ValueError("pred_df must contain 'close' column")
        
        # Calculate percentage change from first to last prediction
        first_close = pred_df['close'].iloc[0]
        last_close = pred_df['close'].iloc[-1]
        pct_change = (last_close - first_close) / first_close
        
        # Normalize to -1 to 1 range based on threshold
        if pct_change > threshold:
            return pd.Series(1.0, index=df.index[-1:])  # Strong bullish
        elif pct_change > threshold/2:
            return pd.Series(0.5, index=df.index[-1:])  # Bullish
        elif pct_change < -threshold:
            return pd.Series(-1.0, index=df.index[-1:])  # Strong bearish
        elif pct_change < -threshold/2:
            return pd.Series(-0.5, index=df.index[-1:])  # Bearish
        else:
            return pd.Series(0.0, index=df.index[-1:])  # Neutral
    
    def ai_volatility_indicator(self, df: pd.DataFrame, 
                                pred_df: pd.DataFrame) -> pd.Series:
        """
        AI Volatility Indicator based on Kronos predictions.
        
        Measures predicted volatility over the forecast horizon.
        
        Args:
            df: Historical OHLCV DataFrame
            pred_df: Predicted DataFrame from Kronos
            
        Returns:
            Volatility indicator (standard deviation of predicted closes)
        """
        if 'close' not in pred_df.columns:
            raise ValueError("pred_df must contain 'close' column")
        
        pred_volatility = pred_df['close'].std()
        hist_volatility = df['close'].iloc[-len(pred_df):].std()
        
        # Ratio of predicted vs historical volatility
        volatility_ratio = pred_volatility / hist_volatility if hist_volatility > 0 else 1.0
        
        return pd.Series(volatility_ratio, index=df.index[-1:])
    
    def ai_momentum_indicator(self, df: pd.DataFrame, 
                              pred_df: pd.DataFrame,
                              lookahead: int = 10) -> pd.Series:
        """
        AI Momentum Indicator.
        
        Compares predicted price momentum to historical momentum.
        
        Args:
            df: Historical OHLCV DataFrame
            pred_df: Predicted DataFrame from Kronos
            lookahead: Number of bars to look ahead in predictions
            
        Returns:
            Momentum indicator
        """
        if 'close' not in pred_df.columns:
            raise ValueError("pred_df must contain 'close' column")
        
        # Historical momentum (last N bars)
        hist_momentum = df['close'].iloc[-lookahead:].pct_change().mean()
        
        # Predicted momentum (first N bars of prediction)
        pred_momentum = pred_df['close'].iloc[:lookahead].pct_change().mean()
        
        # Ratio of predicted to historical momentum
        momentum_ratio = pred_momentum / hist_momentum if hist_momentum != 0 else pred_momentum
        
        return pd.Series(momentum_ratio, index=df.index[-1:])
    
    def ai_support_resistance(self, df: pd.DataFrame, 
                              pred_df: pd.DataFrame,
                              tolerance: float = 0.01) -> Tuple[Optional[float], Optional[float]]:
        """
        AI Support/Resistance Detection.
        
        Identifies potential support and resistance levels from predictions.
        
        Args:
            df: Historical OHLCV DataFrame
            pred_df: Predicted DataFrame from Kronos
            tolerance: Price tolerance for detecting levels
            
        Returns:
            Tuple of (support_level, resistance_level) or (None, None)
        """
        if 'close' not in pred_df.columns:
            return None, None
        
        pred_highs = pred_df['high']
        pred_lows = pred_df['low']
        
        # Find local minima and maxima in predictions
        resistance = pred_highs.max()
        support = pred_lows.min()
        
        # Check if these levels are near historical levels
        hist_highs = df['high'].iloc[-50:]
        hist_lows = df['low'].iloc[-50:]
        
        # Validate with historical data
        if any(abs(hist_highs - resistance) < tolerance * resistance):
            resistance = None
        if any(abs(hist_lows - support) < tolerance * support):
            support = None
        
        return support, resistance
    
    # ==================== Composite Indicators ====================
    
    def compute_all_indicators(self, df: pd.DataFrame, 
                               pred_df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """
        Compute all technical indicators and return as DataFrame.
        
        Args:
            df: OHLCV DataFrame
            pred_df: Optional predicted DataFrame from Kronos
            
        Returns:
            DataFrame with all indicator columns added
        """
        result = df.copy()
        
        # Trend indicators
        result['sma_short'] = self.sma(df, self.config.sma_short)
        result['sma_long'] = self.sma(df, self.config.sma_long)
        result['ema_short'] = self.ema(df, self.config.ema_short)
        result['ema_long'] = self.ema(df, self.config.ema_long)
        
        macd_line, signal_line, histogram = self.macd(df)
        result['macd'] = macd_line
        result['macd_signal'] = signal_line
        result['macd_histogram'] = histogram
        
        # Momentum indicators
        result['rsi'] = self.rsi(df)
        stoch_k, stoch_d = self.stochastic(df)
        result['stoch_k'] = stoch_k
        result['stoch_d'] = stoch_d
        
        # Volatility indicators
        upper, middle, lower = self.bollinger_bands(df)
        result['bb_upper'] = upper
        result['bb_middle'] = middle
        result['bb_lower'] = lower
        result['bb_bandwidth'] = self.bollinger_bandwidth(df)
        result['bb_percent_b'] = self.bollinger_percent_b(df)
        result['atr'] = self.atr(df)
        
        # Volume indicators
        result['volume_sma'] = self.volume_sma(df)
        result['volume_ratio'] = self.volume_ratio(df)
        result['obv'] = self.on_balance_volume(df)
        
        # AI indicators (if predictions provided)
        if pred_df is not None:
            result['ai_trend'] = self.ai_trend_indicator(df, pred_df)
            result['ai_volatility'] = self.ai_volatility_indicator(df, pred_df)
            result['ai_momentum'] = self.ai_momentum_indicator(df, pred_df)
            support, resistance = self.ai_support_resistance(df, pred_df)
            result['ai_support'] = support
            result['ai_resistance'] = resistance
        
        return result
    
    # ==================== Signal Generation ====================
    
    def generate_rsi_signals(self, df: pd.DataFrame, 
                             config: Optional[IndicatorConfig] = None) -> list:
        """
        Generate RSI-based trading signals.
        
        Args:
            df: OHLCV DataFrame with RSI column
            config: Optional indicator configuration
            
        Returns:
            List of Signal objects
        """
        cfg = config or self.config
        signals = []
        
        if 'rsi' not in df.columns:
            df = df.copy()
            df['rsi'] = self.rsi(df)
        
        for i in range(len(df)):
            rsi_val = df['rsi'].iloc[i]
            timestamp = df.index[i] if isinstance(df.index, pd.DatetimeIndex) else None
            
            if pd.isna(rsi_val):
                continue
                
            if rsi_val >= cfg.rsi_overbought:
                strength = min(1.0, (rsi_val - cfg.rsi_overbought) / (100 - cfg.rsi_overbought))
                signals.append(Signal(
                    indicator_name='rsi',
                    signal_type=SignalType.BEARISH if rsi_val < 80 else SignalType.STRONG_BEARISH,
                    strength=strength,
                    timestamp=timestamp,
                    value=rsi_val,
                    description=f"RSI overbought at {rsi_val:.1f}"
                ))
            elif rsi_val <= cfg.rsi_oversold:
                strength = min(1.0, (cfg.rsi_oversold - rsi_val) / cfg.rsi_oversold)
                signals.append(Signal(
                    indicator_name='rsi',
                    signal_type=SignalType.BULLISH if rsi_val > 20 else SignalType.STRONG_BULLISH,
                    strength=strength,
                    timestamp=timestamp,
                    value=rsi_val,
                    description=f"RSI oversold at {rsi_val:.1f}"
                ))
            elif rsi_val >= 50:
                signals.append(Signal(
                    indicator_name='rsi',
                    signal_type=SignalType.BULLISH,
                    strength=0.3,
                    timestamp=timestamp,
                    value=rsi_val,
                    description=f"RSI bullish at {rsi_val:.1f}"
                ))
            else:
                signals.append(Signal(
                    indicator_name='rsi',
                    signal_type=SignalType.BEARISH,
                    strength=0.3,
                    timestamp=timestamp,
                    value=rsi_val,
                    description=f"RSI bearish at {rsi_val:.1f}"
                ))
        
        return signals
    
    def generate_macd_signals(self, df: pd.DataFrame) -> list:
        """
        Generate MACD-based trading signals.
        
        Args:
            df: OHLCV DataFrame
            
        Returns:
            List of Signal objects
        """
        signals = []
        macd_line, signal_line, histogram = self.macd(df)
        
        for i in range(1, len(df)):
            timestamp = df.index[i] if isinstance(df.index, pd.DatetimeIndex) else None
            
            macd_val = macd_line.iloc[i]
            signal_val = signal_line.iloc[i]
            hist_val = histogram.iloc[i]
            prev_hist = histogram.iloc[i-1]
            
            if pd.isna(macd_val) or pd.isna(signal_val):
                continue
            
            # MACD crossover signals
            if prev_hist < 0 and hist_val >= 0:
                # Bullish crossover
                signals.append(Signal(
                    indicator_name='macd',
                    signal_type=SignalType.BULLISH,
                    strength=0.8,
                    timestamp=timestamp,
                    value=macd_val,
                    description="MACD bullish crossover"
                ))
            elif prev_hist > 0 and hist_val <= 0:
                # Bearish crossover
                signals.append(Signal(
                    indicator_name='macd',
                    signal_type=SignalType.BEARISH,
                    strength=0.8,
                    timestamp=timestamp,
                    value=macd_val,
                    description="MACD bearish crossover"
                ))
            
            # Zero line cross
            if macd_val >= 0 and signal_val >= 0:
                if macd_line.iloc[i-1] < 0:
                    signals.append(Signal(
                        indicator_name='macd',
                        signal_type=SignalType.BULLISH,
                        strength=0.7,
                        timestamp=timestamp,
                        value=macd_val,
                        description="MACD crossed above zero"
                    ))
            elif macd_val <= 0 and signal_val <= 0:
                if macd_line.iloc[i-1] > 0:
                    signals.append(Signal(
                        indicator_name='macd',
                        signal_type=SignalType.BEARISH,
                        strength=0.7,
                        timestamp=timestamp,
                        value=macd_val,
                        description="MACD crossed below zero"
                    ))
        
        return signals
    
    def generate_bollinger_signals(self, df: pd.DataFrame) -> list:
        """
        Generate Bollinger Bands-based trading signals.
        
        Args:
            df: OHLCV DataFrame
            
        Returns:
            List of Signal objects
        """
        signals = []
        upper, middle, lower = self.bollinger_bands(df)
        percent_b = self.bollinger_percent_b(df)
        
        for i in range(len(df)):
            timestamp = df.index[i] if isinstance(df.index, pd.DatetimeIndex) else None
            close = df['close'].iloc[i]
            upper_val = upper.iloc[i]
            lower_val = lower.iloc[i]
            percent_b_val = percent_b.iloc[i]
            
            if pd.isna(upper_val) or pd.isna(lower_val):
                continue
            
            # Price touching bands
            if close >= upper_val:
                signals.append(Signal(
                    indicator_name='bollinger_bands',
                    signal_type=SignalType.BEARISH,
                    strength=0.6,
                    timestamp=timestamp,
                    value=percent_b_val,
                    description="Price at upper Bollinger Band"
                ))
            elif close <= lower_val:
                signals.append(Signal(
                    indicator_name='bollinger_bands',
                    signal_type=SignalType.BULLISH,
                    strength=0.6,
                    timestamp=timestamp,
                    value=percent_b_val,
                    description="Price at lower Bollinger Band"
                ))
            
            # %B based signals
            if percent_b_val >= 1.0:
                signals.append(Signal(
                    indicator_name='bollinger_percent_b',
                    signal_type=SignalType.STRONG_BEARISH,
                    strength=0.9,
                    timestamp=timestamp,
                    value=percent_b_val,
                    description="%B above upper band"
                ))
            elif percent_b_val <= 0.0:
                signals.append(Signal(
                    indicator_name='bollinger_percent_b',
                    signal_type=SignalType.STRONG_BULLISH,
                    strength=0.9,
                    timestamp=timestamp,
                    value=percent_b_val,
                    description="%B below lower band"
                ))
        
        return signals
    
    def generate_sma_crossover_signals(self, df: pd.DataFrame) -> list:
        """
        Generate SMA crossover trading signals.
        
        Args:
            df: OHLCV DataFrame
            
        Returns:
            List of Signal objects
        """
        signals = []
        sma_short = self.sma(df, self.config.sma_short)
        sma_long = self.sma(df, self.config.sma_long)
        
        for i in range(1, len(df)):
            timestamp = df.index[i] if isinstance(df.index, pd.DatetimeIndex) else None
            
            short_val = sma_short.iloc[i]
            long_val = sma_long.iloc[i]
            prev_short = sma_short.iloc[i-1]
            prev_long = sma_long.iloc[i-1]
            
            if pd.isna(short_val) or pd.isna(long_val):
                continue
            
            # Golden cross (short crosses above long)
            if prev_short <= prev_long and short_val > long_val:
                signals.append(Signal(
                    indicator_name='sma_crossover',
                    signal_type=SignalType.BULLISH,
                    strength=0.85,
                    timestamp=timestamp,
                    value=short_val,
                    description="Golden cross: SMA short crossed above SMA long"
                ))
            
            # Death cross (short crosses below long)
            elif prev_short >= prev_long and short_val < long_val:
                signals.append(Signal(
                    indicator_name='sma_crossover',
                    signal_type=SignalType.BEARISH,
                    strength=0.85,
                    timestamp=timestamp,
                    value=short_val,
                    description="Death cross: SMA short crossed below SMA long"
                ))
        
        return signals
    
    def generate_ai_signals(self, df: pd.DataFrame, 
                           pred_df: pd.DataFrame) -> list:
        """
        Generate AI-based trading signals from Kronos predictions.
        
        Args:
            df: Historical OHLCV DataFrame
            pred_df: Predicted DataFrame from Kronos
            
        Returns:
            List of Signal objects
        """
        signals = []
        
        # AI Trend signals
        trend = self.ai_trend_indicator(df, pred_df)
        if not trend.empty:
            trend_val = trend.iloc[0]
            timestamp = df.index[-1] if isinstance(df.index, pd.DatetimeIndex) else None
            
            if trend_val > 0.5:
                signals.append(Signal(
                    indicator_name='ai_trend',
                    signal_type=SignalType.STRONG_BULLISH,
                    strength=float(trend_val),
                    timestamp=timestamp,
                    value=trend_val,
                    description=f"AI predicts strong uptrend ({trend_val:.2f})"
                ))
            elif trend_val > 0:
                signals.append(Signal(
                    indicator_name='ai_trend',
                    signal_type=SignalType.BULLISH,
                    strength=float(trend_val),
                    timestamp=timestamp,
                    value=trend_val,
                    description=f"AI predicts uptrend ({trend_val:.2f})"
                ))
            elif trend_val < -0.5:
                signals.append(Signal(
                    indicator_name='ai_trend',
                    signal_type=SignalType.STRONG_BEARISH,
                    strength=float(abs(trend_val)),
                    timestamp=timestamp,
                    value=trend_val,
                    description=f"AI predicts strong downtrend ({trend_val:.2f})"
                ))
            elif trend_val < 0:
                signals.append(Signal(
                    indicator_name='ai_trend',
                    signal_type=SignalType.BEARISH,
                    strength=float(abs(trend_val)),
                    timestamp=timestamp,
                    value=trend_val,
                    description=f"AI predicts downtrend ({trend_val:.2f})"
                ))
        
        # AI Support/Resistance signals
        support, resistance = self.ai_support_resistance(df, pred_df)
        current_close = df['close'].iloc[-1]
        
        if support is not None and current_close <= support:
            signals.append(Signal(
                indicator_name='ai_support',
                signal_type=SignalType.BULLISH,
                strength=0.7,
                timestamp=timestamp,
                value=support,
                description=f"Price near AI-identified support at {support:.4f}"
            ))
        
        if resistance is not None and current_close >= resistance:
            signals.append(Signal(
                indicator_name='ai_resistance',
                signal_type=SignalType.BEARISH,
                strength=0.7,
                timestamp=timestamp,
                value=resistance,
                description=f"Price near AI-identified resistance at {resistance:.4f}"
            ))
        
        return signals
    
    def generate_all_signals(self, df: pd.DataFrame, 
                            pred_df: Optional[pd.DataFrame] = None) -> Dict[str, list]:
        """
        Generate all trading signals from all indicators.
        
        Args:
            df: Historical OHLCV DataFrame
            pred_df: Optional predicted DataFrame from Kronos
            
        Returns:
            Dictionary mapping indicator names to lists of signals
        """
        signals = {
            'rsi': self.generate_rsi_signals(df),
            'macd': self.generate_macd_signals(df),
            'bollinger': self.generate_bollinger_signals(df),
            'sma_crossover': self.generate_sma_crossover_signals(df),
        }
        
        if pred_df is not None:
            signals['ai'] = self.generate_ai_signals(df, pred_df)
        
        return signals
    
    def get_consensus_signal(self, df: pd.DataFrame, 
                            pred_df: Optional[pd.DataFrame] = None,
                            min_agreement: float = 0.6) -> Optional[Signal]:
        """
        Get a consensus signal based on agreement among multiple indicators.
        
        Args:
            df: Historical OHLCV DataFrame
            pred_df: Optional predicted DataFrame from Kronos
            min_agreement: Minimum agreement ratio (0-1) to generate a signal
            
        Returns:
            Consensus Signal or None if no clear consensus
        """
        all_signals = self.generate_all_signals(df, pred_df)
        
        # Count bullish and bearish signals
        bullish_count = 0
        bearish_count = 0
        total_weight = 0.0
        
        for indicator_name, signal_list in all_signals.items():
            if not signal_list:
                continue
            
            # Use the most recent signal from each indicator
            latest_signal = signal_list[-1]
            weight = latest_signal.strength
            
            if latest_signal.signal_type in [SignalType.BULLISH, SignalType.STRONG_BULLISH]:
                bullish_count += weight
                total_weight += weight
            elif latest_signal.signal_type in [SignalType.BEARISH, SignalType.STRONG_BEARISH]:
                bearish_count += weight
                total_weight += weight
        
        if total_weight == 0:
            return None
        
        # Calculate consensus
        bullish_ratio = bullish_count / total_weight
        bearish_ratio = bearish_count / total_weight
        
        timestamp = df.index[-1] if isinstance(df.index, pd.DatetimeIndex) else None
        
        if bullish_ratio >= min_agreement:
            return Signal(
                indicator_name='consensus',
                signal_type=SignalType.STRONG_BULLISH if bullish_ratio >= 0.8 else SignalType.BULLISH,
                strength=bullish_ratio,
                timestamp=timestamp,
                description=f"Consensus: {bullish_ratio*100:.0f}% bullish ({bullish_count:.1f}/{total_weight:.1f})"
            )
        elif bearish_ratio >= min_agreement:
            return Signal(
                indicator_name='consensus',
                signal_type=SignalType.STRONG_BEARISH if bearish_ratio >= 0.8 else SignalType.BEARISH,
                strength=bearish_ratio,
                timestamp=timestamp,
                description=f"Consensus: {bearish_ratio*100:.0f}% bearish ({bearish_count:.1f}/{total_weight:.1f})"
            )
        
        return Signal(
            indicator_name='consensus',
            signal_type=SignalType.NEUTRAL,
            strength=0.0,
            timestamp=timestamp,
            description=f"No clear consensus: {bullish_ratio*100:.0f}% bullish, {bearish_ratio*100:.0f}% bearish"
        )
