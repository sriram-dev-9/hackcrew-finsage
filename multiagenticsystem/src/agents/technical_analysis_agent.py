"""
Technical Analysis Agent
Performs comprehensive technical analysis on portfolio holdings
"""
import asyncio
from typing import Dict, Any, List, Tuple
from datetime import datetime, timedelta
import numpy as np

from ..workflows.state import (
    PortfolioAnalysisState,
    AgentResult,
    AgentStatus,
    add_agent_result,
    update_step,
    increment_api_calls
)
from ..tools import TechnicalAnalysisTool, YFinanceTool
from ..config import get_technical_model


async def technical_analysis_agent_node(state: PortfolioAnalysisState) -> PortfolioAnalysisState:
    """
    Technical Analysis Agent - performs comprehensive technical analysis
    
    Responsibilities:
    1. Calculate technical indicators for all holdings
    2. Identify chart patterns and signals
    3. Determine support/resistance levels
    4. Generate trading signals (buy/sell/hold)
    5. Assess technical momentum and trends
    6. Provide confidence levels for signals
    """
    start_time = datetime.now()
    agent_name = "technical_analysis"
    errors = []
    warnings = []
    
    try:
        print(f"📊 Starting Technical Analysis Agent...")
        
        # Update workflow step
        state = update_step(state, "technical_analysis_processing")
        
        # Get symbols and market data
        market_data = state.get("market_data", {})
        symbols = list(market_data.keys())
        
        if not symbols:
            raise ValueError("No symbols found from market intelligence agent")
        
        print(f"   📈 Analyzing {len(symbols)} symbols with technical indicators")
        
        # Initialize tools
        technical_tool = TechnicalAnalysisTool()
        yfinance_tool = YFinanceTool()
        
        try:
            # Perform technical analysis for all symbols
            technical_results = await perform_technical_analysis(
                technical_tool, yfinance_tool, symbols, market_data, state
            )
            
            # Generate trading signals
            trading_signals = generate_trading_signals(technical_results, symbols)
            
            # Analyze portfolio-level technical health
            portfolio_technical_health = analyze_portfolio_technical_health(
                technical_results, trading_signals, symbols
            )
            
            # Identify momentum stocks
            momentum_analysis = identify_momentum_stocks(technical_results, symbols)
            
            # Calculate technical risk metrics
            technical_risks = calculate_technical_risks(technical_results, symbols)
            
            # Count successful vs failed technical analysis
            successful_symbols = [s for s in symbols if technical_results.get(s, {}).get("success")]
            failed_symbols = [s for s in symbols if not technical_results.get(s, {}).get("success")]
            
            if failed_symbols:
                warnings.append(f"Failed technical analysis for {len(failed_symbols)} symbols: {', '.join(failed_symbols)}")
            
            # Prepare comprehensive technical analysis data
            agent_data = {
                "symbols_analyzed": successful_symbols,
                "symbols_failed": failed_symbols,
                "individual_analysis": {
                    symbol: technical_results.get(symbol, {})
                    for symbol in symbols
                },
                "trading_signals": trading_signals,
                "portfolio_technical_health": portfolio_technical_health,
                "momentum_analysis": momentum_analysis,
                "technical_risks": technical_risks,
                "analysis_timestamp": datetime.now().isoformat(),
                "analysis_period": "90_days",  # Standard analysis period
                "indicators_used": [
                    "RSI", "MACD", "Bollinger Bands", "Moving Averages", 
                    "Stochastic", "Williams %R", "Volume", "ATR"
                ]
            }
            
            # Update API call counters
            state = increment_api_calls(state, "yfinance", len(symbols))
            
        finally:
            # Clean up tools
            await yfinance_tool.close()
        
        # Create successful result
        processing_time = (datetime.now() - start_time).total_seconds()
        
        result = AgentResult(
            agent_name=agent_name,
            status=AgentStatus.COMPLETED,
            success=True,
            timestamp=datetime.now().isoformat(),
            processing_time=processing_time,
            data=agent_data,
            errors=errors,
            warnings=warnings
        )
        
        # Add result to state
        state = add_agent_result(state, result)
        state["technical_analysis_results"] = agent_data
        state["trading_signals"] = trading_signals
        
        # Update workflow step
        state = update_step(state, "technical_analysis_complete")
        
        print(f"✅ Technical Analysis Agent completed successfully")
        print(f"   📊 Analyzed {len(successful_symbols)}/{len(symbols)} symbols")
        print(f"   📈 Generated {len([s for s in trading_signals.values() if s.get('signal') == 'BUY'])} BUY signals")
        print(f"   📉 Generated {len([s for s in trading_signals.values() if s.get('signal') == 'SELL'])} SELL signals")
        
        return state
        
    except Exception as e:
        # Handle errors
        processing_time = (datetime.now() - start_time).total_seconds()
        errors.append(str(e))
        
        result = AgentResult(
            agent_name=agent_name,
            status=AgentStatus.FAILED,
            success=False,
            timestamp=datetime.now().isoformat(),
            processing_time=processing_time,
            data={},
            errors=errors,
            warnings=warnings
        )
        
        # Add failed result to state
        state = add_agent_result(state, result)
        state = update_step(state, "technical_analysis_failed")
        
        print(f"❌ Technical Analysis Agent failed: {str(e)}")
        
        return state


