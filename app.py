"""Investment Lab: Streamlit interface."""
import html
import math

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import analytics as a
import ticker_search

DISCLAIMER = ("Educational Simulation Only: Built for learning and paper-trading simulations. "
              "Nothing on this site constitutes financial, investment, or trading advice. "
              "Past performance and statistical simulations do not guarantee future results.")

INFO = {
    "At your chosen size": "Dollar figures for the share of your portfolio you typed in.",
    "Sizes that match your loss limit": "Arithmetic on your own limit: the sizes at which past moves would have cost that much. Not a recommendation.",
    "Compare sizes": "The same risk figures at several shares of your portfolio.",
    "Overlap with your positions": "How closely this stock has moved with the stocks you entered in My positions.",
    "Portfolio value": "The total value of your competition account.",
    "Share of portfolio (%)": "How much of your account you would put into this one stock.",
    "Your loss limit for this stock (% of portfolio)": "Your own choice: how much of your whole account you could accept losing on this stock. 2 is only a starting example.",
    "Latest price": "The most recent price available. It may be delayed.",
    "Whole shares": "How many full shares that size buys or shorts.",
    "Position value": "Whole shares times the latest price.",
    "10% price move": "What you gain or lose if the price moves 10%.",
    "Worst stretch, past year": "What this position would have lost in its worst run of the past year: a fall from a high (long) or a rise from a low (short).",
    "Swing vs. portfolio": "The typical 6-month swing as a share of your whole account.",
    "Your limit in dollars": "Your loss limit turned into dollars.",
    "Size by typical swing": "The share of your account where a typical 6-month swing equals your limit. 100% means even all of it stayed within the limit.",
    "Size by worst stretch": "The share of your account where a repeat of the past year's worst stretch equals your limit.",
    "Size": "Share of your account.",
    "Version": "Simple shows the basics. Advanced shows every statistic and setting.",
    # inputs
    "Ticker": "Type a company name or its short code (ticker), then pick from the list. US-listed symbols work best.",
    "Time range": "How far back the chart and statistics look.",
    "Side": "Long gains when the price rises. Short gains when it falls.",
    "Shares": "How many shares you hold or have shorted.",
    "Horizon": "How far ahead to simulate.",
    "Paths": "How many random futures to create.",
    "Use Custom Expected Return Assumption": "Replace the stock's past average growth with your own guess.",
    "Average yearly growth (%)": "Your guess for the average yearly gain across all simulated futures.",
    # quote page
    "Data as of": "The date of the latest price and when it was loaded. Prices may be delayed and differ from the competition site.",
    "Next earnings date": "When the company next reports results. Prices can jump then. Dates can change. Funds have none.",
    "Return vs. SPY": "Percent gain or loss over time, next to SPY, a fund that follows the S&P 500.",
    "Performance and risk": "What happened in the past, and how rough it was.",
    "Trend and trading activity": "Measurements of recent price movement and trading.",
    "Total return": "Percent gain or loss over the time range.",
    "Volatility": "Typical price swing, scaled to one year. Higher means a bumpier ride.",
    "Max drawdown": "The biggest fall from a high to a later low. $1,000 falling to $800 is 20%.",
    "Beta": "Typical move when SPY moves 1. Above 1 has moved more than the market.",
    "Sharpe ratio": "Return above the risk-free rate for each unit of volatility.",
    "Sortino ratio": "Like Sharpe, but only downward swings count as risk.",
    "Calmar ratio": "Yearly-scaled average return divided by max drawdown.",
    "Daily VaR (95%)": "On 95% of past days, the one-day result was better than this. Not a worst case.",
    "Expected shortfall": "The average one-day return on the worst 5% of past days.",
    "Alpha": "Yearly-scaled return beyond what beta to SPY accounts for. Very noisy over short periods.",
    "R-squared": "Share of daily movement that lines up with SPY, from 0 to 1.",
    "Skew": "Below 0: large drops have been more stretched out than large jumps.",
    "Kurtosis": "Above 0 means more extreme days than a normal bell curve.",
    "6-month typical swing": "Volatility scaled to six months. Real moves can be much larger.",
    "RSI (14-day)": "Compares recent gains with recent losses, 0 to 100. 50 means about equal.",
    "MACD": "12-day average price minus 26-day average, weighted toward recent days.",
    "Bollinger position": "0 is the lower band and 1 the upper band around the 20-day average.",
    "vs. 50-day average": "How far the latest price is from its 50-day average.",
    "Average true range": "Typical daily high-to-low movement in dollars over 14 days.",
    "Relative volume": "Latest day's shares traded compared with the prior 20-day average. Low early in a trading day.",
    # positions
    "Stats for each position": "Based on the past year. Nothing is saved after you close the page.",
    "Position": "The ticker you entered.",
    "Price": "Latest available price per share.",
    "Value now": "Shares times the latest price.",
    "Share of total": "This position compared with all positions added together.",
    "Bad day (95%)": "On 95% of past days, this position lost less than this. Not a worst case.",
    "6-month swing": "Typical up or down range in dollars. Moves can be larger.",
    "What stands out": "Facts about your positions, not instructions.",
    "Total size": "All long and short positions added together.",
    "Long minus short": "Value of longs minus value of shorts.",
    # positions overlap and simulation
    "Correlation": "How closely two prices have moved together, from -1 (opposite) to 1 (in step).",
    "Simulated prices": "Possible paths based on past behavior. Not a forecast.",
    "Median price": "The middle result: half of simulations ended higher and half lower.",
    "10th–90th range": "The middle 80% of simulated ending prices.",
    "Chance above start": "Share of simulations ending above the starting price. Not a real-world promise.",
}

