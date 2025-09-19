import { getStockPrice, getStockInfo } from '@/lib/services/finnhub-service';
import { Portfolio } from './portfolio-agent';

export interface RiskMetric {
  symbol: string;
  volatility: number;
  beta?: number;
  concentration_risk: number;
  sector_risk: string;
  liquidity_risk: 'low' | 'medium' | 'high';
  individual_risk_score: number;
}

export interface RiskAssessment {
  overall_risk_level: 'low' | 'medium' | 'high';
  risk_score: number; // 0-1 scale
  diversification_analysis: string;
  concentration_risks: string[];
  volatility_assessment: string;
  sector_concentration: string;
  key_risks: string[];
  recommendations: string[];
  risk_metrics: RiskMetric[];
  timestamp: string;
}

export async function riskAssessmentAgent(portfolio: Portfolio): Promise<RiskAssessment> {
  console.log('⚠️ Risk Assessment Agent: Starting analysis');
  
  try {
    const symbols = portfolio.holdings.map(h => h.symbol);
    console.log(`⚠️ Assessing risk for: ${symbols.join(', ')}`);

    // Gather risk data for all symbols
    const riskData = await Promise.allSettled(
      portfolio.holdings.map(async (holding) => {
        const [priceData, stockInfo] = await Promise.all([
          getStockPrice(holding.symbol),
          getStockInfo(holding.symbol)
        ]);
        
        return { holding, priceData, stockInfo };
      })
    );

    // Extract successful results
    const validData = riskData
      .filter((result): result is PromiseFulfilledResult<any> => result.status === 'fulfilled')
      .map(result => result.value)
      .filter(data => data.priceData !== null);

    if (validData.length === 0) {
      throw new Error('No risk data available for analysis');
    }

    // Calculate total portfolio value
    const totalValue = validData.reduce((sum, data) => {
      return sum + (data.priceData.price * data.holding.quantity);
    }, 0);

    // Calculate individual risk metrics
    const riskMetrics = validData.map(data => 
      calculateRiskMetrics(data, totalValue)
    );

    // Calculate overall risk score
    const overallRiskScore = calculateOverallRiskScore(riskMetrics, validData);
    
    // Determine risk level
    const riskLevel = determineRiskLevel(overallRiskScore);
    
    // Analyze diversification
    const diversificationAnalysis = analyzeDiversification(validData, totalValue);
    
    // Identify concentration risks
    const concentrationRisks = identifyConcentrationRisks(validData, totalValue);
    
    // Assess volatility
    const volatilityAssessment = assessPortfolioVolatility(riskMetrics);
    
    // Analyze sector concentration
    const sectorConcentration = analyzeSectorConcentration(validData);
    
    // Identify key risks
    const keyRisks = identifyKeyRisks(riskMetrics, concentrationRisks);
    
    // Generate recommendations
    const recommendations = generateRiskRecommendations(riskLevel, keyRisks, concentrationRisks);

    const assessment: RiskAssessment = {
      overall_risk_level: riskLevel,
      risk_score: overallRiskScore,
      diversification_analysis: diversificationAnalysis,
      concentration_risks: concentrationRisks,
      volatility_assessment: volatilityAssessment,
      sector_concentration: sectorConcentration,
      key_risks: keyRisks,
      recommendations: recommendations,
      risk_metrics: riskMetrics,
      timestamp: new Date().toISOString()
    };

    console.log(`⚠️ Overall risk level: ${riskLevel}`);
    console.log(`📊 Risk score: ${(overallRiskScore * 100).toFixed(1)}%`);

    return assessment;

  } catch (error) {
    console.error('❌ Risk Assessment Agent error:', error);
    
    return {
      overall_risk_level: 'medium',
      risk_score: 0.5,
      diversification_analysis: 'Risk assessment temporarily unavailable. The system is working to gather current market data for risk analysis.',
      concentration_risks: ['Risk analysis requires current market data'],
      volatility_assessment: 'Volatility assessment pending data collection.',
      sector_concentration: 'Sector concentration analysis requires current market data.',
      key_risks: ['Please try again for detailed risk assessment'],
      recommendations: ['Monitor portfolio composition and market conditions'],
      risk_metrics: [],
      timestamp: new Date().toISOString()
    };
  }
}

