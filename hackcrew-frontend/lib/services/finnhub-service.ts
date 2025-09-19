// Finnhub API Service - Real-time stock market data
// Replaces Yahoo Finance integration with professional-grade data

export interface FinnhubQuote {
  c: number; // Current price
  d: number; // Change
  dp: number; // Percent change
  h: number; // High price of the day
  l: number; // Low price of the day
  o: number; // Open price of the day
  pc: number; // Previous close price
  t: number; // Timestamp
}

export interface FinnhubCompanyProfile {
  country: string;
  currency: string;
  exchange: string;
  ipo: string;
  marketCapitalization: number;
  name: string;
  phone: string;
  shareOutstanding: number;
  ticker: string;
  weburl: string;
  logo: string;
  finnhubIndustry: string;
}

export interface FinnhubNews {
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

export interface FinnhubMetrics {
  '10DayAverageTradingVolume': number;
  '52WeekHigh': number;
  '52WeekLow': number;
  '52WeekLowDate': string;
  '52WeekHighDate': string;
  beta: number;
  marketCapitalization: number;
  peNormalizedAnnual: number;
}

// Cache for API responses
const quoteCache = new Map<string, { data: FinnhubQuote; timestamp: number }>();
const profileCache = new Map<string, { data: FinnhubCompanyProfile; timestamp: number }>();
const CACHE_DURATION = 5 * 60 * 1000; // 5 minutes

class FinnhubService {
  private apiKey: string;
  private baseUrl = 'https://finnhub.io/api/v1';

  constructor() {
    this.apiKey = process.env.FINNHUB_API_KEY || '';
    if (!this.apiKey) {
      console.warn('⚠️ FINNHUB_API_KEY not found in environment variables');
    }
  }

  private async makeRequest<T>(endpoint: string, params: Record<string, string> = {}): Promise<T> {
    const url = new URL(`${this.baseUrl}${endpoint}`);
    url.searchParams.append('token', this.apiKey);
    
    Object.entries(params).forEach(([key, value]) => {
      url.searchParams.append(key, value);
    });

    const response = await fetch(url.toString(), {
      headers: {
        'Accept': 'application/json',
      },
    });

    if (!response.ok) {
      throw new Error(`Finnhub API error: ${response.status} ${response.statusText}`);
    }

    return response.json();
  }

  async getQuote(symbol: string): Promise<FinnhubQuote | null> {
    try {
      // Check cache first
      const cached = quoteCache.get(symbol);
      if (cached && Date.now() - cached.timestamp < CACHE_DURATION) {
        console.log(`📦 Cache hit for ${symbol} quote`);
        return cached.data;
      }

      console.log(`🌐 Fetching Finnhub quote for ${symbol}...`);
      
      const quote = await this.makeRequest<FinnhubQuote>('/quote', { symbol });
      
      // Validate response
      if (quote.c === 0 && quote.d === 0 && quote.dp === 0) {
        console.warn(`⚠️ Invalid quote data for ${symbol}`);
        return null;
      }

      // Cache the result
      quoteCache.set(symbol, { data: quote, timestamp: Date.now() });
      
      return quote;
    } catch (error) {
      console.error(`❌ Error fetching Finnhub quote for ${symbol}:`, error);
      return null;
    }
  }

  async getCompanyProfile(symbol: string): Promise<FinnhubCompanyProfile | null> {
    try {
      // Check cache first
      const cached = profileCache.get(symbol);
      if (cached && Date.now() - cached.timestamp < CACHE_DURATION) {
        console.log(`📦 Cache hit for ${symbol} profile`);
        return cached.data;
      }

      console.log(`🌐 Fetching Finnhub profile for ${symbol}...`);
      
      const profile = await this.makeRequest<FinnhubCompanyProfile>('/stock/profile2', { symbol });
      
      // Validate response
      if (!profile.name) {
        console.warn(`⚠️ Invalid profile data for ${symbol}`);
        return null;
      }

      // Cache the result
      profileCache.set(symbol, { data: profile, timestamp: Date.now() });
      
      return profile;
    } catch (error) {
      console.error(`❌ Error fetching Finnhub profile for ${symbol}:`, error);
      return null;
    }
  }

  async getCompanyNews(symbol: string, from?: string, to?: string): Promise<FinnhubNews[]> {
    try {
      const today = new Date();
      const lastWeek = new Date(today.getTime() - 7 * 24 * 60 * 60 * 1000);
      
      const params = {
        symbol,
        from: from || lastWeek.toISOString().split('T')[0],
        to: to || today.toISOString().split('T')[0]
      };

      console.log(`📰 Fetching Finnhub news for ${symbol}...`);
      
      const news = await this.makeRequest<FinnhubNews[]>('/company-news', params);
      
      return Array.isArray(news) ? news.slice(0, 10) : []; // Limit to 10 articles
    } catch (error) {
      console.error(`❌ Error fetching Finnhub news for ${symbol}:`, error);
      return [];
    }
  }

  async getBasicFinancials(symbol: string): Promise<FinnhubMetrics | null> {
    try {
      console.log(`📊 Fetching Finnhub metrics for ${symbol}...`);
      
      const data = await this.makeRequest<{ metric: FinnhubMetrics }>('/stock/metric', { 
        symbol, 
        metric: 'all' 
      });
      
      return data.metric || null;
    } catch (error) {
      console.error(`❌ Error fetching Finnhub metrics for ${symbol}:`, error);
      return null;
    }
  }

  async getMultipleQuotes(symbols: string[]): Promise<Map<string, FinnhubQuote>> {
    console.log(`🔄 Fetching Finnhub quotes for ${symbols.length} symbols...`);
    
    const results = new Map<string, FinnhubQuote>();
    const promises = symbols.map(async (symbol) => {
      const quote = await this.getQuote(symbol);
      if (quote) {
        results.set(symbol, quote);
      }
    });

    await Promise.allSettled(promises);
    return results;
  }
}

// Export singleton instance
export const finnhubService = new FinnhubService();

// Convenience functions for backward compatibility
export async function getStockPrice(symbol: string) {
  const quote = await finnhubService.getQuote(symbol);
  if (!quote) return null;

  return {
    symbol: symbol.toUpperCase(),
    price: quote.c,
    change: quote.d,
    changePercent: quote.dp,
    volume: 0, // Finnhub doesn't include volume in quote endpoint
    timestamp: new Date().toISOString()
  };
}

export async function getStockInfo(symbol: string) {
  const profile = await finnhubService.getCompanyProfile(symbol);
  if (!profile) return null;

  return {
    symbol: symbol.toUpperCase(),
    longName: profile.name,
    shortName: profile.name,
    marketCap: profile.marketCapitalization * 1000000, // Convert to actual value
    sector: profile.finnhubIndustry,
    industry: profile.finnhubIndustry,
    exchange: profile.exchange,
    currency: profile.currency,
    country: profile.country,
    website: profile.weburl,
    description: `${profile.name} is a company listed on ${profile.exchange}.`
  };
}