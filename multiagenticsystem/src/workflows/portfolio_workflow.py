"""
Portfolio Analysis Workf# Import specialized agents
from ..agents.portfolio_data_agent import portfolio_data_agent_node
from ..agents.market_intelligence_agent import market_intelligence_agent_node
from ..agents.news_research_agent import news_research_agent_node
from ..agents.technical_analysis_agent import technical_analysis_agent_node
from ..agents.risk_assessment_agent import risk_assessment_agent_node
from ..agents.recommendation_engine_agent import recommendation_engine_agent_node
from ..agents.usage_tracking_agent import usage_tracking_agent_node - Main Orchestrator
Advanced multi-agent system using latest LangGraph patterns
"""
from typing import Dict, Any, Optional, List
from langgraph.graph import StateGraph, END
import time
import asyncio
from datetime import datetime

from .state import (
    PortfolioAnalysisState,
    PortfolioHolding,
    AgentResult,
    AnalysisType,
    RiskTolerance,
    InvestmentHorizon,
    AgentStatus,
    create_portfolio_state,
    update_agent_status,
    add_agent_result,
    add_global_error,
    add_global_warning,
    update_step,
    get_portfolio_symbols,
    calculate_portfolio_metrics,
    get_workflow_progress
)

# Import specialized agents (will be created next)
from ..agents.portfolio_data_agent import portfolio_data_agent_node
from ..agents.market_intelligence_agent import market_intelligence_agent_node
from ..agents.news_research_agent import news_research_agent_node
from ..agents.technical_analysis_agent import technical_analysis_agent_node
from ..agents.risk_assessment_agent import risk_assessment_agent_node
from ..agents.recommendation_engine_agent import recommendation_engine_agent_node
from ..agents.usage_tracking_agent import usage_tracking_agent_node


def log_agent_progress(state: PortfolioAnalysisState, agent_name: str) -> PortfolioAnalysisState:
    """Enhanced logging function for agent progress"""
    print(f"\n{'='*70}")
    print(f"🤖 {agent_name.upper().replace('_', ' ')} AGENT")
    print(f"{'='*70}")
    
    # Session info
    session_id = state.get('session_id', 'N/A')
    holdings_count = len(state.get('portfolio_holdings', []))
    total_value = state.get('total_portfolio_value')
    
    print(f"📊 Session: {session_id}")
    print(f"📈 Holdings: {holdings_count} stocks")
    if total_value:
        print(f"💰 Portfolio Value: ${total_value:,.2f}")
    
    # Progress tracking
    progress = get_workflow_progress(state)
    print(f"⏳ Progress: {progress['completed']}/{progress['total_agents']} agents ({progress['progress_percentage']:.1f}%)")
    
    # Agent-specific results
    agent_results = state.get('agent_results', {})
    if agent_name in agent_results:
        result = agent_results[agent_name]
        status_emoji = "✅" if result.success else "❌"
        print(f"{status_emoji} Status: {'SUCCESS' if result.success else 'FAILED'}")
        print(f"⏱️  Processing Time: {result.processing_time:.2f}s")
        
        if result.errors:
            print(f"🚨 Errors: {len(result.errors)}")
        if result.warnings:
            print(f"⚠️  Warnings: {len(result.warnings)}")
    
    # Show current step and next actions
    current_step = state.get('current_step', 'unknown')
    print(f"🎯 Current Step: {current_step}")
    
    # API usage stats
    api_calls = state.get('api_calls', {})
    if api_calls:
        print(f"🔌 API Calls: {sum(api_calls.values())} total")
    
    return state


# Wrapper functions for each agent with progress logging
async def portfolio_data_node_with_logging(state: PortfolioAnalysisState) -> PortfolioAnalysisState:
    """Portfolio data agent with logging"""
    state = update_agent_status(state, "portfolio_data", AgentStatus.IN_PROGRESS)
    result = await portfolio_data_agent_node(state)
    return log_agent_progress(result, "portfolio_data")


async def market_intelligence_node_with_logging(state: PortfolioAnalysisState) -> PortfolioAnalysisState:
    """Market intelligence agent with logging"""
    state = update_agent_status(state, "market_intelligence", AgentStatus.IN_PROGRESS)
    result = await market_intelligence_agent_node(state)
    return log_agent_progress(result, "market_intelligence")


