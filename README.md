# ⚡ Binance Futures Testnet Trading Bot

A Python trading bot for placing orders on Binance Futures Testnet (USDT-M), with three interfaces: a non-interactive CLI, an interactive CLI, a Flask web UI, and a Streamlit web UI — all with live price feeds.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py            # Makes 'bot' a Python package
│   ├── client.py              # Binance API client wrapper
│   ├── orders.py              # Order placement logic (Market, Limit, Stop-Limit)
│   ├── validators.py          # Input validation for all order parameters
│   └── logging_config.py      # Rotating file logger (5MB, 3 backups)
├── cli.py                     # CLI entry point — interactive + non-interactive modes
├── ui.py                      # Flask web UI with live price feed (WebSocket)
├── streamlit_ui.py            # Streamlit web UI with live price feed (REST polling)
├── requirements.txt           # Python dependencies
├── .env                       # API keys — create this yourself, never commit it
└── README.md
```

---

## Setup

### 1. Get Testnet API Keys

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with your GitHub account
3. Click **API Key** → generate a new key pair
4. Copy your API Key and Secret

### 2. Create `.env` file

Create a `.env` file in the project root:

```
BINANCE_API_KEY=your_api_key_here
BINANCE_API_SECRET=your_api_secret_here
```

> ⚠️ Never commit this file to GitHub. Add `.env` to your `.gitignore`.

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

---

## Running the Bot

There are **four ways** to use the bot:

---

### Option A — Interactive CLI (guided prompts)

Run without any arguments to enter a guided step-by-step mode:

```bash
python cli.py
```

Or force it explicitly with the flag:

```bash
python cli.py --interactive
```

You will be prompted to:
- Enter a symbol (e.g. `BTCUSDT`)
- Select side (`1` for BUY, `2` for SELL)
- Select order type (`1` MARKET, `2` LIMIT, `3` STOP_LIMIT)
- Enter quantity and price(s)
- Confirm before placing the order

Invalid input is caught at each step and you are re-prompted — the bot never crashes on bad input.

---

### Option B — Non-Interactive CLI (scripting / automation)

Pass all arguments directly on the command line.

#### Market Order
```bash
python cli.py --symbol BTCUSDT --side BUY --order-type MARKET --quantity 0.001
```

#### Limit Order
```bash
python cli.py --symbol BTCUSDT --side SELL --order-type LIMIT --quantity 0.001 --price 60000
```

#### Stop-Limit Order
```bash
python cli.py --symbol BTCUSDT --side BUY --order-type STOP_LIMIT --quantity 0.001 --price 58000 --stop-price 58500
```

> `--price` = the limit price to execute at once triggered  
> `--stop-price` = the trigger price that activates the order

#### All CLI arguments

| Argument | Required | Description |
|---|---|---|
| `--symbol` | Yes | Trading pair, e.g. `BTCUSDT` |
| `--side` | Yes | `BUY` or `SELL` |
| `--order-type` | Yes | `MARKET`, `LIMIT`, or `STOP_LIMIT` |
| `--quantity` | Yes | Order quantity (e.g. `0.001`) |
| `--price` | For LIMIT / STOP_LIMIT | Limit execution price |
| `--stop-price` | For STOP_LIMIT only | Stop trigger price |
| `--interactive` / `-i` | No | Force interactive mode |

---

### Option C — Flask Web UI (live WebSocket price feed)

```bash
python ui.py
```

Then open [http://localhost:8080](http://localhost:8080) in your browser.

To use a different port:

```bash
python ui.py --port 9000
```

**Features:**
- Live BTC/any symbol price ticker updating in real time via **Binance WebSocket**
- Price flashes green (up) / red (down) on every tick
- 24h stats bar: Change %, High, Low, Volume
- Live price chart with interval selector: `Live ticks / 1m / 5m / 1h`
- Recent trades feed (last 20 trades, green = buy, red = sell)
- Watch any symbol by typing it in the top input and clicking Watch
- BUY / SELL toggle buttons
- Order type dropdown — price fields appear/hide automatically
- "Click to fill" link to auto-populate price fields with the current live price
- Order response displayed with status badge after placing

> **Note:** Live prices come from Binance's public stream (no API key needed). Orders are still placed on the testnet.

---

### Option D — Streamlit Web UI (live REST polling price feed)

```bash
streamlit run streamlit_ui.py
```

Browser opens automatically at [http://localhost:8501](http://localhost:8501).

**Features:**
- Live price ticker, 24h stats, price flash (green/red) — refreshes every 3 seconds
- Price chart with interval selector: `Live 1m / 5m / 15m / 1h / 4h / 1d`
- Recent trades table (last 15 trades)
- Full order form: MARKET, LIMIT, STOP_LIMIT with validation
- "↑ Live" button to auto-fill current price into price fields
- Auto-refresh toggle (on/off)
- Order result panel with status display

> **Flask vs Streamlit:** Flask uses a true WebSocket for real-time push (instant updates). Streamlit uses REST polling every 3 seconds — slightly delayed but simpler to run with no extra setup.

---

## Order Types

| Type | Required Parameters | Description |
|---|---|---|
| `MARKET` | symbol, side, quantity | Executes immediately at the best available market price |
| `LIMIT` | symbol, side, quantity, price | Executes only at your specified price or better (GTC) |
| `STOP_LIMIT` | symbol, side, quantity, price, stop-price | Activates at `stop-price`, then places a limit order at `price` |

### Stop-Limit explained

A Stop-Limit has two prices:
- **Stop price** — the trigger. When the market hits this, the order activates.
- **Limit price** — the execution price. Once activated, the order fills at this price or better.

Example (stop-loss): You hold BTC at $95,000. To cap your loss:
```
--stop-price 92500   # triggers when BTC drops to $92,500
--price 92000        # sells at $92,000 or better once triggered
```

---

## Logging

All API requests, responses, and errors are logged automatically to `logs/trading.log`.

- **Rotating log:** max 5MB per file, keeps the last 3 backup files
- **Log format:** `timestamp | LEVEL | module | message`

Example entries:
```
2025-01-15 10:23:44,123 | INFO  | bot.client | Sending order request: {'symbol': 'BTCUSDT', 'side': 'BUY', 'type': 'MARKET', 'quantity': 0.001}
2025-01-15 10:23:44,891 | INFO  | bot.client | Received response: {'orderId': 123456, 'status': 'FILLED', 'avgPrice': '95000.00', ...}
2025-01-15 10:25:11,002 | ERROR | bot.client | API error: APIError(code=-1111): Precision is over the maximum defined for this asset
```

---

## Common Errors

| Error | Cause | Fix |
|---|---|---|
| `API credentials not found` | `.env` file missing or keys empty | Create `.env` with your testnet keys |
| `Only USDT-M futures symbols allowed` | Symbol doesn't end in `USDT` | Use `BTCUSDT`, `ETHUSDT`, etc. |
| `Price is required` | Forgot `--price` for a LIMIT order | Add the `--price` argument |
| `--stop-price is required` | Forgot `--stop-price` for STOP_LIMIT | Add `--stop-price` argument |
| `APIError: -1111` | Too many decimal places in quantity | Use `0.001` not `0.00012345` |
| `APIError: -2019` | Insufficient margin on testnet account | Go to testnet site and claim test funds |
| `Address already in use` (Flask) | Port 8080 is taken | Run `python ui.py --port 9000` |

---

## Assumptions

- Only **USDT-M** perpetual futures symbols are supported (must end in `USDT`)
- Stop-Limit orders use Binance's `STOP` type with separate `stopPrice` (trigger) and `price` (limit execution)
- Testnet base URL is hardcoded to `https://testnet.binancefuture.com/fapi`
- All limit-based orders use `timeInForce=GTC` (Good Till Cancelled)
- Quantity precision must match Binance's rules for each symbol (e.g. BTCUSDT minimum is `0.001`)
- Live price data in both UIs comes from the real Binance public API — testnet does not provide a public price feed, so real prices are used for reference (standard practice)