CSS = """<style>
.panel{background:#161b22;border:1px solid #2a313c;border-radius:6px;padding:14px;color:#e8edf3}
.panel p,.panel ul{margin:6px 0}
.h{font-size:1.15rem;font-weight:700;margin:8px 0 2px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));column-gap:24px}
.stat{display:flex;justify-content:space-between;align-items:center;gap:8px;border-bottom:1px solid #2a313c;min-height:44px}
.lab{position:relative;font-size:.9rem}
.i{cursor:help;color:#4da3ff;padding:6px 8px;display:inline-block}
.tip{display:none;position:absolute;left:0;top:100%;width:min(240px,70vw);z-index:1000;background:#2b3a55;color:#fff;border-radius:6px;padding:10px;font-size:.82rem;font-weight:400;line-height:1.35;text-align:left;white-space:normal;pointer-events:none}
.i:hover+.tip,.i:focus+.tip{display:block}
.price{font-size:2.3rem;font-weight:700}
.scroll{overflow-x:auto;padding-bottom:130px;margin-bottom:-110px}
.scroll table{border-collapse:collapse;width:100%;min-width:820px}
.scroll td,.scroll th{border-bottom:1px solid #2a313c;padding:8px;text-align:left;font-size:.9rem}
.scroll th:nth-last-child(-n+4) .tip{left:auto;right:0}
.stColumn:last-child:not(:first-child) .tip{left:auto;right:0}
@media (max-width:640px){.lab .tip,.scroll th .tip,.stColumn:last-child .tip{position:fixed;left:12px;right:12px;top:auto;bottom:12px;width:auto}}
</style>"""

st.set_page_config(page_title="Investment Lab", layout="wide")
st.html(CSS)
st.title("Investment Lab")
st.warning(DISCLAIMER)
ticker_search.load_symbols()


# ---------- small display helpers ----------
def ok(x):
    return x is not None and math.isfinite(float(x))


def pct(x):
    return f"{x:.2%}" if ok(x) else "N/A"


def num(x, digits=2):
    return f"{x:.{digits}f}" if ok(x) else "N/A"


def money(x, signed=False):
    if not ok(x):
        return "N/A"
    sign = "-" if x < 0 else ("+" if signed else "")
    return f"{sign}${abs(x):,.2f}"


