import { getStockPrice } from '@/lib/services/finnhub-service';
import { getTechnicalIndicators } from '@/lib/services/stock-service';
import { Portfolio } from './portfolio-agent';

export interface TechnicalSignal {
  symbol: string;
  signal: 'buy' | 'sell' | 'hold';
  strength: number; // 0-100
  indicators: {
    sma_20: number;
    sma_50: number;
    rsi: number;
    macd?: number;
    bollinger_position?: 'upper' | 'middle' | 'lower';
  };
  support_resistance: {
    support: number;
    resistance: number;
    current_position: 'near_support' | 'near_resistance' | 'middle';
  };
  trend: 'uptrend' | 'downtrend' | 'sideways';
  confidence: number;
}

export interface TechnicalAnalysis {
  summary: string;
  overall_trend: 'bullish' | 'bearish' | 'neutral';
  signals: TechnicalSignal[];
  key_levels: string;
  momentum_analysis: string;
  risk_factors: string[];
  timestamp: string;
}

export async function technicalAnalysisAgent(portfolio: Portfolio): Promise<TechnicalAnalysis> {
  console.log('📊 Technical Analysis Agent: Starting analysis');
  
  try {
    const symbols = portfolio.holdings.map(h => h.symbol);
    console.log(`📊 Performing technical analysis for: ${symbols.join(', ')}`);

    // Gather technical data for all symbols
    const technicalData = await Promise.allSettled(
      symbols.map(async (symbol) => {
        const [indicators, priceData] = await Promise.all([
          getTechnicalIndicators(symbol),
          getStockPrice(symbol)
        ]);
        
        return { symbol, indicators, priceData };
      })
    );

    // Extract successful results
    const validData = technicalData
      .filter((result): result is PromiseFulfilledResult<any> => result.status === 'fulfilled')
      .map(result => result.value)
      .filter(data => data.indicators !== null && data.priceData !== null);

    if (validData.length === 0) {
      throw new Error('No technical data available for analysis');
    }

    // Generate technical signals for each stock
    const signals = validData.map(data => generateTechnicalSignal(data));
    
    // Analyze overall trend
    const overallTrend = analyzeOverallTrend(signals);
    
    // Identify key levels
    const keyLevels = identifyKeyLevels(validData);
    
    // Analyze momentum
    const momentumAnalysis = analyzeMomentum(validData);
    
    // Identify risk factors
    const riskFactors = identifyRiskFactors(validData, signals);
    
    // Generate summary
    const summary = generateTechnicalSummary(signals, overallTrend, symbols);

    const analysis: TechnicalAnalysis = {
      summary,
      overall_trend: overallTrend,
      signals,
      key_levels: keyLevels,
      momentum_analysis: momentumAnalysis,
      risk_factors: riskFactors,
      timestamp: new Date().toISOString()
    };

    console.log(`📊 Overall trend: ${overallTrend}`);
    console.log(`🎯 Generated ${signals.length} technical signals`);

    return analysis;

  } catch (error) {
    console.error('❌ Technical Analysis Agent error:', error);
    
    return {
      summary: 'Technical analysis temporarily unavailable. The system is working to gather current market data for technical indicators.',
      overall_trend: 'neutral',
      signals: [],
      key_levels: 'Key support and resistance levels require current market data.',
      momentum_analysis: 'Momentum analysis pending technical indicator data.',
      risk_factors: ['Technical analysis requires current market data for accurate assessment.'],
      timestamp: new Date().toISOString()
    };
  }
}

