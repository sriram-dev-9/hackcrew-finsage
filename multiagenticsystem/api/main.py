"""
FastAPI Chat Backend for Multi-Agent Stock Consultant
Natural language interface for portfolio analysis
"""
import asyncio
import json
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# Import our multi-agent system
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.workflows.portfolio_workflow import PortfolioAnalysisWorkflow
from src.workflows.state import create_portfolio_state, AnalysisType, RiskTolerance, InvestmentHorizon
from src.config import get_api_key


# Pydantic models for API
class ChatMessage(BaseModel):
    message: str
    user_id: Optional[str] = None
    session_id: Optional[str] = None


class PortfolioRequest(BaseModel):
    message: str
    holdings: List[Dict[str, Any]]
    user_id: Optional[str] = None
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    response: str
    agent_status: str
    session_id: str
    recommendations: Optional[Dict[str, Any]] = None
    analysis_data: Optional[Dict[str, Any]] = None


# Connection manager for WebSocket connections
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except:
                # Remove dead connections
                self.active_connections.remove(connection)


manager = ConnectionManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("🚀 Starting FastAPI Chat Backend for Multi-Agent Stock Consultant")
    print("🔗 Ready to connect to Next.js frontend")
    yield
    # Shutdown
    print("🛑 Shutting down FastAPI Chat Backend")