async def perform_technical_analysis(
    technical_tool: TechnicalAnalysisTool,
    yfinance_tool: YFinanceTool,
    symbols: List[str],
    market_data: Dict[str, Any],
    state: PortfolioAnalysisState
) -> Dict[str, Any]:
    """Perform comprehensive technical analysis for all symbols"""
    results = {}
    
    # Limit concurrent requests
    semaphore = asyncio.Semaphore(5)
    
    async def analyze_symbol(symbol: str):
        async with semaphore:
            try:
                # Get historical data for technical analysis (90 days)
                end_date = datetime.now()
                start_date = end_date - timedelta(days=90)
                
                historical_data = await yfinance_tool.get_historical_data(
                    symbol, 
                    start_date.strftime("%Y-%m-%d"),
                    end_date.strftime("%Y-%m-%d")
                )
                
                if not historical_data.get("success") or not historical_data.get("data"):
                    return symbol, {
                        "symbol": symbol,
                        "success": False,
                        "error": "Failed to fetch historical data",
                        "timestamp": datetime.now().isoformat()
                    }
                
                # Extract price data
                price_data = historical_data["data"]
                if len(price_data) < 20:  # Need at least 20 days for indicators
                    return symbol, {
                        "symbol": symbol,
                        "success": False,
                        "error": "Insufficient historical data",
                        "timestamp": datetime.now().isoformat()
                    }
                
                # Calculate technical indicators
                indicators = await calculate_technical_indicators(technical_tool, price_data)
                
                # Analyze patterns and signals
                patterns = identify_chart_patterns(price_data)
                support_resistance = calculate_support_resistance(price_data)
                trend_analysis = analyze_trend(price_data, indicators)
                
                # Get current market data
                current_data = market_data.get(symbol, {})
                current_price = current_data.get("current_price", 0)
                
                return symbol, {
                    "symbol": symbol,
                    "success": True,
                    "current_price": current_price,
                    "indicators": indicators,
                    "patterns": patterns,
                    "support_resistance": support_resistance,
                    "trend_analysis": trend_analysis,
                    "data_points": len(price_data),
                    "analysis_period": f"{len(price_data)} days",
                    "timestamp": datetime.now().isoformat()
                }
                
            except Exception as e:
                return symbol, {
                    "symbol": symbol,
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }
    
    # Execute analysis for all symbols
    tasks = [analyze_symbol(symbol) for symbol in symbols]
    symbol_results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Collect results
    for result in symbol_results:
        if isinstance(result, Exception):
            continue
        
        symbol, data = result
        results[symbol] = data
    
    return results


