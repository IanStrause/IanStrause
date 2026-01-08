"""
Technical analysis indicators module.
Calculates RSI, MACD, moving averages, support/resistance, and other technical indicators.
"""

import pandas as pd
import numpy as np
import logging
from typing import Dict, Tuple, Optional

logger = logging.getLogger(__name__)


class TechnicalAnalyzer:
    """Calculate technical indicators for stock analysis."""

    def __init__(self):
        """Initialize the technical analyzer."""
        pass

    def calculate_rsi(self, prices: pd.Series, period: int = 14) -> float:
        """
        Calculate Relative Strength Index (RSI).

        Args:
            prices: Series of closing prices
            period: RSI period (default 14)

        Returns:
            Current RSI value (0-100)
        """
        try:
            delta = prices.diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()

            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))

            return float(rsi.iloc[-1])
        except Exception as e:
            logger.error(f"Error calculating RSI: {e}")
            return 50.0  # Neutral value

    def calculate_macd(self, prices: pd.Series) -> Dict[str, float]:
        """
        Calculate MACD (Moving Average Convergence Divergence).

        Args:
            prices: Series of closing prices

        Returns:
            Dictionary with macd, signal, and histogram values
        """
        try:
            exp1 = prices.ewm(span=12, adjust=False).mean()
            exp2 = prices.ewm(span=26, adjust=False).mean()

            macd = exp1 - exp2
            signal = macd.ewm(span=9, adjust=False).mean()
            histogram = macd - signal

            return {
                'macd': float(macd.iloc[-1]),
                'signal': float(signal.iloc[-1]),
                'histogram': float(histogram.iloc[-1]),
                'bullish': histogram.iloc[-1] > 0
            }
        except Exception as e:
            logger.error(f"Error calculating MACD: {e}")
            return {'macd': 0, 'signal': 0, 'histogram': 0, 'bullish': False}

    def calculate_moving_averages(self, prices: pd.Series) -> Dict[str, float]:
        """
        Calculate various moving averages.

        Args:
            prices: Series of closing prices

        Returns:
            Dictionary with SMA and EMA values
        """
        try:
            return {
                'sma_20': float(prices.rolling(window=20).mean().iloc[-1]),
                'sma_50': float(prices.rolling(window=50).mean().iloc[-1]),
                'sma_200': float(prices.rolling(window=200).mean().iloc[-1]),
                'ema_12': float(prices.ewm(span=12, adjust=False).mean().iloc[-1]),
                'ema_26': float(prices.ewm(span=26, adjust=False).mean().iloc[-1]),
                'current_price': float(prices.iloc[-1])
            }
        except Exception as e:
            logger.error(f"Error calculating moving averages: {e}")
            return {}

    def find_support_resistance(self, prices: pd.Series, window: int = 20) -> Tuple[float, float]:
        """
        Identify support and resistance levels.

        Args:
            prices: Series of closing prices
            window: Lookback period for finding levels

        Returns:
            Tuple of (support, resistance) levels
        """
        try:
            recent_prices = prices.tail(window)
            support = float(recent_prices.min())
            resistance = float(recent_prices.max())

            return support, resistance
        except Exception as e:
            logger.error(f"Error finding support/resistance: {e}")
            current = float(prices.iloc[-1])
            return current * 0.95, current * 1.05

    def calculate_bollinger_bands(self, prices: pd.Series, period: int = 20, std_dev: int = 2) -> Dict[str, float]:
        """
        Calculate Bollinger Bands.

        Args:
            prices: Series of closing prices
            period: Moving average period
            std_dev: Number of standard deviations

        Returns:
            Dictionary with upper, middle, and lower bands
        """
        try:
            sma = prices.rolling(window=period).mean()
            std = prices.rolling(window=period).std()

            upper_band = sma + (std * std_dev)
            lower_band = sma - (std * std_dev)

            return {
                'upper': float(upper_band.iloc[-1]),
                'middle': float(sma.iloc[-1]),
                'lower': float(lower_band.iloc[-1]),
                'current_price': float(prices.iloc[-1])
            }
        except Exception as e:
            logger.error(f"Error calculating Bollinger Bands: {e}")
            return {}

    def calculate_atr(self, high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> float:
        """
        Calculate Average True Range (ATR) - volatility indicator.

        Args:
            high: Series of high prices
            low: Series of low prices
            close: Series of closing prices
            period: ATR period

        Returns:
            Current ATR value
        """
        try:
            high_low = high - low
            high_close = np.abs(high - close.shift())
            low_close = np.abs(low - close.shift())

            ranges = pd.concat([high_low, high_close, low_close], axis=1)
            true_range = np.max(ranges, axis=1)

            atr = true_range.rolling(window=period).mean()

            return float(atr.iloc[-1])
        except Exception as e:
            logger.error(f"Error calculating ATR: {e}")
            return 0.0

    def analyze_trend(self, prices: pd.Series) -> Dict[str, any]:
        """
        Analyze overall price trend.

        Args:
            prices: Series of closing prices

        Returns:
            Dictionary with trend analysis
        """
        try:
            current = float(prices.iloc[-1])
            sma_20 = float(prices.rolling(window=20).mean().iloc[-1])
            sma_50 = float(prices.rolling(window=50).mean().iloc[-1])
            sma_200 = float(prices.rolling(window=200).mean().iloc[-1])

            # Determine trend
            if current > sma_20 > sma_50 > sma_200:
                trend = 'strong_uptrend'
            elif current > sma_20 > sma_50:
                trend = 'uptrend'
            elif current < sma_20 < sma_50 < sma_200:
                trend = 'strong_downtrend'
            elif current < sma_20 < sma_50:
                trend = 'downtrend'
            else:
                trend = 'sideways'

            return {
                'trend': trend,
                'above_sma_20': current > sma_20,
                'above_sma_50': current > sma_50,
                'above_sma_200': current > sma_200,
                'strength': self._calculate_trend_strength(prices)
            }
        except Exception as e:
            logger.error(f"Error analyzing trend: {e}")
            return {'trend': 'unknown', 'strength': 0}

    def _calculate_trend_strength(self, prices: pd.Series) -> float:
        """Calculate trend strength (0-100)."""
        try:
            # Use linear regression slope
            x = np.arange(len(prices.tail(20)))
            y = prices.tail(20).values
            slope = np.polyfit(x, y, 1)[0]

            # Normalize to 0-100 scale
            strength = min(abs(slope) * 100, 100)
            return float(strength)
        except:
            return 50.0

    def calculate_volume_analysis(self, volume: pd.Series) -> Dict[str, float]:
        """
        Analyze volume patterns.

        Args:
            volume: Series of volume data

        Returns:
            Dictionary with volume metrics
        """
        try:
            avg_volume_20 = float(volume.rolling(window=20).mean().iloc[-1])
            avg_volume_50 = float(volume.rolling(window=50).mean().iloc[-1])
            current_volume = float(volume.iloc[-1])

            return {
                'current_volume': current_volume,
                'avg_volume_20': avg_volume_20,
                'avg_volume_50': avg_volume_50,
                'volume_ratio': current_volume / avg_volume_20 if avg_volume_20 > 0 else 1.0,
                'high_volume': current_volume > avg_volume_20 * 1.5
            }
        except Exception as e:
            logger.error(f"Error analyzing volume: {e}")
            return {}

    def calculate_technical_score(self, df: pd.DataFrame) -> float:
        """
        Calculate overall technical score (0-100).

        Args:
            df: DataFrame with OHLCV data

        Returns:
            Technical score from 0 to 100
        """
        try:
            score = 0
            max_score = 0

            # RSI score (30 points)
            rsi = self.calculate_rsi(df['Close'])
            if 30 <= rsi <= 70:
                score += 30
            elif 25 <= rsi < 30 or 70 < rsi <= 75:
                score += 20
            else:
                score += 10
            max_score += 30

            # MACD score (20 points)
            macd = self.calculate_macd(df['Close'])
            if macd['bullish']:
                score += 20
            elif macd['histogram'] > -0.5:
                score += 10
            max_score += 20

            # Trend score (30 points)
            trend = self.analyze_trend(df['Close'])
            if trend['trend'] in ['strong_uptrend', 'uptrend']:
                score += 30
            elif trend['trend'] == 'sideways':
                score += 15
            elif trend['above_sma_200']:
                score += 10
            max_score += 30

            # Volume score (20 points)
            volume_analysis = self.calculate_volume_analysis(df['Volume'])
            if volume_analysis.get('volume_ratio', 0) > 1.2:
                score += 20
            elif volume_analysis.get('volume_ratio', 0) > 0.8:
                score += 10
            max_score += 20

            # Normalize to 0-100
            final_score = (score / max_score) * 100 if max_score > 0 else 50

            return float(final_score)

        except Exception as e:
            logger.error(f"Error calculating technical score: {e}")
            return 50.0
