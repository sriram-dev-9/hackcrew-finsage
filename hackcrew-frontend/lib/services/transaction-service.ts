// Transaction Service - Handles portfolio management and transaction recording
// Integrates with Supabase for persistent storage and real-time market data

import { createClient } from '@/lib/supabase/client';
import { finnhubService } from './finnhub-service';
import { parsePortfolioQuery } from '@/lib/nlp/parser';
import type { 
  Database, 
  Transaction, 
  PortfolioPosition, 
  EnrichedPortfolioPosition,
  TransactionInsert,
  PortfolioAnalysis 
} from '@/lib/supabase/database.types';

export interface TransactionRequest {
  symbol: string;
  quantity: number;
  action: 'buy' | 'sell';
  price?: number;
  source?: 'chat' | 'manual' | 'api' | 'import';
  notes?: string;
  metadata?: Record<string, any>;
}

export interface TransactionResult {
  success: boolean;
  transaction?: Transaction;
  error?: string;
  message?: string;
}

export interface PortfolioValue {
  totalValue: number;
  totalInvested: number;
  totalGainLoss: number;
  totalGainLossPercent: number;
  lastUpdated: string;
}

class TransactionService {
  private supabase = createClient();

  async recordTransaction(request: TransactionRequest): Promise<TransactionResult> {
    try {
      console.log(`💰 Recording ${request.action} transaction: ${request.quantity} ${request.symbol}`);

      // Validate inputs
      const validation = this.validateTransaction(request);
      if (!validation.valid) {
        return {
          success: false,
          error: validation.error
        };
      }

      // Get current market price if not provided
      let price = request.price;
      if (!price) {
        const quote = await finnhubService.getQuote(request.symbol);
        price = quote?.c || 0;
      }

      // Record transaction using Supabase function
      const { data: transactionId, error } = await this.supabase
        .rpc('record_transaction', {
          p_symbol: request.symbol.toUpperCase(),
          p_quantity: request.quantity,
          p_action: request.action,
          p_price: price,
          p_source: request.source || 'chat',
          p_notes: request.notes,
          p_metadata: request.metadata || {}
        });

      if (error) {
        console.error('❌ Error recording transaction:', error);
        return {
          success: false,
          error: error.message
        };
      }

      // Fetch the created transaction
      const { data: transaction, error: fetchError } = await this.supabase
        .from('transactions')
        .select('*')
        .eq('id', transactionId)
        .single();

      if (fetchError) {
        console.error('❌ Error fetching recorded transaction:', fetchError);
        return {
          success: false,
          error: 'Transaction recorded but could not retrieve details'
        };
      }

      console.log(`✅ Transaction recorded successfully: ${transactionId}`);

      return {
        success: true,
        transaction,
        message: `Successfully recorded ${request.action} of ${request.quantity} ${request.symbol} shares${price ? ` at $${price.toFixed(2)}` : ''}`
      };

    } catch (error) {
      console.error('❌ Error in recordTransaction:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Unknown error occurred'
      };
    }
  }

  async recordTransactionFromNLP(userMessage: string): Promise<TransactionResult> {
    try {
      console.log('🔍 Parsing transaction from natural language...');

      const parseResult = parsePortfolioQuery(userMessage);
      
      if (parseResult.holdings.length === 0) {
        return {
          success: false,
          error: 'Could not parse any stock transactions from your message. Please try rephrasing.'
        };
      }

      if (parseResult.holdings.length > 1) {
        return {
          success: false,
          error: 'Multiple transactions detected. Please record one transaction at a time.'
        };
      }

      const holding = parseResult.holdings[0];
      
      // Determine action based on intent and common phrases
      const action = this.determineTransactionAction(userMessage);
      
      const request: TransactionRequest = {
        symbol: holding.symbol,
        quantity: holding.quantity,
        action,
        source: 'chat',
        metadata: {
          originalMessage: userMessage,
          confidence: holding.confidence,
          parsedIntent: parseResult.intent
        }
      };

      return await this.recordTransaction(request);

    } catch (error) {
      console.error('❌ Error parsing NLP transaction:', error);
      return {
        success: false,
        error: 'Failed to parse transaction from message'
      };
    }
  }

