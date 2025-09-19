// Unit tests for Transaction Service
// Tests transaction recording, portfolio management, and NLP parsing

import { describe, it, expect, jest, beforeEach, afterEach } from '@jest/globals';
import { transactionService } from '@/lib/services/transaction-service';
import type { TransactionRequest } from '@/lib/services/transaction-service';

// Mock Supabase client
const mockSupabase = {
  rpc: jest.fn(),
  from: jest.fn(() => ({
    select: jest.fn(() => ({
      eq: jest.fn(() => ({
        single: jest.fn()
      })),
      order: jest.fn(() => ({
        limit: jest.fn()
      }))
    }))
  }))
};

// Mock Finnhub service
const mockFinnhubService = {
  getQuote: jest.fn(),
  getCompanyProfile: jest.fn()
};

// Mock NLP parser
const mockParsePortfolioQuery = jest.fn();

jest.mock('@/lib/supabase/client', () => ({
  createClient: () => mockSupabase
}));

jest.mock('@/lib/services/finnhub-service', () => ({
  finnhubService: mockFinnhubService
}));

jest.mock('@/lib/nlp/parser', () => ({
  parsePortfolioQuery: mockParsePortfolioQuery
}));

describe('TransactionService', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('recordTransaction', () => {
    it('should record a valid buy transaction', async () => {
      const mockTransactionId = 'test-transaction-id';
      const mockTransaction = {
        id: mockTransactionId,
        user_id: 'test-user',
        symbol: 'AAPL',
        quantity: 10,
        action: 'buy',
        price: 150.00,
        source: 'chat'
      };

      mockSupabase.rpc.mockResolvedValue({ data: mockTransactionId, error: null });
      mockSupabase.from().select().eq().single.mockResolvedValue({ 
        data: mockTransaction, 
        error: null 
      });

      const request: TransactionRequest = {
        symbol: 'AAPL',
        quantity: 10,
        action: 'buy',
        price: 150.00,
        source: 'chat'
      };

      const result = await transactionService.recordTransaction(request);

      expect(result.success).toBe(true);
      expect(result.transaction).toEqual(mockTransaction);
      expect(result.message).toContain('Successfully recorded buy of 10 AAPL shares');
      expect(mockSupabase.rpc).toHaveBeenCalledWith('record_transaction', {
        p_symbol: 'AAPL',
        p_quantity: 10,
        p_action: 'buy',
        p_price: 150.00,
        p_source: 'chat',
        p_notes: undefined,
        p_metadata: {}
      });
    });

    it('should fetch market price when price not provided', async () => {
      const mockQuote = { c: 155.50, d: 2.50, dp: 1.64 };
      const mockTransactionId = 'test-transaction-id';

      mockFinnhubService.getQuote.mockResolvedValue(mockQuote);
      mockSupabase.rpc.mockResolvedValue({ data: mockTransactionId, error: null });
      mockSupabase.from().select().eq().single.mockResolvedValue({ 
        data: { id: mockTransactionId }, 
        error: null 
      });

      const request: TransactionRequest = {
        symbol: 'TSLA',
        quantity: 5,
        action: 'buy'
      };

      await transactionService.recordTransaction(request);

      expect(mockFinnhubService.getQuote).toHaveBeenCalledWith('TSLA');
      expect(mockSupabase.rpc).toHaveBeenCalledWith('record_transaction', 
        expect.objectContaining({
          p_price: 155.50
        })
      );
    });

    it('should validate transaction inputs', async () => {
      const invalidRequests = [
        { symbol: '', quantity: 10, action: 'buy' as const },
        { symbol: 'AAPL', quantity: 0, action: 'buy' as const },
        { symbol: 'AAPL', quantity: 10, action: 'invalid' as any },
        { symbol: 'AAPL', quantity: 10, action: 'buy' as const, price: -10 }
      ];

      for (const request of invalidRequests) {
        const result = await transactionService.recordTransaction(request);
        expect(result.success).toBe(false);
        expect(result.error).toBeDefined();
      }
    });

    it('should handle Supabase errors', async () => {
      mockSupabase.rpc.mockResolvedValue({ 
        data: null, 
        error: { message: 'Database error' } 
      });

      const request: TransactionRequest = {
        symbol: 'AAPL',
        quantity: 10,
        action: 'buy'
      };

      const result = await transactionService.recordTransaction(request);

      expect(result.success).toBe(false);
      expect(result.error).toBe('Database error');
    });
  });

  describe('recordTransactionFromNLP', () => {
    it('should parse and record transaction from natural language', async () => {
      const mockParseResult = {
        holdings: [{
          symbol: 'TSLA',
          quantity: 12,
          confidence: 0.95,
          originalText: 'Tesla'
        }],
        intent: 'transaction',
        confidence: 0.95,
        originalQuery: 'I bought 12 Tesla stocks'
      };

      mockParsePortfolioQuery.mockReturnValue(mockParseResult);
      mockSupabase.rpc.mockResolvedValue({ data: 'test-id', error: null });
      mockSupabase.from().select().eq().single.mockResolvedValue({ 
        data: { id: 'test-id' }, 
        error: null 
      });

      const result = await transactionService.recordTransactionFromNLP('I bought 12 Tesla stocks');

      expect(result.success).toBe(true);
      expect(mockParsePortfolioQuery).toHaveBeenCalledWith('I bought 12 Tesla stocks');
      expect(mockSupabase.rpc).toHaveBeenCalledWith('record_transaction', 
        expect.objectContaining({
          p_symbol: 'TSLA',
          p_quantity: 12,
          p_action: 'buy',
          p_source: 'chat'
        })
      );
    });

    it('should detect sell transactions', async () => {
      const mockParseResult = {
        holdings: [{
          symbol: 'AAPL',
          quantity: 5,
          confidence: 0.9,
          originalText: 'Apple'
        }],
        intent: 'transaction',
        confidence: 0.9,
        originalQuery: 'I sold 5 Apple shares'
      };

      mockParsePortfolioQuery.mockReturnValue(mockParseResult);
      mockSupabase.rpc.mockResolvedValue({ data: 'test-id', error: null });
      mockSupabase.from().select().eq().single.mockResolvedValue({ 
        data: { id: 'test-id' }, 
        error: null 
      });

      const result = await transactionService.recordTransactionFromNLP('I sold 5 Apple shares');

      expect(mockSupabase.rpc).toHaveBeenCalledWith('record_transaction', 
        expect.objectContaining({
          p_action: 'sell'
        })
      );
    });

    it('should handle parsing failures', async () => {
      mockParsePortfolioQuery.mockReturnValue({
        holdings: [],
        intent: 'unknown',
        confidence: 0.1,
        originalQuery: 'random text'
      });

      const result = await transactionService.recordTransactionFromNLP('random text');

      expect(result.success).toBe(false);
      expect(result.error).toContain('Could not parse any stock transactions');
    });

    it('should reject multiple transactions', async () => {
      const mockParseResult = {
        holdings: [
          { symbol: 'AAPL', quantity: 10, confidence: 0.9, originalText: 'Apple' },
          { symbol: 'TSLA', quantity: 5, confidence: 0.8, originalText: 'Tesla' }
        ],
        intent: 'transaction',
        confidence: 0.85,
        originalQuery: 'I bought 10 Apple and 5 Tesla'
      };

      mockParsePortfolioQuery.mockReturnValue(mockParseResult);

      const result = await transactionService.recordTransactionFromNLP('I bought 10 Apple and 5 Tesla');

      expect(result.success).toBe(false);
      expect(result.error).toContain('Multiple transactions detected');
    });
  });

  describe('getUserPortfolio', () => {
    it('should fetch and enrich portfolio positions', async () => {
      const mockPositions = [
        {
          symbol: 'AAPL',
          total_quantity: 10,
          avg_buy_price: 150.00,
          last_transaction: '2024-01-01T00:00:00Z',
          transaction_count: 1,
          first_transaction: '2024-01-01T00:00:00Z'
        }
      ];

      const mockQuote = { c: 155.00, d: 5.00, dp: 3.33 };
      const mockProfile = { name: 'Apple Inc.' };

      mockSupabase.rpc.mockResolvedValue({ data: mockPositions, error: null });
      mockFinnhubService.getQuote.mockResolvedValue(mockQuote);
      mockFinnhubService.getCompanyProfile.mockResolvedValue(mockProfile);

      const result = await transactionService.getUserPortfolio();

      expect(result).toHaveLength(1);
      expect(result[0]).toMatchObject({
        symbol: 'AAPL',
        total_quantity: 10,
        current_price: 155.00,
        current_value: 1550.00,
        gain_loss: 50.00,
        gain_loss_percent: expect.closeTo(3.33, 1),
        company_name: 'Apple Inc.'
      });
    });

    it('should handle empty portfolio', async () => {
      mockSupabase.rpc.mockResolvedValue({ data: [], error: null });

      const result = await transactionService.getUserPortfolio();

      expect(result).toEqual([]);
    });

    it('should handle API errors gracefully', async () => {
      const mockPositions = [
        {
          symbol: 'AAPL',
          total_quantity: 10,
          avg_buy_price: 150.00,
          last_transaction: '2024-01-01T00:00:00Z',
          transaction_count: 1,
          first_transaction: '2024-01-01T00:00:00Z'
        }
      ];

      mockSupabase.rpc.mockResolvedValue({ data: mockPositions, error: null });
      mockFinnhubService.getQuote.mockRejectedValue(new Error('API Error'));
      mockFinnhubService.getCompanyProfile.mockRejectedValue(new Error('API Error'));

      const result = await transactionService.getUserPortfolio();

      expect(result).toHaveLength(1);
      expect(result[0]).toMatchObject({
        symbol: 'AAPL',
        current_price: 0,
        current_value: 0,
        company_name: 'AAPL'
      });
    });
  });

  describe('analyzePortfolio', () => {
    it('should calculate portfolio analysis metrics', async () => {
      const mockPositions = [
        {
          symbol: 'AAPL',
          total_quantity: 10,
          avg_buy_price: 150.00,
          current_price: 155.00,
          current_value: 1550.00,
          gain_loss: 50.00,
          gain_loss_percent: 3.33,
          company_name: 'Apple Inc.',
          last_transaction: '2024-01-01T00:00:00Z',
          transaction_count: 1,
          first_transaction: '2024-01-01T00:00:00Z'
        },
        {
          symbol: 'TSLA',
          total_quantity: 5,
          avg_buy_price: 200.00,
          current_price: 190.00,
          current_value: 950.00,
          gain_loss: -50.00,
          gain_loss_percent: -5.00,
          company_name: 'Tesla Inc.',
          last_transaction: '2024-01-01T00:00:00Z',
          transaction_count: 1,
          first_transaction: '2024-01-01T00:00:00Z'
        }
      ];

      // Mock the getUserPortfolio method
      jest.spyOn(transactionService, 'getUserPortfolio').mockResolvedValue(mockPositions);

      const result = await transactionService.analyzePortfolio();

      expect(result.total_value).toBe(2500.00);
      expect(result.total_invested).toBe(2500.00);
      expect(result.total_gain_loss).toBe(0.00);
      expect(result.top_performers).toHaveLength(1);
      expect(result.top_performers[0].symbol).toBe('AAPL');
      expect(result.worst_performers).toHaveLength(1);
      expect(result.worst_performers[0].symbol).toBe('TSLA');
      expect(result.diversification_score).toBeGreaterThan(0);
    });

    it('should handle empty portfolio analysis', async () => {
      jest.spyOn(transactionService, 'getUserPortfolio').mockResolvedValue([]);

      const result = await transactionService.analyzePortfolio();

      expect(result.total_value).toBe(0);
      expect(result.total_invested).toBe(0);
      expect(result.diversification_score).toBe(0);
      expect(result.top_performers).toEqual([]);
      expect(result.worst_performers).toEqual([]);
    });
  });
});