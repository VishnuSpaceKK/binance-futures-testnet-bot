# Binance Futures Testnet Trading Bot

A CLI bot that places MARKET, LIMIT, and STOP_LIMIT orders on Binance
Futures Testnet (USDT-M).

## Setup

1. Register at https://testnet.binancefuture.com (no KYC needed) and
   generate an API key + secret from the dashboard.

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Set your credentials as environment variables:
   ```bash
   export BINANCE_TESTNET_API_KEY="your_key"
   export BINANCE_TESTNET_API_SECRET="your_secret"
   ```
   (Windows PowerShell: `$env:BINANCE_TESTNET_API_KEY = "your_key"`)

## How to Run

**Interactive mode** (guided prompts, no flags to remember):
```bash
python cli.py
```

**Market order:**
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

**Limit order:**
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 65000
```

**Stop-limit order:**
```bash
python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT --quantity 0.01 --price 64000 --stop-price 64500
```

Logs are written to `logs/trading_bot.log`.

## Assumptions

- Only USDT-M Futures Testnet is supported (not Spot or Coin-M).
- Prices/quantities aren't auto-rounded to Binance's tick/lot size —
  invalid precision will be rejected by the API, not caught locally.
- LIMIT and STOP_LIMIT orders use `timeInForce=GTC`.
- One order per run — no cancel/modify commands.