function calculateRiskMetrics(data: any, totalPortfolioValue: number): RiskMetric {
  const { holding, priceData, stockInfo } = data;
  const holdingValue = priceData.price * holding.quantity;
  const concentration = holdingValue / totalPortfolioValue;

  // Calculate volatility (simplified - based on price change)
  const volatility = Math.abs(priceData.changePercent || 0);
  
  // Estimate beta (simplified)
  const beta = estimateBeta(holding.symbol, volatility);
  
  // Assess concentration risk
  const concentrationRisk = concentration > 0.2 ? 1 : concentration > 0.1 ? 0.6 : 0.3;
  
  // Determine sector risk
  const sectorRisk = assessSectorRisk(stockInfo?.sector);
  
  // Assess liquidity risk
  const liquidityRisk = assessLiquidityRisk(holding.symbol, priceData.volume);
  
  // Calculate individual risk score
  const individualRiskScore = calculateIndividualRiskScore(
    volatility, beta, concentrationRisk, sectorRisk, liquidityRisk
  );

  return {
    symbol: holding.symbol,
    volatility: volatility,
    beta: beta,
    concentration_risk: concentration,
    sector_risk: sectorRisk,
    liquidity_risk: liquidityRisk,
    individual_risk_score: individualRiskScore
  };
}

function estimateBeta(symbol: string, volatility: number): number {
  // Simplified beta estimation based on symbol and volatility
  const highBetaStocks = ['TSLA', 'NVDA', 'AMD', 'ARKK', 'PLTR'];
  const lowBetaStocks = ['JNJ', 'PG', 'KO', 'WMT', 'VZ'];
  
  if (highBetaStocks.includes(symbol)) {
    return Math.max(1.2, 1 + (volatility / 10));
  } else if (lowBetaStocks.includes(symbol)) {
    return Math.min(0.8, 1 - (volatility / 20));
  } else {
    return 1 + (volatility / 15); // Market average with volatility adjustment
  }
}

function assessSectorRisk(sector?: string): string {
  if (!sector) return 'Unknown sector risk';

  const highRiskSectors = ['Technology', 'Biotechnology', 'Energy', 'Cryptocurrency'];
  const mediumRiskSectors = ['Healthcare', 'Consumer Discretionary', 'Financial Services'];
  const lowRiskSectors = ['Utilities', 'Consumer Staples', 'Real Estate'];

  if (highRiskSectors.includes(sector)) return 'High';
  if (mediumRiskSectors.includes(sector)) return 'Medium';
  if (lowRiskSectors.includes(sector)) return 'Low';
  
  return 'Medium'; // Default
}

function assessLiquidityRisk(symbol: string, volume?: number): 'low' | 'medium' | 'high' {
  // Large cap stocks generally have low liquidity risk
  const largeCaps = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'META', 'NVDA'];
  
  if (largeCaps.includes(symbol)) {
    return 'low';
  }
  
  // If volume data is available, use it
  if (volume !== undefined) {
    if (volume > 1000000) return 'low';
    if (volume > 100000) return 'medium';
    return 'high';
  }
  
  return 'medium'; // Default assumption
}

