"""
Recommendation Engine Agent
Synthesizes all analysis to provide actionable buy/sell/hold recommendations
"""
import asyncio
from typing import Dict, Any, List, Tuple
from datetime import datetime, timedelta
import json

from ..workflows.state import (
    PortfolioAnalysisState,
    AgentResult,
    AgentStatus,
    add_agent_result,
    update_step
)
from ..config import get_recommendation_model


async def recommendation_engine_agent_node(state: PortfolioAnalysisState) -> PortfolioAnalysisState:
    """
    Recommendation Engine Agent - synthesizes all analysis for final recommendations
    
    Responsibilities:
    1. Synthesize market data, technical analysis, sentiment, and risk assessment
    2. Generate buy/sell/hold recommendations for each position
    3. Suggest portfolio rebalancing actions
    4. Provide clear reasoning for each recommendation
    5. Rank recommendations by priority and confidence
    6. Generate plain English summary for beginners
    """
    start_time = datetime.now()
    agent_name = "recommendation_engine"
    errors = []
    warnings = []
    
    try:
        print(f"🎯 Starting Recommendation Engine Agent...")
        
        # Update workflow step
        state = update_step(state, "recommendation_processing")
        
        # Gather all analysis results
        portfolio_holdings = state.get("portfolio_holdings", [])
        market_data = state.get("market_data", {})
        news_sentiment = state.get("news_sentiment", {})
        technical_results = state.get("technical_analysis_results", {})
        risk_assessment = state.get("risk_assessment_results", {})
        trading_signals = state.get("trading_signals", {})
        
        if not portfolio_holdings:
            raise ValueError("No portfolio holdings found")
        
        symbols = [holding.symbol for holding in portfolio_holdings]
        print(f"   🔍 Generating recommendations for {len(symbols)} holdings")
        
        # Generate individual stock recommendations
        individual_recommendations = generate_individual_recommendations(
            portfolio_holdings, market_data, news_sentiment, 
            technical_results, risk_assessment, trading_signals
        )
        
        # Generate portfolio-level recommendations
        portfolio_recommendations = generate_portfolio_recommendations(
            portfolio_holdings, market_data, risk_assessment, individual_recommendations
        )
        
        # Prioritize recommendations by urgency and impact
        prioritized_actions = prioritize_recommendations(
            individual_recommendations, portfolio_recommendations, risk_assessment
        )
        
        # Generate beginner-friendly explanations
        beginner_summary = generate_beginner_summary(
            individual_recommendations, portfolio_recommendations, prioritized_actions
        )
        
        # Calculate recommendation confidence and consensus
        recommendation_metrics = calculate_recommendation_metrics(
            individual_recommendations, portfolio_recommendations
        )
        
        # Prepare comprehensive recommendation data
        agent_data = {
            "individual_recommendations": individual_recommendations,
            "portfolio_recommendations": portfolio_recommendations,
            "prioritized_actions": prioritized_actions,
            "beginner_summary": beginner_summary,
            "recommendation_metrics": recommendation_metrics,
            "analysis_timestamp": datetime.now().isoformat(),
            "overall_portfolio_advice": determine_overall_portfolio_advice(
                individual_recommendations, portfolio_recommendations, risk_assessment
            ),
            "next_review_date": calculate_next_review_date(
                individual_recommendations, portfolio_recommendations
            )
        }
        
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
        state["recommendations"] = agent_data
        state["final_advice"] = agent_data["overall_portfolio_advice"]
        
        # Update workflow step
        state = update_step(state, "recommendation_complete")
        
        print(f"✅ Recommendation Engine Agent completed successfully")
        print(f"   📊 Generated {len(individual_recommendations)} individual recommendations")
        print(f"   🎯 Priority actions: {len(prioritized_actions.get('high_priority', []))}")
        print(f"   📈 Overall advice: {agent_data['overall_portfolio_advice']['action'].upper()}")
        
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
        state = update_step(state, "recommendation_failed")
        
        print(f"❌ Recommendation Engine Agent failed: {str(e)}")
        
        return state