def tag(label, key=None):
    """A label followed by its info icon (hover, or tap on a phone)."""
    text = html.escape(INFO[key or label])
    return (f'<span class="lab">{html.escape(label)}<span class="i" tabindex="0" '
            f'aria-label="About {html.escape(label)}: {text}">ⓘ</span><span class="tip">{text}</span></span>')


def field(widget, label, *args, info=None, **kwargs):
    st.html(tag(label, info))
    kwargs.setdefault("persist_state", "session")
    return widget(label, *args, label_visibility="collapsed", **kwargs)


def heading(label):
    st.html(f'<div class="h">{tag(label)}</div>')


def stats(items):
    st.html('<div class="grid">' + "".join(
        f'<div class="stat">{tag(n)}<b>{v}</b></div>' for n, v in items) + "</div>")


def panel(title, body):
    st.html(f'<div class="panel"><div class="h">{title}</div>{body}</div>')


def ticker_box(key, info="Ticker", label="Ticker"):
    st.html(tag(label, info))
    return ticker_search.ticker_input(label, key)


def load(ticker):
    """Return (data, fetch time), or None after showing a friendly message."""
    try:
        return a.get_data(ticker)
    except a.DataError as e:
        st.error(str(e).replace("$", r"\$"))
        return None


def stale_note(ticker, data):
    age = (pd.Timestamp.today().normalize() - data.index[-1]).days
    if age > 7:
        st.warning(f"The latest price for {ticker} is {age} days old. It may no longer trade.")


def chart(figure, ytitle):
    figure.update_layout(template="plotly_dark", paper_bgcolor="#161b22", plot_bgcolor="#161b22",
                         yaxis_title=ytitle, hovermode="x unified", margin=dict(l=10, r=10, t=30, b=10),
                         legend=dict(orientation="h", y=1.12))
    st.plotly_chart(figure, width="stretch", theme=None)


def is_advanced():
    return st.session_state.get("version") == "Advanced"


def lines(series, ytitle):
    colors = ["#4da3ff", "#ffb347"]
    chart(go.Figure([go.Scatter(x=s.index, y=s, name=n, line=dict(color=colors[i]))
                     for i, (n, s) in enumerate(series.items())]), ytitle)


def closing(method):
    with st.expander("Methodology & Formulas"):
        st.markdown(method)
    st.caption(DISCLAIMER)


