"""
Portfolio Data Agent
Validates and processes user portfolio holdings
"""
import asyncio
from typing import Dict, Any
from datetime import datetime

from ..workflows.state import (
    PortfolioAnalysisState, 
    AgentResult, 
    AgentStatus,
    add_agent_result,
    update_step,
    calculate_portfolio_metrics
)
from ..config import get_portfolio_model


async def portfolio_data_agent_node(state: PortfolioAnalysisState) -> PortfolioAnalysisState:
    """
    Portfolio Data Agent - validates and processes portfolio holdings
    
    Responsibilities:
    1. Validate portfolio holdings data
    2. Clean and normalize stock symbols
    3. Calculate basic portfolio metrics
    4. Prepare data for other agents
    """
    start_time = datetime.now()
    agent_name = "portfolio_data"
    errors = []
    warnings = []
    
    try:
        print(f"🏁 Starting Portfolio Data Agent...")
        
        # Update workflow step
        state = update_step(state, "portfolio_data_processing")
        
        # Get portfolio holdings
        holdings = state.get("portfolio_holdings", [])
        
        if not holdings:
            raise ValueError("No portfolio holdings found")
        
        # Validate and clean holdings
        validated_holdings = []
        total_cost_basis = 0.0
        
        for i, holding in enumerate(holdings):
            try:
                print(f"DEBUG: Processing holding {i+1}: {holding}, type: {type(holding)}")
                
                # Handle both dict and object formats
                if isinstance(holding, dict):
                    symbol = holding.get('symbol', '')
                    quantity = holding.get('quantity', 0)
                    average_price = holding.get('average_price', 0)
                else:
                    # Object format
                    symbol = getattr(holding, 'symbol', '')
                    quantity = getattr(holding, 'quantity', 0)
                    average_price = getattr(holding, 'average_price', 0)
                
                # Validate required fields
                if not symbol:
                    errors.append(f"Holding {i+1}: Missing symbol")
                    continue
                
                if quantity <= 0:
                    errors.append(f"Holding {i+1} ({symbol}): Invalid quantity")
                    continue
                
                # Allow zero average_price - will be fetched from market data
                if average_price < 0:
                    errors.append(f"Holding {i+1} ({symbol}): Negative average price not allowed")
                    continue
                
                # Clean and normalize symbol
                clean_symbol = symbol.upper().strip()
                
                # Validate symbol format (basic check)
                if not clean_symbol.isalpha() or len(clean_symbol) > 5:
                    warnings.append(f"Symbol {clean_symbol} may be invalid")
                
                # Create or update holding with clean data
                if isinstance(holding, dict):
                    holding['symbol'] = clean_symbol
                else:
                    holding.symbol = clean_symbol
                
                # Calculate cost basis
                cost_basis = quantity * average_price
                total_cost_basis += cost_basis
                
                validated_holdings.append(holding)
                
            except Exception as e:
                errors.append(f"Error processing holding {i+1}: {str(e)}")
        
        if not validated_holdings:
            raise ValueError("No valid holdings found after validation")
        
        # Update state with validated holdings
        state["portfolio_holdings"] = validated_holdings
        
        # Calculate portfolio summary
        def get_symbol(h):
            return h['symbol'] if isinstance(h, dict) else h.symbol
            
        def get_quantity(h):
            return h['quantity'] if isinstance(h, dict) else h.quantity
            
        def get_average_price(h):
            return h['average_price'] if isinstance(h, dict) else h.average_price
            
        unique_symbols = list(set(get_symbol(h) for h in validated_holdings))
        
        # Find largest holding by value
        largest_holding = max(validated_holdings, key=lambda h: get_quantity(h) * get_average_price(h))
        
        portfolio_summary = {
            "total_holdings": len(validated_holdings),
            "unique_symbols": len(unique_symbols),
            "symbols": unique_symbols,
            "total_cost_basis": total_cost_basis,
            "largest_holding": get_symbol(largest_holding),
            "validation_errors": len(errors),
            "validation_warnings": len(warnings)
        }
        
        # Check for portfolio concentration
        if len(unique_symbols) < 5:
            warnings.append("Portfolio has less than 5 unique holdings - concentration risk")
        
        # Check for large position sizes (only if we have cost basis)
        if total_cost_basis > 0:
            for holding in validated_holdings:
                symbol = get_symbol(holding)
                quantity = get_quantity(holding)
                average_price = get_average_price(holding)
                position_value = quantity * average_price
                position_weight = position_value / total_cost_basis
                if position_weight > 0.20:  # More than 20%
                    warnings.append(f"{symbol} represents {position_weight:.1%} of portfolio - concentration risk")
        else:
            warnings.append("No cost basis available - using current market prices for analysis")
        
        # Prepare data for other agents
        agent_data = {
            "portfolio_summary": portfolio_summary,
            "validated_holdings": [
                {
                    "symbol": h.symbol,
                    "quantity": h.quantity, 
                    "average_price": h.average_price,
                    "cost_basis": h.quantity * h.average_price
                }
                for h in validated_holdings
            ],
            "symbols_list": unique_symbols,
            "ready_for_market_data": True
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
        state["portfolio_data_results"] = agent_data
        
        # Update workflow step
        state = update_step(state, "portfolio_data_complete")
        
        print(f"✅ Portfolio Data Agent completed successfully")
        print(f"   📊 Processed {len(validated_holdings)} holdings")
        print(f"   💰 Total cost basis: ${total_cost_basis:,.2f}")
        print(f"   🎯 {len(unique_symbols)} unique symbols")
        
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
        state = update_step(state, "portfolio_data_failed")
        
        print(f"❌ Portfolio Data Agent failed: {str(e)}")
        
        return state


# Export the agent function
__all__ = ["portfolio_data_agent_node"]