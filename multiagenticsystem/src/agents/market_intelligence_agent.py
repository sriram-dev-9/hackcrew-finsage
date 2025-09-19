"""
Market Intelligence Agent
Collects live market data using Finnhub and Yahoo Finance APIs
"""
import asyncio
from typing import Dict, Any, List
from datetime import datetime
import pandas as pd

from ..workflows.state import (
    PortfolioAnalysisState,
    AgentResult,
    AgentStatus, 
    add_agent_result,
    update_step,
    increment_api_calls,
    calculate_portfolio_metrics
)
from ..tools import FinnhubTool, YFinanceTool
from ..config import get_portfolio_model


async def market_intelligence_agent_node(state: PortfolioAnalysisState) -> PortfolioAnalysisState:
    """
    Market Intelligence Agent - collects comprehensive market data
    
    Responsibilities:
    1. Get real-time quotes from Finnhub
    2. Get historical data from Yahoo Finance  
    3. Get company profiles and fundamentals
    4. Calculate current portfolio values
    5. Provide market context data for other agents
    """
    start_time = datetime.now()
    agent_name = "market_intelligence"
    errors = []
    warnings = []
    
    try:
        print(f"📈 Starting Market Intelligence Agent...")
        
        # Update workflow step
        state = update_step(state, "market_intelligence_processing")
        
        # Get validated symbols from portfolio data agent
        portfolio_data = state.get("portfolio_data_results", {})
        symbols = portfolio_data.get("symbols_list", [])
        
        print(f"DEBUG: Portfolio data keys: {list(portfolio_data.keys())}")
        print(f"DEBUG: Found symbols: {symbols}")
        
        if not symbols:
            raise ValueError("No symbols found from portfolio data agent")
        
        print(f"   🎯 Collecting data for {len(symbols)} symbols: {', '.join(symbols)}")
        
        # Initialize tools
        finnhub_tool = FinnhubTool()
        yfinance_tool = YFinanceTool()
        
        try:
            # Collect market data in parallel
            tasks = [
                collect_symbol_data(finnhub_tool, yfinance_tool, symbol, state)
                for symbol in symbols
            ]
            
            symbol_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Process results
            market_data = {}
            successful_symbols = []
            failed_symbols = []
            
            for i, result in enumerate(symbol_results):
                symbol = symbols[i]
                
                if isinstance(result, Exception):
                    errors.append(f"Failed to collect data for {symbol}: {str(result)}")
                    failed_symbols.append(symbol)
                elif result.get("success"):
                    market_data[symbol] = result["data"]
                    successful_symbols.append(symbol)
                else:
                    errors.append(f"Data collection failed for {symbol}: {result.get('error', 'Unknown error')}")
                    failed_symbols.append(symbol)
            
            if not successful_symbols:
                raise ValueError("Failed to collect data for any symbols")
            
            # Update portfolio holdings with current prices
            holdings = state.get("portfolio_holdings", [])
            total_portfolio_value = 0.0
            
            for holding in holdings:
                symbol = holding.symbol
                if symbol in market_data:
                    symbol_data = market_data[symbol]
                    current_price = symbol_data.get("current_price")
                    
                    if current_price:
                        holding.current_price = current_price
                        holding.market_value = holding.quantity * current_price
                        cost_basis = holding.quantity * holding.average_price
                        holding.total_return = holding.market_value - cost_basis
                        if cost_basis > 0:
                            holding.total_return_percentage = (holding.total_return / cost_basis) * 100
                        
                        total_portfolio_value += holding.market_value
                        
                        # Add sector info if available
                        if symbol_data.get("sector"):
                            holding.sector = symbol_data["sector"]
                        if symbol_data.get("market_cap"):
                            holding.market_cap = symbol_data["market_cap"]
            
            # Update state with new portfolio value
            state["total_portfolio_value"] = total_portfolio_value
            state = calculate_portfolio_metrics(state)
            
            # Calculate portfolio statistics
            portfolio_stats = calculate_portfolio_statistics(holdings, market_data)
            
            # Market context analysis
            market_context = analyze_market_context(market_data, successful_symbols)
            
            # Prepare comprehensive market intelligence data
            agent_data = {
                "symbols_processed": successful_symbols,
                "symbols_failed": failed_symbols,
                "market_data": market_data,
                "portfolio_value": total_portfolio_value,
                "portfolio_statistics": portfolio_stats,
                "market_context": market_context,
                "data_freshness": datetime.now().isoformat(),
                "api_calls_made": len(symbols) * 6  # Estimate of API calls
            }
            
            # Update API call counter
            state = increment_api_calls(state, "finnhub", len(symbols) * 3)
            state = increment_api_calls(state, "yahoo_finance", len(symbols) * 3)
            
            if failed_symbols:
                warnings.append(f"Failed to collect data for {len(failed_symbols)} symbols: {', '.join(failed_symbols)}")
            
        finally:
            # Clean up tools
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
        state["market_intelligence_results"] = agent_data
        state["market_data"] = market_data
        
        # Update workflow step
        state = update_step(state, "market_intelligence_complete")
        
        print(f"✅ Market Intelligence Agent completed successfully")
        print(f"   📊 Collected data for {len(successful_symbols)}/{len(symbols)} symbols")
        print(f"   💰 Portfolio value: ${total_portfolio_value:,.2f}")
        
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
        state = update_step(state, "market_intelligence_failed")
        
        print(f"❌ Market Intelligence Agent failed: {str(e)}")
        
        return state


