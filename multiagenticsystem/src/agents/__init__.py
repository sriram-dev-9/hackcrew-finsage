"""
Multi-Agent Stock Analysis System - Agents Module

This module contains all the specialized agents for portfolio analysis:

1. Portfolio Data Agent - Validates and processes portfolio holdings
2. Market Intelligence Agent - Collects live market data and quotes
3. News Research Agent - Analyzes sentiment using Perplexity and Firecrawl
4. Technical Analysis Agent - Performs comprehensive technical analysis
5. Risk Assessment Agent - Analyzes portfolio risk metrics
6. Recommendation Engine Agent - Synthesizes analysis for actionable recommendations
7. Usage Tracking Agent - Tracks system usage and performance metrics
"""

from .portfolio_data_agent import portfolio_data_agent_node
from .market_intelligence_agent import market_intelligence_agent_node
from .news_research_agent import news_research_agent_node
from .technical_analysis_agent import technical_analysis_agent_node
from .risk_assessment_agent import risk_assessment_agent_node
from .recommendation_engine_agent import recommendation_engine_agent_node
from .usage_tracking_agent import usage_tracking_agent_node

__all__ = [
    "portfolio_data_agent_node",
    "market_intelligence_agent_node", 
    "news_research_agent_node",
    "technical_analysis_agent_node",
    "risk_assessment_agent_node",
    "recommendation_engine_agent_node",
    "usage_tracking_agent_node"
]

# Agent configuration and metadata
AGENT_METADATA = {
    "portfolio_data": {
        "name": "Portfolio Data Agent",
        "description": "Validates and processes portfolio holdings",
        "dependencies": [],
        "outputs": ["portfolio_holdings", "portfolio_summary"]
    },
    "market_intelligence": {
        "name": "Market Intelligence Agent", 
        "description": "Collects live market data and quotes",
        "dependencies": ["portfolio_data"],
        "outputs": ["market_data", "portfolio_value"]
    },
    "news_research": {
        "name": "News Research Agent",
        "description": "Analyzes sentiment using Perplexity and Firecrawl APIs",
        "dependencies": ["market_intelligence"],
        "outputs": ["news_sentiment", "sentiment_scores"]
    },
    "technical_analysis": {
        "name": "Technical Analysis Agent",
        "description": "Performs comprehensive technical analysis",
        "dependencies": ["market_intelligence"],
        "outputs": ["technical_analysis_results", "trading_signals"]
    },
    "risk_assessment": {
        "name": "Risk Assessment Agent",
        "description": "Analyzes portfolio risk metrics and correlations",
        "dependencies": ["market_intelligence", "technical_analysis", "news_research"],
        "outputs": ["risk_assessment_results", "portfolio_risk_score"]
    },
    "recommendation_engine": {
        "name": "Recommendation Engine Agent",
        "description": "Synthesizes analysis for actionable recommendations",
        "dependencies": ["market_intelligence", "news_research", "technical_analysis", "risk_assessment"],
        "outputs": ["recommendations", "final_advice"]
    },
    "usage_tracking": {
        "name": "Usage Tracking Agent",
        "description": "Tracks system usage and performance metrics",
        "dependencies": ["recommendation_engine"],
        "outputs": ["usage_tracking_results", "session_id"]
    }
}

# Agent execution order based on dependencies
AGENT_EXECUTION_ORDER = [
    "portfolio_data",
    "market_intelligence", 
    "news_research",
    "technical_analysis",
    "risk_assessment",
    "recommendation_engine",
    "usage_tracking"
]

def get_agent_function(agent_name: str):
    """Get agent function by name"""
    agent_functions = {
        "portfolio_data": portfolio_data_agent_node,
        "market_intelligence": market_intelligence_agent_node,
        "news_research": news_research_agent_node,
        "technical_analysis": technical_analysis_agent_node,
        "risk_assessment": risk_assessment_agent_node,
        "recommendation_engine": recommendation_engine_agent_node,
        "usage_tracking": usage_tracking_agent_node
    }
    
    return agent_functions.get(agent_name)

def get_agent_dependencies(agent_name: str) -> list:
    """Get dependencies for an agent"""
    return AGENT_METADATA.get(agent_name, {}).get("dependencies", [])

def get_agent_outputs(agent_name: str) -> list:
    """Get outputs produced by an agent"""
    return AGENT_METADATA.get(agent_name, {}).get("outputs", [])