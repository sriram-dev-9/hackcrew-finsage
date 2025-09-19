import { getStockPrice, getStockInfo } from '@/lib/services/finnhub-service';
import { Portfolio } from './portfolio-agent';

export interface Recommendation {
  symbol: string;
  action: 'buy' | 'sell' | 'hold' | 'reduce' | 'increase';
  reasoning: string;
  priority: 'high' | 'medium' | 'low';
  target_allocation?: number;
  price_target?: number;
  timeframe: 'short' | 'medium' | 'long';
  confidence: number;
  risk_considerations: string;
}

export interface RecommendationEngine {
  recommendations: Recommendation[];
  portfolio_summary: string;
  overall_strategy: string;
  risk_management: string;
  diversification_suggestions: string[];
  market_outlook: string;
  action_priorities: string[];
  timestamp: string;
}

export async function recommendationEngineAgent(portfolio: Portfolio): Promise<RecommendationEngine> {
  console.log('💡 Recommendation Engine Agent: Starting analysis');
  
  try {
    const symbols = portfolio.holdings.map(h => h.symbol);
    console.log(`💡 Generating recommendations for: ${symbols.join(', ')}`);

    // Gather comprehensive data for recommendations
    const analysisData = await Promise.allSettled(
      portfolio.holdings.map(async (holding) => {
        const [priceData, stockInfo] = await Promise.all([
          getStockPrice(holding.symbol),
          getStockInfo(holding.symbol)
        ]);
        
        return { holding, priceData, stockInfo };
      })
    );

    // Extract successful results
    const validData = analysisData
      .filter((result): result is PromiseFulfilledResult<any> => result.status === 'fulfilled')
      .map(result => result.value)
      .filter(data => data.priceData !== null);

    if (validData.length === 0) {
      throw new Error('No data available for generating recommendations');
    }

    // Calculate total portfolio value for allocation analysis
    const totalValue = validData.reduce((sum, data) => {
      return sum + (data.priceData.price * data.holding.quantity);
    }, 0);

    // Generate individual stock recommendations
    const recommendations = validData.map(data => 
      generateStockRecommendation(data, totalValue)
    );

    // Analyze portfolio composition
    const portfolioSummary = generatePortfolioSummary(validData, totalValue);
    
    // Determine overall strategy
    const overallStrategy = determineOverallStrategy(recommendations, validData);
    
    // Generate risk management guidance
    const riskManagement = generateRiskManagement(validData, recommendations);
    
    // Suggest diversification improvements
    const diversificationSuggestions = generateDiversificationSuggestions(validData);
    
    // Assess market outlook
    const marketOutlook = generateMarketOutlook(validData);
    
    // Prioritize actions
    const actionPriorities = generateActionPriorities(recommendations);

    const engine: RecommendationEngine = {
      recommendations,
      portfolio_summary: portfolioSummary,
      overall_strategy: overallStrategy,
      risk_management: riskManagement,
      diversification_suggestions: diversificationSuggestions,
      market_outlook: marketOutlook,
      action_priorities: actionPriorities,
      timestamp: new Date().toISOString()
    };

    console.log(`💡 Generated ${recommendations.length} recommendations`);
    console.log(`🎯 Overall strategy: ${overallStrategy.substring(0, 50)}...`);

    return engine;

  } catch (error) {
    console.error('❌ Recommendation Engine Agent error:', error);
    
    return {
      recommendations: [],
      portfolio_summary: 'Portfolio analysis temporarily unavailable. The system is working to gather current market data for generating recommendations.',
      overall_strategy: 'Maintain current positions while system gathers data for analysis.',
      risk_management: 'Continue monitoring portfolio performance and market conditions.',
      diversification_suggestions: ['Consider reviewing portfolio balance when data becomes available'],
      market_outlook: 'Market outlook assessment requires current market data.',
      action_priorities: ['Wait for system to complete data collection before making changes'],
      timestamp: new Date().toISOString()
    };
  }
}

