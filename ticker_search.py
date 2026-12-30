"""Search-as-you-type ticker box: matches company names or ticker symbols in the browser."""
import csv
from pathlib import Path

import streamlit as st

@st.cache_resource
def _symbols():
    """[symbol, name] pairs from companies.csv, bundled with the app."""
    with Path(__file__).with_name("companies.csv").open(newline="", encoding="utf-8") as f:
        return [[r["symbol"], r["name"]] for r in csv.DictReader(f)]


_loader = st.components.v2.component(
    "symbol_list", js="export default ({data}) => { window.__investSymbols = data.symbols; }")

_box = st.components.v2.component(
    "ticker_search",
    html='<div class="box"><input type="text" autocomplete="off" autocapitalize="off" spellcheck="false" role="combobox" '
         'aria-expanded="false" placeholder="Company or ticker, e.g., Apple or AAPL">'
         '<div class="list" role="listbox"></div></div><div class="name"></div>',
    css="""
input{box-sizing:border-box;width:100%;min-height:44px;background:#161b22;color:#e8edf3;border:1px solid #3a4350;border-radius:8px;padding:0 12px;font:16px var(--st-font,sans-serif)}
input:focus{outline:2px solid #4da3ff}
.box{position:relative}
.list{position:absolute;left:0;right:0;top:calc(100% + 4px);z-index:1000;overflow:hidden;background:#1d2530;border-radius:8px;box-shadow:0 8px 24px rgba(0,0,0,.5);font:14px var(--st-font,sans-serif);color:#e8edf3}
.opt{display:flex;gap:10px;min-height:40px;align-items:center;padding:2px 12px;cursor:pointer}
.opt b{min-width:56px}
.opt.on,.opt:hover{background:#2b3a55}
.name{font:13px var(--st-font,sans-serif);color:#9aa6b6;padding-top:2px;min-height:18px}
""",
    js="""
export default ({data, parentElement, setStateValue}) => {
  const input = parentElement.querySelector('input');
  const list = parentElement.querySelector('.list');
  const note = parentElement.querySelector('.name');
  input.setAttribute('aria-label', data.label);
  if (parentElement.activeElement !== input && input.dataset.sent !== data.value) {
    input.value = data.value; input.dataset.sent = data.value;
  }
  let shown = [], at = 0;
  const all = () => window.__investSymbols || [];
  const nameOf = s => (all().find(x => x[0] === s) || [])[1] || '';
  note.textContent = nameOf(input.dataset.sent);

  const search = q => {
    const U = q.toUpperCase(), ranked = [[], [], [], [], []];
    for (const item of all()) {
      const [s, n] = item, N = n.toUpperCase();
      const rank = s === U ? 0 : N.startsWith(U) ? 1 : s.startsWith(U) ? 2
                 : N.includes(' ' + U) ? 3 : N.includes(U) ? 4 : -1;
      if (rank >= 0) ranked[rank].push(item);
    }
    ranked.forEach(r => r.sort((a, b) => a[1].length - b[1].length));
    return ranked.flat().slice(0, 8);
  };
  const close = () => { list.replaceChildren(); shown = []; input.setAttribute('aria-expanded', 'false'); };
  const send = v => {
    input.value = v; close(); note.textContent = nameOf(v);
    if (input.dataset.sent !== v) { input.dataset.sent = v; setStateValue('value', v); }
  };
  const draw = () => {
    list.replaceChildren(...shown.map(([s, n], i) => {
      const row = document.createElement('div');
      row.className = 'opt' + (i === at ? ' on' : ''); row.setAttribute('role', 'option');
      const b = document.createElement('b'); b.textContent = s;
      const t = document.createElement('span'); t.textContent = n;
      row.append(b, t);
      row.onmousedown = e => e.preventDefault();
      row.onclick = () => send(s);
      return row;
    }));
    input.setAttribute('aria-expanded', String(shown.length > 0));
  };
  input.oninput = () => {
    const q = input.value.trim(); at = 0;
    shown = q ? search(q) : []; note.textContent = ''; draw();
  };
  input.onkeydown = e => {
    if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && shown.length) {
      e.preventDefault();
      at = (at + (e.key === 'ArrowDown' ? 1 : shown.length - 1)) % shown.length; draw();
    } else if (e.key === 'Enter') {
      const q = input.value.trim();
      send(shown.length ? shown[at][0] : q.toUpperCase());
    } else if (e.key === 'Escape') close();
  };
  input.onblur = () => {
    const q = input.value.trim(), U = q.toUpperCase();
    if (U === input.dataset.sent) return close();
    const exact = all().some(x => x[0] === U);
    if (!q || exact || !search(q).length) return send(U);
    close(); note.textContent = 'Not selected yet: tap the box and choose from the list.';
    input.onfocus = () => { if (input.value.trim().toUpperCase() !== input.dataset.sent) input.oninput(); };
  };
};
""")


def load_symbols():
    """Call once per page run, before any ticker box."""
    try:
        symbols = _symbols()
    except Exception:
        symbols = []
        st.caption("Company-name search is unavailable right now. You can still type a ticker.")
    _loader(key="symbol_list", data={"symbols": symbols})


def value(key):
    state = st.session_state.get(key)
    return ((state.get("value") if state else "") or "").strip().upper()


def ticker_input(label, key):
    current = value(key)
    _box(key=key, data={"label": label, "value": current}, default={"value": current},
         on_value_change=lambda: None)
    return value(key)
