"""
Technical Analysis Tool
Advanced technical indicators and pattern recognition
"""
import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
import asyncio
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# Technical analysis library
try:
    import ta
except ImportError:
    print("Warning: 'ta' library not found. Install with: pip install ta")
    ta = None


class TechnicalAnalysisTool:
    """Advanced technical analysis and pattern recognition"""
    
    def __init__(self):
        if ta is None:
            raise ImportError("Technical analysis library 'ta' is required. Install with: pip install ta")
    
    async def calculate_indicators(self, price_data: pd.DataFrame) -> Dict[str, Any]:
        """
        Calculate comprehensive technical indicators.
        
        Args:
            price_data: DataFrame with OHLCV data
            
        Returns:
            Dict with all technical indicators
        """
        try:
            if price_data.empty:
                return {"success": False, "error": "No price data provided"}
            
            # Ensure required columns exist
            required_columns = ['open', 'high', 'low', 'close', 'volume']
            if not all(col in price_data.columns for col in required_columns):
                return {"success": False, "error": "Missing required OHLCV columns"}
            
            df = price_data.copy()
            
            # Trend Indicators
            trend_indicators = await self._calculate_trend_indicators(df)
            
            # Momentum Indicators
            momentum_indicators = await self._calculate_momentum_indicators(df)
            
            # Volatility Indicators
            volatility_indicators = await self._calculate_volatility_indicators(df)
            
            # Volume Indicators
            volume_indicators = await self._calculate_volume_indicators(df)
            
            # Pattern Recognition
            patterns = await self._detect_patterns(df)
            
            # Support and Resistance
            support_resistance = await self._calculate_support_resistance(df)
            
            # Overall signals
            signals = await self._generate_signals(df, trend_indicators, momentum_indicators)
            
            return {
                "success": True,
                "timestamp": datetime.now().isoformat(),
                "data_points": len(df),
                "indicators": {
                    "trend": trend_indicators,
                    "momentum": momentum_indicators,
                    "volatility": volatility_indicators,
                    "volume": volume_indicators
                },
                "patterns": patterns,
                "support_resistance": support_resistance,
                "signals": signals
            }
        
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _calculate_trend_indicators(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate trend-following indicators"""
        try:
            indicators = {}
            
            # Simple Moving Averages
            indicators["sma_20"] = ta.trend.sma_indicator(df['close'], window=20).iloc[-1]
            indicators["sma_50"] = ta.trend.sma_indicator(df['close'], window=50).iloc[-1]
            indicators["sma_200"] = ta.trend.sma_indicator(df['close'], window=200).iloc[-1]
            
            # Exponential Moving Averages
            indicators["ema_12"] = ta.trend.ema_indicator(df['close'], window=12).iloc[-1]
            indicators["ema_26"] = ta.trend.ema_indicator(df['close'], window=26).iloc[-1]
            
            # MACD
            macd_line = ta.trend.macd(df['close'])
            macd_signal = ta.trend.macd_signal(df['close'])
            indicators["macd"] = macd_line.iloc[-1] if not macd_line.isna().iloc[-1] else 0
            indicators["macd_signal"] = macd_signal.iloc[-1] if not macd_signal.isna().iloc[-1] else 0
            indicators["macd_histogram"] = indicators["macd"] - indicators["macd_signal"]
            
            # ADX (Average Directional Index)
            indicators["adx"] = ta.trend.adx(df['high'], df['low'], df['close']).iloc[-1]
            
            # Parabolic SAR
            indicators["psar"] = ta.trend.psar_down(df['high'], df['low'], df['close']).iloc[-1]
            
            # Trend strength
            current_price = df['close'].iloc[-1]
            indicators["trend_strength"] = self._calculate_trend_strength(
                current_price, indicators["sma_20"], indicators["sma_50"], indicators["sma_200"]
            )
            
            return indicators
        
        except Exception as e:
            return {"error": str(e)}
    
    async def _calculate_momentum_indicators(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate momentum oscillators"""
        try:
            indicators = {}
            
            # RSI (Relative Strength Index)
            indicators["rsi"] = ta.momentum.rsi(df['close']).iloc[-1]
            
            # Stochastic Oscillator
            stoch_k = ta.momentum.stoch(df['high'], df['low'], df['close'])
            stoch_d = ta.momentum.stoch_signal(df['high'], df['low'], df['close'])
            indicators["stoch_k"] = stoch_k.iloc[-1] if not stoch_k.isna().iloc[-1] else 50
            indicators["stoch_d"] = stoch_d.iloc[-1] if not stoch_d.isna().iloc[-1] else 50
            
            # Williams %R
            indicators["williams_r"] = ta.momentum.williams_r(df['high'], df['low'], df['close']).iloc[-1]
            
            # Commodity Channel Index (CCI)
            indicators["cci"] = ta.trend.cci(df['high'], df['low'], df['close']).iloc[-1]
            
            # Rate of Change (ROC)
            indicators["roc"] = ta.momentum.roc(df['close']).iloc[-1]
            
            # Momentum score
            indicators["momentum_score"] = self._calculate_momentum_score(
                indicators["rsi"], indicators["stoch_k"], indicators["williams_r"]
            )
            
            return indicators
        
        except Exception as e:
            return {"error": str(e)}
    
    async def _calculate_volatility_indicators(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate volatility indicators"""
        try:
            indicators = {}
            
            # Bollinger Bands
            bb_high = ta.volatility.bollinger_hband(df['close'])
            bb_low = ta.volatility.bollinger_lband(df['close'])
            bb_mid = ta.volatility.bollinger_mavg(df['close'])
            
            indicators["bb_upper"] = bb_high.iloc[-1]
            indicators["bb_lower"] = bb_low.iloc[-1]
            indicators["bb_middle"] = bb_mid.iloc[-1]
            
            current_price = df['close'].iloc[-1]
            indicators["bb_position"] = (current_price - indicators["bb_lower"]) / (indicators["bb_upper"] - indicators["bb_lower"])
            
            # Average True Range (ATR)
            indicators["atr"] = ta.volatility.average_true_range(df['high'], df['low'], df['close']).iloc[-1]
            
            # Historical Volatility
            returns = df['close'].pct_change().dropna()
            indicators["historical_volatility"] = returns.std() * np.sqrt(252)  # Annualized
            
            # Volatility percentile (where current volatility ranks vs historical)
            atr_series = ta.volatility.average_true_range(df['high'], df['low'], df['close'])
            indicators["volatility_percentile"] = (atr_series.iloc[-1] > atr_series).sum() / len(atr_series) * 100
            
            return indicators
        
        except Exception as e:
            return {"error": str(e)}
    
    async def _calculate_volume_indicators(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate volume-based indicators"""
        try:
            indicators = {}
            
            # On-Balance Volume (OBV)
            indicators["obv"] = ta.volume.on_balance_volume(df['close'], df['volume']).iloc[-1]
            
            # Volume SMA
            indicators["volume_sma"] = ta.trend.sma_indicator(df['volume'], window=20).iloc[-1]
            
            # Volume ratio (current vs average)
            current_volume = df['volume'].iloc[-1]
            indicators["volume_ratio"] = current_volume / indicators["volume_sma"] if indicators["volume_sma"] > 0 else 1
            
            # Money Flow Index (MFI)
            indicators["mfi"] = ta.volume.money_flow_index(df['high'], df['low'], df['close'], df['volume']).iloc[-1]
            
            # Volume Price Trend (VPT)
            indicators["vpt"] = ta.volume.volume_price_trend(df['close'], df['volume']).iloc[-1]
            
            # Accumulation/Distribution Line
            indicators["ad_line"] = ta.volume.acc_dist_index(df['high'], df['low'], df['close'], df['volume']).iloc[-1]
            
            return indicators
        
        except Exception as e:
            return {"error": str(e)}
    
    async def _detect_patterns(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Detect chart patterns and formations"""
        try:
            patterns = {}
            
            # Recent price action (last 20 periods)
            recent_data = df.tail(20)
            
            # Doji detection
            patterns["doji"] = self._detect_doji(recent_data.iloc[-1])
            
            # Hammer/Shooting Star
            patterns["hammer"] = self._detect_hammer(recent_data.iloc[-1])
            patterns["shooting_star"] = self._detect_shooting_star(recent_data.iloc[-1])
            
            # Engulfing patterns
            if len(recent_data) >= 2:
                patterns["bullish_engulfing"] = self._detect_bullish_engulfing(recent_data.iloc[-2:])
                patterns["bearish_engulfing"] = self._detect_bearish_engulfing(recent_data.iloc[-2:])
            
            # Support/Resistance breaks
            patterns["support_break"] = self._detect_support_break(df)
            patterns["resistance_break"] = self._detect_resistance_break(df)
            
            # Gap detection
            if len(df) >= 2:
                patterns["gap_up"] = self._detect_gap_up(df.iloc[-2:])
                patterns["gap_down"] = self._detect_gap_down(df.iloc[-2:])
            
            return patterns
        
        except Exception as e:
            return {"error": str(e)}
    
    async def _calculate_support_resistance(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate support and resistance levels"""
        try:
            # Use recent 50 periods for S/R calculation
            recent_data = df.tail(50)
            
            # Find local minima (support) and maxima (resistance)
            highs = recent_data['high'].values
            lows = recent_data['low'].values
            
            # Support levels (local lows)
            support_levels = []
            for i in range(2, len(lows) - 2):
                if lows[i] < lows[i-1] and lows[i] < lows[i+1] and \
                   lows[i] < lows[i-2] and lows[i] < lows[i+2]:
                    support_levels.append(lows[i])
            
            # Resistance levels (local highs)
            resistance_levels = []
            for i in range(2, len(highs) - 2):
                if highs[i] > highs[i-1] and highs[i] > highs[i+1] and \
                   highs[i] > highs[i-2] and highs[i] > highs[i+2]:
                    resistance_levels.append(highs[i])
            
            current_price = df['close'].iloc[-1]
            
            # Find nearest levels
            nearest_support = max([s for s in support_levels if s < current_price], default=None)
            nearest_resistance = min([r for r in resistance_levels if r > current_price], default=None)
            
            return {
                "current_price": current_price,
                "nearest_support": nearest_support,
                "nearest_resistance": nearest_resistance,
                "support_distance": (current_price - nearest_support) / current_price * 100 if nearest_support else None,
                "resistance_distance": (nearest_resistance - current_price) / current_price * 100 if nearest_resistance else None,
                "all_support_levels": sorted(support_levels, reverse=True)[:5],
                "all_resistance_levels": sorted(resistance_levels)[:5]
            }
        
        except Exception as e:
            return {"error": str(e)}
    
    async def _generate_signals(self, df: pd.DataFrame, trend: Dict, momentum: Dict) -> Dict[str, Any]:
        """Generate trading signals based on indicators"""
        try:
            signals = {}
            
            current_price = df['close'].iloc[-1]
            
            # Trend signals
            if current_price > trend.get("sma_20", 0) > trend.get("sma_50", 0):
                signals["trend_signal"] = "bullish"
            elif current_price < trend.get("sma_20", 0) < trend.get("sma_50", 0):
                signals["trend_signal"] = "bearish"
            else:
                signals["trend_signal"] = "neutral"
            
            # Momentum signals
            rsi = momentum.get("rsi", 50)
            if rsi > 70:
                signals["momentum_signal"] = "overbought"
            elif rsi < 30:
                signals["momentum_signal"] = "oversold"
            else:
                signals["momentum_signal"] = "neutral"
            
            # MACD signal
            macd = trend.get("macd", 0)
            macd_signal = trend.get("macd_signal", 0)
            if macd > macd_signal:
                signals["macd_signal"] = "bullish"
            else:
                signals["macd_signal"] = "bearish"
            
            # Overall signal strength (1-10)
            signal_strength = self._calculate_signal_strength(trend, momentum)
            signals["signal_strength"] = signal_strength
            
            # Combined signal
            bullish_signals = sum([
                signals["trend_signal"] == "bullish",
                signals["momentum_signal"] == "oversold",
                signals["macd_signal"] == "bullish",
                signal_strength >= 7
            ])
            
            bearish_signals = sum([
                signals["trend_signal"] == "bearish", 
                signals["momentum_signal"] == "overbought",
                signals["macd_signal"] == "bearish",
                signal_strength <= 3
            ])
            
            if bullish_signals >= 3:
                signals["overall_signal"] = "strong_buy"
            elif bullish_signals >= 2:
                signals["overall_signal"] = "buy"
            elif bearish_signals >= 3:
                signals["overall_signal"] = "strong_sell"
            elif bearish_signals >= 2:
                signals["overall_signal"] = "sell"
            else:
                signals["overall_signal"] = "hold"
            
            return signals
        
        except Exception as e:
            return {"error": str(e)}
    
    # Helper methods for pattern detection
    def _detect_doji(self, candle: pd.Series) -> bool:
        """Detect doji candlestick pattern"""
        body_size = abs(candle['close'] - candle['open'])
        candle_range = candle['high'] - candle['low']
        return body_size < (candle_range * 0.1) if candle_range > 0 else False
    
    def _detect_hammer(self, candle: pd.Series) -> bool:
        """Detect hammer candlestick pattern"""
        body_size = abs(candle['close'] - candle['open'])
        lower_shadow = min(candle['open'], candle['close']) - candle['low']
        upper_shadow = candle['high'] - max(candle['open'], candle['close'])
        
        return (lower_shadow > 2 * body_size) and (upper_shadow < body_size)
    
    def _detect_shooting_star(self, candle: pd.Series) -> bool:
        """Detect shooting star candlestick pattern"""
        body_size = abs(candle['close'] - candle['open'])
        lower_shadow = min(candle['open'], candle['close']) - candle['low']
        upper_shadow = candle['high'] - max(candle['open'], candle['close'])
        
        return (upper_shadow > 2 * body_size) and (lower_shadow < body_size)
    
    def _detect_bullish_engulfing(self, candles: pd.DataFrame) -> bool:
        """Detect bullish engulfing pattern"""
        if len(candles) < 2:
            return False
        
        prev_candle = candles.iloc[0]
        curr_candle = candles.iloc[1]
        
        prev_bearish = prev_candle['close'] < prev_candle['open']
        curr_bullish = curr_candle['close'] > curr_candle['open']
        
        engulfing = (curr_candle['open'] < prev_candle['close'] and 
                    curr_candle['close'] > prev_candle['open'])
        
        return prev_bearish and curr_bullish and engulfing
    
    def _detect_bearish_engulfing(self, candles: pd.DataFrame) -> bool:
        """Detect bearish engulfing pattern"""
        if len(candles) < 2:
            return False
        
        prev_candle = candles.iloc[0]
        curr_candle = candles.iloc[1]
        
        prev_bullish = prev_candle['close'] > prev_candle['open']
        curr_bearish = curr_candle['close'] < curr_candle['open']
        
        engulfing = (curr_candle['open'] > prev_candle['close'] and 
                    curr_candle['close'] < prev_candle['open'])
        
        return prev_bullish and curr_bearish and engulfing
    
    def _detect_gap_up(self, candles: pd.DataFrame) -> bool:
        """Detect gap up"""
        if len(candles) < 2:
            return False
        
        prev_high = candles.iloc[0]['high']
        curr_low = candles.iloc[1]['low']
        
        return curr_low > prev_high
    
    def _detect_gap_down(self, candles: pd.DataFrame) -> bool:
        """Detect gap down"""
        if len(candles) < 2:
            return False
        
        prev_low = candles.iloc[0]['low']
        curr_high = candles.iloc[1]['high']
        
        return curr_high < prev_low
    
    def _detect_support_break(self, df: pd.DataFrame) -> bool:
        """Detect support level break"""
        # Simplified support break detection
        recent_lows = df['low'].tail(10)
        current_price = df['close'].iloc[-1]
        
        support_level = recent_lows.min()
        return current_price < support_level * 0.98  # 2% below support
    
    def _detect_resistance_break(self, df: pd.DataFrame) -> bool:
        """Detect resistance level break"""
        # Simplified resistance break detection
        recent_highs = df['high'].tail(10)
        current_price = df['close'].iloc[-1]
        
        resistance_level = recent_highs.max()
        return current_price > resistance_level * 1.02  # 2% above resistance
    
    def _calculate_trend_strength(self, current: float, sma20: float, sma50: float, sma200: float) -> int:
        """Calculate trend strength (1-10)"""
        score = 5  # neutral
        
        if current > sma20:
            score += 1
        if sma20 > sma50:
            score += 1
        if sma50 > sma200:
            score += 1
        if current > sma200:
            score += 2
        
        return min(10, max(1, score))
    
    def _calculate_momentum_score(self, rsi: float, stoch_k: float, williams_r: float) -> int:
        """Calculate momentum score (1-10)"""
        score = 5  # neutral
        
        # RSI contribution
        if rsi > 70:
            score -= 2
        elif rsi > 60:
            score -= 1
        elif rsi < 30:
            score += 2
        elif rsi < 40:
            score += 1
        
        # Stochastic contribution
        if stoch_k > 80:
            score -= 1
        elif stoch_k < 20:
            score += 1
        
        # Williams %R contribution  
        if williams_r > -20:
            score -= 1
        elif williams_r < -80:
            score += 1
        
        return min(10, max(1, score))
    
    def _calculate_signal_strength(self, trend: Dict, momentum: Dict) -> int:
        """Calculate overall signal strength (1-10)"""
        trend_strength = trend.get("trend_strength", 5)
        momentum_score = momentum.get("momentum_score", 5)
        
        # Average with slight trend bias
        return int((trend_strength * 0.6 + momentum_score * 0.4))


# Convenience functions
async def analyze_stock_technically(price_data: pd.DataFrame) -> Dict[str, Any]:
    """Analyze stock using technical indicators"""
    tool = TechnicalAnalysisTool()
    return await tool.calculate_indicators(price_data)


# Export main classes and functions
__all__ = [
    "TechnicalAnalysisTool",
    "analyze_stock_technically"
]