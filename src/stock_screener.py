"""
Stock Screener & Analysis Module (Phase 1)
Screens stocks by market cap, profitability, liquidity, and scores them on fundamentals, technicals, and sentiment.
"""

import yfinance as yf
import pandas as pd
import logging
from typing import Dict, List, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
from .utils.technical_indicators import TechnicalAnalyzer
from .utils.sentiment_analyzer import SentimentAnalyzer
from .utils.config import Config

logger = logging.getLogger(__name__)


class StockScreener:
    """Screen and analyze stocks for options trading opportunities."""

    def __init__(self, config: Config):
        """
        Initialize stock screener.

        Args:
            config: Configuration object
        """
        self.config = config
        self.technical_analyzer = TechnicalAnalyzer()
        self.sentiment_analyzer = SentimentAnalyzer(config.news_api_key)

    def fetch_stock_data(self, ticker: str, period: str = "1y") -> Optional[pd.DataFrame]:
        """
        Fetch historical stock data.

        Args:
            ticker: Stock ticker symbol
            period: Data period (default 1 year)

        Returns:
            DataFrame with OHLCV data or None if error
        """
        try:
            stock = yf.Ticker(ticker)
            df = stock.history(period=period)

            if df.empty:
                logger.warning(f"No data found for {ticker}")
                return None

            return df

        except Exception as e:
            logger.error(f"Error fetching data for {ticker}: {e}")
            return None

    def get_fundamental_data(self, ticker: str) -> Dict[str, any]:
        """
        Fetch fundamental data for a stock.

        Args:
            ticker: Stock ticker symbol

        Returns:
            Dictionary with fundamental metrics
        """
        try:
            stock = yf.Ticker(ticker)
            info = stock.info

            return {
                'market_cap': info.get('marketCap', 0),
                'pe_ratio': info.get('trailingPE', 0),
                'forward_pe': info.get('forwardPE', 0),
                'peg_ratio': info.get('pegRatio', 0),
                'price_to_book': info.get('priceToBook', 0),
                'debt_to_equity': info.get('debtToEquity', 0),
                'current_ratio': info.get('currentRatio', 0),
                'roe': info.get('returnOnEquity', 0),
                'revenue_growth': info.get('revenueGrowth', 0),
                'earnings_growth': info.get('earningsGrowth', 0),
                'profit_margin': info.get('profitMargins', 0),
                'operating_margin': info.get('operatingMargins', 0),
                'dividend_yield': info.get('dividendYield', 0),
                'beta': info.get('beta', 1.0),
                'sector': info.get('sector', 'Unknown'),
                'industry': info.get('industry', 'Unknown'),
                'avg_volume': info.get('averageVolume', 0),
                'current_price': info.get('currentPrice', 0)
            }

        except Exception as e:
            logger.error(f"Error fetching fundamentals for {ticker}: {e}")
            return {}

    def calculate_fundamental_score(self, fundamentals: Dict[str, any]) -> float:
        """
        Calculate fundamental score (0-100).

        Args:
            fundamentals: Dictionary of fundamental metrics

        Returns:
            Score from 0 to 100
        """
        try:
            score = 0
            max_score = 0

            # Profitability (30 points)
            roe = fundamentals.get('roe', 0)
            profit_margin = fundamentals.get('profit_margin', 0)

            if roe > 0.15:
                score += 15
            elif roe > 0.10:
                score += 10
            elif roe > 0:
                score += 5
            max_score += 15

            if profit_margin > 0.20:
                score += 15
            elif profit_margin > 0.10:
                score += 10
            elif profit_margin > 0:
                score += 5
            max_score += 15

            # Valuation (25 points)
            pe = fundamentals.get('pe_ratio', 0)
            peg = fundamentals.get('peg_ratio', 0)

            if 0 < pe < 15:
                score += 15
            elif 15 <= pe < 25:
                score += 10
            elif pe > 0:
                score += 5
            max_score += 15

            if 0 < peg < 1:
                score += 10
            elif 1 <= peg < 2:
                score += 7
            elif peg > 0:
                score += 3
            max_score += 10

            # Financial Health (25 points)
            debt_to_equity = fundamentals.get('debt_to_equity', 0)
            current_ratio = fundamentals.get('current_ratio', 0)

            if debt_to_equity < 0.5:
                score += 13
            elif debt_to_equity < 1.0:
                score += 9
            elif debt_to_equity < 2.0:
                score += 5
            max_score += 13

            if current_ratio > 2.0:
                score += 12
            elif current_ratio > 1.5:
                score += 9
            elif current_ratio > 1.0:
                score += 5
            max_score += 12

            # Growth (20 points)
            revenue_growth = fundamentals.get('revenue_growth', 0)
            earnings_growth = fundamentals.get('earnings_growth', 0)

            if revenue_growth > 0.15:
                score += 10
            elif revenue_growth > 0.05:
                score += 7
            elif revenue_growth > 0:
                score += 3
            max_score += 10

            if earnings_growth > 0.15:
                score += 10
            elif earnings_growth > 0.05:
                score += 7
            elif earnings_growth > 0:
                score += 3
            max_score += 10

            # Normalize to 0-100
            final_score = (score / max_score) * 100 if max_score > 0 else 50

            return float(final_score)

        except Exception as e:
            logger.error(f"Error calculating fundamental score: {e}")
            return 50.0

    def screen_stock(self, ticker: str) -> Optional[Dict[str, any]]:
        """
        Screen and analyze a single stock.

        Args:
            ticker: Stock ticker symbol

        Returns:
            Dictionary with complete stock analysis or None if stock doesn't meet criteria
        """
        try:
            logger.info(f"Screening {ticker}...")

            # Fetch fundamental data
            fundamentals = self.get_fundamental_data(ticker)

            if not fundamentals:
                logger.warning(f"Could not fetch fundamentals for {ticker}")
                return None

            # Apply screening criteria
            min_market_cap = self.config.get('screening_criteria.min_market_cap', 10_000_000_000)
            min_avg_volume = self.config.get('screening_criteria.min_avg_volume', 1_000_000)

            if fundamentals.get('market_cap', 0) < min_market_cap:
                logger.debug(f"{ticker} failed market cap filter")
                return None

            if fundamentals.get('avg_volume', 0) < min_avg_volume:
                logger.debug(f"{ticker} failed volume filter")
                return None

            # Fetch historical data
            df = self.fetch_stock_data(ticker)
            if df is None or len(df) < 200:
                logger.warning(f"Insufficient data for {ticker}")
                return None

            # Calculate scores
            fundamental_score = self.calculate_fundamental_score(fundamentals)
            technical_score = self.technical_analyzer.calculate_technical_score(df)
            sentiment_score = self.sentiment_analyzer.calculate_sentiment_score(ticker)

            # Calculate weighted overall score
            weights = self.config.get('scoring_weights', {})
            overall_score = (
                fundamental_score * weights.get('fundamental', 0.35) +
                technical_score * weights.get('technical', 0.30) +
                sentiment_score * weights.get('sentiment', 0.20)
            ) / (weights.get('fundamental', 0.35) + weights.get('technical', 0.30) + weights.get('sentiment', 0.20))

            # Get additional technical indicators
            rsi = self.technical_analyzer.calculate_rsi(df['Close'])
            macd = self.technical_analyzer.calculate_macd(df['Close'])
            ma = self.technical_analyzer.calculate_moving_averages(df['Close'])
            support, resistance = self.technical_analyzer.find_support_resistance(df['Close'])
            trend = self.technical_analyzer.analyze_trend(df['Close'])

            result = {
                'ticker': ticker,
                'current_price': fundamentals.get('current_price', 0),
                'sector': fundamentals.get('sector', 'Unknown'),
                'industry': fundamentals.get('industry', 'Unknown'),
                'market_cap': fundamentals.get('market_cap', 0),
                'scores': {
                    'overall': round(overall_score, 2),
                    'fundamental': round(fundamental_score, 2),
                    'technical': round(technical_score, 2),
                    'sentiment': round(sentiment_score, 2)
                },
                'fundamentals': fundamentals,
                'technicals': {
                    'rsi': round(rsi, 2),
                    'macd': macd,
                    'moving_averages': ma,
                    'support': round(support, 2),
                    'resistance': round(resistance, 2),
                    'trend': trend
                },
                'sentiment': self.sentiment_analyzer.analyze_stock_sentiment(ticker)
            }

            logger.info(f"{ticker}: Overall Score = {overall_score:.2f}")
            return result

        except Exception as e:
            logger.error(f"Error screening {ticker}: {e}")
            return None

    def screen_multiple_stocks(self, tickers: List[str], max_workers: int = 5) -> List[Dict[str, any]]:
        """
        Screen multiple stocks concurrently.

        Args:
            tickers: List of stock ticker symbols
            max_workers: Maximum number of concurrent workers

        Returns:
            List of stock analysis results
        """
        results = []

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_ticker = {executor.submit(self.screen_stock, ticker): ticker for ticker in tickers}

            for future in as_completed(future_to_ticker):
                ticker = future_to_ticker[future]
                try:
                    result = future.result()
                    if result:
                        results.append(result)
                except Exception as e:
                    logger.error(f"Error processing {ticker}: {e}")

        # Sort by overall score
        results.sort(key=lambda x: x['scores']['overall'], reverse=True)

        return results

    def get_top_stocks(self, n: int = 20) -> List[Dict[str, any]]:
        """
        Get top N stocks from the stock universe.

        Args:
            n: Number of top stocks to return

        Returns:
            List of top-scoring stocks
        """
        tickers = self.config.load_stock_universe()
        logger.info(f"Screening {len(tickers)} stocks from universe...")

        all_results = self.screen_multiple_stocks(tickers)

        logger.info(f"Successfully screened {len(all_results)} stocks")

        return all_results[:n]