async def news_research_node_with_logging(state: PortfolioAnalysisState) -> PortfolioAnalysisState:
    """News research agent with logging"""
    state = update_agent_status(state, "news_research", AgentStatus.IN_PROGRESS)
    result = await news_research_agent_node(state)
    return log_agent_progress(result, "news_research")


async def technical_analysis_node_with_logging(state: PortfolioAnalysisState) -> PortfolioAnalysisState:
    """Technical analysis agent with logging"""
    state = update_agent_status(state, "technical_analysis", AgentStatus.IN_PROGRESS)
    result = await technical_analysis_agent_node(state)
    return log_agent_progress(result, "technical_analysis")


async def risk_assessment_node_with_logging(state: PortfolioAnalysisState) -> PortfolioAnalysisState:
    """Risk assessment agent with logging"""
    state = update_agent_status(state, "risk_assessment", AgentStatus.IN_PROGRESS)
    result = await risk_assessment_agent_node(state)
    return log_agent_progress(result, "risk_assessment")


async def recommendation_engine_node_with_logging(state: PortfolioAnalysisState) -> PortfolioAnalysisState:
    """Recommendation engine agent with logging"""
    state = update_agent_status(state, "recommendation_engine", AgentStatus.IN_PROGRESS)
    result = await recommendation_engine_agent_node(state)
    return log_agent_progress(result, "recommendation_engine")


async def usage_tracking_node_with_logging(state: PortfolioAnalysisState) -> PortfolioAnalysisState:
    """Usage tracking agent with logging"""
    state = update_agent_status(state, "usage_tracking", AgentStatus.IN_PROGRESS)
    result = await usage_tracking_agent_node(state)
    return log_agent_progress(result, "usage_tracking")


def create_portfolio_workflow() -> StateGraph:
    """
    Create advanced portfolio analysis workflow.
    Uses latest LangGraph patterns for optimal agent orchestration.
    
    Returns:
        StateGraph: Configured workflow with all specialized agents
    """
    # Initialize workflow with enhanced state
    workflow = StateGraph(PortfolioAnalysisState)
    
    # Add specialized agent nodes
    workflow.add_node("portfolio_data", portfolio_data_node_with_logging)
    workflow.add_node("market_intelligence", market_intelligence_node_with_logging)
    workflow.add_node("news_research", news_research_node_with_logging)
    workflow.add_node("technical_analysis", technical_analysis_node_with_logging)
    workflow.add_node("risk_assessment", risk_assessment_node_with_logging)
    workflow.add_node("recommendation_engine", recommendation_engine_node_with_logging)
    workflow.add_node("usage_tracking", usage_tracking_node_with_logging)
    
    # Define sequential workflow routing (avoiding concurrent updates)
    workflow.set_entry_point("portfolio_data")
    
    # Sequential flow for all agents
    workflow.add_edge("portfolio_data", "market_intelligence")
    workflow.add_edge("market_intelligence", "news_research")
    workflow.add_edge("news_research", "technical_analysis")
    workflow.add_edge("technical_analysis", "risk_assessment")
    workflow.add_edge("risk_assessment", "recommendation_engine")
    workflow.add_edge("recommendation_engine", "usage_tracking")
    workflow.add_edge("usage_tracking", END)
    
    return workflow


