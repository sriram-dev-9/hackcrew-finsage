# 📈 Stock Market Consultant Agent

> An intelligent multi-agent system that provides comprehensive stock market analysis, portfolio management, and investment recommendations powered by AI.

[![MIT License](https://img.shields.io/badge/License-MIT-green.svg)](https://choosealicense.com/licenses/mit/)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=flat&logo=fastapi)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-black?style=flat&logo=next.js&logoColor=white)](https://nextjs.org/)

## 🚀 Introduction

The **Stock Market Consultant Agent** is a sophisticated AI-powered platform that combines multiple specialized agents to deliver comprehensive stock market insights. Whether you're a beginner investor or a seasoned trader, our multi-agent system provides personalized analysis, real-time market data, and actionable investment recommendations.

### Why Choose Our Platform?

- **🤖 Multi-Agent Intelligence**: Specialized AI agents for different aspects of market analysis
- **📊 Real-Time Data**: Live market data integration for up-to-date insights
- **🎯 Personalized Recommendations**: Tailored advice based on your risk profile and goals
- **📈 Portfolio Optimization**: Advanced portfolio analysis and rebalancing suggestions
- **💰 Usage-Based Billing**: Pay only for what you use with transparent pricing

## ✨ Features

### 🧠 Multi-Agent System
- **Central Orchestration Agent**: Coordinates all specialized agents
- **Market Analysis Agent**: Provides market trends and sector analysis
- **News Sentiment Agent**: Analyzes market news and sentiment
- **Portfolio Management Agent**: Optimizes portfolio allocation
- **Technical Analysis Agent**: Performs chart analysis and technical indicators
- **Risk Assessment Agent**: Evaluates investment risks
- **Recommendation Engine**: Generates personalized investment advice

### 📊 Core Capabilities
- **Live Stock Data Integration**: Real-time quotes, historical data, and market metrics
- **Portfolio Analysis**: Performance tracking, diversification analysis, and optimization
- **Risk Management**: Risk profiling, volatility analysis, and drawdown protection
- **News & Sentiment Analysis**: Market news aggregation and sentiment scoring
- **Usage Tracking & Billing**: Transparent usage monitoring with flexible pricing

### 🖥️ Frontend Dashboard
- Interactive portfolio dashboard
- Real-time market data visualization
- Custom watchlists and alerts
- Historical performance charts
- Mobile-responsive design

## 🛠️ Tech Stack

| Technology | Purpose | Why We Use It |
|------------|---------|---------------|
| **Next.js / React.js** | Frontend Framework | Server-side rendering, optimal performance, and modern React features for a responsive user experience |
| **FastAPI** | Backend API | High-performance Python web framework with automatic API documentation and async support |
| **LangChain + LangGraph** | AI Agent Framework | Orchestrates multiple AI agents, manages complex workflows, and enables sophisticated reasoning chains |
| **Python + Pydantic** | Backend Language & Validation | Type-safe data validation, excellent ML/AI ecosystem, and robust error handling |
| **Supabase (PostgreSQL)** | Database | Scalable PostgreSQL database with real-time subscriptions, authentication, and edge functions |
| **Pathway** | Real-time Data Processing | Streaming data processing for real-time market analysis and portfolio updates |
| **YFinance / Finnhub APIs** | Market Data | Reliable financial data sources for stock prices, fundamentals, and market information |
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
    
    subgraph "Multi-Agent System"
        Orchestrator[Central Orchestration Agent]
        
        subgraph "Specialized Agents"
            MarketAgent[Market Analysis Agent]
            NewsAgent[News Sentiment Agent]
            PortfolioAgent[Portfolio Management Agent]
            TechAgent[Technical Analysis Agent]
            RiskAgent[Risk Assessment Agent]
            RecoAgent[Recommendation Engine]
            TrackAgent[Usage Tracking Agent]
        end
    end
    
    subgraph "External APIs"
        YFinance[YFinance API]
        Finnhub[Finnhub API]
        NewsAPI[News APIs]
    end
    
    subgraph "Data Layer"
        Supabase[(Supabase PostgreSQL)]
        Pathway[Pathway Stream Processing]
    end
    
    subgraph "Billing"
        Flexprice[Flexprice Billing]
    end
    
    UI --> FastAPI
    Mobile --> FastAPI
    FastAPI --> Orchestrator
    
    Orchestrator --> MarketAgent
    Orchestrator --> NewsAgent
    Orchestrator --> PortfolioAgent
    Orchestrator --> TechAgent
    Orchestrator --> RiskAgent
    Orchestrator --> RecoAgent
    Orchestrator --> TrackAgent
    
    MarketAgent --> YFinance
    MarketAgent --> Finnhub
    NewsAgent --> NewsAPI
    
    PortfolioAgent --> Supabase
    TrackAgent --> Supabase
    TrackAgent --> Flexprice
    
    YFinance --> Pathway
    Finnhub --> Pathway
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
DATABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_anon_key
FINNHUB_API_KEY=your_finnhub_key
OPENAI_API_KEY=your_openai_key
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

## 🗺️ Roadmap

### Phase 1 (Current)
- ✅ Multi-agent system implementation
- ✅ Basic portfolio analysis
- ✅ Real-time data integration
- ✅ Usage tracking and billing

### Phase 2 (Next 3 months)
- 🔄 Advanced technical analysis indicators
- 🔄 Machine learning price prediction models
- 🔄 Social sentiment analysis from Twitter/Reddit
- 🔄 Options and derivatives analysis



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