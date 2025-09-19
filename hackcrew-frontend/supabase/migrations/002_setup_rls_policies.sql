-- Migration: Set up Row Level Security (RLS) policies
-- This ensures users can only access their own data

-- Enable RLS on all tables
ALTER TABLE user_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE transactions ENABLE ROW LEVEL SECURITY;
ALTER TABLE chat_messages ENABLE ROW LEVEL SECURITY;

-- User Profiles Policies
-- Users can view and update their own profile
CREATE POLICY "Users can view own profile" ON user_profiles
  FOR SELECT USING (auth.uid() = id);

CREATE POLICY "Users can update own profile" ON user_profiles
  FOR UPDATE USING (auth.uid() = id);

CREATE POLICY "Users can insert own profile" ON user_profiles
  FOR INSERT WITH CHECK (auth.uid() = id);

-- Transactions Policies
-- Users can view their own transactions
CREATE POLICY "Users can view own transactions" ON transactions
  FOR SELECT USING (auth.uid() = user_id);

-- Users can insert their own transactions
CREATE POLICY "Users can insert own transactions" ON transactions
  FOR INSERT WITH CHECK (auth.uid() = user_id);

-- Users can update their own transactions (for corrections)
CREATE POLICY "Users can update own transactions" ON transactions
  FOR UPDATE USING (auth.uid() = user_id);

-- Users can delete their own transactions (for corrections)
CREATE POLICY "Users can delete own transactions" ON transactions
  FOR DELETE USING (auth.uid() = user_id);

-- Chat Messages Policies
-- Users can view their own chat messages
CREATE POLICY "Users can view own chat messages" ON chat_messages
  FOR SELECT USING (auth.uid() = user_id);

-- Users can insert their own chat messages
CREATE POLICY "Users can insert own chat messages" ON chat_messages
  FOR INSERT WITH CHECK (auth.uid() = user_id);

-- Users can update their own chat messages (for editing)
CREATE POLICY "Users can update own chat messages" ON chat_messages
  FOR UPDATE USING (auth.uid() = user_id);

-- Users can delete their own chat messages
CREATE POLICY "Users can delete own chat messages" ON chat_messages
  FOR DELETE USING (auth.uid() = user_id);

-- Grant necessary permissions to authenticated users
GRANT USAGE ON SCHEMA public TO authenticated;
GRANT ALL ON ALL TABLES IN SCHEMA public TO authenticated;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO authenticated;

-- Grant permissions for the views
GRANT SELECT ON portfolio_positions TO authenticated;
GRANT SELECT ON portfolio_summary TO authenticated;

-- Create a function to check if user owns a portfolio position
CREATE OR REPLACE FUNCTION user_owns_position(position_user_id UUID)
RETURNS BOOLEAN AS $$
BEGIN
  RETURN auth.uid() = position_user_id;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Create a function to get user's current portfolio
CREATE OR REPLACE FUNCTION get_user_portfolio(target_user_id UUID DEFAULT NULL)
RETURNS TABLE (
  symbol VARCHAR(10),
  total_quantity DECIMAL(15,4),
  avg_buy_price DECIMAL(15,4),
  last_transaction TIMESTAMP WITH TIME ZONE,
  transaction_count BIGINT,
  first_transaction TIMESTAMP WITH TIME ZONE
) AS $$
BEGIN
  -- Use current user if no target specified
  IF target_user_id IS NULL THEN
    target_user_id := auth.uid();
  END IF;
  
  -- Check if user is requesting their own data
  IF auth.uid() != target_user_id THEN
    RAISE EXCEPTION 'Access denied: Cannot access other users portfolio data';
  END IF;
  
  RETURN QUERY
  SELECT 
    pp.symbol,
    pp.total_quantity,
    pp.avg_buy_price,
    pp.last_transaction,
    pp.transaction_count,
    pp.first_transaction
  FROM portfolio_positions pp
  WHERE pp.user_id = target_user_id
  ORDER BY pp.last_transaction DESC;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Create a function to record a new transaction
