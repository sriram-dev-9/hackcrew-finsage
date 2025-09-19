// AI Orchestrator Service - Central coordinator for conversation management
// Coordinates multiple agents and manages conversation flow using Gemini LLM

import { geminiService, type ConversationContext } from './gemini-service';
import { transactionService } from './transaction-service';
import { perplexityService } from './perplexity-service';
import { firecrawlService } from './firecrawl-service';
import { parsePortfolioQuery } from '@/lib/nlp/parser';
import { createClient } from '@/lib/supabase/client';
import type { ChatMessage } from '@/lib/supabase/database.types';

export interface OrchestratorResponse {
  message: string;
  portfolioData?: any;
  recommendations?: any[];
  actions?: Action[];
  metadata?: Record<string, any>;
}

export interface Action {
  type: 'transaction_recorded' | 'analysis_complete' | 'recommendation_generated' | 'research_complete';
  data: any;
  timestamp: string;
}

export interface ConversationSession {
  id: string;
  userId: string;
  context: ConversationContext;
  lastActivity: string;
}

class AIOrchestrator {
  private supabase = createClient();
  private activeSessions = new Map<string, ConversationSession>();

  async processMessage(
    userId: string, 
    message: string, 
    sessionId?: string
  ): Promise<OrchestratorResponse> {
    try {
      console.log(`🤖 AI Orchestrator processing message for user ${userId}`);

      // Get or create conversation session
      const session = await this.getOrCreateSession(userId, sessionId);
      
      // Save user message to database
      await this.saveMessage(userId, message, 'user', session.id);

      // Analyze user intent
      const intentAnalysis = await geminiService.analyzeIntent(message);
      console.log(`🎯 Detected intent: ${intentAnalysis.intent} (confidence: ${intentAnalysis.confidence})`);

      // Route to appropriate handler based on intent
      let response: OrchestratorResponse;
      
      switch (intentAnalysis.intent) {
        case 'transaction':
          response = await this.handleTransaction(message, intentAnalysis.entities, session);
          break;
        case 'analysis':
          response = await this.handlePortfolioAnalysis(message, session);
          break;
        case 'portfolio_check':
          response = await this.handlePortfolioCheck(message, session);
          break;
        case 'market_research':
          response = await this.handleMarketResearch(message, intentAnalysis.entities, session);
          break;
        default:
          response = await this.handleGeneralQuestion(message, session);
      }

      // Add conversation context
      geminiService.addMessageToContext(session.context, 'user', message);
      geminiService.addMessageToContext(session.context, 'model', response.message);

      // Save assistant response to database
      await this.saveMessage(userId, response.message, 'assistant', session.id, response.metadata);

      // Update session activity
      session.lastActivity = new Date().toISOString();

      return response;

    } catch (error) {
      console.error('❌ Error in AI Orchestrator:', error);
      
      const errorResponse = {
        message: "I'm sorry, I encountered an error processing your request. Please try again in a moment.",
        metadata: { error: error instanceof Error ? error.message : 'Unknown error' }
      };

      // Try to save error response
      try {
        await this.saveMessage(userId, errorResponse.message, 'assistant', sessionId);
      } catch (saveError) {
        console.error('❌ Error saving error message:', saveError);
      }

      return errorResponse;
    }
  }

  private async handleTransaction(
    message: string, 
    entities: Record<string, any>, 
    session: ConversationSession
  ): Promise<OrchestratorResponse> {
    try {
      console.log('💰 Handling transaction request...');

      // Record transaction using NLP parsing
      const transactionResult = await transactionService.recordTransactionFromNLP(message);

      if (!transactionResult.success) {
        return {
          message: `I couldn't process that transaction. ${transactionResult.error} Please try rephrasing your request.`,
          actions: [{
            type: 'transaction_recorded',
            data: { success: false, error: transactionResult.error },
            timestamp: new Date().toISOString()
          }]
        };
      }

      // Get updated portfolio after transaction
      const portfolio = await transactionService.getUserPortfolio();
      const portfolioValue = await transactionService.getPortfolioValue();

      // Generate contextual response
      const contextualMessage = await geminiService.generateFinancialResponse(
        message,
        {
          portfolioData: { positions: portfolio, value: portfolioValue },
          transactionResult
        },
        session.context.messages
      );

      return {
        message: contextualMessage,
        portfolioData: { positions: portfolio, value: portfolioValue },
        actions: [{
          type: 'transaction_recorded',
          data: transactionResult,
          timestamp: new Date().toISOString()
        }],
        metadata: {
          transactionId: transactionResult.transaction?.id,
          symbol: transactionResult.transaction?.symbol,
          action: transactionResult.transaction?.action
        }
      };

    } catch (error) {
      console.error('❌ Error handling transaction:', error);
      return {
        message: "I encountered an error while processing your transaction. Please try again.",
        actions: [{
          type: 'transaction_recorded',
          data: { success: false, error: error instanceof Error ? error.message : 'Unknown error' },
          timestamp: new Date().toISOString()
        }]
      };
    }
  }

