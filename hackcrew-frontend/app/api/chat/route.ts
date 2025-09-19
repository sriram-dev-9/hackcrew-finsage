import { NextRequest, NextResponse } from 'next/server';
import { processUserMessage } from '@/lib/services/ai-orchestrator';
import { createClient } from '@/lib/supabase/server';

export async function POST(request: NextRequest) {
  try {
    const { message, sessionId } = await request.json();
    
    if (!message || typeof message !== 'string') {
      return NextResponse.json(
        { error: 'Message is required and must be a string' },
        { status: 400 }
      );
    }

    // Get authenticated user
    const supabase = createClient();
    const { data: { user }, error: authError } = await supabase.auth.getUser();
    
    if (authError || !user) {
      return NextResponse.json(
        { error: 'Authentication required' },
        { status: 401 }
      );
    }

    console.log('📨 Processing chat message for user:', user.id);

    // Process message using AI orchestrator
    const response = await processUserMessage(user.id, message, sessionId);

    return NextResponse.json({
      response: response.message,
      portfolioData: response.portfolioData,
      recommendations: response.recommendations,
      actions: response.actions,
      metadata: response.metadata
    });

  } catch (error) {
    console.error('❌ Chat API error:', error);
    return NextResponse.json(
      { error: 'Internal server error during processing' },
      { status: 500 }
    );
  }
}

// Handle GET requests for health check
export async function GET() {
  return NextResponse.json({ 
    status: 'Chat API is running',
    timestamp: new Date().toISOString()
  });
}