# Investment Lab

An educational Streamlit app for exploring stocks and positions in simulated investing competitions.

**Educational Simulation Only:** Built for learning and paper-trading simulations. Nothing on this site constitutes financial, investment, or trading advice. Past performance and statistical simulations do not guarantee future results.

## Features
- Simple and Advanced versions
- A rule-based Move in / Hold / Move out signal from price trends (not advice, not proven to predict)
- Search by company name or ticker, with suggestions as you type (bundled list of US companies and common funds; any ticker can still be typed)
- Quote page: price, next earnings date, long/short example, return vs. SPY, basic and advanced statistics
- My positions: risk figures for long and short positions
- Portfolio test: up to 25 holdings, correlation, stress tests, CSV export
- Monte Carlo scenarios and a moving-average backtest

No accounts, database or brokerage connection. Each browser session is independent.

## Files
`app.py` (interface), `analytics.py` (data and math), `ticker_search.py` (search box), `requirements.txt`, `companies.csv` (search list built from the public rreichel3/US-Stock-Symbols data plus common funds), `.streamlit/config.toml` (dark theme).

## Methodology
Each tab has a "Methodology & Formulas" section describing its calculations.

## Limitations
- Data comes from yfinance, an unofficial Yahoo Finance library. It can be delayed, missing, wrong or rate-limited. Data is cached for 15 minutes.
- Competition platforms may differ in prices, fees and trading rules.
- Backtests ignore taxes and slippage. Simulations assume constant volatility.
- Values are shown with a dollar sign; non-US listings may use another currency.
- Capacity for 60 simultaneous users has not been load-tested.

## Run
    pip install -r requirements.txt
    streamlit run app.py