function generateStockRecommendation(data: any, totalPortfolioValue: number): Recommendation {
  const { holding, priceData, stockInfo } = data;
  const currentValue = priceData.price * holding.quantity;
  const allocation = currentValue / totalPortfolioValue;
  const changePercent = priceData.changePercent || 0;

  // Analyze fundamental factors
  const fundamentalScore = analyzeFundamentals(stockInfo, priceData);
  
  // Analyze technical factors
  const technicalScore = analyzeTechnicalFactors(priceData, changePercent);
  
  // Analyze allocation appropriateness
  const allocationScore = analyzeAllocation(allocation, stockInfo?.sector);
  
  // Combine scores for overall recommendation
  const overallScore = (fundamentalScore + technicalScore + allocationScore) / 3;
  
  // Generate recommendation based on score
  const recommendation = generateRecommendationFromScore(
    overallScore, 
    allocation, 
    changePercent, 
    holding.symbol
  );

  return recommendation;
}

function analyzeFundamentals(stockInfo: any, priceData: any): number {
  let score = 0.5; // Neutral starting point
  
  // Market cap consideration
  if (stockInfo?.marketCap) {
    if (stockInfo.marketCap > 100000000000) { // Large cap
      score += 0.1; // Stability bonus
    } else if (stockInfo.marketCap < 2000000000) { // Small cap
      score += 0.05; // Growth potential but higher risk
    }
  }
  
  // Sector considerations
  const growthSectors = ['Technology', 'Healthcare', 'Energy'];
  const defensiveSectors = ['Utilities', 'Consumer Staples', 'Real Estate'];
  
  if (growthSectors.includes(stockInfo?.sector)) {
    score += 0.1; // Growth potential
  } else if (defensiveSectors.includes(stockInfo?.sector)) {
    score += 0.05; // Defensive characteristics
  }
  
  return Math.min(1, Math.max(0, score));
}

function analyzeTechnicalFactors(priceData: any, changePercent: number): number {
  let score = 0.5; // Neutral starting point
  
  // Recent performance
  if (changePercent > 5) {
    score -= 0.1; // May be overbought
  } else if (changePercent > 2) {
    score += 0.1; // Positive momentum
  } else if (changePercent < -5) {
    score += 0.15; // Potential value opportunity
  } else if (changePercent < -2) {
    score -= 0.05; // Weak momentum
  }
  
  // Volume consideration (if available)
  if (priceData.volume) {
    if (priceData.volume > 1000000) {
      score += 0.05; // Good liquidity
    }
  }
  
  return Math.min(1, Math.max(0, score));
}

function analyzeAllocation(allocation: number, sector?: string): number {
  let score = 0.5; // Neutral starting point
  
  // Allocation size analysis
  if (allocation > 0.25) {
    score -= 0.2; // Over-concentrated
  } else if (allocation > 0.15) {
    score -= 0.1; // Somewhat concentrated
  } else if (allocation < 0.02) {
    score -= 0.05; // Too small to be meaningful
  } else {
    score += 0.1; // Good allocation size
  }
  
  return Math.min(1, Math.max(0, score));
}

function generateRecommendationFromScore(
  score: number,
  allocation: number,
  changePercent: number,
  symbol: string
): Recommendation {
  let action: 'buy' | 'sell' | 'hold' | 'reduce' | 'increase' = 'hold';
  let reasoning = '';
  let priority: 'high' | 'medium' | 'low' = 'medium';
  let timeframe: 'short' | 'medium' | 'long' = 'medium';
  let confidence = score;

  // Determine action based on score and allocation
  if (score > 0.7) {
    if (allocation < 0.1) {
      action = 'increase';
      reasoning = 'Strong fundamentals and technical indicators suggest increasing position size.';
      priority = 'high';
    } else {
      action = 'hold';
      reasoning = 'Excellent performance metrics support maintaining current position.';
      priority = 'low';
    }
  } else if (score > 0.6) {
    action = 'hold';
    reasoning = 'Solid fundamentals justify current allocation with monitoring for opportunities.';
    priority = 'low';
  } else if (score < 0.3) {
    action = 'reduce';
    reasoning = 'Weak performance metrics and risk factors suggest reducing exposure.';
    priority = 'high';
    timeframe = 'short';
  } else if (score < 0.4) {
    if (allocation > 0.15) {
      action = 'reduce';
      reasoning = 'Moderate concerns combined with high allocation suggest risk reduction.';
      priority = 'medium';
    } else {
      action = 'hold';
      reasoning = 'Mixed signals suggest maintaining current small position with close monitoring.';
      priority = 'medium';
    }
  }

  // Special considerations for very high/low recent performance
  if (changePercent > 10) {
    action = 'hold';
    reasoning += ' Recent strong gains suggest waiting for pullback before adding.';
    timeframe = 'short';
  } else if (changePercent < -15) {
    if (score > 0.5) {
      action = 'increase';
      reasoning = 'Significant decline with solid fundamentals presents accumulation opportunity.';
      priority = 'high';
    }
  }

  // Calculate price target (simplified)
  const priceTarget = calculatePriceTarget(symbol, changePercent);

  return {
    symbol,
    action,
    reasoning,
    priority,
    target_allocation: calculateTargetAllocation(action, allocation),
    price_target: priceTarget,
    timeframe,
    confidence,
    risk_considerations: generateRiskConsiderations(action, allocation, changePercent)
  };
}

