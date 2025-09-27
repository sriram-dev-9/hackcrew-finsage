# 📈 Stock Market Consultant Agent

> An intelligent multi-agent system that provides comprehensive stock market analysis, portfolio management, and investment recommendations powered by AI.

[![MIT License](https://img.shields.io/badge/License-MIT-green.svg)](https://choosealicense.com/licenses/mit/)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=flat&logo=fastapi)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-black?style=flat&logo=next.js&logoColor=white)](https://nextjs.org/)

## 🚀 Introduction

The **Stock Market Consultant Agent** is a sophisticated AI-powered platform that combines multiple specialized agents to deliver comprehensive stock market insights. Whether you're a beginner investor or a seasoned trader, our multi-agent system provides personalized analysis, real-time market data, and actionable investment recommendations.

### 🎯 Problem We Solve

Stock markets are confusing for beginners. Apps like Groww or Zerodha show prices, but they don't explain what a beginner should actually do. Students or small investors want simple advice like:

- "You already hold TCS. Risk is high — consider reducing."
- "Your portfolio lacks IT stocks — add Infosys."
- "Your portfolio is 85% tech-heavy — diversify with healthcare stocks."

Currently, they either rely on friends, half-baked YouTube videos, or make random decisions. **Our system changes that.**

### Why Choose Our Platform?

- **🤖 Multi-Agent Intelligence**: 7 specialized AI agents for comprehensive market analysis
- **📊 Real-Time Data**: Live market data integration for up-to-date insights
- **🎯 Personalized Recommendations**: Tailored advice based on your risk profile and goals
- **📈 Portfolio Optimization**: Advanced portfolio analysis and rebalancing suggestions
- **💰 Usage-Based Billing**: Pay only for what you use with transparent pricing
- **🗣️ Plain English**: No jargon, simple explanations for beginners

## ✨ Features

### 🧠 Advanced Multi-Agent System
Our platform uses **7 specialized agents** orchestrated through LangGraph:

1. **Portfolio Data Agent** - Validates and processes user portfolio holdings with error handling
2. **Market Intelligence Agent** - Collects live market data using Finnhub + Yahoo Finance APIs
3. **News Research Agent** - Analyzes market sentiment using Perplexity + Firecrawl for real-time news
4. **Technical Analysis Agent** - 20+ technical indicators, pattern recognition, and chart analysis
5. **Risk Assessment Agent** - Evaluates portfolio risk, diversification, and volatility analysis
6. **Recommendation Engine Agent** - Generates buy/sell/hold decisions with detailed reasoning
7. **Usage Tracking Agent** - Monitors API usage and provides analytics with Flexprice integration

### 📊 Core Capabilities
- **Live Stock Data Integration**: Real-time quotes, historical data, and market metrics via Finnhub/YFinance
- **Portfolio Analysis**: Performance tracking, diversification analysis, and optimization algorithms
- **Risk Management**: Risk profiling, volatility analysis, drawdown protection, and sector allocation
- **News & Sentiment Analysis**: AI-powered news aggregation and sentiment scoring using Perplexity
- **Technical Analysis Suite**: 20+ indicators including RSI, MACD, Bollinger Bands, moving averages
- **Smart Recommendations**: Actionable advice with reasoning in multiple risk levels (conservative, moderate, aggressive)
- **Usage Tracking & Billing**: Transparent usage monitoring with flexible Flexprice integration

### 🖥️ Frontend Dashboard
- Interactive portfolio dashboard with real-time updates
- Advanced data visualization with charts and graphs
- Custom watchlists and intelligent alerts
- Historical performance analysis and backtesting
- Mobile-responsive design with intuitive UX
- Beginner-friendly interface with educational tooltips

### 🎯 What You Get
Instead of confusing charts and numbers, you get clear advice like:

```
🎯 Portfolio Analysis Summary
Portfolio Value: $52,500.00
Holdings: 3 stocks
Risk Score: 6.5/10 (Moderate-High)

📈 Recommendations:
• HOLD AAPL - Strong technical signals, positive sentiment
• REDUCE TSLA - High volatility, consider taking profits  
• ADD MSFT - Portfolio lacks enterprise software exposure
• Overall: Consider rebalancing to reduce tech concentration

⚠️  Risk Alerts:
• 85% concentrated in technology sector
• Missing defensive stocks for stability
• Consider adding healthcare or utilities
```

## 🛠️ Tech Stack

| Technology | Purpose | Why We Use It |
|------------|---------|---------------|
| **Next.js / React.js** | Frontend Framework | Server-side rendering, optimal performance, and modern React features for a responsive user experience |
| **FastAPI** | Backend API | High-performance Python web framework with automatic API documentation and async support |
| **LangChain + LangGraph** | AI Agent Framework | Orchestrates multiple AI agents, manages complex workflows, and enables sophisticated reasoning chains |
| **Google Gemini 2.5 Flash** | Large Language Model | Advanced AI for natural language processing and intelligent decision making |
| **Python + Pydantic** | Backend Language & Validation | Type-safe data validation, excellent ML/AI ecosystem, and robust error handling |
| **Supabase (PostgreSQL)** | Database | Scalable PostgreSQL database with real-time subscriptions, authentication, and edge functions |
| **Pathway** | Real-time Data Processing | Streaming data processing for real-time market analysis and portfolio updates |
| **Finnhub + YFinance APIs** | Market Data | Reliable financial data sources for stock prices, fundamentals, and market information |
| **Perplexity API** | News Research | AI-powered news analysis and sentiment scoring |
| **Firecrawl** | Web Content Extraction | Advanced web scraping for financial news and reports |
| **Flexprice** | Usage-based Billing | Flexible pricing and billing infrastructure for pay-per-use model |

## 🏗️ Architecture

```mermaid
graph TB
    subgraph "Frontend"
        UI[Next.js Dashboard]
        Mobile[Mobile Interface]
    end
    
    subgraph "API Gateway"
        FastAPI[FastAPI Backend]
    end
    
    subgraph "Multi-Agent System (LangGraph)"
        Orchestrator[Central Orchestration Agent]
        
        subgraph "Specialized Agents"
            PortfolioAgent[Portfolio Data Agent]
            MarketAgent[Market Intelligence Agent]
            NewsAgent[News Research Agent]
            TechAgent[Technical Analysis Agent]
            RiskAgent[Risk Assessment Agent]
            RecoAgent[Recommendation Engine]
            TrackAgent[Usage Tracking Agent]
        end
    end
    
    subgraph "External APIs"
        Finnhub[Finnhub API]
        YFinance[YFinance API]
        Perplexity[Perplexity API]
        Firecrawl[Firecrawl API]
        Gemini[Google Gemini 2.5]
    end
    
    subgraph "Data Layer"
        Supabase[(Supabase PostgreSQL)]
        Pathway[Pathway Stream Processing]
        SQLite[(SQLite - Usage Tracking)]
    end
    
    subgraph "Billing"
        Flexprice[Flexprice Billing]
    end
    
    UI --> FastAPI
    Mobile --> FastAPI
    FastAPI --> Orchestrator
    
    Orchestrator --> PortfolioAgent
    Orchestrator --> MarketAgent
    Orchestrator --> NewsAgent
    Orchestrator --> TechAgent
    Orchestrator --> RiskAgent
    Orchestrator --> RecoAgent
    Orchestrator --> TrackAgent
    
    MarketAgent --> Finnhub
    MarketAgent --> YFinance
    NewsAgent --> Perplexity
    NewsAgent --> Firecrawl
    TechAgent --> Gemini
    RecoAgent --> Gemini
    
    PortfolioAgent --> Supabase
    TrackAgent --> SQLite
    TrackAgent --> Flexprice
    
    Finnhub --> Pathway
    YFinance --> Pathway
    Pathway --> Supabase
    
    Orchestrator --> FastAPI
    FastAPI --> UI
    FastAPI --> Mobile
```

## ⚙️ Setup & Installation

### Prerequisites
- Node.js 18+ and npm/yarn
- Python 3.8+
- PostgreSQL (or use Supabase)

### 1. Clone the Repository
```bash
git clone https://github.com/sriram-dev-9/hackcrew-finsage.git
cd stock-market-consultant-agent
```

### 2. Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Frontend Setup
```bash
cd frontend
npm install
# or
yarn install
```

### 4. Environment Variables
Create `.env` files in both backend and frontend directories:

**Backend `.env`:**
```env
# Database
DATABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_anon_key

# AI & LLM
GOOGLE_API_KEY=your_gemini_api_key
OPENAI_API_KEY=your_openai_key

# Market Data APIs
FINNHUB_API_KEY=your_finnhub_key
YAHOO_FINANCE_API_KEY=your_yfinance_key

# News & Research
PERPLEXITY_API_KEY=your_perplexity_key
FIRECRAWL_API_KEY=your_firecrawl_key

# Billing & Analytics
FLEXPRICE_API_KEY=your_flexprice_key
PATHWAY_LICENSE_KEY=your_pathway_license
```

**Frontend `.env.local`:**
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_SUPABASE_URL=your_supabase_url
NEXT_PUBLIC_SUPABASE_ANON_KEY=your_supabase_anon_key
```

### 5. Database Setup
```bash
# Run database migrations
cd backend
alembic upgrade head
```

### 6. Run the Application
```bash
# Terminal 1: Backend
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2: Frontend
cd frontend
npm run dev
# or
yarn dev
```

Visit `http://localhost:3000` to access the application.

## 🎮 Usage Examples

### Python API
```python
from src.workflows.portfolio_workflow import run_portfolio_analysis

# Define your portfolio
portfolio = [
    {"symbol": "AAPL", "quantity": 10, "average_price": 150.00},
    {"symbol": "GOOGL", "quantity": 5, "average_price": 2500.00},
    {"symbol": "TSLA", "quantity": 8, "average_price": 200.00}
]

# Run comprehensive analysis
result = await run_portfolio_analysis(
    portfolio_holdings=portfolio,
    risk_tolerance="moderate",
    investment_horizon="long_term"
)

# Get recommendations
recommendations = result['analysis_results']['recommendations']
print(recommendations['summary'])
```

### Command Line Interface
```bash
# Run the main application
python main.py

# Run with specific portfolio
python main.py --portfolio portfolio_example.json

# Run web interface
python -m src.ui.app
```

## 🧪 Testing

```bash
# Run all tests
python -m pytest tests/

# Run specific test
python -m pytest tests/test_portfolio_analysis.py

# Run with sample portfolio
python tests/run_sample_analysis.py

# Frontend tests
cd frontend
npm test
```

## 📈 Project Structure

```
stock-market-consultant-agent/
├── backend/
│   ├── src/
│   │   ├── agents/           # 7 specialized AI agents
│   │   ├── workflows/        # LangGraph workflow orchestration
│   │   ├── tools/           # External API integrations  
│   │   ├── config/          # Configuration and model setup
│   │   ├── database/        # Usage tracking and persistence
│   │   └── ui/              # Backend UI components
│   ├── tests/               # Backend test suite
│   ├── requirements.txt     # Python dependencies
│   └── main.py              # FastAPI application entry
├── frontend/
│   ├── components/          # React components
│   ├── pages/              # Next.js pages
│   ├── styles/             # CSS and styling
│   ├── utils/              # Frontend utilities
│   └── package.json        # Node dependencies
├── output/                  # Generated reports and analysis
├── examples/                # Sample portfolios and usage
└── docs/                    # Additional documentation
```

## 🗺️ Roadmap

### Phase 1 (Current)
- ✅ Multi-agent system with 7 specialized agents
- ✅ Real-time market data integration (Finnhub + YFinance)
- ✅ AI-powered news sentiment analysis (Perplexity + Firecrawl)
- ✅ Advanced technical analysis with 20+ indicators
- ✅ Risk assessment and portfolio optimization
- ✅ Usage tracking and Flexprice billing integration
- ✅ LangGraph orchestration with Google Gemini 2.5

### Phase 2 (Next 3 months)
- 🔄 Mobile app interface with React Native
- 🔄 Real-time portfolio tracking with WebSocket connections  
- 🔄 Advanced options and derivatives analysis
- 🔄 Integration with major broker APIs (Zerodha, Groww)
- 🔄 Machine learning price prediction models
- 🔄 Social sentiment analysis from Twitter/Reddit
- 🔄 Portfolio optimization algorithms with backtesting

### Phase 3 (6 months)
- 📋 Educational content recommendations for beginners
- 📋 Advanced risk management with stop-loss automation
- 📋 Multi-asset portfolio support (crypto, bonds, commodities)
- 📋 Institutional features for wealth managers
- 📋 API marketplace

### Development Process
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass (`pytest` for backend, `npm test` for frontend)
6. Commit your changes (`git commit -m 'Add some amazing feature'`)
7. Push to the branch (`git push origin feature/amazing-feature`)
8. Open a Pull Request

### Code Style
- Backend: Follow PEP 8, use `black` and `isort`
- Frontend: Use Prettier and ESLint configurations
- Write comprehensive tests for new features
- Update documentation as needed



---

<div align="center">

**Built with ❤️ by the HackCrew Team**

[Website](https://hackcrew-finsage.vercel.app/) 
</div>