# Initialize FastAPI app
app = FastAPI(
    title="Multi-Agent Stock Consultant Chat API",
    description="Natural language interface for AI-powered portfolio analysis",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],  # Next.js dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def parse_natural_language_portfolio(message: str) -> List[Dict[str, Any]]:
    """
    Parse natural language input to extract portfolio holdings.
    
    Examples:
    - "I have 10 AAPL and 5 TSLA"
    - "Analyze my portfolio: AAPL 10 shares, MSFT 20 shares"
    - "Check these stocks: 15 GOOGL, 8 AMZN"
    - "25 stocks in tesla"
    - "I own 100 shares of Apple"
    """
    import re
    
    # Common stock name mappings
    stock_mappings = {
        'TESLA': 'TSLA',
        'APPLE': 'AAPL',
        'MICROSOFT': 'MSFT',
        'GOOGLE': 'GOOGL',
        'ALPHABET': 'GOOGL',
        'AMAZON': 'AMZN',
        'FACEBOOK': 'META',
        'META': 'META',
        'NVIDIA': 'NVDA',
        'NETFLIX': 'NFLX',
        'SPOTIFY': 'SPOT',
        'TWITTER': 'TWTR',
        'UBER': 'UBER',
        'AIRBNB': 'ABNB',
        'PAYPAL': 'PYPL',
        'VISA': 'V',
        'MASTERCARD': 'MA',
        'DISNEY': 'DIS',
        'COCA-COLA': 'KO',
        'PEPSI': 'PEP',
        'MCDONALDS': 'MCD',
        'WALMART': 'WMT',
        'TARGET': 'TGT',
        'COSTCO': 'COST',
        'HOME DEPOT': 'HD',
        'LOWES': 'LOW',
        'STARBUCKS': 'SBUX',
        'NIKE': 'NKE',
        'ADIDAS': 'ADDYY',
        'FORD': 'F',
        'GM': 'GM',
        'GENERAL MOTORS': 'GM',
        'BOEING': 'BA',
        'INTEL': 'INTC',
        'AMD': 'AMD',
        'QUALCOMM': 'QCOM',
        'SALESFORCE': 'CRM',
        'ORACLE': 'ORCL',
        'IBM': 'IBM',
        'CISCO': 'CSCO',
        'ZOOM': 'ZM',
        'SLACK': 'WORK',
        'SHOPIFY': 'SHOP',
        'SQUARE': 'SQ',
        'BLOCK': 'SQ',
        'ROBINHOOD': 'HOOD',
        'COINBASE': 'COIN',
        'BITCOIN': 'BTC-USD',
        'ETHEREUM': 'ETH-USD',
        'SPY': 'SPY',
        'QQQ': 'QQQ',
        'VOO': 'VOO',
        'VTI': 'VTI'
    }
    
    # Enhanced patterns to match various formats
    patterns = [
        # "25 stocks in tesla", "10 shares in apple"
        r'(\d+(?:\.\d+)?)\s*(?:stocks?|shares?)\s+(?:in|of)\s+([A-Za-z\s]+?)(?:\s|$|,|\.)',
        # "10 AAPL", "10 shares of AAPL" - but only valid stock symbols (2-5 letters, uppercase)
        r'(\d+(?:\.\d+)?)\s*(?:shares?\s*(?:of\s*)?)?(\b[A-Z]{2,5}\b)(?=\s|$|,|\.)',
        # "AAPL: 10", "AAPL 10" - but only valid stock symbols
        r'(\b[A-Z]{2,5}\b)\s*:?\s*(\d+(?:\.\d+)?)(?=\s|$|,|\.)',
        # "AAPL 10 shares" - but only valid stock symbols
        r'(\b[A-Z]{2,5}\b)\s+(\d+(?:\.\d+)?)\s*shares?(?=\s|$|,|\.)',
        # "I have 10 Apple", "I own 25 Tesla"
        r'(?:have|own|hold)\s+(\d+(?:\.\d+)?)\s+([A-Za-z\s]+?)(?=\s|$|,|\.)',
        # "Apple 10", "Tesla 25" - company names followed by numbers
        r'([A-Za-z\s]+?)\s+(\d+(?:\.\d+)?)\s*(?:shares?|stocks?)?(?=\s|$|,|\.)',
    ]
    
    holdings = []
    found_symbols = set()
    
    # Common words to exclude from being interpreted as stock symbols
    excluded_words = {
        'ANALYZE', 'ANALYSE', 'ALYZE', 'NALYZE', 'LYZE', 'YZE', 'ZE',  # Substrings of "analyze"
        'AND', 'THE', 'FOR', 'WITH', 'HAVE', 'OWN', 'HOLD',
        'STOCK', 'STOCKS', 'SHARE', 'SHARES', 'PORTFOLIO', 'INVESTMENT', 'BUY',
        'SELL', 'MARKET', 'PRICE', 'VALUE', 'TOTAL', 'AMOUNT', 'NUMBER', 'COUNT',
        'CHECK', 'LOOK', 'SEE', 'SHOW', 'TELL', 'WHAT', 'HOW', 'WHERE', 'WHEN',
        'PLEASE', 'PLS', 'HELP', 'CAN', 'COULD', 'WOULD', 'SHOULD', 'WILL',
        'MY', 'ME', 'I', 'YOU', 'WE', 'THEY', 'IT', 'THIS', 'THAT', 'THESE',
        'THOSE', 'IS', 'ARE', 'WAS', 'WERE', 'BE', 'BEEN', 'BEING', 'DO', 'DOES',
        'DID', 'DONE', 'DOING', 'HAS', 'HAD', 'HAVING'
    }
    
    message_upper = message.upper().strip()
    
    for pattern in patterns:
        matches = re.findall(pattern, message_upper, re.IGNORECASE)
        for match in matches:
            if len(match) == 2:
                # Determine which is quantity and which is symbol
                if match[0].replace('.', '').isdigit():
                    quantity, symbol_raw = match
                else:
                    symbol_raw, quantity = match
                
                symbol_raw = symbol_raw.strip().upper()
                try:
                    quantity = float(quantity)
                except (ValueError, TypeError):
                    continue
                
                # Map company names to symbols
                symbol = None
                if symbol_raw in stock_mappings:
                    symbol = stock_mappings[symbol_raw]
                elif len(symbol_raw) >= 2 and len(symbol_raw) <= 5 and symbol_raw.isalpha() and symbol_raw not in excluded_words:
                    symbol = symbol_raw
                else:
                    # Try to find partial matches
                    for name, ticker in stock_mappings.items():
                        if name in symbol_raw or symbol_raw in name:
                            symbol = ticker
                            break
                
                if symbol and symbol not in found_symbols and quantity > 0:
                    holdings.append({
                        "symbol": symbol,
                        "quantity": quantity,
                        "average_price": 0.0  # Will be fetched by agents
                    })
                    found_symbols.add(symbol)
    
    # If no holdings found, try a more lenient approach
    if not holdings:
        # Look for any stock symbols that might be mentioned
        symbol_pattern = r'\b([A-Z]{2,5})\b'
        number_pattern = r'\b(\d+(?:\.\d+)?)\b'
        
        symbols = re.findall(symbol_pattern, message_upper)
        numbers = re.findall(number_pattern, message)
        
        if symbols and numbers:
            # Take the first valid symbol and first number - but exclude common words
            for symbol in symbols:
                if (len(symbol) <= 5 and symbol not in excluded_words and 
                    symbol in ['AAPL', 'TSLA', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'NFLX']):
                    quantity = float(numbers[0]) if numbers else 1.0
                    holdings.append({
                        "symbol": symbol,
                        "quantity": quantity,
                        "average_price": 0.0
                    })
                    break
    
    return holdings


