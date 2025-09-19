#!/usr/bin/env python3
"""
Multi-Agent Stock Consultant System - Main Entry Point

Run complete portfolio analysis from terminal with real-time data and AI-powered recommendations.

Usage:
    python main.py --symbols "AAPL,TSLA,MSFT" --quantities "10,5,20"
    python main.py --portfolio portfolio.json
    python main.py --interactive
"""

import asyncio
import argparse
import json
import sys
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.workflows.portfolio_workflow import PortfolioAnalysisWorkflow
from src.workflows.state import PortfolioHolding, PortfolioAnalysisState
from src.config import validate_api_keys


def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description="Multi-Agent Stock Consultant System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Analyze specific stocks with quantities
  python main.py --symbols "AAPL,TSLA,MSFT" --quantities "10,5,20"
  
  # Load portfolio from JSON file
  python main.py --portfolio portfolio.json
  
  # Interactive mode - enter portfolio manually
  python main.py --interactive
  
  # Quick analysis of symbols (default 1 share each)
  python main.py --symbols "AAPL,GOOGL,AMZN"
        """
    )
    
    # Portfolio input options
    portfolio_group = parser.add_mutually_exclusive_group(required=True)
    portfolio_group.add_argument(
        "--symbols", 
        type=str,
        help="Comma-separated stock symbols (e.g., 'AAPL,TSLA,MSFT')"
    )
    portfolio_group.add_argument(
        "--portfolio", 
        type=str,
        help="Path to JSON file containing portfolio data"
    )
    portfolio_group.add_argument(
        "--interactive", 
        action="store_true",
        help="Enter portfolio interactively"
    )
    
    # Optional arguments
    parser.add_argument(
        "--quantities", 
        type=str,
        help="Comma-separated quantities for each symbol (e.g., '10,5,20')"
    )
    parser.add_argument(
        "--output", 
        type=str,
        default="output",
        help="Output directory for results (default: output)"
    )
    parser.add_argument(
        "--verbose", 
        action="store_true",
        help="Enable verbose output"
    )
    parser.add_argument(
        "--save-results", 
        action="store_true",
        help="Save detailed results to JSON file"
    )
    
    return parser.parse_args()


def parse_portfolio_from_symbols(symbols_str: str, quantities_str: str = None) -> List[PortfolioHolding]:
    """Parse portfolio from command line symbols and quantities"""
    symbols = [s.strip().upper() for s in symbols_str.split(',')]
    
    if quantities_str:
        try:
            quantities = [float(q.strip()) for q in quantities_str.split(',')]
            if len(quantities) != len(symbols):
                raise ValueError("Number of quantities must match number of symbols")
        except ValueError as e:
            print(f"❌ Error parsing quantities: {e}")
            print("Using default quantity of 1 for all symbols")
            quantities = [1.0] * len(symbols)
    else:
        quantities = [1.0] * len(symbols)
    
    holdings = []
    for symbol, quantity in zip(symbols, quantities):
        holdings.append(PortfolioHolding(
            symbol=symbol,
            quantity=quantity,
            average_price=0.0  # Will be updated with current price
        ))
    
    return holdings


def load_portfolio_from_file(file_path: str) -> List[PortfolioHolding]:
    """Load portfolio from JSON file"""
    try:
        with open(file_path, 'r') as f:
            data = json.load(f)
        
        holdings = []
        for item in data:
            holdings.append(PortfolioHolding(
                symbol=item.get('symbol', '').upper(),
                quantity=float(item.get('quantity', 1)),
                average_price=float(item.get('average_price', item.get('purchase_price', 0)))
            ))
        
        return holdings
        
    except Exception as e:
        print(f"❌ Error loading portfolio file: {e}")
        sys.exit(1)


def interactive_portfolio_input() -> List[PortfolioHolding]:
    """Interactive portfolio input"""
    print("\n📊 Interactive Portfolio Input")
    print("Enter your stock holdings (press Enter with empty symbol to finish)")
    
    holdings = []
    
    while True:
        print(f"\n--- Stock #{len(holdings) + 1} ---")
        symbol = input("Stock Symbol (e.g., AAPL): ").strip().upper()
        
        if not symbol:
            break
        
        try:
            quantity = float(input(f"Quantity of {symbol}: ").strip())
            average_price_input = input(f"Average purchase price for {symbol} (optional, press Enter to skip): ").strip()
            average_price = float(average_price_input) if average_price_input else 0.0
            
            holdings.append(PortfolioHolding(
                symbol=symbol,
                quantity=quantity,
                average_price=average_price
            ))
            
            print(f"✅ Added {quantity} shares of {symbol}")
            
        except ValueError:
            print("❌ Invalid input. Please enter numeric values for quantity and price.")
            continue
    
    return holdings


def create_sample_portfolio_file():
    """Create a sample portfolio file for reference"""
    sample_portfolio = [
        {
            "symbol": "AAPL",
            "quantity": 10,
            "average_price": 150.0
        },
        {
            "symbol": "TSLA", 
            "quantity": 5,
            "average_price": 200.0
        },
        {
            "symbol": "MSFT",
            "quantity": 15,
            "average_price": 300.0
        }
    ]
    
    with open("sample_portfolio.json", "w") as f:
        json.dump(sample_portfolio, f, indent=2)
    
    print("📄 Created sample_portfolio.json for reference")


def print_welcome():
    """Print welcome message"""
    print("=" * 70)
    print("🤖 MULTI-AGENT STOCK CONSULTANT SYSTEM")
    print("   AI-Powered Portfolio Analysis & Recommendations")
    print("=" * 70)
    print()
    print("🔍 Features:")
    print("   • Real-time market data analysis")
    print("   • AI-powered sentiment analysis") 
    print("   • Technical analysis with 20+ indicators")
    print("   • Comprehensive risk assessment")
    print("   • Actionable buy/sell/hold recommendations")
    print("   • Beginner-friendly explanations")
    print()


def print_portfolio_summary(holdings: List[PortfolioHolding]):
    """Print portfolio summary"""
    print(f"📊 Portfolio Summary ({len(holdings)} holdings):")
    print("-" * 50)
    for i, holding in enumerate(holdings, 1):
        print(f"  {i:2d}. {holding.symbol:<6} - {holding.quantity:>8.2f} shares")
    print()


def save_results_to_file(state: PortfolioAnalysisState, output_dir: str):
    """Save detailed results to JSON file"""
    try:
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        # Create filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"portfolio_analysis_{timestamp}.json"
        file_path = output_path / filename
        
        # Prepare data for JSON serialization
        results = {
            "timestamp": datetime.now().isoformat(),
            "portfolio_summary": {
                "holdings_count": len(state.get("portfolio_holdings", [])),
                "total_value": state.get("market_data", {}).get("portfolio_total_value", 0),
                "symbols": [h.symbol for h in state.get("portfolio_holdings", [])]
            },
            "recommendations": state.get("recommendations", {}),
            "risk_assessment": state.get("risk_assessment_results", {}),
            "technical_analysis": state.get("technical_analysis_results", {}),
            "news_sentiment": state.get("news_sentiment", {}),
            "agent_results": [
                {
                    "agent_name": result.agent_name,
                    "status": result.status.value,
                    "success": result.success,
                    "processing_time": getattr(result, 'processing_time', 0),
                    "timestamp": result.timestamp
                }
                for result in state.get("agent_results", [])
            ],
            "workflow_status": state.get("current_step", "unknown")
        }
        
        with open(file_path, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        print(f"💾 Detailed results saved to: {file_path}")
        
    except Exception as e:
        print(f"⚠️ Warning: Could not save results to file: {e}")


def print_final_recommendations(state: PortfolioAnalysisState):
    """Print final recommendations in a user-friendly format"""
    recommendations = state.get("recommendations", {})
    
    if not recommendations:
        print("⚠️ No recommendations available")
        return
    
    print("\n" + "=" * 70)
    print("🎯 INVESTMENT RECOMMENDATIONS")
    print("=" * 70)
    
    # Overall portfolio advice
    final_advice = recommendations.get("overall_portfolio_advice", {})
    if final_advice:
        print(f"\n📈 OVERALL ADVICE: {final_advice.get('summary', 'No summary available')}")
        print(f"   Urgency: {final_advice.get('urgency', 'unknown').upper()}")
        print(f"   Reason: {final_advice.get('reason', 'No reason provided')}")
    
    # Beginner summary
    beginner_summary = recommendations.get("beginner_summary", {})
    if beginner_summary:
        print(f"\n💡 SIMPLE EXPLANATION:")
        print(f"   {beginner_summary.get('advice_explanation', 'No explanation available')}")
        print(f"   {beginner_summary.get('risk_explanation', 'No risk explanation available')}")
    
    # Individual stock recommendations
    individual_recs = recommendations.get("individual_recommendations", {})
    if individual_recs:
        print(f"\n📊 INDIVIDUAL STOCK RECOMMENDATIONS:")
        print("-" * 50)
        
        for symbol, rec in individual_recs.items():
            action = rec.get("action", "HOLD")
            confidence = rec.get("confidence", "low")
            reason = rec.get("recommendation_text", "No reason provided")
            
            # Use emojis for actions
            emoji = "🔵" if action == "HOLD" else "🟢" if action == "BUY" else "🔴"
            
            print(f"{emoji} {symbol:<6} - {action:<4} ({confidence} confidence)")
            print(f"    Reason: {reason}")
            print()
    
    # Priority actions
    prioritized_actions = recommendations.get("prioritized_actions", {})
    high_priority = prioritized_actions.get("high_priority", [])
    
    if high_priority:
        print("🚨 HIGH PRIORITY ACTIONS:")
        print("-" * 30)
        for i, action in enumerate(high_priority[:3], 1):
            print(f"{i}. {action.get('description', 'No description')}")
        print()
    
    # Next steps
    next_steps = beginner_summary.get("next_steps", [])
    if next_steps:
        print("📋 NEXT STEPS:")
        print("-" * 15)
        for i, step in enumerate(next_steps[:3], 1):
            print(f"{i}. {step}")
        print()
    
    # Portfolio health
    portfolio_recs = recommendations.get("portfolio_recommendations", {})
    portfolio_health = portfolio_recs.get("portfolio_health", {})
    if portfolio_health:
        health_score = portfolio_health.get("health_score", 0)
        health_level = portfolio_health.get("health_level", "unknown")
        
        print(f"💚 PORTFOLIO HEALTH: {health_level.upper()} ({health_score:.1f}/100)")
    
    print("\n" + "=" * 70)
    print("⚠️  DISCLAIMER: This is AI-generated analysis for educational purposes.")
    print("    Always consult with a financial advisor before making investment decisions.")
    print("=" * 70)


async def main():
    """Main entry point"""
    try:
        # Parse arguments
        args = parse_arguments()
        
        # Print welcome
        print_welcome()
        
        # Validate API keys
        print("🔑 Validating API keys...")
        missing_keys = validate_api_keys()
        if missing_keys:
            print(f"❌ Missing required API keys: {', '.join(missing_keys)}")
            print("Please set the following environment variables:")
            for key in missing_keys:
                print(f"   export {key}=your_api_key_here")
            sys.exit(1)
        print("✅ All API keys validated")
        
        # Parse portfolio input
        print("\n📊 Processing portfolio input...")
        
        if args.symbols:
            holdings = parse_portfolio_from_symbols(args.symbols, args.quantities)
        elif args.portfolio:
            holdings = load_portfolio_from_file(args.portfolio)
        elif args.interactive:
            holdings = interactive_portfolio_input()
        else:
            print("❌ No portfolio input method specified")
            sys.exit(1)
        
        if not holdings:
            print("❌ No portfolio holdings provided")
            sys.exit(1)
        
        # Print portfolio summary
        print_portfolio_summary(holdings)
        
        # Create sample file for reference
        if not Path("sample_portfolio.json").exists():
            create_sample_portfolio_file()
        
        # Initialize workflow
        print("🤖 Initializing multi-agent workflow...")
        workflow = PortfolioAnalysisWorkflow()
        
        # Create initial state using proper factory function
        from src.workflows.state import create_portfolio_state, AnalysisType, RiskTolerance, InvestmentHorizon
        import uuid
        
        # Convert holdings to dict format for state creation
        holdings_data = []
        for holding in holdings:
            holdings_data.append({
                'symbol': holding.symbol,
                'quantity': holding.quantity,
                'average_price': holding.average_price
            })
        
        session_id = f"session_{uuid.uuid4().hex[:8]}"
        initial_state = create_portfolio_state(
            session_id=session_id,
            portfolio_holdings=holdings_data,
            analysis_type=AnalysisType.FULL_PORTFOLIO,
            risk_tolerance=RiskTolerance.MODERATE,
            investment_horizon=InvestmentHorizon.MEDIUM_TERM
        )
        
        print(f"🚀 Starting analysis of {len(holdings)} holdings...")
        print("   This may take 2-3 minutes to complete all analysis...")
        print()
        
        # Run the workflow
        final_state = await workflow.run_analysis(initial_state)
        
        print("\n✅ Analysis completed!")
        
        # Print results
        print_final_recommendations(final_state)
        
        # Save detailed results if requested
        if args.save_results:
            save_results_to_file(final_state, args.output)
        
        # Print session summary
        session_id = final_state.get("session_id")
        if session_id:
            print(f"\n📊 Session ID: {session_id}")
        
        api_calls = final_state.get("api_calls", {})
        total_calls = sum(api_calls.values())
        print(f"📡 Total API calls made: {total_calls}")
        
        agent_results = final_state.get("agent_results", [])
        successful_agents = len([r for r in agent_results if r.success])
        print(f"🤖 Agents completed: {successful_agents}/{len(agent_results)}")
        
        print(f"\n🎉 Analysis complete! Thank you for using the Multi-Agent Stock Consultant.")
        
    except KeyboardInterrupt:
        print("\n\n⏹️ Analysis interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error running analysis: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())