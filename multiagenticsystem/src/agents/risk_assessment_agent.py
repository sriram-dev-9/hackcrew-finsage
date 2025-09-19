"""
Risk Assessment Agent
Analyzes portfolio risk metrics and provides risk management recommendations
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
from ..tools import YFinanceTool, FinnhubTool
from ..config import get_risk_model


async def risk_assessment_agent_node(state: PortfolioAnalysisState) -> PortfolioAnalysisState:
    """
    Risk Assessment Agent - analyzes portfolio risk and provides recommendations
    
    Responsibilities:
    1. Calculate portfolio volatility and risk metrics
    2. Analyze correlation between holdings
    3. Assess concentration risk and diversification
    4. Calculate Value at Risk (VaR) estimates
    5. Identify overexposure to sectors/themes
    6. Provide risk management recommendations
    """
    start_time = datetime.now()
    agent_name = "risk_assessment"
    errors = []
    warnings = []
    
    try:
        print(f"⚠️ Starting Risk Assessment Agent...")
        
        # Update workflow step
        state = update_step(state, "risk_assessment_processing")
        
        # Get portfolio data and previous analysis results
        portfolio_holdings = state.get("portfolio_holdings", [])
        market_data = state.get("market_data", {})
        technical_results = state.get("technical_analysis_results", {})
        news_sentiment = state.get("news_sentiment", {})
        
        if not portfolio_holdings:
            raise ValueError("No portfolio holdings found")
        
        symbols = [holding.symbol for holding in portfolio_holdings]
        print(f"   📊 Assessing risk for {len(symbols)} holdings")
        
        # Initialize tools
        yfinance_tool = YFinanceTool()
        finnhub_tool = FinnhubTool()
        
        try:
            # Calculate portfolio risk metrics
            risk_metrics = await calculate_portfolio_risk_metrics(
                yfinance_tool, portfolio_holdings, market_data, state
            )
            
            # Analyze correlation risk
            correlation_analysis = await analyze_correlation_risk(
                yfinance_tool, symbols, portfolio_holdings, state
            )
            
            # Assess concentration risk
            concentration_risk = assess_concentration_risk(
                portfolio_holdings, market_data
            )
            
            # Analyze sector/geographic exposure
            exposure_analysis = await analyze_exposure_risk(
                finnhub_tool, portfolio_holdings, market_data, state
            )
            
            # Calculate Value at Risk estimates
            var_analysis = calculate_var_estimates(
                portfolio_holdings, market_data, risk_metrics
            )
            
            # Assess sentiment-based risks
            sentiment_risks = assess_sentiment_risks(
                news_sentiment, technical_results, symbols
            )
            
            # Generate risk score and recommendations
            overall_risk_assessment = generate_overall_risk_assessment(
                risk_metrics, correlation_analysis, concentration_risk,
                exposure_analysis, var_analysis, sentiment_risks
            )
            
            # Prepare comprehensive risk assessment data
            agent_data = {
                "overall_risk_score": overall_risk_assessment["risk_score"],
                "risk_level": overall_risk_assessment["risk_level"],
                "portfolio_risk_metrics": risk_metrics,
                "correlation_analysis": correlation_analysis,
                "concentration_risk": concentration_risk,
                "exposure_analysis": exposure_analysis,
                "var_analysis": var_analysis,
                "sentiment_risks": sentiment_risks,
                "risk_recommendations": overall_risk_assessment["recommendations"],
                "risk_warnings": overall_risk_assessment["warnings"],
                "analysis_timestamp": datetime.now().isoformat(),
                "analysis_confidence": overall_risk_assessment["confidence"]
            }
            
            # Update API call counters
            state = increment_api_calls(state, "yfinance", len(symbols) + 1)  # Individual + portfolio
            state = increment_api_calls(state, "finnhub", len(symbols))
            
        finally:
            # Clean up tools
            await yfinance_tool.close()
            await finnhub_tool.close()
        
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
        state["risk_assessment_results"] = agent_data
        state["portfolio_risk_score"] = overall_risk_assessment["risk_score"]
        
        # Update workflow step
        state = update_step(state, "risk_assessment_complete")
        
        print(f"✅ Risk Assessment Agent completed successfully")
        print(f"   📊 Portfolio Risk Score: {overall_risk_assessment['risk_score']}/100")
        print(f"   ⚠️ Risk Level: {overall_risk_assessment['risk_level'].upper()}")
        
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
        state = update_step(state, "risk_assessment_failed")
        
        print(f"❌ Risk Assessment Agent failed: {str(e)}")
        
        return state


async def calculate_portfolio_risk_metrics(
    yfinance_tool: YFinanceTool,
    portfolio_holdings: List[Any],
    market_data: Dict[str, Any],
    state: PortfolioAnalysisState
) -> Dict[str, Any]:
    """Calculate comprehensive portfolio risk metrics"""
    try:
        # Get historical data for portfolio holdings (1 year)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=365)
        
        # Calculate portfolio weights
        total_value = 0
        for holding in portfolio_holdings:
            current_price = market_data.get(holding.symbol, {}).get("current_price")
            if current_price is not None and current_price > 0:
                total_value += holding.quantity * current_price
        
        if total_value == 0:
            raise ValueError("Portfolio has no market value")
        
        weights = {}
        returns_data = {}
        
        # Get returns data for each holding
        for holding in portfolio_holdings:
            symbol = holding.symbol
            current_price = market_data.get(symbol, {}).get("current_price")
            
            # Check if current_price is valid (not None and > 0)
            if current_price is not None and current_price > 0:
                market_value = holding.quantity * current_price
                weights[symbol] = market_value / total_value
                
                # Get historical data
                historical_data = await yfinance_tool.get_historical_data(
                    symbol,
                    start_date.strftime("%Y-%m-%d"),
                    end_date.strftime("%Y-%m-%d")
                )
                
                if historical_data.get("success") and historical_data.get("data"):
                    prices = [float(d.get("close", 0)) for d in historical_data["data"]]
                    if len(prices) > 1:
                        # Calculate daily returns
                        daily_returns = []
                        for i in range(1, len(prices)):
                            if prices[i-1] > 0:
                                daily_return = (prices[i] - prices[i-1]) / prices[i-1]
                                daily_returns.append(daily_return)
                        
                        returns_data[symbol] = daily_returns
        
        # Calculate portfolio metrics
        if not returns_data:
            raise ValueError("No historical data available for risk calculation")
        
        # Calculate individual stock volatilities
        volatilities = {}
        for symbol, returns in returns_data.items():
            if len(returns) > 0:
                volatilities[symbol] = np.std(returns) * np.sqrt(252)  # Annualized
        
        # Calculate portfolio returns
        min_length = min(len(returns) for returns in returns_data.values())
        portfolio_returns = []
        
        for i in range(min_length):
            portfolio_return = sum(
                weights.get(symbol, 0) * returns[i]
                for symbol, returns in returns_data.items()
            )
            portfolio_returns.append(portfolio_return)
        
        # Portfolio risk metrics
        portfolio_volatility = np.std(portfolio_returns) * np.sqrt(252) if portfolio_returns else 0
        portfolio_return = np.mean(portfolio_returns) * 252 if portfolio_returns else 0
        
        # Sharpe ratio (assuming 2% risk-free rate)
        risk_free_rate = 0.02
        sharpe_ratio = (portfolio_return - risk_free_rate) / portfolio_volatility if portfolio_volatility > 0 else 0
        
        # Maximum drawdown
        max_drawdown = calculate_max_drawdown(portfolio_returns) if portfolio_returns else 0
        
        # Beta calculation (vs S&P 500 - simplified)
        beta = estimate_portfolio_beta(portfolio_returns) if portfolio_returns else 1.0
        
        return {
            "portfolio_volatility": round(float(portfolio_volatility) * 100, 2),  # As percentage
            "annualized_return": round(float(portfolio_return) * 100, 2),  # As percentage
            "sharpe_ratio": round(float(sharpe_ratio), 2),
            "max_drawdown": round(float(max_drawdown) * 100, 2),  # As percentage
            "portfolio_beta": round(float(beta), 2),
            "individual_volatilities": {
                symbol: round(vol * 100, 2) for symbol, vol in volatilities.items()
            },
            "portfolio_weights": {
                symbol: round(weight * 100, 2) for symbol, weight in weights.items()
            },
            "data_period_days": min_length,
            "calculation_date": datetime.now().isoformat()
        }
    
    except Exception as e:
        return {
            "error": str(e),
            "portfolio_volatility": 0,
            "annualized_return": 0,
            "sharpe_ratio": 0,
            "max_drawdown": 0,
            "portfolio_beta": 1.0,
            "individual_volatilities": {},
            "portfolio_weights": {}
        }


def calculate_max_drawdown(returns: List[float]) -> float:
    """Calculate maximum drawdown from returns series"""
    try:
        if not returns:
            return 0.0
        
        cumulative = [1.0]
        for ret in returns:
            cumulative.append(cumulative[-1] * (1 + ret))
        
        max_drawdown = 0.0
        peak = cumulative[0]
        
        for value in cumulative:
            if value > peak:
                peak = value
            
            drawdown = (peak - value) / peak
            if drawdown > max_drawdown:
                max_drawdown = drawdown
        
        return float(max_drawdown)
    
    except Exception:
        return 0.0


def estimate_portfolio_beta(portfolio_returns: List[float]) -> float:
    """Estimate portfolio beta (simplified - assumes correlation with market)"""
    try:
        if not portfolio_returns or len(portfolio_returns) < 20:
            return 1.0
        
        # Simplified beta estimation based on volatility
        portfolio_vol = np.std(portfolio_returns)
        market_vol = 0.16 / np.sqrt(252)  # Assume market daily vol ~1%
        
        # Rough beta estimate
        beta = portfolio_vol / market_vol if market_vol > 0 else 1.0
        
        # Cap beta between 0.1 and 3.0 for reasonableness
        return max(0.1, min(3.0, float(beta)))
    
    except Exception:
        return 1.0


async def analyze_correlation_risk(
    yfinance_tool: YFinanceTool,
    symbols: List[str],
    portfolio_holdings: List[Any],
    state: PortfolioAnalysisState
) -> Dict[str, Any]:
    """Analyze correlation risk between portfolio holdings"""
    try:
        if len(symbols) < 2:
            return {
                "correlation_risk": "low",
                "avg_correlation": 0.0,
                "high_correlation_pairs": [],
                "diversification_score": 100
            }
        
        # Get returns data for correlation calculation (6 months)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=180)
        
        returns_data = {}
        
        # Limit to avoid too many API calls
        analysis_symbols = symbols[:10] if len(symbols) > 10 else symbols
        
        for symbol in analysis_symbols:
            historical_data = await yfinance_tool.get_historical_data(
                symbol,
                start_date.strftime("%Y-%m-%d"),
                end_date.strftime("%Y-%m-%d")
            )
            
            if historical_data.get("success") and historical_data.get("data"):
                prices = [float(d.get("close", 0)) for d in historical_data["data"]]
                if len(prices) > 1:
                    # Calculate returns
                    returns = []
                    for i in range(1, len(prices)):
                        if prices[i-1] > 0:
                            returns.append((prices[i] - prices[i-1]) / prices[i-1])
                    returns_data[symbol] = returns
        
        if len(returns_data) < 2:
            return {
                "correlation_risk": "unknown",
                "avg_correlation": 0.0,
                "high_correlation_pairs": [],
                "diversification_score": 50
            }
        
        # Calculate correlation matrix
        correlations = {}
        high_correlation_pairs = []
        all_correlations = []
        
        symbols_with_data = list(returns_data.keys())
        min_length = min(len(returns) for returns in returns_data.values())
        
        for i, symbol1 in enumerate(symbols_with_data):
            for j, symbol2 in enumerate(symbols_with_data):
                if i < j:  # Avoid duplicates
                    returns1 = returns_data[symbol1][:min_length]
                    returns2 = returns_data[symbol2][:min_length]
                    
                    if len(returns1) > 10 and len(returns2) > 10:
                        correlation = np.corrcoef(returns1, returns2)[0, 1]
                        
                        if not np.isnan(correlation):
                            correlations[f"{symbol1}_{symbol2}"] = float(correlation)
                            all_correlations.append(abs(correlation))
                            
                            # Flag high correlations
                            if abs(correlation) > 0.7:
                                high_correlation_pairs.append({
                                    "symbol1": symbol1,
                                    "symbol2": symbol2,
                                    "correlation": round(float(correlation), 3)
                                })
        
        # Calculate metrics
        avg_correlation = np.mean(all_correlations) if all_correlations else 0.0
        
        # Diversification score (100 = perfectly diversified, 0 = perfectly correlated)
        diversification_score = max(0, 100 - (avg_correlation * 100))
        
        # Risk level
        if avg_correlation > 0.8:
            correlation_risk = "very_high"
        elif avg_correlation > 0.6:
            correlation_risk = "high"
        elif avg_correlation > 0.4:
            correlation_risk = "medium"
        else:
            correlation_risk = "low"
        
        return {
            "correlation_risk": correlation_risk,
            "avg_correlation": round(float(avg_correlation), 3),
            "high_correlation_pairs": high_correlation_pairs[:5],  # Top 5
            "diversification_score": round(float(diversification_score), 1),
            "symbols_analyzed": len(symbols_with_data),
            "correlation_matrix": correlations
        }
    
    except Exception as e:
        return {
            "correlation_risk": "unknown",
            "avg_correlation": 0.0,
            "high_correlation_pairs": [],
            "diversification_score": 50,
            "error": str(e)
        }


def assess_concentration_risk(
    portfolio_holdings: List[Any],
    market_data: Dict[str, Any]
) -> Dict[str, Any]:
    """Assess concentration risk in the portfolio"""
    try:
        # Calculate position sizes
        total_value = 0
        for holding in portfolio_holdings:
            current_price = market_data.get(holding.symbol, {}).get("current_price")
            if current_price is not None and current_price > 0:
                total_value += holding.quantity * current_price
        
        if total_value == 0:
            return {
                "concentration_risk": "high",
                "largest_position_pct": 0,
                "top_5_concentration": 0,
                "risk_level": "high"
            }
        
        # Calculate position percentages
        positions = []
        for holding in portfolio_holdings:
            current_price = market_data.get(holding.symbol, {}).get("current_price")
            current_price = current_price if current_price is not None else 0
            market_value = holding.quantity * current_price
            percentage = (market_value / total_value) * 100 if total_value > 0 else 0
            
            positions.append({
                "symbol": holding.symbol,
                "percentage": percentage,
                "market_value": market_value
            })
        
        # Sort by percentage
        positions.sort(key=lambda x: x["percentage"], reverse=True)
        
        # Calculate concentration metrics
        largest_position_pct = positions[0]["percentage"] if positions else 0
        top_5_concentration = sum(pos["percentage"] for pos in positions[:5])
        
        # Assess concentration risk
        if largest_position_pct > 25:
            concentration_risk = "very_high"
        elif largest_position_pct > 15:
            concentration_risk = "high"
        elif largest_position_pct > 10:
            concentration_risk = "medium"
        else:
            concentration_risk = "low"
        
        # Alternative risk assessment based on top 5
        if top_5_concentration > 80:
            risk_level = "high"
        elif top_5_concentration > 60:
            risk_level = "medium"
        else:
            risk_level = "low"
        
        return {
            "concentration_risk": concentration_risk,
            "largest_position_pct": round(largest_position_pct, 1),
            "top_5_concentration": round(top_5_concentration, 1),
            "risk_level": risk_level,
            "position_distribution": positions[:10],  # Top 10 positions
            "number_of_holdings": len(positions),
            "herfindahl_index": calculate_herfindahl_index(positions)
        }
    
    except Exception as e:
        return {
            "concentration_risk": "unknown",
            "largest_position_pct": 0,
            "top_5_concentration": 0,
            "risk_level": "unknown",
            "error": str(e)
        }


def calculate_herfindahl_index(positions: List[Dict[str, Any]]) -> float:
    """Calculate Herfindahl-Hirschman Index for concentration"""
    try:
        # Convert percentages to decimals and square them
        squared_shares = [(pos["percentage"] / 100) ** 2 for pos in positions]
        hhi = sum(squared_shares)
        
        # Scale to 0-100 (100 = most concentrated)
        return round(float(hhi * 100), 1)
    
    except Exception:
        return 50.0


async def analyze_exposure_risk(
    finnhub_tool: FinnhubTool,
    portfolio_holdings: List[Any],
    market_data: Dict[str, Any],
    state: PortfolioAnalysisState
) -> Dict[str, Any]:
    """Analyze sector and geographic exposure risk"""
    try:
        sector_exposure = {}
        total_value = 0
        for holding in portfolio_holdings:
            current_price = market_data.get(holding.symbol, {}).get("current_price")
            if current_price is not None and current_price > 0:
                total_value += holding.quantity * current_price
        
        if total_value == 0:
            return {
                "sector_risk": "high",
                "sector_exposure": {},
                "max_sector_exposure": 0
            }
        
        # Get sector information for each holding
        for holding in portfolio_holdings:
            current_price = market_data.get(holding.symbol, {}).get("current_price")
            current_price = current_price if current_price is not None else 0
            market_value = holding.quantity * current_price
            weight = (market_value / total_value) * 100 if total_value > 0 else 0
            
            # Try to get sector from market data first
            symbol_data = market_data.get(holding.symbol, {})
            sector = symbol_data.get("sector", "Unknown")
            
            if sector == "Unknown":
                # Fallback: try to get from Finnhub
                try:
                    company_info = await finnhub_tool.get_company_profile(holding.symbol)
                    if company_info.get("success") and company_info.get("profile"):
                        sector = company_info["profile"].get("finnhubIndustry", "Unknown")
                except Exception:
                    sector = "Unknown"
            
            if sector in sector_exposure:
                sector_exposure[sector] += weight
            else:
                sector_exposure[sector] = weight
        
        # Analyze sector concentration
        max_sector_exposure = max(sector_exposure.values()) if sector_exposure else 0
        
        # Assess sector risk
        if max_sector_exposure > 40:
            sector_risk = "very_high"
        elif max_sector_exposure > 30:
            sector_risk = "high"
        elif max_sector_exposure > 20:
            sector_risk = "medium"
        else:
            sector_risk = "low"
        
        # Sort sectors by exposure
        sorted_sectors = sorted(
            sector_exposure.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        return {
            "sector_risk": sector_risk,
            "sector_exposure": {
                sector: round(exposure, 1)
                for sector, exposure in sorted_sectors[:10]  # Top 10 sectors
            },
            "max_sector_exposure": round(max_sector_exposure, 1),
            "number_of_sectors": len(sector_exposure),
            "sector_hhi": calculate_sector_hhi(sector_exposure)
        }
    
    except Exception as e:
        return {
            "sector_risk": "unknown",
            "sector_exposure": {},
            "max_sector_exposure": 0,
            "error": str(e)
        }


def calculate_sector_hhi(sector_exposure: Dict[str, float]) -> float:
    """Calculate Herfindahl index for sector concentration"""
    try:
        # Convert percentages to decimals and square them
        squared_shares = [(exposure / 100) ** 2 for exposure in sector_exposure.values()]
        hhi = sum(squared_shares)
        
        # Scale to 0-100
        return round(float(hhi * 100), 1)
    
    except Exception:
        return 50.0


def calculate_var_estimates(
    portfolio_holdings: List[Any],
    market_data: Dict[str, Any],
    risk_metrics: Dict[str, Any]
) -> Dict[str, Any]:
    """Calculate Value at Risk estimates"""
    try:
        total_value = 0
        for holding in portfolio_holdings:
            current_price = market_data.get(holding.symbol, {}).get("current_price")
            if current_price is not None and current_price > 0:
                total_value += holding.quantity * current_price
        
        if total_value == 0:
            return {
                "var_1_day_95": 0,
                "var_1_day_99": 0,
                "var_30_day_95": 0,
                "total_portfolio_value": 0
            }
        
        # Get portfolio volatility (daily)
        annual_volatility = risk_metrics.get("portfolio_volatility", 20) / 100  # Convert to decimal
        daily_volatility = annual_volatility / np.sqrt(252)
        
        # VaR calculations (assuming normal distribution)
        # 95% confidence level (1.65 standard deviations)
        var_1_day_95 = total_value * daily_volatility * 1.65
        
        # 99% confidence level (2.33 standard deviations)
        var_1_day_99 = total_value * daily_volatility * 2.33
        
        # 30-day VaR (scale by sqrt of time)
        var_30_day_95 = var_1_day_95 * np.sqrt(30)
        
        return {
            "var_1_day_95": round(float(var_1_day_95), 2),
            "var_1_day_99": round(float(var_1_day_99), 2),
            "var_30_day_95": round(float(var_30_day_95), 2),
            "total_portfolio_value": round(float(total_value), 2),
            "confidence_level": "Normal distribution assumption",
            "daily_volatility_pct": round(daily_volatility * 100, 2)
        }
    
    except Exception as e:
        return {
            "var_1_day_95": 0,
            "var_1_day_99": 0,
            "var_30_day_95": 0,
            "total_portfolio_value": 0,
            "error": str(e)
        }


def assess_sentiment_risks(
    news_sentiment: Dict[str, Any],
    technical_results: Dict[str, Any],
    symbols: List[str]
) -> Dict[str, Any]:
    """Assess risks based on sentiment and technical analysis"""
    try:
        sentiment_risks = {
            "negative_sentiment_count": 0,
            "overbought_count": 0,
            "high_risk_symbols": [],
            "sentiment_risk_level": "low"
        }
        
        negative_sentiment_symbols = []
        overbought_symbols = []
        
        for symbol in symbols:
            # Check sentiment
            sentiment_data = news_sentiment.get("individual_sentiment", {}).get(symbol, {})
            if sentiment_data.get("success"):
                sentiment_score = sentiment_data.get("ai_sentiment_score", 5.0)
                if sentiment_score < 4.0:  # Negative sentiment
                    sentiment_risks["negative_sentiment_count"] += 1
                    negative_sentiment_symbols.append(symbol)
            
            # Check technical overbought conditions
            tech_data = technical_results.get("individual_analysis", {}).get(symbol, {})
            if tech_data.get("success"):
                indicators = tech_data.get("indicators", {})
                rsi = indicators.get("rsi", 50)
                if rsi > 70:  # Overbought
                    sentiment_risks["overbought_count"] += 1
                    overbought_symbols.append(symbol)
        
        # Identify high-risk symbols (both negative sentiment and overbought)
        high_risk_symbols = list(set(negative_sentiment_symbols) & set(overbought_symbols))
        sentiment_risks["high_risk_symbols"] = high_risk_symbols
        
        # Overall sentiment risk level
        total_symbols = len(symbols)
        if total_symbols > 0:
            risk_ratio = (sentiment_risks["negative_sentiment_count"] + 
                         sentiment_risks["overbought_count"]) / (total_symbols * 2)
            
            if risk_ratio > 0.4:
                sentiment_risks["sentiment_risk_level"] = "high"
            elif risk_ratio > 0.2:
                sentiment_risks["sentiment_risk_level"] = "medium"
            else:
                sentiment_risks["sentiment_risk_level"] = "low"
        
        return sentiment_risks
    
    except Exception as e:
        return {
            "negative_sentiment_count": 0,
            "overbought_count": 0,
            "high_risk_symbols": [],
            "sentiment_risk_level": "unknown",
            "error": str(e)
        }


def generate_overall_risk_assessment(
    risk_metrics: Dict[str, Any],
    correlation_analysis: Dict[str, Any],
    concentration_risk: Dict[str, Any],
    exposure_analysis: Dict[str, Any],
    var_analysis: Dict[str, Any],
    sentiment_risks: Dict[str, Any]
) -> Dict[str, Any]:
    """Generate overall risk assessment and recommendations"""
    
    # Calculate overall risk score (0-100, higher = more risky)
    risk_score = 0
    risk_factors = []
    warnings = []
    recommendations = []
    
    # Portfolio volatility risk (0-30 points)
    volatility = risk_metrics.get("portfolio_volatility", 20)
    if volatility > 30:
        risk_score += 25
        risk_factors.append("High volatility")
        warnings.append("Portfolio volatility exceeds 30%")
        recommendations.append("Consider reducing position sizes in volatile stocks")
    elif volatility > 20:
        risk_score += 15
        risk_factors.append("Moderate volatility")
    else:
        risk_score += 5
    
    # Concentration risk (0-25 points)
    concentration = concentration_risk.get("concentration_risk", "medium")
    if concentration == "very_high":
        risk_score += 25
        risk_factors.append("Very high concentration")
        warnings.append("Portfolio is highly concentrated in few positions")
        recommendations.append("Diversify holdings to reduce concentration risk")
    elif concentration == "high":
        risk_score += 20
        risk_factors.append("High concentration")
        recommendations.append("Consider reducing largest positions")
    elif concentration == "medium":
        risk_score += 10
    else:
        risk_score += 3
    
    # Correlation risk (0-20 points)
    correlation = correlation_analysis.get("correlation_risk", "medium")
    if correlation == "very_high":
        risk_score += 20
        risk_factors.append("Very high correlation")
        warnings.append("Holdings are highly correlated")
        recommendations.append("Add uncorrelated assets to improve diversification")
    elif correlation == "high":
        risk_score += 15
        risk_factors.append("High correlation")
    elif correlation == "medium":
        risk_score += 8
    else:
        risk_score += 3
    
    # Sector exposure risk (0-15 points)
    sector_risk = exposure_analysis.get("sector_risk", "medium")
    if sector_risk == "very_high":
        risk_score += 15
        risk_factors.append("Sector concentration")
        warnings.append("High exposure to single sector")
        recommendations.append("Diversify across different sectors")
    elif sector_risk == "high":
        risk_score += 12
        risk_factors.append("Moderate sector concentration")
    elif sector_risk == "medium":
        risk_score += 6
    else:
        risk_score += 2
    
    # Sentiment risk (0-10 points)
    sentiment_risk = sentiment_risks.get("sentiment_risk_level", "low")
    if sentiment_risk == "high":
        risk_score += 10
        risk_factors.append("Negative sentiment")
        warnings.append("Multiple holdings have negative sentiment")
        recommendations.append("Monitor news and consider reducing exposure to negative sentiment stocks")
    elif sentiment_risk == "medium":
        risk_score += 6
    else:
        risk_score += 2
    
    # Determine overall risk level
    if risk_score >= 80:
        risk_level = "very_high"
    elif risk_score >= 60:
        risk_level = "high"
    elif risk_score >= 40:
        risk_level = "medium"
    elif risk_score >= 20:
        risk_level = "low"
    else:
        risk_level = "very_low"
    
    # Add general recommendations
    if not recommendations:
        recommendations.append("Portfolio risk appears well-managed")
    
    recommendations.append("Regularly review and rebalance portfolio")
    recommendations.append("Monitor market conditions and adjust positions as needed")
    
    # Confidence assessment
    confidence = "high"
    if risk_metrics.get("error") or correlation_analysis.get("error"):
        confidence = "medium"
    if exposure_analysis.get("error") or var_analysis.get("error"):
        confidence = "low"
    
    return {
        "risk_score": min(100, max(0, risk_score)),  # Cap between 0-100
        "risk_level": risk_level,
        "risk_factors": risk_factors,
        "warnings": warnings,
        "recommendations": recommendations[:5],  # Top 5 recommendations
        "confidence": confidence
    }


# Export the agent function
__all__ = ["risk_assessment_agent_node"]