def should_continue_workflow(state: PortfolioAnalysisState) -> str:
    """
    Intelligent routing logic for portfolio analysis workflow.
    Handles error recovery and conditional execution.
    
    Args:
        state: Current workflow state
        
    Returns:
        Next step or END
    """
    # Check for critical errors that should halt workflow
    global_errors = state.get('global_errors', [])
    if global_errors:
        critical_errors = [error for error in global_errors if 'CRITICAL' in error.upper()]
        if critical_errors:
            print("🚨 Critical errors detected, halting workflow")
            return END
    
    # Get current status
    current_step = state.get('current_step', '')
    completed_agents = state.get('completed_agents', [])
    failed_agents = state.get('failed_agents', [])
    
    print(f"🔄 Routing decision - Step: {current_step}, Completed: {len(completed_agents)}, Failed: {len(failed_agents)}")
    
    # Route based on completion status
    if 'portfolio_data' not in completed_agents:
        if 'portfolio_data' in failed_agents:
            print("❌ Portfolio data failed, cannot continue")
            return END
        return 'portfolio_data'
    
    elif 'market_intelligence' not in completed_agents:
        if 'market_intelligence' in failed_agents:
            print("❌ Market intelligence failed, cannot continue")
            return END
        return 'market_intelligence'
    
    # Parallel execution for news and technical analysis
    elif 'news_research' not in completed_agents and 'news_research' not in failed_agents:
        return 'news_research'
    
    elif 'technical_analysis' not in completed_agents and 'technical_analysis' not in failed_agents:
        return 'technical_analysis'
    
    # Risk assessment requires at least one of news or technical to succeed
    elif 'risk_assessment' not in completed_agents:
        news_done = 'news_research' in completed_agents or 'news_research' in failed_agents
        tech_done = 'technical_analysis' in completed_agents or 'technical_analysis' in failed_agents
        
        if news_done and tech_done:
            # At least one analysis should have succeeded
            if 'news_research' in completed_agents or 'technical_analysis' in completed_agents:
                return 'risk_assessment'
            else:
                print("❌ Both news and technical analysis failed")
                return END
        else:
            print("⏳ Waiting for news and technical analysis to complete")
            return END  # Wait for parallel tasks
    
    elif 'recommendation_engine' not in completed_agents:
        if 'risk_assessment' in failed_agents:
            print("⚠️ Risk assessment failed, but continuing with limited recommendations")
        return 'recommendation_engine'
    
    elif 'usage_tracking' not in completed_agents:
        return 'usage_tracking'
    
    else:
        print("✅ All agents completed successfully")
        return END


