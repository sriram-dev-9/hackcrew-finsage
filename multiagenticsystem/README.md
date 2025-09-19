# Stock Consultant Multi-Agent System

A sophisticated multi-agent system for stock portfolio analysis and investment recommendations. Built with the latest LangGraph and LangChain patterns, this system provides intelligent, actionable investment advice in plain English.

## 🎯 Problem Statement

Stock markets are confusing for beginners. Apps like Groww or Zerodha show prices, but they don't explain what a beginner should actually do. Students or small investors want simple advice like:

- "You already hold TCS. Risk is high — consider reducing."
- "Your portfolio lacks IT stocks — add Infosys."

Currently, they either rely on friends, half-baked YouTube videos, or make random decisions.

## 🤖 What This System Provides

A **Stock Consultant Agent** that:

1. ✅ Takes user's portfolio as input
2. ✅ Uses live/updated stock data (Finnhub, Yahoo Finance)
3. ✅ Analyzes news sentiment (Perplexity, Firecrawl)
4. ✅ Provides buy/sell/hold advice in simple terms
5. ✅ Suggests diversification opportunities
6. ✅ Tracks usage and generates reports

## 🏗️ Architecture

### Multi-Agent System Design

Our system uses **7 specialized agents** orchestrated through LangGraph:

1. **Portfolio Data Agent** - Validates and processes user portfolio holdings
2. **Market Intelligence Agent** - Collects live market data using Finnhub + yfinance
3. **News Research Agent** - Analyzes sentiment using Perplexity + Firecrawl
4. **Technical Analysis Agent** - Advanced technical indicators and pattern recognition  
5. **Risk Assessment Agent** - Evaluates portfolio risk and diversification
6. **Recommendation Engine Agent** - Generates buy/sell/hold decisions with reasoning
7. **Usage Tracking Agent** - Tracks queries and provides analytics

### Technology Stack

- **Framework**: LangGraph + LangChain (latest patterns)
- **LLM**: Google Gemini 2.5 Flash
- **Data Sources**: 
  - Finnhub API (live market data)
  - Yahoo Finance (historical data)
  - Perplexity API (news research)
  - Firecrawl (web content extraction)
- **State Management**: Advanced stateful workflows
- **Database**: SQLite for usage tracking
- **UI**: Streamlit for simple user interface

## 🚀 Features

### Core Capabilities
- **Portfolio Analysis**: Comprehensive analysis of current holdings
- **Live Market Data**: Real-time price and market information
- **News Sentiment**: AI-powered news analysis and sentiment scoring
- **Technical Analysis**: 20+ technical indicators and pattern recognition
- **Risk Assessment**: Portfolio diversification and risk scoring
- **Smart Recommendations**: Actionable buy/sell/hold advice with reasoning

### User Experience
- **Plain English**: No jargon, simple explanations
- **Beginner Friendly**: Designed for students and small investors
- **Usage Tracking**: See your query history and report analytics
- **Multiple Risk Levels**: Conservative, moderate, aggressive strategies
- **Investment Horizons**: Short-term, medium-term, long-term advice

## 📦 Installation

```bash
# Clone the repository
git clone <repo-url>
cd multiagenticsystem

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your API keys
```

## 🔑 Required API Keys

Add these to your `.env` file:

```bash
# Google Gemini API
GOOGLE_API_KEY=your_gemini_api_key

# Finnhub API
FINNHUB_API_KEY=your_finnhub_api_key

# Perplexity API  
PERPLEXITY_API_KEY=your_perplexity_api_key

# Firecrawl API
FIRECRAWL_API_KEY=your_firecrawl_api_key
```

## 🎮 Usage

### Command Line Interface

```bash
# Run the main application
python main.py

# Run with specific portfolio
python main.py --portfolio portfolio_example.json

# Run web interface
python -m src.ui.app
```

### Python API

```python
from src.workflows.portfolio_workflow import run_portfolio_analysis

# Define your portfolio
portfolio = [
    {"symbol": "AAPL", "quantity": 10, "average_price": 150.00},
    {"symbol": "GOOGL", "quantity": 5, "average_price": 2500.00},
    {"symbol": "TSLA", "quantity": 8, "average_price": 200.00}
]

# Run analysis
result = await run_portfolio_analysis(
    portfolio_holdings=portfolio,
    risk_tolerance="moderate",
    investment_horizon="long_term"
)

# Get recommendations
recommendations = result['analysis_results']['recommendations']
print(recommendations['summary'])
```

## 📊 Example Output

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

## 🧪 Testing

```bash
# Run all tests
python -m pytest tests/

# Run specific test
python -m pytest tests/test_portfolio_analysis.py

# Run with sample portfolio
python tests/run_sample_analysis.py
```

## 📈 Project Structure

```
multiagenticsystem/
├── src/
│   ├── agents/           # Specialized AI agents
│   ├── workflows/        # LangGraph workflow orchestration
│   ├── tools/           # External API integrations  
│   ├── config/          # Configuration and model setup
│   ├── database/        # Usage tracking and persistence
│   └── ui/              # User interface components
├── tests/               # Test suite
├── output/              # Generated reports and analysis
├── examples/            # Sample portfolios and usage
└── docs/                # Additional documentation
```

## 🎯 Roadmap

- [ ] Mobile app interface
- [ ] Real-time portfolio tracking
- [ ] Advanced options analysis
- [ ] Integration with broker APIs
- [ ] Portfolio optimization algorithms
- [ ] Educational content recommendations

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- LangGraph team for the amazing multi-agent framework
- Financial data providers (Finnhub, Yahoo Finance)
- AI research community for making this possible