// Gemini API Service - Natural language understanding and generation
// Primary LLM for conversation management and response generation

export interface GeminiMessage {
  role: 'user' | 'model';
  parts: Array<{
    text: string;
  }>;
}

export interface GeminiResponse {
  candidates: Array<{
    content: {
      parts: Array<{
        text: string;
      }>;
      role: string;
    };
    finishReason: string;
    index: number;
    safetyRatings: Array<{
      category: string;
      probability: string;
    }>;
  }>;
  promptFeedback?: {
    safetyRatings: Array<{
      category: string;
      probability: string;
    }>;
  };
}

export interface ConversationContext {
  userId: string;
  messages: GeminiMessage[];
  portfolioData?: any;
  lastIntent?: string;
  preferences?: Record<string, any>;
}

export interface GenerationConfig {
  temperature?: number;
  topK?: number;
  topP?: number;
  maxOutputTokens?: number;
  stopSequences?: string[];
}

class GeminiService {
  private apiKey: string;
  private baseUrl = 'https://generativelanguage.googleapis.com/v1beta';
  private model = 'gemini-1.5-flash-latest';

  constructor() {
    this.apiKey = process.env.GEMINI_API_KEY || '';
    if (!this.apiKey) {
      console.warn('⚠️ GEMINI_API_KEY not found in environment variables');
    }
  }

  private async makeRequest(endpoint: string, payload: any): Promise<GeminiResponse> {
    const response = await fetch(`${this.baseUrl}/models/${this.model}:${endpoint}?key=${this.apiKey}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(`Gemini API error: ${response.status} ${response.statusText} - ${errorText}`);
    }

    return response.json();
  }

  async generateResponse(
    messages: GeminiMessage[],
    systemPrompt?: string,
    config: GenerationConfig = {}
  ): Promise<string> {
    try {
      console.log('🤖 Generating response with Gemini...');

      // Add system prompt as first message if provided
      const allMessages = systemPrompt 
        ? [{ role: 'user' as const, parts: [{ text: systemPrompt }] }, ...messages]
        : messages;

      const payload = {
        contents: allMessages,
        generationConfig: {
          temperature: config.temperature || 0.7,
          topK: config.topK || 40,
          topP: config.topP || 0.95,
          maxOutputTokens: config.maxOutputTokens || 2048,
          stopSequences: config.stopSequences || [],
        },
        safetySettings: [
          {
            category: 'HARM_CATEGORY_HARASSMENT',
            threshold: 'BLOCK_MEDIUM_AND_ABOVE'
          },
          {
            category: 'HARM_CATEGORY_HATE_SPEECH',
            threshold: 'BLOCK_MEDIUM_AND_ABOVE'
          },
          {
            category: 'HARM_CATEGORY_SEXUALLY_EXPLICIT',
            threshold: 'BLOCK_MEDIUM_AND_ABOVE'
          },
          {
            category: 'HARM_CATEGORY_DANGEROUS_CONTENT',
            threshold: 'BLOCK_MEDIUM_AND_ABOVE'
          }
        ]
      };

      const response = await this.makeRequest('generateContent', payload);

      if (!response.candidates || response.candidates.length === 0) {
        throw new Error('No response generated from Gemini');
      }

      const candidate = response.candidates[0];
      if (!candidate.content || !candidate.content.parts || candidate.content.parts.length === 0) {
        throw new Error('Invalid response structure from Gemini');
      }

      return candidate.content.parts[0].text;

    } catch (error) {
      console.error('❌ Error generating response with Gemini:', error);
      throw error;
    }
  }

  async analyzeIntent(userMessage: string): Promise<{
    intent: string;
    entities: Record<string, any>;
    confidence: number;
  }> {
    try {
      console.log('🎯 Analyzing intent with Gemini...');

      const systemPrompt = `You are an AI assistant that analyzes user messages for financial trading intents. 

Analyze the following message and return a JSON response with:
- intent: one of ["transaction", "analysis", "portfolio_check", "market_research", "general_question"]
- entities: extracted entities like stock symbols, quantities, actions (buy/sell), etc.
- confidence: confidence score from 0.0 to 1.0

Examples:
- "I bought 10 Tesla stocks" -> {"intent": "transaction", "entities": {"symbol": "TSLA", "quantity": 10, "action": "buy"}, "confidence": 0.95}
- "Analyze my portfolio" -> {"intent": "analysis", "entities": {}, "confidence": 0.9}
- "What's the market doing today?" -> {"intent": "market_research", "entities": {}, "confidence": 0.8}

Return only valid JSON.`;

      const messages: GeminiMessage[] = [
        {
          role: 'user',
          parts: [{ text: userMessage }]
        }
      ];

      const response = await this.generateResponse(messages, systemPrompt, {
        temperature: 0.1, // Low temperature for consistent structured output
        maxOutputTokens: 500
      });

      // Parse JSON response
      try {
        const parsed = JSON.parse(response);
        return {
          intent: parsed.intent || 'general_question',
          entities: parsed.entities || {},
          confidence: parsed.confidence || 0.5
        };
      } catch (parseError) {
        console.warn('⚠️ Failed to parse intent analysis JSON, using fallback');
        return {
          intent: 'general_question',
          entities: {},
          confidence: 0.3
        };
      }

    } catch (error) {
      console.error('❌ Error analyzing intent with Gemini:', error);
      return {
        intent: 'general_question',
        entities: {},
        confidence: 0.0
      };
    }
  }

  async generateFinancialResponse(
    userMessage: string,
    context: {
      portfolioData?: any;
      marketData?: any;
      newsData?: any;
      analysisResults?: any;
    },
    conversationHistory: GeminiMessage[] = []
  ): Promise<string> {
    try {
      console.log('💼 Generating financial response with Gemini...');

      const systemPrompt = `You are an AI financial advisor assistant. You help users manage their stock portfolios through natural conversation.

Key guidelines:
- Be conversational and friendly, but professional
- Provide actionable insights based on the data provided
- Always include disclaimers about investment risks
- Format financial data clearly (use tables, bullet points)
- If data is missing or unavailable, acknowledge it clearly
- Never provide specific buy/sell advice without proper context

Available context:
${context.portfolioData ? `Portfolio Data: ${JSON.stringify(context.portfolioData, null, 2)}` : ''}
${context.marketData ? `Market Data: ${JSON.stringify(context.marketData, null, 2)}` : ''}
${context.newsData ? `News Data: ${JSON.stringify(context.newsData, null, 2)}` : ''}
${context.analysisResults ? `Analysis Results: ${JSON.stringify(context.analysisResults, null, 2)}` : ''}

Respond to the user's message using this context. Be helpful and informative.`;

      const messages: GeminiMessage[] = [
        ...conversationHistory,
        {
          role: 'user',
          parts: [{ text: userMessage }]
        }
      ];

      return await this.generateResponse(messages, systemPrompt, {
        temperature: 0.7,
        maxOutputTokens: 2048
      });

    } catch (error) {
      console.error('❌ Error generating financial response with Gemini:', error);
      return "I'm sorry, I'm having trouble processing your request right now. Please try again in a moment.";
    }
  }

