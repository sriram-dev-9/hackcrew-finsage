"""
Usage Tracking Agent
Tracks system usage, performance metrics, and user analytics
"""
import asyncio
import sqlite3
import json
from typing import Dict, Any, List
from datetime import datetime, timedelta
from pathlib import Path

from ..workflows.state import (
    PortfolioAnalysisState,
    AgentResult,
    AgentStatus,
    add_agent_result,
    update_step
)
from ..config import get_tracking_model


async def usage_tracking_agent_node(state: PortfolioAnalysisState) -> PortfolioAnalysisState:
    """
    Usage Tracking Agent - tracks system usage and performance
    
    Responsibilities:
    1. Track portfolio analysis sessions and performance
    2. Log API usage and costs across all services
    3. Monitor agent performance and success rates
    4. Store user portfolio analysis history
    5. Generate usage analytics and insights
    6. Maintain audit trail for compliance
    """
    start_time = datetime.now()
    agent_name = "usage_tracking"
    errors = []
    warnings = []
    
    try:
        print(f"📊 Starting Usage Tracking Agent...")
        
        # Update workflow step
        state = update_step(state, "usage_tracking_processing")
        
        # Initialize database
        db_path = await initialize_tracking_database()
        
        # Collect session data
        session_data = collect_session_data(state, start_time)
        
        # Track API usage
        api_usage_data = collect_api_usage_data(state)
        
        # Track agent performance
        agent_performance_data = collect_agent_performance_data(state)
        
        # Track portfolio analysis results
        portfolio_analysis_data = collect_portfolio_analysis_data(state)
        
        # Save all tracking data to database
        session_id = await save_tracking_data(
            db_path, session_data, api_usage_data, 
            agent_performance_data, portfolio_analysis_data
        )
        
        # Generate usage analytics
        usage_analytics = await generate_usage_analytics(db_path)
        
        # Calculate costs and efficiency metrics
        cost_metrics = calculate_cost_metrics(api_usage_data, agent_performance_data)
        
        # Prepare comprehensive tracking data
        agent_data = {
            "session_id": session_id,
            "session_data": session_data,
            "api_usage": api_usage_data,
            "agent_performance": agent_performance_data,
            "portfolio_analysis": portfolio_analysis_data,
            "usage_analytics": usage_analytics,
            "cost_metrics": cost_metrics,
            "tracking_timestamp": datetime.now().isoformat(),
            "database_path": str(db_path)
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
        state["usage_tracking_results"] = agent_data
        # Note: Don't update session_id as it causes concurrent update errors
        
        # Update workflow step
        state = update_step(state, "usage_tracking_complete")
        
        print(f"✅ Usage Tracking Agent completed successfully")
        print(f"   📊 Session ID: {session_id}")
        print(f"   💰 Total API calls: {api_usage_data.get('total_api_calls', 0)}")
        print(f"   ⏱️ Total processing time: {session_data.get('total_processing_time', 0):.2f}s")
        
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
        state = update_step(state, "usage_tracking_failed")
        
        print(f"❌ Usage Tracking Agent failed: {str(e)}")
        
        return state


async def initialize_tracking_database() -> Path:
    """Initialize SQLite database for tracking"""
    
    # Create database directory
    db_dir = Path("data/tracking")
    db_dir.mkdir(parents=True, exist_ok=True)
    
    db_path = db_dir / "usage_tracking.db"
    
    # Create database connection
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    try:
        # Create tables if they don't exist
        create_tables_sql = """
        -- Sessions table
        CREATE TABLE IF NOT EXISTS sessions (
            session_id TEXT PRIMARY KEY,
            start_time TEXT NOT NULL,
            end_time TEXT,
            total_processing_time REAL,
            portfolio_symbols TEXT,
            num_holdings INTEGER,
            total_portfolio_value REAL,
            workflow_status TEXT,
            success BOOLEAN,
            error_count INTEGER,
            warning_count INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        
        -- API usage table
        CREATE TABLE IF NOT EXISTS api_usage (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT,
            api_provider TEXT NOT NULL,
            endpoint TEXT,
            call_count INTEGER DEFAULT 1,
            response_time REAL,
            success BOOLEAN,
            error_message TEXT,
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES sessions (session_id)
        );
        
        -- Agent performance table
        CREATE TABLE IF NOT EXISTS agent_performance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT,
            agent_name TEXT NOT NULL,
            start_time TEXT,
            end_time TEXT,
            processing_time REAL,
            status TEXT,
            success BOOLEAN,
            error_count INTEGER DEFAULT 0,
            warning_count INTEGER DEFAULT 0,
            data_size INTEGER,
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES sessions (session_id)
        );
        
        -- Portfolio analysis results table
        CREATE TABLE IF NOT EXISTS portfolio_analysis (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT,
            symbol TEXT,
            recommendation TEXT,
            confidence TEXT,
            sentiment_score REAL,
            technical_signal TEXT,
            risk_score REAL,
            position_value REAL,
            recommendation_json TEXT,
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES sessions (session_id)
        );
        
        -- System metrics table
        CREATE TABLE IF NOT EXISTS system_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT,
            metric_name TEXT NOT NULL,
            metric_value REAL,
            metric_unit TEXT,
            metric_category TEXT,
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES sessions (session_id)
        );
        
        -- Create indexes for better performance
        CREATE INDEX IF NOT EXISTS idx_sessions_start_time ON sessions(start_time);
        CREATE INDEX IF NOT EXISTS idx_api_usage_session ON api_usage(session_id);
        CREATE INDEX IF NOT EXISTS idx_api_usage_provider ON api_usage(api_provider);
        CREATE INDEX IF NOT EXISTS idx_agent_performance_session ON agent_performance(session_id);
        CREATE INDEX IF NOT EXISTS idx_portfolio_analysis_session ON portfolio_analysis(session_id);
        CREATE INDEX IF NOT EXISTS idx_portfolio_analysis_symbol ON portfolio_analysis(symbol);
        """
        
        # Execute table creation
        cursor.executescript(create_tables_sql)
        conn.commit()
        
        print(f"   📊 Database initialized at {db_path}")
        
    finally:
        conn.close()
    
    return db_path


def collect_session_data(state: PortfolioAnalysisState, start_time: datetime) -> Dict[str, Any]:
    """Collect session-level data"""
    
    portfolio_holdings = state.get("portfolio_holdings", [])
    market_data = state.get("market_data", {})
    agent_results = state.get("agent_results", [])
    
    # Calculate total portfolio value
    total_value = 0
    symbols = []
    
    for holding in portfolio_holdings:
        symbols.append(holding.symbol)
        current_price = market_data.get(holding.symbol, {}).get("current_price")
        if current_price is not None and current_price > 0:
            total_value += holding.quantity * current_price
    
    # Count errors and warnings (with validation)
    total_errors = 0
    total_warnings = 0
    
    for result in agent_results:
        if hasattr(result, 'errors') and hasattr(result, 'warnings'):
            total_errors += len(result.errors) if result.errors else 0
            total_warnings += len(result.warnings) if result.warnings else 0
    
    # Calculate total processing time (with validation)
    total_processing_time = 0
    for result in agent_results:
        if hasattr(result, 'processing_time') and result.processing_time:
            total_processing_time += result.processing_time
    
    # Determine workflow status (with validation)
    failed_agents = []
    for result in agent_results:
        if hasattr(result, 'success') and not result.success:
            failed_agents.append(result)
    
    workflow_status = "failed" if failed_agents else "completed"
    
    return {
        "session_id": generate_session_id(),
        "start_time": start_time.isoformat(),
        "end_time": datetime.now().isoformat(),
        "total_processing_time": total_processing_time,
        "portfolio_symbols": ",".join(symbols),
        "num_holdings": len(portfolio_holdings),
        "total_portfolio_value": round(total_value, 2),
        "workflow_status": workflow_status,
        "success": len(failed_agents) == 0,
        "error_count": total_errors,
        "warning_count": total_warnings
    }


def collect_api_usage_data(state: PortfolioAnalysisState) -> Dict[str, Any]:
    """Collect API usage data from state"""
    
    api_calls = state.get("api_calls", {})
    
    # Count total calls by provider
    total_calls = sum(api_calls.values())
    
    # Estimate costs (simplified - would need actual pricing)
    estimated_costs = {
        "finnhub": api_calls.get("finnhub", 0) * 0.01,    # $0.01 per call estimate
        "yfinance": api_calls.get("yfinance", 0) * 0.0,   # Free
        "perplexity": api_calls.get("perplexity", 0) * 0.02,  # $0.02 per call estimate
        "firecrawl": api_calls.get("firecrawl", 0) * 0.005,   # $0.005 per call estimate
        "gemini": api_calls.get("gemini", 0) * 0.001          # $0.001 per call estimate
    }
    
    total_estimated_cost = sum(estimated_costs.values())
    
    return {
        "api_calls_by_provider": api_calls,
        "total_api_calls": total_calls,
        "estimated_costs_by_provider": estimated_costs,
        "total_estimated_cost": round(total_estimated_cost, 4),
        "most_used_api": max(api_calls.items(), key=lambda x: x[1])[0] if api_calls else None
    }


def collect_agent_performance_data(state: PortfolioAnalysisState) -> Dict[str, Any]:
    """Collect agent performance data"""
    
    agent_results = state.get("agent_results", [])
    
    # Validate agent results
    valid_results = [r for r in agent_results if hasattr(r, 'success') and hasattr(r, 'agent_name')]
    
    successful_agents = [r for r in valid_results if r.success]
    failed_agents = [r for r in valid_results if not r.success]
    
    performance_data = {
        "total_agents": len(valid_results),
        "successful_agents": len(successful_agents),
        "failed_agents": len(failed_agents),
        "agent_details": []
    }
    
    for result in valid_results:
        agent_detail = {
            "agent_name": getattr(result, 'agent_name', 'unknown'),
            "status": getattr(result, 'status', 'unknown'),
            "success": getattr(result, 'success', False),
            "processing_time": getattr(result, 'processing_time', 0),
            "error_count": len(getattr(result, 'errors', [])),
            "warning_count": len(getattr(result, 'warnings', [])),
            "data_size": len(str(getattr(result, 'data', {}))) if getattr(result, 'data', None) else 0,
            "timestamp": getattr(result, 'timestamp', '')
        }
        performance_data["agent_details"].append(agent_detail)
    
    # Calculate performance metrics
    if agent_results:
        processing_times = [
            getattr(r, 'processing_time', 0) for r in agent_results 
            if hasattr(r, 'processing_time')
        ]
        
        performance_data.update({
            "avg_processing_time": sum(processing_times) / len(processing_times) if processing_times else 0,
            "max_processing_time": max(processing_times) if processing_times else 0,
            "min_processing_time": min(processing_times) if processing_times else 0,
            "success_rate": (performance_data["successful_agents"] / performance_data["total_agents"]) * 100 if performance_data["total_agents"] > 0 else 0
        })
    
    return performance_data


def collect_portfolio_analysis_data(state: PortfolioAnalysisState) -> Dict[str, Any]:
    """Collect portfolio analysis results data"""
    
    recommendations = state.get("recommendations", {})
    individual_recs = recommendations.get("individual_recommendations", {})
    portfolio_recs = recommendations.get("portfolio_recommendations", {})
    
    analysis_data = {
        "total_symbols_analyzed": len(individual_recs),
        "recommendation_distribution": {
            "BUY": 0,
            "SELL": 0,
            "HOLD": 0
        },
        "confidence_distribution": {
            "high": 0,
            "medium": 0,
            "low": 0
        },
        "individual_recommendations": [],
        "portfolio_metrics": {}
    }
    
    # Process individual recommendations
    for symbol, rec in individual_recs.items():
        action = rec.get("action", "HOLD")
        confidence = rec.get("confidence", "low")
        
        analysis_data["recommendation_distribution"][action] += 1
        analysis_data["confidence_distribution"][confidence] += 1
        
        rec_data = {
            "symbol": symbol,
            "recommendation": action,
            "confidence": confidence,
            "sentiment_score": rec.get("sentiment_score"),
            "technical_signal": rec.get("technical_signal"),
            "position_value": rec.get("position_value", 0),
            "total_score": rec.get("total_score", 0)
        }
        analysis_data["individual_recommendations"].append(rec_data)
    
    # Process portfolio metrics
    if portfolio_recs:
        portfolio_health = portfolio_recs.get("portfolio_health", {})
        analysis_data["portfolio_metrics"] = {
            "health_score": portfolio_health.get("health_score", 0),
            "health_level": portfolio_health.get("health_level", "unknown"),
            "total_value": portfolio_health.get("total_value", 0),
            "risk_level": portfolio_recs.get("risk_level", 0),
            "overall_sentiment": portfolio_recs.get("overall_sentiment", "neutral")
        }
    
    return analysis_data


async def save_tracking_data(
    db_path: Path,
    session_data: Dict[str, Any],
    api_usage_data: Dict[str, Any],
    agent_performance_data: Dict[str, Any],
    portfolio_analysis_data: Dict[str, Any]
) -> str:
    """Save all tracking data to database"""
    
    session_id = session_data["session_id"]
    
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    try:
        # Insert session data
        cursor.execute("""
            INSERT INTO sessions (
                session_id, start_time, end_time, total_processing_time,
                portfolio_symbols, num_holdings, total_portfolio_value,
                workflow_status, success, error_count, warning_count
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            session_id,
            session_data["start_time"],
            session_data["end_time"],
            session_data["total_processing_time"],
            session_data["portfolio_symbols"],
            session_data["num_holdings"],
            session_data["total_portfolio_value"],
            session_data["workflow_status"],
            session_data["success"],
            session_data["error_count"],
            session_data["warning_count"]
        ))
        
        # Insert API usage data
        for provider, calls in api_usage_data["api_calls_by_provider"].items():
            if calls > 0:
                cursor.execute("""
                    INSERT INTO api_usage (
                        session_id, api_provider, call_count, success
                    ) VALUES (?, ?, ?, ?)
                """, (session_id, provider, calls, True))
        
        # Insert agent performance data
        for agent_detail in agent_performance_data["agent_details"]:
            cursor.execute("""
                INSERT INTO agent_performance (
                    session_id, agent_name, processing_time, status,
                    success, error_count, warning_count, data_size
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session_id,
                agent_detail["agent_name"],
                agent_detail["processing_time"],
                agent_detail["status"],
                agent_detail["success"],
                agent_detail["error_count"],
                agent_detail["warning_count"],
                agent_detail["data_size"]
            ))
        
        # Insert portfolio analysis data
        for rec in portfolio_analysis_data["individual_recommendations"]:
            cursor.execute("""
                INSERT INTO portfolio_analysis (
                    session_id, symbol, recommendation, confidence,
                    sentiment_score, technical_signal, position_value,
                    recommendation_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session_id,
                rec["symbol"],
                rec["recommendation"],
                rec["confidence"],
                rec["sentiment_score"],
                rec["technical_signal"],
                rec["position_value"],
                json.dumps(rec)
            ))
        
        # Insert system metrics
        metrics = [
            ("total_api_calls", api_usage_data["total_api_calls"], "count", "api"),
            ("total_cost", api_usage_data["total_estimated_cost"], "usd", "cost"),
            ("success_rate", agent_performance_data.get("success_rate", 0), "percent", "performance"),
            ("avg_processing_time", agent_performance_data.get("avg_processing_time", 0), "seconds", "performance")
        ]
        
        for metric_name, value, unit, category in metrics:
            cursor.execute("""
                INSERT INTO system_metrics (
                    session_id, metric_name, metric_value, metric_unit, metric_category
                ) VALUES (?, ?, ?, ?, ?)
            """, (session_id, metric_name, value, unit, category))
        
        conn.commit()
        
    finally:
        conn.close()
    
    return session_id


async def generate_usage_analytics(db_path: Path) -> Dict[str, Any]:
    """Generate usage analytics from historical data"""
    
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    try:
        analytics = {}
        
        # Total sessions
        cursor.execute("SELECT COUNT(*) FROM sessions")
        analytics["total_sessions"] = cursor.fetchone()[0]
        
        # Success rate
        cursor.execute("SELECT COUNT(*) FROM sessions WHERE success = 1")
        successful_sessions = cursor.fetchone()[0]
        analytics["overall_success_rate"] = (
            (successful_sessions / analytics["total_sessions"]) * 100 
            if analytics["total_sessions"] > 0 else 0
        )
        
        # API usage trends (last 30 days)
        thirty_days_ago = (datetime.now() - timedelta(days=30)).isoformat()
        cursor.execute("""
            SELECT api_provider, SUM(call_count) 
            FROM api_usage 
            WHERE timestamp > ? 
            GROUP BY api_provider
        """, (thirty_days_ago,))
        
        api_usage_30d = dict(cursor.fetchall())
        analytics["api_usage_last_30_days"] = api_usage_30d
        
        # Average processing time
        cursor.execute("SELECT AVG(total_processing_time) FROM sessions WHERE total_processing_time > 0")
        avg_time = cursor.fetchone()[0]
        analytics["average_processing_time"] = round(avg_time, 2) if avg_time else 0
        
        # Most common recommendations
        cursor.execute("""
            SELECT recommendation, COUNT(*) 
            FROM portfolio_analysis 
            GROUP BY recommendation 
            ORDER BY COUNT(*) DESC
        """)
        recommendation_counts = dict(cursor.fetchall())
        analytics["recommendation_distribution"] = recommendation_counts
        
        # Peak usage times (hour of day)
        cursor.execute("""
            SELECT strftime('%H', start_time) as hour, COUNT(*) 
            FROM sessions 
            GROUP BY hour 
            ORDER BY COUNT(*) DESC 
            LIMIT 3
        """)
        peak_hours = cursor.fetchall()
        analytics["peak_usage_hours"] = [int(hour) for hour, _ in peak_hours]
        
        return analytics
        
    finally:
        conn.close()


def calculate_cost_metrics(
    api_usage_data: Dict[str, Any],
    agent_performance_data: Dict[str, Any]
) -> Dict[str, Any]:
    """Calculate cost and efficiency metrics"""
    
    total_cost = api_usage_data.get("total_estimated_cost", 0)
    total_time = agent_performance_data.get("avg_processing_time", 0)
    total_calls = api_usage_data.get("total_api_calls", 0)
    
    return {
        "cost_per_analysis": round(total_cost, 4),
        "api_calls_per_analysis": total_calls,
        "cost_per_api_call": round(total_cost / total_calls, 6) if total_calls > 0 else 0,
        "time_efficiency": {
            "seconds_per_analysis": round(total_time, 2),
            "api_calls_per_second": round(total_calls / total_time, 2) if total_time > 0 else 0
        },
        "cost_breakdown": api_usage_data.get("estimated_costs_by_provider", {}),
        "efficiency_score": calculate_efficiency_score(total_cost, total_time, total_calls)
    }


def calculate_efficiency_score(cost: float, time: float, calls: int) -> float:
    """Calculate overall efficiency score (0-100)"""
    
    # Simple efficiency scoring based on cost and time
    # Lower cost and time = higher efficiency
    
    base_score = 100
    
    # Deduct for high cost
    if cost > 0.10:  # More than 10 cents
        base_score -= min(30, cost * 100)
    
    # Deduct for long processing time
    if time > 60:  # More than 1 minute
        base_score -= min(20, time / 3)
    
    # Bonus for reasonable API usage
    if 10 <= calls <= 50:  # Reasonable range
        base_score += 5
    elif calls > 100:  # Too many calls
        base_score -= 10
    
    return max(0, min(100, base_score))


def generate_session_id() -> str:
    """Generate unique session ID"""
    return f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(datetime.now()) % 10000:04d}"


# Export the agent function
__all__ = ["usage_tracking_agent_node"]