  async getUserPortfolio(): Promise<EnrichedPortfolioPosition[]> {
    try {
      console.log('📊 Fetching user portfolio...');

      const { data: positions, error } = await this.supabase
        .rpc('get_user_portfolio');

      if (error) {
        console.error('❌ Error fetching portfolio:', error);
        throw new Error(error.message);
      }

      if (!positions || positions.length === 0) {
        return [];
      }

      // Enrich positions with current market data
      const enrichedPositions: EnrichedPortfolioPosition[] = [];

      for (const position of positions) {
        try {
          const quote = await finnhubService.getQuote(position.symbol);
          const profile = await finnhubService.getCompanyProfile(position.symbol);

          const currentPrice = quote?.c || 0;
          const currentValue = currentPrice * position.total_quantity;
          const investedValue = (position.avg_buy_price || 0) * position.total_quantity;
          const gainLoss = currentValue - investedValue;
          const gainLossPercent = investedValue > 0 ? (gainLoss / investedValue) * 100 : 0;

          enrichedPositions.push({
            ...position,
            current_price: currentPrice,
            current_value: currentValue,
            gain_loss: gainLoss,
            gain_loss_percent: gainLossPercent,
            company_name: profile?.name || position.symbol
          });

        } catch (error) {
          console.error(`❌ Error enriching position ${position.symbol}:`, error);
          
          // Add position with fallback data
          enrichedPositions.push({
            ...position,
            current_price: 0,
            current_value: 0,
            gain_loss: 0,
            gain_loss_percent: 0,
            company_name: position.symbol
          });
        }
      }

      return enrichedPositions;

    } catch (error) {
      console.error('❌ Error in getUserPortfolio:', error);
      throw error;
    }
  }

  async getPortfolioValue(): Promise<PortfolioValue> {
    try {
      const positions = await this.getUserPortfolio();
      
      const totalValue = positions.reduce((sum, pos) => sum + (pos.current_value || 0), 0);
      const totalInvested = positions.reduce((sum, pos) => 
        sum + ((pos.avg_buy_price || 0) * pos.total_quantity), 0
      );
      const totalGainLoss = totalValue - totalInvested;
      const totalGainLossPercent = totalInvested > 0 ? (totalGainLoss / totalInvested) * 100 : 0;

      return {
        totalValue,
        totalInvested,
        totalGainLoss,
        totalGainLossPercent,
        lastUpdated: new Date().toISOString()
      };

    } catch (error) {
      console.error('❌ Error calculating portfolio value:', error);
      throw error;
    }
  }

  async getTransactionHistory(limit: number = 50): Promise<Transaction[]> {
    try {
      console.log(`📋 Fetching transaction history (limit: ${limit})...`);

      const { data: transactions, error } = await this.supabase
        .from('transactions')
        .select('*')
        .order('timestamp', { ascending: false })
        .limit(limit);

      if (error) {
        console.error('❌ Error fetching transaction history:', error);
        throw new Error(error.message);
      }

      return transactions || [];

    } catch (error) {
      console.error('❌ Error in getTransactionHistory:', error);
      throw error;
    }
  }

