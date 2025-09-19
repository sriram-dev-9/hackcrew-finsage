"""
News Research Agent
Analyzes sentiment using Perplexity and Firecrawl APIs
"""
import asyncio
from typing import Dict, Any, List
from datetime import datetime

from ..workflows.state import (
    PortfolioAnalysisState,
    AgentResult,
    AgentStatus,
    add_agent_result,
    update_step,
    increment_api_calls
)
from ..tools import PerplexityTool, FirecrawlTool
from ..config import get_news_model


async def news_research_agent_node(state: PortfolioAnalysisState) -> PortfolioAnalysisState:
    """
    News Research Agent - analyzes sentiment and news impact
    
    Responsibilities:
    1. Research recent news sentiment using Perplexity AI
    2. Scrape financial news using Firecrawl  
    3. Analyze news impact on individual stocks
    4. Provide portfolio-level sentiment analysis
    5. Identify market themes and risks
    """
    start_time = datetime.now()
    agent_name = "news_research"
    errors = []
    warnings = []
    
    try:
        print(f"📰 Starting News Research Agent...")
        
        # Update workflow step
        state = update_step(state, "news_research_processing")
        
        # Get symbols and market data
        market_data = state.get("market_data", {})
        symbols = list(market_data.keys())
        
        if not symbols:
            raise ValueError("No symbols found from market intelligence agent")
        
        print(f"   🔍 Researching news for {len(symbols)} symbols")
        
        # Initialize tools
        perplexity_tool = PerplexityTool()
        firecrawl_tool = FirecrawlTool()
        
        try:
            # Collect news and sentiment data
            news_results = await collect_news_sentiment(
                perplexity_tool, firecrawl_tool, symbols, market_data, state
            )
            
            # Analyze portfolio-level themes
            portfolio_themes = await analyze_portfolio_themes(
                perplexity_tool, symbols, state
            )
            
            # Get market context
            market_context = await get_market_context(perplexity_tool, state)
            
            # Process and aggregate results
            sentiment_data = process_sentiment_analysis(
                news_results, portfolio_themes, market_context, symbols
            )
            
            # Generate sentiment scores
            sentiment_scores = calculate_sentiment_scores(sentiment_data, symbols)
            
            # Identify key themes and risks
            themes_and_risks = identify_themes_and_risks(sentiment_data, symbols)
            
            # Count successful vs failed sentiment analysis
            successful_symbols = [s for s in symbols if news_results.get(s, {}).get("success")]
            failed_symbols = [s for s in symbols if not news_results.get(s, {}).get("success")]
            
            if failed_symbols:
                warnings.append(f"Failed sentiment analysis for {len(failed_symbols)} symbols: {', '.join(failed_symbols)}")
            
            # Prepare comprehensive news research data
            agent_data = {
                "symbols_analyzed": successful_symbols,
                "symbols_failed": failed_symbols,
                "individual_sentiment": {
                    symbol: news_results.get(symbol, {})
                    for symbol in symbols
                },
                "portfolio_themes": portfolio_themes,
                "market_context": market_context,
                "sentiment_scores": sentiment_scores,
                "themes_and_risks": themes_and_risks,
                "overall_sentiment": calculate_overall_sentiment(sentiment_scores),
                "research_timestamp": datetime.now().isoformat(),
                "api_calls_made": len(symbols) + 2  # Individual + portfolio + market
            }
            
            # Update API call counters
            state = increment_api_calls(state, "perplexity", len(symbols) + 2)
            state = increment_api_calls(state, "firecrawl", len(symbols))
            
        finally:
            # Clean up tools
            await perplexity_tool.close()
            await firecrawl_tool.close()
        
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
        state["news_research_results"] = agent_data
        state["news_sentiment"] = sentiment_data
        
        # Update workflow step
        state = update_step(state, "news_research_complete")
        
        print(f"✅ News Research Agent completed successfully")
        print(f"   📊 Analyzed {len(successful_symbols)}/{len(symbols)} symbols")
        print(f"   📈 Overall sentiment: {agent_data['overall_sentiment']}")
        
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
        state = update_step(state, "news_research_failed")
        
        print(f"❌ News Research Agent failed: {str(e)}")
        
        return state


