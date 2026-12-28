"""Investment Lab: Streamlit interface."""
import html
import math

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import analytics as a
import ticker_search

DISCLAIMER = ("Educational Simulation Only: Built for learning and paper-trading simulations. "
              "Nothing on this site constitutes financial, investment, or trading advice. "
              "Past performance and statistical simulations do not guarantee future results.")

INFO = {
    "Version": "Simple shows the basics. Advanced shows every statistic and setting.",
    "Rule signal": "A fixed rule based on recent price trends. It only says move in or out when at least two of three trend checks are strong. It is not proven to predict prices and is not advice.",
    "Signal": "Move in, Hold or Move out, from the trend rule, for your side (long or short). Not advice.",
    # inputs
    "Ticker": "Type a company name or its short code (ticker), then pick from the list. US-listed symbols work best.",
    "Time range": "How far back the chart and statistics look.",
    "Dollar amount": "How much virtual money you might use.",
    "Side": "Long gains when the price rises. Short gains when it falls.",
    "Shares": "How many shares you hold or have shorted.",
    "Weight (%)": "This holding's share of the portfolio. All weights must total 100%.",
    "Risk-free rate (%)": "The yearly return of a very safe asset. Used in Sharpe and Sortino ratios.",
    "History used": "How far back the portfolio statistics look.",
    "Stress period": "Which past period to replay.",
    "Horizon": "How far ahead to simulate.",
    "Paths": "How many random futures to create.",
    "Use Custom Expected Return Assumption": "Replace the stock's past average growth with your own guess.",
    "Average yearly growth (%)": "Your guess for the average yearly gain across all simulated futures.",
    "Fast average (days)": "Short moving average: the average price over this many recent days.",
    "Slow average (days)": "Longer moving average. The rule compares the fast one with this.",
    "Cost per trade (%)": "A fee charged on each buy or sell, as a percent of the amount.",
    # quote page
    "Data as of": "The date of the latest price and when it was loaded. Prices may be delayed and differ from the competition site.",
    "Next earnings date": "When the company next reports results. Prices can jump then. Dates can change. Funds have none.",
    "What if I bought or shorted this?": "A simple example using whole shares, before fees.",
    "Return vs. SPY": "Percent gain or loss over time, next to SPY, a fund that follows the S&P 500.",
    "Performance and risk": "What happened in the past, and how rough it was.",
    "Trend and trading activity": "Descriptions of recent movement. They are not buy or sell signals.",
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
    # portfolio, simulation, backtest
    "Weight total": "All weights added together.",
    "Correlation": "How closely two prices have moved together, from -1 (opposite) to 1 (in step).",
    "Stress test": "Replays your mix in a past period and compares it with SPY.",
    "Portfolio return": "Your mix's gain or loss in the stress period.",
    "SPY return": "SPY's gain or loss in the same period.",
    "Simulated prices": "Possible paths based on past behavior. Not a forecast.",
    "Median price": "The middle result: half of simulations ended higher and half lower.",
    "10th–90th range": "The middle 80% of simulated ending prices.",
    "Chance above start": "Share of simulations ending above the starting price. Not a real-world promise.",
    "Strategy test": "Buying once and holding, compared with a moving-average rule.",
    "Ending balance": "What $10,000 of virtual money would have become.",
    "Trades": "Number of buys and sells.",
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


def signal_card(close, side=None):
    action, reasons = a.rule_signal(close, side)
    color = {"Move in": "#4cd38a", "Move out": "#ff7b72"}.get(action, "#ffd166")
    items = "".join(f"<li>{html.escape(r)}</li>" for r in reasons)
    note = "Not advice. This simple rule can be wrong, especially when news hits."
    if action == "Move out" and side is None:
        note = "Move out means: if you own it, the rule says sell. A falling trend is what a short gains from. " + note
    st.html(f'<div class="panel" style="border-left:6px solid {color}">{tag("Rule signal")}'
            f'<div class="price" style="color:{color}">{action or "No signal"}</div>'
            f'<ul>{items}</ul><p style="font-size:.85rem;color:#9aa6b6">{note}</p></div>')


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
    signal_card(close)
    earnings = a.next_earnings(ticker)
    stats([("Data as of", f"{data.index[-1]:%b %d, %Y} (loaded {fetched:%H:%M} UTC)"),
           ("Next earnings date", f"{earnings:%b %d, %Y}" if earnings else "Unavailable")])

    heading("What if I bought or shorted this?")
    c1, c2 = st.columns(2)
    with c1:
        amount = field(st.number_input, "Dollar amount", 0.0, 10_000_000.0, 1000.0, 100.0, key="q_amount")
    with c2:
        side = field(st.selectbox, "Side", ["Long", "Short"], key="q_side")
    shares = int(amount // last)
    if shares < 1:
        panel("Example", "<p>That amount is less than one share.</p>")
    else:
        cost = shares * last
        up = cost * 0.10 * (1 if side == "Long" else -1)
        panel("Example", f"<p>{money(amount)} {side.lower()} is {shares:,} whole shares ({money(cost)}).</p>"
                         f"<p>If the price rises 10%: <b>{money(up, True)}</b>. "
                         f"If it falls 10%: <b>{money(-up, True)}</b>.</p>")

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
            row["signal"] = a.rule_signal(loaded[0]["Close"], side)[0] or "No signal"
            row.update(ticker=ticker, side=side, shares=shares, price=loaded[0]["Close"].iloc[-1])
            rows.append(row)
    if not rows:
        return
    gross = sum(r["value"] for r in rows)
    net = sum(r["value"] * (1 if r["side"] == "Long" else -1) for r in rows)
    table = [{"Position": html.escape(r["ticker"]), "Side": r["side"], "Signal": f"<b>{r['signal']}</b>",
              "Shares": f"{r['shares']:,}", "Price": money(r["price"]), "Value now": money(r["value"]),
              "Share of total": pct(r["value"] / gross), "Volatility": pct(r["vol"]), "Beta": num(r["beta"]),
              "Bad day (95%)": money(r["bad_day"]), "6-month swing": "±" + money(r["swing"]),
              "RSI (14-day)": num(r["rsi"], 0)} for r in rows]
    heads = list(table[0]) if is_advanced() else ["Position", "Side", "Signal", "Shares", "Value now", "6-month swing"]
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


# ---------- tab 3: portfolio test ----------
def normalize():
    filled = [i for i in range(st.session_state.n_hold) if ticker_search.value(f"p_t{i}")]
    new = a.normalize_weights([st.session_state[f"p_w{i}"] for i in filled])
    if filled:
        for i in range(st.session_state.n_hold):
            st.session_state[f"p_w{i}"] = 0.0
        for i, w in zip(filled, new):
            st.session_state[f"p_w{i}"] = float(w)


def portfolio_tab():
    panel("What is a portfolio test?",
          "<p>A portfolio is all your holdings together. This tab shows how your mix would have behaved in the "
          "past. A <b>stress test</b> replays a period such as a market fall.</p>"
          "<p>This test assumes every holding is <b>long</b> (bought), using Simulated Virtual Capital "
          "($100,000).</p>")
    st.session_state.setdefault("n_hold", 3)
    picks = []
    for i in range(st.session_state.n_hold):
        c1, c2 = st.columns(2)
        with c1:
            ticker = ticker_box(f"p_t{i}", label=f"Holding {i + 1}")
        with c2:
            weight = field(st.number_input, f"Weight {i + 1} (%)", 0.0, 100.0, step=5.0, key=f"p_w{i}",
                           info="Weight (%)")
        if ticker:
            picks.append((ticker, weight))
    b1, b2 = st.columns(2)
    b1.button("Add holding", on_click=add_row, args=("n_hold", 25), key="add_hold")
    b2.button("Normalize to 100%", on_click=normalize, key="norm")
    total = sum(w for _, w in picks)
    stats([("Weight total", f"{total:.2f}%")])
    rf, period = a.RISK_FREE, "6M"
    if is_advanced():
        c1, c2 = st.columns(2)
        with c1:
            rf = field(st.number_input, "Risk-free rate (%)", 0.0, 20.0, 4.2, 0.1, key="p_rf") / 100
        with c2:
            period = field(st.selectbox, "History used", ["3M", "6M", "1Y"], index=1, key="p_range")
    names = [t for t, _ in picks]
    if len(picks) < 2:
        return st.info("Enter at least 2 tickers.")
    if len(set(names)) < len(names):
        return st.warning("Each ticker can only be entered once.")
    if abs(total - 100) > 0.05:
        return st.warning("Weights must add up to 100%. The Normalize button can do this.")
    loaded = [load(t) for t in names]
    market = load("SPY")
    if not market or not all(loaded):
        return
    series = [d[0]["Close"].rename(t) for t, d in zip(names, loaded)]
    spy = market[0]["Close"]
    weights = pd.Series([w / 100 for _, w in picks], index=names)
    prices = pd.concat(series, axis=1, sort=True).dropna()
    recent = a.window(prices, period) if len(prices) else prices
    if len(recent) < 30:
        return st.info("These tickers share too little history for this test.")
    value = a.portfolio_value(recent, weights)
    var, es = a.var_es(value)
    corr, average = a.correlation(recent)
    st.caption(f"Shared data from {value.index[0]:%b %d, %Y} to {value.index[-1]:%b %d, %Y}")
    summary = [("Total return", pct(a.total_return(value))), ("Volatility", pct(a.volatility(value))),
               ("Max drawdown", pct(a.max_drawdown(value))), ("Sharpe ratio", num(a.sharpe(value, rf))),
               ("Sortino ratio", num(a.sortino(value, rf))), ("Daily VaR (95%)", pct(var)),
               ("Expected shortfall", pct(es))]
    stats(summary if is_advanced() else summary[:3])

    heading("Correlation")
    heat = px.imshow(corr, text_auto=".2f", zmin=-1, zmax=1, color_continuous_scale="RdBu_r")
    heat.update_layout(template="plotly_dark", paper_bgcolor="#161b22", margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(heat, width="stretch", theme=None)
    if average > 0.70:
        st.info(f"Average pairwise correlation is {average:.2f}. These assets have historically moved "
                "closely together (high concentration overlap).")

    heading("Stress test")
    windows = {"2020 COVID Crash": ("2020-02-19", "2020-03-23"),
               "2022 Inflation & Rate-Hike Bear Market": ("2022-01-03", "2022-10-12"),
               "Trailing 6 Months": None}
    choice = field(st.selectbox, "Stress period", list(windows), key="p_stress")
    combined = pd.concat([prices, spy.rename("_spy")], axis=1, sort=True).dropna()
    if windows[choice] is None:
        data = a.window(combined, "6M")
        start = combined.index[-1] - pd.DateOffset(months=6)
    else:
        start = pd.Timestamp(windows[choice][0])
        data = combined.loc[start:windows[choice][1]]
    late = [s.name for s in series if s.index[0] > start]
    report = [(f"Weight {t}", f"{w:.2%}") for t, w in weights.items()]
    report += [("History used", period), ("Risk-free rate", pct(rf))] + summary
    if late or len(data) < 2:
        who = ", ".join(late) or "this selection"
        st.warning(f"Test skipped: not enough price history for {who} in this period.")
    else:
        v = a.portfolio_value(data[names], weights)
        m = 100_000 * data["_spy"] / data["_spy"].iloc[0]
        lines({"Portfolio": v, "SPY": m}, "Simulated value ($)")
        stats([("Portfolio return", pct(a.total_return(v))), ("SPY return", pct(a.total_return(m)))])
        report += [("Stress period", choice), ("Portfolio stress return", pct(a.total_return(v))),
                   ("SPY stress return", pct(a.total_return(m)))]
    csv = pd.DataFrame(report, columns=["Item", "Value"]).to_csv(index=False)
    st.download_button("Download Portfolio Analysis (CSV)", csv, "portfolio_analysis.csv", "text/csv")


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


# ---------- tab 5: backtest ----------
def backtest_tab():
    panel("What is a backtest?",
          "<p>It asks: if I had followed a set rule in the past, what would have happened?</p>"
          "<p>This one compares <b>buy and hold</b> (buy once and keep it) with a <b>moving-average rule</b>. A "
          "moving average is the average price over recent days. The rule owns the stock when the short average "
          "is above the long one, and holds cash when it is not.</p>"
          "<p>It starts with $10,000 of Simulated Virtual Capital. A rule that did well before may do badly "
          "next time.</p>")
    fast, slow, fee = 20, 50, 0.0
    c1, c2 = st.columns(2)
    with c1:
        ticker = ticker_box("bt_ticker")
    with c2:
        period = field(st.selectbox, "Time range", ["6M", "1Y", "3Y"], key="bt_range")
    if is_advanced():
        c3, c4, c5 = st.columns(3)
        with c3:
            fast = field(st.selectbox, "Fast average (days)", [10, 20, 50], index=1, key="bt_fast")
        with c4:
            slow = field(st.selectbox, "Slow average (days)", [50, 200], key="bt_slow")
        with c5:
            fee = field(st.number_input, "Cost per trade (%)", 0.0, 5.0, 0.0, 0.05, key="bt_fee") / 100
    else:
        st.caption("Uses 20-day and 50-day averages.")
    if fast >= slow:
        return st.warning("The fast average must be shorter than the slow one.")
    if not ticker:
        return st.info("Type a ticker symbol to begin.")
    loaded = load(ticker)
    if not loaded:
        return
    stale_note(ticker, loaded[0])
    price = loaded[0]["Close"]
    if len(price) <= slow + 2:
        return st.info("Not enough history for these settings.")
    p, hold, rule, changes = a.backtest(price, period, fast, slow, fee)
    if price.index.get_loc(p.index[0]) < slow:
        st.info("History is short, so the rule stays in cash until the slow average exists.")
    heading("Strategy test")
    figure = go.Figure([go.Scatter(x=hold.index, y=hold, name="Buy and hold", line=dict(color="#4da3ff")),
                        go.Scatter(x=rule.index, y=rule, name="Rule", line=dict(color="#ffb347"))])
    for name, mask, symbol in [("Entry", changes > 0, "triangle-up"), ("Exit", changes < 0, "triangle-down")]:
        figure.add_scatter(x=rule.index[mask], y=rule[mask], mode="markers", name=name,
                           marker=dict(symbol=symbol, size=11, color="#ffffff"))
    chart(figure, "Simulated value ($)")
    for name, v, trades in [("Buy and hold", hold, 1), ("Moving-average rule", rule, int((changes != 0).sum()))]:
        st.html(f'<div class="h">{name}</div>')
        stats([("Ending balance", money(v.iloc[-1])), ("Total return", pct(v.iloc[-1] / 10_000 - 1)),
               ("Max drawdown", pct(a.max_drawdown(v))), ("Trades", str(trades))])


M0 = """**Rule signal:** three trend checks (price vs. 50-day average, strong at ±5%; 20-day vs. 50-day average, ±3%; about 3-month price change, ±15%). Two or more net strong checks upward means Move in, downward means Move out, otherwise Hold. It becomes Hold when RSI is already 75 or higher (rising) or 25 or lower (falling). Short positions reverse it. The rule has not been tested for predictive value.

"""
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
M3 = """- Weights are set once, then drift with prices.
- **Sharpe** = (average daily return × 252 − risk-free rate) ÷ volatility
- **Correlation** uses daily returns; the notice uses the average of all pairs.
- A stress test is skipped if any holding lacks history for it."""
M4 = """- **S(t) = S(0) · exp((μ − 0.5σ²)t + σW(t))**: a steady drift plus random shocks.
- μ and σ come from up to 3 years of daily data. A custom return r sets μ = ln(1 + r), so the average path grows by r a year; the middle path is lower.
- A fixed random seed makes the same inputs repeat the same result.
- Real markets can move far more sharply than this model assumes."""
M5 = """- **SMA** = average closing price over the last N days.
- A signal at one day's close is traded at the next day's close. Cash earns 0%. Taxes and slippage are ignored."""

field(st.segmented_control, "Version", ["Simple", "Advanced"], default="Simple", key="version",
      required=True)
tabs = st.tabs(["Quote and analysis", "My positions", "Portfolio test", "Monte Carlo", "Backtest"],
               )
for tab, body, method in zip(tabs, [quote_tab, positions_tab, portfolio_tab, monte_tab, backtest_tab],
                             [M0 + M1, M0 + M2, M3, M4, M5]):
    with tab:
        body()
        closing(method)
