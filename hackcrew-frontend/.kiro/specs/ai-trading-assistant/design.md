# Design Document

## Overview

The AI Trading Assistant is a conversational interface that allows users to manage their stock portfolio through natural language interactions. The system leverages existing portfolio analysis agents and extends them with new AI capabilities using Finnhub, Firecrawl, Perplexity, and Gemini APIs. Users authenticate via Supabase, interact through a chat interface at `/chat`, and receive intelligent portfolio management assistance.

## Architecture

### High-Level Architecture

```mermaid
graph TB
    User[User] --> Chat[Chat Interface /chat]
    Chat --> Auth[Supabase Auth]
    Chat --> NLP[NLP Parser]
    Chat --> Orchestrator[AI Orchestrator]
    
    Orchestrator --> Portfolio[Portfolio Agent]
    Orchestrator --> Market[Market Intelligence Agent]
    Orchestrator --> News[News Research Agent]
    Orchestrator --> Risk[Risk Assessment Agent]
    Orchestrator --> Tech[Technical Analysis Agent]
    Orchestrator --> Rec[Recommendation Agent]
    
    Portfolio --> DB[(Supabase DB)]
    Market --> Finnhub[Finnhub API]
    News --> Perplexity[Perplexity API]
    News --> Firecrawl[Firecrawl API]
    
    Orchestrator --> Gemini[Gemini LLM]
    
    subgraph "Data Layer"
        DB
        Cache[Redis Cache]
    end
```

### Component Architecture

The system follows a modular agent-based architecture where:

1. **Chat Interface** handles user interactions and displays responses
2. **AI Orchestrator** coordinates between different agents using Gemini LLM
3. **Specialized Agents** handle specific financial analysis tasks
4. **External APIs** provide real-time market data and research capabilities
5. **Supabase** manages authentication and persistent data storage

## Components and Interfaces

### 1. Chat Interface Component (`/app/chat/page.js`)

**Purpose**: Provides the conversational UI for user interactions

**Key Features**:
- Real-time chat interface with message history
- Loading states during AI processing
- Rich formatting for financial data display
- Authentication integration

**Interface**:
```typescript
interface ChatMessage {
  id: string;
  content: string;
  role: 'user' | 'assistant';
  timestamp: Date;
  metadata?: {
    portfolioData?: PortfolioData;
    recommendations?: Recommendation[];
  };
}
```

### 2. AI Orchestrator Service (`/lib/services/ai-orchestrator.ts`)

**Purpose**: Central coordinator that processes user messages and delegates to appropriate agents

**Key Responsibilities**:
- Parse user intent using existing NLP parser
- Coordinate multiple agents for complex queries
- Generate natural language responses using Gemini
- Manage conversation context and memory

**Interface**:
```typescript
interface OrchestratorResponse {
  message: string;
  portfolioData?: PortfolioData;
  recommendations?: Recommendation[];
  actions?: Action[];
}

interface Action {
  type: 'transaction_recorded' | 'analysis_complete' | 'recommendation_generated';
  data: any;
}
```

### 3. Enhanced Portfolio Agent (`/lib/agents/portfolio-agent.ts`)

**Purpose**: Extends existing portfolio agent with transaction recording and user-specific data management

**New Features**:
- Record transactions from natural language input
- Retrieve user-specific portfolio data from Supabase
- Calculate portfolio performance metrics
- Integration with Finnhub for real-time pricing

### 4. Market Intelligence Agent (`/lib/agents/market-intelligence-agent.ts`)

**Purpose**: Provides real-time market data and analysis using Finnhub API

**Key Features**:
- Real-time stock prices and market data
- Market sentiment analysis
- Sector and industry comparisons
- Economic indicators and market trends

**Interface**:
```typescript
interface MarketIntelligence {
  marketSentiment: 'bullish' | 'bearish' | 'neutral';
  sectorPerformance: SectorData[];
  marketTrends: TrendData[];
  economicIndicators: EconomicData[];
}
```

### 5. News Research Agent (`/lib/agents/news-research-agent.ts`)

**Purpose**: Gathers and analyzes financial news using Perplexity and Firecrawl APIs

**Key Features**:
- Real-time news sentiment analysis
- Company-specific news research
- Market event impact assessment
- Earnings and announcement tracking

### 6. Enhanced Recommendation Agent (`/lib/agents/recommendation-agent.ts`)

**Purpose**: Generates buy/sell/hold recommendations based on comprehensive analysis

**Enhanced Features**:
- Multi-factor analysis (technical, fundamental, sentiment)
- Risk-adjusted recommendations
- Personalized advice based on user portfolio
- Integration with all data sources

### 7. Transaction Service (`/lib/services/transaction-service.ts`)

**Purpose**: Handles recording and retrieving user transactions

**Key Features**:
- Parse transactions from natural language
- Store transactions in Supabase with user association
- Calculate portfolio positions and performance
- Transaction history and analytics

**Interface**:
```typescript
interface Transaction {
  id: string;
  user_id: string;
  symbol: string;
  quantity: number;
  action: 'buy' | 'sell';
  price?: number;
  timestamp: Date;
  source: 'manual' | 'chat' | 'api';
}
```

### 8. External API Integration Services

#### Finnhub Service (`/lib/services/finnhub-service.ts`)
- Real-time stock prices and market data
- Company fundamentals and financial statements
- Market news and sentiment data
- Technical indicators and chart data

#### Perplexity Service (`/lib/services/perplexity-service.ts`)
- AI-powered financial research
- Market analysis and insights
- News summarization and sentiment analysis
- Economic trend analysis

#### Firecrawl Service (`/lib/services/firecrawl-service.ts`)
- Web scraping for financial data
- Company website and report analysis
- Alternative data sources
- Real-time data extraction