async def collect_news_sentiment(
    perplexity_tool: PerplexityTool,
    firecrawl_tool: FirecrawlTool,
    symbols: List[str],
    market_data: Dict[str, Any],
    state: PortfolioAnalysisState
) -> Dict[str, Any]:
    """Collect news sentiment for individual symbols"""
    results = {}
    
    # Limit concurrent requests to avoid rate limits
    semaphore = asyncio.Semaphore(3)
    
    async def analyze_symbol(symbol: str):
        async with semaphore:
            try:
                # Get company name for better research
                symbol_data = market_data.get(symbol, {})
                company_name = symbol_data.get("company_name", symbol)
                
                # Research sentiment using Perplexity
                sentiment_task = perplexity_tool.research_stock_sentiment(symbol)
                
                # Scrape recent news using Firecrawl
                news_task = firecrawl_tool.scrape_financial_news(symbol, days=7)
                
                # Wait for both with timeout
                sentiment_result, news_result = await asyncio.wait_for(
                    asyncio.gather(sentiment_task, news_task, return_exceptions=True),
                    timeout=30.0
                )
                
                # Process results
                processed_result = {
                    "symbol": symbol,
                    "company_name": company_name,
                    "success": True,
                    "timestamp": datetime.now().isoformat()
                }
                
                # Add sentiment analysis
                if not isinstance(sentiment_result, Exception) and sentiment_result.get("success"):
                    processed_result["sentiment_analysis"] = sentiment_result.get("sentiment_analysis", "")
                    processed_result["ai_sentiment_score"] = extract_sentiment_score(
                        sentiment_result.get("sentiment_analysis", "")
                    )
                else:
                    processed_result["sentiment_error"] = str(sentiment_result) if isinstance(sentiment_result, Exception) else "No sentiment data"
                
                # Add news data
                if not isinstance(news_result, Exception) and news_result.get("success"):
                    articles = news_result.get("articles", [])
                    processed_result["news_articles_count"] = len(articles)
                    processed_result["recent_headlines"] = [
                        article.get("title", "") for article in articles[:5]
                    ]
                    processed_result["news_sentiment_score"] = analyze_headlines_sentiment(
                        [article.get("title", "") for article in articles]
                    )
                else:
                    processed_result["news_error"] = str(news_result) if isinstance(news_result, Exception) else "No news data"
                
                return symbol, processed_result
                
            except asyncio.TimeoutError:
                return symbol, {
                    "symbol": symbol,
                    "success": False,
                    "error": "Request timeout",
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


async def analyze_portfolio_themes(
    perplexity_tool: PerplexityTool,
    symbols: List[str],
    state: PortfolioAnalysisState
) -> Dict[str, Any]:
    """Analyze portfolio-level themes and correlations"""
    try:
        # Prepare holdings data for analysis
        holdings = state.get("portfolio_holdings", [])
        holdings_data = [
            {
                "symbol": h.symbol,
                "quantity": h.quantity,
                "market_value": getattr(h, 'market_value', 0),
                "sector": getattr(h, 'sector', 'Unknown')
            }
            for h in holdings
        ]
        
        # Research portfolio themes
        theme_result = await perplexity_tool.research_portfolio_themes(holdings_data)
        
        if theme_result.get("success"):
            return {
                "success": True,
                "theme_analysis": theme_result.get("theme_analysis", ""),
                "portfolio_correlations": extract_portfolio_insights(
                    theme_result.get("theme_analysis", "")
                ),
                "timestamp": datetime.now().isoformat()
            }
        else:
            return {
                "success": False,
                "error": theme_result.get("error", "Portfolio theme analysis failed")
            }
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


async def get_market_context(
    perplexity_tool: PerplexityTool,
    state: PortfolioAnalysisState
) -> Dict[str, Any]:
    """Get current market context and economic conditions"""
    try:
        # Research current market conditions
        context_result = await perplexity_tool.research_economic_context("US")
        
        if context_result.get("success"):
            return {
                "success": True,
                "economic_analysis": context_result.get("economic_analysis", ""),
                "market_indicators": extract_market_indicators(
                    context_result.get("economic_analysis", "")
                ),
                "timestamp": datetime.now().isoformat()
            }
        else:
            return {
                "success": False,
                "error": context_result.get("error", "Market context analysis failed")
            }
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


def extract_sentiment_score(sentiment_text: str) -> float:
    """Extract numerical sentiment score from AI analysis"""
    try:
        # Look for explicit scores (1-10, 1-100, etc.)
        import re
        
        # Pattern for "score: X/10" or "sentiment: X out of 10"
        score_patterns = [
            r'score[:\s]+(\d+(?:\.\d+)?)\s*/\s*10',
            r'sentiment[:\s]+(\d+(?:\.\d+)?)\s*/\s*10',
            r'(\d+(?:\.\d+)?)\s*/\s*10',
            r'score[:\s]+(\d+(?:\.\d+)?)',
        ]
        
        for pattern in score_patterns:
            match = re.search(pattern, sentiment_text.lower())
            if match:
                score = float(match.group(1))
                return min(10, max(1, score))  # Ensure 1-10 range
        
        # Fallback: keyword-based scoring
        text_lower = sentiment_text.lower()
        positive_words = ['positive', 'bullish', 'optimistic', 'strong', 'growth', 'buy']
        negative_words = ['negative', 'bearish', 'pessimistic', 'weak', 'decline', 'sell']
        
        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)
        
        if positive_count > negative_count:
            return 7.0  # Positive sentiment
        elif negative_count > positive_count:
            return 3.0  # Negative sentiment
        else:
            return 5.0  # Neutral sentiment
    
    except:
        return 5.0  # Default neutral


