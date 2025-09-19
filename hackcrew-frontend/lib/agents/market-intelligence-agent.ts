import { getStockPrice, getStockInfo } from '@/lib/services/finnhub-service';
import { getTechnicalIndicators } from '@/lib/services/stock-service';
import { Portfolio } from './portfolio-agent';

export interface MarketIntelligence {
  analysis: string;
  market_sentiment: 'bullish' | 'bearish' | 'neutral';
  sector_analysis: string;
  market_trends: string[];
  volatility_assessment: string;
  key_insights: string[];
  timestamp: string;
}

export async function marketIntelligenceAgent(portfolio: Portfolio): Promise<MarketIntelligence> {
  console.log('🎯 Market Intelligence Agent: Starting analysis');
  
  try {
    const symbols = portfolio.holdings.map(h => h.symbol);
    console.log(`📊 Analyzing market intelligence for: ${symbols.join(', ')}`);

    // Gather market data for all symbols
    const marketData = await Promise.allSettled(
      symbols.map(async (symbol) => {
        const [priceData, stockInfo, technicalData] = await Promise.all([
          getStockPrice(symbol),
          getStockInfo(symbol),
          getTechnicalIndicators(symbol)
        ]);
        
        return { symbol, priceData, stockInfo, technicalData };
      })
    );

    // Extract successful results
    const validData = marketData
      .filter((result): result is PromiseFulfilledResult<any> => result.status === 'fulfilled')
      .map(result => result.value)
      .filter(data => data.priceData !== null);

    if (validData.length === 0) {
      throw new Error('No market data available for analysis');
    }

    // Analyze market sentiment
    const sentiment = analyzeMarketSentiment(validData);
    
    // Analyze sectors
    const sectorAnalysis = analyzeSectors(validData);
    
    // Identify market trends
    const marketTrends = identifyMarketTrends(validData);
    
    // Assess volatility
    const volatilityAssessment = assessVolatility(validData);
    
    // Generate key insights
    const keyInsights = generateKeyInsights(validData, sentiment);
    
    // Create comprehensive analysis narrative
    const analysis = generateMarketAnalysis(validData, sentiment, sectorAnalysis, marketTrends);

    const intelligence: MarketIntelligence = {
      analysis,
      market_sentiment: sentiment,
      sector_analysis: sectorAnalysis,
      market_trends: marketTrends,
      volatility_assessment: volatilityAssessment,
      key_insights: keyInsights,
      timestamp: new Date().toISOString()
    };

    console.log(`🎯 Market sentiment: ${sentiment}`);
    console.log(`📈 Key trends: ${marketTrends.join(', ')}`);

    return intelligence;

  } catch (error) {
    console.error('❌ Market Intelligence Agent error:', error);
    
    return {
      analysis: 'Market intelligence analysis temporarily unavailable. The system is working to gather current market data for your portfolio holdings.',
      market_sentiment: 'neutral',
      sector_analysis: 'Sector analysis pending data collection.',
      market_trends: ['Data collection in progress'],
      volatility_assessment: 'Volatility assessment requires current market data.',
      key_insights: ['Please try again in a moment for detailed market intelligence.'],
      timestamp: new Date().toISOString()
    };
  }
}

function analyzeMarketSentiment(marketData: any[]): 'bullish' | 'bearish' | 'neutral' {
  const changes = marketData
    .map(data => data.priceData?.changePercent || 0)
    .filter(change => !isNaN(change));

  if (changes.length === 0) return 'neutral';

  const avgChange = changes.reduce((sum, change) => sum + change, 0) / changes.length;
  const positiveCount = changes.filter(change => change > 0).length;
  const negativeCount = changes.filter(change => change < 0).length;

  // Strong bullish if average change > 2% or majority gaining significantly
  if (avgChange > 2 || (positiveCount > negativeCount && avgChange > 0.5)) {
    return 'bullish';
  }
  
  // Strong bearish if average change < -2% or majority losing significantly
  if (avgChange < -2 || (negativeCount > positiveCount && avgChange < -0.5)) {
    return 'bearish';
  }

  return 'neutral';
}

function analyzeSectors(marketData: any[]): string {
  const sectors = marketData
    .map(data => data.stockInfo?.sector)
    .filter(sector => sector && sector !== 'N/A');

  if (sectors.length === 0) {
    return 'Sector diversification analysis requires additional company data.';
  }

  const sectorCounts = sectors.reduce((acc: Record<string, number>, sector: string) => {
    acc[sector] = (acc[sector] || 0) + 1;
    return acc;
  }, {});

  const dominantSector = Object.entries(sectorCounts)
    .sort(([,a], [,b]) => (b as number) - (a as number))[0];

  if (dominantSector) {
    const [sector, count] = dominantSector;
    const percentage = ((count as number) / sectors.length * 100).toFixed(0);
    
    if (count === sectors.length) {
      return `Portfolio is concentrated in ${sector} sector (100%). Consider diversification across other sectors for reduced risk.`;
    } else {
      return `Portfolio shows ${percentage}% exposure to ${sector} sector. ${Object.keys(sectorCounts).length} sectors represented, providing moderate diversification.`;
    }
  }

  return 'Balanced sector allocation detected across multiple industries.';
}

