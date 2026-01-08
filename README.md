# Stock Options Recommendation System

A comprehensive Python-based system that analyzes stocks, integrates with your Robinhood portfolio, and generates actionable recommendations for long-term options trading strategies (primarily cash-secured puts and covered calls).

## Features

### Phase 1 - Stock Screener & Analysis
- Screen stocks by market cap (>$10B), profitability, and liquidity
- Collect fundamental data (revenue growth, P/E ratio, debt levels)
- Calculate technical indicators (RSI, MACD, moving averages, support/resistance)
- Analyze sentiment from news headlines using FinBERT NLP
- Score each stock on fundamentals, technicals, and sentiment (0-100)

### Phase 2 - Options Analysis
- Fetch options chains for each stock
- Calculate implied volatility percentile
- Identify optimal strike prices and expirations (30-45 DTE sweet spot)
- Calculate Greeks (delta, theta, gamma, vega)
- Compute probability of profit for each potential trade
- Score options attractiveness based on premium/risk ratio

### Phase 3 - Capital Requirements Calculator
- Calculate minimum capital required for each trade
- Provide scaling options (1 contract vs 2 vs 5)
- Show expected profit and annualized return
- Display required collateral and buying power impact
- Calculate assignment scenarios and breakeven analysis

### Phase 4 - Robinhood Integration
- Connect to Robinhood account (read-only)
- Fetch current positions (stocks and options)
- Get available buying power
- Track P&L on open positions
- Monitor portfolio allocation by sector
- Alert on positions needing attention

### Phase 5 - Recommendation Engine
- Match strategies to stock scores
- Personalize recommendations based on your portfolio
- Account for buying power limitations
- Warn about sector concentration
- Generate top 3-5 ranked recommendations weekly

### Phase 6 - Output & Reporting
- Format recommendations with specific trade details
- Show capital requirements breakdown
- Display probability of profit and max return
- Provide AI reasoning for each trade
- Include risk warnings
- Save reports to formatted text files
- Optional email notifications

## Installation

### Prerequisites
- Python 3.8 or higher
- pip package manager
- Robinhood account (optional, can run in demo mode)

### Setup Instructions

1. **Clone the repository**
   ```bash
   git clone https://github.com/IanStrause/IanStrause.git
   cd IanStrause
   ```

2. **Create a virtual environment** (recommended)
   ```bash
   python -m venv venv

   # On Windows:
   venv\Scripts\activate

   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   # Copy the example environment file
   cp .env.example .env

   # Edit .env with your credentials
   nano .env  # or use any text editor
   ```

5. **Edit your .env file** with your actual credentials:
   ```bash
   # Robinhood Credentials (REQUIRED for portfolio integration)
   ROBINHOOD_USERNAME=your_email@example.com
   ROBINHOOD_PASSWORD=your_password_here

   # Optional: News API for enhanced sentiment analysis
   NEWS_API_KEY=your_newsapi_key_here

   # Optional: Email notifications
   SMTP_SERVER=smtp.gmail.com
   SMTP_PORT=587
   EMAIL_FROM=your_email@gmail.com
   EMAIL_PASSWORD=your_app_password_here
   EMAIL_TO=your_email@gmail.com

   # Trading preferences
   MIN_CAPITAL=1000
   MAX_CAPITAL_PER_TRADE=10000
   MIN_DTE=25
   MAX_DTE=50
   RISK_TOLERANCE=moderate  # conservative, moderate, or aggressive
   MIN_POP=60
   ```

6. **Customize your stock universe** (optional)
   Edit `data/stock_universe.json` to add or remove stocks you want to screen.

7. **Adjust settings** (optional)
   Edit `config/settings.json` to customize screening criteria, scoring weights, and risk profiles.

## Usage

### Basic Usage

Generate 5 recommendations (default):
```bash
python main.py
```

### Advanced Usage

Generate 10 recommendations:
```bash
python main.py --recommendations 10
```

Run without sending email:
```bash
python main.py --no-email
```

