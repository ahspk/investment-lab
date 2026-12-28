# Investment Lab

An educational Streamlit app for exploring stocks and positions in simulated investing competitions.

**Educational Simulation Only:** Built for learning and paper-trading simulations. Nothing on this site constitutes financial, investment, or trading advice. Past performance and statistical simulations do not guarantee future results.

## Features
- Search by company name or ticker
- Simple and Advanced versions
- Stock stats: price, next earnings date, return vs. SPY, risk and quant measures
- Position size: what different portfolio shares mean in dollars of risk, and overlap with your positions
- My positions: risk figures for long and short positions
- Monte Carlo scenarios

The app shows numbers and definitions. It does not say what to buy, hold or sell.

No accounts, database or brokerage connection. Each browser session is independent.

## Files
`app.py` (interface), `analytics.py` (data and math), `ticker_search.py` (search box), `requirements.txt`, `companies.csv` (search list built from the public rreichel3/US-Stock-Symbols data plus common funds), `.streamlit/config.toml` (dark theme).

## Methodology
Each tab has a "Methodology & Formulas" section describing its calculations.

## Limitations
- Data comes from yfinance, an unofficial Yahoo Finance library. It can be delayed, missing, wrong or rate-limited. Data is cached for 15 minutes.
- Competition platforms may differ in prices, fees and trading rules.
- Simulations assume constant volatility.
- Values are shown with a dollar sign; non-US listings may use another currency.
- Capacity for 60 simultaneous users has not been load-tested.

## Run
    pip install -r requirements.txt
    streamlit run app.py