def analyze_headlines_sentiment(headlines: List[str]) -> float:
    """Analyze sentiment from news headlines"""
    if not headlines:
        return 5.0
    
    positive_keywords = ['up', 'gain', 'rise', 'beat', 'strong', 'growth', 'positive', 'bull']
    negative_keywords = ['down', 'fall', 'drop', 'miss', 'weak', 'decline', 'negative', 'bear']
    
    positive_score = 0
    negative_score = 0
    
    for headline in headlines:
        headline_lower = headline.lower()
        positive_score += sum(1 for word in positive_keywords if word in headline_lower)
        negative_score += sum(1 for word in negative_keywords if word in headline_lower)
    
    if positive_score + negative_score == 0:
        return 5.0  # Neutral
    
    sentiment_ratio = positive_score / (positive_score + negative_score)
    return 1.0 + (sentiment_ratio * 8.0)  # Scale to 1-9 range


def process_sentiment_analysis(
    news_results: Dict[str, Any],
    portfolio_themes: Dict[str, Any],
    market_context: Dict[str, Any],
    symbols: List[str]
) -> Dict[str, Any]:
    """Process and combine all sentiment analysis"""
    return {
        "individual_sentiment": news_results,
        "portfolio_themes": portfolio_themes,
        "market_context": market_context,
        "analysis_timestamp": datetime.now().isoformat(),
        "symbols_count": len(symbols)
    }


def calculate_sentiment_scores(sentiment_data: Dict[str, Any], symbols: List[str]) -> Dict[str, float]:
    """Calculate normalized sentiment scores for each symbol"""
    scores = {}
    
    for symbol in symbols:
        symbol_data = sentiment_data.get("individual_sentiment", {}).get(symbol, {})
        
        if symbol_data.get("success"):
            ai_score = symbol_data.get("ai_sentiment_score", 5.0)
            news_score = symbol_data.get("news_sentiment_score", 5.0)
            
            # Weight AI analysis more heavily (70/30 split)
            combined_score = (ai_score * 0.7) + (news_score * 0.3)
            scores[symbol] = round(combined_score, 1)
        else:
            scores[symbol] = 5.0  # Neutral for failed analysis
    
    return scores