def generate_individual_recommendations(
    portfolio_holdings: List[Any],
    market_data: Dict[str, Any],
    news_sentiment: Dict[str, Any],
    technical_results: Dict[str, Any],
    risk_assessment: Dict[str, Any],
    trading_signals: Dict[str, Any]
) -> Dict[str, Dict[str, Any]]:
    """Generate recommendations for individual stock positions"""
    
    recommendations = {}
    
    for holding in portfolio_holdings:
        symbol = holding.symbol
        
        # Gather data for this symbol
        symbol_market_data = market_data.get(symbol, {})
        symbol_sentiment = news_sentiment.get("individual_sentiment", {}).get(symbol, {})
        symbol_technical = technical_results.get("individual_analysis", {}).get(symbol, {})
        symbol_signal = trading_signals.get(symbol, {})
        
        # Calculate current position value
        current_price = symbol_market_data.get("current_price")
        current_price = current_price if current_price is not None else 0
        position_value = holding.quantity * current_price
        
        # Determine recommendation
        recommendation = analyze_symbol_recommendation(
            symbol, holding, symbol_market_data, symbol_sentiment,
            symbol_technical, symbol_signal, position_value
        )
        
        recommendations[symbol] = recommendation
    
    return recommendations


def analyze_symbol_recommendation(
    symbol: str,
    holding: Any,
    market_data: Dict[str, Any],
    sentiment_data: Dict[str, Any],
    technical_data: Dict[str, Any],
    trading_signal: Dict[str, Any],
    position_value: float
) -> Dict[str, Any]:
    """Analyze and generate recommendation for a single symbol"""
    
    # Initialize scoring system
    scores = {
        "technical": 0,    # -3 to +3
        "sentiment": 0,    # -3 to +3
        "fundamental": 0,  # -3 to +3
        "risk": 0          # -3 to +3
    }
    
    factors = []
    risks = []
    
    # Technical Analysis Score
    if technical_data.get("success"):
        tech_signal = trading_signal.get("signal", "HOLD")
        tech_confidence = trading_signal.get("confidence", "low")
        
        if tech_signal == "BUY":
            scores["technical"] = 3 if tech_confidence == "high" else 2 if tech_confidence == "medium" else 1
            factors.append(f"Technical analysis suggests BUY ({tech_confidence} confidence)")
        elif tech_signal == "SELL":
            scores["technical"] = -3 if tech_confidence == "high" else -2 if tech_confidence == "medium" else -1
            factors.append(f"Technical analysis suggests SELL ({tech_confidence} confidence)")
            risks.append("Technical indicators showing weakness")
        else:
            factors.append("Technical analysis is neutral")
        
        # RSI considerations
        rsi = technical_data.get("indicators", {}).get("rsi", 50)
        if rsi > 75:
            scores["technical"] -= 1
            risks.append("Stock appears overbought (RSI > 75)")
        elif rsi < 25:
            scores["technical"] += 1
            factors.append("Stock appears oversold (RSI < 25)")
    
    # Sentiment Analysis Score
    if sentiment_data.get("success"):
        sentiment_score = sentiment_data.get("ai_sentiment_score", 5.0)
        
        if sentiment_score >= 7:
            scores["sentiment"] = 2
            factors.append("Positive news sentiment")
        elif sentiment_score >= 6:
            scores["sentiment"] = 1
            factors.append("Slightly positive sentiment")
        elif sentiment_score <= 3:
            scores["sentiment"] = -2
            factors.append("Negative news sentiment")
            risks.append("Negative media coverage")
        elif sentiment_score <= 4:
            scores["sentiment"] = -1
            factors.append("Slightly negative sentiment")
    
    # Fundamental Analysis Score (based on market data)
    if market_data.get("pe_ratio"):
        pe_ratio = market_data["pe_ratio"]
        if pe_ratio < 15:
            scores["fundamental"] += 1
            factors.append("Low P/E ratio suggests value")
        elif pe_ratio > 30:
            scores["fundamental"] -= 1
            risks.append("High P/E ratio")
    
    # Market cap and liquidity considerations
    market_cap = market_data.get("market_cap", 0)
    if market_cap < 2e9:  # Small cap
        risks.append("Small cap stock - higher volatility")
        scores["risk"] -= 1
    
    # Volume analysis
    volume_ratio = technical_data.get("indicators", {}).get("volume_ratio", 1.0)
    if volume_ratio > 2:
        factors.append("High trading volume")
    elif volume_ratio < 0.5:
        risks.append("Low trading volume")
    
    # Position size considerations
    # This would need portfolio total value, so simplified for now
    if position_value > 10000:  # Large position
        risks.append("Large position size")
    
    # Calculate total score
    total_score = sum(scores.values())
    
    # Determine recommendation
    if total_score >= 3:
        action = "BUY"
        action_strength = "strong" if total_score >= 5 else "moderate"
    elif total_score <= -3:
        action = "SELL"
        action_strength = "strong" if total_score <= -5 else "moderate"
    else:
        action = "HOLD"
        action_strength = "neutral"
    
    # Calculate confidence
    confidence_score = sum(abs(score) for score in scores.values())
    if confidence_score >= 6:
        confidence = "high"
    elif confidence_score >= 3:
        confidence = "medium"
    else:
        confidence = "low"
    
    # Generate specific recommendation text
    if action == "BUY":
        if action_strength == "strong":
            recommendation_text = f"Strong buy recommendation for {symbol}. Consider increasing position."
        else:
            recommendation_text = f"Moderate buy opportunity for {symbol}. Small position increase may be warranted."
    elif action == "SELL":
        if action_strength == "strong":
            recommendation_text = f"Strong sell signal for {symbol}. Consider reducing or exiting position."
        else:
            recommendation_text = f"Moderate sell signal for {symbol}. Consider reducing position size."
    else:
        recommendation_text = f"Hold current position in {symbol}. Monitor for changes."
    
    return {
        "symbol": symbol,
        "action": action,
        "action_strength": action_strength,
        "confidence": confidence,
        "recommendation_text": recommendation_text,
        "current_price": market_data.get("current_price") if market_data.get("current_price") is not None else 0,
        "position_value": round(position_value, 2),
        "quantity": holding.quantity,
        "scores": scores,
        "total_score": total_score,
        "supporting_factors": factors,
        "risk_factors": risks,
        "technical_signal": trading_signal.get("signal", "HOLD"),
        "sentiment_score": sentiment_data.get("ai_sentiment_score", 5.0) if sentiment_data.get("success") else None,
        "priority": determine_recommendation_priority(action, action_strength, confidence, risks)
    }


