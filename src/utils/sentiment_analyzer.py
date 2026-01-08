"""
Sentiment analysis module using FinBERT and news headlines.
"""

import logging
import requests
from typing import Dict, List, Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class SentimentAnalyzer:
    """Analyze sentiment from news headlines using FinBERT."""

    def __init__(self, news_api_key: Optional[str] = None):
        """
        Initialize sentiment analyzer.

        Args:
            news_api_key: API key for NewsAPI (optional)
        """
        self.news_api_key = news_api_key
        self.model = None
        self.tokenizer = None
        self._load_model()

    def _load_model(self):
        """Load FinBERT model for sentiment analysis."""
        try:
            from transformers import AutoTokenizer, AutoModelForSequenceClassification
            import torch

            model_name = "ProsusAI/finbert"
            self.tokenizer = AutoTokenizer.from_pretrained(model_name)
            self.model = AutoModelForSequenceClassification.from_pretrained(model_name)
            self.model.eval()

            logger.info("FinBERT model loaded successfully")
        except ImportError:
            logger.warning("Transformers library not installed. Sentiment analysis will be limited.")
        except Exception as e:
            logger.error(f"Error loading FinBERT model: {e}")

    def fetch_news_headlines(self, ticker: str, days: int = 7) -> List[str]:
        """
        Fetch recent news headlines for a stock.

        Args:
            ticker: Stock ticker symbol
            days: Number of days to look back

        Returns:
            List of news headlines
        """
        headlines = []

        try:
            if self.news_api_key:
                # Use NewsAPI
                end_date = datetime.now()
                start_date = end_date - timedelta(days=days)

                url = 'https://newsapi.org/v2/everything'
                params = {
                    'q': ticker,
                    'from': start_date.strftime('%Y-%m-%d'),
                    'to': end_date.strftime('%Y-%m-%d'),
                    'language': 'en',
                    'sortBy': 'relevancy',
                    'apiKey': self.news_api_key,
                    'pageSize': 20
                }

                response = requests.get(url, params=params, timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    articles = data.get('articles', [])
                    headlines = [article['title'] for article in articles if article.get('title')]
                    logger.info(f"Fetched {len(headlines)} headlines for {ticker}")
            else:
                # Fallback: Try to get headlines from yfinance news
                import yfinance as yf
                stock = yf.Ticker(ticker)
                news = stock.news

                if news:
                    headlines = [item.get('title', '') for item in news[:20]]
                    logger.info(f"Fetched {len(headlines)} headlines for {ticker} from yfinance")

        except Exception as e:
            logger.error(f"Error fetching news for {ticker}: {e}")

        return headlines

    def analyze_sentiment(self, text: str) -> Dict[str, float]:
        """
        Analyze sentiment of a single text using FinBERT.

        Args:
            text: Text to analyze

        Returns:
            Dictionary with sentiment scores (positive, negative, neutral)
        """
        if not self.model or not self.tokenizer:
            # Return neutral sentiment if model not loaded
            return {'positive': 0.33, 'negative': 0.33, 'neutral': 0.34}

        try:
            import torch

            inputs = self.tokenizer(text, return_tensors="pt", truncation=True, max_length=512, padding=True)

            with torch.no_grad():
                outputs = self.model(**inputs)
                predictions = torch.nn.functional.softmax(outputs.logits, dim=-1)

            # FinBERT outputs: [positive, negative, neutral]
            scores = predictions[0].tolist()

            return {
                'positive': scores[0],
                'negative': scores[1],
                'neutral': scores[2]
            }
        except Exception as e:
            logger.error(f"Error analyzing sentiment: {e}")
            return {'positive': 0.33, 'negative': 0.33, 'neutral': 0.34}

    def analyze_stock_sentiment(self, ticker: str, days: int = 7) -> Dict[str, any]:
        """
        Analyze overall sentiment for a stock based on recent news.

        Args:
            ticker: Stock ticker symbol
            days: Number of days to look back

        Returns:
            Dictionary with sentiment analysis results
        """
        headlines = self.fetch_news_headlines(ticker, days)

        if not headlines:
            logger.warning(f"No headlines found for {ticker}")
            return {
                'overall_sentiment': 'neutral',
                'sentiment_score': 0.0,
                'positive_count': 0,
                'negative_count': 0,
                'neutral_count': 0,
                'total_articles': 0,
                'confidence': 0.0
            }

        sentiment_scores = []
        positive_count = 0
        negative_count = 0
        neutral_count = 0

        for headline in headlines:
            sentiment = self.analyze_sentiment(headline)
            sentiment_scores.append(sentiment)

            # Classify based on highest score
            max_label = max(sentiment, key=sentiment.get)
            if max_label == 'positive':
                positive_count += 1
            elif max_label == 'negative':
                negative_count += 1
            else:
                neutral_count += 1

        # Calculate overall sentiment score (-1 to 1)
        total_positive = sum(s['positive'] for s in sentiment_scores)
        total_negative = sum(s['negative'] for s in sentiment_scores)
        total_neutral = sum(s['neutral'] for s in sentiment_scores)

        total = len(sentiment_scores)
        avg_positive = total_positive / total
        avg_negative = total_negative / total
        avg_neutral = total_neutral / total

        # Overall score: positive - negative (range: -1 to 1)
        overall_score = avg_positive - avg_negative

        # Determine overall sentiment
        if overall_score > 0.15:
            overall_sentiment = 'bullish'
        elif overall_score < -0.15:
            overall_sentiment = 'bearish'
        else:
            overall_sentiment = 'neutral'

        # Confidence based on how much sentiment deviates from neutral
        confidence = abs(overall_score)

        return {
            'overall_sentiment': overall_sentiment,
            'sentiment_score': float(overall_score),
            'positive_ratio': avg_positive,
            'negative_ratio': avg_negative,
            'neutral_ratio': avg_neutral,
            'positive_count': positive_count,
            'negative_count': negative_count,
            'neutral_count': neutral_count,
            'total_articles': total,
            'confidence': float(confidence)
        }

    def calculate_sentiment_score(self, ticker: str, days: int = 7) -> float:
        """
        Calculate a normalized sentiment score (0-100) for a stock.

        Args:
            ticker: Stock ticker symbol
            days: Number of days to look back

        Returns:
            Sentiment score from 0 (very bearish) to 100 (very bullish)
        """
        try:
            analysis = self.analyze_stock_sentiment(ticker, days)

            # Convert sentiment score (-1 to 1) to 0-100 scale
            # -1 = 0, 0 = 50, 1 = 100
            raw_score = analysis['sentiment_score']
            normalized_score = ((raw_score + 1) / 2) * 100

            # Weight by confidence
            confidence = analysis['confidence']
            final_score = (normalized_score * confidence) + (50 * (1 - confidence))

            return float(final_score)

        except Exception as e:
            logger.error(f"Error calculating sentiment score for {ticker}: {e}")
            return 50.0  # Neutral score on error