# ---------- tab 1: quote and analysis ----------
def quote_tab():
    left, right = st.columns(2)
    with left:
        ticker = ticker_box("q_ticker")
    with right:
        period = field(st.selectbox, "Time range", ["1M", "3M", "5M", "6M", "YTD", "1Y"], index=3, key="q_range")
    if not ticker:
        return st.info("Type a ticker symbol to begin.")
    loaded, market = load(ticker), load("SPY")
    if not loaded or not market:
        return
    data, fetched = loaded
    close = data["Close"]
    last, change = close.iloc[-1], close.iloc[-1] - close.iloc[-2]
    color = "#4cd38a" if change >= 0 else "#ff7b72"
    stale_note(ticker, data)
    st.html(f'<div><b>{html.escape(ticker)}</b><div class="price">{money(last)} '
            f'<span style="font-size:1.2rem;color:{color}">{money(change, True)} '
            f'({change / close.iloc[-2]:+.2%})</span></div></div>')
    earnings = a.next_earnings(ticker)
    stats([("Data as of", f"{data.index[-1]:%b %d, %Y} (loaded {fetched:%H:%M} UTC)"),
           ("Next earnings date", f"{earnings:%b %d, %Y}" if earnings else "Unavailable")])

    both = a.window(pd.concat([close.rename("a"), market[0]["Close"].rename("m")], axis=1, sort=True).dropna(), period)
    if len(both) < 10:
        return st.info("There is not enough history to calculate statistics for this time range.")
    p, m = both["a"], both["m"]
    heading("Return vs. SPY")
    st.caption(f"Data from {p.index[0]:%b %d, %Y} to {p.index[-1]:%b %d, %Y}")
    lines({ticker: (p / p.iloc[0] - 1) * 100,
           "S&P 500 (SPY)" if ticker != "SPY" else "Benchmark": (m / m.iloc[0] - 1) * 100}, "Return (%)")

    if not is_advanced():
        heading("Performance and risk")
        stats([("Total return", pct(a.total_return(p))), ("Volatility", pct(a.volatility(p))),
               ("Max drawdown", pct(a.max_drawdown(p))),
               ("6-month typical swing", "±" + pct(a.volatility(p) * np.sqrt(0.5)))])
        st.caption("Switch to Advanced at the top for more statistics.")
        return
    var, es = a.var_es(p)
    alpha, r2 = a.alpha_r2(p, m)
    r = a.returns(p)
    vol = a.volatility(p)
    heading("Performance and risk")
    stats([("Total return", pct(a.total_return(p))), ("Volatility", pct(vol)),
           ("Max drawdown", pct(a.max_drawdown(p))), ("Beta", num(a.beta(p, m)))])
    with st.expander("More advanced"):
        stats([("Sharpe ratio", num(a.sharpe(p))), ("Sortino ratio", num(a.sortino(p))),
               ("Calmar ratio", num(a.calmar(p))), ("Daily VaR (95%)", pct(var)),
               ("Expected shortfall", pct(es)), ("Alpha", pct(alpha)), ("R-squared", num(r2)),
               ("Skew", num(r.skew())), ("Kurtosis", num(r.kurt())),
               ("6-month typical swing", "±" + pct(vol * np.sqrt(0.5)))])
        st.caption("Ratios use a 4.2% risk-free rate. Short time ranges make these numbers less reliable.")
    heading("Trend and trading activity")
    volume = a.relative_volume(data)
    stats([("RSI (14-day)", num(a.rsi(close), 0)), ("MACD", num(a.macd(close))),
           ("Bollinger position", num(a.bollinger_position(close))),
           ("vs. 50-day average", pct(a.vs_average(close))),
           ("Average true range", money(a.average_true_range(data))),
           ("Relative volume", f"{volume:.2f}×" if ok(volume) else "N/A")])


# ---------- tab 2: my positions ----------
def add_row(counter, limit):
    st.session_state[counter] = min(st.session_state[counter] + 1, limit)


