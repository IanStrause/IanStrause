"""
Recommendation Engine (Phase 5)
Matches strategies to stock scores, personalizes based on portfolio, and generates ranked recommendations.
"""

import logging
from typing import Dict, List
from datetime import datetime

logger = logging.getLogger(__name__)


class RecommendationEngine:
    """Generate personalized options trading recommendations."""

    def __init__(self, config, stock_screener, options_analyzer, capital_calculator, robinhood_client):
        """
        Initialize recommendation engine.

        Args:
            config: Configuration object
            stock_screener: StockScreener instance
            options_analyzer: OptionsAnalyzer instance
            capital_calculator: CapitalCalculator instance
            robinhood_client: RobinhoodClient instance
        """
        self.config = config
        self.stock_screener = stock_screener
        self.options_analyzer = options_analyzer
        self.capital_calculator = capital_calculator
        self.robinhood_client = robinhood_client

    def determine_strategy(self, stock_analysis: Dict[str, any], portfolio_context: Dict[str, any]) -> List[str]:
        """
        Determine suitable strategies for a stock based on analysis and portfolio.

        Args:
            stock_analysis: Stock analysis results
            portfolio_context: Portfolio context (owned stocks, sectors, etc.)

        Returns:
            List of suitable strategies
        """
        strategies = []
        ticker = stock_analysis['ticker']
        scores = stock_analysis['scores']
        sentiment = stock_analysis.get('sentiment', {})

        # Check if we own this stock
        owned_stocks = portfolio_context.get('owned_tickers', [])
        owns_stock = ticker in owned_stocks

        # Get IV percentile (would be calculated from options data)
        # For now, use a placeholder
        iv_percentile = 50  # This would come from options analysis

        # Strategy 1: Cash-Secured Put
        # Best for: High fundamental score, bullish sentiment, high IV
        if scores['fundamental'] > 60 and scores['overall'] > 60:
            if sentiment.get('overall_sentiment') in ['bullish', 'neutral']:
                strategies.append('cash_secured_put')

        # Strategy 2: Covered Call
        # Best for: Own stock, neutral/bullish, high IV
        if owns_stock:
            if scores['technical'] > 50:
                strategies.append('covered_call')

        # Strategy 3: LEAPS consideration
        # Best for: Very bullish, undervalued
        if scores['fundamental'] > 70 and scores['overall'] > 75:
            if sentiment.get('overall_sentiment') == 'bullish':
                strategies.append('leaps')

        return strategies

    def generate_ai_reasoning(self, stock_analysis: Dict[str, any], opportunity: Dict[str, any],
                             strategy: str) -> str:
        """
        Generate AI reasoning for why this trade is recommended.

        Args:
            stock_analysis: Stock analysis results
            opportunity: Option opportunity
            strategy: Trading strategy

        Returns:
            Reasoning text
        """
        ticker = stock_analysis['ticker']
        scores = stock_analysis['scores']
        fundamentals = stock_analysis.get('fundamentals', {})
        technicals = stock_analysis.get('technicals', {})
        sentiment = stock_analysis.get('sentiment', {})

        reasoning = f"**{ticker} - {strategy.upper().replace('_', ' ')}**\n\n"

        # Overall assessment
        reasoning += f"Overall Score: {scores['overall']}/100 "
        reasoning += f"(Fundamental: {scores['fundamental']}, Technical: {scores['technical']}, Sentiment: {scores['sentiment']})\n\n"

        # Fundamental reasoning
        reasoning += "**Fundamental Analysis:**\n"
        pe = fundamentals.get('pe_ratio', 0)
        roe = fundamentals.get('roe', 0)
        profit_margin = fundamentals.get('profit_margin', 0)

        if pe > 0:
            reasoning += f"- P/E Ratio of {pe:.2f} suggests "
            if pe < 15:
                reasoning += "attractive valuation\n"
            elif pe < 25:
                reasoning += "reasonable valuation\n"
            else:
                reasoning += "growth premium\n"

        if roe > 0:
            reasoning += f"- ROE of {roe*100:.1f}% indicates "
            if roe > 0.15:
                reasoning += "strong profitability\n"
            else:
                reasoning += "moderate profitability\n"

        if profit_margin > 0:
            reasoning += f"- Profit margin of {profit_margin*100:.1f}% shows "
            if profit_margin > 0.20:
                reasoning += "excellent efficiency\n"
            else:
                reasoning += "solid operations\n"

        # Technical reasoning
        reasoning += "\n**Technical Analysis:**\n"
        trend = technicals.get('trend', {})
        rsi = technicals.get('rsi', 50)

        reasoning += f"- Trend: {trend.get('trend', 'unknown').replace('_', ' ').title()}\n"
        reasoning += f"- RSI: {rsi:.1f} - "
        if rsi < 30:
            reasoning += "Oversold, potential bounce\n"
        elif rsi > 70:
            reasoning += "Overbought, potential pullback\n"
        else:
            reasoning += "Neutral zone\n"

        if trend.get('above_sma_200'):
            reasoning += "- Trading above 200-day MA (long-term uptrend)\n"

        # Sentiment reasoning
        reasoning += "\n**Sentiment Analysis:**\n"
        overall_sentiment = sentiment.get('overall_sentiment', 'neutral')
        sentiment_score = sentiment.get('sentiment_score', 0)

        reasoning += f"- Market sentiment: {overall_sentiment.upper()}\n"
        reasoning += f"- Sentiment score: {sentiment_score:.2f}\n"
        reasoning += f"- Based on {sentiment.get('total_articles', 0)} recent articles\n"

        # Strategy-specific reasoning
        reasoning += f"\n**Why {strategy.upper().replace('_', ' ')}:**\n"

        if strategy == 'cash_secured_put':
            reasoning += f"- Strong fundamentals make this a quality stock to own\n"
            reasoning += f"- Selling put at ${opportunity.get('strike', 0):.2f} provides {opportunity.get('premium_pct', 0):.2f}% premium\n"
            reasoning += f"- {opportunity.get('probability_of_profit', 0):.1f}% probability of profit\n"
            reasoning += f"- If assigned, effective cost basis of ${opportunity.get('strike', 0) - opportunity.get('premium', 0):.2f}\n"

        elif strategy == 'covered_call':
            reasoning += f"- Already own the stock, can generate income\n"
            reasoning += f"- Selling call at ${opportunity.get('strike', 0):.2f} provides {opportunity.get('premium_pct', 0):.2f}% premium\n"
            reasoning += f"- {opportunity.get('probability_of_profit', 0):.1f}% probability of keeping shares\n"
            reasoning += f"- Reduces cost basis while allowing upside to ${opportunity.get('strike', 0):.2f}\n"

        elif strategy == 'leaps':
            reasoning += f"- Exceptional long-term outlook justifies multi-year position\n"
            reasoning += f"- High conviction opportunity for patient investors\n"

        return reasoning

    def generate_risk_warnings(self, stock_analysis: Dict[str, any], opportunity: Dict[str, any]) -> List[str]:
        """
        Generate risk warnings for a trade.

        Args:
            stock_analysis: Stock analysis results
            opportunity: Option opportunity

        Returns:
            List of risk warnings
        """
        warnings = []
        scores = stock_analysis['scores']
        fundamentals = stock_analysis.get('fundamentals', {})
        technicals = stock_analysis.get('technicals', {})

        # Score-based warnings
        if scores['fundamental'] < 50:
            warnings.append("⚠️ Below-average fundamental score - company may have financial weaknesses")

        if scores['technical'] < 40:
            warnings.append("⚠️ Weak technical setup - stock may be in downtrend")

        if scores['sentiment'] < 40:
            warnings.append("⚠️ Negative market sentiment - news flow is bearish")

        # Fundamental warnings
        debt_to_equity = fundamentals.get('debt_to_equity', 0)
        if debt_to_equity > 2.0:
            warnings.append(f"⚠️ High debt-to-equity ratio ({debt_to_equity:.2f}) - financial risk")

        beta = fundamentals.get('beta', 1.0)
        if beta > 1.5:
            warnings.append(f"⚠️ High beta ({beta:.2f}) - stock is volatile")

        # Technical warnings
        rsi = technicals.get('rsi', 50)
        if rsi > 75:
            warnings.append("⚠️ RSI is overbought - potential for pullback")

        trend = technicals.get('trend', {})
        if trend.get('trend') in ['downtrend', 'strong_downtrend']:
            warnings.append("⚠️ Stock is in a downtrend")

        # Options-specific warnings
        dte = opportunity.get('dte', 30)
        if dte < 14:
            warnings.append("⚠️ Short time to expiration - higher gamma risk")

        iv_percentile = opportunity.get('iv_percentile', 50)
        if iv_percentile < 30:
            warnings.append("⚠️ Low IV percentile - premiums may be suboptimal")

        pop = opportunity.get('probability_of_profit', 50)
        if pop < 60:
            warnings.append(f"⚠️ Lower probability of profit ({pop:.1f}%)")

        return warnings

    def check_portfolio_constraints(self, ticker: str, capital_required: float,
                                   portfolio_summary: Dict[str, any]) -> Dict[str, any]:
        """
        Check if trade meets portfolio constraints.

        Args:
            ticker: Stock ticker
            capital_required: Capital required for trade
            portfolio_summary: Portfolio summary

        Returns:
            Dictionary with constraint check results
        """
        buying_power = portfolio_summary.get('account', {}).get('buying_power', 0)
        stock_positions = portfolio_summary.get('stock_positions', [])

        # Check available capital
        reserve_pct = self.config.get('capital_management.reserve_cash_pct', 0.10)
        usable_capital = buying_power * (1 - reserve_pct)

        capital_check = capital_required <= usable_capital

        # Check single position limit
        max_single_position = self.config.get('capital_management.max_single_position', 0.15)
        total_portfolio_value = sum(p['market_value'] for p in stock_positions) + buying_power
        position_pct = (capital_required / total_portfolio_value) if total_portfolio_value > 0 else 0
        position_check = position_pct <= max_single_position

        # Check if already overexposed to this ticker
        existing_exposure = 0
        for position in stock_positions:
            if position['ticker'] == ticker:
                existing_exposure = position['market_value']

        total_exposure = existing_exposure + capital_required
        exposure_pct = (total_exposure / total_portfolio_value) if total_portfolio_value > 0 else 0
        exposure_check = exposure_pct <= max_single_position

        return {
            'capital_available': capital_check,
            'position_size_ok': position_check,
            'exposure_ok': exposure_check,
            'all_constraints_met': capital_check and position_check and exposure_check,
            'buying_power': buying_power,
            'usable_capital': usable_capital,
            'capital_required': capital_required,
            'exposure_pct': exposure_pct * 100
        }

    def generate_recommendations(self, top_n: int = 5) -> List[Dict[str, any]]:
        """
        Generate top N recommendations.

        Args:
            top_n: Number of recommendations to generate

        Returns:
            List of recommendations
        """
        try:
            logger.info("Generating recommendations...")

            # Get portfolio summary
            portfolio_summary = self.robinhood_client.get_portfolio_summary()
            buying_power = portfolio_summary.get('account', {}).get('buying_power', 10000)

            # Get owned stocks
            stock_positions = portfolio_summary.get('stock_positions', [])
            owned_tickers = [p['ticker'] for p in stock_positions]

            # Get covered call opportunities
            cc_opportunities = portfolio_summary.get('covered_call_opportunities', [])

            portfolio_context = {
                'owned_tickers': owned_tickers,
                'buying_power': buying_power,
                'cc_opportunities': cc_opportunities
            }

            # Get top stocks
            logger.info("Screening stocks...")
            top_stocks = self.stock_screener.get_top_stocks(n=20)

            # Generate recommendations
            recommendations = []

            for stock_analysis in top_stocks:
                ticker = stock_analysis['ticker']
                current_price = stock_analysis['current_price']

                # Determine suitable strategies
                strategies = self.determine_strategy(stock_analysis, portfolio_context)

                for strategy in strategies:
                    if strategy == 'cash_secured_put':
                        # Find optimal put options
                        opportunities = self.options_analyzer.find_optimal_strikes(
                            ticker, current_price, option_type='put'
                        )

                        for opp in opportunities[:2]:  # Top 2 puts
                            # Add current price to opportunity
                            opp['current_price'] = current_price

                            # Calculate capital requirements
                            capital_report = self.capital_calculator.generate_capital_report(
                                opp, buying_power
                            )

                            # Check constraints
                            capital_needed = capital_report.get('scaling_options', [{}])[0].get('capital_required', 0)
                            constraints = self.check_portfolio_constraints(
                                ticker, capital_needed, portfolio_summary
                            )

                            if constraints['all_constraints_met']:
                                # Score the opportunity
                                option_score = self.options_analyzer.score_option_attractiveness(opp)

                                # Generate AI reasoning
                                reasoning = self.generate_ai_reasoning(stock_analysis, opp, strategy)

                                # Generate risk warnings
                                warnings = self.generate_risk_warnings(stock_analysis, opp)

                                recommendation = {
                                    'ticker': ticker,
                                    'strategy': strategy,
                                    'stock_analysis': stock_analysis,
                                    'option_opportunity': opp,
                                    'capital_report': capital_report,
                                    'constraints_check': constraints,
                                    'option_score': option_score,
                                    'combined_score': (stock_analysis['scores']['overall'] + option_score) / 2,
                                    'reasoning': reasoning,
                                    'risk_warnings': warnings,
                                    'generated_at': datetime.now().isoformat()
                                }

                                recommendations.append(recommendation)

                    elif strategy == 'covered_call' and ticker in owned_tickers:
                        # Find optimal call options
                        opportunities = self.options_analyzer.find_optimal_strikes(
                            ticker, current_price, option_type='call'
                        )

                        for opp in opportunities[:2]:  # Top 2 calls
                            opp['current_price'] = current_price

                            # For covered calls, we already own the stock
                            capital_report = self.capital_calculator.generate_capital_report(
                                opp, buying_power
                            )

                            # Score the opportunity
                            option_score = self.options_analyzer.score_option_attractiveness(opp)

                            # Generate AI reasoning
                            reasoning = self.generate_ai_reasoning(stock_analysis, opp, strategy)

                            # Generate risk warnings
                            warnings = self.generate_risk_warnings(stock_analysis, opp)

                            recommendation = {
                                'ticker': ticker,
                                'strategy': strategy,
                                'stock_analysis': stock_analysis,
                                'option_opportunity': opp,
                                'capital_report': capital_report,
                                'option_score': option_score,
                                'combined_score': (stock_analysis['scores']['overall'] + option_score) / 2,
                                'reasoning': reasoning,
                                'risk_warnings': warnings,
                                'generated_at': datetime.now().isoformat()
                            }

                            recommendations.append(recommendation)

            # Sort by combined score
            recommendations.sort(key=lambda x: x['combined_score'], reverse=True)

            logger.info(f"Generated {len(recommendations)} total recommendations")

            return recommendations[:top_n]

        except Exception as e:
            logger.error(f"Error generating recommendations: {e}")
            return []