async def collect_symbol_data(
    finnhub_tool: FinnhubTool, 
    yfinance_tool: YFinanceTool, 
    symbol: str, 
    state: PortfolioAnalysisState
) -> Dict[str, Any]:
    """Collect comprehensive data for a single symbol"""
    try:
        # Get data from both sources in parallel
        finnhub_tasks = [
            finnhub_tool.get_quote(symbol),
            finnhub_tool.get_company_profile(symbol),
            finnhub_tool.get_basic_financials(symbol)
        ]
        
        yfinance_tasks = [
            yfinance_tool.get_historical_data(symbol, "1y"),
            yfinance_tool.get_company_info(symbol)
        ]
        
        finnhub_results = await asyncio.gather(*finnhub_tasks, return_exceptions=True)
        yfinance_results = await asyncio.gather(*yfinance_tasks, return_exceptions=True)
        
        # Extract data safely
        quote_data = finnhub_results[0] if not isinstance(finnhub_results[0], Exception) else {}
        profile_data = finnhub_results[1] if not isinstance(finnhub_results[1], Exception) else {}
        financials_data = finnhub_results[2] if not isinstance(finnhub_results[2], Exception) else {}
        
        historical_data = yfinance_results[0] if not isinstance(yfinance_results[0], Exception) else {}
        company_data = yfinance_results[1] if not isinstance(yfinance_results[1], Exception) else {}
        
        # Combine data from both sources
        combined_data = {
            "symbol": symbol,
            "current_price": quote_data.get("current_price") or 0,
            "change": quote_data.get("change") or 0,
            "percent_change": quote_data.get("percent_change") or 0,
            "volume": quote_data.get("volume") or 0,
            "high": quote_data.get("high") or 0,
            "low": quote_data.get("low") or 0,
            "open": quote_data.get("open") or 0,
            "previous_close": quote_data.get("previous_close") or 0,
            
            # Company information
            "company_name": profile_data.get("name") or company_data.get("company_name") or symbol,
            "sector": company_data.get("sector") or profile_data.get("industry"),
            "industry": company_data.get("industry"),
            "country": profile_data.get("country") or company_data.get("country"),
            "market_cap": profile_data.get("market_cap") or company_data.get("market_cap"),
            "exchange": profile_data.get("exchange") or company_data.get("exchange"),
            
            # Financial metrics
            "pe_ratio": financials_data.get("pe_ratio") or company_data.get("pe_ratio"),
            "pb_ratio": financials_data.get("pb_ratio") or company_data.get("price_to_book"),
            "dividend_yield": financials_data.get("dividend_yield") or company_data.get("dividend_yield"),
            "beta": financials_data.get("beta") or company_data.get("beta"),
            "52_week_high": financials_data.get("52_week_high") or company_data.get("52_week_high"),
            "52_week_low": financials_data.get("52_week_low") or company_data.get("52_week_low"),
            
            # Historical data
            "historical_volatility": historical_data.get("statistics", {}).get("volatility"),
            "price_change_1d": historical_data.get("statistics", {}).get("price_change_1d"),
            
            # Data sources
            "finnhub_success": quote_data.get("success", False),
            "yfinance_success": historical_data.get("success", False)
        }
        
        return {
            "success": True,
            "symbol": symbol,
            "data": combined_data
        }
        
    except Exception as e:
        return {
            "success": False,
            "symbol": symbol,
            "error": str(e)
        }