function identifyMarketTrends(marketData: any[]): string[] {
  const trends: string[] = [];
  
  // Analyze price movements
  const changes = marketData.map(data => data.priceData?.changePercent || 0);
  const avgChange = changes.reduce((sum, change) => sum + change, 0) / changes.length;
  
  if (avgChange > 1) {
    trends.push('Upward momentum across holdings');
  } else if (avgChange < -1) {
    trends.push('Downward pressure on portfolio');
  } else {
    trends.push('Sideways market movement');
  }

  // Analyze volatility
  const volatility = calculateVolatility(changes);
  if (volatility > 3) {
    trends.push('High volatility environment');
  } else if (volatility < 1) {
    trends.push('Low volatility, stable market');
  } else {
    trends.push('Moderate market volatility');
  }

  // Analyze technical indicators
  const technicalData = marketData.filter(data => data.technicalData);
  if (technicalData.length > 0) {
    const avgRSI = technicalData.reduce((sum, data) => sum + (data.technicalData?.rsi || 50), 0) / technicalData.length;
    
    if (avgRSI > 70) {
      trends.push('Overbought conditions detected');
    } else if (avgRSI < 30) {
      trends.push('Oversold conditions present');
    } else {
      trends.push('Balanced technical indicators');
    }
  }

  return trends.length > 0 ? trends : ['Market analysis in progress'];
}

function assessVolatility(marketData: any[]): string {
  const changes = marketData.map(data => data.priceData?.changePercent || 0);
  const volatility = calculateVolatility(changes);
  
  if (volatility > 5) {
    return `High volatility detected (${volatility.toFixed(1)}%). Consider risk management strategies and position sizing.`;
  } else if (volatility > 2) {
    return `Moderate volatility observed (${volatility.toFixed(1)}%). Normal market fluctuations within expected ranges.`;
  } else {
    return `Low volatility environment (${volatility.toFixed(1)}%). Stable market conditions with minimal price swings.`;
  }
}

function calculateVolatility(changes: number[]): number {
  if (changes.length <= 1) return 0;
  
  const mean = changes.reduce((sum, change) => sum + change, 0) / changes.length;
  const variance = changes.reduce((sum, change) => sum + Math.pow(change - mean, 2), 0) / changes.length;
  
  return Math.sqrt(variance);
}

function generateKeyInsights(marketData: any[], sentiment: string): string[] {
  const insights: string[] = [];
  
  // Performance insights
  const gainers = marketData.filter(data => (data.priceData?.changePercent || 0) > 0);
  const losers = marketData.filter(data => (data.priceData?.changePercent || 0) < 0);
  
  if (gainers.length > losers.length) {
    insights.push(`${gainers.length} holdings showing positive performance vs ${losers.length} declining`);
  } else if (losers.length > gainers.length) {
    insights.push(`${losers.length} holdings under pressure vs ${gainers.length} advancing`);
  } else {
    insights.push('Balanced performance across holdings');
  }

  // Market timing insights
  if (sentiment === 'bullish') {
    insights.push('Market conditions favor current holdings with positive momentum');
  } else if (sentiment === 'bearish') {
    insights.push('Defensive positioning may be prudent in current market environment');
  } else {
    insights.push('Neutral market provides opportunity for strategic positioning');
  }

  // Technical insights
  insights.push('Technical analysis suggests monitoring key support and resistance levels');
  
  return insights;
}

function generateMarketAnalysis(
  marketData: any[], 
  sentiment: string, 
  sectorAnalysis: string, 
  trends: string[]
): string {
  const symbolCount = marketData.length;
  const avgChange = marketData.reduce((sum, data) => sum + (data.priceData?.changePercent || 0), 0) / symbolCount;
  
  let analysis = `Market intelligence analysis covering ${symbolCount} holdings shows `;
  
  // Sentiment description
  switch (sentiment) {
    case 'bullish':
      analysis += `bullish sentiment with an average gain of ${avgChange.toFixed(2)}%. `;
      break;
    case 'bearish':
      analysis += `bearish sentiment with an average decline of ${Math.abs(avgChange).toFixed(2)}%. `;
      break;
    default:
      analysis += `neutral sentiment with mixed performance averaging ${avgChange.toFixed(2)}%. `;
  }

  // Add sector insights
  analysis += sectorAnalysis + ' ';

  // Add trend insights
  if (trends.length > 0) {
    analysis += `Current market trends indicate: ${trends.join(', ').toLowerCase()}. `;
  }

  // Add actionable conclusion
  if (sentiment === 'bullish') {
    analysis += 'Consider maintaining current positions while monitoring for profit-taking opportunities.';
  } else if (sentiment === 'bearish') {
    analysis += 'Review position sizing and consider defensive strategies or hedging options.';
  } else {
    analysis += 'Market neutrality provides flexibility for both defensive and growth strategies.';
  }

  return analysis;
}