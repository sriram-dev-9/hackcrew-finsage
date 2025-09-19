// Perplexity API Service - AI-powered research and analysis
// Provides intelligent market research and news analysis

export interface PerplexityMessage {
  role: 'system' | 'user' | 'assistant';
  content: string;
}

export interface PerplexityResponse {
  id: string;
  model: string;
  created: number;
  usage: {
    prompt_tokens: number;
    completion_tokens: number;
    total_tokens: number;
  };
  choices: Array<{
    index: number;
    finish_reason: string;
    message: {
      role: string;
      content: string;
    };
    delta?: {
      role?: string;
      content?: string;
    };
  }>;
}

export interface MarketResearchResult {
  summary: string;
  sentiment: 'bullish' | 'bearish' | 'neutral';
  keyPoints: string[];
  sources: string[];
  confidence: number;
}

export interface NewsAnalysis {
  headline: string;
  sentiment: 'positive' | 'negative' | 'neutral';
  impact: 'high' | 'medium' | 'low';
  summary: string;
  relevance: number;
}

class PerplexityService {
  private apiKey: string;
  private baseUrl = 'https://api.perplexity.ai';

  constructor() {
    this.apiKey = process.env.PERPLEXITY_API_KEY || '';
    if (!this.apiKey) {
      console.warn('⚠️ PERPLEXITY_API_KEY not found in environment variables');
    }
  }

