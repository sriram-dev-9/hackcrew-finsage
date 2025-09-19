"""
Tools module initialization
External API integrations and analysis tools
"""

# Market data tools
from .finnhub_tool import FinnhubTool, get_market_data, get_single_quote
from .yfinance_tool import YFinanceTool, get_historical_data, get_company_info, get_yahoo_data

# Research and news tools
from .perplexity_tool import PerplexityTool, research_stock, research_portfolio, research_market_context
from .firecrawl_tool import FirecrawlTool, scrape_stock_news, scrape_url_content, search_financial_content

# Technical analysis tools
from .technical_analysis import TechnicalAnalysisTool, analyze_stock_technically

__all__ = [
    # Finnhub
    "FinnhubTool",
    "get_market_data", 
    "get_single_quote",
    
    # Yahoo Finance
    "YFinanceTool",
    "get_historical_data",
    "get_company_info", 
    "get_yahoo_data",
    
    # Perplexity
    "PerplexityTool",
    "research_stock",
    "research_portfolio",
    "research_market_context",
    
    # Firecrawl
    "FirecrawlTool", 
    "scrape_stock_news",
    "scrape_url_content",
    "search_financial_content",
    
    # Technical Analysis
    "TechnicalAnalysisTool",
    "analyze_stock_technically"
]