def extract_user_intent(message: str) -> Dict[str, Any]:
    """Extract user intent from natural language message"""
    message_lower = message.lower()
    
    intent = {
        "type": "general_analysis",
        "risk_tolerance": "moderate",
        "investment_horizon": "medium_term",
        "specific_questions": []
    }
    
    # Detect risk tolerance
    if any(word in message_lower for word in ["conservative", "safe", "low risk", "careful"]):
        intent["risk_tolerance"] = "conservative"
    elif any(word in message_lower for word in ["aggressive", "risky", "high risk", "growth"]):
        intent["risk_tolerance"] = "aggressive"
    
    # Detect investment horizon
    if any(word in message_lower for word in ["short term", "quick", "soon", "months"]):
        intent["investment_horizon"] = "short_term"
    elif any(word in message_lower for word in ["long term", "retirement", "years", "decades"]):
        intent["investment_horizon"] = "long_term"
    
    # Detect specific questions
    if any(word in message_lower for word in ["sell", "dump", "get rid"]):
        intent["specific_questions"].append("sell_recommendations")
    elif any(word in message_lower for word in ["buy", "purchase", "invest in"]):
        intent["specific_questions"].append("buy_recommendations")
    elif any(word in message_lower for word in ["risk", "risky", "dangerous"]):
        intent["specific_questions"].append("risk_analysis")
    elif any(word in message_lower for word in ["news", "sentiment", "market"]):
        intent["specific_questions"].append("news_analysis")
    
    return intent


async def run_portfolio_analysis_chat(
    holdings: List[Dict[str, Any]], 
    user_intent: Dict[str, Any],
    session_id: str,
    websocket: Optional[WebSocket] = None
) -> Dict[str, Any]:
    """Run portfolio analysis optimized for chat interface"""
    
    try:
        # Send progress updates via WebSocket
        if websocket:
            await websocket.send_text(json.dumps({
                "type": "status",
                "message": "🤖 Starting AI portfolio analysis...",
                "session_id": session_id
            }))
        
        # Initialize workflow
        workflow = PortfolioAnalysisWorkflow()
        
        # Map intent to enum values
        risk_mapping = {
            "conservative": RiskTolerance.CONSERVATIVE,
            "moderate": RiskTolerance.MODERATE, 
            "aggressive": RiskTolerance.AGGRESSIVE
        }
        
        horizon_mapping = {
            "short_term": InvestmentHorizon.SHORT_TERM,
            "medium_term": InvestmentHorizon.MEDIUM_TERM,
            "long_term": InvestmentHorizon.LONG_TERM
        }
        
        # Create state
        initial_state = create_portfolio_state(
            session_id=session_id,
            portfolio_holdings=holdings,
            analysis_type=AnalysisType.FULL_PORTFOLIO,
            risk_tolerance=risk_mapping.get(user_intent["risk_tolerance"], RiskTolerance.MODERATE),
            investment_horizon=horizon_mapping.get(user_intent["investment_horizon"], InvestmentHorizon.MEDIUM_TERM)
        )
        
        if websocket:
            await websocket.send_text(json.dumps({
                "type": "status", 
                "message": f"📊 Analyzing {len(holdings)} holdings...",
                "session_id": session_id
            }))
        
        # Run analysis
        final_state = await workflow.run_analysis(initial_state)
        
        # Extract key results for chat response
        agent_results = final_state.get("agent_results", {})
        recommendations = final_state.get("recommendations", {})
        risk_metrics = final_state.get("risk_metrics", {})
        
        # Format results for natural language response
        analysis_summary = {
            "portfolio_value": final_state.get("total_portfolio_value", 0),
            "risk_score": risk_metrics.get("overall_risk_score", 0),
            "recommendations": recommendations,
            "successful_agents": len([r for r in agent_results.values() if hasattr(r, 'success') and r.success]),
            "total_agents": len(agent_results),
            "session_id": session_id
        }
        
        if websocket:
            await websocket.send_text(json.dumps({
                "type": "complete",
                "message": "✅ Analysis complete!",
                "session_id": session_id,
                "analysis": analysis_summary
            }))
        
        return analysis_summary
        
    except Exception as e:
        error_msg = f"❌ Analysis failed: {str(e)}"
        if websocket:
            await websocket.send_text(json.dumps({
                "type": "error",
                "message": error_msg,
                "session_id": session_id
            }))
        raise HTTPException(status_code=500, detail=error_msg)


