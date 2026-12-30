# Investment Lab

An educational Streamlit app that helps people in simulated investing competitions understand one stock at a time.

**Educational Simulation Only:** Built for learning and paper-trading simulations. Nothing on this site constitutes financial, investment, or trading advice. Past performance and statistical simulations do not guarantee future results.

## Features
- Search by company name or ticker; every tab looks at the one stock you pick
- Simple and Advanced versions
- Stock: price chart (hover for a price, drag to measure a change), key figures, what stands out, risk and quant measures
- What moves it: links to the market, oil, bonds and the dollar, past earnings reactions, biggest days
- Market crashes: how the stock did each time SPY fell 15% or more
- Monte Carlo scenarios

The app shows numbers and definitions. It does not say what to buy, hold or sell.

No accounts, database or brokerage connection. Each browser session is independent.

## Files
`app.py` (interface), `analytics.py` (data and math), `ticker_search.py` (search box), `price_chart.py` (price chart), `requirements.txt`, `companies.csv` (search list built from the public rreichel3/US-Stock-Symbols data plus common funds), `.streamlit/config.toml` (dark theme).

## Methodology
Each tab has a "Methodology & Formulas" section describing its calculations.

## Limitations
- Data comes from yfinance, an unofficial Yahoo Finance library. It can be delayed, missing, wrong or rate-limited. Data is cached for 15 minutes.
- Competition platforms may differ in prices, fees and trading rules.
- Past earnings dates and company details come from separate Yahoo pages and may be unavailable at times.
- Simulations assume constant volatility.
- Values are shown with a dollar sign; non-US listings may use another currency.
- Capacity for 60 simultaneous users has not been load-tested.

## Run
    pip install -r requirements.txt
    streamlit run app.py