  private async handlePortfolioAnalysis(
    message: string, 
    session: ConversationSession
  ): Promise<OrchestratorResponse> {
    try {
      console.log('📊 Handling portfolio analysis request...');

      // Get comprehensive portfolio data
      const [portfolio, portfolioValue, analysis] = await Promise.all([
        transactionService.getUserPortfolio(),
        transactionService.getPortfolioValue(),
        transactionService.analyzePortfolio()
      ]);

      if (portfolio.length === 0) {
        return {
          message: "You don't have any stocks in your portfolio yet. Start by telling me about a stock purchase, like 'I bought 10 Apple shares'.",
          portfolioData: { positions: [], value: portfolioValue, analysis }
        };
      }

      // Get market research for top holdings
      const topHoldings = portfolio.slice(0, 3);
      const marketResearch = await Promise.all(
        topHoldings.map(holding => 
          perplexityService.researchStock(holding.symbol)
        )
      );

      // Generate comprehensive analysis response
      const analysisResponse = await geminiService.generateFinancialResponse(
        message,
        {
          portfolioData: { positions: portfolio, value: portfolioValue, analysis },
          marketData: marketResearch
        },
        session.context.messages
      );

      return {
        message: analysisResponse,
        portfolioData: { positions: portfolio, value: portfolioValue, analysis },
        recommendations: marketResearch,
        actions: [{
          type: 'analysis_complete',
          data: { analysis, marketResearch },
          timestamp: new Date().toISOString()
        }],
        metadata: {
          totalValue: portfolioValue.totalValue,
          totalGainLoss: portfolioValue.totalGainLoss,
          holdingsCount: portfolio.length
        }
      };

    } catch (error) {
      console.error('❌ Error handling portfolio analysis:', error);
      return {
        message: "I encountered an error while analyzing your portfolio. Please try again.",
        actions: [{
          type: 'analysis_complete',
          data: { success: false, error: error instanceof Error ? error.message : 'Unknown error' },
          timestamp: new Date().toISOString()
        }]
      };
    }
  }

  private async handlePortfolioCheck(
    message: string, 
    session: ConversationSession
  ): Promise<OrchestratorResponse> {
    try {
      console.log('👀 Handling portfolio check request...');

      const [portfolio, portfolioValue] = await Promise.all([
        transactionService.getUserPortfolio(),
        transactionService.getPortfolioValue()
      ]);

      if (portfolio.length === 0) {
        return {
          message: "Your portfolio is currently empty. You can start building it by telling me about your stock purchases!",
          portfolioData: { positions: [], value: portfolioValue }
        };
      }

      // Generate portfolio summary
      const summaryResponse = await geminiService.summarizePortfolio({
        positions: portfolio,
        value: portfolioValue
      });

      return {
        message: summaryResponse,
        portfolioData: { positions: portfolio, value: portfolioValue },
        metadata: {
          totalValue: portfolioValue.totalValue,
          holdingsCount: portfolio.length
        }
      };

    } catch (error) {
      console.error('❌ Error handling portfolio check:', error);
      return {
        message: "I encountered an error while checking your portfolio. Please try again."
      };
    }
  }

  private async handleMarketResearch(
    message: string, 
    entities: Record<string, any>, 
    session: ConversationSession
  ): Promise<OrchestratorResponse> {
    try {
      console.log('🔍 Handling market research request...');

      // Extract symbols from message if any
      const parseResult = parsePortfolioQuery(message);
      const symbols = parseResult.holdings.map(h => h.symbol);

      let researchResults: any[] = [];

      if (symbols.length > 0) {
        // Research specific stocks mentioned
        researchResults = await Promise.all(
          symbols.map(symbol => perplexityService.researchStock(symbol))
        );
      } else {
        // General market research
        const marketTrends = await perplexityService.analyzeMarketTrends();
        researchResults = [marketTrends];
      }

      // Generate research response
      const researchResponse = await geminiService.generateFinancialResponse(
        message,
        {
          marketData: researchResults,
          newsData: researchResults
        },
        session.context.messages
      );

      return {
        message: researchResponse,
        recommendations: researchResults,
        actions: [{
          type: 'research_complete',
          data: { research: researchResults, symbols },
          timestamp: new Date().toISOString()
        }],
        metadata: {
          researchedSymbols: symbols,
          researchCount: researchResults.length
        }
      };

    } catch (error) {
      console.error('❌ Error handling market research:', error);
      return {
        message: "I encountered an error while researching market information. Please try again.",
        actions: [{
          type: 'research_complete',
          data: { success: false, error: error instanceof Error ? error.message : 'Unknown error' },
          timestamp: new Date().toISOString()
        }]
      };
    }
  }

