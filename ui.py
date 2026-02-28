"""
Trading Bot Web UI with Live Price Feed.
Run with: python ui.py
Then open http://localhost:8080 in your browser.

Live prices are pulled from Binance's PUBLIC WebSocket stream (no API key needed).
The testnet doesn't have a public WS price stream, so prices come from the real
Binance stream -- this is fine and standard practice (prices are public data).
Orders are still placed on the testnet.
"""

from flask import Flask, render_template_string, request, jsonify
import logging
from bot.logging_config import setup_logging
from bot.validators import validate_symbol, validate_side, validate_order_type, validate_quantity, validate_price, validate_stop_price
from bot.orders import OrderService

setup_logging()
app = Flask(__name__)

HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Binance Futures Testnet Bot</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: 'Segoe UI', sans-serif; background: #0d1117; color: #e6edf3; min-height: 100vh; }
  .layout { display: flex; gap: 20px; padding: 24px; max-width: 1100px; margin: 0 auto; }
  .left-panel { flex: 1; min-width: 0; }
  .right-panel { width: 400px; flex-shrink: 0; }
  .header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; }
  .header h1 { color: #f0b429; font-size: 1.3rem; }
  .testnet-badge { background: #1a2a3a; border: 1px solid #1f6feb; color: #58a6ff; font-size: 0.75rem; padding: 3px 10px; border-radius: 20px; }
  .ticker-card { background: #161b22; border: 1px solid #30363d; border-radius: 12px; padding: 20px; margin-bottom: 16px; }
  .ticker-symbol-row { display: flex; align-items: center; gap: 12px; margin-bottom: 14px; }
  .ticker-symbol-row input { background: #0d1117; border: 1px solid #30363d; border-radius: 8px; color: #e6edf3; font-size: 0.9rem; padding: 6px 10px; width: 140px; text-transform: uppercase; outline: none; }
  .ticker-symbol-row input:focus { border-color: #f0b429; }
  .watch-btn { padding: 6px 14px; background: #21262d; border: 1px solid #30363d; border-radius: 8px; color: #e6edf3; cursor: pointer; font-size: 0.85rem; transition: all 0.2s; }
  .watch-btn:hover { border-color: #f0b429; color: #f0b429; }
  .price-display { display: flex; align-items: flex-end; gap: 14px; flex-wrap: wrap; }
  .current-price { font-size: 2.4rem; font-weight: 700; font-variant-numeric: tabular-nums; transition: color 0.3s; }
  .price-up { color: #3fb950; }
  .price-down { color: #f85149; }
  .price-neutral { color: #e6edf3; }
  .price-change { font-size: 1rem; padding: 3px 10px; border-radius: 6px; font-weight: 600; }
  .change-up { background: #1a3a2a; color: #3fb950; }
  .change-down { background: #3a1a1a; color: #f85149; }
  .stats-row { display: flex; gap: 0; margin-top: 16px; border-top: 1px solid #30363d; padding-top: 14px; }
  .stat { flex: 1; text-align: center; border-right: 1px solid #30363d; }
  .stat:last-child { border-right: none; }
  .stat-label { font-size: 0.72rem; color: #8b949e; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 4px; }
  .stat-val { font-size: 0.95rem; font-weight: 600; color: #e6edf3; font-variant-numeric: tabular-nums; }
  .stat-val.high { color: #3fb950; }
  .stat-val.low { color: #f85149; }
  .chart-card { background: #161b22; border: 1px solid #30363d; border-radius: 12px; padding: 16px; margin-bottom: 16px; }
  .chart-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
  .chart-title { font-size: 0.82rem; color: #8b949e; text-transform: uppercase; letter-spacing: 0.05em; }
  .chart-range { display: flex; gap: 6px; }
  .range-btn { padding: 2px 8px; border-radius: 4px; border: 1px solid #30363d; background: transparent; color: #8b949e; cursor: pointer; font-size: 0.78rem; transition: all 0.15s; }
  .range-btn.active { background: #21262d; border-color: #f0b429; color: #f0b429; }
  .trades-card { background: #161b22; border: 1px solid #30363d; border-radius: 12px; padding: 16px; }
  .trades-header { font-size: 0.82rem; color: #8b949e; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 10px; }
  .trade-row { display: flex; justify-content: space-between; font-size: 0.82rem; padding: 3px 0; border-bottom: 1px solid rgba(255,255,255,0.03); font-variant-numeric: tabular-nums; }
  .trade-row:last-child { border-bottom: none; }
  .trade-buy { color: #3fb950; }
  .trade-sell { color: #f85149; }
  .trade-time { color: #8b949e; font-size: 0.76rem; }
  .ws-status { display: flex; align-items: center; gap: 6px; font-size: 0.78rem; color: #8b949e; }
  .ws-dot { width: 7px; height: 7px; border-radius: 50%; background: #8b949e; }
  .ws-dot.connected { background: #3fb950; box-shadow: 0 0 6px #3fb950; }
  .ws-dot.connecting { background: #f0b429; animation: pulse 1s infinite; }
  .ws-dot.error { background: #f85149; }
  @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.3} }
  .card { background: #161b22; border: 1px solid #30363d; border-radius: 12px; padding: 22px; }
  .card-title { font-size: 0.9rem; font-weight: 600; color: #e6edf3; margin-bottom: 16px; }
  label { display: block; font-size: 0.78rem; color: #8b949e; margin-bottom: 5px; margin-top: 14px; text-transform: uppercase; letter-spacing: 0.05em; }
  input[type=text], input[type=number], select { width: 100%; padding: 10px 12px; background: #0d1117; border: 1px solid #30363d; border-radius: 8px; color: #e6edf3; font-size: 0.92rem; outline: none; transition: border 0.2s; }
  input:focus, select:focus { border-color: #f0b429; }
  .side-group { display: flex; gap: 10px; margin-top: 5px; }
  .side-btn { flex: 1; padding: 10px; border: 1px solid #30363d; border-radius: 8px; background: #0d1117; color: #8b949e; cursor: pointer; font-size: 0.92rem; transition: all 0.2s; }
  .side-btn.buy.active { background: #1a3a2a; border-color: #3fb950; color: #3fb950; font-weight: 600; }
  .side-btn.sell.active { background: #3a1a1a; border-color: #f85149; color: #f85149; font-weight: 600; }
  .use-price-hint { font-size: 0.74rem; color: #8b949e; margin-top: 4px; }
  .use-price-hint span { color: #58a6ff; cursor: pointer; text-decoration: underline; }
  .use-price-hint span:hover { color: #f0b429; }
  .submit-btn { width: 100%; margin-top: 20px; padding: 12px; background: #f0b429; color: #0d1117; font-size: 1rem; font-weight: 700; border: none; border-radius: 8px; cursor: pointer; transition: opacity 0.2s; }
  .submit-btn:hover { opacity: 0.88; }
  .submit-btn:disabled { opacity: 0.4; cursor: not-allowed; }
  #result { margin-top: 16px; border-radius: 8px; padding: 14px 16px; font-size: 0.85rem; display: none; }
  #result.success { background: #1a3a2a; border: 1px solid #3fb950; }
  #result.error { background: #3a1a1a; border: 1px solid #f85149; }
  .result-row { display: flex; justify-content: space-between; padding: 4px 0; border-bottom: 1px solid rgba(255,255,255,0.05); }
  .result-row:last-child { border-bottom: none; }
  .result-key { color: #8b949e; }
  .result-val { color: #e6edf3; font-weight: 500; }
  .status-badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 0.78rem; font-weight: 600; }
  .status-NEW, .status-FILLED, .status-PARTIALLY_FILLED { background: #1a3a2a; color: #3fb950; }
  .hidden { display: none !important; }
  select option { background: #161b22; }
  @media (max-width: 780px) { .layout { flex-direction: column; padding: 12px; } .right-panel { width: 100%; } }
</style>
</head>
<body>
<div class="layout">

  <!-- LEFT: Live Price Panel -->
  <div class="left-panel">
    <div class="header">
      <h1>⚡ Binance Futures Bot</h1>
      <span class="testnet-badge">TESTNET</span>
    </div>

    <!-- Ticker -->
    <div class="ticker-card">
      <div class="ticker-symbol-row">
        <input type="text" id="watchSymbol" value="BTCUSDT" placeholder="BTCUSDT" maxlength="12">
        <button class="watch-btn" onclick="changeSymbol()">Watch</button>
        <div class="ws-status">
          <div class="ws-dot connecting" id="wsDot"></div>
          <span id="wsLabel">Connecting...</span>
        </div>
      </div>
      <div class="price-display">
        <div class="current-price price-neutral" id="currentPrice">$ ——————</div>
        <div class="price-change" id="priceChange" style="display:none"></div>
      </div>
      <div class="stats-row">
        <div class="stat"><div class="stat-label">24h Change</div><div class="stat-val" id="stat24hChange">–</div></div>
        <div class="stat"><div class="stat-label">24h High</div><div class="stat-val high" id="stat24hHigh">–</div></div>
        <div class="stat"><div class="stat-label">24h Low</div><div class="stat-val low" id="stat24hLow">–</div></div>
        <div class="stat"><div class="stat-label">24h Volume</div><div class="stat-val" id="stat24hVol">–</div></div>
      </div>
    </div>

    <!-- Chart -->
    <div class="chart-card">
      <div class="chart-header">
        <div class="chart-title" id="chartTitle">Price — last 100 ticks</div>
        <div class="chart-range">
          <button class="range-btn active" onclick="setChartMode('ticks', this)">Live</button>
          <button class="range-btn" onclick="setChartMode('1m', this)">1m</button>
          <button class="range-btn" onclick="setChartMode('5m', this)">5m</button>
          <button class="range-btn" onclick="setChartMode('1h', this)">1h</button>
        </div>
      </div>
      <canvas id="priceChart" height="180"></canvas>
    </div>

    <!-- Recent Trades -->
    <div class="trades-card">
      <div class="trades-header">Recent Trades</div>
      <div id="tradesList"><div style="color:#8b949e;font-size:0.85rem">Waiting for trades...</div></div>
    </div>
  </div>

  <!-- RIGHT: Order Form -->
  <div class="right-panel">
    <div class="card">
      <div class="card-title">Place Order</div>
      <label>Symbol</label>
      <input type="text" id="symbol" value="BTCUSDT" placeholder="e.g. BTCUSDT" style="text-transform:uppercase">
      <label>Side</label>
      <div class="side-group">
        <button class="side-btn buy active" onclick="setSide('BUY')">▲ BUY</button>
        <button class="side-btn sell" onclick="setSide('SELL')">▼ SELL</button>
      </div>
      <input type="hidden" id="side" value="BUY">
      <label>Order Type</label>
      <select id="order_type" onchange="updateFields()">
        <option value="MARKET">MARKET</option>
        <option value="LIMIT">LIMIT</option>
        <option value="STOP_LIMIT">STOP_LIMIT</option>
      </select>
      <label>Quantity</label>
      <input type="number" id="quantity" placeholder="e.g. 0.001" step="0.001" min="0">
      <div id="price-row" class="hidden">
        <label>Limit Price (USDT)</label>
        <input type="number" id="price" placeholder="e.g. 60000" step="0.01" min="0">
        <div class="use-price-hint">Use live price: <span onclick="fillLivePrice('price')">click to fill ↑</span></div>
      </div>
      <div id="stop-price-row" class="hidden">
        <label>Stop Trigger Price (USDT)</label>
        <input type="number" id="stop_price" placeholder="e.g. 58500" step="0.01" min="0">
        <div class="use-price-hint">Use live price: <span onclick="fillLivePrice('stop_price')">click to fill ↑</span></div>
      </div>
      <button class="submit-btn" onclick="placeOrder()" id="submitBtn">Place Order</button>
      <div id="result"></div>
    </div>
  </div>
</div>

<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<script>
let currentSymbol = 'BTCUSDT';
let lastPrice = null;
let ws = null;
let tradesWs = null;
let chartMode = 'ticks';
const tickPrices = [], tickLabels = [];
const MAX_TICKS = 100;

// ── Chart ──
const ctx = document.getElementById('priceChart').getContext('2d');
const chart = new Chart(ctx, {
  type: 'line',
  data: { labels: tickLabels, datasets: [{ label: 'Price', data: tickPrices, borderColor: '#f0b429', borderWidth: 1.5, pointRadius: 0, fill: true, backgroundColor: 'rgba(240,180,41,0.07)', tension: 0.3 }] },
  options: {
    animation: false, responsive: true,
    plugins: { legend: { display: false }, tooltip: { mode: 'index', intersect: false, callbacks: { label: c => '$' + Number(c.raw).toLocaleString('en-US', {minimumFractionDigits:2,maximumFractionDigits:2}) } } },
    scales: {
      x: { display: false },
      y: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#8b949e', font: {size:11}, callback: v => '$' + Number(v).toLocaleString('en-US', {maximumFractionDigits:0}) } }
    }
  }
});

// ── Price WebSocket ──
function connectPriceWS(symbol) {
  if (ws) { ws.onclose = null; ws.close(); }
  setWsStatus('connecting');
  ws = new WebSocket('wss://stream.binance.com:9443/ws/' + symbol.toLowerCase() + '@miniTicker');
  ws.onopen = () => setWsStatus('connected');
  ws.onerror = () => setWsStatus('error');
  ws.onclose = () => { setWsStatus('connecting'); setTimeout(() => connectPriceWS(symbol), 3000); };
  ws.onmessage = (e) => {
    const d = JSON.parse(e.data);
    const price = parseFloat(d.c), open = parseFloat(d.o), high = parseFloat(d.h), low = parseFloat(d.l), vol = parseFloat(d.v);
    updatePriceDisplay(price, open);
    update24hStats(price, open, high, low, vol);
    if (chartMode === 'ticks') {
      tickPrices.push(price);
      tickLabels.push(new Date().toLocaleTimeString('en-US', {hour12:false}));
      if (tickPrices.length > MAX_TICKS) { tickPrices.shift(); tickLabels.shift(); }
      chart.update('none');
    }
  };
}

// ── Trades WebSocket ──
function connectTradesWS(symbol) {
  if (tradesWs) { tradesWs.onclose = null; tradesWs.close(); }
  const trades = [];
  tradesWs = new WebSocket('wss://stream.binance.com:9443/ws/' + symbol.toLowerCase() + '@trade');
  tradesWs.onmessage = (e) => {
    const d = JSON.parse(e.data);
    trades.unshift({ price: parseFloat(d.p), qty: parseFloat(d.q), isBuy: !d.m, time: new Date(d.T).toLocaleTimeString('en-US', {hour12:false}) });
    if (trades.length > 20) trades.pop();
    document.getElementById('tradesList').innerHTML = trades.map(t =>
      `<div class="trade-row"><span class="${t.isBuy?'trade-buy':'trade-sell'}">$${t.price.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})}</span><span style="color:#8b949e">${t.qty.toFixed(4)}</span><span class="trade-time">${t.time}</span></div>`
    ).join('');
  };
}

// ── Klines for chart modes ──
async function loadKlines(symbol, interval) {
  try {
    const resp = await fetch(`https://api.binance.com/api/v3/klines?symbol=${symbol}&interval=${interval}&limit=100`);
    const data = await resp.json();
    tickPrices.length = 0; tickLabels.length = 0;
    data.forEach(k => { tickPrices.push(parseFloat(k[4])); tickLabels.push(new Date(k[0]).toLocaleTimeString('en-US',{hour12:false})); });
    chart.update();
  } catch(e) { console.error('Kline load failed', e); }
}

function setChartMode(mode, btn) {
  chartMode = mode;
  document.querySelectorAll('.range-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  const titles = { ticks: 'Price — last 100 ticks', '1m': '1-Minute Candles', '5m': '5-Minute Candles', '1h': '1-Hour Candles' };
  document.getElementById('chartTitle').textContent = titles[mode];
  if (mode === 'ticks') { tickPrices.length = 0; tickLabels.length = 0; chart.update(); }
  else loadKlines(currentSymbol, mode);
}

// ── Display helpers ──
function updatePriceDisplay(price, open) {
  const el = document.getElementById('currentPrice');
  const changeEl = document.getElementById('priceChange');
  el.textContent = '$' + price.toLocaleString('en-US', {minimumFractionDigits:2, maximumFractionDigits:2});
  if (lastPrice !== null) {
    el.className = 'current-price ' + (price > lastPrice ? 'price-up' : price < lastPrice ? 'price-down' : 'price-neutral');
    setTimeout(() => el.className = 'current-price price-neutral', 600);
  }
  lastPrice = price;
  const pct = (price - open) / open * 100;
  changeEl.style.display = 'inline';
  changeEl.textContent = (pct >= 0 ? '+' : '') + pct.toFixed(2) + '%';
  changeEl.className = 'price-change ' + (pct >= 0 ? 'change-up' : 'change-down');
}

function update24hStats(price, open, high, low, vol) {
  const pct = (price - open) / open * 100;
  const fmt = n => '$' + n.toLocaleString('en-US', {minimumFractionDigits:2, maximumFractionDigits:2});
  const fmtVol = n => n >= 1e9 ? (n/1e9).toFixed(2)+'B' : n >= 1e6 ? (n/1e6).toFixed(2)+'M' : n.toFixed(0);
  const chEl = document.getElementById('stat24hChange');
  chEl.textContent = (pct >= 0 ? '+' : '') + pct.toFixed(2) + '%';
  chEl.style.color = pct >= 0 ? '#3fb950' : '#f85149';
  document.getElementById('stat24hHigh').textContent = fmt(high);
  document.getElementById('stat24hLow').textContent = fmt(low);
  document.getElementById('stat24hVol').textContent = fmtVol(vol);
}

function setWsStatus(state) {
  document.getElementById('wsDot').className = 'ws-dot ' + state;
  document.getElementById('wsLabel').textContent = {connected:'Live', connecting:'Connecting...', error:'Disconnected'}[state];
}

function changeSymbol() {
  const sym = document.getElementById('watchSymbol').value.toUpperCase().trim();
  if (!sym) return;
  currentSymbol = sym; lastPrice = null;
  tickPrices.length = 0; tickLabels.length = 0;
  document.getElementById('currentPrice').textContent = '$ ——————';
  connectPriceWS(sym); connectTradesWS(sym);
  if (chartMode !== 'ticks') loadKlines(sym, chartMode);
}

function fillLivePrice(fieldId) {
  if (lastPrice) document.getElementById(fieldId).value = lastPrice.toFixed(2);
}

// ── Order Form ──
function setSide(side) {
  document.getElementById('side').value = side;
  document.querySelectorAll('.side-btn').forEach(b => b.classList.remove('active'));
  document.querySelector('.side-btn.' + side.toLowerCase()).classList.add('active');
}

function updateFields() {
  const type = document.getElementById('order_type').value;
  document.getElementById('price-row').classList.toggle('hidden', type === 'MARKET');
  document.getElementById('stop-price-row').classList.toggle('hidden', type !== 'STOP_LIMIT');
}

async function placeOrder() {
  const btn = document.getElementById('submitBtn');
  const result = document.getElementById('result');
  btn.disabled = true; btn.textContent = 'Placing order...'; result.style.display = 'none';
  const payload = {
    symbol: document.getElementById('symbol').value.toUpperCase(),
    side: document.getElementById('side').value,
    order_type: document.getElementById('order_type').value,
    quantity: parseFloat(document.getElementById('quantity').value),
    price: parseFloat(document.getElementById('price').value) || null,
    stop_price: parseFloat(document.getElementById('stop_price').value) || null,
  };
  try {
    const resp = await fetch('/place_order', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload) });
    const data = await resp.json();
    result.style.display = 'block';
    if (data.success) {
      result.className = 'success';
      const fields = ['orderId','symbol','type','side','status','origQty','executedQty','avgPrice','price','stopPrice'];
      result.innerHTML = fields.filter(k => data.order[k] !== undefined && data.order[k] !== '').map(k =>
        `<div class="result-row"><span class="result-key">${k}</span><span class="result-val">${k==='status'?`<span class="status-badge status-${data.order[k]}">${data.order[k]}</span>`:data.order[k]}</span></div>`
      ).join('');
    } else {
      result.className = 'error';
      result.innerHTML = `<strong style="color:#f85149">✗ Error:</strong> ${data.error}`;
    }
  } catch(e) {
    result.style.display = 'block'; result.className = 'error';
    result.innerHTML = `<strong style="color:#f85149">✗ Network Error:</strong> ${e.message}`;
  }
  btn.disabled = false; btn.textContent = 'Place Order';
}

// ── Init ──
connectPriceWS(currentSymbol);
connectTradesWS(currentSymbol);
</script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/place_order", methods=["POST"])
def place_order():
    data = request.json
    try:
        symbol = validate_symbol(data.get("symbol", ""))
        side = validate_side(data.get("side", ""))
        order_type = validate_order_type(data.get("order_type", ""))
        quantity = validate_quantity(float(data.get("quantity") or 0))
        price = validate_price(data.get("price"), order_type)
        stop_price = validate_stop_price(data.get("stop_price"), order_type)
    except (ValueError, TypeError) as e:
        return jsonify({"success": False, "error": str(e)})

    try:
        service = OrderService()
        if order_type == "MARKET":
            response = service.create_market_order(symbol, side, quantity)
        elif order_type == "LIMIT":
            response = service.create_limit_order(symbol, side, quantity, price)
        elif order_type == "STOP_LIMIT":
            response = service.create_stop_limit_order(symbol, side, quantity, price, stop_price)
        return jsonify({"success": True, "order": response})
    except Exception as e:
        logging.exception("Failed to place order via UI")
        return jsonify({"success": False, "error": str(e)})


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8080, help="Port to run on (default: 8080)")
    args = parser.parse_args()
    print(f"🚀 Starting Web UI at http://localhost:{args.port}")
    app.run(debug=False, host="0.0.0.0", port=args.port)