  private async makeRequest(messages: PerplexityMessage[], model = 'llama-3.1-sonar-small-128k-online'): Promise<PerplexityResponse> {
    const response = await fetch(`${this.baseUrl}/chat/completions`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${this.apiKey}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        model,
        messages,
        max_tokens: 1000,
        temperature: 0.2,
        top_p: 0.9,
        return_citations: true,
        search_domain_filter: ['finance.yahoo.com', 'bloomberg.com', 'reuters.com', 'marketwatch.com', 'cnbc.com'],
        return_images: false,
        return_related_questions: false,
        search_recency_filter: 'month',
        top_k: 0,
        stream: false,
        presence_penalty: 0,
        frequency_penalty: 1
      }),
    });

    if (!response.ok) {
      throw new Error(`Perplexity API error: ${response.status} ${response.statusText}`);
    }

    return response.json();
  }

  async researchStock(symbol: string, query?: string): Promise<MarketResearchResult> {
    try {
      const researchQuery = query || `Latest financial analysis and market sentiment for ${symbol} stock. Include recent news, analyst opinions, and price movements.`;
      
      console.log(`🔍 Researching ${symbol} with Perplexity...`);

      const messages: PerplexityMessage[] = [
        {
          role: 'system',
          content: 'You are a financial research analyst. Provide concise, factual analysis based on recent market data and news. Focus on actionable insights and current market sentiment.'
        },
        {
          role: 'user',
          content: researchQuery
        }
      ];

      const response = await this.makeRequest(messages);
      const content = response.choices[0]?.message?.content || '';

      // Parse the response to extract structured data
      const sentiment = this.extractSentiment(content);
      const keyPoints = this.extractKeyPoints(content);
      
      return {
        summary: content,
        sentiment,
        keyPoints,
        sources: [], // Perplexity includes citations in the response
        confidence: 0.8 // Base confidence score
      };

    } catch (error) {
      console.error(`❌ Error researching ${symbol} with Perplexity:`, error);
      
      return {
        summary: `Unable to fetch current research for ${symbol}. Please try again later.`,
        sentiment: 'neutral',
        keyPoints: [],
        sources: [],
        confidence: 0.0
      };
    }
  }

  async analyzeMarketTrends(sector?: string): Promise<MarketResearchResult> {
    try {
      const query = sector 
        ? `Current market trends and analysis for the ${sector} sector. Include recent performance, key drivers, and outlook.`
        : 'Current overall stock market trends, sentiment, and key economic factors affecting markets today.';

      console.log(`📈 Analyzing market trends with Perplexity...`);

      const messages: PerplexityMessage[] = [
        {
          role: 'system',
          content: 'You are a market analyst. Provide current market analysis focusing on trends, sentiment, and key factors driving market movements.'
        },
        {
          role: 'user',
          content: query
        }
      ];

      const response = await this.makeRequest(messages);
      const content = response.choices[0]?.message?.content || '';

      return {
        summary: content,
        sentiment: this.extractSentiment(content),
        keyPoints: this.extractKeyPoints(content),
        sources: [],
        confidence: 0.8
      };

    } catch (error) {
      console.error('❌ Error analyzing market trends with Perplexity:', error);
      
      return {
        summary: 'Unable to fetch current market analysis. Please try again later.',
        sentiment: 'neutral',
        keyPoints: [],
        sources: [],
        confidence: 0.0
      };
    }
  }

  async analyzeNews(headlines: string[]): Promise<NewsAnalysis[]> {
    try {
      if (headlines.length === 0) return [];

      console.log(`📰 Analyzing ${headlines.length} news headlines with Perplexity...`);

      const query = `Analyze the sentiment and market impact of these financial news headlines:\n\n${headlines.map((h, i) => `${i + 1}. ${h}`).join('\n')}\n\nFor each headline, provide: sentiment (positive/negative/neutral), impact level (high/medium/low), and brief analysis.`;

      const messages: PerplexityMessage[] = [
        {
          role: 'system',
          content: 'You are a financial news analyst. Analyze news headlines for market sentiment and potential impact on stock prices.'
        },
        {
          role: 'user',
          content: query
        }
      ];

      const response = await this.makeRequest(messages);
      const content = response.choices[0]?.message?.content || '';

      // Parse response into structured analysis
      return headlines.map((headline, index) => ({
        headline,
        sentiment: this.extractSentimentFromText(content, headline),
        impact: this.extractImpactLevel(content, headline),
        summary: this.extractHeadlineAnalysis(content, headline, index),
        relevance: 0.7 // Base relevance score
      }));

    } catch (error) {
      console.error('❌ Error analyzing news with Perplexity:', error);
      
      return headlines.map(headline => ({
        headline,
        sentiment: 'neutral' as const,
        impact: 'low' as const,
        summary: 'Analysis unavailable',
        relevance: 0.0
      }));
    }
  }

  private extractSentiment(content: string): 'bullish' | 'bearish' | 'neutral' {
    const lowerContent = content.toLowerCase();
    
    const bullishWords = ['positive', 'bullish', 'optimistic', 'growth', 'strong', 'buy', 'upward', 'gains'];
    const bearishWords = ['negative', 'bearish', 'pessimistic', 'decline', 'weak', 'sell', 'downward', 'losses'];
    
    const bullishCount = bullishWords.reduce((count, word) => count + (lowerContent.includes(word) ? 1 : 0), 0);
    const bearishCount = bearishWords.reduce((count, word) => count + (lowerContent.includes(word) ? 1 : 0), 0);
    
    if (bullishCount > bearishCount) return 'bullish';
    if (bearishCount > bullishCount) return 'bearish';
    return 'neutral';
  }

  private extractKeyPoints(content: string): string[] {
    // Simple extraction of bullet points or numbered items
    const lines = content.split('\n');
    const keyPoints: string[] = [];
    
    for (const line of lines) {
      const trimmed = line.trim();
      if (trimmed.match(/^[-•*]\s/) || trimmed.match(/^\d+\.\s/)) {
        keyPoints.push(trimmed.replace(/^[-•*]\s/, '').replace(/^\d+\.\s/, ''));
      }
    }
    
    return keyPoints.slice(0, 5); // Limit to 5 key points
  }

  private extractSentimentFromText(content: string, headline: string): 'positive' | 'negative' | 'neutral' {
    const sentiment = this.extractSentiment(content);
    return sentiment === 'bullish' ? 'positive' : sentiment === 'bearish' ? 'negative' : 'neutral';
  }

  private extractImpactLevel(content: string, headline: string): 'high' | 'medium' | 'low' {
    const lowerContent = content.toLowerCase();
    const lowerHeadline = headline.toLowerCase();
    
    const highImpactWords = ['major', 'significant', 'massive', 'huge', 'critical', 'breaking'];
    const hasHighImpact = highImpactWords.some(word => 
      lowerContent.includes(word) || lowerHeadline.includes(word)
    );
    
    if (hasHighImpact) return 'high';
    
    const mediumImpactWords = ['notable', 'important', 'considerable', 'substantial'];
    const hasMediumImpact = mediumImpactWords.some(word => 
      lowerContent.includes(word) || lowerHeadline.includes(word)
    );
    
    return hasMediumImpact ? 'medium' : 'low';
  }

  private extractHeadlineAnalysis(content: string, headline: string, index: number): string {
    // Try to find analysis specific to this headline
    const lines = content.split('\n');
    const headlineNumber = index + 1;
    
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i];
      if (line.includes(`${headlineNumber}.`) || line.includes(headline.substring(0, 20))) {
        // Look for the next few lines as analysis
        const analysisLines = lines.slice(i, i + 3).join(' ');
        return analysisLines.substring(0, 200) + '...';
      }
    }
    
    return 'Analysis not available for this headline.';
  }
}

// Export singleton instance
export const perplexityService = new PerplexityService();