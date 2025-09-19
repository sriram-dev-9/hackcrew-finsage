// Smart Natural Language Parser for Stock Portfolio Queries
// Understands conversational language without requiring exact symbols

export interface ParsedHolding {
  symbol: string;
  quantity: number;
  confidence: number;
  originalText: string;
}

export interface ParseResult {
  holdings: ParsedHolding[];
  intent: 'analyze' | 'check' | 'evaluate' | 'compare' | 'unknown';
  confidence: number;
  originalQuery: string;
}

// Comprehensive company name to stock symbol mapping
const COMPANY_TO_SYMBOL: Record<string, string> = {
  // Tech Giants
  'apple': 'AAPL',
  'microsoft': 'MSFT',
  'google': 'GOOGL',
  'alphabet': 'GOOGL',
  'amazon': 'AMZN',
  'tesla': 'TSLA',
  'meta': 'META',
  'facebook': 'META',
  'netflix': 'NFLX',
  'nvidia': 'NVDA',
  'intel': 'INTC',
  'amd': 'AMD',
  'oracle': 'ORCL',
  'salesforce': 'CRM',
  'adobe': 'ADBE',
  'zoom': 'ZM',
  'slack': 'WORK',
  'twitter': 'TWTR',
  'uber': 'UBER',
  'lyft': 'LYFT',
  'airbnb': 'ABNB',
  'spotify': 'SPOT',
  'snapchat': 'SNAP',
  'pinterest': 'PINS',
  'shopify': 'SHOP',
  'square': 'SQ',
  'block': 'SQ',
  'paypal': 'PYPL',
  'coinbase': 'COIN',
  'robinhood': 'HOOD',
  
  // Traditional Companies
  'walmart': 'WMT',
  'target': 'TGT',
  'costco': 'COST',
  'home depot': 'HD',
  'lowes': 'LOW',
  'mcdonalds': 'MCD',
  'starbucks': 'SBUX',
  'coca cola': 'KO',
  'pepsi': 'PEP',
  'nike': 'NKE',
  'disney': 'DIS',
  'ford': 'F',
  'gm': 'GM',
  'general motors': 'GM',
  'boeing': 'BA',
  'caterpillar': 'CAT',
  'ge': 'GE',
  'general electric': 'GE',
  'ibm': 'IBM',
  'cisco': 'CSCO',
  'visa': 'V',
  'mastercard': 'MA',
  'jpmorgan': 'JPM',
  'bank of america': 'BAC',
  'wells fargo': 'WFC',
  'goldman sachs': 'GS',
  'american express': 'AXP',
  
  // ETFs & Index Funds
  'spy': 'SPY',
  'qqq': 'QQQ',
  'vti': 'VTI',
  'voo': 'VOO',
  'iwm': 'IWM',
  's&p 500': 'SPY',
  'nasdaq': 'QQQ',
  'russell 2000': 'IWM',
  
  // Crypto (for crypto stocks)
  'bitcoin': 'BTC-USD',
  'ethereum': 'ETH-USD',
};

// Common words to ignore completely
const IGNORE_WORDS = new Set([
  'i', 'have', 'own', 'hold', 'got', 'bought', 'purchased', 'invested',
  'in', 'of', 'the', 'a', 'an', 'and', 'or', 'but', 'so', 'my', 'me',
  'analyze', 'analysis', 'check', 'look', 'see', 'show', 'tell', 'what',
  'how', 'where', 'when', 'why', 'portfolio', 'stock', 'stocks', 'share',
  'shares', 'investment', 'investments', 'market', 'trading', 'trade',
  'please', 'pls', 'can', 'could', 'would', 'should', 'will', 'want',
  'need', 'help', 'bro', 'dude', 'man', 'hey', 'hi', 'hello', 'thanks',
  'thank', 'you', 'ok', 'okay', 'sure', 'yes', 'no', 'maybe', 'now',
  'today', 'yesterday', 'tomorrow', 'this', 'that', 'these', 'those',
  'here', 'there', 'up', 'down', 'good', 'bad', 'best', 'worst', 'some',
  'any', 'all', 'every', 'each', 'few', 'many', 'much', 'more', 'most',
  'less', 'least', 'only', 'just', 'also', 'too', 'very', 'really',
  'quite', 'pretty', 'rather', 'enough', 'about', 'around', 'over',
  'under', 'through', 'between', 'among', 'during', 'before', 'after',
  'since', 'until', 'while', 'because', 'if', 'unless', 'although',
  'though', 'however', 'therefore', 'thus', 'hence', 'moreover',
  'furthermore', 'nevertheless', 'nonetheless', 'meanwhile', 'otherwise'
]);

