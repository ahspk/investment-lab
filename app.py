"""Investment Lab: Streamlit interface."""
import html
import importlib
import math
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import analytics as a
import price_chart
import ticker_search

# When Streamlit Cloud pulls an update it can run the new app.py with an old helper file still in
# memory. Reload any helper whose file has changed since it was last loaded.
for _module in (a, price_chart, ticker_search):
    _saved = Path(_module.__file__).stat().st_mtime_ns
    if getattr(_module, "_loaded_from", None) != _saved:
        importlib.reload(_module)
        _module._loaded_from = _saved

DISCLAIMER = ("Educational Simulation Only: Built for learning and paper-trading simulations. "
              "Nothing on this site constitutes financial, investment, or trading advice. "
              "Past performance and statistical simulations do not guarantee future results.")

INFO = {
    "Version": "Simple shows the basics. Advanced shows every statistic and setting.",
    # inputs
    "Ticker": "Type a company name or its short code (ticker), then pick from the list. US-listed symbols work best.",
    "Time range": "How far back these statistics look. The chart has its own buttons.",
    "Horizon": "How far ahead to simulate.",
    "Paths": "How many random futures to create.",
    "Use Custom Expected Return Assumption": "Replace the stock's past average growth with your own guess.",
    "Average yearly growth (%)": "Your guess for the average yearly gain across all simulated futures.",
    # quote page
    "Data as of": "The date of the latest price and when it was loaded. Prices may be delayed and differ from the competition site.",
    "Next earnings": "When the company next reports results. Prices can jump then. Dates can change. Funds have none.",
    "Open": "First price of the latest trading day.",
    "High": "Highest price of the latest trading day.",
    "Low": "Lowest price of the latest trading day.",
    "Market cap": "What the whole company is worth: price times all its shares. Funds show N/A.",
    "P/E ratio": "Price divided by the past year of profit per share. N/A if there was no profit.",
    "Dividend yield": "Cash paid to shareholders over the past year, as a percent of the price.",
    "52-week high": "Highest price in the past year.",
    "52-week low": "Lowest price in the past year.",
    "SPY, same period": "What SPY, a fund that follows the S&P 500, returned over the same time.",
    "What stands out": "Measurements that are unusual for this stock right now. Facts to weigh, not a signal.",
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
    # what moves it
    "What it tends to move with": "Each row uses a fund that follows that part of the market, over the past year.",
    "Part of the market": "What each row follows, with the fund used to measure it.",
    "Typical move": "The stock's average move on days that row rose 1%. Real days vary a lot.",
    "Link": "How closely the two moved together. Weak means the typical move is mostly noise.",
    "Correlation": "How closely two prices have moved together, from -1 (opposite) to 1 (in step).",
    "How it reacted to earnings": "Earnings are a company's results, reported every three months. Each bar is the price change on the first trading day after a report.",
    "Average earnings move": "Average size of those changes, ignoring whether they were up or down.",
    "Average normal day": "Average size of a daily change over the past year, up or down.",
    "Reports followed by a drop": "How many of the reports shown had a falling price the next trading day.",
    "Its 5 biggest days": "The largest one-day moves of the past year, next to what the market did that day.",
    "Date": "The trading day.",
    "Stock": "The stock's change that day.",
    "SPY": "The change in SPY, a fund that follows the S&P 500.",
    "Likely source": "A rough estimate: compares the move with what beta says the market alone would explain.",
    # crashes
    "Past market crashes": "Every time SPY fell 15% or more, from its high to its low.",
    "Crash": "The common name of the fall and the dates of its high and low.",
    "This stock": "The stock's change between the same two dates.",
    "Time to get back": "How long after the market's low the stock was back at its price from before the fall.",
    "Crash to view": "Pick one past fall to see it day by day.",
    "If the market fell from here": "The stock's beta over the past year times the fall. In real crashes, stocks often fall by more or less than this.",
    "Market falls 10%": "Estimated change in this stock.",
    "Market falls 20%": "Estimated change in this stock.",
    "Market falls 30%": "Estimated change in this stock.",
    # simulation
    "Simulated prices": "Possible paths based on past behavior. Not a forecast.",
    "Median price": "The middle result: half of simulations ended higher and half lower.",
    "10th–90th range": "The middle 80% of simulated ending prices.",
    "Chance above start": "Share of simulations ending above the starting price. Not a real-world promise.",
}