def identify_themes_and_risks(sentiment_data: Dict[str, Any], symbols: List[str]) -> Dict[str, Any]:
    """Identify key themes and risks from sentiment analysis"""
    themes = []
    risks = []
    
    # Analyze portfolio themes
    portfolio_analysis = sentiment_data.get("portfolio_themes", {}).get("theme_analysis", "")
    if portfolio_analysis:
        # Extract themes (simplified keyword extraction)
        theme_keywords = ['technology', 'healthcare', 'finance', 'energy', 'retail', 'manufacturing']
        found_themes = [theme for theme in theme_keywords if theme in portfolio_analysis.lower()]
        themes.extend(found_themes)
        
        # Extract risks
        if any(word in portfolio_analysis.lower() for word in ['risk', 'concern', 'challenge']):
            risks.append("Sector concentration risk identified")
    
    # Analyze market context
    market_analysis = sentiment_data.get("market_context", {}).get("economic_analysis", "")
    if market_analysis:
        if any(word in market_analysis.lower() for word in ['inflation', 'interest', 'fed']):
            risks.append("Macroeconomic headwinds")
        if any(word in market_analysis.lower() for word in ['growth', 'expansion', 'positive']):
            themes.append("Economic growth environment")
    
    return {
        "identified_themes": themes[:5],  # Top 5 themes
        "identified_risks": risks[:5],    # Top 5 risks
        "analysis_confidence": "medium"   # Simple confidence level
    }


def calculate_overall_sentiment(sentiment_scores: Dict[str, float]) -> str:
    """Calculate overall portfolio sentiment"""
    if not sentiment_scores:
        return "neutral"
    
    avg_score = sum(sentiment_scores.values()) / len(sentiment_scores)
    
    if avg_score >= 7:
        return "positive"
    elif avg_score <= 4:
        return "negative"
    else:
        return "neutral"


def extract_portfolio_insights(theme_analysis: str) -> Dict[str, Any]:
    """Extract structured insights from portfolio theme analysis"""
    # Simplified insight extraction
    insights = {
        "diversification_level": "medium",
        "sector_concentration": False,
        "correlation_risk": "low"
    }
    
    text_lower = theme_analysis.lower()
    
    if any(word in text_lower for word in ['concentrated', 'concentration', 'heavy']):
        insights["sector_concentration"] = True
        insights["diversification_level"] = "low"
    
    if any(word in text_lower for word in ['correlated', 'correlation', 'similar']):
        insights["correlation_risk"] = "high"
    
    return insights


def extract_market_indicators(economic_analysis: str) -> Dict[str, Any]:
    """Extract market indicators from economic analysis"""
    # Simplified indicator extraction
    indicators = {
        "interest_rate_environment": "neutral",
        "inflation_concern": False,
        "growth_outlook": "neutral"
    }
    
    text_lower = economic_analysis.lower()
    
    if any(word in text_lower for word in ['rising rates', 'rate hike', 'higher rates']):
        indicators["interest_rate_environment"] = "rising"
    elif any(word in text_lower for word in ['cutting rates', 'rate cut', 'lower rates']):
        indicators["interest_rate_environment"] = "falling"
    
    if any(word in text_lower for word in ['inflation', 'inflationary', 'price pressure']):
        indicators["inflation_concern"] = True
    
    if any(word in text_lower for word in ['growth', 'expansion', 'recovery']):
        indicators["growth_outlook"] = "positive"
    elif any(word in text_lower for word in ['recession', 'slowdown', 'contraction']):
        indicators["growth_outlook"] = "negative"
    
    return indicators


# Export the agent function
__all__ = ["news_research_agent_node"]