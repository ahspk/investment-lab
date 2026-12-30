"""Google-style price chart: range buttons, hover for a price, drag to measure a change. It cannot be zoomed."""
import pandas as pd
import streamlit as st

import analytics as a

LABELS = {"1M": "past month", "6M": "past 6 months", "YTD": "year to date", "1Y": "past year",
          "5Y": "past 5 years", "Max": "all time"}

_chart = st.components.v2.component(
    "price_chart",
    html='<div class="name"></div><div class="top"><span class="p"></span><span class="cur"></span><span class="chg"></span></div>'
         '<div class="ranges" role="group" aria-label="Chart range"></div>'
         '<div class="plot" tabindex="0" role="img"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">'
         '<polygon class="area"></polygon><polyline class="line" vector-effect="non-scaling-stroke"></polyline></svg>'
         '<div class="over"></div></div><div class="x"></div>'
         '<div class="hint">Hover to see a price. Drag across the chart to see the change between two dates.</div>',
    css="""
:host,div,span,button{font-family:var(--st-font,sans-serif)}
.name{font-size:1.1rem;font-weight:700;color:#e8edf3}.name span{color:#9aa6b6;font-weight:400}
.top{display:flex;flex-wrap:wrap;align-items:baseline;column-gap:10px;color:#e8edf3}.p{font-size:2.3rem;font-weight:700;line-height:1.25}.cur{color:#9aa6b6;font-size:.9rem}
.chg{font-size:1.1rem;margin-left:6px}.chg i{font-style:normal;color:#b7c0cc}
.ranges{display:flex;margin:2px 0 0}
.ranges button{flex:0 1 52px;min-width:32px;min-height:44px;padding:0;background:none;border:0;border-bottom:3px solid transparent;color:#b7c0cc;font-size:.88rem;cursor:pointer}
.ranges button[aria-pressed=true]{color:#4da3ff;border-color:#4da3ff}
.plot{position:relative;height:280px;margin:44px 0 0 52px;cursor:crosshair;touch-action:pan-y;user-select:none;-webkit-user-select:none}
.plot:focus-visible{outline:2px solid #4da3ff}
svg{position:absolute;inset:0;width:100%;height:100%}
.line{fill:none;stroke-width:2}.area{fill-opacity:.14}
.over{position:absolute;inset:0;pointer-events:none}.over>*{position:absolute}
.g{left:0;right:0;border-top:1px solid #2a313c}.y{left:-52px;width:46px;text-align:right;transform:translateY(-50%);font-size:12px;color:#b7c0cc}
.pc{left:0;right:0;border-top:1px dashed #9aa6b6}.pc span{position:absolute;right:0;bottom:3px;font-size:12px;color:#b7c0cc}
.v{top:0;bottom:0;border-left:1px solid #9aa6b6}.dot{width:10px;height:10px;margin:-5px;border-radius:50%}
.band{top:0;bottom:0;opacity:.2}
.tag{top:-38px;background:#2b3a55;color:#fff;border-radius:6px;padding:6px 10px;font-size:14px;white-space:nowrap}
.x{display:flex;justify-content:space-between;margin:6px 0 0 52px;font-size:12px;color:#b7c0cc}
.hint{font-size:12px;color:#9aa6b6;margin-top:6px}
""",
    js="""
export default ({data, parentElement}) => {
  const $ = s => parentElement.querySelector(s);
  const plot = $('.plot'), over = $('.over'), box = $('.ranges');
  const names = Object.keys(data.series);
  if (plot.dataset.ticker !== data.ticker) { plot.dataset.ticker = data.ticker; plot.dataset.range = ''; }
  let range = names.includes(plot.dataset.range) ? plot.dataset.range : names[0];
  let start = null, end = null, dragging = false;
  const money = v => v.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: Math.abs(v) < 1 ? 4 : 2});
  const color = up => up ? '#4cd38a' : '#ff7b72';
  const change = (from, to) => {
    const d = to - from, sign = d >= 0 ? '+' : '-';
    return `${sign}${money(Math.abs(d))} (${sign}${Math.abs(d / from * 100).toFixed(2)}%) ${d >= 0 ? '▲' : '▼'}`;
  };
  const add = (cls, style, text) => {
    const e = document.createElement('div'); e.className = cls; Object.assign(e.style, style);
    if (text !== undefined) e.textContent = text;
    over.append(e); return e;
  };

  const draw = () => {
    const s = data.series[range], P = s.p, n = P.length, base = s.base;
    let lo = Math.min(...P), hi = Math.max(...P);
    if (s.line) { lo = Math.min(lo, base); hi = Math.max(hi, base); }
    const pad = (hi - lo || hi * 0.01) * 0.08; lo -= pad; hi += pad;
    const X = i => i / (n - 1) * 100, Y = p => (hi - p) / (hi - lo) * 100;
    const up = P[n - 1] >= base, c = color(up);
    $('.p').textContent = money(P[n - 1]); $('.cur').textContent = data.currency;
    const sym = document.createElement('span'); sym.textContent = data.name ? ' ' + data.ticker : '';
    $('.name').replaceChildren(data.name || data.ticker, sym);
    const chg = $('.chg'), when = document.createElement('i');
    chg.textContent = change(base, P[n - 1]) + ' '; chg.style.color = c; when.textContent = s.label; chg.append(when);
    const pts = P.map((p, i) => X(i).toFixed(2) + ',' + Y(p).toFixed(2)).join(' ');
    $('.line').setAttribute('points', pts); $('.line').style.stroke = c;
    $('.area').setAttribute('points', '0,100 ' + pts + ' 100,100'); $('.area').style.fill = c;
    plot.setAttribute('aria-label', `${data.ticker} price, ${s.label}: ${change(base, P[n - 1])}. Use the arrow keys to read prices; hold Shift to measure a change.`);
    $('.x').replaceChildren(...s.ticks.map(t => { const e = document.createElement('span'); e.textContent = t; return e; }));
    box.replaceChildren(...names.map(k => {
      const b = document.createElement('button'); b.textContent = k; b.setAttribute('aria-pressed', String(k === range));
      b.onclick = () => { range = k; plot.dataset.range = k; start = end = null; draw(); box.children[names.indexOf(k)].focus(); };
      return b;
    }));

    over.replaceChildren();
    const raw = (hi - lo) / 4, mag = 10 ** Math.floor(Math.log10(raw));
    const step = [1, 2, 5, 10].map(m => m * mag).find(m => m >= raw), digits = Math.max(0, -Math.floor(Math.log10(step) + 1e-9));
    for (let t = Math.ceil(lo / step) * step; t <= hi; t += step) {
      add('g', {top: Y(t) + '%'}); add('y', {top: Y(t) + '%'}, t.toLocaleString('en-US', {minimumFractionDigits: digits, maximumFractionDigits: digits}));
    }
    if (s.line) add('pc', {top: Y(base) + '%'}).innerHTML = '<span>Previous close ' + money(base) + '</span>';
    if (end === null) return;
    const mark = i => {
      add('v', {left: X(i) + '%'}); add('dot', {left: X(i) + '%', top: Y(P[i]) + '%', background: '#e8edf3'});
    };
    const tag = (at, text, bg) => {
      const e = add('tag', {left: at + '%'}, text), half = e.offsetWidth / 2, w = plot.clientWidth, x = at / 100 * w;
      e.style.left = Math.max(half - 52, Math.min(w - half, x)) - half + 'px';
      if (bg) { e.style.background = bg; e.style.color = '#0d1117'; e.style.fontWeight = '600'; }
    };
    if (start !== null && start !== end) {
      const i = Math.min(start, end), j = Math.max(start, end), k = color(P[j] >= P[i]);
      add('band', {left: X(i) + '%', width: X(j) - X(i) + '%', background: k}); mark(i); mark(j);
      tag((X(i) + X(j)) / 2, `${change(P[i], P[j])}  ${s.t[i]} – ${s.t[j]}`, k);
    } else { mark(end); tag(X(end), `${money(P[end])}  ${s.t[end]}`); }
  };

  const at = e => {
    const r = plot.getBoundingClientRect(), n = data.series[range].p.length;
    return Math.max(0, Math.min(n - 1, Math.round((e.clientX - r.left) / r.width * (n - 1))));
  };
  plot.onpointerdown = e => {
    if (e.button) return;
    dragging = true; start = end = at(e);
    try { plot.setPointerCapture(e.pointerId); } catch (_) {}
    draw();
  };
  plot.onpointermove = e => {
    if (dragging) end = at(e);
    else if (start !== null && start !== end) return;  // keep a finished measurement on screen
    else { start = null; end = at(e); }
    draw();
  };
  plot.onpointerup = plot.onpointercancel = () => { dragging = false; };
  plot.onpointerleave = () => { if (!dragging && (start === null || start === end)) { start = end = null; draw(); } };
  plot.onkeydown = e => {
    const n = data.series[range].p.length;
    if (e.key === 'Escape') { start = end = null; return draw(); }
    if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
    e.preventDefault();
    const from = end === null ? n - 1 : end;
    const to = Math.max(0, Math.min(n - 1, from + (e.key === 'ArrowRight' ? 1 : -1) * Math.max(1, Math.round(n / 60))));
    start = e.shiftKey ? (start === null ? from : start) : null; end = to; draw();
  };
  draw();
};
""")