  private async handleGeneralQuestion(
    message: string, 
    session: ConversationSession
  ): Promise<OrchestratorResponse> {
    try {
      console.log('💬 Handling general question...');

      // Get user's portfolio context for better responses
      let portfolioContext = null;
      try {
        const portfolio = await transactionService.getUserPortfolio();
        const portfolioValue = await transactionService.getPortfolioValue();
        portfolioContext = { positions: portfolio, value: portfolioValue };
      } catch (error) {
        console.warn('Could not fetch portfolio context for general question');
      }

      // Generate contextual response
      const response = await geminiService.generateFinancialResponse(
        message,
        { portfolioData: portfolioContext },
        session.context.messages
      );

      return {
        message: response,
        portfolioData: portfolioContext,
        metadata: {
          hasPortfolioContext: portfolioContext !== null
        }
      };

    } catch (error) {
      console.error('❌ Error handling general question:', error);
      return {
        message: "I'm here to help with your investment questions. You can ask me to analyze your portfolio, record transactions, or research stocks!"
      };
    }
  }

  private async getOrCreateSession(userId: string, sessionId?: string): Promise<ConversationSession> {
    const id = sessionId || `session_${userId}_${Date.now()}`;
    
    if (this.activeSessions.has(id)) {
      return this.activeSessions.get(id)!;
    }

    const session: ConversationSession = {
      id,
      userId,
      context: geminiService.createConversationContext(userId),
      lastActivity: new Date().toISOString()
    };

    this.activeSessions.set(id, session);
    return session;
  }

  private async saveMessage(
    userId: string, 
    content: string, 
    role: 'user' | 'assistant', 
    sessionId?: string,
    metadata?: Record<string, any>
  ): Promise<void> {
    try {
      await this.supabase.rpc('save_chat_message', {
        p_content: content,
        p_role: role,
        p_metadata: metadata || {},
        p_session_id: sessionId
      });
    } catch (error) {
      console.error('❌ Error saving chat message:', error);
      // Don't throw - message saving failure shouldn't break the conversation
    }
  }

  async getChatHistory(userId: string, sessionId?: string, limit: number = 50): Promise<ChatMessage[]> {
    try {
      const { data: messages, error } = await this.supabase
        .rpc('get_chat_history', {
          limit_count: limit,
          session_filter: sessionId
        });

      if (error) {
        console.error('❌ Error fetching chat history:', error);
        return [];
      }

      return messages || [];

    } catch (error) {
      console.error('❌ Error in getChatHistory:', error);
      return [];
    }
  }

  async generateRecommendations(userId: string): Promise<OrchestratorResponse> {
    try {
      console.log('💡 Generating investment recommendations...');

      // Get comprehensive data
      const [portfolio, portfolioValue, analysis] = await Promise.all([
        transactionService.getUserPortfolio(),
        transactionService.getPortfolioValue(),
        transactionService.analyzePortfolio()
      ]);

      if (portfolio.length === 0) {
        return {
          message: "I'd be happy to provide investment recommendations once you have some holdings in your portfolio. Start by telling me about your current investments!",
          portfolioData: { positions: [], value: portfolioValue, analysis }
        };
      }

      // Get market research for holdings
      const marketResearch = await Promise.all(
        portfolio.slice(0, 5).map(holding => 
          perplexityService.researchStock(holding.symbol)
        )
      );

      // Generate recommendations using Gemini
      const recommendations = await geminiService.generateRecommendations(
        { positions: portfolio, value: portfolioValue, analysis },
        marketResearch,
        marketResearch
      );

      return {
        message: recommendations,
        portfolioData: { positions: portfolio, value: portfolioValue, analysis },
        recommendations: marketResearch,
        actions: [{
          type: 'recommendation_generated',
          data: { recommendations, marketResearch },
          timestamp: new Date().toISOString()
        }],
        metadata: {
          recommendationCount: marketResearch.length,
          portfolioValue: portfolioValue.totalValue
        }
      };

    } catch (error) {
      console.error('❌ Error generating recommendations:', error);
      return {
        message: "I encountered an error while generating recommendations. Please try again.",
        actions: [{
          type: 'recommendation_generated',
          data: { success: false, error: error instanceof Error ? error.message : 'Unknown error' },
          timestamp: new Date().toISOString()
        }]
      };
    }
  }

  // Cleanup inactive sessions
  cleanupSessions(maxAge: number = 30 * 60 * 1000): void {
    const now = Date.now();
    for (const [sessionId, session] of this.activeSessions.entries()) {
      const lastActivity = new Date(session.lastActivity).getTime();
      if (now - lastActivity > maxAge) {
        this.activeSessions.delete(sessionId);
        console.log(`🧹 Cleaned up inactive session: ${sessionId}`);
      }
    }
  }
}

// Export singleton instance
export const aiOrchestrator = new AIOrchestrator();

// Convenience functions
export async function processUserMessage(
  userId: string, 
  message: string, 
  sessionId?: string
): Promise<OrchestratorResponse> {
  return aiOrchestrator.processMessage(userId, message, sessionId);
}

export async function getChatHistory(
  userId: string, 
  sessionId?: string, 
  limit?: number
): Promise<ChatMessage[]> {
  return aiOrchestrator.getChatHistory(userId, sessionId, limit);
}

export async function generateRecommendations(userId: string): Promise<OrchestratorResponse> {
  return aiOrchestrator.generateRecommendations(userId);
}