Save report to file only (don't print to console):
```bash
python main.py --save-only
```

Run in demo mode (without Robinhood):
```bash
python main.py --demo
```

### Command-Line Options

```
usage: main.py [-h] [--recommendations N] [--no-email] [--save-only] [--demo]

Stock Options Recommendation System

optional arguments:
  -h, --help            show this help message and exit
  --recommendations N, -n N
                        Number of recommendations to generate (default: 5)
  --no-email            Do not send email report
  --save-only           Save report to file only, do not print to console
  --demo                Run in demo mode without Robinhood connection
```

## Project Structure

```
IanStrause/
├── src/
│   ├── __init__.py
│   ├── stock_screener.py          # Phase 1: Stock screening and analysis
│   ├── options_analyzer.py        # Phase 2: Options chain analysis
│   ├── capital_calculator.py      # Phase 3: Capital requirements
│   ├── robinhood_client.py        # Phase 4: Robinhood integration
│   ├── recommendation_engine.py   # Phase 5: Generate recommendations
│   ├── reporter.py                # Phase 6: Output and reporting
│   └── utils/
│       ├── __init__.py
│       ├── config.py              # Configuration management
│       ├── technical_indicators.py # Technical analysis
│       └── sentiment_analyzer.py  # Sentiment analysis with FinBERT
├── data/
│   └── stock_universe.json        # List of stocks to screen
├── reports/                       # Generated reports saved here
├── logs/                         # Application logs
├── config/
│   └── settings.json             # Application settings
├── main.py                       # Main entry point
├── requirements.txt              # Python dependencies
├── .env.example                  # Example environment variables
├── .gitignore                    # Git ignore file
└── README.md                     # This file
```

## Configuration Guide

### Risk Tolerance Profiles

The system supports three risk tolerance levels (configured in `.env`):

- **Conservative**: 70% min POP, 0.30 max delta, 70 min fundamental score
- **Moderate**: 60% min POP, 0.40 max delta, 60 min fundamental score (default)
- **Aggressive**: 50% min POP, 0.50 max delta, 50 min fundamental score

### Scoring Weights

Adjust how different factors influence the overall stock score (in `config/settings.json`):

```json
"scoring_weights": {
  "fundamental": 0.35,
  "technical": 0.30,
  "sentiment": 0.20,
  "options_metrics": 0.15
}
```

### Capital Management

Configure capital allocation rules (in `config/settings.json`):

```json
"capital_management": {
  "default_min_capital": 1000,
  "default_max_capital_per_trade": 10000,
  "max_sector_allocation": 0.30,
  "max_single_position": 0.15,
  "reserve_cash_pct": 0.10
}
```

## Understanding the Report

### Stock Scores (0-100)
- **Overall Score**: Weighted combination of all factors
- **Fundamental Score**: Based on P/E, ROE, profit margins, debt, growth
- **Technical Score**: Based on RSI, MACD, moving averages, trend strength
- **Sentiment Score**: Based on news analysis using FinBERT

### Options Metrics
- **Delta**: Probability of expiring ITM (0-1)
- **Theta**: Time decay per day (negative for long options)
- **Gamma**: Rate of change of delta
- **Vega**: Sensitivity to volatility changes
- **IV Percentile**: Where current IV ranks historically (0-100)
- **Probability of Profit**: Estimated chance of profit at expiration

### Capital Requirements
- **Capital Required**: Total cash needed (strike × 100 for CSP)
- **Premium Received**: Total credit from selling option
- **ROI**: Return on capital if expires worthless
- **Annualized ROI**: ROI scaled to full year

## Security Best Practices

1. **Never commit your .env file** - It contains sensitive credentials
2. **Use app-specific passwords** - For Gmail, generate an app password
3. **Enable 2FA on Robinhood** - Add extra security to your account
4. **Limit API permissions** - robin_stocks only needs read access
5. **Review logs regularly** - Check for unusual activity

## Troubleshooting

### Robinhood Login Issues

If you have 2FA enabled:
1. Generate MFA code from your authenticator app
2. Add it to `.env`: `ROBINHOOD_MFA_CODE=123456`
3. Run the script within the time window

### FinBERT Model Loading Issues

The first run downloads the FinBERT model (~450MB). This is normal.
If it fails, ensure you have a stable internet connection.

### Missing Data for Stocks

Some stocks may not have complete data:
- Options chains might not be available for all stocks
- News articles might be limited
- The system will skip these and continue with others

### Dependencies Installation Issues

If you encounter issues installing dependencies:
```bash
# Try upgrading pip first
pip install --upgrade pip

# Install packages one at a time to identify the problematic one
pip install pandas numpy scipy yfinance
pip install transformers torch
# etc.
```

## Disclaimer

**IMPORTANT**: This software is for educational and informational purposes only.

- This is NOT financial advice
- Past performance does not guarantee future results
- Options trading involves significant risk and is not suitable for all investors
- You can lose all of your invested capital
- Always do your own research before making investment decisions
- Consult with a licensed financial advisor before trading
- The authors and contributors are not responsible for any financial losses

By using this software, you acknowledge that you understand the risks involved in options trading.

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Support

For issues and questions:
- Open an issue on GitHub
- Check existing issues for solutions

## Roadmap

Future enhancements:
- [ ] Web dashboard with interactive charts
- [ ] Backtesting engine
- [ ] Portfolio optimization suggestions
- [ ] Integration with other brokers (TD Ameritrade, E*TRADE)
- [ ] Machine learning model for trade outcome prediction
- [ ] Automated trade execution (with safeguards)
- [ ] Mobile app notifications

## Acknowledgments

- **yfinance** - Yahoo Finance data
- **robin_stocks** - Robinhood API wrapper
- **FinBERT** - Financial sentiment analysis model
- **scipy** - Statistical calculations
- All other open-source libraries used in this project

---

**Built by Ian Strause**

**Last Updated**: January 2026