CSS = """<style>
.stMainBlockContainer{max-width:1180px;padding-top:3.4rem;padding-bottom:3rem}
.stColumn:has([data-testid=stBidiComponentIsolated]){position:relative;z-index:50}
.stAppHeader{background:transparent}
.brand{font-size:1.6rem;font-weight:700;line-height:1.2;padding-top:30px}
.notice{color:#e3c565;font-size:.78rem;line-height:1.45}
.stTabs [role=tablist]{gap:6px}
.stTabs [role=tab]{min-height:46px;padding:0 14px}
.stTabs [role=tab] p{font-size:1rem}
.start{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px}
.start div{background:#161b22;border:1px solid #2a313c;border-radius:10px;padding:16px;color:#b7c0cc;line-height:1.5}
.start b{display:block;color:#e8edf3;font-size:1.05rem;margin-bottom:4px}
.intro{color:#b7c0cc;line-height:1.55;max-width:75ch}
.intro b{color:#e8edf3}
.intro p{margin:0 0 6px}
.facts{margin:0;padding-left:20px;line-height:1.7}
.h,.h .lab{font-size:1.15rem;font-weight:700}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));column-gap:24px}
.stat{display:flex;justify-content:space-between;align-items:center;gap:8px;border-bottom:1px solid #2a313c;min-height:44px}
.lab{position:relative;font-size:.9rem}
.i{cursor:help;color:#4da3ff;padding:6px 8px;display:inline-block}
.tip{display:none;position:absolute;left:0;top:100%;width:min(240px,70vw);z-index:1000;background:#2b3a55;color:#fff;border-radius:6px;padding:10px;font-size:.82rem;font-weight:400;line-height:1.35;text-align:left;white-space:normal;pointer-events:none}
.i:hover+.tip,.i:focus+.tip{display:block}
.foot{grid-template-columns:repeat(auto-fit,minmax(180px,1fr));column-gap:24px}
.foot .stat{min-height:28px;font-size:.76rem;color:#b7c0cc}
.foot .lab{font-size:.76rem}
.foot b{font-weight:600}
.foot .i{padding:3px 5px}
.scroll{overflow-x:auto;padding-bottom:20px}
.scroll table{border-collapse:collapse;width:100%;min-width:520px}
.scroll td,.scroll th{border-bottom:1px solid #2a313c;padding:8px;text-align:left;font-size:.9rem}
.scroll th:nth-last-child(-n+2) .tip{left:auto;right:0}
.stColumn:last-child:not(:first-child) .tip{left:auto;right:0}
@media (max-width:640px){.stMainBlockContainer{padding-left:14px;padding-right:14px}.brand{padding-top:0;font-size:1.4rem}.notice{font-size:.72rem}.foot{grid-template-columns:repeat(2,minmax(0,1fr));column-gap:16px}.stTabs [role=tablist]{gap:0}.stTabs [role=tab]{padding:0 7px}.stTabs [role=tab] p{font-size:.86rem}.scroll table{min-width:0}.scroll td,.scroll th{padding:8px 4px;font-size:.8rem}.scroll th .lab{font-size:.78rem}.scroll .i{padding:4px 3px}.lab .tip,.scroll th .tip,.stColumn:last-child .tip{position:fixed;left:12px;right:12px;top:auto;bottom:12px;width:auto}}
</style>"""

st.set_page_config(page_title="Investment Lab", layout="wide")
st.html(CSS)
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
    kwargs.setdefault("persist_state", "session")
    with st.container(gap=None):
        st.html(tag(label, info))
        return widget(label, *args, label_visibility="collapsed", **kwargs)


def card():
    """A bordered section, so each topic reads as one block."""
    return st.container(border=True, gap="small")


def heading(label):
    st.html(f'<div class="h">{tag(label)}</div>')


def big(x):
    if not ok(x) or x <= 0:
        return "N/A"
    for size, letter in ((1e12, "T"), (1e9, "B"), (1e6, "M")):
        if x >= size:
            return f"{x / size:.2f}{letter}"
    return f"{x:,.0f}"


def colored(x, digits=1):
    if not ok(x):
        return "N/A"
    return f'<span style="color:{"#4cd38a" if x >= 0 else "#ff7b72"}">{x:+.{digits}%}</span>'