  async analyzePortfolio(): Promise<PortfolioAnalysis> {
    try {
      console.log('📈 Analyzing portfolio performance...');

      const positions = await this.getUserPortfolio();
      const portfolioValue = await this.getPortfolioValue();

      if (positions.length === 0) {
        return {
          total_value: 0,
          total_invested: 0,
          total_gain_loss: 0,
          total_gain_loss_percent: 0,
          diversification_score: 0,
          top_performers: [],
          worst_performers: [],
          sector_allocation: {},
          risk_score: 0
        };
      }

      // Sort positions by performance
      const sortedByPerformance = [...positions].sort((a, b) => 
        (b.gain_loss_percent || 0) - (a.gain_loss_percent || 0)
      );

      // Calculate diversification score (Herfindahl Index)
      const totalValue = portfolioValue.totalValue;
      const concentrations = positions.map(pos => (pos.current_value || 0) / totalValue);
      const herfindahlIndex = concentrations.reduce((sum, c) => sum + (c * c), 0);
      const diversificationScore = Math.max(0, (1 - herfindahlIndex) * 100);

      // Calculate risk score (simplified)
      const avgVolatility = positions.reduce((sum, pos) => {
        // Simplified volatility based on gain/loss percentage
        return sum + Math.abs(pos.gain_loss_percent || 0);
      }, 0) / positions.length;
      const riskScore = Math.min(100, avgVolatility);

      // Get sector allocation (simplified - would need more detailed company data)
      const sectorAllocation: Record<string, number> = {};
      positions.forEach(pos => {
        const sector = 'Technology'; // Placeholder - would get from company profile
        sectorAllocation[sector] = (sectorAllocation[sector] || 0) + (pos.current_value || 0);
      });

      return {
        total_value: portfolioValue.totalValue,
        total_invested: portfolioValue.totalInvested,
        total_gain_loss: portfolioValue.totalGainLoss,
        total_gain_loss_percent: portfolioValue.totalGainLossPercent,
        diversification_score: diversificationScore,
        top_performers: sortedByPerformance.slice(0, 3),
        worst_performers: sortedByPerformance.slice(-3).reverse(),
        sector_allocation: sectorAllocation,
        risk_score: riskScore
      };

    } catch (error) {
      console.error('❌ Error analyzing portfolio:', error);
      throw error;
    }
  }

  private validateTransaction(request: TransactionRequest): { valid: boolean; error?: string } {
    if (!request.symbol || request.symbol.trim().length === 0) {
      return { valid: false, error: 'Stock symbol is required' };
    }

    if (request.quantity <= 0) {
      return { valid: false, error: 'Quantity must be positive' };
    }

    if (!['buy', 'sell'].includes(request.action)) {
      return { valid: false, error: 'Action must be buy or sell' };
    }

    if (request.price !== undefined && request.price < 0) {
      return { valid: false, error: 'Price cannot be negative' };
    }

    // Validate symbol format (basic check)
    if (!/^[A-Z]{1,5}$/.test(request.symbol.toUpperCase())) {
      return { valid: false, error: 'Invalid stock symbol format' };
    }

    return { valid: true };
  }

  private determineTransactionAction(message: string): 'buy' | 'sell' {
    const lowerMessage = message.toLowerCase();
    
    const buyWords = ['bought', 'buy', 'purchase', 'purchased', 'acquired', 'got', 'picked up'];
    const sellWords = ['sold', 'sell', 'dispose', 'liquidate', 'exit'];
    
    const hasBuyWord = buyWords.some(word => lowerMessage.includes(word));
    const hasSellWord = sellWords.some(word => lowerMessage.includes(word));
    
    if (hasSellWord && !hasBuyWord) {
      return 'sell';
    }
    
    // Default to buy if ambiguous or no clear action
    return 'buy';
  }
}

// Export singleton instance
export const transactionService = new TransactionService();

// Convenience functions
export async function recordTransaction(request: TransactionRequest): Promise<TransactionResult> {
  return transactionService.recordTransaction(request);
}

export async function recordTransactionFromMessage(message: string): Promise<TransactionResult> {
  return transactionService.recordTransactionFromNLP(message);
}

export async function getUserPortfolio(): Promise<EnrichedPortfolioPosition[]> {
  return transactionService.getUserPortfolio();
}

export async function getPortfolioValue(): Promise<PortfolioValue> {
  return transactionService.getPortfolioValue();
}

export async function analyzePortfolio(): Promise<PortfolioAnalysis> {
  return transactionService.analyzePortfolio();
}