function generateTechnicalSignal(data: any): TechnicalSignal {
  const { symbol, indicators, priceData } = data;
  const currentPrice = priceData.price;
  
  // Calculate signal based on multiple indicators
  let signalScore = 0;
  let confidence = 0;

  // SMA analysis
  const sma20 = indicators.sma_20;
  const sma50 = indicators.sma_50;
  
  if (currentPrice > sma20 && sma20 > sma50) {
    signalScore += 30; // Bullish SMA alignment
  } else if (currentPrice < sma20 && sma20 < sma50) {
    signalScore -= 30; // Bearish SMA alignment
  }

  // RSI analysis
  const rsi = indicators.rsi;
  if (rsi < 30) {
    signalScore += 20; // Oversold - potential buy
  } else if (rsi > 70) {
    signalScore -= 20; // Overbought - potential sell
  }

  // MACD analysis (if available)
  if (indicators.macd !== undefined) {
    if (indicators.macd > 0) {
      signalScore += 10;
    } else {
      signalScore -= 10;
    }
  }

  // Bollinger Bands position
  let bollingerPosition: 'upper' | 'middle' | 'lower' = 'middle';
  if (indicators.bollinger_upper && indicators.bollinger_lower) {
    if (currentPrice > indicators.bollinger_upper) {
      bollingerPosition = 'upper';
      signalScore -= 15; // Near upper band - potential sell
    } else if (currentPrice < indicators.bollinger_lower) {
      bollingerPosition = 'lower';
      signalScore += 15; // Near lower band - potential buy
    }
  }

  // Support and resistance analysis
  const support = indicators.support_level || currentPrice * 0.95;
  const resistance = indicators.resistance_level || currentPrice * 1.05;
  
  let currentPosition: 'near_support' | 'near_resistance' | 'middle' = 'middle';
  const supportDistance = Math.abs(currentPrice - support) / currentPrice;
  const resistanceDistance = Math.abs(resistance - currentPrice) / currentPrice;
  
  if (supportDistance < 0.02) {
    currentPosition = 'near_support';
    signalScore += 10; // Near support - potential bounce
  } else if (resistanceDistance < 0.02) {
    currentPosition = 'near_resistance';
    signalScore -= 10; // Near resistance - potential rejection
  }

  // Determine trend
  let trend: 'uptrend' | 'downtrend' | 'sideways' = 'sideways';
  if (currentPrice > sma20 && sma20 > sma50 && signalScore > 0) {
    trend = 'uptrend';
  } else if (currentPrice < sma20 && sma20 < sma50 && signalScore < 0) {
    trend = 'downtrend';
  }

  // Calculate confidence based on indicator alignment
  confidence = Math.min(95, Math.abs(signalScore) * 2);

  // Determine final signal
  let signal: 'buy' | 'sell' | 'hold' = 'hold';
  if (signalScore > 25) {
    signal = 'buy';
  } else if (signalScore < -25) {
    signal = 'sell';
  }

  return {
    symbol,
    signal,
    strength: Math.abs(signalScore),
    indicators: {
      sma_20: sma20,
      sma_50: sma50,
      rsi: rsi,
      macd: indicators.macd,
      bollinger_position: bollingerPosition
    },
    support_resistance: {
      support,
      resistance,
      current_position: currentPosition
    },
    trend,
    confidence
  };
}

function analyzeOverallTrend(signals: TechnicalSignal[]): 'bullish' | 'bearish' | 'neutral' {
  if (signals.length === 0) return 'neutral';

  const bullishSignals = signals.filter(s => s.signal === 'buy' || s.trend === 'uptrend').length;
  const bearishSignals = signals.filter(s => s.signal === 'sell' || s.trend === 'downtrend').length;
  
  const bullishRatio = bullishSignals / signals.length;
  const bearishRatio = bearishSignals / signals.length;

  if (bullishRatio > 0.6) return 'bullish';
  if (bearishRatio > 0.6) return 'bearish';
  return 'neutral';
}

function identifyKeyLevels(technicalData: any[]): string {
  if (technicalData.length === 0) {
    return 'No key levels identified due to insufficient data.';
  }

  const levels: string[] = [];
  
  technicalData.forEach(data => {
    const { symbol, indicators, priceData } = data;
    const currentPrice = priceData.price;
    
    const support = indicators.support_level || currentPrice * 0.95;
    const resistance = indicators.resistance_level || currentPrice * 1.05;
    
    levels.push(`${symbol}: Support $${support.toFixed(2)}, Resistance $${resistance.toFixed(2)}`);
  });

  return `Key technical levels identified: ${levels.join('; ')}. Monitor these levels for potential breakouts or reversals.`;
}