def determine_recommendation_priority(
    action: str, 
    action_strength: str, 
    confidence: str, 
    risks: List[str]
) -> str:
    """Determine priority level for recommendation"""
    
    if action == "SELL" and action_strength == "strong":
        return "high"  # Strong sell signals are high priority
    
    if action == "BUY" and action_strength == "strong" and confidence == "high":
        return "high"  # High-confidence buy opportunities
    
    if len(risks) > 2:
        return "medium"  # Multiple risk factors
    
    if action != "HOLD" and confidence == "medium":
        return "medium"
    
    return "low"


def generate_portfolio_recommendations(
    portfolio_holdings: List[Any],
    market_data: Dict[str, Any],
    risk_assessment: Dict[str, Any],
    individual_recommendations: Dict[str, Dict[str, Any]]
) -> Dict[str, Any]:
    """Generate portfolio-level recommendations"""
    
    # Calculate portfolio metrics
    total_value = 0
    for holding in portfolio_holdings:
        current_price = market_data.get(holding.symbol, {}).get("current_price")
        if current_price is not None and current_price > 0:
            total_value += holding.quantity * current_price
    
    # Analyze recommendation distribution
    buy_recommendations = [r for r in individual_recommendations.values() if r["action"] == "BUY"]
    sell_recommendations = [r for r in individual_recommendations.values() if r["action"] == "SELL"]
    hold_recommendations = [r for r in individual_recommendations.values() if r["action"] == "HOLD"]
    
    # Portfolio health assessment
    portfolio_health = assess_portfolio_health(
        individual_recommendations, risk_assessment, total_value
    )
    
    # Rebalancing recommendations
    rebalancing_suggestions = generate_rebalancing_suggestions(
        portfolio_holdings, market_data, individual_recommendations, risk_assessment
    )
    
    # Diversification recommendations
    diversification_suggestions = generate_diversification_suggestions(
        portfolio_holdings, risk_assessment, market_data
    )
    
    return {
        "portfolio_health": portfolio_health,
        "rebalancing_suggestions": rebalancing_suggestions,
        "diversification_suggestions": diversification_suggestions,
        "overall_sentiment": determine_portfolio_sentiment(individual_recommendations),
        "action_summary": {
            "buy_count": len(buy_recommendations),
            "sell_count": len(sell_recommendations),
            "hold_count": len(hold_recommendations),
            "high_priority_actions": len([
                r for r in individual_recommendations.values() 
                if r["priority"] == "high"
            ])
        },
        "risk_level": risk_assessment.get("overall_risk_score", 50),
        "recommended_actions": generate_portfolio_action_plan(
            buy_recommendations, sell_recommendations, rebalancing_suggestions
        )
    }