CREATE OR REPLACE FUNCTION record_transaction(
  p_symbol VARCHAR(10),
  p_quantity DECIMAL(15,4),
  p_action VARCHAR(10),
  p_price DECIMAL(15,4) DEFAULT NULL,
  p_source VARCHAR(20) DEFAULT 'chat',
  p_notes TEXT DEFAULT NULL,
  p_metadata JSONB DEFAULT '{}'::jsonb
)
RETURNS UUID AS $$
DECLARE
  transaction_id UUID;
  current_user_id UUID;
BEGIN
  -- Get current user
  current_user_id := auth.uid();
  
  IF current_user_id IS NULL THEN
    RAISE EXCEPTION 'Authentication required';
  END IF;
  
  -- Validate inputs
  IF p_symbol IS NULL OR LENGTH(TRIM(p_symbol)) = 0 THEN
    RAISE EXCEPTION 'Symbol is required';
  END IF;
  
  IF p_quantity <= 0 THEN
    RAISE EXCEPTION 'Quantity must be positive';
  END IF;
  
  IF p_action NOT IN ('buy', 'sell') THEN
    RAISE EXCEPTION 'Action must be buy or sell';
  END IF;
  
  IF p_price IS NOT NULL AND p_price < 0 THEN
    RAISE EXCEPTION 'Price cannot be negative';
  END IF;
  
  -- Insert transaction
  INSERT INTO transactions (
    user_id,
    symbol,
    quantity,
    action,
    price,
    source,
    notes,
    metadata
  ) VALUES (
    current_user_id,
    UPPER(TRIM(p_symbol)),
    p_quantity,
    p_action,
    p_price,
    p_source,
    p_notes,
    p_metadata
  ) RETURNING id INTO transaction_id;
  
  RETURN transaction_id;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Create a function to get chat history
CREATE OR REPLACE FUNCTION get_chat_history(
  limit_count INTEGER DEFAULT 50,
  session_filter UUID DEFAULT NULL
)
RETURNS TABLE (
  id UUID,
  content TEXT,
  role VARCHAR(20),
  metadata JSONB,
  created_at TIMESTAMP WITH TIME ZONE,
  session_id UUID
) AS $$
DECLARE
  current_user_id UUID;
BEGIN
  current_user_id := auth.uid();
  
  IF current_user_id IS NULL THEN
    RAISE EXCEPTION 'Authentication required';
  END IF;
  
  RETURN QUERY
  SELECT 
    cm.id,
    cm.content,
    cm.role,
    cm.metadata,
    cm.created_at,
    cm.session_id
  FROM chat_messages cm
  WHERE cm.user_id = current_user_id
    AND (session_filter IS NULL OR cm.session_id = session_filter)
  ORDER BY cm.created_at DESC
  LIMIT limit_count;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Create a function to save chat message
CREATE OR REPLACE FUNCTION save_chat_message(
  p_content TEXT,
  p_role VARCHAR(20),
  p_metadata JSONB DEFAULT '{}'::jsonb,
  p_session_id UUID DEFAULT NULL
)
RETURNS UUID AS $$
DECLARE
  message_id UUID;
  current_user_id UUID;
BEGIN
  current_user_id := auth.uid();
  
  IF current_user_id IS NULL THEN
    RAISE EXCEPTION 'Authentication required';
  END IF;
  
  IF p_content IS NULL OR LENGTH(TRIM(p_content)) = 0 THEN
    RAISE EXCEPTION 'Message content is required';
  END IF;
  
  IF p_role NOT IN ('user', 'assistant') THEN
    RAISE EXCEPTION 'Role must be user or assistant';
  END IF;
  
  INSERT INTO chat_messages (
    user_id,
    content,
    role,
    metadata,
    session_id
  ) VALUES (
    current_user_id,
    p_content,
    p_role,
    p_metadata,
    p_session_id
  ) RETURNING id INTO message_id;
  
  RETURN message_id;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Comments
COMMENT ON FUNCTION get_user_portfolio IS 'Get current portfolio positions for authenticated user';
COMMENT ON FUNCTION record_transaction IS 'Record a new stock transaction for authenticated user';
COMMENT ON FUNCTION get_chat_history IS 'Get chat message history for authenticated user';
COMMENT ON FUNCTION save_chat_message IS 'Save a new chat message for authenticated user';