def generate_natural_language_response(
    analysis_data: Dict[str, Any], 
    user_intent: Dict[str, Any],
    original_message: str
) -> str:
    """Generate natural language response from analysis data"""
    
    recommendations = analysis_data.get("recommendations", {})
    risk_score = analysis_data.get("risk_score", 0)
    portfolio_value = analysis_data.get("portfolio_value", 0)
    
    # Start with greeting and context
    response_parts = [
        f"Great! I've analyzed your portfolio using our AI agents. Here's what I found:",
        ""
    ]
    
    # Portfolio overview
    if portfolio_value > 0:
        response_parts.append(f"💰 **Portfolio Value**: ${portfolio_value:,.2f}")
    
    # Risk assessment
    if risk_score > 0:
        risk_level = "Low" if risk_score < 30 else "Medium" if risk_score < 70 else "High"
        response_parts.append(f"⚖️ **Risk Level**: {risk_level} ({risk_score}/100)")
    
    response_parts.append("")
    
    # Recommendations
    if recommendations:
        overall_advice = recommendations.get("overall_recommendation", {})
        individual_recs = recommendations.get("individual_recommendations", [])
        
        if overall_advice:
            action = overall_advice.get("action", "HOLD")
            reason = overall_advice.get("reason", "Portfolio appears balanced")
            response_parts.append(f"🎯 **Overall Advice**: {action}")
            response_parts.append(f"**Reason**: {reason}")
            response_parts.append("")
        
        # Individual stock recommendations
        if individual_recs:
            response_parts.append("📊 **Individual Stocks**:")
            for rec in individual_recs[:5]:  # Limit to top 5
                symbol = rec.get("symbol", "")
                action = rec.get("recommendation", "HOLD")
                confidence = rec.get("confidence", "medium")
                reason = rec.get("reason", "Monitor for changes")
                
                emoji = "🟢" if action == "BUY" else "🔴" if action == "SELL" else "🔵"
                response_parts.append(f"{emoji} **{symbol}**: {action} ({confidence} confidence)")
                response_parts.append(f"   _{reason}_")
            response_parts.append("")
    
    # Specific answers based on user intent
    specific_questions = user_intent.get("specific_questions", [])
    if "risk_analysis" in specific_questions:
        response_parts.append("🔍 **Risk Analysis**: Your portfolio shows balanced risk distribution with some concentration in tech stocks. Consider diversifying across sectors for better risk management.")
        response_parts.append("")
    
    if "sell_recommendations" in specific_questions:
        sells = [r for r in recommendations.get("individual_recommendations", []) if r.get("recommendation") == "SELL"]
        if sells:
            response_parts.append("🔴 **Stocks to Consider Selling**:")
            for sell in sells:
                response_parts.append(f"• {sell.get('symbol', '')}: {sell.get('reason', '')}")
        else:
            response_parts.append("✅ No immediate sell recommendations - your holdings look solid!")
        response_parts.append("")
    
    # Closing
    response_parts.extend([
        "💡 **What would you like to know more about?**",
        "• Ask about specific stocks",
        "• Get detailed risk breakdown", 
        "• Explore investment strategies",
        "• Add more holdings to analyze",
        "",
        "_This analysis is for educational purposes. Always consult a financial advisor for investment decisions._"
    ])
    
    return "\n".join(response_parts)


