import { finnhubService } from '@/lib/services/finnhub-service';
import { transactionService } from '@/lib/services/transaction-service';
import type { EnrichedPortfolioPosition, PortfolioAnalysis } from '@/lib/supabase/database.types';

export interface PortfolioHolding {
  symbol: string;
  quantity: number;
  current_price: number;
  total_value: number;
  change_percent?: number;
  company_name?: string;
}

export interface PortfolioData {
  holdings: PortfolioHolding[];
  total_portfolio_value: number;
  total_market_cap: number;
  diversification_score: number;
  last_updated: string;
  performance_summary: string;
}

export interface Portfolio {
  holdings: Array<{
    symbol: string;
    quantity: number;
    current_price?: number;
    total_value?: number;
  }>;
}

export interface UserPortfolioAnalysis extends PortfolioAnalysis {
  user_id: string;
  recommendations: string[];
  risk_factors: string[];
}

export async function portfolioAnalysisAgent(portfolio: Portfolio): Promise<PortfolioData> {
  console.log('💼 Portfolio Analysis Agent: Starting analysis');
  
  try {
    const enrichedHoldings: PortfolioHolding[] = [];
    let totalValue = 0;
    let totalMarketCap = 0;

    // Process each holding
    for (const holding of portfolio.holdings) {
      try {
        console.log(`📊 Fetching data for ${holding.symbol}...`);
        
        // Get current stock price and info
        const [priceData, stockInfo] = await Promise.all([
          getStockPrice(holding.symbol),
          getStockInfo(holding.symbol)
        ]);

        const currentPrice = priceData?.price || holding.current_price || 0;
        const holdingValue = currentPrice * holding.quantity;
        
        const enrichedHolding: PortfolioHolding = {
          symbol: holding.symbol,
          quantity: holding.quantity,
          current_price: currentPrice,
          total_value: holdingValue,
          change_percent: priceData?.changePercent || 0,
          company_name: stockInfo?.longName || stockInfo?.shortName || holding.symbol
        };

        enrichedHoldings.push(enrichedHolding);
        totalValue += holdingValue;
        
        // Estimate market cap contribution (simplified)
        const marketCap = stockInfo?.marketCap || (currentPrice * 1000000); // Fallback estimate
        totalMarketCap += marketCap;

        console.log(`✅ ${holding.symbol}: $${currentPrice.toFixed(2)} x ${holding.quantity} = $${holdingValue.toLocaleString()}`);
        
      } catch (error) {
        console.error(`❌ Error processing ${holding.symbol}:`, error);
        
        // Add holding with fallback data
        enrichedHoldings.push({
          symbol: holding.symbol,
          quantity: holding.quantity,
          current_price: holding.current_price || 0,
          total_value: 0,
          change_percent: 0,
          company_name: holding.symbol
        });
      }
    }

    // Calculate diversification score (simple version)
    const diversificationScore = calculateDiversificationScore(enrichedHoldings);
    
    // Generate performance summary
    const performanceSummary = generatePerformanceSummary(enrichedHoldings, totalValue);

    const portfolioData: PortfolioData = {
      holdings: enrichedHoldings,
      total_portfolio_value: totalValue,
      total_market_cap: totalMarketCap,
      diversification_score: diversificationScore,
      last_updated: new Date().toISOString(),
      performance_summary: performanceSummary
    };

    console.log(`💰 Total Portfolio Value: $${totalValue.toLocaleString()}`);
    console.log(`📈 Diversification Score: ${diversificationScore.toFixed(2)}`);

    return portfolioData;

  } catch (error) {
    console.error('❌ Portfolio Analysis Agent error:', error);
    
    // Return fallback data
    return {
      holdings: portfolio.holdings.map(h => ({
        symbol: h.symbol,
        quantity: h.quantity,
        current_price: 0,
        total_value: 0,
        company_name: h.symbol
      })),
      total_portfolio_value: 0,
      total_market_cap: 0,
      diversification_score: 0,
      last_updated: new Date().toISOString(),
      performance_summary: 'Unable to fetch current portfolio data. Please try again.'
    };
  }
}

function calculateDiversificationScore(holdings: PortfolioHolding[]): number {
  if (holdings.length === 0) return 0;
  
  const totalValue = holdings.reduce((sum, h) => sum + h.total_value, 0);
  if (totalValue === 0) return 0;
  
  // Calculate concentration risk (higher concentration = lower diversification)
  const concentrations = holdings.map(h => h.total_value / totalValue);
  const herfindahlIndex = concentrations.reduce((sum, c) => sum + (c * c), 0);
  
  // Convert to diversification score (0-100)
  const diversificationScore = Math.max(0, (1 - herfindahlIndex) * 100);
  
  return diversificationScore;
}

function generatePerformanceSummary(holdings: PortfolioHolding[], totalValue: number): string {
  if (holdings.length === 0) return 'No holdings to analyze.';
  
  const gainers = holdings.filter(h => (h.change_percent || 0) > 0);
  const losers = holdings.filter(h => (h.change_percent || 0) < 0);
  
  const avgChange = holdings.reduce((sum, h) => sum + (h.change_percent || 0), 0) / holdings.length;
  
  let summary = `Portfolio contains ${holdings.length} holdings worth $${totalValue.toLocaleString()}. `;
  
  if (avgChange > 0) {
    summary += `Overall positive momentum with ${gainers.length} gainers and ${losers.length} losers. `;
  } else if (avgChange < 0) {
    summary += `Mixed performance with ${gainers.length} gainers and ${losers.length} losers. `;
  } else {
    summary += `Stable performance across holdings. `;
  }
  
  // Find top performer
  const topPerformer = holdings.reduce((best, current) => 
    (current.change_percent || 0) > (best.change_percent || 0) ? current : best
  );
  
  if (topPerformer.change_percent && topPerformer.change_percent !== 0) {
    summary += `Top performer: ${topPerformer.symbol} (${topPerformer.change_percent > 0 ? '+' : ''}${topPerformer.change_percent.toFixed(2)}%).`;
  }
  
  return summary;
}