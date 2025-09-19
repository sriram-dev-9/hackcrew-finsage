-- Migration: Create user portfolio schema
-- This creates the database structure for user portfolios, transactions, and chat history

-- Enable UUID extension if not already enabled
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- User profiles table (extends Supabase auth.users)
CREATE TABLE IF NOT EXISTS user_profiles (
  id UUID REFERENCES auth.users(id) ON DELETE CASCADE PRIMARY KEY,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
  preferences JSONB DEFAULT '{}'::jsonb NOT NULL,
  display_name TEXT,
  avatar_url TEXT,
  timezone TEXT DEFAULT 'UTC'
);

-- Transactions table for recording all stock transactions
CREATE TABLE IF NOT EXISTS transactions (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  user_id UUID REFERENCES user_profiles(id) ON DELETE CASCADE NOT NULL,
  symbol VARCHAR(10) NOT NULL,
  quantity DECIMAL(15,4) NOT NULL CHECK (quantity > 0),
  action VARCHAR(10) CHECK (action IN ('buy', 'sell')) NOT NULL,
  price DECIMAL(15,4) CHECK (price >= 0),
  timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
  source VARCHAR(20) DEFAULT 'chat' CHECK (source IN ('chat', 'manual', 'api', 'import')),
  metadata JSONB DEFAULT '{}'::jsonb,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
  notes TEXT
);

-- Chat messages table for conversation history
CREATE TABLE IF NOT EXISTS chat_messages (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  user_id UUID REFERENCES user_profiles(id) ON DELETE CASCADE NOT NULL,
  content TEXT NOT NULL,
  role VARCHAR(20) CHECK (role IN ('user', 'assistant')) NOT NULL,
  metadata JSONB DEFAULT '{}'::jsonb,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
  session_id UUID -- For grouping related conversations
);

-- Portfolio positions view (calculated from transactions)
CREATE OR REPLACE VIEW portfolio_positions AS
SELECT 
  user_id,
  symbol,
  SUM(CASE WHEN action = 'buy' THEN quantity ELSE -quantity END) as total_quantity,
  ROUND(
    SUM(CASE WHEN action = 'buy' THEN quantity * COALESCE(price, 0) END) / 
    NULLIF(SUM(CASE WHEN action = 'buy' THEN quantity END), 0), 
    4
  ) as avg_buy_price,
  MAX(timestamp) as last_transaction,
  COUNT(*) as transaction_count,
  MIN(timestamp) as first_transaction
FROM transactions 
GROUP BY user_id, symbol
HAVING SUM(CASE WHEN action = 'buy' THEN quantity ELSE -quantity END) > 0;

-- Portfolio summary view
CREATE OR REPLACE VIEW portfolio_summary AS
SELECT 
  user_id,
  COUNT(DISTINCT symbol) as total_holdings,
  SUM(total_quantity * COALESCE(avg_buy_price, 0)) as total_invested,
  MAX(last_transaction) as last_activity,
  MIN(first_transaction) as portfolio_start_date
FROM portfolio_positions
GROUP BY user_id;

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_transactions_user_id ON transactions(user_id);
CREATE INDEX IF NOT EXISTS idx_transactions_symbol ON transactions(symbol);
CREATE INDEX IF NOT EXISTS idx_transactions_timestamp ON transactions(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_transactions_user_symbol ON transactions(user_id, symbol);

CREATE INDEX IF NOT EXISTS idx_chat_messages_user_id ON chat_messages(user_id);
CREATE INDEX IF NOT EXISTS idx_chat_messages_created_at ON chat_messages(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_chat_messages_session ON chat_messages(session_id);

CREATE INDEX IF NOT EXISTS idx_user_profiles_updated_at ON user_profiles(updated_at DESC);

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Trigger to automatically update updated_at
CREATE TRIGGER update_user_profiles_updated_at 
    BEFORE UPDATE ON user_profiles 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- Function to create user profile on signup
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
  INSERT INTO public.user_profiles (id, display_name)
  VALUES (NEW.id, COALESCE(NEW.raw_user_meta_data->>'display_name', NEW.email));
  RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Trigger to create profile on user signup
DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

-- Comments for documentation
COMMENT ON TABLE user_profiles IS 'Extended user profile information';
COMMENT ON TABLE transactions IS 'All stock buy/sell transactions for users';
COMMENT ON TABLE chat_messages IS 'Chat conversation history between users and AI assistant';
COMMENT ON VIEW portfolio_positions IS 'Current stock positions calculated from transactions';
COMMENT ON VIEW portfolio_summary IS 'High-level portfolio statistics per user';