def table(heads, rows):
    st.html('<div class="scroll"><table><tr>' + "".join(f"<th>{tag(h)}</th>" for h in heads) + "</tr>" +
            "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows) + "</table></div>")


def stats(items, small=False):
    st.html(f'<div class="grid{" foot" if small else ""}">' + "".join(
        f'<div class="stat">{tag(n)}<b>{v}</b></div>' for n, v in items) + "</div>")


def intro(title, body):
    st.html(f'<div class="intro"><div class="h" style="color:#e8edf3;margin-bottom:4px">{title}</div>{body}</div>')


def ticker_box(key, info="Ticker", label="Ticker"):
    with st.container(gap=None):
        st.html(tag(label, info))
        return ticker_search.ticker_input(label, key)


def load(ticker):
    """Return (data, fetch time), or None after showing a friendly message."""
    try:
        return a.get_data(ticker)
    except a.DataError as e:
        st.error(str(e).replace("$", r"\$"))
        return None


def quiet_close(ticker):
    """Adjusted prices, or None without showing an error."""
    try:
        return a.get_data(ticker)[0]["Close"]
    except a.DataError:
        return None


def stale_note(ticker, data):
    age = (pd.Timestamp.today().normalize() - data.index[-1]).days
    if age > 7:
        st.warning(f"The latest price for {ticker} is {age} days old. It may no longer trade.")


def chart(figure, ytitle):
    """A fixed chart: hovering works, but it cannot be zoomed or dragged into empty space."""
    figure.update_layout(template="plotly_dark", paper_bgcolor="#161b22", plot_bgcolor="#161b22",
                         yaxis_title=ytitle, hovermode="x unified", dragmode=False,
                         margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", y=1.12))
    figure.update_xaxes(fixedrange=True)
    figure.update_yaxes(fixedrange=True)
    st.plotly_chart(figure, width="stretch", theme=None,
                    config={"displayModeBar": False, "scrollZoom": False, "doubleClick": False})


def is_advanced():
    return st.session_state.get("version") == "Advanced"


def closing(method):
    with st.expander("Methodology & Formulas"):
        st.markdown(method)
    st.caption(DISCLAIMER)


# ---------- stock ----------
def stock_tab(ticker, data, fetched, market):
    close = data["Close"]
    details = a.company(ticker)
    name = details.get("longName") or details.get("shortName")
    price_chart.show(ticker, name, data, a.intraday(ticker), details.get("currency"))
    basics, earnings = a.quote_basics(data), a.next_earnings(ticker)
    pe = details.get("trailingPE")
    stats([("Open", num(basics["open"])), ("High", num(basics["high"])), ("Low", num(basics["low"])),
           ("Market cap", big(details.get("marketCap"))), ("P/E ratio", num(pe) if isinstance(pe, (int, float)) else "N/A"),
           ("Dividend yield", pct(basics["yield"])), ("52-week high", num(basics["year_high"])),
           ("52-week low", num(basics["year_low"])),
           ("Next earnings", f"{earnings:%b %d, %Y}" if earnings else "Unavailable")], small=True)
    st.html(f'<div class="foot" style="color:#9aa6b6;font-size:.76rem">{tag("Data as of")} '
            f'{data.index[-1]:%b %d, %Y} (loaded {fetched:%H:%M} UTC)</div>')

    with card():
        heading("What stands out")
        facts = a.stand_out(data, earnings)
        st.html('<ul class="facts">' + "".join(f"<li>{html.escape(f)}</li>" for f in facts) + "</ul>" if facts else
                "Nothing unusual. The main measurements are inside their normal range.")
        st.caption("These are facts to weigh, not a signal. What to do with them is your decision.")

    with card():
        left, right = st.columns([3, 1])
        with left:
            heading("Performance and risk")
        with right:
            period = field(st.selectbox, "Time range", ["1M", "3M", "5M", "6M", "YTD", "1Y"], index=3, key="q_range")
        both = a.window(pd.concat([close.rename("a"), market.rename("m")], axis=1, sort=True).dropna(), period)
        if len(both) < 10:
            return st.info("There is not enough history to calculate statistics for this time range.")
        p, m = both["a"], both["m"]
        st.caption(f"Data from {p.index[0]:%b %d, %Y} to {p.index[-1]:%b %d, %Y}")
        vol = a.volatility(p)
        items = [("Total return", pct(a.total_return(p))), ("SPY, same period", pct(a.total_return(m))),
                 ("Volatility", pct(vol)), ("Max drawdown", pct(a.max_drawdown(p)))]
        if not is_advanced():
            stats(items + [("6-month typical swing", "±" + pct(vol * np.sqrt(0.5)))])
            st.caption("Switch to Advanced at the top for more statistics.")
            return
        var, es = a.var_es(p)
        alpha, r2 = a.alpha_r2(p, m)
        r = a.returns(p)
        stats(items + [("Beta", num(a.beta(p, m)))])
        with st.expander("More advanced"):
            stats([("Sharpe ratio", num(a.sharpe(p))), ("Sortino ratio", num(a.sortino(p))),
                   ("Calmar ratio", num(a.calmar(p))), ("Daily VaR (95%)", pct(var)),
                   ("Expected shortfall", pct(es)), ("Alpha", pct(alpha)), ("R-squared", num(r2)),
                   ("Skew", num(r.skew())), ("Kurtosis", num(r.kurt())),
                   ("6-month typical swing", "±" + pct(vol * np.sqrt(0.5)))])
            st.caption("Ratios use a 4.2% risk-free rate. Short time ranges make these numbers less reliable.")
    with card():
        heading("Trend and trading activity")
        volume = a.relative_volume(data)
        stats([("RSI (14-day)", num(a.rsi(close.tail(260)), 0)), ("MACD", num(a.macd(close))),
               ("Bollinger position", num(a.bollinger_position(close))),
               ("vs. 50-day average", pct(a.vs_average(close))),
               ("Average true range", money(a.average_true_range(data))),
               ("Relative volume", f"{volume:.2f}×" if ok(volume) else "N/A")])


# ---------- what moves it ----------
FACTORS = [("Overall market", "SPY"), ("Tech companies", "XLK"), ("Small companies", "IWM"), ("Oil", "USO"),
           ("Long-term US bonds", "TLT"), ("US dollar", "UUP")]


def moves_tab(ticker, data, fetched, market):
    close = data["Close"]
    intro("Why does this stock move?",
          "<p>A stock moves for two kinds of reasons: things that hit <b>everyone</b> (the market, interest rates, oil) "
          "and things about <b>that company</b> (results, news). This tab helps you tell them apart.</p>")
    with card():
        heading("What it tends to move with")
        rows = []
        for label, fund in FACTORS:
            if fund == ticker:
                continue
            other = quiet_close(fund)
            move, corr = a.link(close, other) if other is not None else (np.nan, np.nan)
            strength = "N/A" if not ok(corr) else "Strong" if abs(corr) >= 0.6 else "Some" if abs(corr) >= 0.3 else "Weak"
            row = [f'{label} <span style="color:#9aa6b6">{fund}</span>',
                   colored(move / 100, 2) if ok(move) else "N/A", strength]
            rows.append(row + [num(corr)] if is_advanced() else row)
        st.caption(f"How {ticker} moved, on average, when each of these rose 1%:")
        table(["Part of the market", "Typical move", "Link"] + (["Correlation"] if is_advanced() else []), rows)
        st.caption("Each row is measured by itself, so the rows overlap and should not be added up. "
                   "Moving together does not prove that one causes the other.")

    with card():
        heading("How it reacted to earnings")
        moves = a.earnings_reactions(ticker, close)
        if moves.empty:
            st.info("Past earnings dates are unavailable right now. Funds do not have any.")
        else:
            figure = go.Figure(go.Bar(x=[f"{d:%b %Y}" for d in moves.index], y=moves * 100,
                                      marker_color=["#4cd38a" if v >= 0 else "#ff7b72" for v in moves],
                                      text=[f"{v:+.1%}" for v in moves], textposition="outside", cliponaxis=False,
                                      hovertext=[f"{d:%b %d, %Y}: {v:+.1%}" for d, v in moves.items()], hoverinfo="text"))
            top = max(moves.abs().max() * 125, 1)
            figure.update_yaxes(range=[-top, top])
            figure.update_xaxes(type="category")
            chart(figure, "Change (%)")
            normal = a.returns(a.window(close, "1Y")).abs().mean()
            stats([("Average earnings move", "±" + pct(moves.abs().mean())), ("Average normal day", "±" + pct(normal)),
                   ("Reports followed by a drop", f"{int((moves < 0).sum())} of {len(moves)}")])
            st.caption("Past reactions do not show which way the next one will go.")

    with card():
        heading("Its 5 biggest days")
        table(["Date", "Stock", "SPY", "Likely source"],
              [(f"{day:%b %d, %Y}", colored(x), colored(y), source)
               for day, x, y, source in a.biggest_days(close, market, set(moves.index))])
        st.caption("Look up the news for a date to learn what happened.")


# ---------- market crashes ----------
def span(days):
    if days < 14:
        return f"{days} day{'' if days == 1 else 's'}"
    if days < 60:
        return f"{round(days / 7)} weeks"
    return f"{round(days / 30.4)} months" if days < 730 else f"{days / 365.25:.1f} years"


def crash_tab(ticker, data, fetched, market):
    close = data["Close"]
    intro("How has this stock handled bad markets?",
          "<p>Now and then the whole market falls hard. This tab shows what this stock did each time, "
          "next to SPY, a fund that follows the S&amp;P 500.</p>")
    with st.expander("Are you short this stock?"):
        st.markdown("**Long** is ordinary buying: you gain if the price goes up. **Short** is the reverse: you borrow "
                    "shares, sell them now and buy them back later, so you gain if the price goes **down**. "
                    "For a short, read every number here the other way around: a fall is a gain and a rise is a loss. "
                    "A price can keep rising, so a short’s loss has no fixed limit.")
    with card():
        heading("Past market crashes")
        rows, usable = [], {}
        for name, peak, low, recovered in reversed(a.market_falls(market)):
            fall = market[low] / market[peak] - 1
            dates = f'{name}<br><span style="color:#9aa6b6">{peak:%b %Y} to {low:%b %Y}</span>'
            result = a.crash_result(close, peak, low)
            if result is None:
                rows.append((dates, "Skipped", colored(fall), f"{html.escape(ticker)} did not trade yet"))
                continue
            usable[f"{name} ({peak:%b %Y} to {low:%b %Y})"] = (peak, low, recovered)
            back = ("Did not fall" if result["change"] >= 0 else
                    span((result["back"] - low).days) if result["back"] is not None else "Not yet")
            rows.append((dates, colored(result["change"]), colored(fall), back))
        table(["Crash", "This stock", "SPY", "Time to get back"], rows)

        if usable:
            peak, low, recovered = usable[field(st.selectbox, "Crash to view", list(usable), key="crash")]
            stop = min(low + pd.DateOffset(years=1), recovered or low + pd.DateOffset(years=1))
            both = pd.concat([close.rename("a"), market.rename("m")], axis=1, sort=True).loc[:stop].ffill().loc[peak:]
            both = (both / both.iloc[0] - 1) * 100
            chart(go.Figure([go.Scatter(x=both.index, y=both[c], name=n, line=dict(color=k), hovertemplate="%{y:.1f}%")
                             for c, n, k in (("a", ticker, "#4da3ff"), ("m", "S&P 500 (SPY)", "#ffb347"))]),
                  "Change since the high (%)")

    with card():
        heading("If the market fell from here")
        year = a.window(pd.concat([close.rename("a"), market.rename("m")], axis=1, sort=True).dropna(), "1Y")
        b = a.beta(year["a"], year["m"]) if len(year) >= 60 else np.nan
        stats([(f"Market falls {fall}%", colored(max(-b * fall / 100, -1)) if ok(b) else "N/A") for fall in (10, 20, 30)])
        st.caption(f"Based on a beta of {num(b)} over the past year. This is arithmetic, not a forecast.")


# ---------- Monte Carlo ----------
def monte_tab(ticker, data, fetched, market):
    intro("What is Monte Carlo?",
          "<p>Think of it as playing out the future hundreds of times. Each try uses random daily moves, sized "
          "by how this stock has moved before.</p><p>The <b>middle</b> line is the typical result. At each "
          "point, 1 in 10 tries is above the <b>upper</b> line and 1 in 10 is below the <b>lower</b> line.</p>"
          "<p>It is <b>not a prediction</b>. News and crashes can push a real price far outside these lines.</p>")
    c1, c2 = st.columns(2)
    horizons = {"1 month": 21, "3 months": 63, "6 months": 126}
    with c1:
        days = horizons[field(st.selectbox, "Horizon", list(horizons), index=2, key="mc_h")]
    paths, custom = 500, None
    if is_advanced():
        with c2:
            paths = field(st.selectbox, "Paths", [250, 500, 1000], index=1, key="mc_paths")
    if is_advanced() and field(st.toggle, "Use Custom Expected Return Assumption", key="mc_custom"):
        custom = field(st.number_input, "Average yearly growth (%)", -90.0, 200.0, 8.0, 1.0, key="mc_growth") / 100
    try:
        sims, mu, sigma, history = a.monte_carlo(data["Close"], days, paths, custom)
    except a.DataError as e:
        return st.info(str(e))
    with card():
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


M1 = """- The chart shows prices adjusted for splits. The statistics also count dividends.
- **Dividend yield** = dividends paid over the past year ÷ price
- **What stands out** lists a measurement only when it is unusual: within 3% of a 52-week high or low, RSI at 70 or above or 30 or below, distance from the 50-day average in the top or bottom 5% of the past year, the past month at least 1.5 times as volatile as the year (or at most 0.6 times), volume at least twice its 20-day average, or earnings within 21 days
- **Total return** = end price ÷ start price − 1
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
- **Relative volume** = latest volume ÷ average of the previous 20 days"""
M2 = """- Uses daily returns over the past year.
- **Typical move** = Cov(stock, fund) ÷ Var(fund), one fund at a time.
- **Link** is Strong when the correlation is 0.6 or more in either direction, Some from 0.3, otherwise Weak.
- **Earnings reaction** = the change on the report day, or the next trading day if the report came at or after 4 PM New York time. Reports with no known time are left out.
- **Likely source** compares beta × SPY's move with the stock's move: above 60% is mostly the market, below 40% mostly the company."""
M3 = """- A crash is any fall of 15% or more in SPY from a high, dividends included. SPY's history starts in 1993.
- **This stock** = its change between the market's high and low, not its own high and low.
- **Time to get back** counts from the market's low until the stock is back at its price on the day of the market's high.
- **If the market fell** = beta over the past year × the fall, limited to -100%."""
M4 = """- **S(t) = S(0) · exp((μ − 0.5σ²)t + σW(t))**: a steady drift plus random shocks.
- μ and σ come from up to 3 years of daily data. A custom return r sets μ = ln(1 + r), so the average path grows by r a year; the middle path is lower.
- A fixed random seed makes the same inputs repeat the same result.
- Real markets can move far more sharply than this model assumes."""
TABS = {"Stock": (stock_tab, M1), "What moves it": (moves_tab, M2), "Market crashes": (crash_tab, M3),
        "Monte Carlo": (monte_tab, M4)}

brand, search, version = st.columns([1.1, 2.4, 1.1])
with brand:
    st.html('<div class="brand">Investment Lab</div>')
with search:
    ticker = ticker_box("ticker", label="Company name or ticker")
with version:
    field(st.segmented_control, "Version", ["Simple", "Advanced"], default="Simple", key="version", required=True)
st.html(f'<div class="notice">{DISCLAIMER}</div>')
if not ticker:
    st.html("""<div class="h" style="margin:14px 0 10px">Search for a stock above to begin</div><div class="start">
<div><b>Stock</b>Its price chart, key numbers, and how bumpy the ride has been.</div>
<div><b>What moves it</b>Whether it follows the market or its own news, and how it reacts to earnings.</div>
<div><b>Market crashes</b>What it did each time the whole market fell hard.</div>
<div><b>Monte Carlo</b>A range of possible future prices, based on how it moved before.</div></div>""")
loaded = load(ticker) if ticker else None
market_data = load("SPY") if loaded else None
if loaded and market_data:
    stale_note(ticker, loaded[0])
    # Only the open tab runs, so each one loads just the data it needs.
    for tab, (body, method) in zip(st.tabs(list(TABS), key="tab", on_change="rerun"), TABS.values()):
        if tab.open:
            with tab:
                body(ticker, *loaded, market_data[0]["Close"])
                closing(method)
