"""
Streamlit Trading Bot UI with Live Price Feed.
Run with: streamlit run streamlit_ui.py
"""

import time
import requests
import streamlit as st
from bot.logging_config import setup_logging
from bot.validators import (
    validate_symbol, validate_side, validate_order_type,
    validate_quantity, validate_price, validate_stop_price,
)
from bot.orders import OrderService

setup_logging()

# ─────────────────────────────────────────────────────────────
# Page Config
# ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Binance Futures Testnet Bot",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─────────────────────────────────────────────────────────────
# Custom CSS  (dark Binance-style theme)
# ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
  /* Global */
  html, body, [data-testid="stAppViewContainer"] {
    background-color: #0d1117 !important;
    color: #e6edf3 !important;
  }
  [data-testid="stHeader"] { background: #0d1117 !important; }
  [data-testid="stSidebar"] { background: #161b22 !important; }

  /* Cards */
  .card {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 12px;
    padding: 20px 22px;
    margin-bottom: 14px;
  }

  /* Price display */
  .price-big { font-size: 2.5rem; font-weight: 700; font-variant-numeric: tabular-nums; }
  .price-up   { color: #3fb950; }
  .price-down { color: #f85149; }
  .price-flat { color: #e6edf3; }

  .badge {
    display: inline-block; padding: 3px 12px;
    border-radius: 20px; font-size: 0.9rem; font-weight: 600;
  }
  .badge-up   { background:#1a3a2a; color:#3fb950; }
  .badge-down { background:#3a1a1a; color:#f85149; }
  .badge-testnet { background:#1a2a3a; color:#58a6ff; border:1px solid #1f6feb; font-size:0.75rem; }

  /* Stat boxes */
  .stat-grid { display: flex; gap: 0; border-top: 1px solid #30363d; padding-top: 14px; margin-top: 4px; }
  .stat-box  { flex:1; text-align:center; border-right: 1px solid #30363d; padding: 0 8px; }
  .stat-box:last-child { border-right: none; }
  .stat-label { font-size: 0.7rem; color: #8b949e; text-transform: uppercase; letter-spacing:.06em; }
  .stat-val   { font-size: 0.95rem; font-weight: 600; margin-top: 2px; font-variant-numeric: tabular-nums; }
  .stat-high  { color: #3fb950; }
  .stat-low   { color: #f85149; }

  /* Trades table */
  .trade-row {
    display: flex; justify-content: space-between;
    font-size: 0.82rem; padding: 4px 0;
    border-bottom: 1px solid rgba(255,255,255,0.04);
    font-variant-numeric: tabular-nums;
  }
  .trade-buy  { color: #3fb950; }
  .trade-sell { color: #f85149; }
  .trade-time { color: #8b949e; font-size: 0.76rem; }

  /* Order result */
  .order-success { background:#1a3a2a; border:1px solid #3fb950; border-radius:8px; padding:14px; }
  .order-error   { background:#3a1a1a; border:1px solid #f85149; border-radius:8px; padding:14px; }
  .order-row     { display:flex; justify-content:space-between; padding:4px 0;
                   border-bottom:1px solid rgba(255,255,255,0.05); font-size:0.88rem; }
  .order-row:last-child { border-bottom:none; }
  .order-key  { color:#8b949e; }
  .order-val  { color:#e6edf3; font-weight:500; }
  .status-pill{ display:inline-block; padding:2px 8px; border-radius:4px;
                background:#1a3a2a; color:#3fb950; font-size:0.8rem; font-weight:600; }

  /* Streamlit widget overrides */
  div[data-baseweb="select"] > div,
  div[data-baseweb="input"] > div > input {
    background-color: #0d1117 !important;
    border-color: #30363d !important;
    color: #e6edf3 !important;
  }
  .stButton > button {
    background: #f0b429 !important; color: #0d1117 !important;
    font-weight: 700 !important; border: none !important;
    border-radius: 8px !important; width: 100% !important;
    padding: 10px !important; font-size: 1rem !important;
  }
  .stButton > button:hover { opacity: 0.88 !important; }

  /* hide default streamlit chrome */
  #MainMenu, footer { visibility: hidden; }
  .block-container { padding-top: 1.5rem !important; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────
# Helpers — Binance REST (public, no key needed)
# ─────────────────────────────────────────────────────────────
@st.cache_data(ttl=2)   # cache for 2 seconds → live-ish price
def fetch_ticker(symbol: str) -> dict | None:
    """24hr mini ticker from Binance public REST API."""
    try:
        url = f"https://api.binance.com/api/v3/ticker/24hr?symbol={symbol.upper()}"
        r = requests.get(url, timeout=5)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None


@st.cache_data(ttl=3)
def fetch_recent_trades(symbol: str, limit: int = 20) -> list:
    """Recent public trades."""
    try:
        url = f"https://api.binance.com/api/v3/trades?symbol={symbol.upper()}&limit={limit}"
        r = requests.get(url, timeout=5)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return []


@st.cache_data(ttl=60)
def fetch_klines(symbol: str, interval: str, limit: int = 100) -> tuple[list, list]:
    """OHLCV klines for chart."""
    try:
        url = f"https://api.binance.com/api/v3/klines?symbol={symbol.upper()}&interval={interval}&limit={limit}"
        r = requests.get(url, timeout=5)
        if r.status_code == 200:
            data = r.json()
            times  = [int(k[0]) for k in data]
            closes = [float(k[4]) for k in data]
            return times, closes
    except Exception:
        pass
    return [], []


def fmt_price(n: float) -> str:
    return f"${n:,.2f}"

def fmt_vol(n: float) -> str:
    if n >= 1e9: return f"{n/1e9:.2f}B"
    if n >= 1e6: return f"{n/1e6:.2f}M"
    return f"{n:,.0f}"


# ─────────────────────────────────────────────────────────────
# Session State
# ─────────────────────────────────────────────────────────────
if "watch_symbol" not in st.session_state:
    st.session_state.watch_symbol = "BTCUSDT"
if "order_result" not in st.session_state:
    st.session_state.order_result = None
if "last_price" not in st.session_state:
    st.session_state.last_price = None


# ─────────────────────────────────────────────────────────────
# Header
# ─────────────────────────────────────────────────────────────
col_title, col_badge = st.columns([6, 1])
with col_title:
    st.markdown("## ⚡ Binance Futures Bot")
with col_badge:
    st.markdown('<br><span class="badge badge-testnet">TESTNET</span>', unsafe_allow_html=True)

st.divider()

# ─────────────────────────────────────────────────────────────
# Main Layout: left (price) | right (order form)
# ─────────────────────────────────────────────────────────────
left, right = st.columns([1.5, 1], gap="large")


# ══════════════════════════════════════════
# LEFT PANEL — Live Price
# ══════════════════════════════════════════
with left:

    # Symbol input + watch button
    sym_col, btn_col, auto_col = st.columns([3, 1, 2])
    with sym_col:
        watch_input = st.text_input(
            "Symbol", value=st.session_state.watch_symbol,
            placeholder="e.g. BTCUSDT", label_visibility="collapsed"
        ).upper().strip()
    with btn_col:
        if st.button("Watch"):
            st.session_state.watch_symbol = watch_input
    with auto_col:
        auto_refresh = st.toggle("Auto-refresh (3s)", value=True)

    symbol = st.session_state.watch_symbol

    # ── Ticker ──
    ticker = fetch_ticker(symbol)

    if ticker:
        price   = float(ticker["lastPrice"])
        open_p  = float(ticker["openPrice"])
        high    = float(ticker["highPrice"])
        low     = float(ticker["lowPrice"])
        vol     = float(ticker["volume"])
        pct     = float(ticker["priceChangePercent"])
        prev    = st.session_state.last_price

        price_class = "price-flat"
        if prev is not None:
            price_class = "price-up" if price > prev else ("price-down" if price < prev else "price-flat")
        st.session_state.last_price = price

        badge_class = "badge-up" if pct >= 0 else "badge-down"
        pct_str     = f"+{pct:.2f}%" if pct >= 0 else f"{pct:.2f}%"

        st.markdown(f"""
        <div class="card">
          <div style="display:flex; align-items:center; gap:14px; flex-wrap:wrap;">
            <span class="price-big {price_class}">{fmt_price(price)}</span>
            <span class="badge {badge_class}">{pct_str}</span>
          </div>
          <div class="stat-grid">
            <div class="stat-box">
              <div class="stat-label">24h Change</div>
              <div class="stat-val" style="color:{'#3fb950' if pct>=0 else '#f85149'}">{pct_str}</div>
            </div>
            <div class="stat-box">
              <div class="stat-label">24h High</div>
              <div class="stat-val stat-high">{fmt_price(high)}</div>
            </div>
            <div class="stat-box">
              <div class="stat-label">24h Low</div>
              <div class="stat-val stat-low">{fmt_price(low)}</div>
            </div>
            <div class="stat-box">
              <div class="stat-label">24h Volume</div>
              <div class="stat-val">{fmt_vol(vol)}</div>
            </div>
          </div>
        </div>
        """, unsafe_allow_html=True)

    else:
        st.markdown(f"""
        <div class="card">
          <span style="color:#f85149">⚠ Could not fetch price for <b>{symbol}</b>. Check the symbol.</span>
        </div>
        """, unsafe_allow_html=True)
        price = None

    # ── Chart ──
    chart_mode = st.radio(
        "Chart interval", ["Live (1m ticks)", "5m", "15m", "1h", "4h", "1d"],
        horizontal=True, label_visibility="collapsed"
    )
    interval_map = {
        "Live (1m ticks)": "1m", "5m": "5m", "15m": "15m",
        "1h": "1h", "4h": "4h", "1d": "1d"
    }
    interval = interval_map[chart_mode]
    times, closes = fetch_klines(symbol, interval)

    if closes:
        import pandas as pd
        from datetime import datetime
        df = pd.DataFrame({
            "time": [datetime.utcfromtimestamp(t / 1000) for t in times],
            "price": closes
        }).set_index("time")
        st.line_chart(df, color="#f0b429", use_container_width=True, height=220)
    else:
        st.info("Chart data unavailable.")

    # ── Recent Trades ──
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("**Recent Trades**")
    trades = fetch_recent_trades(symbol, limit=15)
    if trades:
        rows_html = ""
        for t in reversed(trades):
            tp = float(t["price"])
            tq = float(t["qty"])
            is_buy = not t["isBuyerMaker"]
            side_class = "trade-buy" if is_buy else "trade-sell"
            from datetime import datetime
            ts = datetime.utcfromtimestamp(t["time"] / 1000).strftime("%H:%M:%S")
            rows_html += f"""
            <div class="trade-row">
              <span class="{side_class}">{fmt_price(tp)}</span>
              <span style="color:#8b949e">{tq:.4f}</span>
              <span class="trade-time">{ts}</span>
            </div>"""
        st.markdown(rows_html, unsafe_allow_html=True)
    else:
        st.markdown('<span style="color:#8b949e;font-size:0.85rem">No trade data.</span>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)


# ══════════════════════════════════════════
# RIGHT PANEL — Order Form
# ══════════════════════════════════════════
with right:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("**Place Order**")

    order_symbol = st.text_input("Symbol ", value="BTCUSDT").upper().strip()

    side = st.radio("Side", ["BUY", "SELL"], horizontal=True)

    order_type = st.selectbox("Order Type", ["MARKET", "LIMIT", "STOP_LIMIT"])

    quantity = st.number_input("Quantity", min_value=0.0, step=0.001, format="%.4f")

    limit_price = None
    stop_price_val = None

    if order_type in ["LIMIT", "STOP_LIMIT"]:
        col_p, col_fill = st.columns([3, 1])
        with col_p:
            limit_price = st.number_input("Limit Price (USDT)", min_value=0.0, step=0.01, format="%.2f")
        with col_fill:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("↑ Live", key="fill_price", help="Fill with current live price"):
                if st.session_state.last_price:
                    limit_price = st.session_state.last_price
                    st.toast(f"Filled: {fmt_price(limit_price)}")

    if order_type == "STOP_LIMIT":
        col_sp, col_sfill = st.columns([3, 1])
        with col_sp:
            stop_price_val = st.number_input("Stop Trigger Price (USDT)", min_value=0.0, step=0.01, format="%.2f")
        with col_sfill:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("↑ Live", key="fill_stop", help="Fill with current live price"):
                if st.session_state.last_price:
                    stop_price_val = st.session_state.last_price
                    st.toast(f"Filled: {fmt_price(stop_price_val)}")

    st.markdown("<br>", unsafe_allow_html=True)

    if st.button("⚡ Place Order"):
        try:
            v_symbol    = validate_symbol(order_symbol)
            v_side      = validate_side(side)
            v_type      = validate_order_type(order_type)
            v_qty       = validate_quantity(quantity)
            v_price     = validate_price(limit_price if limit_price else None, order_type)
            v_stop      = validate_stop_price(stop_price_val if stop_price_val else None, order_type)

            service = OrderService()
            if order_type == "MARKET":
                resp = service.create_market_order(v_symbol, v_side, v_qty)
            elif order_type == "LIMIT":
                resp = service.create_limit_order(v_symbol, v_side, v_qty, v_price)
            elif order_type == "STOP_LIMIT":
                resp = service.create_stop_limit_order(v_symbol, v_side, v_qty, v_price, v_stop)

            st.session_state.order_result = {"success": True, "data": resp}

        except ValueError as e:
            st.session_state.order_result = {"success": False, "error": str(e)}
        except Exception as e:
            st.session_state.order_result = {"success": False, "error": str(e)}

    # ── Order Result ──
    result = st.session_state.order_result
    if result:
        if result["success"]:
            d = result["data"]
            rows = ""
            display_fields = ["orderId", "symbol", "type", "side", "status",
                               "origQty", "executedQty", "avgPrice", "price", "stopPrice"]
            for k in display_fields:
                v = d.get(k)
                if v is None or v == "": continue
                val_html = f'<span class="status-pill">{v}</span>' if k == "status" else str(v)
                rows += f'<div class="order-row"><span class="order-key">{k}</span><span class="order-val">{val_html}</span></div>'
            st.markdown(f'<div class="order-success">{rows}<p style="color:#3fb950;margin-top:10px;font-weight:600">✓ Order placed successfully!</p></div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="order-error"><span style="color:#f85149;font-weight:600">✗ Error:</span> {result["error"]}</div>', unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────
# Auto-refresh
# ─────────────────────────────────────────────────────────────
if auto_refresh:
    time.sleep(3)
    st.rerun()