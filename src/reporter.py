"""
Output & Reporting Module (Phase 6)
Formats recommendations, generates reports, and optionally sends email notifications.
"""

import logging
from typing import Dict, List
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class Reporter:
    """Generate formatted reports for options recommendations."""

    def __init__(self, config):
        """
        Initialize reporter.

        Args:
            config: Configuration object
        """
        self.config = config
        self.reports_dir = config.project_root / 'reports'
        self.reports_dir.mkdir(exist_ok=True)

    def format_currency(self, amount: float) -> str:
        """Format amount as currency."""
        return f"${amount:,.2f}"

    def format_percentage(self, pct: float) -> str:
        """Format percentage."""
        return f"{pct:+.2f}%"

    def format_recommendation(self, recommendation: Dict[str, any], rank: int) -> str:
        """
        Format a single recommendation as text.

        Args:
            recommendation: Recommendation dictionary
            rank: Rank number

        Returns:
            Formatted recommendation text
        """
        output = []
        output.append("=" * 80)
        output.append(f"RECOMMENDATION #{rank}")
        output.append("=" * 80)
        output.append("")

        ticker = recommendation['ticker']
        strategy = recommendation['strategy'].upper().replace('_', ' ')
        combined_score = recommendation['combined_score']

        output.append(f"Ticker: {ticker}")
        output.append(f"Strategy: {strategy}")
        output.append(f"Overall Score: {combined_score:.2f}/100")
        output.append("")

        # Trade details
        opp = recommendation['option_opportunity']
        output.append("TRADE DETAILS")
        output.append("-" * 40)
        output.append(f"Current Price: {self.format_currency(opp.get('current_price', 0))}")
        output.append(f"Strike Price: {self.format_currency(opp['strike'])}")
        output.append(f"Premium: {self.format_currency(opp['premium'])}")
        output.append(f"Expiration: {opp['dte']} days")
        output.append(f"Implied Volatility: {opp['iv']*100:.1f}% (Percentile: {opp['iv_percentile']:.0f})")
        output.append("")

        # Greeks
        greeks = opp.get('greeks', {})
        output.append("GREEKS")
        output.append("-" * 40)
        output.append(f"Delta: {greeks.get('delta', 0):.3f}")
        output.append(f"Gamma: {greeks.get('gamma', 0):.4f}")
        output.append(f"Theta: {self.format_currency(greeks.get('theta', 0))} per day")
        output.append(f"Vega: {greeks.get('vega', 0):.3f}")
        output.append("")

        # Capital requirements
        capital_report = recommendation['capital_report']
        scaling_options = capital_report.get('scaling_options', [])

        if scaling_options:
            output.append("CAPITAL REQUIREMENTS & RETURNS")
            output.append("-" * 40)

            for scenario in scaling_options[:3]:  # Show top 3 scenarios
                output.append(f"\n{scenario['num_contracts']} Contract(s):")
                output.append(f"  Capital Required: {self.format_currency(scenario['capital_required'])}")
                output.append(f"  Premium Received: {self.format_currency(scenario['premium_received'])}")
                output.append(f"  ROI: {self.format_percentage(scenario['roi'])}")
                output.append(f"  Annualized ROI: {self.format_percentage(scenario['annualized_roi'])}")
            output.append("")

        # Probability & Risk
        output.append("PROBABILITY & RISK")
        output.append("-" * 40)
        output.append(f"Probability of Profit: {opp['probability_of_profit']:.1f}%")

        breakeven = capital_report.get('breakeven_analysis', {})
        if breakeven:
            output.append(f"Breakeven Price: {self.format_currency(breakeven.get('breakeven_price', 0))}")
            output.append(f"Breakeven Buffer: {breakeven.get('cushion', 'N/A')}")

        risk_metrics = capital_report.get('risk_metrics', {})
        if risk_metrics:
            output.append(f"Max Profit: {self.format_currency(risk_metrics.get('max_profit', 0))}")
            if 'max_loss' in risk_metrics:
                output.append(f"Max Loss: {self.format_currency(risk_metrics.get('max_loss', 0))}")
        output.append("")

        # Assignment scenario
        assignment = capital_report.get('assignment_scenario', {})
        if assignment:
            output.append("IF ASSIGNED")
            output.append("-" * 40)
            if 'effective_cost_basis' in assignment:
                output.append(f"Effective Cost Basis: {self.format_currency(assignment['effective_cost_basis'])}")
                output.append(f"Discount to Current: {self.format_percentage(assignment['cost_basis_discount_pct'])}")
            elif 'effective_sale_price' in assignment:
                output.append(f"Effective Sale Price: {self.format_currency(assignment['effective_sale_price'])}")
                output.append(f"Gain vs Current: {self.format_percentage(assignment['gain_vs_current_pct'])}")
            output.append("")

        # AI Reasoning
        output.append("WHY THIS TRADE?")
        output.append("-" * 40)
        output.append(recommendation['reasoning'])
        output.append("")

        # Risk Warnings
        warnings = recommendation.get('risk_warnings', [])
        if warnings:
            output.append("RISK WARNINGS")
            output.append("-" * 40)
            for warning in warnings:
                output.append(warning)
            output.append("")

        return "\n".join(output)

    def format_portfolio_health_check(self, portfolio_summary: Dict[str, any]) -> str:
        """
        Format portfolio health check.

        Args:
            portfolio_summary: Portfolio summary from Robinhood

        Returns:
            Formatted portfolio health check
        """
        output = []
        output.append("=" * 80)
        output.append("PORTFOLIO HEALTH CHECK")
        output.append("=" * 80)
        output.append("")

        # Account summary
        account = portfolio_summary.get('account', {})
        if not account.get('demo_mode'):
            output.append("ACCOUNT SUMMARY")
            output.append("-" * 40)
            output.append(f"Total Equity: {self.format_currency(account.get('equity', 0))}")
            output.append(f"Buying Power: {self.format_currency(account.get('buying_power', 0))}")
            output.append(f"Cash: {self.format_currency(account.get('cash', 0))}")
            output.append("")
        else:
            output.append("DEMO MODE - Portfolio integration not configured")
            output.append("")

        # Stock positions
        stock_positions = portfolio_summary.get('stock_positions', [])
        if stock_positions:
            output.append("STOCK POSITIONS")
            output.append("-" * 40)
            for pos in stock_positions:
                pl_indicator = "↑" if pos['unrealized_pl'] > 0 else "↓"
                output.append(f"{pos['ticker']}: {pos['quantity']:.0f} shares @ {self.format_currency(pos['average_cost'])}")
                output.append(f"  Current: {self.format_currency(pos['current_price'])} | "
                           f"P&L: {self.format_currency(pos['unrealized_pl'])} "
                           f"({self.format_percentage(pos['unrealized_pl_pct'])}) {pl_indicator}")
            output.append("")

        # Options positions
        options_positions = portfolio_summary.get('options_positions', [])
        if options_positions:
            output.append("OPTIONS POSITIONS")
            output.append("-" * 40)
            for pos in options_positions:
                position_label = "LONG" if pos['position_type'] == 'long' else "SHORT"
                output.append(f"{pos['ticker']} {pos['strike']} {pos['option_type'].upper()} "
                           f"exp {pos['expiration']} ({pos['dte']} DTE) - {position_label}")
                output.append(f"  Qty: {abs(pos['quantity']):.0f} | "
                           f"Avg: {self.format_currency(pos['average_cost'])} | "
                           f"Current: {self.format_currency(pos['current_price'])}")
                output.append(f"  P&L: {self.format_currency(pos['unrealized_pl'])} "
                           f"({self.format_percentage(pos['unrealized_pl_pct'])})")
            output.append("")

        # Covered call opportunities
        cc_opps = portfolio_summary.get('covered_call_opportunities', [])
        if cc_opps:
            output.append("COVERED CALL OPPORTUNITIES")
            output.append("-" * 40)
            for opp in cc_opps:
                output.append(f"{opp['ticker']}: Can sell {opp['max_contracts']} contract(s)")
            output.append("")

        # Positions needing attention
        needs_attention = portfolio_summary.get('positions_needing_attention', {})
        has_alerts = any(needs_attention.values())

        if has_alerts:
            output.append("⚠️  POSITIONS NEEDING ATTENTION")
            output.append("-" * 40)

            if needs_attention.get('expiring_soon'):
                output.append("Expiring Soon (≤7 days):")
                for pos in needs_attention['expiring_soon']:
                    output.append(f"  - {pos['ticker']} {pos['strike']} {pos['option_type']} exp {pos['expiration']}")

            if needs_attention.get('high_profit'):
                output.append("High Profit (>80% max - consider closing):")
                for pos in needs_attention['high_profit']:
                    output.append(f"  - {pos['ticker']} {pos['strike']} {pos['option_type']} - "
                               f"{self.format_percentage(pos['unrealized_pl_pct'])} profit")

            if needs_attention.get('assignment_risk'):
                output.append("Assignment Risk (ITM, expiring ≤3 days):")
                for pos in needs_attention['assignment_risk']:
                    output.append(f"  - {pos['ticker']} {pos['strike']} {pos['option_type']}")

            if needs_attention.get('losing_positions'):
                output.append("Losing Positions (>-20%):")
                for pos in needs_attention['losing_positions']:
                    output.append(f"  - {pos['ticker']} {pos['strike']} {pos['option_type']} - "
                               f"{self.format_percentage(pos['unrealized_pl_pct'])} loss")

            output.append("")

        return "\n".join(output)

    def generate_report(self, recommendations: List[Dict[str, any]],
                       portfolio_summary: Dict[str, any]) -> str:
        """
        Generate complete report.

        Args:
            recommendations: List of recommendations
            portfolio_summary: Portfolio summary

        Returns:
            Complete formatted report
        """
        output = []

        # Header
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        output.append("=" * 80)
        output.append("STOCK OPTIONS RECOMMENDATION REPORT")
        output.append(f"Generated: {timestamp}")
        output.append("=" * 80)
        output.append("")

        # Portfolio health check
        output.append(self.format_portfolio_health_check(portfolio_summary))
        output.append("")

        # Recommendations
        if recommendations:
            output.append("=" * 80)
            output.append(f"TOP {len(recommendations)} RECOMMENDATIONS")
            output.append("=" * 80)
            output.append("")

            for i, rec in enumerate(recommendations, 1):
                output.append(self.format_recommendation(rec, i))
                output.append("")
        else:
            output.append("No recommendations generated.")
            output.append("")

        # Footer
        output.append("=" * 80)
        output.append("END OF REPORT")
        output.append("=" * 80)

        return "\n".join(output)

    def save_report(self, report_text: str, filename: str = None) -> str:
        """
        Save report to file.

        Args:
            report_text: Report text to save
            filename: Optional filename (default: timestamped)

        Returns:
            Path to saved file
        """
        try:
            if filename is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"recommendations_{timestamp}.txt"

            filepath = self.reports_dir / filename

            with open(filepath, 'w') as f:
                f.write(report_text)

            logger.info(f"Report saved to {filepath}")
            return str(filepath)

        except Exception as e:
            logger.error(f"Error saving report: {e}")
            return ""

    def send_email_report(self, report_text: str, subject: str = None):
        """
        Send report via email.

        Args:
            report_text: Report text to send
            subject: Email subject (optional)
        """
        if not self.config.get('reporting.send_email'):
            logger.info("Email reporting is disabled")
            return

        try:
            import smtplib
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart

            smtp_server = self.config.smtp_server
            smtp_port = self.config.smtp_port
            email_from = self.config.email_from
            email_password = self.config.email_password
            email_to = self.config.email_to

            if not all([smtp_server, email_from, email_password, email_to]):
                logger.warning("Email configuration incomplete. Skipping email.")
                return

            # Create message
            msg = MIMEMultipart()
            msg['From'] = email_from
            msg['To'] = email_to

            if subject is None:
                subject = f"Stock Options Recommendations - {datetime.now().strftime('%Y-%m-%d')}"

            msg['Subject'] = subject

            # Attach report
            msg.attach(MIMEText(report_text, 'plain'))

            # Send email
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(email_from, email_password)
                server.send_message(msg)

            logger.info(f"Email report sent to {email_to}")

        except ImportError:
            logger.warning("Email libraries not available")
        except Exception as e:
            logger.error(f"Error sending email: {e}")

    def print_report(self, report_text: str):
        """
        Print report to console with color coding.

        Args:
            report_text: Report text to print
        """
        try:
            from colorama import init, Fore, Style
            init()

            # Apply color coding
            colored_text = report_text.replace("⚠️", f"{Fore.YELLOW}⚠️{Style.RESET_ALL}")
            colored_text = colored_text.replace("↑", f"{Fore.GREEN}↑{Style.RESET_ALL}")
            colored_text = colored_text.replace("↓", f"{Fore.RED}↓{Style.RESET_ALL}")

            print(colored_text)

        except ImportError:
            # Fallback: print without colors
            print(report_text)