function calculatePriceTarget(symbol: string, changePercent: number): number | undefined {
  // Simplified price target calculation
  // In production, this would use more sophisticated valuation models
  
  const baseTargets: Record<string, number> = {
    'AAPL': 180,
    'MSFT': 400,
    'GOOGL': 140,
    'AMZN': 150,
    'TSLA': 250,
    'META': 320,
    'NVDA': 500
  };

  return baseTargets[symbol];
}

function calculateTargetAllocation(action: string, currentAllocation: number): number | undefined {
  switch (action) {
    case 'increase':
      return Math.min(0.2, currentAllocation * 1.5);
    case 'reduce':
      return Math.max(0.02, currentAllocation * 0.7);
    case 'buy':
      return Math.min(0.15, 0.1);
    default:
      return undefined;
  }
}

function generateRiskConsiderations(
  action: string,
  allocation: number,
  changePercent: number
): string {
  let considerations = '';

  if (allocation > 0.2) {
    considerations += 'High concentration risk requires monitoring. ';
  }

  if (Math.abs(changePercent) > 5) {
    considerations += 'Recent volatility suggests careful timing of any changes. ';
  }

  if (action === 'increase' || action === 'buy') {
    considerations += 'Consider dollar-cost averaging to reduce timing risk. ';
  }

  if (action === 'reduce' || action === 'sell') {
    considerations += 'Monitor for tax implications and market timing. ';
  }

  return considerations || 'Standard market risks apply to this position.';
}

function generatePortfolioSummary(validData: any[], totalValue: number): string {
  const holdingCount = validData.length;
  const avgChange = validData.reduce((sum, data) => sum + (data.priceData.changePercent || 0), 0) / holdingCount;
  
  let summary = `Portfolio contains ${holdingCount} holdings valued at $${totalValue.toLocaleString()}. `;
  
  if (avgChange > 2) {
    summary += 'Strong recent performance with positive momentum across holdings. ';
  } else if (avgChange < -2) {
    summary += 'Recent weakness requires attention and potential rebalancing. ';
  } else {
    summary += 'Stable performance with balanced risk/return characteristics. ';
  }

  // Analyze concentration
  const holdings = validData.map(data => ({
    symbol: data.holding.symbol,
    value: data.priceData.price * data.holding.quantity
  })).sort((a, b) => b.value - a.value);

  const topHolding = holdings[0];
  const topConcentration = topHolding.value / totalValue;

  if (topConcentration > 0.3) {
    summary += `High concentration in ${topHolding.symbol} (${(topConcentration * 100).toFixed(1)}%) presents concentration risk.`;
  } else {
    summary += 'Reasonable position sizing supports risk management objectives.';
  }

  return summary;
}

function determineOverallStrategy(recommendations: Recommendation[], validData: any[]): string {
  const actions = recommendations.map(r => r.action);
  const buyActions = actions.filter(a => a === 'buy' || a === 'increase').length;
  const sellActions = actions.filter(a => a === 'sell' || a === 'reduce').length;
  const holdActions = actions.filter(a => a === 'hold').length;

  let strategy = '';

  if (buyActions > sellActions && buyActions > holdActions) {
    strategy = 'Growth-oriented strategy recommended with selective position increases. ';
  } else if (sellActions > buyActions) {
    strategy = 'Defensive strategy appropriate with risk reduction focus. ';
  } else {
    strategy = 'Balanced approach with emphasis on current position maintenance. ';
  }

  // Add market context
  const avgPerformance = validData.reduce((sum, data) => sum + (data.priceData.changePercent || 0), 0) / validData.length;
  
  if (avgPerformance > 3) {
    strategy += 'Strong market conditions support maintaining equity exposure.';
  } else if (avgPerformance < -3) {
    strategy += 'Market weakness suggests cautious positioning and defensive measures.';
  } else {
    strategy += 'Neutral market environment provides flexibility for tactical adjustments.';
  }

  return strategy;
}

