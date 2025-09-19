// TypeScript types for Supabase database schema
// Auto-generated types for type safety

export interface Database {
  public: {
    Tables: {
      user_profiles: {
        Row: {
          id: string;
          created_at: string;
          updated_at: string;
          preferences: Record<string, any>;
          display_name: string | null;
          avatar_url: string | null;
          timezone: string;
        };
        Insert: {
          id: string;
          created_at?: string;
          updated_at?: string;
          preferences?: Record<string, any>;
          display_name?: string | null;
          avatar_url?: string | null;
          timezone?: string;
        };
        Update: {
          id?: string;
          created_at?: string;
          updated_at?: string;
          preferences?: Record<string, any>;
          display_name?: string | null;
          avatar_url?: string | null;
          timezone?: string;
        };
      };
      transactions: {
        Row: {
          id: string;
          user_id: string;
          symbol: string;
          quantity: number;
          action: 'buy' | 'sell';
          price: number | null;
          timestamp: string;
          source: 'chat' | 'manual' | 'api' | 'import';
          metadata: Record<string, any>;
          created_at: string;
          notes: string | null;
        };
        Insert: {
          id?: string;
          user_id: string;
          symbol: string;
          quantity: number;
          action: 'buy' | 'sell';
          price?: number | null;
          timestamp?: string;
          source?: 'chat' | 'manual' | 'api' | 'import';
          metadata?: Record<string, any>;
          created_at?: string;
          notes?: string | null;
        };
        Update: {
          id?: string;
          user_id?: string;
          symbol?: string;
          quantity?: number;
          action?: 'buy' | 'sell';
          price?: number | null;
          timestamp?: string;
          source?: 'chat' | 'manual' | 'api' | 'import';
          metadata?: Record<string, any>;
          created_at?: string;
          notes?: string | null;
        };
      };
      chat_messages: {
        Row: {
          id: string;
          user_id: string;
          content: string;
          role: 'user' | 'assistant';
          metadata: Record<string, any>;
          created_at: string;
          session_id: string | null;
        };
        Insert: {
          id?: string;
          user_id: string;
          content: string;
          role: 'user' | 'assistant';
          metadata?: Record<string, any>;
          created_at?: string;
          session_id?: string | null;
        };
        Update: {
          id?: string;
          user_id?: string;
          content?: string;
          role?: 'user' | 'assistant';
          metadata?: Record<string, any>;
          created_at?: string;
          session_id?: string | null;
        };
      };
    };
    Views: {
      portfolio_positions: {
        Row: {
          user_id: string;
          symbol: string;
          total_quantity: number;
          avg_buy_price: number | null;
          last_transaction: string;
          transaction_count: number;
          first_transaction: string;
        };
      };
      portfolio_summary: {
        Row: {
          user_id: string;
          total_holdings: number;
          total_invested: number | null;
          last_activity: string | null;
          portfolio_start_date: string | null;
        };
      };
    };
    Functions: {
      get_user_portfolio: {
        Args: {
          target_user_id?: string;
        };
        Returns: Array<{
          symbol: string;
          total_quantity: number;
          avg_buy_price: number | null;
          last_transaction: string;
          transaction_count: number;
          first_transaction: string;
        }>;
      };
      record_transaction: {
        Args: {
          p_symbol: string;
          p_quantity: number;
          p_action: 'buy' | 'sell';
          p_price?: number | null;
          p_source?: 'chat' | 'manual' | 'api' | 'import';
          p_notes?: string | null;
          p_metadata?: Record<string, any>;
        };
        Returns: string;
      };
      get_chat_history: {
        Args: {
          limit_count?: number;
          session_filter?: string | null;
        };
        Returns: Array<{
          id: string;
          content: string;
          role: 'user' | 'assistant';
          metadata: Record<string, any>;
          created_at: string;
          session_id: string | null;
        }>;
      };
      save_chat_message: {
        Args: {
          p_content: string;
          p_role: 'user' | 'assistant';
          p_metadata?: Record<string, any>;
          p_session_id?: string | null;
        };
        Returns: string;
      };
    };
  };
}

// Convenience types
export type UserProfile = Database['public']['Tables']['user_profiles']['Row'];
export type Transaction = Database['public']['Tables']['transactions']['Row'];
export type ChatMessage = Database['public']['Tables']['chat_messages']['Row'];
export type PortfolioPosition = Database['public']['Views']['portfolio_positions']['Row'];
export type PortfolioSummary = Database['public']['Views']['portfolio_summary']['Row'];

export type TransactionInsert = Database['public']['Tables']['transactions']['Insert'];
export type ChatMessageInsert = Database['public']['Tables']['chat_messages']['Insert'];
export type UserProfileUpdate = Database['public']['Tables']['user_profiles']['Update'];

// Custom types for application use
export interface EnrichedPortfolioPosition extends PortfolioPosition {
  current_price?: number;
  current_value?: number;
  gain_loss?: number;
  gain_loss_percent?: number;
  company_name?: string;
}

export interface TransactionWithDetails extends Transaction {
  current_price?: number;
  current_value?: number;
  gain_loss?: number;
  company_name?: string;
}

export interface ChatSession {
  id: string;
  user_id: string;
  created_at: string;
  updated_at: string;
  title?: string;
  message_count: number;
}

export interface PortfolioAnalysis {
  total_value: number;
  total_invested: number;
  total_gain_loss: number;
  total_gain_loss_percent: number;
  diversification_score: number;
  top_performers: EnrichedPortfolioPosition[];
  worst_performers: EnrichedPortfolioPosition[];
  sector_allocation: Record<string, number>;
  risk_score: number;
}