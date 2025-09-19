// Firecrawl API Service - Web scraping for financial data
// Extracts structured data from financial websites and reports

export interface FirecrawlScrapeResult {
  success: boolean;
  data?: {
    markdown: string;
    html: string;
    rawHtml: string;
    metadata: {
      title: string;
      description: string;
      language: string;
      sourceURL: string;
      [key: string]: any;
    };
    llm_extraction?: any;
  };
  error?: string;
}

export interface FirecrawlCrawlResult {
  success: boolean;
  jobId?: string;
  data?: Array<{
    markdown: string;
    html: string;
    rawHtml: string;
    metadata: {
      title: string;
      description: string;
      language: string;
      sourceURL: string;
    };
  }>;
  error?: string;
}

export interface FinancialDataExtraction {
  companyName: string;
  revenue?: string;
  profit?: string;
  marketCap?: string;
  keyMetrics: Record<string, string>;
  lastUpdated: string;
  source: string;
}

export interface NewsExtraction {
  title: string;
  content: string;
  publishDate: string;
  author?: string;
  sentiment: 'positive' | 'negative' | 'neutral';
  keyPoints: string[];
  source: string;
}

class FirecrawlService {
  private apiKey: string;
  private baseUrl = 'https://api.firecrawl.dev/v0';

  constructor() {
    this.apiKey = process.env.FIRECRAWL_API_KEY || '';
    if (!this.apiKey) {
      console.warn('⚠️ FIRECRAWL_API_KEY not found in environment variables');
    }
  }

  private async makeRequest(endpoint: string, options: RequestInit = {}): Promise<any> {
    const response = await fetch(`${this.baseUrl}${endpoint}`, {
      ...options,
      headers: {
        'Authorization': `Bearer ${this.apiKey}`,
        'Content-Type': 'application/json',
        ...options.headers,
      },
    });

    if (!response.ok) {
      throw new Error(`Firecrawl API error: ${response.status} ${response.statusText}`);
    }

    return response.json();
  }

