"""
Finnhub API Integration Tool
Advanced market data collection using Finnhub API
"""
import asyncio
import aiohttp
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import pandas as pd

from ..config import get_api_key, app_config


class FinnhubTool:
    """Advanced Finnhub API client for comprehensive market data"""
    
    BASE_URL = "https://finnhub.io/api/v1"
    
    def __init__(self):
        self.api_key = get_api_key("finnhub")
        if not self.api_key:
            raise ValueError("Finnhub API key not found. Please set FINNHUB_API_KEY in .env")
        
        self.rate_limit = app_config.finnhub_rate_limit if app_config else 60
        self._session = None
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session"""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=30)
            self._session = aiohttp.ClientSession(timeout=timeout)
        return self._session
    
    async def close(self):
        """Close the session"""
        if self._session and not self._session.closed:
            await self._session.close()
    
    async def _make_request(self, endpoint: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """Make API request with error handling"""
        if params is None:
            params = {}
        
        params['token'] = self.api_key
        
        session = await self._get_session()
        url = f"{self.BASE_URL}/{endpoint}"
        
        try:
            async with session.get(url, params=params) as response:
                if response.status == 200:
                    return await response.json()
                elif response.status == 429:
                    raise Exception("Rate limit exceeded")
                else:
                    error_text = await response.text()
                    raise Exception(f"API error {response.status}: {error_text}")
        
        except asyncio.TimeoutError:
            raise Exception("Request timeout")
        except Exception as e:
            raise Exception(f"Request failed: {str(e)}")
    
    async def get_quote(self, symbol: str) -> Dict[str, Any]:
        """
        Get real-time quote for a symbol.
        
        Args:
            symbol: Stock symbol (e.g., 'AAPL')
            
        Returns:
            Dict with quote data
        """
        try:
            data = await self._make_request("quote", {"symbol": symbol})
            
            return {
                "symbol": symbol,
                "current_price": data.get("c"),
                "change": data.get("d"),
                "percent_change": data.get("dp"),
                "high": data.get("h"),
                "low": data.get("l"),
                "open": data.get("o"),
                "previous_close": data.get("pc"),
                "timestamp": data.get("t"),
                "success": True
            }
        
        except Exception as e:
            return {
                "symbol": symbol,
                "success": False,
                "error": str(e)
            }
    
    async def get_company_profile(self, symbol: str) -> Dict[str, Any]:
        """
        Get company profile and basic information.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Dict with company profile data
        """
        try:
            data = await self._make_request("stock/profile2", {"symbol": symbol})
            
            return {
                "symbol": symbol,
                "name": data.get("name"),
                "country": data.get("country"),
                "currency": data.get("currency"),
                "exchange": data.get("exchange"),
                "industry": data.get("finnhubIndustry"),
                "market_cap": data.get("marketCapitalization"),
                "shares_outstanding": data.get("shareOutstanding"),
                "logo": data.get("logo"),
                "weburl": data.get("weburl"),
                "ipo": data.get("ipo"),
                "success": True
            }
        
        except Exception as e:
            return {
                "symbol": symbol,
                "success": False,
                "error": str(e)
            }
    
    async def get_company_news(self, symbol: str, days: int = 7) -> Dict[str, Any]:
        """
        Get recent company news.
        
        Args:
            symbol: Stock symbol
            days: Number of days to look back
            
        Returns:
            Dict with news data
        """
        try:
            to_date = datetime.now()
            from_date = to_date - timedelta(days=days)
            
            params = {
                "symbol": symbol,
                "from": from_date.strftime("%Y-%m-%d"),
                "to": to_date.strftime("%Y-%m-%d")
            }
            
            data = await self._make_request("company-news", params)
            
            # Process news items
            news_items = []
            for item in data[:10]:  # Limit to 10 most recent
                news_items.append({
                    "headline": item.get("headline"),
                    "summary": item.get("summary"),
                    "url": item.get("url"),
                    "source": item.get("source"),
                    "datetime": item.get("datetime"),
                    "sentiment": item.get("sentiment")
                })
            
            return {
                "symbol": symbol,
                "news_count": len(news_items),
                "news_items": news_items,
                "success": True
            }
        
        except Exception as e:
            return {
                "symbol": symbol,
                "success": False,
                "error": str(e)
            }
    
    async def get_basic_financials(self, symbol: str) -> Dict[str, Any]:
        """
        Get basic financial metrics.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Dict with financial data
        """
        try:
            params = {
                "symbol": symbol,
                "metric": "all"
            }
            
            data = await self._make_request("stock/metric", params)
            metrics = data.get("metric", {})
            
            return {
                "symbol": symbol,
                "pe_ratio": metrics.get("peBasicExclExtraTTM"),
                "pb_ratio": metrics.get("pbQuarterly"),
                "debt_to_equity": metrics.get("totalDebt/totalEquityQuarterly"),
                "roe": metrics.get("roeRfy"),
                "roa": metrics.get("roaRfy"),
                "gross_margin": metrics.get("grossMarginTTM"),
                "operating_margin": metrics.get("operatingMarginTTM"),
                "profit_margin": metrics.get("netProfitMarginTTM"),
                "dividend_yield": metrics.get("dividendYieldIndicatedAnnual"),
                "beta": metrics.get("beta"),
                "52_week_high": metrics.get("52WeekHigh"),
                "52_week_low": metrics.get("52WeekLow"),
                "success": True
            }
        
        except Exception as e:
            return {
                "symbol": symbol,
                "success": False,
                "error": str(e)
            }
    
    async def get_recommendation_trends(self, symbol: str) -> Dict[str, Any]:
        """
        Get analyst recommendation trends.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Dict with recommendation data
        """
        try:
            data = await self._make_request("stock/recommendation", {"symbol": symbol})
            
            if data:
                latest = data[0]  # Most recent recommendations
                return {
                    "symbol": symbol,
                    "strong_buy": latest.get("strongBuy", 0),
                    "buy": latest.get("buy", 0),
                    "hold": latest.get("hold", 0),
                    "sell": latest.get("sell", 0),
                    "strong_sell": latest.get("strongSell", 0),
                    "period": latest.get("period"),
                    "success": True
                }
            else:
                return {
                    "symbol": symbol,
                    "success": False,
                    "error": "No recommendation data available"
                }
        
        except Exception as e:
            return {
                "symbol": symbol,
                "success": False,
                "error": str(e)
            }
    
    async def get_price_target(self, symbol: str) -> Dict[str, Any]:
        """
        Get analyst price targets.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Dict with price target data
        """
        try:
            data = await self._make_request("stock/price-target", {"symbol": symbol})
            
            return {
                "symbol": symbol,
                "target_high": data.get("targetHigh"),
                "target_low": data.get("targetLow"),
                "target_mean": data.get("targetMean"),
                "target_median": data.get("targetMedian"),
                "last_updated": data.get("lastUpdated"),
                "success": True
            }
        
        except Exception as e:
            return {
                "symbol": symbol,
                "success": False,
                "error": str(e)
            }
    
    async def get_comprehensive_data(self, symbols: List[str]) -> Dict[str, Any]:
        """
        Get comprehensive market data for multiple symbols.
        
        Args:
            symbols: List of stock symbols
            
        Returns:
            Dict with comprehensive data for all symbols
        """
        results = {}
        
        # Create tasks for parallel execution
        tasks = []
        for symbol in symbols:
            tasks.extend([
                self.get_quote(symbol),
                self.get_company_profile(symbol),
                self.get_basic_financials(symbol),
                self.get_recommendation_trends(symbol),
                self.get_price_target(symbol),
                self.get_company_news(symbol)
            ])
        
        # Execute all requests in parallel with rate limiting
        semaphore = asyncio.Semaphore(5)  # Limit concurrent requests
        
        async def limited_task(task):
            async with semaphore:
                return await task
        
        try:
            responses = await asyncio.gather(*[limited_task(task) for task in tasks])
            
            # Group responses by symbol
            for i, symbol in enumerate(symbols):
                base_idx = i * 6
                results[symbol] = {
                    "quote": responses[base_idx],
                    "profile": responses[base_idx + 1],
                    "financials": responses[base_idx + 2],
                    "recommendations": responses[base_idx + 3],
                    "price_target": responses[base_idx + 4],
                    "news": responses[base_idx + 5]
                }
            
            return {
                "success": True,
                "symbols": symbols,
                "data": results,
                "timestamp": datetime.now().isoformat()
            }
        
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "symbols": symbols
            }


# Convenience functions
async def get_market_data(symbols: List[str]) -> Dict[str, Any]:
    """Get comprehensive market data for symbols"""
    tool = FinnhubTool()
    try:
        return await tool.get_comprehensive_data(symbols)
    finally:
        await tool.close()


async def get_single_quote(symbol: str) -> Dict[str, Any]:
    """Get single symbol quote"""
    tool = FinnhubTool()
    try:
        return await tool.get_quote(symbol)
    finally:
        await tool.close()


# Export main classes and functions
__all__ = [
    "FinnhubTool",
    "get_market_data",
    "get_single_quote"
]