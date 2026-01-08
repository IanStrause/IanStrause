"""
Configuration management module.
Handles loading environment variables and settings from JSON files.
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict, Any
from dotenv import load_dotenv

class Config:
    """Centralized configuration manager."""

    def __init__(self, env_path: str = None, settings_path: str = None):
        """
        Initialize configuration.

        Args:
            env_path: Path to .env file (default: project root)
            settings_path: Path to settings.json (default: config/settings.json)
        """
        # Determine project root
        self.project_root = Path(__file__).parent.parent.parent

        # Load environment variables
        if env_path:
            load_dotenv(env_path)
        else:
            load_dotenv(self.project_root / '.env')

        # Load settings JSON
        if settings_path:
            self.settings_path = Path(settings_path)
        else:
            self.settings_path = self.project_root / 'config' / 'settings.json'

        self.settings = self._load_settings()

        # Setup logging
        self._setup_logging()

    def _load_settings(self) -> Dict[str, Any]:
        """Load settings from JSON file."""
        try:
            with open(self.settings_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            logging.warning(f"Settings file not found at {self.settings_path}. Using defaults.")
            return {}
        except json.JSONDecodeError as e:
            logging.error(f"Error parsing settings JSON: {e}")
            return {}

    def _setup_logging(self):
        """Configure logging based on environment variables."""
        log_level = os.getenv('LOG_LEVEL', 'INFO').upper()
        enable_logging = os.getenv('ENABLE_LOGGING', 'true').lower() == 'true'

        if enable_logging:
            log_dir = self.project_root / 'logs'
            log_dir.mkdir(exist_ok=True)

            logging.basicConfig(
                level=getattr(logging, log_level),
                format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                handlers=[
                    logging.FileHandler(log_dir / 'app.log'),
                    logging.StreamHandler()
                ]
            )
        else:
            logging.basicConfig(level=logging.WARNING)

    # Robinhood credentials
    @property
    def robinhood_username(self) -> str:
        return os.getenv('ROBINHOOD_USERNAME', '')

    @property
    def robinhood_password(self) -> str:
        return os.getenv('ROBINHOOD_PASSWORD', '')

    @property
    def robinhood_mfa_code(self) -> str:
        return os.getenv('ROBINHOOD_MFA_CODE', '')

    # News API
    @property
    def news_api_key(self) -> str:
        return os.getenv('NEWS_API_KEY', '')

    # Email settings
    @property
    def smtp_server(self) -> str:
        return os.getenv('SMTP_SERVER', 'smtp.gmail.com')

    @property
    def smtp_port(self) -> int:
        return int(os.getenv('SMTP_PORT', '587'))

    @property
    def email_from(self) -> str:
        return os.getenv('EMAIL_FROM', '')

    @property
    def email_password(self) -> str:
        return os.getenv('EMAIL_PASSWORD', '')

    @property
    def email_to(self) -> str:
        return os.getenv('EMAIL_TO', '')

    # Trading preferences
    @property
    def min_capital(self) -> float:
        return float(os.getenv('MIN_CAPITAL', '1000'))

    @property
    def max_capital_per_trade(self) -> float:
        return float(os.getenv('MAX_CAPITAL_PER_TRADE', '10000'))

    @property
    def min_dte(self) -> int:
        return int(os.getenv('MIN_DTE', '25'))

    @property
    def max_dte(self) -> int:
        return int(os.getenv('MAX_DTE', '50'))

    @property
    def risk_tolerance(self) -> str:
        return os.getenv('RISK_TOLERANCE', 'moderate').lower()

    @property
    def min_pop(self) -> float:
        return float(os.getenv('MIN_POP', '60'))

    # Settings accessors
    def get(self, key: str, default: Any = None) -> Any:
        """Get a setting value by key path (e.g., 'screening_criteria.min_market_cap')."""
        keys = key.split('.')
        value = self.settings

        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default

        return value if value is not None else default

    def get_risk_profile(self) -> Dict[str, Any]:
        """Get risk profile settings based on risk tolerance."""
        risk_profiles = self.settings.get('risk_profiles', {})
        return risk_profiles.get(self.risk_tolerance, risk_profiles.get('moderate', {}))

    def load_stock_universe(self) -> list:
        """Load stock universe from JSON file."""
        universe_path = self.project_root / 'data' / 'stock_universe.json'
        try:
            with open(universe_path, 'r') as f:
                data = json.load(f)

            # Flatten all tickers from different categories
            tickers = []
            for key, value in data.items():
                if key != 'comment' and isinstance(value, list):
                    tickers.extend(value)

            return list(set(tickers))  # Remove duplicates
        except FileNotFoundError:
            logging.error(f"Stock universe file not found at {universe_path}")
            return []
        except json.JSONDecodeError as e:
            logging.error(f"Error parsing stock universe JSON: {e}")
            return []