  async scrapeUrl(url: string, options: {
    formats?: string[];
    includeTags?: string[];
    excludeTags?: string[];
    onlyMainContent?: boolean;
    extractorOptions?: {
      mode?: 'llm-extraction';
      extractionPrompt?: string;
      extractionSchema?: any;
    };
  } = {}): Promise<FirecrawlScrapeResult> {
    try {
      console.log(`🕷️ Scraping URL with Firecrawl: ${url}`);

      const payload = {
        url,
        formats: options.formats || ['markdown', 'html'],
        includeTags: options.includeTags || [],
        excludeTags: options.excludeTags || ['nav', 'footer', 'aside', 'script', 'style'],
        onlyMainContent: options.onlyMainContent !== false,
        ...options.extractorOptions
      };

      const result = await this.makeRequest('/scrape', {
        method: 'POST',
        body: JSON.stringify(payload),
      });

      return result;

    } catch (error) {
      console.error(`❌ Error scraping URL ${url}:`, error);
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Unknown error'
      };
    }
  }

  async scrapeFinancialData(companySymbol: string, sources: string[] = []): Promise<FinancialDataExtraction[]> {
    try {
      const defaultSources = [
        `https://finance.yahoo.com/quote/${companySymbol}`,
        `https://www.marketwatch.com/investing/stock/${companySymbol}`,
        `https://www.bloomberg.com/quote/${companySymbol}:US`
      ];

      const urlsToScrape = sources.length > 0 ? sources : defaultSources;
      const results: FinancialDataExtraction[] = [];

      console.log(`📊 Scraping financial data for ${companySymbol} from ${urlsToScrape.length} sources...`);

      for (const url of urlsToScrape) {
        try {
          const scrapeResult = await this.scrapeUrl(url, {
            onlyMainContent: true,
            excludeTags: ['nav', 'footer', 'aside', 'script', 'style', 'advertisement'],
            extractorOptions: {
              mode: 'llm-extraction',
              extractionPrompt: `Extract key financial metrics for this company including: company name, current stock price, market cap, revenue, profit/earnings, P/E ratio, and any other important financial metrics. Return as structured data.`,
              extractionSchema: {
                companyName: 'string',
                stockPrice: 'string',
                marketCap: 'string',
                revenue: 'string',
                earnings: 'string',
                peRatio: 'string',
                keyMetrics: 'object'
              }
            }
          });

          if (scrapeResult.success && scrapeResult.data) {
            const extraction = this.parseFinancialData(scrapeResult.data, url);
            if (extraction) {
              results.push(extraction);
            }
          }

        } catch (error) {
          console.error(`❌ Error scraping ${url}:`, error);
          continue;
        }
      }

      return results;

    } catch (error) {
      console.error(`❌ Error scraping financial data for ${companySymbol}:`, error);
      return [];
    }
  }

  async scrapeNews(urls: string[]): Promise<NewsExtraction[]> {
    try {
      console.log(`📰 Scraping news from ${urls.length} URLs...`);

      const results: NewsExtraction[] = [];

      for (const url of urls) {
        try {
          const scrapeResult = await this.scrapeUrl(url, {
            onlyMainContent: true,
            includeTags: ['article', 'main', 'content'],
            excludeTags: ['nav', 'footer', 'aside', 'script', 'style', 'advertisement', 'sidebar'],
            extractorOptions: {
              mode: 'llm-extraction',
              extractionPrompt: `Extract the main news article content including: title, main content/body, publish date, author if available, and key points or takeaways. Focus on the main article text.`,
              extractionSchema: {
                title: 'string',
                content: 'string',
                publishDate: 'string',
                author: 'string',
                keyPoints: 'array'
              }
            }
          });

          if (scrapeResult.success && scrapeResult.data) {
            const extraction = this.parseNewsData(scrapeResult.data, url);
            if (extraction) {
              results.push(extraction);
            }
          }

        } catch (error) {
          console.error(`❌ Error scraping news from ${url}:`, error);
          continue;
        }
      }

      return results;

    } catch (error) {
      console.error('❌ Error scraping news:', error);
      return [];
    }
  }

  async scrapeCompanyWebsite(companyUrl: string): Promise<FinancialDataExtraction | null> {
    try {
      console.log(`🏢 Scraping company website: ${companyUrl}`);

      const scrapeResult = await this.scrapeUrl(companyUrl, {
        onlyMainContent: true,
        extractorOptions: {
          mode: 'llm-extraction',
          extractionPrompt: `Extract company information including: company name, business description, key products/services, recent financial highlights, and any investor relations information.`,
          extractionSchema: {
            companyName: 'string',
            description: 'string',
            products: 'array',
            financialHighlights: 'object',
            investorInfo: 'object'
          }
        }
      });

      if (scrapeResult.success && scrapeResult.data) {
        return this.parseFinancialData(scrapeResult.data, companyUrl);
      }

      return null;

    } catch (error) {
      console.error(`❌ Error scraping company website ${companyUrl}:`, error);
      return null;
    }
  }

  private parseFinancialData(data: any, source: string): FinancialDataExtraction | null {
    try {
      // Try to extract from LLM extraction first
      if (data.llm_extraction) {
        const extracted = data.llm_extraction;
        return {
          companyName: extracted.companyName || 'Unknown Company',
          revenue: extracted.revenue,
          profit: extracted.earnings || extracted.profit,
          marketCap: extracted.marketCap,
          keyMetrics: extracted.keyMetrics || {
            stockPrice: extracted.stockPrice,
            peRatio: extracted.peRatio
          },
          lastUpdated: new Date().toISOString(),
          source
        };
      }

      // Fallback to parsing markdown content
      const markdown = data.markdown || '';
      const title = data.metadata?.title || '';
      
      return {
        companyName: this.extractCompanyName(title, markdown),
        keyMetrics: this.extractMetricsFromText(markdown),
        lastUpdated: new Date().toISOString(),
        source
      };

    } catch (error) {
      console.error('❌ Error parsing financial data:', error);
      return null;
    }
  }

  private parseNewsData(data: any, source: string): NewsExtraction | null {
    try {
      // Try to extract from LLM extraction first
      if (data.llm_extraction) {
        const extracted = data.llm_extraction;
        return {
          title: extracted.title || data.metadata?.title || 'Untitled',
          content: extracted.content || data.markdown || '',
          publishDate: extracted.publishDate || new Date().toISOString(),
          author: extracted.author,
          sentiment: this.analyzeSentiment(extracted.content || data.markdown || ''),
          keyPoints: Array.isArray(extracted.keyPoints) ? extracted.keyPoints : [],
          source
        };
      }

      // Fallback to basic extraction
      return {
        title: data.metadata?.title || 'Untitled',
        content: data.markdown || '',
        publishDate: new Date().toISOString(),
        sentiment: this.analyzeSentiment(data.markdown || ''),
        keyPoints: [],
        source
      };

    } catch (error) {
      console.error('❌ Error parsing news data:', error);
      return null;
    }
  }

  private extractCompanyName(title: string, content: string): string {
    // Simple extraction logic - can be enhanced
    const titleMatch = title.match(/^([^-|]+)/);
    if (titleMatch) {
      return titleMatch[1].trim();
    }
    
    return 'Unknown Company';
  }

  private extractMetricsFromText(text: string): Record<string, string> {
    const metrics: Record<string, string> = {};
    
    // Simple regex patterns for common financial metrics
    const patterns = {
      marketCap: /market cap[:\s]*\$?([\d.,]+[BMK]?)/i,
      revenue: /revenue[:\s]*\$?([\d.,]+[BMK]?)/i,
      peRatio: /p\/e[:\s]*([\d.,]+)/i,
      price: /price[:\s]*\$?([\d.,]+)/i
    };

    for (const [key, pattern] of Object.entries(patterns)) {
      const match = text.match(pattern);
      if (match) {
        metrics[key] = match[1];
      }
    }

    return metrics;
  }

  private analyzeSentiment(text: string): 'positive' | 'negative' | 'neutral' {
    const lowerText = text.toLowerCase();
    
    const positiveWords = ['growth', 'increase', 'profit', 'gain', 'strong', 'positive', 'bullish', 'optimistic'];
    const negativeWords = ['decline', 'loss', 'decrease', 'weak', 'negative', 'bearish', 'pessimistic', 'drop'];
    
    const positiveCount = positiveWords.reduce((count, word) => count + (lowerText.includes(word) ? 1 : 0), 0);
    const negativeCount = negativeWords.reduce((count, word) => count + (lowerText.includes(word) ? 1 : 0), 0);
    
    if (positiveCount > negativeCount) return 'positive';
    if (negativeCount > positiveCount) return 'negative';
    return 'neutral';
  }
}

// Export singleton instance
export const firecrawlService = new FirecrawlService();