async def calculate_technical_indicators(
    technical_tool: TechnicalAnalysisTool,
    price_data: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """Calculate comprehensive technical indicators"""
    try:
        # Extract price arrays
        closes = np.array([float(d.get("close", 0)) for d in price_data])
        highs = np.array([float(d.get("high", 0)) for d in price_data])
        lows = np.array([float(d.get("low", 0)) for d in price_data])
        volumes = np.array([float(d.get("volume", 0)) for d in price_data])
        
        if len(closes) < 20:
            raise ValueError("Insufficient data for technical indicators")
        
        # Calculate indicators using the technical tool
        indicators_data = {
            "close_prices": closes.tolist(),
            "high_prices": highs.tolist(),
            "low_prices": lows.tolist(),
            "volumes": volumes.tolist()
        }
        
        indicators = await technical_tool.calculate_all_indicators(indicators_data)
        
        if indicators.get("success"):
            return indicators.get("indicators", {})
        else:
            # Fallback: calculate basic indicators manually
            return calculate_basic_indicators(closes, highs, lows, volumes)
    
    except Exception as e:
        # Fallback: calculate basic indicators manually
        return calculate_basic_indicators(closes, highs, lows, volumes)


def calculate_basic_indicators(closes: np.ndarray, highs: np.ndarray, lows: np.ndarray, volumes: np.ndarray) -> Dict[str, Any]:
    """Calculate basic technical indicators as fallback"""
    try:
        current_price = closes[-1]
        
        # Simple Moving Averages
        sma_20 = np.mean(closes[-20:]) if len(closes) >= 20 else current_price
        sma_50 = np.mean(closes[-50:]) if len(closes) >= 50 else current_price
        
        # RSI (simplified)
        rsi = calculate_simple_rsi(closes, 14)
        
        # Bollinger Bands
        bb_upper, bb_lower = calculate_simple_bollinger_bands(closes, 20, 2)
        
        # Volume analysis
        avg_volume = np.mean(volumes[-20:]) if len(volumes) >= 20 else volumes[-1]
        current_volume = volumes[-1]
        volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1.0
        
        return {
            "sma_20": round(float(sma_20), 2),
            "sma_50": round(float(sma_50), 2),
            "rsi": round(float(rsi), 1),
            "bollinger_upper": round(float(bb_upper), 2),
            "bollinger_lower": round(float(bb_lower), 2),
            "volume_ratio": round(float(volume_ratio), 2),
            "current_vs_sma20": round(((current_price / sma_20) - 1) * 100, 1),
            "current_vs_sma50": round(((current_price / sma_50) - 1) * 100, 1)
        }
    
    except Exception:
        return {
            "sma_20": 0,
            "sma_50": 0,
            "rsi": 50,
            "bollinger_upper": 0,
            "bollinger_lower": 0,
            "volume_ratio": 1.0,
            "current_vs_sma20": 0,
            "current_vs_sma50": 0
        }


def calculate_simple_rsi(prices: np.ndarray, period: int = 14) -> float:
    """Calculate simplified RSI"""
    try:
        if len(prices) < period + 1:
            return 50.0
        
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return float(rsi)
    
    except Exception:
        return 50.0


def calculate_simple_bollinger_bands(prices: np.ndarray, period: int = 20, std_dev: float = 2) -> Tuple[float, float]:
    """Calculate simplified Bollinger Bands"""
    try:
        if len(prices) < period:
            return float(prices[-1]), float(prices[-1])
        
        sma = np.mean(prices[-period:])
        std = np.std(prices[-period:])
        
        upper = sma + (std_dev * std)
        lower = sma - (std_dev * std)
        
        return float(upper), float(lower)
    
    except Exception:
        return float(prices[-1]), float(prices[-1])


def identify_chart_patterns(price_data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Identify basic chart patterns"""
    try:
        closes = np.array([float(d.get("close", 0)) for d in price_data])
        highs = np.array([float(d.get("high", 0)) for d in price_data])
        lows = np.array([float(d.get("low", 0)) for d in price_data])
        
        patterns = {
            "trend_direction": "neutral",
            "breakout_potential": "low",
            "pattern_strength": "weak"
        }
        
        # Simple trend identification
        if len(closes) >= 10:
            recent_trend = np.polyfit(range(10), closes[-10:], 1)[0]
            if recent_trend > 0.01:
                patterns["trend_direction"] = "uptrend"
            elif recent_trend < -0.01:
                patterns["trend_direction"] = "downtrend"
        
        # Breakout analysis (simplified)
        if len(closes) >= 20:
            recent_high = np.max(highs[-20:])
            recent_low = np.min(lows[-20:])
            current_price = closes[-1]
            
            range_position = (current_price - recent_low) / (recent_high - recent_low) if recent_high != recent_low else 0.5
            
            if range_position > 0.8:
                patterns["breakout_potential"] = "high_upside"
            elif range_position < 0.2:
                patterns["breakout_potential"] = "high_downside"
        
        return patterns
    
    except Exception:
        return {
            "trend_direction": "neutral",
            "breakout_potential": "low",
            "pattern_strength": "weak"
        }


def calculate_support_resistance(price_data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Calculate support and resistance levels"""
    try:
        closes = np.array([float(d.get("close", 0)) for d in price_data])
        highs = np.array([float(d.get("high", 0)) for d in price_data])
        lows = np.array([float(d.get("low", 0)) for d in price_data])
        
        current_price = closes[-1]
        
        # Simple support/resistance calculation
        if len(price_data) >= 20:
            # Recent highs and lows
            recent_high = np.max(highs[-20:])
            recent_low = np.min(lows[-20:])
            
            # Support levels (recent lows)
            support_levels = sorted(set([
                round(float(recent_low), 2),
                round(float(np.percentile(lows[-20:], 25)), 2)
            ]))
            
            # Resistance levels (recent highs)
            resistance_levels = sorted(set([
                round(float(recent_high), 2),
                round(float(np.percentile(highs[-20:], 75)), 2)
            ]))
            
            return {
                "support_levels": support_levels[:2],  # Top 2 support levels
                "resistance_levels": resistance_levels[:2],  # Top 2 resistance levels
                "current_price": round(float(current_price), 2),
                "distance_to_support": round(((current_price / recent_low) - 1) * 100, 1),
                "distance_to_resistance": round(((recent_high / current_price) - 1) * 100, 1)
            }
        
        return {
            "support_levels": [round(float(current_price * 0.95), 2)],
            "resistance_levels": [round(float(current_price * 1.05), 2)],
            "current_price": round(float(current_price), 2),
            "distance_to_support": 5.0,
            "distance_to_resistance": 5.0
        }
    
    except Exception:
        return {
            "support_levels": [],
            "resistance_levels": [],
            "current_price": 0,
            "distance_to_support": 0,
            "distance_to_resistance": 0
        }


def analyze_trend(price_data: List[Dict[str, Any]], indicators: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze overall trend strength and direction"""
    try:
        closes = np.array([float(d.get("close", 0)) for d in price_data])
        current_price = closes[-1]
        
        # Moving average analysis
        sma_20 = indicators.get("sma_20", current_price)
        sma_50 = indicators.get("sma_50", current_price)
        
        # Trend strength based on price vs moving averages
        trend_strength = "weak"
        trend_direction = "neutral"
        
        price_vs_20 = indicators.get("current_vs_sma20", 0)
        price_vs_50 = indicators.get("current_vs_sma50", 0)
        
        # Determine trend direction
        if price_vs_20 > 2 and price_vs_50 > 2:
            trend_direction = "strong_uptrend"
            trend_strength = "strong"
        elif price_vs_20 > 0 and price_vs_50 > 0:
            trend_direction = "uptrend"
            trend_strength = "moderate"
        elif price_vs_20 < -2 and price_vs_50 < -2:
            trend_direction = "strong_downtrend"
            trend_strength = "strong"
        elif price_vs_20 < 0 and price_vs_50 < 0:
            trend_direction = "downtrend"
            trend_strength = "moderate"
        
        # RSI confirmation
        rsi = indicators.get("rsi", 50)
        if rsi > 70:
            trend_strength = "overbought"
        elif rsi < 30:
            trend_strength = "oversold"
        
        return {
            "direction": trend_direction,
            "strength": trend_strength,
            "rsi_level": rsi,
            "price_vs_sma20": price_vs_20,
            "price_vs_sma50": price_vs_50,
            "confirmation": "confirmed" if abs(price_vs_20) > 1 else "weak"
        }
    
    except Exception:
        return {
            "direction": "neutral",
            "strength": "weak",
            "rsi_level": 50,
            "price_vs_sma20": 0,
            "price_vs_sma50": 0,
            "confirmation": "weak"
        }


def generate_trading_signals(technical_results: Dict[str, Any], symbols: List[str]) -> Dict[str, Any]:
    """Generate trading signals based on technical analysis"""
    signals = {}
    
    for symbol in symbols:
        result = technical_results.get(symbol, {})
        
        if not result.get("success"):
            signals[symbol] = {
                "signal": "HOLD",
                "confidence": "low",
                "reason": "Insufficient technical data"
            }
            continue
        
        indicators = result.get("indicators", {})
        trend = result.get("trend_analysis", {})
        patterns = result.get("patterns", {})
        
        # Generate signal based on multiple factors
        signal, confidence, reasons = determine_trading_signal(indicators, trend, patterns)
        
        signals[symbol] = {
            "signal": signal,
            "confidence": confidence,
            "reason": "; ".join(reasons),
            "rsi": indicators.get("rsi", 50),
            "trend": trend.get("direction", "neutral"),
            "price_vs_sma20": indicators.get("current_vs_sma20", 0)
        }
    
    return signals


def determine_trading_signal(
    indicators: Dict[str, Any], 
    trend: Dict[str, Any], 
    patterns: Dict[str, Any]
) -> Tuple[str, str, List[str]]:
    """Determine trading signal with confidence and reasoning"""
    
    signal_score = 0
    confidence_factors = []
    reasons = []
    
    # RSI analysis
    rsi = indicators.get("rsi", 50)
    if rsi < 30:
        signal_score += 2
        reasons.append("Oversold RSI")
        confidence_factors.append("strong")
    elif rsi < 40:
        signal_score += 1
        reasons.append("Low RSI")
        confidence_factors.append("moderate")
    elif rsi > 70:
        signal_score -= 2
        reasons.append("Overbought RSI")
        confidence_factors.append("strong")
    elif rsi > 60:
        signal_score -= 1
        reasons.append("High RSI")
        confidence_factors.append("moderate")
    
    # Trend analysis
    trend_direction = trend.get("direction", "neutral")
    if "uptrend" in trend_direction:
        signal_score += 1 if "strong" in trend_direction else 0.5
        reasons.append("Uptrend confirmed")
        confidence_factors.append("moderate")
    elif "downtrend" in trend_direction:
        signal_score -= 1 if "strong" in trend_direction else -0.5
        reasons.append("Downtrend confirmed")
        confidence_factors.append("moderate")
    
    # Moving average position
    price_vs_20 = indicators.get("current_vs_sma20", 0)
    if price_vs_20 > 5:
        signal_score += 1
        reasons.append("Above 20-day MA")
    elif price_vs_20 < -5:
        signal_score -= 1
        reasons.append("Below 20-day MA")
    
    # Volume confirmation
    volume_ratio = indicators.get("volume_ratio", 1.0)
    if volume_ratio > 1.5:
        confidence_factors.append("strong")  # High volume adds confidence
    
    # Pattern analysis
    breakout = patterns.get("breakout_potential", "low")
    if breakout == "high_upside":
        signal_score += 1
        reasons.append("Breakout potential")
    elif breakout == "high_downside":
        signal_score -= 1
        reasons.append("Breakdown risk")
    
    # Determine final signal
    if signal_score >= 2:
        signal = "BUY"
    elif signal_score <= -2:
        signal = "SELL"
    else:
        signal = "HOLD"
    
    # Determine confidence
    strong_factors = confidence_factors.count("strong")
    moderate_factors = confidence_factors.count("moderate")
    
    if strong_factors >= 2:
        confidence = "high"
    elif strong_factors >= 1 or moderate_factors >= 3:
        confidence = "medium"
    else:
        confidence = "low"
    
    return signal, confidence, reasons


def analyze_portfolio_technical_health(
    technical_results: Dict[str, Any], 
    trading_signals: Dict[str, Any], 
    symbols: List[str]
) -> Dict[str, Any]:
    """Analyze overall technical health of portfolio"""
    
    successful_analysis = [s for s in symbols if technical_results.get(s, {}).get("success")]
    
    if not successful_analysis:
        return {
            "overall_health": "unknown",
            "trend_distribution": {},
            "signal_distribution": {},
            "risk_level": "high"
        }
    
    # Analyze trend distribution
    trends = [
        technical_results[s].get("trend_analysis", {}).get("direction", "neutral")
        for s in successful_analysis
    ]
    
    trend_counts = {}
    for trend in trends:
        trend_counts[trend] = trend_counts.get(trend, 0) + 1
    
    # Analyze signal distribution
    signals = [trading_signals.get(s, {}).get("signal", "HOLD") for s in successful_analysis]
    signal_counts = {
        "BUY": signals.count("BUY"),
        "SELL": signals.count("SELL"),
        "HOLD": signals.count("HOLD")
    }
    
    # Determine overall health
    uptrend_count = sum(1 for t in trends if "uptrend" in t)
    downtrend_count = sum(1 for t in trends if "downtrend" in t)
    
    if uptrend_count > len(successful_analysis) * 0.6:
        overall_health = "strong"
    elif downtrend_count > len(successful_analysis) * 0.6:
        overall_health = "weak"
    else:
        overall_health = "mixed"
    
    # Calculate risk level
    sell_signals = signal_counts["SELL"]
    if sell_signals > len(successful_analysis) * 0.4:
        risk_level = "high"
    elif sell_signals > len(successful_analysis) * 0.2:
        risk_level = "medium"
    else:
        risk_level = "low"
    
    return {
        "overall_health": overall_health,
        "trend_distribution": trend_counts,
        "signal_distribution": signal_counts,
        "risk_level": risk_level,
        "symbols_analyzed": len(successful_analysis),
        "uptrend_percentage": round((uptrend_count / len(successful_analysis)) * 100, 1),
        "downtrend_percentage": round((downtrend_count / len(successful_analysis)) * 100, 1)
    }


def identify_momentum_stocks(technical_results: Dict[str, Any], symbols: List[str]) -> Dict[str, Any]:
    """Identify momentum stocks in the portfolio"""
    
    momentum_stocks = {
        "strong_momentum": [],
        "weak_momentum": [],
        "neutral_momentum": []
    }
    
    for symbol in symbols:
        result = technical_results.get(symbol, {})
        
        if not result.get("success"):
            momentum_stocks["neutral_momentum"].append(symbol)
            continue
        
        indicators = result.get("indicators", {})
        trend = result.get("trend_analysis", {})
        
        # Calculate momentum score
        momentum_score = 0
        
        # RSI momentum
        rsi = indicators.get("rsi", 50)
        if 45 <= rsi <= 65:  # Healthy momentum range
            momentum_score += 1
        
        # Price vs moving averages
        price_vs_20 = indicators.get("current_vs_sma20", 0)
        price_vs_50 = indicators.get("current_vs_sma50", 0)
        
        if price_vs_20 > 0 and price_vs_50 > 0:
            momentum_score += 2  # Above both MAs
        elif price_vs_20 > 0:
            momentum_score += 1  # Above short-term MA
        
        # Volume confirmation
        volume_ratio = indicators.get("volume_ratio", 1.0)
        if volume_ratio > 1.2:
            momentum_score += 1
        
        # Trend strength
        trend_direction = trend.get("direction", "neutral")
        if "strong" in trend_direction and "uptrend" in trend_direction:
            momentum_score += 2
        elif "uptrend" in trend_direction:
            momentum_score += 1
        
        # Categorize momentum
        if momentum_score >= 4:
            momentum_stocks["strong_momentum"].append({
                "symbol": symbol,
                "score": momentum_score,
                "rsi": rsi,
                "trend": trend_direction
            })
        elif momentum_score <= 1:
            momentum_stocks["weak_momentum"].append({
                "symbol": symbol,
                "score": momentum_score,
                "rsi": rsi,
                "trend": trend_direction
            })
        else:
            momentum_stocks["neutral_momentum"].append(symbol)
    
    return momentum_stocks


def calculate_technical_risks(technical_results: Dict[str, Any], symbols: List[str]) -> Dict[str, Any]:
    """Calculate technical risk metrics for the portfolio"""
    
    risks = {
        "overbought_stocks": [],
        "oversold_stocks": [],
        "breakdown_risks": [],
        "overall_risk_level": "medium"
    }
    
    overbought_count = 0
    oversold_count = 0
    breakdown_risk_count = 0
    
    for symbol in symbols:
        result = technical_results.get(symbol, {})
        
        if not result.get("success"):
            continue
        
        indicators = result.get("indicators", {})
        support_resistance = result.get("support_resistance", {})
        
        # Check RSI levels
        rsi = indicators.get("rsi", 50)
        if rsi > 70:
            overbought_count += 1
            risks["overbought_stocks"].append({
                "symbol": symbol,
                "rsi": rsi
            })
        elif rsi < 30:
            oversold_count += 1
            risks["oversold_stocks"].append({
                "symbol": symbol,
                "rsi": rsi
            })
        
        # Check support levels
        distance_to_support = support_resistance.get("distance_to_support", 0)
        if distance_to_support < 3:  # Within 3% of support
            breakdown_risk_count += 1
            risks["breakdown_risks"].append({
                "symbol": symbol,
                "distance_to_support": distance_to_support
            })
    
    # Calculate overall risk level
    total_symbols = len([s for s in symbols if technical_results.get(s, {}).get("success")])
    if total_symbols > 0:
        risk_ratio = (overbought_count + breakdown_risk_count) / total_symbols
        
        if risk_ratio > 0.4:
            risks["overall_risk_level"] = "high"
        elif risk_ratio < 0.2:
            risks["overall_risk_level"] = "low"
        else:
            risks["overall_risk_level"] = "medium"
    
    risks["risk_summary"] = {
        "overbought_count": overbought_count,
        "oversold_count": oversold_count,
        "breakdown_risk_count": breakdown_risk_count,
        "total_analyzed": total_symbols
    }
    
    return risks


# Export the agent function
__all__ = ["technical_analysis_agent_node"]