def _ticks(index, style, count=5):
    n = len(index)
    return [f"{index[round(k * (n - 1) / (count - 1))]:{style}}".lstrip("0") for k in range(min(count, n))]


def _clock(t):
    return f"{t:%I:%M %p}".lstrip("0")


def _series(data, intraday):
    price = data["Price"]
    last, last_day = float(price.iloc[-1]), price.index[-1]
    out = {}
    if intraday is not None and intraday.index[-1].date() == last_day.date():
        prices = intraday.copy()
        prices.iloc[-1] = last  # same final price as the daily data
        today = prices[prices.index.date == last_day.date()]
        if len(today) > 1 and len(price) > 1:
            is_today = pd.Timestamp.now(tz=prices.index.tz).date() == last_day.date()
            out["1D"] = {"p": today.round(4).tolist(), "t": [_clock(t) for t in today.index],
                         "base": float(price.iloc[-2]), "line": True,
                         "label": "today" if is_today else f"on {last_day:%b} {last_day.day}",
                         "ticks": [_clock(today.index[round(k * (len(today) - 1) / 3)]) for k in range(min(4, len(today)))]}
        five = prices.iloc[::3] if (len(prices) - 1) % 3 == 0 else pd.concat([prices.iloc[:-1:3], prices.iloc[-1:]])
        days = list(dict.fromkeys(f"{t:%b} {t.day}" for t in five.index))
        out["5D"] = {"p": five.round(4).tolist(), "t": [f"{t:%b} {t.day}, {_clock(t)}" for t in five.index],
                     "base": float(five.iloc[0]), "label": "past 5 days", "ticks": days}
    for name, label in LABELS.items():
        part = price if name == "Max" else a.window(price, name)
        if len(part) < 2 or (name != "Max" and part.index[0] > _cutoff(last_day, name)):
            continue  # the stock is younger than this range
        if len(part) > 1500:  # weekly points keep long charts fast
            part = pd.concat([part.iloc[:-1:5], part.iloc[-1:]])
        out[name] = {"p": part.round(4).tolist(), "t": [f"{t:%b} {t.day}, {t.year}" for t in part.index],
                     "base": float(part.iloc[0]), "label": label,
                     "ticks": _ticks(part.index, "%b %d" if name in ("1M", "6M", "YTD") else "%b %Y" if name != "Max" else "%Y")}
    return out


def _cutoff(end, name):
    """Latest first date that still counts as covering the range."""
    start = pd.Timestamp(end.year - 1, 12, 31) if name == "YTD" else end - pd.DateOffset(**a.OFFSETS[name])
    return start + pd.Timedelta(days=5)


def show(ticker, name, data, intraday, currency):
    _chart(key="price_chart", data={"ticker": ticker, "name": name or "", "currency": currency or "", "series": _series(data, intraday)})
