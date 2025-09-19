"""
Advanced Portfolio Analysis State Management
Modern state system for multi-agent stock consultation workflow
"""
from typing import TypedDict, Optional, Dict, Any, List
from datetime import datetime
from dataclasses import dataclass, asdict
from enum import Enum


class AnalysisType(Enum):
    """Types of analysis that can be performed"""
    FULL_PORTFOLIO = "full_portfolio"
    SINGLE_STOCK = "single_stock"
    RISK_ASSESSMENT = "risk_assessment"
    DIVERSIFICATION = "diversification"
    SECTOR_ANALYSIS = "sector_analysis"


class RiskTolerance(Enum):
    """Risk tolerance levels"""
    CONSERVATIVE = "conservative"
    MODERATE = "moderate"
    AGGRESSIVE = "aggressive"


class InvestmentHorizon(Enum):
    """Investment time horizons"""
    SHORT_TERM = "short_term"      # < 1 year
    MEDIUM_TERM = "medium_term"    # 1-5 years
    LONG_TERM = "long_term"        # > 5 years


class AgentStatus(Enum):
    """Agent execution status"""
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class PortfolioHolding:
    """Represents a single stock holding in the portfolio"""
    symbol: str
    quantity: int
    average_price: float
    
    # Calculated fields (filled by agents)
    current_price: Optional[float] = None
    market_value: Optional[float] = None
    total_return: Optional[float] = None
    total_return_percentage: Optional[float] = None
    sector: Optional[str] = None
    market_cap: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PortfolioHolding':
        """Create from dictionary"""
        return cls(**data)


@dataclass
class AgentResult:
    """Standard result structure for all agents"""
    agent_name: str
    status: AgentStatus
    success: bool
    timestamp: str
    processing_time: float
    data: Dict[str, Any]
    errors: List[str]
    warnings: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = asdict(self)
        result['status'] = self.status.value
        return result


class PortfolioAnalysisState(TypedDict):
    """
    Enhanced state for portfolio analysis workflow.
    Follows latest LangGraph patterns for stateful multi-agent systems.
    """
    # Session management
    session_id: str
    user_id: Optional[str]
    timestamp: str
    
    # Portfolio data
    portfolio_holdings: List[PortfolioHolding]
    total_portfolio_value: Optional[float]
    cash_balance: float
    
    # Analysis configuration
    analysis_type: str  # AnalysisType enum value
    risk_tolerance: str  # RiskTolerance enum value
    investment_horizon: str  # InvestmentHorizon enum value
    
    # Agent execution tracking
    agent_statuses: Dict[str, str]  # agent_name -> AgentStatus
    agent_results: Dict[str, AgentResult]
    
    # Workflow state
    current_step: str
    completed_agents: List[str]
    failed_agents: List[str]
    
    # Aggregated results for quick access
    market_data: Dict[str, Any]
    news_sentiment: Dict[str, Any]
    technical_signals: Dict[str, Any]
    risk_metrics: Dict[str, Any]
    recommendations: Dict[str, Any]
    
    # Error handling and debugging
    global_errors: List[str]
    global_warnings: List[str]
    debug_info: Dict[str, Any]
    
    # Performance metrics
    total_processing_time: Optional[float]
    query_count: int
    cache_hits: int
    api_calls: Dict[str, int]  # service -> call count


def create_portfolio_state(
    session_id: str,
    portfolio_holdings: List[Dict[str, Any]],
    user_id: Optional[str] = None,
    analysis_type: AnalysisType = AnalysisType.FULL_PORTFOLIO,
    risk_tolerance: RiskTolerance = RiskTolerance.MODERATE,
    investment_horizon: InvestmentHorizon = InvestmentHorizon.MEDIUM_TERM,
    cash_balance: float = 0.0
) -> PortfolioAnalysisState:
    """
    Create initial portfolio analysis state.
    
    Args:
        session_id: Unique session identifier
        portfolio_holdings: List of holdings as dicts
        user_id: Optional user identifier
        analysis_type: Type of analysis to perform
        risk_tolerance: User's risk tolerance level
        investment_horizon: Investment time horizon
        cash_balance: Available cash in portfolio
        
    Returns:
        Initial PortfolioAnalysisState
    """
    # Convert holdings to PortfolioHolding objects
    holdings = []
    for holding_data in portfolio_holdings:
        holding = PortfolioHolding(
            symbol=holding_data['symbol'].upper(),
            quantity=int(holding_data['quantity']),
            average_price=float(holding_data['average_price'])
        )
        holdings.append(holding)
    
    # Initialize agent statuses
    agent_names = [
        "portfolio_data",
        "market_intelligence", 
        "news_research",
        "technical_analysis",
        "risk_assessment",
        "recommendation_engine",
        "usage_tracking"
    ]
    
    agent_statuses = {name: AgentStatus.NOT_STARTED.value for name in agent_names}
    
    return PortfolioAnalysisState(
        # Session
        session_id=session_id,
        user_id=user_id,
        timestamp=datetime.now().isoformat(),
        
        # Portfolio
        portfolio_holdings=holdings,
        total_portfolio_value=None,
        cash_balance=cash_balance,
        
        # Configuration
        analysis_type=analysis_type.value,
        risk_tolerance=risk_tolerance.value,
        investment_horizon=investment_horizon.value,
        
        # Agent tracking
        agent_statuses=agent_statuses,
        agent_results={},
        
        # Workflow
        current_step="initialized",
        completed_agents=[],
        failed_agents=[],
        
        # Results
        market_data={},
        news_sentiment={},
        technical_signals={},
        risk_metrics={},
        recommendations={},
        
        # Error handling
        global_errors=[],
        global_warnings=[],
        debug_info={},
        
        # Performance
        total_processing_time=None,
        query_count=0,
        cache_hits=0,
        api_calls={}
    )


