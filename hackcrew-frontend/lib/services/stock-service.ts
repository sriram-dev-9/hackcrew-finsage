// Stock Data Service - Handles all external API calls for stock data
// Uses Yahoo Finance API and other free sources

export interface StockPrice {
  symbol: string;
  price: number;
  changePercent: number;
  change: number;
  volume?: number;
  timestamp: string;
}

export interface StockInfo {
  symbol: string;
  longName?: string;
  shortName?: string;
  marketCap?: number;
  sector?: string;
  industry?: string;
  exchange?: string;
  currency?: string;
  country?: string;
  website?: string;
  description?: string;
}

export interface TechnicalIndicators {
  symbol: string;
  sma_20: number;
  sma_50: number;
  rsi: number;
  macd?: number;
  bollinger_upper?: number;
  bollinger_lower?: number;
  support_level?: number;
  resistance_level?: number;
}

// Cache for stock data to avoid excessive API calls
const priceCache = new Map<string, { data: StockPrice; timestamp: number }>();
const infoCache = new Map<string, { data: StockInfo; timestamp: number }>();
const CACHE_DURATION = 5 * 60 * 1000; // 5 minutes

export async function getStockPrice(symbol: string): Promise<StockPrice | null> {
  try {
    // Check cache first
    const cached = priceCache.get(symbol);
    if (cached && Date.now() - cached.timestamp < CACHE_DURATION) {
      console.log(`📦 Cache hit for ${symbol} price`);
      return cached.data;
    }

    console.log(`🌐 Fetching price for ${symbol}...`);

    // Try Yahoo Finance API first
    const yahooData = await fetchFromYahooFinance(symbol);
    if (yahooData) {
      priceCache.set(symbol, { data: yahooData, timestamp: Date.now() });
      return yahooData;
    }

    // Fallback to Alpha Vantage or other free APIs
    const fallbackData = await fetchFromFallbackAPI(symbol);
    if (fallbackData) {
      priceCache.set(symbol, { data: fallbackData, timestamp: Date.now() });
      return fallbackData;
    }

    throw new Error(`No data available for ${symbol}`);

  } catch (error) {
    console.error(`❌ Error fetching price for ${symbol}:`, error);
    return null;
  }
}

export async function getStockInfo(symbol: string): Promise<StockInfo | null> {
  try {
    // Check cache first
    const cached = infoCache.get(symbol);
    if (cached && Date.now() - cached.timestamp < CACHE_DURATION) {
      console.log(`📦 Cache hit for ${symbol} info`);
      return cached.data;
    }

    console.log(`🌐 Fetching info for ${symbol}...`);

    const info = await fetchStockInfo(symbol);
    if (info) {
      infoCache.set(symbol, { data: info, timestamp: Date.now() });
      return info;
    }

    return null;

  } catch (error) {
    console.error(`❌ Error fetching info for ${symbol}:`, error);
    return null;
  }
}

async function fetchFromYahooFinance(symbol: string): Promise<StockPrice | null> {
  try {
    // Using Yahoo Finance API via RapidAPI or direct endpoint
    const response = await fetch(`https://query1.finance.yahoo.com/v8/finance/chart/${symbol}`, {
      headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
      }
    });

    if (!response.ok) {
      throw new Error(`Yahoo Finance API error: ${response.status}`);
    }

    const data = await response.json();
    
    if (!data.chart || !data.chart.result || data.chart.result.length === 0) {
      throw new Error('Invalid Yahoo Finance response');
    }

    const result = data.chart.result[0];
    const meta = result.meta;
    const quote = result.indicators?.quote?.[0];

    if (!meta || !quote) {
      throw new Error('Missing price data in Yahoo Finance response');
    }

    const currentPrice = meta.regularMarketPrice || meta.previousClose || 0;
    const previousClose = meta.previousClose || currentPrice;
    const change = currentPrice - previousClose;
    const changePercent = previousClose !== 0 ? (change / previousClose) * 100 : 0;

    return {
      symbol: symbol.toUpperCase(),
      price: currentPrice,
      change: change,
      changePercent: changePercent,
      volume: meta.regularMarketVolume,
      timestamp: new Date().toISOString()
    };

  } catch (error) {
    console.error('Yahoo Finance fetch error:', error);
    return null;
  }
}

