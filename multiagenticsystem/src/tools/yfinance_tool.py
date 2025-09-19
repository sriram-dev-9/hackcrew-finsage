"""
Yahoo Finance Integration Tool
Historical data and additional market information
"""
import yfinance as yf
import pandas as pd
import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import numpy as np


class YFinanceTool:
    """Yahoo Finance data collection and analysis tool"""
    
    def __init__(self):
        pass
    
    async def close(self):
        """Close any resources (compatibility method)"""
        pass
    
    async def get_historical_data(
        self, 
        symbol: str, 
        period: str = "1y",
        interval: str = "1d"
    ) -> Dict[str, Any]:
        """
        Get historical price data for a symbol.
        
        Args:
            symbol: Stock symbol
            period: Data period (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max)
            interval: Data interval (1m, 2m, 5m, 15m, 30m, 60m, 90m, 1h, 1d, 5d, 1wk, 1mo, 3mo)
            
        Returns:
            Dict with historical data
        """
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period=period, interval=interval)
            
            if hist.empty:
                return {
                    "symbol": symbol,
                    "success": False,
                    "error": "No historical data available"
                }
            
            # Convert to records for JSON serialization
            data_records = []
            for index, row in hist.iterrows():
                data_records.append({
                    "date": index.strftime("%Y-%m-%d"),
                    "open": float(row["Open"]),
                    "high": float(row["High"]),
                    "low": float(row["Low"]),
                    "close": float(row["Close"]),
                    "volume": int(row["Volume"]) if not pd.isna(row["Volume"]) else 0
                })
            
            # Calculate basic statistics
            closes = hist["Close"].values
            returns = np.diff(closes) / closes[:-1]
            
            stats = {
                "latest_price": float(closes[-1]),
                "price_change_1d": float(closes[-1] - closes[-2]) if len(closes) > 1 else 0,
                "price_change_percent_1d": float((closes[-1] - closes[-2]) / closes[-2] * 100) if len(closes) > 1 else 0,
                "volatility": float(np.std(returns) * np.sqrt(252)),  # Annualized volatility
                "max_price": float(np.max(closes)),
                "min_price": float(np.min(closes)),
                "average_volume": float(np.mean(hist["Volume"].values)),
                "data_points": len(data_records)
            }
            
            return {
                "symbol": symbol,
                "period": period,
                "interval": interval,
                "data": data_records,
                "statistics": stats,
                "success": True
            }
        
        except Exception as e:
            return {
                "symbol": symbol,
                "success": False,
                "error": str(e)
            }
    
    async def get_company_info(self, symbol: str) -> Dict[str, Any]:
        """
        Get comprehensive company information.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Dict with company information
        """
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            
            # Extract key information with fallbacks
            company_data = {
                "symbol": symbol,
                "company_name": info.get("longName", info.get("shortName", symbol)),
                "sector": info.get("sector"),
                "industry": info.get("industry"),
                "country": info.get("country"),
                "currency": info.get("currency"),
                "exchange": info.get("exchange"),
                "market_cap": info.get("marketCap"),
                "enterprise_value": info.get("enterpriseValue"),
                "shares_outstanding": info.get("sharesOutstanding"),
                "float_shares": info.get("floatShares"),
                "pe_ratio": info.get("trailingPE"),
                "forward_pe": info.get("forwardPE"),
                "peg_ratio": info.get("pegRatio"),
                "price_to_book": info.get("priceToBook"),
                "price_to_sales": info.get("priceToSalesTrailing12Months"),
                "enterprise_to_revenue": info.get("enterpriseToRevenue"),
                "enterprise_to_ebitda": info.get("enterpriseToEbitda"),
                "profit_margins": info.get("profitMargins"),
                "gross_margins": info.get("grossMargins"),
                "operating_margins": info.get("operatingMargins"),
                "roe": info.get("returnOnEquity"),
                "roa": info.get("returnOnAssets"),
                "debt_to_equity": info.get("debtToEquity"),
                "current_ratio": info.get("currentRatio"),
                "quick_ratio": info.get("quickRatio"),
                "dividend_yield": info.get("dividendYield"),
                "payout_ratio": info.get("payoutRatio"),
                "beta": info.get("beta"),
                "52_week_high": info.get("fiftyTwoWeekHigh"),
                "52_week_low": info.get("fiftyTwoWeekLow"),
                "50_day_average": info.get("fiftyDayAverage"),
                "200_day_average": info.get("twoHundredDayAverage"),
                "volume": info.get("volume"),
                "average_volume": info.get("averageVolume"),
                "average_volume_10days": info.get("averageVolume10days"),
                "business_summary": info.get("longBusinessSummary"),
                "website": info.get("website"),
                "employees": info.get("fullTimeEmployees"),
                "success": True
            }
            
            return company_data
        
        except Exception as e:
            return {
                "symbol": symbol,
                "success": False,
                "error": str(e)
            }
    
    async def get_financial_data(self, symbol: str) -> Dict[str, Any]:
        """
        Get financial statements data.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Dict with financial data
        """
        try:
            ticker = yf.Ticker(symbol)
            
            # Get financial statements
            income_stmt = ticker.financials
            balance_sheet = ticker.balance_sheet
            cash_flow = ticker.cashflow
            
            # Extract key metrics
            financial_data = {
                "symbol": symbol,
                "currency": ticker.info.get("currency", "USD"),
                "success": True
            }
            
            # Income statement metrics (latest year)
            if not income_stmt.empty:
                latest_income = income_stmt.iloc[:, 0]  # Most recent year
                financial_data.update({
                    "total_revenue": self._safe_extract(latest_income, "Total Revenue"),
                    "gross_profit": self._safe_extract(latest_income, "Gross Profit"),
                    "operating_income": self._safe_extract(latest_income, "Operating Income"),
                    "net_income": self._safe_extract(latest_income, "Net Income"),
                    "ebitda": self._safe_extract(latest_income, "EBITDA"),
                })
            
            # Balance sheet metrics (latest quarter)
            if not balance_sheet.empty:
                latest_balance = balance_sheet.iloc[:, 0]  # Most recent quarter
                financial_data.update({
                    "total_assets": self._safe_extract(latest_balance, "Total Assets"),
                    "total_debt": self._safe_extract(latest_balance, "Total Debt"),
                    "cash_and_equivalents": self._safe_extract(latest_balance, "Cash And Cash Equivalents"),
                    "total_stockholder_equity": self._safe_extract(latest_balance, "Total Stockholder Equity"),
                })
            
            # Cash flow metrics (latest year)
            if not cash_flow.empty:
                latest_cash_flow = cash_flow.iloc[:, 0]  # Most recent year
                financial_data.update({
                    "operating_cash_flow": self._safe_extract(latest_cash_flow, "Operating Cash Flow"),
                    "free_cash_flow": self._safe_extract(latest_cash_flow, "Free Cash Flow"),
                    "capital_expenditures": self._safe_extract(latest_cash_flow, "Capital Expenditures"),
                })
            
            return financial_data
        
        except Exception as e:
            return {
                "symbol": symbol,
                "success": False,
                "error": str(e)
            }
    
    def _safe_extract(self, series: pd.Series, key: str) -> Optional[float]:
        """Safely extract value from pandas series"""
        try:
            if key in series.index:
                value = series[key]
                return float(value) if not pd.isna(value) else None
            return None
        except:
            return None
    
    async def get_options_data(self, symbol: str) -> Dict[str, Any]:
        """
        Get options data for a symbol.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Dict with options data
        """
        try:
            ticker = yf.Ticker(symbol)
            
            # Get options expiration dates
            expirations = ticker.options
            
            if not expirations:
                return {
                    "symbol": symbol,
                    "success": False,
                    "error": "No options data available"
                }
            
            # Get options for the nearest expiration
            nearest_expiration = expirations[0]
            options_chain = ticker.option_chain(nearest_expiration)
            
            calls = options_chain.calls
            puts = options_chain.puts
            
            # Calculate options metrics
            calls_summary = {
                "total_calls": len(calls),
                "total_call_volume": int(calls["volume"].sum()) if not calls["volume"].isna().all() else 0,
                "total_call_open_interest": int(calls["openInterest"].sum()) if not calls["openInterest"].isna().all() else 0,
                "max_call_volume": int(calls["volume"].max()) if not calls["volume"].isna().all() else 0
            }
            
            puts_summary = {
                "total_puts": len(puts),
                "total_put_volume": int(puts["volume"].sum()) if not puts["volume"].isna().all() else 0,
                "total_put_open_interest": int(puts["openInterest"].sum()) if not puts["openInterest"].isna().all() else 0,
                "max_put_volume": int(puts["volume"].max()) if not puts["volume"].isna().all() else 0
            }
            
            # Calculate put-call ratio
            put_call_ratio = (
                puts_summary["total_put_volume"] / calls_summary["total_call_volume"] 
                if calls_summary["total_call_volume"] > 0 else 0
            )
            
            return {
                "symbol": symbol,
                "expiration_date": nearest_expiration,
                "calls_summary": calls_summary,
                "puts_summary": puts_summary,
                "put_call_ratio": put_call_ratio,
                "total_expirations": len(expirations),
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
        Get comprehensive data for multiple symbols.
        
        Args:
            symbols: List of stock symbols
            
        Returns:
            Dict with comprehensive data for all symbols
        """
        results = {}
        
        for symbol in symbols:
            # Get all data types for each symbol
            tasks = [
                self.get_historical_data(symbol, "1y", "1d"),
                self.get_company_info(symbol),
                self.get_financial_data(symbol),
                self.get_options_data(symbol)
            ]
            
            try:
                hist_data, company_info, financial_data, options_data = await asyncio.gather(*tasks)
                
                results[symbol] = {
                    "historical": hist_data,
                    "company": company_info,
                    "financials": financial_data,
                    "options": options_data
                }
            
            except Exception as e:
                results[symbol] = {
                    "success": False,
                    "error": str(e)
                }
        
        return {
            "success": True,
            "symbols": symbols,
            "data": results,
            "timestamp": datetime.now().isoformat()
        }


# Convenience functions
async def get_historical_data(symbol: str, period: str = "1y") -> Dict[str, Any]:
    """Get historical data for a symbol"""
    tool = YFinanceTool()
    return await tool.get_historical_data(symbol, period)


async def get_company_info(symbol: str) -> Dict[str, Any]:
    """Get company information for a symbol"""
    tool = YFinanceTool()
    return await tool.get_company_info(symbol)


async def get_yahoo_data(symbols: List[str]) -> Dict[str, Any]:
    """Get comprehensive Yahoo Finance data for symbols"""
    tool = YFinanceTool()
    return await tool.get_comprehensive_data(symbols)


# Export main classes and functions
__all__ = [
    "YFinanceTool",
    "get_historical_data",
    "get_company_info",
    "get_yahoo_data"
]