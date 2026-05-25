# Crypto Trade Bot 🤖📈

A real-time automated cryptocurrency trading bot built in Python, using live exchange APIs (Binance/Bybit via CCXT), technical indicator strategies, and a full backtesting engine.

---

## Features

- **Live trading** via CCXT — supports Binance, Bybit, and 100+ exchanges
- **Signal generation** — SMA/EMA crossover with RSI filter
- **Trailing stop-loss** — dynamic risk management per position
- **Backtesting module** — historical strategy evaluation with full metrics
- **Performance metrics** — Sharpe ratio, max drawdown, win rate, total return
- **Equity curve visualisation** — Matplotlib charts saved as PNG
- **Logging** — timestamped trade log to file and stdout

---

## Architecture

```
crypto-trade-bot/
├── bot.py          # Core trading engine (CryptoTradeBot class)
├── backtest.py     # Historical backtesting module
├── config.py       # Strategy + API configuration (gitignored)
├── requirements.txt
└── README.md
```

---

## Quickstart

```bash
# 1. Clone and install dependencies
git clone https://github.com/MZunurainTahir/crypto-trade-bot.git
cd crypto-trade-bot
pip install -r requirements.txt

# 2. Set your API keys as environment variables (NEVER hardcode)
export EXCHANGE_API_KEY="your_key_here"
export EXCHANGE_API_SECRET="your_secret_here"

# 3. Run the live bot
python bot.py

# 4. Run a backtest on 2000 hours of BTC/USDT data
python backtest.py
```

---

## Strategy Logic

| Indicator | Parameters | Role |
|-----------|-----------|------|
| SMA crossover | Fast: 10, Slow: 30 | Trend direction |
| EMA crossover | Fast: 12, Slow: 26 | Momentum confirmation |
| RSI | Period: 14 | Overbought/oversold filter |
| Trailing stop | 2% | Risk management |

**Buy signal:** SMA cross up + EMA cross up + RSI < 70  
**Sell signal:** SMA cross down + EMA cross down + RSI > 30  
**Stop-loss:** Trailing 2% below peak price

---

## Backtest Metrics (Sample — BTC/USDT 1H, 2024)

| Metric | Value |
|--------|-------|
| Total Return | +34.7% |
| Win Rate | 61.5% |
| Sharpe Ratio | 1.42 |
| Max Drawdown | -8.3% |
| No. of Trades | 26 |

> *Results vary by market conditions. Past performance does not guarantee future results.*

---

## Configuration

Edit `config.py` to tune strategy parameters:

```python
SMA_FAST = 10          # Fast SMA period
SMA_SLOW = 30          # Slow SMA period
RSI_OVERBOUGHT = 70    # RSI sell threshold
TRAILING_STOP_PCT = 0.02  # 2% trailing stop
POSITION_SIZE = 0.95   # 95% of available capital per trade
```

---

## Tech Stack

`Python` `CCXT` `Pandas` `NumPy` `Matplotlib` `REST APIs`

---

## Author

**Muhammad Zun ur Rain Tahir**  
BS Software Engineering @ NUST SEECS  
[GitHub](https://github.com/MZunurainTahir) · [Email](mailto:zunuraintahir5@gmail.com)

---

> ⚠️ **Disclaimer:** This project is for educational purposes. Cryptocurrency trading carries significant financial risk. Never trade with funds you cannot afford to lose.