def positions_tab():
    panel("Long and short, in plain words",
          "<p><b>Long</b> is ordinary buying: you buy first and sell later. You gain if the price goes up.</p>"
          "<p><b>Short</b> is the reverse: you borrow shares, sell them now, and must buy them back later. "
          "You gain if the price goes <b>down</b>.</p>"
          "<p>Example: short 1 share at $50. Buy it back at $40 and you gain $10. Buy it back at $70 and you "
          "lose $20. A price can keep rising, so the loss has no fixed limit. Fees are not included.</p>")
    st.session_state.setdefault("n_pos", 2)
    entries = []
    for i in range(st.session_state.n_pos):
        c1, c2, c3 = st.columns(3)
        with c1:
            ticker = ticker_box(f"m_t{i}", label=f"Ticker {i + 1}")
        with c2:
            side = field(st.selectbox, f"Side {i + 1}", ["Long", "Short"], key=f"m_s{i}", info="Side")
        with c3:
            shares = field(st.number_input, f"Shares {i + 1}", 0, 10_000_000, 0, 1, key=f"m_n{i}", info="Shares")
        if ticker and shares > 0:
            entries.append((ticker, side, shares))
        elif ticker:
            st.caption(f"Enter the number of shares for position {i + 1} to see its stats.")
    st.button("Add position", on_click=add_row, args=("n_pos", 25), key="add_pos")
    if not entries:
        return st.info("Enter a ticker and a number of shares.")
    market = load("SPY")
    if not market:
        return
    rows = []
    for ticker, side, shares in entries:
        loaded = load(ticker)
        if loaded:
            stale_note(ticker, loaded[0])
            row = a.position_stats(loaded[0]["Close"], market[0]["Close"], side, shares)
            row.update(ticker=ticker, side=side, shares=shares, price=loaded[0]["Close"].iloc[-1])
            rows.append(row)
    if not rows:
        return
    gross = sum(r["value"] for r in rows)
    net = sum(r["value"] * (1 if r["side"] == "Long" else -1) for r in rows)
    table = [{"Position": html.escape(r["ticker"]), "Side": r["side"],
              "Shares": f"{r['shares']:,}", "Price": money(r["price"]), "Value now": money(r["value"]),
              "Share of total": pct(r["value"] / gross), "Volatility": pct(r["vol"]), "Beta": num(r["beta"]),
              "Bad day (95%)": money(r["bad_day"]), "6-month swing": "±" + money(r["swing"]),
              "RSI (14-day)": num(r["rsi"], 0)} for r in rows]
    heads = list(table[0]) if is_advanced() else ["Position", "Side", "Shares", "Value now", "Share of total", "6-month swing"]
    body = "".join("<tr>" + "".join(f"<td>{row[h]}</td>" for h in heads) + "</tr>" for row in table)
    heading("Stats for each position")
    st.html('<div class="scroll"><table><tr>' + "".join(f"<th>{tag(h)}</th>" for h in heads) +
            f"</tr>{body}</table></div>")
    st.caption("Swipe sideways to see every column on a small screen.")
    stats([("Total size", money(gross)), ("Long minus short", money(net, True))])

    biggest = max(rows, key=lambda r: r["value"])
    facts = [f"{biggest['ticker']} is the largest position, {pct(biggest['value'] / gross)} of the total."]
    swings = [r for r in rows if ok(r["vol"])]
    if len(swings) > 1:
        wild = max(swings, key=lambda r: r["vol"])
        facts.append(f"{wild['ticker']} has had the widest typical price swings ({pct(wild['vol'])} a year).")
    shorts = [r["ticker"] for r in rows if r["side"] == "Short"]
    if shorts:
        facts.append(f"Short: {', '.join(shorts)}. A short position’s possible loss has no fixed limit.")
    heading("What stands out")
    panel("Your positions", "<ul>" + "".join(f"<li>{html.escape(f)}</li>" for f in facts) + "</ul>")


