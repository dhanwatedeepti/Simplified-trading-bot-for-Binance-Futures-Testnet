# Simplified Trading Bot — Binance Futures Testnet (USDT-M)

A small, structured Python CLI application for placing MARKET, LIMIT, and
STOP_LIMIT orders on Binance Futures Testnet, with input validation,
structured logging, and clean error handling.

## Project Structure

```
trading_bot/
  bot/
    __init__.py
    client.py         # Binance Futures REST client (signing, requests, error translation)
    orders.py          # Order placement orchestration + result formatting
    validators.py       # CLI input validation, independent of API/CLI layers
    logging_config.py   # Rotating file logger + console logger setup
  cli.py                # CLI entry point (argparse)
  scripts/
    check_connectivity.py    # Verifies API keys / connectivity before trading
    generate_example_logs.py # Produces simulated example log entries (mocked HTTP)
  tests/
    test_validators.py  # Unit tests for validation logic (no network needed)
  logs/
    trading_bot.log     # Rotating log file (created on first run)
  requirements.txt
  .env.example
  README.md
```

## Setup

1. **Create a Binance Futures Testnet account** at
   https://testnet.binancefuture.com and generate an API key + secret
   (Account → API Key).

2. **Clone/download this repo and install dependencies:**
   ```bash
   python -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Configure credentials:**
   ```bash
   cp .env.example .env
   # then edit .env and paste in your testnet API key/secret
   ```

4. **(Recommended) Verify connectivity before trading:**
   ```bash
   python scripts/check_connectivity.py
   ```
   This pings the public endpoint, checks server time, and makes one signed
   request (account balance) to confirm your keys work.

## Usage

```bash
# Market order
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

# Limit order
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 65000

# Stop-limit order (bonus third order type)
python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT \
    --quantity 0.01 --price 60000 --stop-price 60500
```

Each run prints:
- an **order request summary** (echoing back validated/normalized input),
- the **order response** (`orderId`, `status`, `executedQty`, `avgPrice`),
- a clear **`[SUCCESS]` / `[FAILED]`** line.

All requests, responses, and errors are also written to `logs/trading_bot.log`
(rotates at 2MB, 5 backups kept). Console output stays at INFO level; the
file captures DEBUG-level detail including full request parameters and raw
response bodies (API secret/signature are never logged).

### CLI arguments

| Flag           | Required        | Notes                                   |
|----------------|-----------------|------------------------------------------|
| `--symbol`     | yes             | e.g. `BTCUSDT`                            |
| `--side`       | yes             | `BUY` or `SELL` (case-insensitive)        |
| `--type`       | yes             | `MARKET`, `LIMIT`, or `STOP_LIMIT`        |
| `--quantity`   | yes             | positive number                           |
| `--price`      | for LIMIT/STOP_LIMIT | limit price                          |
| `--stop-price` | for STOP_LIMIT  | trigger price                             |
| `--base-url`   | no              | defaults to `https://testnet.binancefuture.com` |

Invalid input (bad symbol shape, missing price for a LIMIT order, non-numeric
quantity, etc.) is rejected **before** any network call, with a specific
error message, and never reaches the API layer.

## Running tests

```bash
python -m unittest discover -s tests -v
```
These cover the validation layer only and require no network access or
credentials.

## About the log files in this repo

## About the log files in this repo

`logs/trading_bot.log` contains real request/response log entries from two
live orders placed against Binance Futures Testnet:
- a MARKET BUY order (orderId 18371810529)
- a LIMIT SELL order (orderId 18372350443)

To place additional test orders yourself:
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price <your price>

## Assumptions

- Only USDT-M Futures (`/fapi/v1/*` endpoints) are in scope, per the task.
- `LIMIT` orders default to `timeInForce=GTC` (not exposed as a flag, to keep
  the CLI surface small — could be added trivially if needed).
- Quantity/price precision (tick size / lot size) is validated by the
  Binance API itself; the client surfaces those rejections as
  `BinanceAPIError` with the exchange's own message rather than
  re-implementing per-symbol filter rules client-side.
- Credentials are read from environment variables (via `.env`), never
  passed on the command line, so they don't end up in shell history.
- `python-binance` was intentionally not used — direct signed REST calls via
  `requests` keep the request/response cycle fully visible for logging and
  make the error-translation logic (`BinanceAPIError` vs `BinanceNetworkError`)
  explicit rather than hidden inside a third-party SDK.

## Bonus implemented

- **Third order type**: `STOP_LIMIT` (maps to Binance's `STOP` order type
  with `price` + `stopPrice`).
- `scripts/check_connectivity.py` for a fast pre-flight sanity check.