  async summarizePortfolio(portfolioData: any): Promise<string> {
    try {
      console.log('📊 Summarizing portfolio with Gemini...');

      const systemPrompt = `You are a financial analyst. Summarize the following portfolio data in a clear, concise manner. Include:
- Total portfolio value and performance
- Top holdings and their performance
- Diversification analysis
- Key insights and observations
- Risk assessment

Keep it conversational but informative.`;

      const messages: GeminiMessage[] = [
        {
          role: 'user',
          parts: [{ text: `Please analyze this portfolio: ${JSON.stringify(portfolioData, null, 2)}` }]
        }
      ];

      return await this.generateResponse(messages, systemPrompt, {
        temperature: 0.5,
        maxOutputTokens: 1024
      });

    } catch (error) {
      console.error('❌ Error summarizing portfolio with Gemini:', error);
      return 'Unable to generate portfolio summary at this time.';
    }
  }

  async generateRecommendations(
    portfolioData: any,
    marketData: any,
    newsData: any
  ): Promise<string> {
    try {
      console.log('💡 Generating recommendations with Gemini...');

      const systemPrompt = `You are a financial advisor AI. Based on the provided portfolio, market, and news data, generate actionable investment recommendations.

Include:
- Specific recommendations for current holdings (hold/sell/reduce)
- Potential new investment opportunities
- Risk management suggestions
- Market timing considerations
- Reasoning for each recommendation

Always include appropriate disclaimers about investment risks and the need for personal financial advice.`;

      const contextData = {
        portfolio: portfolioData,
        market: marketData,
        news: newsData
      };

      const messages: GeminiMessage[] = [
        {
          role: 'user',
          parts: [{ text: `Please provide investment recommendations based on this data: ${JSON.stringify(contextData, null, 2)}` }]
        }
      ];

      return await this.generateResponse(messages, systemPrompt, {
        temperature: 0.6,
        maxOutputTokens: 2048
      });

    } catch (error) {
      console.error('❌ Error generating recommendations with Gemini:', error);
      return 'Unable to generate recommendations at this time. Please try again later.';
    }
  }

  createConversationContext(userId: string): ConversationContext {
    return {
      userId,
      messages: [],
      preferences: {}
    };
  }

  addMessageToContext(context: ConversationContext, role: 'user' | 'model', message: string): void {
    context.messages.push({
      role,
      parts: [{ text: message }]
    });

    // Keep only last 10 messages to manage context length
    if (context.messages.length > 10) {
      context.messages = context.messages.slice(-10);
    }
  }
}

// Export singleton instance
export const geminiService = new GeminiService();