function generateRiskManagement(validData: any[], recommendations: Recommendation[]): string {
  const highPriorityRecommendations = recommendations.filter(r => r.priority === 'high');
  const reduceActions = recommendations.filter(r => r.action === 'reduce' || r.action === 'sell');

  let guidance = 'Risk management considerations: ';

  if (highPriorityRecommendations.length > 0) {
    guidance += `${highPriorityRecommendations.length} high-priority actions identified requiring immediate attention. `;
  }

  if (reduceActions.length > 0) {
    guidance += `Risk reduction recommended for ${reduceActions.length} positions. `;
  }

  // Check for concentration risks
  const totalValue = validData.reduce((sum, data) => sum + (data.priceData.price * data.holding.quantity), 0);
  const concentratedPositions = validData.filter(data => {
    const allocation = (data.priceData.price * data.holding.quantity) / totalValue;
    return allocation > 0.2;
  });

  if (concentratedPositions.length > 0) {
    guidance += `Monitor ${concentratedPositions.length} concentrated positions for rebalancing opportunities. `;
  }

  guidance += 'Maintain stop-loss disciplines and regular portfolio reviews.';

  return guidance;
}

function generateDiversificationSuggestions(validData: any[]): string[] {
  const suggestions: string[] = [];
  
  // Analyze sector concentration
  const sectors = validData
    .map(data => data.stockInfo?.sector)
    .filter(sector => sector);

  const sectorCounts = sectors.reduce((acc: Record<string, number>, sector: string) => {
    acc[sector] = (acc[sector] || 0) + 1;
    return acc;
  }, {});

  if (Object.keys(sectorCounts).length < 3) {
    suggestions.push('Consider adding exposure to additional sectors for improved diversification');
  }

  // Check for international exposure
  const hasInternational = validData.some(data => 
    data.stockInfo?.country && data.stockInfo.country !== 'United States'
  );
  
  if (!hasInternational) {
    suggestions.push('Consider international exposure for geographic diversification');
  }

  // Check portfolio size
  if (validData.length < 5) {
    suggestions.push('Increase number of holdings for better risk distribution');
  } else if (validData.length > 20) {
    suggestions.push('Consider consolidating positions to reduce complexity while maintaining diversification');
  }

  // Asset class suggestions
  suggestions.push('Consider adding fixed income or alternative investments for asset class diversification');

  return suggestions;
}

function generateMarketOutlook(validData: any[]): string {
  const avgPerformance = validData.reduce((sum, data) => sum + (data.priceData.changePercent || 0), 0) / validData.length;
  const positiveCount = validData.filter(data => (data.priceData.changePercent || 0) > 0).length;
  const totalCount = validData.length;

  let outlook = 'Market outlook based on portfolio performance: ';

  if (avgPerformance > 2 && positiveCount / totalCount > 0.7) {
    outlook += 'Positive momentum with broad-based strength suggests favorable market conditions. ';
  } else if (avgPerformance < -2 && positiveCount / totalCount < 0.3) {
    outlook += 'Weakness across holdings indicates challenging market environment requiring caution. ';
  } else {
    outlook += 'Mixed signals suggest selective market conditions with stock-specific opportunities. ';
  }

  outlook += 'Continue monitoring economic indicators and market sentiment for tactical adjustments.';

  return outlook;
}

function generateActionPriorities(recommendations: Recommendation[]): string[] {
  const priorities: string[] = [];
  
  const highPriority = recommendations.filter(r => r.priority === 'high');
  const reduceActions = recommendations.filter(r => r.action === 'reduce' || r.action === 'sell');
  const buyActions = recommendations.filter(r => r.action === 'buy' || r.action === 'increase');

  if (reduceActions.length > 0) {
    priorities.push(`Risk reduction: Review ${reduceActions.map(r => r.symbol).join(', ')} for position sizing`);
  }

  if (buyActions.length > 0) {
    priorities.push(`Growth opportunities: Consider increasing ${buyActions.map(r => r.symbol).join(', ')}`);
  }

  if (highPriority.length > 0) {
    priorities.push(`Immediate attention: ${highPriority.map(r => r.symbol).join(', ')} require prompt review`);
  }

  priorities.push('Regular monitoring: Continue tracking all positions for changes in fundamentals');

  return priorities;
}