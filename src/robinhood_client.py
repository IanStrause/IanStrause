"""
Robinhood Integration Module (Phase 4)
Connects to Robinhood account to fetch portfolio, positions, and buying power.
"""

import logging
from typing import Dict, List, Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class RobinhoodClient:
    """Client for interacting with Robinhood API."""

    def __init__(self, config):
        """
        Initialize Robinhood client.

        Args:
            config: Configuration object
        """
        self.config = config
        self.logged_in = False
        self.robin_stocks = None
        self._login()

    def _login(self):
        """Login to Robinhood account."""
        try:
            import robin_stocks.robinhood as r
            self.robin_stocks = r

            username = self.config.robinhood_username
            password = self.config.robinhood_password
            mfa_code = self.config.robinhood_mfa_code

            if not username or not password:
                logger.warning("Robinhood credentials not configured. Running in demo mode.")
                return

            # Login
            if mfa_code:
                login_result = r.login(username, password, mfa_code=mfa_code)
            else:
                login_result = r.login(username, password)

            if login_result:
                self.logged_in = True
                logger.info("Successfully logged in to Robinhood")
            else:
                logger.error("Failed to login to Robinhood")

        except ImportError:
            logger.warning("robin_stocks library not installed. Running in demo mode.")
        except Exception as e:
            logger.error(f"Error logging in to Robinhood: {e}")

    def get_account_profile(self) -> Dict[str, any]:
        """
        Get Robinhood account profile.

        Returns:
            Dictionary with account information
        """
        if not self.logged_in:
            return {'demo_mode': True}

        try:
            profile = self.robin_stocks.profiles.load_account_profile()
            portfolio = self.robin_stocks.profiles.load_portfolio_profile()

            return {
                'account_number': profile.get('account_number', ''),
                'buying_power': float(portfolio.get('withdrawable_amount', 0)),
                'equity': float(portfolio.get('equity', 0)),
                'equity_previous_close': float(portfolio.get('equity_previous_close', 0)),
                'market_value': float(portfolio.get('market_value', 0)),
                'cash': float(portfolio.get('withdrawable_amount', 0))
            }

        except Exception as e:
            logger.error(f"Error fetching account profile: {e}")
            return {}

    def get_buying_power(self) -> float:
        """
        Get available buying power.

        Returns:
            Available buying power in USD
        """
        if not self.logged_in:
            return 10000.0  # Demo value

        try:
            portfolio = self.robin_stocks.profiles.load_portfolio_profile()
            buying_power = float(portfolio.get('withdrawable_amount', 0))
            return buying_power

        except Exception as e:
            logger.error(f"Error fetching buying power: {e}")
            return 0.0

    def get_stock_positions(self) -> List[Dict[str, any]]:
        """
        Get current stock positions.

        Returns:
            List of stock positions
        """
        if not self.logged_in:
            return []

        try:
            positions = self.robin_stocks.account.get_open_stock_positions()

            result = []
            for position in positions:
                ticker = self.robin_stocks.stocks.get_symbol_by_url(position['instrument'])
                quantity = float(position['quantity'])

                if quantity > 0:
                    avg_cost = float(position['average_buy_price'])
                    current_price = float(self.robin_stocks.stocks.get_latest_price(ticker)[0])
                    market_value = quantity * current_price
                    cost_basis = quantity * avg_cost
                    unrealized_pl = market_value - cost_basis
                    unrealized_pl_pct = (unrealized_pl / cost_basis) * 100 if cost_basis > 0 else 0

                    result.append({
                        'ticker': ticker,
                        'quantity': quantity,
                        'average_cost': avg_cost,
                        'current_price': current_price,
                        'market_value': market_value,
                        'cost_basis': cost_basis,
                        'unrealized_pl': unrealized_pl,
                        'unrealized_pl_pct': unrealized_pl_pct
                    })

            return result

        except Exception as e:
            logger.error(f"Error fetching stock positions: {e}")
            return []

    def get_options_positions(self) -> List[Dict[str, any]]:
        """
        Get current options positions.

        Returns:
            List of options positions
        """
        if not self.logged_in:
            return []

        try:
            positions = self.robin_stocks.options.get_open_option_positions()

            result = []
            for position in positions:
                quantity = float(position['quantity'])

                if quantity != 0:
                    option_id = position['option']
                    option_data = self.robin_stocks.options.get_option_instrument_data_by_id(option_id)

                    ticker = option_data['chain_symbol']
                    strike = float(option_data['strike_price'])
                    expiration = option_data['expiration_date']
                    option_type = option_data['type']

                    avg_cost = float(position['average_price'])

                    # Get current option price
                    try:
                        market_data = self.robin_stocks.options.get_option_market_data_by_id(option_id)
                        current_price = float(market_data[0]['adjusted_mark_price'])
                    except:
                        current_price = avg_cost

                    market_value = abs(quantity) * current_price * 100
                    cost_basis = abs(quantity) * avg_cost * 100

                    # Calculate P&L
                    if quantity > 0:  # Long position
                        unrealized_pl = (current_price - avg_cost) * abs(quantity) * 100
                    else:  # Short position (sold options)
                        unrealized_pl = (avg_cost - current_price) * abs(quantity) * 100

                    unrealized_pl_pct = (unrealized_pl / cost_basis) * 100 if cost_basis > 0 else 0

                    # Calculate days to expiration
                    exp_date = datetime.strptime(expiration, '%Y-%m-%d')
                    dte = (exp_date - datetime.now()).days

                    result.append({
                        'ticker': ticker,
                        'strike': strike,
                        'expiration': expiration,
                        'dte': dte,
                        'option_type': option_type,
                        'quantity': quantity,
                        'position_type': 'long' if quantity > 0 else 'short',
                        'average_cost': avg_cost,
                        'current_price': current_price,
                        'market_value': market_value,
                        'cost_basis': cost_basis,
                        'unrealized_pl': unrealized_pl,
                        'unrealized_pl_pct': unrealized_pl_pct
                    })

            return result

        except Exception as e:
            logger.error(f"Error fetching options positions: {e}")
            return []

    def get_portfolio_allocation(self) -> Dict[str, any]:
        """
        Get portfolio allocation by sector.

        Returns:
            Dictionary with sector allocations
        """
        try:
            positions = self.get_stock_positions()

            if not positions:
                return {}

            total_value = sum(p['market_value'] for p in positions)

            # Group by sector (would need to fetch sector info)
            sector_allocation = {}

            for position in positions:
                ticker = position['ticker']
                value = position['market_value']

                # Simplified: use ticker as category
                # In production, fetch actual sector from yfinance
                sector_allocation[ticker] = {
                    'value': value,
                    'percentage': (value / total_value) * 100 if total_value > 0 else 0
                }

            return {
                'total_portfolio_value': total_value,
                'allocations': sector_allocation
            }

        except Exception as e:
            logger.error(f"Error calculating portfolio allocation: {e}")
            return {}

    def check_covered_call_opportunities(self) -> List[Dict[str, any]]:
        """
        Check which stocks in portfolio can have covered calls sold.

        Returns:
            List of stocks with sufficient shares for covered calls
        """
        try:
            positions = self.get_stock_positions()
            opportunities = []

            for position in positions:
                quantity = position['quantity']

                # Need at least 100 shares for 1 covered call
                if quantity >= 100:
                    num_possible_contracts = int(quantity // 100)

                    opportunities.append({
                        'ticker': position['ticker'],
                        'shares_owned': quantity,
                        'max_contracts': num_possible_contracts,
                        'current_price': position['current_price'],
                        'cost_basis': position['average_cost']
                    })

            return opportunities

        except Exception as e:
            logger.error(f"Error checking covered call opportunities: {e}")
            return []

    def get_positions_needing_attention(self) -> Dict[str, List[Dict[str, any]]]:
        """
        Identify positions that need attention.

        Returns:
            Dictionary with categorized positions needing attention
        """
        try:
            options_positions = self.get_options_positions()

            needs_attention = {
                'expiring_soon': [],
                'high_profit': [],
                'assignment_risk': [],
                'losing_positions': []
            }

            for position in options_positions:
                dte = position.get('dte', 999)
                pl_pct = position.get('unrealized_pl_pct', 0)
                position_type = position.get('position_type', 'long')

                # Expiring soon (within 7 days)
                if dte <= 7:
                    needs_attention['expiring_soon'].append(position)

                # High profit (>80% of max profit for short options)
                if position_type == 'short' and pl_pct > 80:
                    needs_attention['high_profit'].append(position)

                # Assignment risk (ITM short options expiring soon)
                if position_type == 'short' and dte <= 3:
                    needs_attention['assignment_risk'].append(position)

                # Losing positions (>-20%)
                if pl_pct < -20:
                    needs_attention['losing_positions'].append(position)

            return needs_attention

        except Exception as e:
            logger.error(f"Error getting positions needing attention: {e}")
            return {}

    def get_portfolio_summary(self) -> Dict[str, any]:
        """
        Get comprehensive portfolio summary.

        Returns:
            Complete portfolio summary
        """
        try:
            account = self.get_account_profile()
            stock_positions = self.get_stock_positions()
            options_positions = self.get_options_positions()
            covered_call_opportunities = self.check_covered_call_opportunities()
            needs_attention = self.get_positions_needing_attention()

            return {
                'account': account,
                'stock_positions': stock_positions,
                'options_positions': options_positions,
                'covered_call_opportunities': covered_call_opportunities,
                'positions_needing_attention': needs_attention,
                'total_stock_positions': len(stock_positions),
                'total_options_positions': len(options_positions)
            }

        except Exception as e:
            logger.error(f"Error generating portfolio summary: {e}")
            return {}

    def logout(self):
        """Logout from Robinhood."""
        if self.logged_in and self.robin_stocks:
            try:
                self.robin_stocks.logout()
                logger.info("Logged out from Robinhood")
            except Exception as e:
                logger.error(f"Error logging out: {e}")