async def run_portfolio_analysis(
    portfolio_holdings: List[Dict[str, Any]],
    session_id: Optional[str] = None,
    user_id: Optional[str] = None,
    analysis_type: AnalysisType = AnalysisType.FULL_PORTFOLIO,
    risk_tolerance: RiskTolerance = RiskTolerance.MODERATE,
    investment_horizon: InvestmentHorizon = InvestmentHorizon.MEDIUM_TERM,
    cash_balance: float = 0.0
) -> Dict[str, Any]:
    """
    Run comprehensive portfolio analysis workflow.
    
    Args:
        portfolio_holdings: List of holdings with symbol, quantity, average_price
        session_id: Optional session identifier
        user_id: Optional user identifier
        analysis_type: Type of analysis to perform
        risk_tolerance: User's risk tolerance level
        investment_horizon: Investment time horizon
        cash_balance: Available cash in portfolio
        
    Returns:
        Dict with comprehensive analysis results and recommendations
    """
    start_time = time.time()
    
    # Generate session ID if not provided
    if not session_id:
        session_id = f"portfolio_{int(time.time())}_{len(portfolio_holdings)}"
    
    try:
        print(f"\n🚀 STARTING PORTFOLIO ANALYSIS WORKFLOW")
        print(f"{'='*70}")
        print(f"📋 Session ID: {session_id}")
        print(f"👤 User ID: {user_id or 'Anonymous'}")
        print(f"📊 Holdings: {len(portfolio_holdings)} stocks")
        print(f"💰 Cash Balance: ${cash_balance:,.2f}")
        print(f"🎯 Analysis Type: {analysis_type.value}")
        print(f"⚖️  Risk Tolerance: {risk_tolerance.value}")
        print(f"📅 Investment Horizon: {investment_horizon.value}")
        print(f"⏰ Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Validate portfolio
        if not portfolio_holdings:
            raise ValueError("Portfolio cannot be empty")
        
        if len(portfolio_holdings) > 50:  # configurable limit
            raise ValueError("Portfolio size exceeds maximum limit of 50 holdings")
        
        # Create workflow
        workflow = create_portfolio_workflow()
        app = workflow.compile()
        
        # Initialize state
        initial_state = create_portfolio_state(
            session_id=session_id,
            portfolio_holdings=portfolio_holdings,
            user_id=user_id,
            analysis_type=analysis_type,
            risk_tolerance=risk_tolerance,
            investment_horizon=investment_horizon,
            cash_balance=cash_balance
        )
        
        # Execute workflow
        result_state = await app.ainvoke(initial_state)
        
        # Calculate processing time
        total_time = time.time() - start_time
        result_state["total_processing_time"] = total_time
        
        # Extract and format final results
        analysis_results = {
            'success': True,
            'session_id': session_id,
            'user_id': user_id,
            'timestamp': datetime.now().isoformat(),
            'processing_time': total_time,
            
            # Portfolio summary
            'portfolio_summary': {
                'holdings_count': len(portfolio_holdings),
                'total_value': result_state.get('total_portfolio_value'),
                'cash_balance': cash_balance,
                'symbols': [h['symbol'] for h in portfolio_holdings],
                'analysis_type': analysis_type.value,
                'risk_tolerance': risk_tolerance.value,
                'investment_horizon': investment_horizon.value
            },
            
            # Agent results
            'agent_results': {
                name: result.to_dict() if hasattr(result, 'to_dict') else result
                for name, result in result_state.get('agent_results', {}).items()
            },
            
            # Key analysis outputs
            'market_data': result_state.get('market_data', {}),
            'news_sentiment': result_state.get('news_sentiment', {}),
            'technical_signals': result_state.get('technical_signals', {}),
            'risk_metrics': result_state.get('risk_metrics', {}),
            'recommendations': result_state.get('recommendations', {}),
            
            # Workflow metadata
            'workflow_metadata': {
                'completed_agents': result_state.get('completed_agents', []),
                'failed_agents': result_state.get('failed_agents', []),
                'final_step': result_state.get('current_step'),
                'progress': get_workflow_progress(result_state),
                'total_processing_time': total_time,
                'query_count': result_state.get('query_count', 0),
                'api_calls': result_state.get('api_calls', {}),
                'cache_hits': result_state.get('cache_hits', 0)
            },
            
            # Error handling
            'errors': result_state.get('global_errors', []),
            'warnings': result_state.get('global_warnings', [])
        }
        
        # Success summary
        completed_count = len(result_state.get('completed_agents', []))
        failed_count = len(result_state.get('failed_agents', []))
        
        print(f"\n✅ PORTFOLIO ANALYSIS COMPLETED")
        print(f"{'='*70}")
        print(f"⏱️  Total Time: {total_time:.2f}s")
        print(f"✅ Successful Agents: {completed_count}")
        print(f"❌ Failed Agents: {failed_count}")
        print(f"📊 Portfolio Value: ${result_state.get('total_portfolio_value', 0):,.2f}")
        print(f"🎯 Recommendations Generated: {'Yes' if result_state.get('recommendations') else 'No'}")
        
        return analysis_results
        
    except Exception as e:
        error_time = time.time() - start_time
        print(f"\n❌ PORTFOLIO ANALYSIS FAILED")
        print(f"{'='*70}")
        print(f"🚨 Error: {str(e)}")
        print(f"⏱️  Failed after: {error_time:.2f}s")
        
        return {
            'success': False,
            'error': str(e),
            'session_id': session_id,
            'user_id': user_id,
            'timestamp': datetime.now().isoformat(),
            'processing_time': error_time,
            'portfolio_holdings': portfolio_holdings,
            'analysis_config': {
                'analysis_type': analysis_type.value,
                'risk_tolerance': risk_tolerance.value,
                'investment_horizon': investment_horizon.value
            }
        }


# Export main functions
__all__ = [
    "create_portfolio_workflow",
    "run_portfolio_analysis", 
    "should_continue_workflow",
    "PortfolioAnalysisWorkflow"
]


class PortfolioAnalysisWorkflow:
    """
    Main workflow class for portfolio analysis.
    Provides a clean interface for running the multi-agent analysis.
    """
    
    def __init__(self):
        """Initialize the workflow"""
        self.workflow = None
        self.app = None
        
    def _create_workflow(self) -> StateGraph:
        """Create the LangGraph workflow"""
        if self.workflow is None:
            self.workflow = create_portfolio_workflow()
            self.app = self.workflow.compile()
        return self.workflow
    
    async def run_analysis(self, initial_state: PortfolioAnalysisState) -> PortfolioAnalysisState:
        """
        Run the complete portfolio analysis workflow.
        
        Args:
            initial_state: Initial state with portfolio holdings
            
        Returns:
            Final state with all analysis results
        """
        # Ensure workflow is created
        self._create_workflow()
        
        # Update state to mark workflow started
        initial_state = update_step(initial_state, "workflow_started")
        
        # Run the workflow
        final_state = await self.app.ainvoke(initial_state)
        
        # Mark workflow completed
        final_state = update_step(final_state, "workflow_completed")
        
        return final_state