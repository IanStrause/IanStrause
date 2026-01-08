"""
Options Analysis Module (Phase 2)
Fetches options chains, calculates Greeks, IV percentile, and scores options attractiveness.
"""

import yfinance as yf
import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from scipy.stats import norm

logger = logging.getLogger(__name__)


class OptionsAnalyzer:
    """Analyze options chains and calculate Greeks."""

    def __init__(self, config):
        """
        Initialize options analyzer.

        Args:
            config: Configuration object
        """
        self.config = config
        self.risk_free_rate = 0.045  # Current approximate risk-free rate (update as needed)

    def fetch_options_chain(self, ticker: str, expiration_date: Optional[str] = None) -> Optional[pd.DataFrame]:
        """
        Fetch options chain for a ticker.

        Args:
            ticker: Stock ticker symbol
            expiration_date: Specific expiration date (optional)

        Returns:
            DataFrame with options data or None if error
        """
        try:
            stock = yf.Ticker(ticker)
            expirations = stock.options

            if not expirations:
                logger.warning(f"No options available for {ticker}")
                return None

            if expiration_date:
                if expiration_date not in expirations:
                    logger.warning(f"Expiration {expiration_date} not available for {ticker}")
                    return None
                target_exp = expiration_date
            else:
                # Use first available expiration
                target_exp = expirations[0]

            opt = stock.option_chain(target_exp)
            calls = opt.calls
            puts = opt.puts

            # Add expiration date and ticker
            calls['expiration'] = target_exp
            puts['expiration'] = target_exp
            calls['ticker'] = ticker
            puts['ticker'] = ticker
            calls['option_type'] = 'call'
            puts['option_type'] = 'put'

            # Combine calls and puts
            options_df = pd.concat([calls, puts], ignore_index=True)

            return options_df

        except Exception as e:
            logger.error(f"Error fetching options chain for {ticker}: {e}")
            return None

    def get_all_expirations_in_range(self, ticker: str, min_dte: int, max_dte: int) -> List[Tuple[str, int]]:
        """
        Get all expiration dates within the DTE range.

        Args:
            ticker: Stock ticker symbol
            min_dte: Minimum days to expiration
            max_dte: Maximum days to expiration

        Returns:
            List of tuples (expiration_date, days_to_expiration)
        """
        try:
            stock = yf.Ticker(ticker)
            expirations = stock.options

            today = datetime.now()
            valid_expirations = []

            for exp_str in expirations:
                exp_date = datetime.strptime(exp_str, '%Y-%m-%d')
                dte = (exp_date - today).days

                if min_dte <= dte <= max_dte:
                    valid_expirations.append((exp_str, dte))

            return valid_expirations

        except Exception as e:
            logger.error(f"Error getting expirations for {ticker}: {e}")
            return []

    def calculate_black_scholes(self, S: float, K: float, T: float, r: float, sigma: float, option_type: str = 'call') -> float:
        """
        Calculate Black-Scholes option price.

        Args:
            S: Current stock price
            K: Strike price
            T: Time to expiration (years)
            r: Risk-free rate
            sigma: Volatility (implied volatility)
            option_type: 'call' or 'put'

        Returns:
            Option price
        """
        try:
            if T <= 0 or sigma <= 0:
                return 0.0

            d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
            d2 = d1 - sigma * np.sqrt(T)

            if option_type == 'call':
                price = S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
            else:  # put
                price = K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)

            return max(price, 0.0)

        except Exception as e:
            logger.error(f"Error calculating Black-Scholes: {e}")
            return 0.0

    def calculate_greeks(self, S: float, K: float, T: float, r: float, sigma: float, option_type: str = 'call') -> Dict[str, float]:
        """
        Calculate option Greeks.

        Args:
            S: Current stock price
            K: Strike price
            T: Time to expiration (years)
            r: Risk-free rate
            sigma: Volatility
            option_type: 'call' or 'put'

        Returns:
            Dictionary with Greeks (delta, gamma, theta, vega, rho)
        """
        try:
            if T <= 0 or sigma <= 0:
                return {'delta': 0, 'gamma': 0, 'theta': 0, 'vega': 0, 'rho': 0}

            d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
            d2 = d1 - sigma * np.sqrt(T)

            # Delta
            if option_type == 'call':
                delta = norm.cdf(d1)
            else:
                delta = norm.cdf(d1) - 1

            # Gamma (same for calls and puts)
            gamma = norm.pdf(d1) / (S * sigma * np.sqrt(T))

            # Vega (same for calls and puts, divided by 100 for 1% change)
            vega = S * norm.pdf(d1) * np.sqrt(T) / 100

            # Theta (per day)
            if option_type == 'call':
                theta = (-(S * norm.pdf(d1) * sigma) / (2 * np.sqrt(T)) -
                        r * K * np.exp(-r * T) * norm.cdf(d2)) / 365
            else:
                theta = (-(S * norm.pdf(d1) * sigma) / (2 * np.sqrt(T)) +
                        r * K * np.exp(-r * T) * norm.cdf(-d2)) / 365

            # Rho (divided by 100 for 1% change in interest rate)
            if option_type == 'call':
                rho = K * T * np.exp(-r * T) * norm.cdf(d2) / 100
            else:
                rho = -K * T * np.exp(-r * T) * norm.cdf(-d2) / 100

            return {
                'delta': float(delta),
                'gamma': float(gamma),
                'theta': float(theta),
                'vega': float(vega),
                'rho': float(rho)
            }

        except Exception as e:
            logger.error(f"Error calculating Greeks: {e}")
            return {'delta': 0, 'gamma': 0, 'theta': 0, 'vega': 0, 'rho': 0}

    def calculate_probability_of_profit(self, current_price: float, strike: float, premium: float,
                                       iv: float, dte: int, option_type: str = 'put') -> float:
        """
        Calculate probability of profit for an option trade.

        For CSP (selling puts): Probability stock stays above (strike - premium)
        For covered calls (selling calls): Probability stock stays below (strike + premium)

        Args:
            current_price: Current stock price
            strike: Strike price
            premium: Option premium received
            iv: Implied volatility
            dte: Days to expiration
            option_type: 'put' for CSP, 'call' for covered calls

        Returns:
            Probability of profit (0-1)
        """
        try:
            if dte <= 0 or iv <= 0:
                return 0.5

            # Convert to years
            T = dte / 365.0

            if option_type == 'put':
                # For CSP: need stock to stay above (strike - premium)
                breakeven = strike - premium
                # Calculate probability using log-normal distribution
                d = (np.log(current_price / breakeven) + (0.5 * iv**2) * T) / (iv * np.sqrt(T))
                prob = norm.cdf(d)
            else:  # call
                # For covered call: need stock to stay below (strike + premium)
                breakeven = strike + premium
                d = (np.log(current_price / breakeven) + (0.5 * iv**2) * T) / (iv * np.sqrt(T))
                prob = norm.cdf(-d)

            return float(max(0, min(1, prob)))

        except Exception as e:
            logger.error(f"Error calculating probability of profit: {e}")
            return 0.5

    def calculate_iv_percentile(self, ticker: str, current_iv: float, lookback_days: int = 252) -> float:
        """
        Calculate IV percentile (where current IV ranks historically).

        Args:
            ticker: Stock ticker symbol
            current_iv: Current implied volatility
            lookback_days: Days to look back for historical data

        Returns:
            IV percentile (0-100)
        """
        try:
            # Fetch historical data
            stock = yf.Ticker(ticker)
            df = stock.history(period=f"{lookback_days}d")

            if df.empty or len(df) < 30:
                logger.warning(f"Insufficient data for IV percentile calculation for {ticker}")
                return 50.0

            # Calculate historical volatility
            df['returns'] = df['Close'].pct_change()
            df['realized_vol'] = df['returns'].rolling(window=20).std() * np.sqrt(252)

            historical_vols = df['realized_vol'].dropna()

            if len(historical_vols) == 0:
                return 50.0

            # Calculate percentile
            percentile = (historical_vols < current_iv).sum() / len(historical_vols) * 100

            return float(percentile)

        except Exception as e:
            logger.error(f"Error calculating IV percentile for {ticker}: {e}")
            return 50.0

    def analyze_option_opportunity(self, ticker: str, current_price: float, strike: float,
                                  premium: float, iv: float, dte: int, option_type: str = 'put') -> Dict[str, any]:
        """
        Analyze a specific option opportunity.

        Args:
            ticker: Stock ticker symbol
            current_price: Current stock price
            strike: Strike price
            premium: Option premium
            iv: Implied volatility
            dte: Days to expiration
            option_type: 'put' or 'call'

        Returns:
            Dictionary with opportunity analysis
        """
        try:
            # Calculate Greeks
            T = dte / 365.0
            greeks = self.calculate_greeks(current_price, strike, T, self.risk_free_rate, iv, option_type)

            # Calculate probability of profit
            pop = self.calculate_probability_of_profit(current_price, strike, premium, iv, dte, option_type)

            # Calculate returns
            capital_required = strike * 100  # For CSP
            if option_type == 'call':
                capital_required = current_price * 100  # For covered call (stock ownership)

            premium_received = premium * 100
            roi = (premium_received / capital_required) * 100 if capital_required > 0 else 0
            annualized_roi = (roi * 365 / dte) if dte > 0 else 0

            # Calculate IV percentile
            iv_percentile = self.calculate_iv_percentile(ticker, iv)

            return {
                'ticker': ticker,
                'option_type': option_type,
                'strike': strike,
                'premium': premium,
                'dte': dte,
                'iv': iv,
                'iv_percentile': round(iv_percentile, 2),
                'greeks': greeks,
                'probability_of_profit': round(pop * 100, 2),
                'capital_required': capital_required,
                'premium_received': premium_received,
                'roi': round(roi, 2),
                'annualized_roi': round(annualized_roi, 2),
                'premium_pct': round((premium / strike) * 100, 2)
            }

        except Exception as e:
            logger.error(f"Error analyzing option opportunity: {e}")
            return {}

    def find_optimal_strikes(self, ticker: str, current_price: float, option_type: str = 'put') -> List[Dict[str, any]]:
        """
        Find optimal strike prices for options trading.

        Args:
            ticker: Stock ticker symbol
            current_price: Current stock price
            option_type: 'put' or 'call'

        Returns:
            List of optimal strike opportunities
        """
        try:
            min_dte = self.config.min_dte
            max_dte = self.config.max_dte

            # Get expirations in range
            expirations = self.get_all_expirations_in_range(ticker, min_dte, max_dte)

            if not expirations:
                logger.warning(f"No expirations found in range for {ticker}")
                return []

            opportunities = []

            for exp_date, dte in expirations:
                # Fetch options chain for this expiration
                options_df = self.fetch_options_chain(ticker, exp_date)

                if options_df is None:
                    continue

                # Filter by option type
                filtered = options_df[options_df['option_type'] == option_type].copy()

                # Get desired delta range from config
                if option_type == 'put':
                    min_delta = self.config.get('options_criteria.min_delta_csp', 0.25)
                    max_delta = self.config.get('options_criteria.max_delta_csp', 0.40)
                else:
                    min_delta = self.config.get('options_criteria.min_delta_cc', 0.25)
                    max_delta = self.config.get('options_criteria.max_delta_cc', 0.35)

                # Filter by delta (approximate with strike/price ratio)
                for _, row in filtered.iterrows():
                    strike = row['strike']
                    premium = (row['bid'] + row['ask']) / 2
                    iv = row.get('impliedVolatility', 0)

                    if iv == 0 or premium == 0:
                        continue

                    # Calculate actual delta
                    T = dte / 365.0
                    greeks = self.calculate_greeks(current_price, strike, T, self.risk_free_rate, iv, option_type)
                    delta = abs(greeks['delta'])

                    # Check if delta is in range
                    if min_delta <= delta <= max_delta:
                        opportunity = self.analyze_option_opportunity(
                            ticker, current_price, strike, premium, iv, dte, option_type
                        )
                        if opportunity:
                            opportunities.append(opportunity)

            # Sort by annualized ROI
            opportunities.sort(key=lambda x: x.get('annualized_roi', 0), reverse=True)

            return opportunities[:10]  # Return top 10

        except Exception as e:
            logger.error(f"Error finding optimal strikes for {ticker}: {e}")
            return []

    def score_option_attractiveness(self, opportunity: Dict[str, any]) -> float:
        """
        Score option attractiveness (0-100).

        Args:
            opportunity: Dictionary with option analysis

        Returns:
            Attractiveness score
        """
        try:
            score = 0
            max_score = 0

            # Premium percentage (25 points)
            premium_pct = opportunity.get('premium_pct', 0)
            if premium_pct > 3:
                score += 25
            elif premium_pct > 2:
                score += 20
            elif premium_pct > 1.5:
                score += 15
            elif premium_pct > 1:
                score += 10
            max_score += 25

            # Probability of profit (30 points)
            pop = opportunity.get('probability_of_profit', 0)
            if pop > 70:
                score += 30
            elif pop > 60:
                score += 25
            elif pop > 50:
                score += 15
            max_score += 30

            # IV percentile (20 points)
            iv_percentile = opportunity.get('iv_percentile', 50)
            if iv_percentile > 70:
                score += 20
            elif iv_percentile > 50:
                score += 15
            elif iv_percentile > 30:
                score += 10
            max_score += 20

            # Annualized ROI (25 points)
            ann_roi = opportunity.get('annualized_roi', 0)
            if ann_roi > 30:
                score += 25
            elif ann_roi > 20:
                score += 20
            elif ann_roi > 15:
                score += 15
            elif ann_roi > 10:
                score += 10
            max_score += 25

            # Normalize to 0-100
            final_score = (score / max_score) * 100 if max_score > 0 else 50

            return float(final_score)

        except Exception as e:
            logger.error(f"Error scoring option attractiveness: {e}")
            return 50.0
