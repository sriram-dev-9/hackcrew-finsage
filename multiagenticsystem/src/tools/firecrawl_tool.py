"""
Firecrawl API Integration Tool
Advanced web scraping and content extraction
"""
import asyncio
import aiohttp
from typing import Dict, Any, List, Optional, Union
from datetime import datetime
import re

from ..config import get_api_key, app_config


class FirecrawlTool:
    """Firecrawl web scraping and content extraction tool"""
    
    BASE_URL = "https://api.firecrawl.dev/v0"
    
    def __init__(self):
        self.api_key = get_api_key("firecrawl")
        if not self.api_key:
            raise ValueError("Firecrawl API key not found. Please set FIRECRAWL_API_KEY in .env")
        
        self.rate_limit = app_config.firecrawl_rate_limit if app_config else 100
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
    
    async def _make_request(self, endpoint: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Make API request to Firecrawl"""
        session = await self._get_session()
        url = f"{self.BASE_URL}/{endpoint}"
        
        try:
            async with session.post(url, json=payload) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    error_text = await response.text()
                    raise Exception(f"API error {response.status}: {error_text}")
        
        except asyncio.TimeoutError:
            raise Exception("Request timeout")
        except Exception as e:
            raise Exception(f"Request failed: {str(e)}")
    
    async def scrape_url(
        self, 
        url: str, 
        extract_main_content: bool = True,
        include_html: bool = False,
        wait_for: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Scrape a single URL and extract content.
        
        Args:
            url: URL to scrape
            extract_main_content: Whether to extract main content only
            include_html: Whether to include HTML in response
            wait_for: Time to wait before scraping (milliseconds)
            
        Returns:
            Dict with scraped content
        """
        try:
            payload = {
                "url": url,
                "extractorOptions": {
                    "mode": "markdown" if extract_main_content else "html"
                },
                "pageOptions": {
                    "includeHtml": include_html,
                    "onlyMainContent": extract_main_content,
                    "waitFor": wait_for
                }
            }
            
            response = await self._make_request("scrape", payload)
            
            return {
                "url": url,
                "content": response.get("data", {}).get("content", ""),
                "html": response.get("data", {}).get("html", "") if include_html else None,
                "metadata": response.get("data", {}).get("metadata", {}),
                "success": True,
                "timestamp": datetime.now().isoformat()
            }
        
        except Exception as e:
            return {
                "url": url,
                "success": False,
                "error": str(e)
            }
    
    async def search_and_scrape(
        self,
        query: str,
        num_results: int = 5,
        include_domains: Optional[List[str]] = None,
        exclude_domains: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Search for URLs and scrape the results.
        
        Args:
            query: Search query
            num_results: Number of results to return
            include_domains: Domains to include in search
            exclude_domains: Domains to exclude from search
            
        Returns:
            Dict with search and scrape results
        """
        try:
            payload = {
                "query": query,
                "pageOptions": {
                    "onlyMainContent": True
                },
                "searchOptions": {
                    "limit": num_results
                }
            }
            
            if include_domains:
                payload["searchOptions"]["includeDomains"] = include_domains
            
            if exclude_domains:
                payload["searchOptions"]["excludeDomains"] = exclude_domains
            
            response = await self._make_request("search", payload)
            
            # Process results
            results = []
            for item in response.get("data", []):
                results.append({
                    "url": item.get("url"),
                    "title": item.get("title"),
                    "content": item.get("content"),
                    "metadata": item.get("metadata", {})
                })
            
            return {
                "query": query,
                "num_results": len(results),
                "results": results,
                "success": True,
                "timestamp": datetime.now().isoformat()
            }
        
        except Exception as e:
            return {
                "query": query,
                "success": False,
                "error": str(e)
            }
    
    async def scrape_financial_news(self, symbol: str, days: int = 7) -> Dict[str, Any]:
        """
        Search and scrape recent financial news for a stock symbol.
        
        Args:
            symbol: Stock symbol
            days: Number of days to look back
            
        Returns:
            Dict with financial news content
        """
        try:
            # Search queries for financial news
            queries = [
                f"{symbol} stock news earnings",
                f"{symbol} financial results analysis",
                f"{symbol} stock price target analyst"
            ]
            
            all_results = []
            
            # Financial news domains to prioritize
            financial_domains = [
                "finance.yahoo.com",
                "marketwatch.com", 
                "cnbc.com",
                "bloomberg.com",
                "reuters.com",
                "seekingalpha.com",
                "fool.com",
                "benzinga.com"
            ]
            
            # Search each query
            for query in queries:
                try:
                    search_result = await self.search_and_scrape(
                        query=query,
                        num_results=3,
                        include_domains=financial_domains
                    )
                    
                    if search_result.get("success"):
                        all_results.extend(search_result.get("results", []))
                    
                    # Rate limiting
                    await asyncio.sleep(1)
                
                except Exception as query_error:
                    print(f"Error searching query '{query}': {query_error}")
                    continue
            
            # Filter and deduplicate results
            unique_results = []
            seen_urls = set()
            
            for result in all_results:
                url = result.get("url", "")
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    
                    # Filter for relevance
                    title = result.get("title", "").lower()
                    content = result.get("content", "").lower()
                    
                    if (symbol.lower() in title or symbol.lower() in content) and len(content) > 200:
                        unique_results.append(result)
            
            # Limit to most relevant results
            unique_results = unique_results[:10]
            
            return {
                "symbol": symbol,
                "search_period_days": days,
                "total_articles": len(unique_results),
                "articles": unique_results,
                "success": True,
                "timestamp": datetime.now().isoformat()
            }
        
        except Exception as e:
            return {
                "symbol": symbol,
                "success": False,
                "error": str(e)
            }
    
    async def scrape_analyst_reports(self, symbol: str) -> Dict[str, Any]:
        """
        Search and scrape analyst reports and ratings for a stock.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Dict with analyst report content
        """
        try:
            # Search for analyst reports and ratings
            queries = [
                f"{symbol} analyst rating upgrade downgrade",
                f"{symbol} price target analyst report",
                f"{symbol} buy sell hold recommendation"
            ]
            
            analyst_domains = [
                "seekingalpha.com",
                "tipranks.com",
                "zacks.com",
                "morningstar.com",
                "marketwatch.com",
                "finance.yahoo.com"
            ]
            
            all_results = []
            
            for query in queries:
                try:
                    search_result = await self.search_and_scrape(
                        query=query,
                        num_results=2,
                        include_domains=analyst_domains
                    )
                    
                    if search_result.get("success"):
                        all_results.extend(search_result.get("results", []))
                    
                    await asyncio.sleep(1)
                
                except Exception as query_error:
                    continue
            
            # Process and filter results
            relevant_results = []
            for result in all_results:
                title = result.get("title", "").lower()
                content = result.get("content", "").lower()
                
                # Look for analyst-related keywords
                analyst_keywords = ["rating", "target", "analyst", "upgrade", "downgrade", "buy", "sell", "hold"]
                
                if (symbol.lower() in title or symbol.lower() in content) and \
                   any(keyword in title or keyword in content for keyword in analyst_keywords):
                    relevant_results.append(result)
            
            return {
                "symbol": symbol,
                "total_reports": len(relevant_results),
                "analyst_reports": relevant_results[:5],  # Limit to top 5
                "success": True,
                "timestamp": datetime.now().isoformat()
            }
        
        except Exception as e:
            return {
                "symbol": symbol,
                "success": False,
                "error": str(e)
            }
    
    async def scrape_company_websites(self, symbols: List[str]) -> Dict[str, Any]:
        """
        Scrape company investor relations pages for multiple symbols.
        
        Args:
            symbols: List of stock symbols
            
        Returns:
            Dict with company website content
        """
        results = {}
        
        for symbol in symbols:
            try:
                # Search for company investor relations page
                search_result = await self.search_and_scrape(
                    query=f"{symbol} investor relations earnings press release",
                    num_results=2
                )
                
                if search_result.get("success"):
                    results[symbol] = {
                        "success": True,
                        "ir_content": search_result.get("results", [])
                    }
                else:
                    results[symbol] = {
                        "success": False,
                        "error": "No investor relations content found"
                    }
                
                # Rate limiting between symbols
                await asyncio.sleep(2)
            
            except Exception as e:
                results[symbol] = {
                    "success": False,
                    "error": str(e)
                }
        
        return {
            "symbols": symbols,
            "company_data": results,
            "timestamp": datetime.now().isoformat()
        }


# Convenience functions
async def scrape_stock_news(symbol: str) -> Dict[str, Any]:
    """Scrape recent news for a stock symbol"""
    tool = FirecrawlTool()
    try:
        return await tool.scrape_financial_news(symbol)
    finally:
        await tool.close()


async def scrape_url_content(url: str) -> Dict[str, Any]:
    """Scrape content from a single URL"""
    tool = FirecrawlTool()
    try:
        return await tool.scrape_url(url)
    finally:
        await tool.close()


async def search_financial_content(query: str, num_results: int = 5) -> Dict[str, Any]:
    """Search and scrape financial content"""
    tool = FirecrawlTool()
    try:
        return await tool.search_and_scrape(query, num_results)
    finally:
        await tool.close()


# Export main classes and functions
__all__ = [
    "FirecrawlTool",
    "scrape_stock_news",
    "scrape_url_content",
    "search_financial_content"
]