def assess_portfolio_health(
    individual_recommendations: Dict[str, Dict[str, Any]],
    risk_assessment: Dict[str, Any],
    total_value: float
) -> Dict[str, Any]:
    """Assess overall portfolio health"""
    
    # Calculate health score
    health_score = 100  # Start with perfect score
    
    # Deduct for risk
    risk_score = risk_assessment.get("overall_risk_score", 50)
    health_score -= (risk_score * 0.3)  # Risk contributes 30%
    
    # Deduct for sell recommendations
    sell_positions = [r for r in individual_recommendations.values() if r["action"] == "SELL"]
    sell_value = sum(r["position_value"] for r in sell_positions)
    if total_value > 0:
        sell_percentage = (sell_value / total_value) * 100
        health_score -= (sell_percentage * 0.5)  # Each % in sell positions reduces health
    
    # Bonus for buy recommendations
    buy_positions = [r for r in individual_recommendations.values() if r["action"] == "BUY"]
    buy_count = len(buy_positions)
    if buy_count > 0:
        health_score += min(10, buy_count * 2)  # Up to 10 point bonus
    
    # Normalize score
    health_score = max(0, min(100, health_score))
    
    # Determine health level
    if health_score >= 80:
        health_level = "excellent"
    elif health_score >= 60:
        health_level = "good"
    elif health_score >= 40:
        health_level = "fair"
    else:
        health_level = "poor"
    
    return {
        "health_score": round(health_score, 1),
        "health_level": health_level,
        "total_value": round(total_value, 2),
        "positions_with_issues": len(sell_positions),
        "positions_with_opportunities": len(buy_positions)
    }