function calculateIndividualRiskScore(
  volatility: number, 
  beta: number, 
  concentrationRisk: number, 
  sectorRisk: string,
  liquidityRisk: 'low' | 'medium' | 'high'
): number {
  let score = 0;
  
  // Volatility component (0-40 points)
  score += Math.min(40, volatility * 4);
  
  // Beta component (0-20 points)
  score += Math.max(0, (beta - 1) * 20);
  
  // Concentration component (0-30 points)
  score += concentrationRisk * 30;
  
  // Sector component (0-15 points)
  switch (sectorRisk) {
    case 'High': score += 15; break;
    case 'Medium': score += 7.5; break;
    case 'Low': score += 2.5; break;
  }
  
  // Liquidity component (0-10 points)
  switch (liquidityRisk) {
    case 'high': score += 10; break;
    case 'medium': score += 5; break;
    case 'low': score += 1; break;
  }
  
  return Math.min(100, score) / 100; // Convert to 0-1 scale
}

function calculateOverallRiskScore(riskMetrics: RiskMetric[], portfolioData: any[]): number {
  if (riskMetrics.length === 0) return 0.5;

  // Calculate weighted average risk score based on position sizes
  const totalValue = portfolioData.reduce((sum, data) => {
    return sum + (data.priceData.price * data.holding.quantity);
  }, 0);

  const weightedRisk = riskMetrics.reduce((sum, metric, index) => {
    const holding = portfolioData[index]?.holding;
    const value = portfolioData[index]?.priceData.price * holding.quantity;
    const weight = value / totalValue;
    return sum + (metric.individual_risk_score * weight);
  }, 0);

  return Math.min(1, weightedRisk);
}

function determineRiskLevel(riskScore: number): 'low' | 'medium' | 'high' {
  if (riskScore > 0.7) return 'high';
  if (riskScore > 0.4) return 'medium';
  return 'low';
}

function analyzeDiversification(portfolioData: any[], totalValue: number): string {
  const holdings = portfolioData.length;
  
  if (holdings === 1) {
    return 'Portfolio lacks diversification with only one holding. Consider adding positions across different sectors and asset classes.';
  }
  
  // Calculate concentration in top positions
  const holdingValues = portfolioData.map(data => data.priceData.price * data.holding.quantity);
  holdingValues.sort((a, b) => b - a);
  
  const top3Concentration = holdingValues.slice(0, 3).reduce((sum, val) => sum + val, 0) / totalValue;
  
  let analysis = `Portfolio contains ${holdings} holdings. `;
  
  if (top3Concentration > 0.75) {
    analysis += 'High concentration in top 3 positions limits diversification benefits. ';
  } else if (top3Concentration > 0.5) {
    analysis += 'Moderate concentration in top positions. ';
  } else {
    analysis += 'Well-distributed position sizing supports diversification. ';
  }
  
  if (holdings < 5) {
    analysis += 'Consider adding more positions for improved diversification.';
  } else if (holdings > 20) {
    analysis += 'Large number of holdings may lead to over-diversification and complexity.';
  } else {
    analysis += 'Good balance between diversification and portfolio focus.';
  }
  
  return analysis;
}

function identifyConcentrationRisks(portfolioData: any[], totalValue: number): string[] {
  const risks: string[] = [];
  
  portfolioData.forEach(data => {
    const value = data.priceData.price * data.holding.quantity;
    const concentration = value / totalValue;
    
    if (concentration > 0.25) {
      risks.push(`${data.holding.symbol}: ${(concentration * 100).toFixed(1)}% of portfolio - high concentration risk`);
    } else if (concentration > 0.15) {
      risks.push(`${data.holding.symbol}: ${(concentration * 100).toFixed(1)}% of portfolio - moderate concentration`);
    }
  });
  
  return risks.length > 0 ? risks : ['No significant concentration risks identified'];
}

function assessPortfolioVolatility(riskMetrics: RiskMetric[]): string {
  const avgVolatility = riskMetrics.reduce((sum, metric) => sum + metric.volatility, 0) / riskMetrics.length;
  const highVolatilityCount = riskMetrics.filter(metric => metric.volatility > 5).length;
  
  let assessment = `Average portfolio volatility: ${avgVolatility.toFixed(1)}%. `;
  
  if (avgVolatility > 5) {
    assessment += 'High volatility portfolio requiring active risk management. ';
  } else if (avgVolatility > 2) {
    assessment += 'Moderate volatility levels within normal market ranges. ';
  } else {
    assessment += 'Low volatility portfolio with stable price movements. ';
  }
  
  if (highVolatilityCount > 0) {
    assessment += `${highVolatilityCount} holdings show elevated volatility requiring attention.`;
  }
  
  return assessment;
}