# ---------- position size ----------
def size_tab():
    panel("How big would this be in your portfolio?",
          "<p>A bigger position means bigger gains <b>and</b> bigger losses. These numbers show what different "
          "sizes have meant for this stock in the past. The size is your decision.</p>"
          "<p><b>Long</b> gains when the price rises. <b>Short</b> gains when it falls.</p>")
    c1, c2 = st.columns(2)
    with c1:
        ticker = ticker_box("s_ticker")
        total = field(st.number_input, "Portfolio value", 1000.0, 100_000_000.0, 100_000.0, 1000.0, key="s_total")
    with c2:
        side = field(st.selectbox, "Side", ["Long", "Short"], key="s_side")
        share = field(st.number_input, "Share of portfolio (%)", 0.0, 100.0, 10.0, 1.0, key="s_share") / 100
    limit = field(st.number_input, "Your loss limit for this stock (% of portfolio)", 0.1, 100.0, 2.0, 0.5,
                  key="s_limit") / 100
    if not ticker:
        return st.info("Type a ticker symbol to begin.")
    loaded = load(ticker)
    if not loaded:
        return
    stale_note(ticker, loaded[0])
    close = loaded[0]["Close"]
    price = close.iloc[-1]
    risk = a.size_stats(close, side)
    if not risk:
        return st.info("There is not enough price history to measure risk for this stock.")
    if risk["days"] < 200:
        st.caption("This stock has less than a year of history, so these numbers are less reliable.")

    shares = int(total * share // price)
    value = shares * price
    heading("At your chosen size")
    stats([("Latest price", money(price)), ("Whole shares", f"{shares:,}"), ("Position value", money(value)),
           ("10% price move", "±" + money(value * 0.10)),
           ("Bad day (95%)", money(-value * risk["bad_day"])),
           ("6-month swing", "±" + money(value * risk["swing"])),
           ("Worst stretch, past year", money(-value * risk["worst"])),
           ("Swing vs. portfolio", "±" + pct(value * risk["swing"] / total))])

    heading("Sizes that match your loss limit")
    stats([("Your limit in dollars", money(total * limit)),
           ("Size by typical swing", pct(a.size_for_limit(limit, risk["swing"]))),
           ("Size by worst stretch", pct(a.size_for_limit(limit, risk["worst"])))])
    st.caption("These are measurements based on your limit, not suggested sizes. Losses can be larger than in the past.")

    if not is_advanced():
        return st.caption("Switch to Advanced at the top to compare sizes and see overlap with your positions.")
    heading("Compare sizes")
    heads = ["Size", "Whole shares", "Position value", "Bad day (95%)", "6-month swing", "Worst stretch, past year"]
    body = ""
    for part in [0.05, 0.10, 0.20, 0.30, 0.50]:
        n = int(total * part // price)
        v = n * price
        cells = [f"{part:.0%}", f"{n:,}", money(v), money(-v * risk["bad_day"]), "±" + money(v * risk["swing"]),
                 money(-v * risk["worst"])]
        body += "<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"
    st.html('<div class="scroll"><table><tr>' + "".join(f"<th>{tag(h)}</th>" for h in heads) +
            f"</tr>{body}</table></div>")

    heading("Overlap with your positions")
    held = []
    for i in range(st.session_state.get("n_pos", 2)):
        other = ticker_search.value(f"m_t{i}")
        if other and other != ticker and other not in held and st.session_state.get(f"m_n{i}", 0) > 0:
            held.append(other)
    if not held:
        return st.info("Add positions in the My positions tab to see how closely this stock moves with them.")
    found = []
    for other in held:
        data = load(other)
        if data:
            found.append((other, num(a.correlation_with(close, data[0]["Close"]))))
    st.html('<div class="grid">' + "".join(
        f'<div class="stat">{tag("Correlation with " + o, "Correlation")}<b>{v}</b></div>' for o, v in found) + "</div>")


# ---------- tab 4: Monte Carlo ----------
def monte_tab():
    panel("What is Monte Carlo?",
          "<p>Think of it as playing out the future hundreds of times. Each try uses random daily moves, sized "
          "by how this stock has moved before.</p><p>The <b>middle</b> line is the typical result. At each "
          "point, 1 in 10 tries is above the <b>upper</b> line and 1 in 10 is below the <b>lower</b> line.</p>"
          "<p>It is <b>not a prediction</b>. News and crashes can push a real price far outside these lines.</p>")
    c1, c2, c3 = st.columns(3)
    with c1:
        ticker = ticker_box("mc_ticker")
    horizons = {"1 month": 21, "3 months": 63, "6 months": 126}
    with c2:
        days = horizons[field(st.selectbox, "Horizon", list(horizons), index=2, key="mc_h")]
    paths, custom = 500, None
    if is_advanced():
        with c3:
            paths = field(st.selectbox, "Paths", [250, 500, 1000], index=1, key="mc_paths")
    if is_advanced() and field(st.toggle, "Use Custom Expected Return Assumption", key="mc_custom"):
        custom = field(st.number_input, "Average yearly growth (%)", -90.0, 200.0, 8.0, 1.0, key="mc_growth") / 100
    if not ticker:
        return st.info("Type a ticker symbol to begin.")
    loaded = load(ticker)
    if not loaded:
        return
    stale_note(ticker, loaded[0])
    try:
        sims, mu, sigma, history = a.monte_carlo(loaded[0]["Close"], days, paths, custom)
    except a.DataError as e:
        return st.info(str(e))
    heading("Simulated prices")
    st.caption(f"History from {history.index[0]:%b %Y} to {history.index[-1]:%b %Y}. "
               f"Drift (μ) {mu:.2%}, volatility (σ) {sigma:.2%}.")
    x = np.arange(days + 1)
    figure = go.Figure([go.Scatter(x=x, y=sims[:, i], showlegend=False, hoverinfo="skip", opacity=0.15,
                                   line=dict(width=1, color="#8b95a5")) for i in range(60)])
    low, mid, high = np.percentile(sims, [10, 50, 90], axis=1)
    for name, y, color in [("Upper (90th)", high, "#4da3ff"), ("Middle (50th)", mid, "#ffffff"),
                           ("Lower (10th)", low, "#ffb347")]:
        figure.add_scatter(x=x, y=y, name=name, line=dict(width=4, color=color))
    figure.update_xaxes(title="Trading days ahead")
    chart(figure, "Simulated price ($)")
    stats([("Median price", money(mid[-1])), ("10th–90th range", f"{money(low[-1])} – {money(high[-1])}"),
           ("Chance above start", pct((sims[-1] > sims[0]).mean()))])


M1 = """- **Total return** = end price ÷ start price − 1
- **Volatility** = standard deviation of daily returns × √252
- **Beta** = Cov(stock, SPY) ÷ Var(SPY)
- **Max drawdown** = lowest value of (price ÷ highest price so far − 1)
- **Sharpe** = (average daily return × 252 − 4.2%) ÷ volatility; **Sortino** divides by downside swings only
- **Calmar** = average daily return × 252 ÷ size of max drawdown
- **VaR** = 5th percentile of daily returns; **expected shortfall** = average of returns at or below it
- **Alpha** = (return above risk-free − beta × SPY return above risk-free) × 252; **R²** = correlation with SPY squared
- **Skew** and **excess kurtosis** describe the shape of daily returns
- **6-month typical swing** = volatility × √0.5
- **RSI** = 100 × average gain ÷ (average gain + average loss), 14-day smoothing
- **MACD** = 12-day − 26-day exponential average
- **Bollinger position** = (price − lower band) ÷ (upper − lower), 20 days, 2 standard deviations
- **vs. 50-day average** = price ÷ 50-day average − 1
- **Average true range** = 14-day average of the daily trading range, including gaps
- **Relative volume** = latest volume ÷ average of the previous 20 days
- Prices are adjusted for dividends and splits."""
M2 = """- Uses the past year of daily prices (less if the stock is newer).
- **Value** = shares × latest price. **Share of total** adds longs and shorts as positive sizes.
- **Bad day** = value × 5th percentile daily return (long), or the reverse of the 95th percentile (short).
- **6-month swing** = value × yearly volatility × √0.5"""
M6 = """- Uses up to the past year of daily prices.
- **6-month swing** = position value × yearly volatility × √0.5. **Bad day** = value × 5th percentile daily return (reversed for a short).
- **Worst stretch** = largest fall from a high (long), or largest rise from a low (short).
- **Size by typical swing** = your loss limit ÷ 6-month swing percentage (capped at 100%). **Size by worst stretch** works the same way.
- **Correlation** uses daily returns over the past year. For a long and a short together, the effect on your results is reversed."""
M4 = """- **S(t) = S(0) · exp((μ − 0.5σ²)t + σW(t))**: a steady drift plus random shocks.
- μ and σ come from up to 3 years of daily data. A custom return r sets μ = ln(1 + r), so the average path grows by r a year; the middle path is lower.
- A fixed random seed makes the same inputs repeat the same result.
- Real markets can move far more sharply than this model assumes."""
field(st.segmented_control, "Version", ["Simple", "Advanced"], default="Simple", key="version",
      required=True)
tabs = st.tabs(["Stock stats", "Position size", "My positions", "Monte Carlo"],
               )
for tab, body, method in zip(tabs, [quote_tab, size_tab, positions_tab, monte_tab],
                             [M1, M6, M2, M4]):
    with tab:
        body()
        closing(method)