def generate_rebalancing_suggestions(
    portfolio_holdings: List[Any],
    market_data: Dict[str, Any],
    individual_recommendations: Dict[str, Dict[str, Any]],
    risk_assessment: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """Generate portfolio rebalancing suggestions"""
    
    suggestions = []
    
    # Check for concentration issues
    concentration_risk = risk_assessment.get("concentration_risk", {})
    largest_position_pct = concentration_risk.get("largest_position_pct", 0)
    
    if largest_position_pct > 20:
        # Find the largest position
        largest_position = None
        largest_value = 0
        
        for holding in portfolio_holdings:
            current_price = market_data.get(holding.symbol, {}).get("current_price")
            current_price = current_price if current_price is not None else 0
            position_value = holding.quantity * current_price
            
            if position_value > largest_value:
                largest_value = position_value
                largest_position = holding.symbol
        
        if largest_position:
            suggestions.append({
                "type": "reduce_concentration",
                "symbol": largest_position,
                "action": f"Consider reducing position in {largest_position}",
                "reason": f"Position represents {largest_position_pct}% of portfolio",
                "priority": "high" if largest_position_pct > 25 else "medium"
            })
    
    # Check for sector concentration
    sector_exposure = risk_assessment.get("exposure_analysis", {}).get("sector_exposure", {})
    if sector_exposure:
        max_sector = max(sector_exposure.items(), key=lambda x: x[1])
        sector_name, sector_percentage = max_sector
        
        if sector_percentage > 30:
            suggestions.append({
                "type": "sector_diversification",
                "sector": sector_name,
                "action": f"Consider diversifying away from {sector_name} sector",
                "reason": f"{sector_name} represents {sector_percentage}% of portfolio",
                "priority": "medium"
            })
    
    # Suggest trimming strong sell positions
    strong_sells = [
        r for r in individual_recommendations.values() 
        if r["action"] == "SELL" and r["action_strength"] == "strong"
    ]
    
    for sell_rec in strong_sells:
        suggestions.append({
            "type": "trim_position",
            "symbol": sell_rec["symbol"],
            "action": f"Reduce or exit position in {sell_rec['symbol']}",
            "reason": sell_rec["recommendation_text"],
            "priority": "high"
        })
    
    return suggestions[:5]  # Return top 5 suggestions


def generate_diversification_suggestions(
    portfolio_holdings: List[Any],
    risk_assessment: Dict[str, Any],
    market_data: Dict[str, Any]
) -> List[str]:
    """Generate diversification suggestions"""
    
    suggestions = []
    
    # Check number of holdings
    num_holdings = len(portfolio_holdings)
    if num_holdings < 10:
        suggestions.append(
            f"Consider increasing diversification. Portfolio has only {num_holdings} holdings. "
            "Aim for 15-25 positions for better diversification."
        )
    elif num_holdings > 50:
        suggestions.append(
            f"Portfolio may be over-diversified with {num_holdings} holdings. "
            "Consider consolidating to 20-30 core positions."
        )
    
    # Check correlation
    correlation_analysis = risk_assessment.get("correlation_analysis", {})
    correlation_risk = correlation_analysis.get("correlation_risk", "low")
    
    if correlation_risk in ["high", "very_high"]:
        suggestions.append(
            "Holdings show high correlation. Consider adding assets from different sectors, "
            "geographies, or asset classes to reduce correlation risk."
        )
    
    # Check sector diversification
    sector_exposure = risk_assessment.get("exposure_analysis", {}).get("sector_exposure", {})
    num_sectors = len(sector_exposure)
    
    if num_sectors < 5:
        suggestions.append(
            f"Portfolio is concentrated in {num_sectors} sectors. "
            "Consider adding exposure to additional sectors for better diversification."
        )
    
    # General diversification advice
    if not suggestions:
        suggestions.append("Portfolio diversification appears adequate. Continue monitoring sector and correlation risks.")
    
    return suggestions


def determine_portfolio_sentiment(individual_recommendations: Dict[str, Dict[str, Any]]) -> str:
    """Determine overall portfolio sentiment"""
    
    total_score = sum(r.get("total_score", 0) for r in individual_recommendations.values())
    num_positions = len(individual_recommendations)
    
    if num_positions == 0:
        return "neutral"
    
    avg_score = total_score / num_positions
    
    if avg_score >= 2:
        return "very_positive"
    elif avg_score >= 1:
        return "positive"
    elif avg_score <= -2:
        return "very_negative"
    elif avg_score <= -1:
        return "negative"
    else:
        return "neutral"


def generate_portfolio_action_plan(
    buy_recommendations: List[Dict[str, Any]],
    sell_recommendations: List[Dict[str, Any]],
    rebalancing_suggestions: List[Dict[str, Any]]
) -> List[str]:
    """Generate actionable portfolio plan"""
    
    action_plan = []
    
    # High priority sells first
    high_priority_sells = [r for r in sell_recommendations if r["priority"] == "high"]
    for sell in high_priority_sells[:3]:  # Top 3
        action_plan.append(f"URGENT: {sell['recommendation_text']}")
    
    # High priority buys
    high_priority_buys = [r for r in buy_recommendations if r["priority"] == "high"]
    for buy in high_priority_buys[:2]:  # Top 2
        action_plan.append(f"OPPORTUNITY: {buy['recommendation_text']}")
    
    # Rebalancing actions
    high_priority_rebalancing = [r for r in rebalancing_suggestions if r["priority"] == "high"]
    for rebal in high_priority_rebalancing[:2]:
        action_plan.append(f"REBALANCE: {rebal['action']}")
    
    # If no high priority actions, add medium priority
    if not action_plan:
        medium_actions = (
            [r for r in sell_recommendations if r["priority"] == "medium"][:2] +
            [r for r in buy_recommendations if r["priority"] == "medium"][:2]
        )
        for action in medium_actions:
            action_plan.append(action['recommendation_text'])
    
    # Default advice if no specific actions
    if not action_plan:
        action_plan.append("Continue monitoring portfolio. No immediate actions required.")
    
    return action_plan[:5]  # Return top 5 actions


def prioritize_recommendations(
    individual_recommendations: Dict[str, Dict[str, Any]],
    portfolio_recommendations: Dict[str, Any],
    risk_assessment: Dict[str, Any]
) -> Dict[str, List[Dict[str, Any]]]:
    """Prioritize all recommendations by urgency and impact"""
    
    high_priority = []
    medium_priority = []
    low_priority = []
    
    # Individual stock recommendations
    for rec in individual_recommendations.values():
        priority_item = {
            "type": "individual_stock",
            "symbol": rec["symbol"],
            "action": rec["action"],
            "description": rec["recommendation_text"],
            "confidence": rec["confidence"],
            "factors": rec["supporting_factors"]
        }
        
        if rec["priority"] == "high":
            high_priority.append(priority_item)
        elif rec["priority"] == "medium":
            medium_priority.append(priority_item)
        else:
            low_priority.append(priority_item)
    
    # Portfolio-level recommendations
    rebalancing_suggestions = portfolio_recommendations.get("rebalancing_suggestions", [])
    for suggestion in rebalancing_suggestions:
        priority_item = {
            "type": "portfolio_rebalancing",
            "description": suggestion["action"],
            "reason": suggestion["reason"],
            "category": suggestion["type"]
        }
        
        if suggestion["priority"] == "high":
            high_priority.append(priority_item)
        elif suggestion["priority"] == "medium":
            medium_priority.append(priority_item)
        else:
            low_priority.append(priority_item)
    
    # Risk-based priorities
    overall_risk_score = risk_assessment.get("overall_risk_score", 50)
    if overall_risk_score > 80:
        high_priority.append({
            "type": "risk_management",
            "description": "Portfolio risk is very high - consider immediate risk reduction",
            "reason": f"Risk score: {overall_risk_score}/100"
        })
    
    return {
        "high_priority": high_priority[:5],    # Top 5 high priority
        "medium_priority": medium_priority[:5], # Top 5 medium priority
        "low_priority": low_priority[:3]        # Top 3 low priority
    }


def generate_beginner_summary(
    individual_recommendations: Dict[str, Dict[str, Any]],
    portfolio_recommendations: Dict[str, Any],
    prioritized_actions: Dict[str, List[Dict[str, Any]]]
) -> Dict[str, Any]:
    """Generate beginner-friendly summary"""
    
    # Count action types
    buy_count = len([r for r in individual_recommendations.values() if r["action"] == "BUY"])
    sell_count = len([r for r in individual_recommendations.values() if r["action"] == "SELL"])
    hold_count = len([r for r in individual_recommendations.values() if r["action"] == "HOLD"])
    
    # Overall advice
    if sell_count > buy_count:
        overall_advice = "Consider reducing some positions"
        advice_explanation = "More stocks are showing sell signals than buy signals."
    elif buy_count > sell_count:
        overall_advice = "Look for opportunities to add to positions"
        advice_explanation = "More stocks are showing positive signals."
    else:
        overall_advice = "Maintain current positions"
        advice_explanation = "Portfolio appears balanced with mixed signals."
    
    # Risk level explanation
    portfolio_health = portfolio_recommendations.get("portfolio_health", {})
    health_level = portfolio_health.get("health_level", "fair")
    
    if health_level == "excellent":
        risk_explanation = "Your portfolio is in great shape with low risk."
    elif health_level == "good":
        risk_explanation = "Your portfolio is performing well with manageable risk."
    elif health_level == "fair":
        risk_explanation = "Your portfolio has some areas for improvement."
    else:
        risk_explanation = "Your portfolio needs attention to reduce risk."
    
    # Next steps
    next_steps = []
    high_priority = prioritized_actions.get("high_priority", [])
    
    for action in high_priority[:3]:  # Top 3 priority actions
        if action["type"] == "individual_stock":
            if action["action"] == "SELL":
                next_steps.append(f"Consider selling {action['symbol']} - showing weakness")
            elif action["action"] == "BUY":
                next_steps.append(f"Consider buying more {action['symbol']} - showing strength")
        else:
            next_steps.append(action["description"])
    
    if not next_steps:
        next_steps.append("Continue monitoring your portfolio - no urgent actions needed")
    
    return {
        "overall_advice": overall_advice,
        "advice_explanation": advice_explanation,
        "risk_explanation": risk_explanation,
        "action_summary": {
            "stocks_to_consider_buying": buy_count,
            "stocks_to_consider_selling": sell_count,
            "stocks_to_hold": hold_count
        },
        "next_steps": next_steps,
        "when_to_review": "Review again in 1-2 weeks or after significant market moves",
        "confidence_note": "These recommendations are based on current market data and analysis. Always consider your personal financial situation and consult with a financial advisor if needed."
    }


def calculate_recommendation_metrics(
    individual_recommendations: Dict[str, Dict[str, Any]],
    portfolio_recommendations: Dict[str, Any]
) -> Dict[str, Any]:
    """Calculate metrics about the recommendations"""
    
    # Confidence distribution
    confidence_counts = {"high": 0, "medium": 0, "low": 0}
    for rec in individual_recommendations.values():
        confidence = rec.get("confidence", "low")
        confidence_counts[confidence] += 1
    
    # Action distribution
    action_counts = {"BUY": 0, "SELL": 0, "HOLD": 0}
    for rec in individual_recommendations.values():
        action = rec.get("action", "HOLD")
        action_counts[action] += 1
    
    # Average scores
    total_scores = [rec.get("total_score", 0) for rec in individual_recommendations.values()]
    avg_score = sum(total_scores) / len(total_scores) if total_scores else 0
    
    # Consensus strength
    total_positions = len(individual_recommendations)
    if total_positions > 0:
        consensus_strength = max(action_counts.values()) / total_positions
    else:
        consensus_strength = 0
    
    return {
        "total_positions_analyzed": total_positions,
        "confidence_distribution": confidence_counts,
        "action_distribution": action_counts,
        "average_recommendation_score": round(avg_score, 2),
        "consensus_strength": round(consensus_strength * 100, 1),  # As percentage
        "recommendation_spread": {
            "highest_score": max(total_scores) if total_scores else 0,
            "lowest_score": min(total_scores) if total_scores else 0
        }
    }


def determine_overall_portfolio_advice(
    individual_recommendations: Dict[str, Dict[str, Any]],
    portfolio_recommendations: Dict[str, Any],
    risk_assessment: Dict[str, Any]
) -> Dict[str, Any]:
    """Determine the single most important portfolio advice"""
    
    # Count actions
    buy_count = len([r for r in individual_recommendations.values() if r["action"] == "BUY"])
    sell_count = len([r for r in individual_recommendations.values() if r["action"] == "SELL"])
    
    # Check risk level
    risk_score = risk_assessment.get("overall_risk_score", 50)
    
    # Determine primary action
    if risk_score > 80:
        action = "reduce_risk"
        reason = "Portfolio risk is very high"
        urgency = "high"
    elif sell_count >= 3:
        action = "reduce_positions"
        reason = f"{sell_count} positions showing sell signals"
        urgency = "high"
    elif buy_count >= 3:
        action = "add_positions"
        reason = f"{buy_count} positions showing buy opportunities"
        urgency = "medium"
    elif risk_score > 60:
        action = "monitor_risk"
        reason = "Portfolio risk is elevated"
        urgency = "medium"
    else:
        action = "maintain"
        reason = "Portfolio appears balanced"
        urgency = "low"
    
    return {
        "action": action,
        "reason": reason,
        "urgency": urgency,
        "summary": generate_action_summary(action, reason)
    }


def generate_action_summary(action: str, reason: str) -> str:
    """Generate human-readable action summary"""
    
    action_summaries = {
        "reduce_risk": "Focus on reducing portfolio risk by trimming volatile positions",
        "reduce_positions": "Consider selling some positions that are showing weakness",
        "add_positions": "Look for opportunities to add to strong performing positions",
        "monitor_risk": "Keep an eye on portfolio risk and be ready to make adjustments",
        "maintain": "Continue with current strategy - portfolio is well-balanced"
    }
    
    return action_summaries.get(action, "Review portfolio and make appropriate adjustments")


def calculate_next_review_date(
    individual_recommendations: Dict[str, Dict[str, Any]],
    portfolio_recommendations: Dict[str, Any]
) -> str:
    """Calculate when to next review the portfolio"""
    
    # Check for high priority actions
    high_priority_count = len([
        r for r in individual_recommendations.values() 
        if r.get("priority") == "high"
    ])
    
    if high_priority_count > 0:
        days = 7  # Review in 1 week if high priority actions
    else:
        days = 14  # Review in 2 weeks for normal monitoring
    
    review_date = datetime.now() + timedelta(days=days)
    return review_date.strftime("%Y-%m-%d")


# Export the agent function
__all__ = ["recommendation_engine_agent_node"]