def update_agent_status(
    state: PortfolioAnalysisState, 
    agent_name: str, 
    status: AgentStatus
) -> PortfolioAnalysisState:
    """Update agent status in state"""
    state["agent_statuses"][agent_name] = status.value
    
    if status == AgentStatus.COMPLETED:
        if agent_name not in state["completed_agents"]:
            state["completed_agents"].append(agent_name)
    elif status == AgentStatus.FAILED:
        if agent_name not in state["failed_agents"]:
            state["failed_agents"].append(agent_name)
    
    return state


def add_agent_result(
    state: PortfolioAnalysisState,
    result: AgentResult
) -> PortfolioAnalysisState:
    """Add agent result to state"""
    state["agent_results"][result.agent_name] = result
    
    # Update status
    status = AgentStatus.COMPLETED if result.success else AgentStatus.FAILED
    update_agent_status(state, result.agent_name, status)
    
    return state


def add_global_error(state: PortfolioAnalysisState, error: str) -> PortfolioAnalysisState:
    """Add global error to state"""
    timestamp = datetime.now().isoformat()
    state["global_errors"].append(f"{timestamp}: {error}")
    return state


def add_global_warning(state: PortfolioAnalysisState, warning: str) -> PortfolioAnalysisState:
    """Add global warning to state"""
    timestamp = datetime.now().isoformat()
    state["global_warnings"].append(f"{timestamp}: {warning}")
    return state


def update_step(state: PortfolioAnalysisState, step: str) -> PortfolioAnalysisState:
    """Update current workflow step"""
    state["current_step"] = step
    return state


def increment_query_count(state: PortfolioAnalysisState) -> PortfolioAnalysisState:
    """Increment query counter"""
    state["query_count"] += 1
    return state


def increment_api_calls(state: PortfolioAnalysisState, service: str, count: int = 1) -> PortfolioAnalysisState:
    """Increment API call counter for service"""
    if service not in state["api_calls"]:
        state["api_calls"][service] = 0
    state["api_calls"][service] += count
    return state


def get_portfolio_symbols(state: PortfolioAnalysisState) -> List[str]:
    """Extract list of symbols from portfolio holdings"""
    return [holding.symbol for holding in state["portfolio_holdings"]]


def calculate_portfolio_metrics(state: PortfolioAnalysisState) -> PortfolioAnalysisState:
    """Calculate portfolio-level metrics after getting current prices"""
    total_value = 0.0
    
    for holding in state["portfolio_holdings"]:
        if holding.current_price:
            holding.market_value = holding.quantity * holding.current_price
            cost_basis = holding.quantity * holding.average_price
            holding.total_return = holding.market_value - cost_basis
            if cost_basis > 0:
                holding.total_return_percentage = (holding.total_return / cost_basis) * 100
            total_value += holding.market_value
    
    state["total_portfolio_value"] = total_value
    return state


def get_agent_status(state: PortfolioAnalysisState, agent_name: str) -> AgentStatus:
    """Get status of specific agent"""
    status_str = state["agent_statuses"].get(agent_name, AgentStatus.NOT_STARTED.value)
    return AgentStatus(status_str)


def is_agent_completed(state: PortfolioAnalysisState, agent_name: str) -> bool:
    """Check if agent has completed successfully"""
    return agent_name in state["completed_agents"]


def get_workflow_progress(state: PortfolioAnalysisState) -> Dict[str, Any]:
    """Get workflow progress summary"""
    total_agents = len(state["agent_statuses"])
    completed = len(state["completed_agents"])
    failed = len(state["failed_agents"])
    
    return {
        "total_agents": total_agents,
        "completed": completed,
        "failed": failed,
        "in_progress": total_agents - completed - failed,
        "progress_percentage": (completed / total_agents) * 100 if total_agents > 0 else 0,
        "current_step": state["current_step"]
    }


# Export key classes and functions
__all__ = [
    "PortfolioAnalysisState",
    "PortfolioHolding", 
    "AgentResult",
    "AnalysisType",
    "RiskTolerance",
    "InvestmentHorizon",
    "AgentStatus",
    "create_portfolio_state",
    "update_agent_status",
    "add_agent_result",
    "add_global_error",
    "add_global_warning",
    "update_step",
    "get_portfolio_symbols",
    "calculate_portfolio_metrics",
    "get_workflow_progress"
]