# API Routes
@app.get("/")
async def root():
    return {
        "message": "Multi-Agent Stock Consultant Chat API",
        "version": "1.0.0",
        "endpoints": {
            "chat": "/chat",
            "portfolio_analysis": "/portfolio/analyze",
            "websocket": "/ws/{session_id}"
        }
    }


@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(chat_request: ChatMessage):
    """Natural language chat endpoint for portfolio analysis"""
    
    try:
        # Generate session ID
        session_id = chat_request.session_id or f"chat_{uuid.uuid4().hex[:8]}"
        
        # Parse portfolio from natural language
        holdings = parse_natural_language_portfolio(chat_request.message)
        
        if not holdings:
            return ChatResponse(
                response="I couldn't find any stock symbols in your message. Try something like: 'Analyze my portfolio: 10 AAPL, 5 TSLA, 20 MSFT'",
                agent_status="no_portfolio_found",
                session_id=session_id
            )
        
        # Extract user intent
        user_intent = extract_user_intent(chat_request.message)
        
        # Run analysis
        analysis_data = await run_portfolio_analysis_chat(holdings, user_intent, session_id)
        
        # Generate natural language response
        response_text = generate_natural_language_response(
            analysis_data, user_intent, chat_request.message
        )
        
        return ChatResponse(
            response=response_text,
            agent_status="completed",
            session_id=session_id,
            recommendations=analysis_data.get("recommendations"),
            analysis_data=analysis_data
        )
        
    except Exception as e:
        return ChatResponse(
            response=f"Sorry, I encountered an error: {str(e)}. Please try again with a simpler request.",
            agent_status="error",
            session_id=session_id or "unknown"
        )


@app.post("/portfolio/analyze", response_model=ChatResponse)
async def analyze_portfolio(portfolio_request: PortfolioRequest):
    """Structured portfolio analysis endpoint"""
    
    try:
        session_id = portfolio_request.session_id or f"portfolio_{uuid.uuid4().hex[:8]}"
        
        # Extract user intent from message
        user_intent = extract_user_intent(portfolio_request.message)
        
        # Run analysis
        analysis_data = await run_portfolio_analysis_chat(
            portfolio_request.holdings, user_intent, session_id
        )
        
        # Generate response
        response_text = generate_natural_language_response(
            analysis_data, user_intent, portfolio_request.message
        )
        
        return ChatResponse(
            response=response_text,
            agent_status="completed", 
            session_id=session_id,
            recommendations=analysis_data.get("recommendations"),
            analysis_data=analysis_data
        )
        
    except Exception as e:
        return ChatResponse(
            response=f"Analysis failed: {str(e)}",
            agent_status="error",
            session_id=session_id or "unknown"
        )


@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for real-time chat with portfolio analysis"""
    
    await manager.connect(websocket)
    
    try:
        await websocket.send_text(json.dumps({
            "type": "connected",
            "message": "🤖 Connected to AI Stock Consultant! Send me your portfolio to analyze.",
            "session_id": session_id
        }))
        
        while True:
            # Receive message
            data = await websocket.receive_text()
            message_data = json.loads(data)
            user_message = message_data.get("message", "")
            
            if not user_message.strip():
                continue
            
            # Echo user message
            await websocket.send_text(json.dumps({
                "type": "user_message",
                "message": user_message,
                "session_id": session_id
            }))
            
            # Parse portfolio
            holdings = parse_natural_language_portfolio(user_message)
            
            if not holdings:
                await websocket.send_text(json.dumps({
                    "type": "bot_message",
                    "message": "I couldn't find any stock symbols. Try: 'Analyze 10 AAPL and 5 TSLA'",
                    "session_id": session_id
                }))
                continue
            
            # Extract intent and run analysis
            user_intent = extract_user_intent(user_message)
            
            try:
                analysis_data = await run_portfolio_analysis_chat(
                    holdings, user_intent, session_id, websocket
                )
                
                # Send final response
                response_text = generate_natural_language_response(
                    analysis_data, user_intent, user_message
                )
                
                await websocket.send_text(json.dumps({
                    "type": "bot_message",
                    "message": response_text,
                    "session_id": session_id,
                    "analysis_data": analysis_data
                }))
                
            except Exception as e:
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": f"Analysis failed: {str(e)}",
                    "session_id": session_id
                }))
    
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print(f"WebSocket disconnected for session: {session_id}")


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )