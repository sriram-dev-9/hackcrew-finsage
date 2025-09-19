"""
Perplexity API Integration Tool
AI-powered research and news analysis
"""
import asyncio
import aiohttp
from typing import Dict, Any, List, Optional
from datetime import datetime

from ..config import get_api_key, app_config


class PerplexityTool:
    """Perplexity AI research tool for stock analysis"""
    
    BASE_URL = "https://api.perplexity.ai/chat/completions"
    
    def __init__(self):
        self.api_key = get_api_key("perplexity")
        if not self.api_key:
            raise ValueError("Perplexity API key not found. Please set PERPLEXITY_API_KEY in .env")
        
        self.rate_limit = app_config.perplexity_rate_limit if app_config else 20
        self._session = None
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session"""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=60)
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            self._session = aiohttp.ClientSession(
                timeout=timeout,
                headers=headers
            )
        return self._session
    
    async def close(self):
        """Close the session"""
        if self._session and not self._session.closed:
            await self._session.close()
    
    async def _make_request(self, messages: List[Dict[str, str]], model: str = "llama-3.1-sonar-small-128k-online") -> Dict[str, Any]:
        """Make API request to Perplexity"""
        session = await self._get_session()
        
        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": 2048,
            "temperature": 0.2,
            "top_p": 0.9,
            "stream": False
        }
        
        try:
            async with session.post(self.BASE_URL, json=payload) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    error_text = await response.text()
                    raise Exception(f"API error {response.status}: {error_text}")
        
        except asyncio.TimeoutError:
            raise Exception("Request timeout")
        except Exception as e:
            raise Exception(f"Request failed: {str(e)}")
    
    async def research_stock_sentiment(self, symbol: str) -> Dict[str, Any]:
        """
        Research recent sentiment and news for a stock.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Dict with sentiment analysis
        """
        try:
            messages = [
                {
                    "role": "system",
                    "content": "You are a financial research analyst. Provide comprehensive, factual analysis of recent stock news and market sentiment."
                },
                {
                    "role": "user",
                    "content": f"""
                    Analyze the recent news sentiment and market outlook for {symbol} stock. Focus on:
                    
                    1. Recent news headlines and their sentiment (positive/negative/neutral)
                    2. Key events or announcements affecting the stock
                    3. Analyst opinions and rating changes
                    4. Market conditions affecting the sector
                    5. Overall sentiment score (1-10, where 1=very negative, 10=very positive)
                    
                    Provide factual, data-driven analysis based on recent information.
                    """
                }
            ]
            
            response = await self._make_request(messages)
            content = response["choices"][0]["message"]["content"]
            
            return {
                "symbol": symbol,
                "sentiment_analysis": content,
                "model_used": response.get("model"),
                "timestamp": datetime.now().isoformat(),
                "success": True
            }
        
        except Exception as e:
            return {
                "symbol": symbol,
                "success": False,
                "error": str(e)
            }
    
    async def research_market_trends(self, symbols: List[str], sector: Optional[str] = None) -> Dict[str, Any]:
        """
        Research broader market trends affecting multiple stocks.
        
        Args:
            symbols: List of stock symbols
            sector: Optional sector focus
            
        Returns:
            Dict with market trend analysis
        """
        try:
            symbols_str = ", ".join(symbols)
            sector_context = f" in the {sector} sector" if sector else ""
            
            messages = [
                {
                    "role": "system",
                    "content": "You are a market research analyst specializing in sector trends and market analysis."
                },
                {
                    "role": "user",
                    "content": f"""
                    Analyze current market trends and conditions affecting these stocks: {symbols_str}{sector_context}.
                    
                    Focus on:
                    1. Overall market sentiment and direction
                    2. Sector-specific trends and challenges
                    3. Economic factors affecting these companies
                    4. Competitive landscape changes
                    5. Regulatory or policy impacts
                    6. Technical market indicators
                    
                    Provide insights that would help assess investment risk and opportunity.
                    """
                }
            ]
            
            response = await self._make_request(messages)
            content = response["choices"][0]["message"]["content"]
            
            return {
                "symbols": symbols,
                "sector": sector,
                "market_analysis": content,
                "model_used": response.get("model"),
                "timestamp": datetime.now().isoformat(),
                "success": True
            }
        
        except Exception as e:
            return {
                "symbols": symbols,
                "success": False,
                "error": str(e)
            }
    
    async def research_company_fundamentals(self, symbol: str, company_name: str) -> Dict[str, Any]:
        """
        Research company fundamentals and business outlook.
        
        Args:
            symbol: Stock symbol
            company_name: Company name
            
        Returns:
            Dict with fundamental analysis
        """
        try:
            messages = [
                {
                    "role": "system",
                    "content": "You are a fundamental analysis expert specializing in company research and valuation."
                },
                {
                    "role": "user",
                    "content": f"""
                    Provide a comprehensive fundamental analysis of {company_name} ({symbol}). Include:
                    
                    1. Business model and competitive advantages
                    2. Recent financial performance and key metrics
                    3. Growth prospects and strategic initiatives
                    4. Key risks and challenges
                    5. Industry position and market share
                    6. Management quality and corporate governance
                    7. Valuation assessment (overvalued/undervalued/fair)
                    
                    Focus on factors that would influence long-term investment decisions.
                    """
                }
            ]
            
            response = await self._make_request(messages)
            content = response["choices"][0]["message"]["content"]
            
            return {
                "symbol": symbol,
                "company_name": company_name,
                "fundamental_analysis": content,
                "model_used": response.get("model"),
                "timestamp": datetime.now().isoformat(),
                "success": True
            }
        
        except Exception as e:
            return {
                "symbol": symbol,
                "success": False,
                "error": str(e)
            }
    
    async def research_portfolio_themes(self, holdings: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Research themes and correlations in a portfolio.
        
        Args:
            holdings: List of portfolio holdings with symbol and other data
            
        Returns:
            Dict with portfolio theme analysis
        """
        try:
            symbols = [holding.get("symbol", "") for holding in holdings]
            symbols_str = ", ".join(symbols)
            
            messages = [
                {
                    "role": "system",
                    "content": "You are a portfolio strategist specializing in thematic investing and correlation analysis."
                },
                {
                    "role": "user",
                    "content": f"""
                    Analyze this stock portfolio for themes, correlations, and risks: {symbols_str}
                    
                    Provide analysis on:
                    1. Common themes and sectors represented
                    2. Geographic and market exposure
                    3. Correlations between holdings (high/low correlation pairs)
                    4. Concentration risks and diversification gaps
                    5. Exposure to economic cycles and market volatility
                    6. Recommendations for better diversification
                    7. Emerging themes that could benefit/hurt this portfolio
                    
                    Focus on portfolio-level insights rather than individual stock analysis.
                    """
                }
            ]
            
            response = await self._make_request(messages)
            content = response["choices"][0]["message"]["content"]
            
            return {
                "portfolio_symbols": symbols,
                "holdings_count": len(holdings),
                "theme_analysis": content,
                "model_used": response.get("model"),
                "timestamp": datetime.now().isoformat(),
                "success": True
            }
        
        except Exception as e:
            return {
                "holdings_count": len(holdings),
                "success": False,
                "error": str(e)
            }
    
    async def research_economic_context(self, region: str = "US") -> Dict[str, Any]:
        """
        Research current economic context and market conditions.
        
        Args:
            region: Geographic region focus (US, Global, etc.)
            
        Returns:
            Dict with economic analysis
        """
        try:
            messages = [
                {
                    "role": "system",
                    "content": "You are a macroeconomic analyst specializing in market conditions and economic trends."
                },
                {
                    "role": "user",
                    "content": f"""
                    Provide a comprehensive overview of current economic conditions in the {region} market:
                    
                    1. Current economic indicators (GDP, inflation, unemployment, etc.)
                    2. Federal Reserve/central bank policy and interest rate environment
                    3. Market liquidity and credit conditions
                    4. Geopolitical factors affecting markets
                    5. Sector rotation trends and style preferences
                    6. Key economic events and data releases to watch
                    7. Overall risk-on vs risk-off sentiment
                    
                    Focus on factors most relevant to equity investors.
                    """
                }
            ]
            
            response = await self._make_request(messages)
            content = response["choices"][0]["message"]["content"]
            
            return {
                "region": region,
                "economic_analysis": content,
                "model_used": response.get("model"),
                "timestamp": datetime.now().isoformat(),
                "success": True
            }
        
        except Exception as e:
            return {
                "region": region,
                "success": False,
                "error": str(e)
            }


# Convenience functions
async def research_stock(symbol: str) -> Dict[str, Any]:
    """Research sentiment for a single stock"""
    tool = PerplexityTool()
    try:
        return await tool.research_stock_sentiment(symbol)
    finally:
        await tool.close()


async def research_portfolio(holdings: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Research portfolio themes and correlations"""
    tool = PerplexityTool()
    try:
        return await tool.research_portfolio_themes(holdings)
    finally:
        await tool.close()


async def research_market_context() -> Dict[str, Any]:
    """Research current market and economic context"""
    tool = PerplexityTool()
    try:
        return await tool.research_economic_context()
    finally:
        await tool.close()


# Export main classes and functions
__all__ = [
    "PerplexityTool",
    "research_stock",
    "research_portfolio", 
    "research_market_context"
]