def calculate_portfolio_statistics(holdings: List, market_data: Dict[str, Any]) -> Dict[str, Any]:
    """Calculate portfolio-level statistics"""
    try:
        total_value = sum(h.market_value for h in holdings if h.market_value)
        total_return = sum(h.total_return for h in holdings if h.total_return)
        
        # Sector allocation
        sectors = {}
        for holding in holdings:
            if holding.sector and holding.market_value:
                sector = holding.sector
                if sector not in sectors:
                    sectors[sector] = 0
                sectors[sector] += holding.market_value
        
        sector_allocation = {
            sector: (value / total_value * 100) if total_value > 0 else 0
            for sector, value in sectors.items()
        }
        
        # Performance metrics
        total_return_pct = (total_return / (total_value - total_return) * 100) if (total_value - total_return) > 0 else 0
        
        # Diversification metrics
        largest_position = max(holdings, key=lambda h: h.market_value or 0)
        largest_position_pct = (largest_position.market_value / total_value * 100) if total_value > 0 else 0
        
        return {
            "total_portfolio_value": total_value,
            "total_return_dollar": total_return,
            "total_return_percentage": total_return_pct,
            "largest_position": {
                "symbol": largest_position.symbol,
                "percentage": largest_position_pct
            },
            "sector_allocation": sector_allocation,
            "number_of_holdings": len(holdings),
            "number_of_sectors": len(sectors)
        }
        
    except Exception as e:
        return {"error": str(e)}


def analyze_market_context(market_data: Dict[str, Any], symbols: List[str]) -> Dict[str, Any]:
    """Analyze overall market context from collected data"""
    try:
        # Aggregate market metrics
        price_changes = []
        volumes = []
        betas = []
        
        for symbol in symbols:
            data = market_data.get(symbol, {})
            
            if data.get("percent_change"):
                price_changes.append(data["percent_change"])
            if data.get("volume"):
                volumes.append(data["volume"])
            if data.get("beta"):
                betas.append(data["beta"])
        
        # Calculate market sentiment indicators
        avg_change = sum(price_changes) / len(price_changes) if price_changes else 0
        positive_movers = len([p for p in price_changes if p > 0])
        negative_movers = len([p for p in price_changes if p < 0])
        
        market_sentiment = "neutral"
        if avg_change > 1:
            market_sentiment = "bullish"
        elif avg_change < -1:
            market_sentiment = "bearish"
        
        return {
            "average_price_change": avg_change,
            "positive_movers": positive_movers,
            "negative_movers": negative_movers,
            "market_sentiment": market_sentiment,
            "average_beta": sum(betas) / len(betas) if betas else 1.0,
            "total_symbols_analyzed": len(symbols)
        }
        
    except Exception as e:
        return {"error": str(e)}


# Export the agent function
__all__ = ["market_intelligence_agent_node"]