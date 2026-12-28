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
           "6M": {"months": 6}, "1Y": {"years": 1}, "3Y": {"years": 3}}


class DataError(Exception):
    pass


def valid_ticker(ticker: str) -> bool:
    return bool(re.fullmatch(r"\^?[A-Z0-9][A-Z0-9.\-=]{0,14}", ticker))


@st.cache_data(ttl=900, max_entries=300, show_spinner="Loading market data…")
def get_data(ticker: str):
    """Ten years of adjusted daily prices, plus the fetch time. Failures are not cached."""
    message = f"No data for {ticker}. Check the symbol, or try again later."
    if not valid_ticker(ticker):
        raise DataError("That does not look like a ticker symbol.")
    try:
        # Ticker.history is used because yf.download shares state between threads.
        df = yf.Ticker(ticker).history(period="10y", auto_adjust=True)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df[["High", "Low", "Close", "Volume"]].dropna(subset=["Close"])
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
    try:
        dates = (_calendar(ticker) or {}).get("Earnings Date") or []
        today = dt.date.today()
        return min((d for d in dates if d >= today), default=None)
    except Exception:
        return None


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


def position_stats(close, spy, side, shares):
    """Past-year risk figures for one long or short position, in dollars."""
    both = window(pd.concat([close.rename("a"), spy.rename("m")], axis=1, sort=True).dropna(), "1Y")
    r = returns(both["a"])
    value = shares * close.iloc[-1]
    enough = len(r) >= 20
    bad = (r.quantile(0.05) if side == "Long" else -r.quantile(0.95)) if enough else np.nan
    vol = volatility(both["a"]) if enough else np.nan
    return {"value": value, "vol": vol, "beta": beta(both["a"], both["m"]) if enough else np.nan,
            "bad_day": min(bad, 0) * value if enough else np.nan,
            "swing": vol * np.sqrt(0.5) * value, "rsi": rsi(close)}


def normalize_weights(weights):
    """Scale to exactly 100 (two decimals). All zeros becomes an even split."""
    if not weights:
        return []
    total = sum(weights)
    base = weights if total > 0 else [1] * len(weights)
    out = [round(w * 100 / sum(base), 2) for w in base]
    biggest = out.index(max(out))
    out[biggest] = round(out[biggest] + 100 - sum(out), 2)
    return out


def portfolio_value(prices: pd.DataFrame, weights, capital=100_000):
    """Buy once at the start, then let the weights drift."""
    return capital * (prices / prices.iloc[0]).mul(weights, axis=1).sum(axis=1)


def correlation(prices: pd.DataFrame):
    corr = returns(prices).corr()
    return corr, np.nanmean(corr.values[np.triu_indices_from(corr.values, k=1)])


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


def backtest(prices, period, fast, slow, fee=0.0, capital=10_000):
    """SMA crossover. A signal at one close is traded at the NEXT close; cash earns 0%."""
    signal = (prices.rolling(fast).mean() > prices.rolling(slow).mean()).astype(float)
    p = window(prices, period)
    position = signal.shift(1).fillna(0).loc[p.index]  # holding after each close
    changes = position.diff().fillna(position.iloc[0])
    daily = p.pct_change().fillna(0)
    held = position.shift(1).fillna(0)
    strategy = capital * ((1 + daily * held) * (1 - fee * changes.abs())).cumprod()
    hold = capital * (1 - fee) * p / p.iloc[0]
    return p, hold, strategy, changes


# ---------- rule signal ----------
def rule_signal(close, side=None):
    """A fixed trend rule. Returns (action, reasons); action is Move in, Hold, Move out or None.

    side is None (not held), "Long" or "Short".
    """
    if len(close) < 64:
        return None, ["Not enough price history (about 3 months is needed)."]
    gap50 = vs_average(close, 50)
    cross = close.tail(20).mean() / close.tail(50).mean() - 1
    quarter = close.iloc[-1] / close.iloc[-64] - 1
    checks = [(gap50, 0.05, f"Price is {abs(gap50):.1%} {'above' if gap50 >= 0 else 'below'} its 50-day average"),
              (cross, 0.03, f"20-day average is {abs(cross):.1%} {'above' if cross >= 0 else 'below'} the 50-day average"),
              (quarter, 0.15, f"Price {'rose' if quarter >= 0 else 'fell'} {abs(quarter):.1%} over about 3 months")]
    score = sum(int(value >= limit) - int(value <= -limit) for value, limit, _ in checks)
    reasons = [f"{text} ({'strong' if abs(value) >= limit else 'not extreme'})." for value, limit, text in checks]
    direction = 1 if score >= 2 else -1 if score <= -2 else 0
    strength = rsi(close)
    if (direction == 1 and strength >= 75) or (direction == -1 and strength <= 25):
        reasons.append(f"But RSI is {strength:.0f}: the move is already very stretched, so the rule says hold.")
        direction = 0
    if side == "Short":
        direction = -direction
    return {1: "Move in", 0: "Hold", -1: "Move out"}[direction], reasons