// Enhanced patterns for extracting holdings
const PATTERNS = [
  // "25 tesla stocks", "10 apple shares"
  {
    regex: /(\d+(?:\.\d+)?)\s+([a-zA-Z\s]+?)\s+(?:stocks?|shares?)/gi,
    quantityIndex: 1,
    symbolIndex: 2,
    confidence: 0.9
  },
  // "25 stocks in tesla", "10 shares of apple"  
  {
    regex: /(\d+(?:\.\d+)?)\s+(?:stocks?|shares?)\s+(?:in|of)\s+([a-zA-Z\s]+)/gi,
    quantityIndex: 1,
    symbolIndex: 2,
    confidence: 0.95
  },
  // "I have 25 tesla", "I own 10 apple"
  {
    regex: /(?:have|own|hold|got|bought)\s+(\d+(?:\.\d+)?)\s+([a-zA-Z\s]+?)(?:\s|$|,|\.)/gi,
    quantityIndex: 1,
    symbolIndex: 2,
    confidence: 0.85
  },
  // "tesla 25", "apple 10" (company then number)
  {
    regex: /([a-zA-Z\s]+?)\s+(\d+(?:\.\d+)?)(?:\s+(?:stocks?|shares?))?(?:\s|$|,|\.)/gi,
    quantityIndex: 2,
    symbolIndex: 1,
    confidence: 0.8
  },
  // Stock symbols with numbers: "AAPL 10", "10 TSLA"
  {
    regex: /\b([A-Z]{2,5})\s+(\d+(?:\.\d+)?)\b/gi,
    quantityIndex: 2,
    symbolIndex: 1,
    confidence: 0.95
  },
  {
    regex: /\b(\d+(?:\.\d+)?)\s+([A-Z]{2,5})\b/gi,
    quantityIndex: 1,
    symbolIndex: 2,
    confidence: 0.95
  }
];

function cleanSymbolText(text: string): string {
  return text.trim().toLowerCase()
    .replace(/[^\w\s]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

function findBestSymbolMatch(symbolText: string): { symbol: string; confidence: number } | null {
  const cleaned = cleanSymbolText(symbolText);
  
  // Direct match in company mapping
  if (COMPANY_TO_SYMBOL[cleaned]) {
    return { symbol: COMPANY_TO_SYMBOL[cleaned], confidence: 0.95 };
  }
  
  // Check if it's already a valid stock symbol
  if (/^[A-Z]{2,5}$/.test(symbolText.toUpperCase()) && !IGNORE_WORDS.has(symbolText.toUpperCase())) {
    return { symbol: symbolText.toUpperCase(), confidence: 0.9 };
  }
  
  // Partial matching for company names
  for (const [company, symbol] of Object.entries(COMPANY_TO_SYMBOL)) {
    if (cleaned.includes(company) || company.includes(cleaned)) {
      return { symbol, confidence: 0.8 };
    }
  }
  
  // Check for common abbreviations
  const words = cleaned.split(' ');
  for (const word of words) {
    if (word.length >= 2 && !IGNORE_WORDS.has(word)) {
      if (COMPANY_TO_SYMBOL[word]) {
        return { symbol: COMPANY_TO_SYMBOL[word], confidence: 0.7 };
      }
    }
  }
  
  return null;
}

function detectIntent(query: string): 'analyze' | 'check' | 'evaluate' | 'compare' | 'unknown' {
  const lowerQuery = query.toLowerCase();
  
  if (lowerQuery.includes('analyz') || lowerQuery.includes('analysis')) {
    return 'analyze';
  }
  if (lowerQuery.includes('check') || lowerQuery.includes('look') || lowerQuery.includes('see')) {
    return 'check';
  }
  if (lowerQuery.includes('evaluat') || lowerQuery.includes('assess') || lowerQuery.includes('review')) {
    return 'evaluate';
  }
  if (lowerQuery.includes('compar') || lowerQuery.includes('vs') || lowerQuery.includes('versus')) {
    return 'compare';
  }
  
  return 'analyze'; // Default to analyze
}

export function parseNaturalLanguage(query: string): ParseResult {
  const holdings: ParsedHolding[] = [];
  const foundSymbols = new Set<string>();
  
  console.log('🔍 Parsing query:', query);
  
  // Try each pattern
  for (const pattern of PATTERNS) {
    const matches = Array.from(query.matchAll(pattern.regex));
    
    for (const match of matches) {
      const quantityText = match[pattern.quantityIndex];
      const symbolText = match[pattern.symbolIndex];
      
      const quantity = parseFloat(quantityText);
      if (isNaN(quantity) || quantity <= 0) continue;
      
      const symbolMatch = findBestSymbolMatch(symbolText);
      if (!symbolMatch || foundSymbols.has(symbolMatch.symbol)) continue;
      
      foundSymbols.add(symbolMatch.symbol);
      holdings.push({
        symbol: symbolMatch.symbol,
        quantity,
        confidence: pattern.confidence * symbolMatch.confidence,
        originalText: symbolText
      });
      
      console.log(`✅ Found: ${symbolMatch.symbol} (${quantity} shares) from "${symbolText}"`);
    }
  }
  
  // Calculate overall confidence
  const avgConfidence = holdings.length > 0 
    ? holdings.reduce((sum, h) => sum + h.confidence, 0) / holdings.length 
    : 0;
  
  return {
    holdings,
    intent: detectIntent(query),
    confidence: avgConfidence,
    originalQuery: query
  };
}

// Enhanced natural language parser for conversational queries
export function parsePortfolioQuery(userMessage: string): ParseResult {
  console.log('🤖 Processing natural language query:', userMessage);
  
  const result = parseNaturalLanguage(userMessage);
  
  console.log('📊 Parse result:', {
    foundHoldings: result.holdings.length,
    symbols: result.holdings.map(h => `${h.symbol}:${h.quantity}`),
    intent: result.intent,
    confidence: result.confidence
  });
  
  return result;
}