function analyzeMomentum(technicalData: any[]): string {
  if (technicalData.length === 0) {
    return 'Momentum analysis requires technical indicator data.';
  }

  const rsiValues = technicalData
    .map(data => data.indicators?.rsi)
    .filter(rsi => rsi !== undefined && rsi !== null);

  if (rsiValues.length === 0) {
    return 'RSI data unavailable for momentum analysis.';
  }

  const avgRSI = rsiValues.reduce((sum, rsi) => sum + rsi, 0) / rsiValues.length;
  const overboughtCount = rsiValues.filter(rsi => rsi > 70).length;
  const oversoldCount = rsiValues.filter(rsi => rsi < 30).length;

  let analysis = `Portfolio momentum analysis: Average RSI is ${avgRSI.toFixed(1)}. `;

  if (avgRSI > 60) {
    analysis += 'Strong upward momentum detected across holdings. ';
  } else if (avgRSI < 40) {
    analysis += 'Weak momentum suggesting potential accumulation phase. ';
  } else {
    analysis += 'Balanced momentum across portfolio holdings. ';
  }

  if (overboughtCount > 0) {
    analysis += `${overboughtCount} holdings in overbought territory. `;
  }
  if (oversoldCount > 0) {
    analysis += `${oversoldCount} holdings in oversold territory. `;
  }

  return analysis;
}

function identifyRiskFactors(technicalData: any[], signals: TechnicalSignal[]): string[] {
  const riskFactors: string[] = [];

  // Check for divergences
  const sellSignals = signals.filter(s => s.signal === 'sell').length;
  const totalSignals = signals.length;
  
  if (sellSignals / totalSignals > 0.5) {
    riskFactors.push('Majority of holdings showing sell signals');
  }

  // Check for overbought conditions
  const overboughtCount = technicalData.filter(data => 
    data.indicators?.rsi > 70
  ).length;
  
  if (overboughtCount > 0) {
    riskFactors.push(`${overboughtCount} holdings in overbought territory`);
  }

  // Check for support breaks
  const nearSupportCount = signals.filter(s => 
    s.support_resistance.current_position === 'near_support'
  ).length;
  
  if (nearSupportCount > 0) {
    riskFactors.push(`${nearSupportCount} holdings testing support levels`);
  }

  // Check for trend weakness
  const sidewaysTrends = signals.filter(s => s.trend === 'sideways').length;
  if (sidewaysTrends / totalSignals > 0.7) {
    riskFactors.push('Lack of clear trend direction across portfolio');
  }

  return riskFactors.length > 0 ? riskFactors : ['No significant technical risk factors identified'];
}

function generateTechnicalSummary(
  signals: TechnicalSignal[], 
  overallTrend: string, 
  symbols: string[]
): string {
  const buySignals = signals.filter(s => s.signal === 'buy').length;
  const sellSignals = signals.filter(s => s.signal === 'sell').length;
  const holdSignals = signals.filter(s => s.signal === 'hold').length;

  let summary = `Technical analysis of ${symbols.length} holdings shows ${overallTrend} bias. `;
  summary += `Signal distribution: ${buySignals} buy, ${sellSignals} sell, ${holdSignals} hold. `;

  switch (overallTrend) {
    case 'bullish':
      summary += 'Technical indicators support continued upward momentum with favorable risk/reward positioning.';
      break;
    case 'bearish':
      summary += 'Technical indicators suggest defensive positioning with potential for further weakness.';
      break;
    default:
      summary += 'Mixed technical signals suggest selective approach and close monitoring of key levels.';
  }

  return summary;
}