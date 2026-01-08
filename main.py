#!/usr/bin/env python3
"""
Stock Options Recommendation System - Main Entry Point

This is the main orchestration script that coordinates all modules to generate
weekly options trading recommendations.

Usage:
    python main.py [--recommendations N] [--no-email] [--save-only]
"""

import sys
import argparse
import logging
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.utils.config import Config
from src.stock_screener import StockScreener
from src.options_analyzer import OptionsAnalyzer
from src.capital_calculator import CapitalCalculator
from src.robinhood_client import RobinhoodClient
from src.recommendation_engine import RecommendationEngine
from src.reporter import Reporter

logger = logging.getLogger(__name__)


def parse_arguments():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description='Stock Options Recommendation System',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                           # Generate 5 recommendations
  python main.py --recommendations 10      # Generate 10 recommendations
  python main.py --no-email                # Don't send email
  python main.py --save-only               # Save to file only, don't print
        """
    )

    parser.add_argument(
        '--recommendations', '-n',
        type=int,
        default=5,
        help='Number of recommendations to generate (default: 5)'
    )

    parser.add_argument(
        '--no-email',
        action='store_true',
        help='Do not send email report'
    )

    parser.add_argument(
        '--save-only',
        action='store_true',
        help='Save report to file only, do not print to console'
    )

    parser.add_argument(
        '--demo',
        action='store_true',
        help='Run in demo mode without Robinhood connection'
    )

    return parser.parse_args()


def main():
    """Main entry point."""
    args = parse_arguments()

    print("=" * 80)
    print("STOCK OPTIONS RECOMMENDATION SYSTEM")
    print("=" * 80)
    print()

    try:
        # Initialize configuration
        print("Loading configuration...")
        config = Config()

        # Initialize modules
        print("Initializing modules...")
        stock_screener = StockScreener(config)
        options_analyzer = OptionsAnalyzer(config)
        capital_calculator = CapitalCalculator(config)
        robinhood_client = RobinhoodClient(config)
        recommendation_engine = RecommendationEngine(
            config, stock_screener, options_analyzer,
            capital_calculator, robinhood_client
        )
        reporter = Reporter(config)

        print("Modules initialized successfully!")
        print()

        # Check Robinhood connection
        if not args.demo:
            if robinhood_client.logged_in:
                print("✓ Connected to Robinhood")
            else:
                print("⚠ Robinhood connection not available - running in demo mode")
                print("  To enable Robinhood integration, configure your credentials in .env")
        else:
            print("Running in demo mode (Robinhood integration disabled)")

        print()

        # Get portfolio summary
        print("Fetching portfolio information...")
        portfolio_summary = robinhood_client.get_portfolio_summary()

        if portfolio_summary.get('account', {}).get('demo_mode'):
            print("⚠ Demo mode - using simulated portfolio data")
        else:
            account = portfolio_summary['account']
            print(f"✓ Portfolio loaded")
            print(f"  Buying Power: ${account.get('buying_power', 0):,.2f}")
            print(f"  Total Equity: ${account.get('equity', 0):,.2f}")
            print(f"  Stock Positions: {portfolio_summary.get('total_stock_positions', 0)}")
            print(f"  Options Positions: {portfolio_summary.get('total_options_positions', 0)}")

        print()

        # Generate recommendations
        print(f"Generating top {args.recommendations} recommendations...")
        print("This may take a few minutes as we analyze stocks and options...")
        print()

        recommendations = recommendation_engine.generate_recommendations(top_n=args.recommendations)

        if not recommendations:
            print("No recommendations generated. Please check the logs for details.")
            return

        print(f"✓ Generated {len(recommendations)} recommendations")
        print()

        # Generate report
        print("Generating report...")
        report_text = reporter.generate_report(recommendations, portfolio_summary)

        # Save report
        saved_path = reporter.save_report(report_text)
        if saved_path:
            print(f"✓ Report saved to: {saved_path}")

        # Print report to console
        if not args.save_only:
            print()
            print("=" * 80)
            print("REPORT")
            print("=" * 80)
            print()
            reporter.print_report(report_text)

        # Send email
        if not args.no_email:
            print()
            print("Sending email report...")
            reporter.send_email_report(report_text)

        print()
        print("=" * 80)
        print("COMPLETED SUCCESSFULLY")
        print("=" * 80)

        # Logout from Robinhood
        robinhood_client.logout()

    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user.")
        sys.exit(1)
    except Exception as e:
        logger.exception("Error in main execution")
        print(f"\n\nERROR: {e}")
        print("Please check the logs for more details.")
        sys.exit(1)


if __name__ == '__main__':
    main()