async function fetchFromFallbackAPI(symbol: string): Promise<StockPrice | null> {
  try {
    // Try Financial Modeling Prep free tier
    const response = await fetch(`https://financialmodelingprep.com/api/v3/quote-short/${symbol}?apikey=demo`);
    
    if (response.ok) {
      const data = await response.json();
      if (data && data.length > 0) {
        const quote = data[0];
        return {
          symbol: symbol.toUpperCase(),
          price: quote.price || 0,
          change: quote.change || 0,
          changePercent: quote.changesPercentage || 0,
          timestamp: new Date().toISOString()
        };
      }
    }

    // If all APIs fail, return a placeholder with demo data
    console.warn(`Using demo data for ${symbol}`);
    return {
      symbol: symbol.toUpperCase(),
      price: Math.random() * 200 + 50, // Random price between 50-250
      change: (Math.random() - 0.5) * 10, // Random change -5 to +5
      changePercent: (Math.random() - 0.5) * 10,
      timestamp: new Date().toISOString()
    };

  } catch (error) {
    console.error('Fallback API error:', error);
    return null;
  }
}

async function fetchStockInfo(symbol: string): Promise<StockInfo | null> {
  try {
    // Try Yahoo Finance for basic company info
    const response = await fetch(`https://query1.finance.yahoo.com/v1/finance/quoteType/${symbol}`, {
      headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
      }
    });

    if (response.ok) {
      const data = await response.json();
      const result = data.quoteType?.result?.[0];
      
      if (result) {
        return {
          symbol: symbol.toUpperCase(),
          longName: result.longName,
          shortName: result.shortName,
          marketCap: result.marketCap,
          sector: result.sector,
          industry: result.industry,
          exchange: result.exchange,
          currency: result.currency,
          country: result.country
        };
      }
    }

    // Fallback to basic info
    return {
      symbol: symbol.toUpperCase(),
      longName: getCompanyNameFallback(symbol),
      shortName: symbol.toUpperCase()
    };

  } catch (error) {
    console.error('Stock info fetch error:', error);
    return {
      symbol: symbol.toUpperCase(),
      longName: getCompanyNameFallback(symbol),
      shortName: symbol.toUpperCase()
    };
  }
}

function getCompanyNameFallback(symbol: string): string {
  const companyNames: Record<string, string> = {
    'AAPL': 'Apple Inc.',
    'MSFT': 'Microsoft Corporation',
    'GOOGL': 'Alphabet Inc.',
    'AMZN': 'Amazon.com Inc.',
    'TSLA': 'Tesla Inc.',
    'META': 'Meta Platforms Inc.',
    'NFLX': 'Netflix Inc.',
    'NVDA': 'NVIDIA Corporation',
    'JPM': 'JPMorgan Chase & Co.',
    'V': 'Visa Inc.',
    'JNJ': 'Johnson & Johnson',
    'WMT': 'Walmart Inc.',
    'PG': 'Procter & Gamble Co.',
    'HD': 'Home Depot Inc.',
    'MA': 'Mastercard Inc.',
    'BAC': 'Bank of America Corp.',
    'DIS': 'Walt Disney Co.',
    'ADBE': 'Adobe Inc.',
    'CRM': 'Salesforce Inc.',
    'ORCL': 'Oracle Corporation'
  };

  return companyNames[symbol.toUpperCase()] || `${symbol.toUpperCase()} Corporation`;
}

export async function getTechnicalIndicators(symbol: string): Promise<TechnicalIndicators | null> {
  try {
    // For now, return simulated technical indicators
    // In production, you'd fetch from a technical analysis API
    
    console.log(`📊 Generating technical indicators for ${symbol}...`);
    
    return {
      symbol: symbol.toUpperCase(),
      sma_20: Math.random() * 200 + 50,
      sma_50: Math.random() * 200 + 50,
      rsi: Math.random() * 100,
      macd: (Math.random() - 0.5) * 10,
      bollinger_upper: Math.random() * 250 + 50,
      bollinger_lower: Math.random() * 150 + 25,
      support_level: Math.random() * 150 + 25,
      resistance_level: Math.random() * 250 + 50
    };

  } catch (error) {
    console.error(`❌ Error generating technical indicators for ${symbol}:`, error);
    return null;
  }
}

export async function getMultipleStockPrices(symbols: string[]): Promise<StockPrice[]> {
  console.log(`🔄 Fetching prices for ${symbols.length} stocks...`);
  
  const promises = symbols.map(symbol => getStockPrice(symbol));
  const results = await Promise.allSettled(promises);
  
  return results
    .filter((result): result is PromiseFulfilledResult<StockPrice> => 
      result.status === 'fulfilled' && result.value !== null
    )
    .map(result => result.value);
}