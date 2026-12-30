"""Market data and financial calculations (no user interface code)."""
import datetime as dt
import re

import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf
from scipy import stats

DAYS = 252
RISK_FREE = 0.042
OFFSETS = {"1M": {"months": 1}, "3M": {"months": 3}, "5M": {"months": 5},
           "6M": {"months": 6}, "1Y": {"years": 1}, "3Y": {"years": 3}, "5Y": {"years": 5}}


class DataError(Exception):
    pass


def valid_ticker(ticker: str) -> bool:
    return bool(re.fullmatch(r"\^?[A-Z0-9][A-Z0-9.\-=]{0,14}", ticker))


@st.cache_data(ttl=900, max_entries=120, show_spinner="Loading market data…")
def get_data(ticker: str):
    """All available daily prices, plus the fetch time. Failures are not cached.

    High, Low and Close are adjusted for dividends and splits (used for statistics).
    Price, Open, DayHigh and DayLow are adjusted for splits only (what quote pages show).
    """
    message = f"No data for {ticker}. Check the symbol, or try again later."
    if not valid_ticker(ticker):
        raise DataError("That does not look like a ticker symbol.")
    try:
        # Ticker.history is used because yf.download shares state between threads.
        df = yf.Ticker(ticker).history(period="max", auto_adjust=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df[df["Close"] > 0]
        ratio = (df["Adj Close"] / df["Close"]).fillna(1.0) if "Adj Close" in df else 1.0
        dividends = df["Dividends"] if "Dividends" in df else 0.0
        df = pd.DataFrame({"High": df["High"] * ratio, "Low": df["Low"] * ratio, "Close": df["Close"] * ratio,
                           "Volume": df["Volume"], "Price": df["Close"], "Open": df["Open"],
                           "DayHigh": df["High"], "DayLow": df["Low"], "Dividends": dividends})
        df = df[df["Close"] > 0]
        index = pd.to_datetime(df.index)
        if index.tz is not None:
            index = index.tz_localize(None)  # keep the exchange's calendar date
        df.index = index.normalize()
        df = df[~df.index.duplicated(keep="last")]
    except Exception as exc:
        raise DataError(message) from exc
    if len(df) < 2:
        raise DataError(message)
    return df, dt.datetime.now(dt.timezone.utc)


@st.cache_data(ttl=900, max_entries=300, show_spinner=False)
def _calendar(ticker: str):
    return yf.Ticker(ticker).calendar


def next_earnings(ticker: str):
    """Next earnings date, or None if unknown."""
    today = dt.date.today()
    try:
        dates = (_calendar(ticker) or {}).get("Earnings Date") or []
        found = min((d for d in dates if d >= today), default=None)
        if found:
            return found
    except Exception:
        pass
    try:  # second source, for when Yahoo refuses the first request
        return min((t.date() for t in _earnings_table(ticker).index if t.date() >= today), default=None)
    except Exception:
        return None


@st.cache_data(ttl=900, max_entries=120, show_spinner=False)
def _intraday(ticker: str):
    df = yf.Ticker(ticker).history(period="5d", interval="5m", auto_adjust=False)
    return df["Close"].dropna()


def intraday(ticker: str):
    """Five days of 5-minute prices in the exchange's own time zone, or None."""
    try:
        prices = _intraday(ticker)
        return prices if len(prices) > 1 else None
    except Exception:
        return None


@st.cache_data(ttl=900, max_entries=300, show_spinner=False)
def _info(ticker: str):
    info = yf.Ticker(ticker).info
    if not info.get("quoteType"):
        raise DataError("No company details.")
    return {k: info.get(k) for k in ("longName", "shortName", "marketCap", "trailingPE", "currency")}


def company(ticker: str):
    """Name, market cap, P/E and currency. Empty if Yahoo does not answer."""
    try:
        return _info(ticker)
    except Exception:
        return {}


def quote_basics(data):
    """Figures for the line under the chart, from the daily prices."""
    year = data.loc[data.index > data.index[-1] - pd.DateOffset(years=1)]
    last = data.iloc[-1]
    return {"open": last["Open"], "high": last["DayHigh"], "low": last["DayLow"],
            "year_high": year["DayHigh"].max(), "year_low": year["DayLow"].min(),
            "yield": year["Dividends"].sum() / last["Price"]}


def window(data, period: str):
    """Slice to a time range, starting from the last close on or before the cutoff."""
    end = data.index[-1]
    if period == "YTD":
        cutoff = pd.Timestamp(end.year - 1, 12, 31)
    else:
        cutoff = end - pd.DateOffset(**OFFSETS[period])
    before = data.index[data.index <= cutoff]
    return data.loc[before[-1] if len(before) else data.index[0]:]


def returns(v):
    return v.pct_change().dropna()


def _divide(top, bottom):
    return top / bottom if bottom and np.isfinite(bottom) and abs(bottom) > 1e-12 else np.nan


def total_return(v):
    return v.iloc[-1] / v.iloc[0] - 1


def volatility(v):
    return returns(v).std() * np.sqrt(DAYS)


def max_drawdown(v):
    return (v / v.cummax() - 1).min()


def beta(asset, market):
    r = returns(pd.concat([asset, market], axis=1, sort=True).dropna())
    return _divide(r.iloc[:, 0].cov(r.iloc[:, 1]), r.iloc[:, 1].var())


def sharpe(v, rf=RISK_FREE):
    r = returns(v)
    return _divide(r.mean() * DAYS - rf, r.std() * np.sqrt(DAYS))


def sortino(v, rf=RISK_FREE):
    r = returns(v)
    down = np.sqrt((np.minimum(r - rf / DAYS, 0) ** 2).mean())
    return _divide(r.mean() * DAYS - rf, down * np.sqrt(DAYS))


def calmar(v):
    return _divide(returns(v).mean() * DAYS, abs(max_drawdown(v)))


def var_es(v, level=0.05):
    """Historical one-day Value at Risk and Expected Shortfall, as returns."""
    r = returns(v)
    cut = r.quantile(level)
    return cut, r[r <= cut].mean()


def alpha_r2(asset, market, rf=RISK_FREE):
    r = returns(pd.concat([asset, market], axis=1, sort=True).dropna())
    y, x = r.iloc[:, 0], r.iloc[:, 1]
    b = _divide(y.cov(x), x.var())
    alpha = ((y.mean() - rf / DAYS) - b * (x.mean() - rf / DAYS)) * DAYS
    return alpha, y.corr(x) ** 2


def rsi(v, days=14):
    d = v.diff().dropna()
    up = d.clip(lower=0).ewm(alpha=1 / days, adjust=False).mean().iloc[-1]
    down = (-d.clip(upper=0)).ewm(alpha=1 / days, adjust=False).mean().iloc[-1]
    return 100 * _divide(up, up + down)


def macd(v):
    return (v.ewm(span=12, adjust=False).mean() - v.ewm(span=26, adjust=False).mean()).iloc[-1]


def bollinger_position(v, days=20):
    if len(v) < days:
        return np.nan
    tail = v.tail(days)
    spread = tail.std(ddof=0)
    return _divide(v.iloc[-1] - (tail.mean() - 2 * spread), 4 * spread)


def vs_average(v, days=50):
    return v.iloc[-1] / v.tail(days).mean() - 1 if len(v) >= days else np.nan


def average_true_range(df, days=14):
    prior = df["Close"].shift()
    ranges = pd.concat([df["High"] - df["Low"], (df["High"] - prior).abs(),
                        (df["Low"] - prior).abs()], axis=1).max(axis=1)
    return ranges.tail(days).mean()


def relative_volume(df, days=20):
    earlier = df["Volume"].iloc[-days - 1:-1]
    return _divide(df["Volume"].iloc[-1], earlier.mean()) if len(earlier) else np.nan


def monte_carlo(prices, days, paths, custom_return=None, seed=42):
    """Geometric Brownian Motion using up to 3 years of daily data."""
    history = window(prices, "3Y")
    log_r = np.log(history / history.shift()).dropna()
    if len(log_r) < 60:
        raise DataError("At least 60 trading days of history are needed.")
    sigma = log_r.std() * np.sqrt(DAYS)
    if custom_return is None:
        mu = log_r.mean() * DAYS + 0.5 * sigma**2
    else:
        mu = np.log1p(custom_return)  # the AVERAGE path grows by this much per year
    step = 1 / DAYS
    z = stats.norm.rvs(size=(days, paths), random_state=seed)
    moves = (mu - 0.5 * sigma**2) * step + sigma * np.sqrt(step) * z
    sims = history.iloc[-1] * np.exp(np.vstack([np.zeros(paths), moves.cumsum(axis=0)]))
    return sims, mu, sigma, history


# ---------- what moves it ----------
def link(close, other):
    """Average move when `other` moves 1, and the correlation, over the past year of daily returns."""
    both = window(pd.concat([close.rename("a"), other.rename("b")], axis=1, sort=True).dropna(), "1Y")
    r = returns(both)
    if len(r) < 60:
        return np.nan, np.nan
    return _divide(r["a"].cov(r["b"]), r["b"].var()), r["a"].corr(r["b"])


@st.cache_data(ttl=3600, max_entries=300, show_spinner=False)
def _earnings_table(ticker: str):
    table = yf.Ticker(ticker).get_earnings_dates(limit=16)
    if table is None or table.empty:
        raise DataError("No earnings dates.")
    return table


def earnings_reactions(ticker: str, close, count=8):
    """Price change on the first trading day that could react to each past report, oldest first.

    A report at or after 4 PM New York time counts for the next trading day. Reports with no
    time of day are left out, because the reaction day would be a guess.
    """
    try:
        table = _earnings_table(ticker)
        when = table.index[table["Reported EPS"].notna()].tz_convert("America/New_York")
    except Exception:
        return pd.Series(dtype=float)
    daily, moves = close.pct_change(), {}
    for t in when:
        if t.hour == 0:
            continue
        day = t.tz_localize(None).normalize()
        after = daily.index[daily.index > day] if t.hour >= 16 else daily.index[daily.index >= day]
        if len(after) and (after[0] - day).days <= 5 and np.isfinite(daily[after[0]]):
            moves[after[0]] = daily[after[0]]
    return pd.Series(moves, dtype=float).sort_index().tail(count)


def biggest_days(close, market, earnings_days, count=5):
    """Largest one-day moves of the past year, with a rough split between market and company."""
    both = window(pd.concat([close.rename("a"), market.rename("m")], axis=1, sort=True).dropna(), "1Y")
    r = returns(both)
    b = _divide(r["a"].cov(r["m"]), r["m"].var())
    rows = []
    for day in r["a"].abs().sort_values(ascending=False).index[:count]:
        move, market_move = r.at[day, "a"], r.at[day, "m"]
        share = _divide(b * market_move, move)
        if day in earnings_days:
            source = "Earnings day"
        elif not np.isfinite(share):
            source = "N/A"
        else:
            source = "Mostly the market" if share > 0.6 else "Mostly the company" if share < 0.4 else "A mix of both"
        rows.append((day, move, market_move, source))
    return rows


# ---------- market crashes ----------
CRASH_NAMES = {1998: "1998 debt crisis", 2002: "Dot-com crash", 2009: "Financial crisis", 2011: "2011 debt scare", 2018: "Late 2018 fall",
               2020: "COVID crash", 2022: "2022 decline", 2025: "2025 tariff fall"}


def market_falls(market, size=0.15):
    """Every fall of at least `size` in SPY: (name, peak day, lowest day, recovery day or None)."""
    high = market.cummax()
    under = market < high
    falls = []
    for _, spell in market[under].groupby((~under).cumsum()[under]):
        peak = market.index[market.index.get_loc(spell.index[0]) - 1]
        if spell.min() / market[peak] - 1 > -size:
            continue
        low = spell.idxmin()
        later = market.index[market.index > spell.index[-1]]
        falls.append((CRASH_NAMES.get(low.year, f"Fall of {low:%b %Y}"), peak, low, later[0] if len(later) else None))
    return falls


def crash_result(close, peak, low):
    """How one stock did from the market's high to its low, or None if it did not trade yet."""
    before = close[close.index <= peak]
    if before.empty or (peak - before.index[-1]).days > 7:
        return None
    start = before.iloc[-1]
    change = close[close.index <= low].iloc[-1] / start - 1
    after = close[close.index > low]
    back = after.index[after >= start]
    return {"change": change, "back": back[0] if len(back) else None}


# ---------- what stands out ----------
def stand_out(data, earnings_day=None):
    """Plain facts about measurements that are unusual for this stock. No signal, no advice."""
    close, price, basics = data["Close"], data["Price"].iloc[-1], quote_basics(data)
    facts = []
    if len(data) < 252:
        facts.append("It has less than a year of price history, so its measurements are less reliable.")
    if len(data) >= 200:
        if price >= basics["year_high"] * 0.97:
            facts.append(f"The price is within 3% of its 52-week high ({basics['year_high']:,.2f}).")
        elif price <= basics["year_low"] * 1.03:
            facts.append(f"The price is within 3% of its 52-week low ({basics['year_low']:,.2f}).")
    speed = rsi(close.tail(260)) if len(close) >= 30 else np.nan
    if speed >= 70:
        facts.append(f"It has risen unusually fast lately (RSI {speed:.0f}). Past fast rises have both continued and reversed.")
    elif speed <= 30:
        facts.append(f"It has fallen unusually fast lately (RSI {speed:.0f}). Past fast falls have both continued and reversed.")
    if len(close) >= 252:
        gaps = (close / close.rolling(50).mean() - 1).dropna().tail(252)
        rank = (gaps < gaps.iloc[-1]).mean()
        if rank >= 0.95 or rank <= 0.05:
            side = "above" if gaps.iloc[-1] > 0 else "below"
            facts.append(f"It is {abs(gaps.iloc[-1]):.1%} {side} its 50-day average, near the edge of its range for the past year.")
        r = returns(close.tail(253))
        ratio = _divide(r.tail(21).std(), r.std())
        if ratio >= 1.5:
            facts.append(f"The past month has been about {ratio:.1f} times as bumpy as its usual month this year.")
        elif ratio <= 0.6:
            facts.append("The past month has been much calmer than its usual month this year.")
    volume = relative_volume(data)
    if volume >= 2:
        facts.append(f"Trading was {volume:.1f} times its recent average on the latest day.")
    if earnings_day:
        days = (earnings_day - dt.date.today()).days
        if days <= 21:
            facts.append(f"It is due to report earnings in {days} day{'' if days == 1 else 's'}. Prices can jump either way.")
    return facts