function analyzeSectorConcentration(portfolioData: any[]): string {
  const sectors = portfolioData
    .map(data => data.stockInfo?.sector)
    .filter(sector => sector && sector !== 'N/A');

  if (sectors.length === 0) {
    return 'Sector concentration analysis requires additional company data.';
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
    
    if ((count as number) === sectors.length) {
      return `High sector concentration risk: 100% allocation to ${sector}. Diversification across sectors recommended.`;
    } else if ((count as number) / sectors.length > 0.6) {
      return `Moderate sector concentration: ${percentage}% in ${sector}. Consider additional sector diversification.`;
    } else {
      return `Balanced sector allocation with ${percentage}% in ${sector} and ${Object.keys(sectorCounts).length} sectors represented.`;
    }
  }

  return 'Balanced sector diversification across multiple industries.';
}

function identifyKeyRisks(riskMetrics: RiskMetric[], concentrationRisks: string[]): string[] {
  const risks: string[] = [];
  
  // High individual risk scores
  const highRiskHoldings = riskMetrics.filter(metric => metric.individual_risk_score > 0.7);
  if (highRiskHoldings.length > 0) {
    risks.push(`${highRiskHoldings.length} holdings with elevated risk profiles`);
  }
  
  // High volatility
  const highVolatility = riskMetrics.filter(metric => metric.volatility > 5);
  if (highVolatility.length > 0) {
    risks.push(`${highVolatility.length} holdings with high volatility`);
  }
  
  // Beta concentration
  const highBeta = riskMetrics.filter(metric => (metric.beta || 1) > 1.5);
  if (highBeta.length > 0) {
    risks.push(`${highBeta.length} holdings with high market sensitivity (beta > 1.5)`);
  }
  
  // Liquidity risks
  const liquidityRisks = riskMetrics.filter(metric => metric.liquidity_risk === 'high');
  if (liquidityRisks.length > 0) {
    risks.push(`${liquidityRisks.length} holdings with potential liquidity constraints`);
  }
  
  // Add concentration risks
  if (concentrationRisks.length > 1 || !concentrationRisks[0].includes('No significant')) {
    risks.push('Portfolio concentration in specific positions');
  }
  
  return risks.length > 0 ? risks : ['No significant risk factors identified'];
}

function generateRiskRecommendations(
  riskLevel: 'low' | 'medium' | 'high',
  keyRisks: string[],
  concentrationRisks: string[]
): string[] {
  const recommendations: string[] = [];
  
  switch (riskLevel) {
    case 'high':
      recommendations.push('Consider reducing position sizes in high-risk holdings');
      recommendations.push('Implement stop-loss orders or hedging strategies');
      recommendations.push('Increase diversification across sectors and asset classes');
      break;
    case 'medium':
      recommendations.push('Monitor portfolio regularly for risk changes');
      recommendations.push('Consider rebalancing if concentrations increase');
      break;
    case 'low':
      recommendations.push('Maintain current risk management practices');
      recommendations.push('Consider modest exposure increases if desired');
      break;
  }
  
  // Specific recommendations based on risks
  if (keyRisks.some(risk => risk.includes('volatility'))) {
    recommendations.push('Consider volatility-reduction strategies for high-volatility holdings');
  }
  
  if (concentrationRisks.some(risk => risk.includes('high concentration'))) {
    recommendations.push('Reduce oversized positions to improve portfolio balance');
  }
  
  if (keyRisks.some(risk => risk.includes('liquidity'))) {
    recommendations.push('Ensure adequate liquidity for potential exit strategies');
  }
  
  return recommendations;
}