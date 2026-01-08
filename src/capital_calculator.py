"""
Capital Requirements Calculator (Phase 3)
Calculates capital requirements, scaling options, and expected returns for each trade.
"""

import logging
from typing import Dict, List

logger = logging.getLogger(__name__)


class CapitalCalculator:
    """Calculate capital requirements and returns for options trades."""

    def __init__(self, config):
        """
        Initialize capital calculator.

        Args:
            config: Configuration object
        """
        self.config = config

    def calculate_csp_requirements(self, strike: float, num_contracts: int = 1) -> Dict[str, float]:
        """
        Calculate capital requirements for Cash-Secured Put.

        Args:
            strike: Strike price
            num_contracts: Number of contracts

        Returns:
            Dictionary with capital requirements
        """
        try:
            # For CSP, need strike * 100 * num_contracts in cash collateral
            capital_per_contract = strike * 100
            total_capital = capital_per_contract * num_contracts

            return {
                'capital_per_contract': capital_per_contract,
                'total_capital_required': total_capital,
                'num_contracts': num_contracts,
                'type': 'Cash-Secured Put'
            }

        except Exception as e:
            logger.error(f"Error calculating CSP requirements: {e}")
            return {}

    def calculate_cc_requirements(self, current_price: float, num_contracts: int = 1,
                                 own_stock: bool = True) -> Dict[str, float]:
        """
        Calculate capital requirements for Covered Call.

        Args:
            current_price: Current stock price
            num_contracts: Number of contracts
            own_stock: Whether you already own the stock

        Returns:
            Dictionary with capital requirements
        """
        try:
            shares_per_contract = 100
            total_shares = shares_per_contract * num_contracts

            if own_stock:
                # If you own the stock, no additional capital needed
                capital_required = 0
                stock_value_at_risk = current_price * total_shares
            else:
                # If you need to buy the stock
                capital_required = current_price * total_shares
                stock_value_at_risk = capital_required

            return {
                'capital_per_contract': current_price * shares_per_contract if not own_stock else 0,
                'total_capital_required': capital_required,
                'stock_value_at_risk': stock_value_at_risk,
                'num_contracts': num_contracts,
                'shares_required': total_shares,
                'own_stock': own_stock,
                'type': 'Covered Call'
            }

        except Exception as e:
            logger.error(f"Error calculating CC requirements: {e}")
            return {}

    def calculate_returns(self, premium_received: float, capital_required: float, dte: int) -> Dict[str, float]:
        """
        Calculate return metrics.

        Args:
            premium_received: Premium collected from selling option
            capital_required: Capital required for the trade
            dte: Days to expiration

        Returns:
            Dictionary with return metrics
        """
        try:
            if capital_required == 0:
                roi = 0
                annualized_roi = 0
            else:
                roi = (premium_received / capital_required) * 100
                annualized_roi = (roi * 365 / dte) if dte > 0 else 0

            return {
                'premium_received': premium_received,
                'roi': round(roi, 2),
                'annualized_roi': round(annualized_roi, 2),
                'dte': dte
            }

        except Exception as e:
            logger.error(f"Error calculating returns: {e}")
            return {}

    def calculate_scaling_options(self, opportunity: Dict[str, any], available_capital: float) -> List[Dict[str, any]]:
        """
        Calculate different scaling options (1, 2, 5, 10 contracts) within capital constraints.

        Args:
            opportunity: Option opportunity dictionary
            available_capital: Available buying power

        Returns:
            List of scaling scenarios
        """
        try:
            option_type = opportunity.get('option_type', 'put')
            strike = opportunity.get('strike', 0)
            current_price = opportunity.get('current_price', strike)
            premium = opportunity.get('premium', 0)
            dte = opportunity.get('dte', 30)

            scaling_scenarios = []

            # Different contract quantities to consider
            quantities = [1, 2, 5, 10]

            for num_contracts in quantities:
                if option_type == 'put':
                    requirements = self.calculate_csp_requirements(strike, num_contracts)
                else:  # call
                    requirements = self.calculate_cc_requirements(current_price, num_contracts, own_stock=False)

                capital_needed = requirements.get('total_capital_required', 0)

                # Check if within available capital
                if capital_needed > available_capital:
                    continue

                # Calculate returns
                total_premium = premium * 100 * num_contracts
                returns = self.calculate_returns(total_premium, capital_needed, dte)

                scenario = {
                    'num_contracts': num_contracts,
                    'capital_required': capital_needed,
                    'premium_received': total_premium,
                    'roi': returns['roi'],
                    'annualized_roi': returns['annualized_roi'],
                    'capital_utilization': (capital_needed / available_capital) * 100 if available_capital > 0 else 0
                }

                scaling_scenarios.append(scenario)

            return scaling_scenarios

        except Exception as e:
            logger.error(f"Error calculating scaling options: {e}")
            return []

    def calculate_assignment_scenarios(self, opportunity: Dict[str, any]) -> Dict[str, any]:
        """
        Calculate outcomes if option is assigned.

        Args:
            opportunity: Option opportunity dictionary

        Returns:
            Dictionary with assignment scenarios
        """
        try:
            option_type = opportunity.get('option_type', 'put')
            strike = opportunity.get('strike', 0)
            premium = opportunity.get('premium', 0)
            current_price = opportunity.get('current_price', strike)

            if option_type == 'put':
                # If CSP is assigned, you buy stock at strike
                effective_cost_basis = strike - premium
                cost_basis_discount = ((current_price - effective_cost_basis) / current_price) * 100

                return {
                    'scenario': 'Assigned - Buy Stock',
                    'shares_acquired': 100,
                    'strike_price': strike,
                    'premium_received': premium * 100,
                    'effective_cost_basis': round(effective_cost_basis, 2),
                    'current_price': current_price,
                    'cost_basis_discount_pct': round(cost_basis_discount, 2),
                    'immediate_unrealized_pl': round((current_price - effective_cost_basis) * 100, 2)
                }

            else:  # call
                # If CC is assigned, stock is called away
                effective_sale_price = strike + premium
                gain_vs_current = ((effective_sale_price - current_price) / current_price) * 100

                return {
                    'scenario': 'Assigned - Stock Called Away',
                    'shares_sold': 100,
                    'strike_price': strike,
                    'premium_received': premium * 100,
                    'effective_sale_price': round(effective_sale_price, 2),
                    'current_price': current_price,
                    'gain_vs_current_pct': round(gain_vs_current, 2),
                    'total_profit': round((effective_sale_price - current_price) * 100, 2)
                }

        except Exception as e:
            logger.error(f"Error calculating assignment scenarios: {e}")
            return {}

    def calculate_breakeven(self, opportunity: Dict[str, any]) -> Dict[str, float]:
        """
        Calculate breakeven prices for the option trade.

        Args:
            opportunity: Option opportunity dictionary

        Returns:
            Dictionary with breakeven analysis
        """
        try:
            option_type = opportunity.get('option_type', 'put')
            strike = opportunity.get('strike', 0)
            premium = opportunity.get('premium', 0)
            current_price = opportunity.get('current_price', strike)

            if option_type == 'put':
                # Breakeven = strike - premium
                breakeven = strike - premium
                distance_to_breakeven = current_price - breakeven
                distance_pct = (distance_to_breakeven / current_price) * 100

                return {
                    'breakeven_price': round(breakeven, 2),
                    'current_price': current_price,
                    'distance_to_breakeven': round(distance_to_breakeven, 2),
                    'distance_pct': round(distance_pct, 2),
                    'cushion': f"{distance_pct:.2f}% below current price"
                }

            else:  # call
                # Breakeven = strike + premium (but we already own stock)
                breakeven = strike + premium
                distance_to_breakeven = breakeven - current_price
                distance_pct = (distance_to_breakeven / current_price) * 100

                return {
                    'breakeven_price': round(breakeven, 2),
                    'current_price': current_price,
                    'distance_to_breakeven': round(distance_to_breakeven, 2),
                    'distance_pct': round(distance_pct, 2),
                    'cushion': f"{distance_pct:.2f}% above current price"
                }

        except Exception as e:
            logger.error(f"Error calculating breakeven: {e}")
            return {}

    def calculate_risk_metrics(self, opportunity: Dict[str, any], num_contracts: int = 1) -> Dict[str, any]:
        """
        Calculate risk metrics for the trade.

        Args:
            opportunity: Option opportunity dictionary
            num_contracts: Number of contracts

        Returns:
            Dictionary with risk metrics
        """
        try:
            option_type = opportunity.get('option_type', 'put')
            strike = opportunity.get('strike', 0)
            premium = opportunity.get('premium', 0)
            current_price = opportunity.get('current_price', strike)

            if option_type == 'put':
                # Maximum loss if stock goes to $0
                max_loss = (strike - premium) * 100 * num_contracts
                capital_at_risk = strike * 100 * num_contracts
                max_loss_pct = ((strike - premium) / strike) * 100

                return {
                    'max_profit': premium * 100 * num_contracts,
                    'max_loss': round(max_loss, 2),
                    'max_loss_pct': round(max_loss_pct, 2),
                    'capital_at_risk': capital_at_risk,
                    'risk_reward_ratio': round((strike - premium) / premium, 2) if premium > 0 else 0
                }

            else:  # call
                # For covered calls, max loss is if stock goes to $0 (minus premium)
                # But max profit from option is just the premium
                max_profit_from_option = premium * 100 * num_contracts
                potential_loss_if_stock_drops = (current_price - premium) * 100 * num_contracts

                return {
                    'max_profit_from_option': round(max_profit_from_option, 2),
                    'potential_loss_if_stock_drops': round(potential_loss_if_stock_drops, 2),
                    'upside_capped_at': strike,
                    'premium_collected': premium * 100 * num_contracts
                }

        except Exception as e:
            logger.error(f"Error calculating risk metrics: {e}")
            return {}

    def generate_capital_report(self, opportunity: Dict[str, any], available_capital: float) -> Dict[str, any]:
        """
        Generate comprehensive capital requirements report.

        Args:
            opportunity: Option opportunity dictionary
            available_capital: Available buying power

        Returns:
            Complete capital analysis report
        """
        try:
            scaling_options = self.calculate_scaling_options(opportunity, available_capital)
            assignment = self.calculate_assignment_scenarios(opportunity)
            breakeven = self.calculate_breakeven(opportunity)

            # Calculate for 1 contract by default
            risk_metrics = self.calculate_risk_metrics(opportunity, num_contracts=1)

            report = {
                'ticker': opportunity.get('ticker', ''),
                'option_type': opportunity.get('option_type', ''),
                'strike': opportunity.get('strike', 0),
                'premium': opportunity.get('premium', 0),
                'dte': opportunity.get('dte', 0),
                'scaling_options': scaling_options,
                'assignment_scenario': assignment,
                'breakeven_analysis': breakeven,
                'risk_metrics': risk_metrics,
                'available_capital': available_capital
            }

            return report

        except Exception as e:
            logger.error(f"Error generating capital report: {e}")
            return {}