#### Gemini Service (`/lib/services/gemini-service.ts`)
- Natural language understanding and generation
- Conversation management
- Response formatting and personalization
- Multi-turn dialogue handling

## Data Models

### User Portfolio Schema (Supabase)

```sql
-- Users table (extends Supabase auth.users)
CREATE TABLE user_profiles (
  id UUID REFERENCES auth.users(id) PRIMARY KEY,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  preferences JSONB DEFAULT '{}'::jsonb
);

-- Transactions table
CREATE TABLE transactions (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  user_id UUID REFERENCES user_profiles(id) NOT NULL,
  symbol VARCHAR(10) NOT NULL,
  quantity DECIMAL(15,4) NOT NULL,
  action VARCHAR(10) CHECK (action IN ('buy', 'sell')) NOT NULL,
  price DECIMAL(15,4),
  timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  source VARCHAR(20) DEFAULT 'chat',
  metadata JSONB DEFAULT '{}'::jsonb,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Portfolio positions (calculated view)
CREATE VIEW portfolio_positions AS
SELECT 
  user_id,
  symbol,
  SUM(CASE WHEN action = 'buy' THEN quantity ELSE -quantity END) as total_quantity,
  AVG(CASE WHEN action = 'buy' THEN price END) as avg_buy_price,
  MAX(timestamp) as last_transaction
FROM transactions 
GROUP BY user_id, symbol
HAVING SUM(CASE WHEN action = 'buy' THEN quantity ELSE -quantity END) > 0;

-- Chat history table
CREATE TABLE chat_messages (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  user_id UUID REFERENCES user_profiles(id) NOT NULL,
  content TEXT NOT NULL,
  role VARCHAR(20) CHECK (role IN ('user', 'assistant')) NOT NULL,
  metadata JSONB DEFAULT '{}'::jsonb,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

### API Response Models

```typescript
// Finnhub API responses
interface FinnhubQuote {
  c: number; // Current price
  d: number; // Change
  dp: number; // Percent change
  h: number; // High price of the day
  l: number; // Low price of the day
  o: number; // Open price of the day
  pc: number; // Previous close price
}

interface FinnhubNews {
  category: string;
  datetime: number;
  headline: string;
  id: number;
  image: string;
  related: string;
  source: string;
  summary: string;
  url: string;
}

// Perplexity API responses
interface PerplexityResponse {
  id: string;
  model: string;
  choices: Array<{
    message: {
      role: string;
      content: string;
    };
    finish_reason: string;
  }>;
  usage: {
    prompt_tokens: number;
    completion_tokens: number;
    total_tokens: number;
  };
}
```

## Error Handling

### API Error Handling Strategy

1. **Graceful Degradation**: If external APIs fail, use cached data or fallback to basic functionality
2. **Retry Logic**: Implement exponential backoff for transient failures
3. **User Communication**: Clearly communicate when services are unavailable
4. **Fallback Data**: Maintain local fallback data for critical functionality

### Error Types and Responses

```typescript
enum ErrorType {
  API_UNAVAILABLE = 'api_unavailable',
  AUTHENTICATION_FAILED = 'auth_failed',
  INVALID_INPUT = 'invalid_input',
  RATE_LIMIT_EXCEEDED = 'rate_limit',
  NETWORK_ERROR = 'network_error'
}

interface ErrorResponse {
  type: ErrorType;
  message: string;
  fallbackAction?: string;
  retryAfter?: number;
}
```

### Error Handling Implementation

- **API Timeouts**: 30-second timeout for external API calls
- **Circuit Breaker**: Temporarily disable failing services
- **User Feedback**: Show appropriate error messages with suggested actions
- **Logging**: Comprehensive error logging for debugging and monitoring

## Testing Strategy

### Unit Testing

1. **Agent Testing**: Test each agent's core functionality independently
2. **Service Testing**: Mock external API responses for consistent testing
3. **Parser Testing**: Comprehensive NLP parser testing with various input formats
4. **Database Testing**: Test transaction recording and portfolio calculations

### Integration Testing

1. **API Integration**: Test actual API integrations with rate limiting
2. **End-to-End Flows**: Test complete user journeys from chat to database
3. **Authentication Flow**: Test Supabase auth integration
4. **Error Scenarios**: Test error handling and fallback mechanisms

### Test Data and Mocking

```typescript
// Mock data for testing
const mockPortfolio = {
  holdings: [
    { symbol: 'AAPL', quantity: 10, current_price: 150.00 },
    { symbol: 'TSLA', quantity: 5, current_price: 200.00 }
  ]
};

const mockFinnhubResponse = {
  c: 150.25,
  d: 2.15,
  dp: 1.45,
  h: 152.00,
  l: 148.50,
  o: 149.00,
  pc: 148.10
};
```

### Performance Testing

1. **Response Time**: Ensure chat responses under 5 seconds
2. **Concurrent Users**: Test system with multiple simultaneous users
3. **API Rate Limits**: Respect and test API rate limiting
4. **Database Performance**: Optimize queries for portfolio calculations

## Security Considerations

### Authentication and Authorization

- **Supabase RLS**: Row Level Security for user data isolation
- **API Key Management**: Secure storage of external API keys
- **Session Management**: Proper session handling and timeout
- **Input Validation**: Sanitize all user inputs before processing

### Data Protection

- **Encryption**: Encrypt sensitive data at rest and in transit
- **PII Handling**: Minimize collection and secure handling of personal data
- **Audit Logging**: Log all financial transactions and data access
- **Compliance**: Ensure compliance with financial data regulations

### API Security

- **Rate Limiting**: Implement rate limiting for API calls
- **API Key Rotation**: Regular rotation of external API keys
- **Request Validation**: Validate all external API requests and responses
- **Error Information**: Avoid exposing sensitive information in error messages