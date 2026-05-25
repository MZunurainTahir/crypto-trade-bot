"""
Crypto Trade Bot — Real-Time Automated Trading System
Author: Muhammad Zun ur Rain Tahir
GitHub: MZunurainTahir
"""

import ccxt
import pandas as pd
import numpy as np
import time
import logging
from datetime import datetime
from config import Config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler("trade_log.txt"), logging.StreamHandler()],
)
log = logging.getLogger(__name__)


class CryptoTradeBot:
    def __init__(self, exchange_id="binance", symbol="BTC/USDT", timeframe="1h"):
        self.cfg = Config()
        self.symbol = symbol
        self.timeframe = timeframe
        self.exchange = self._connect_exchange(exchange_id)
        self.position = None  # "long" | None
        self.entry_price = None
        self.trailing_stop = None

    # ── Exchange connection ──────────────────────────────────────────────────

    def _connect_exchange(self, exchange_id):
        exchange_class = getattr(ccxt, exchange_id)
        exchange = exchange_class(
            {
                "apiKey": self.cfg.API_KEY,
                "secret": self.cfg.API_SECRET,
                "enableRateLimit": True,
            }
        )
        log.info(f"Connected to {exchange_id}")
        return exchange

    # ── Data ingestion ───────────────────────────────────────────────────────

    def fetch_ohlcv(self, limit=200) -> pd.DataFrame:
        raw = self.exchange.fetch_ohlcv(self.symbol, self.timeframe, limit=limit)
        df = pd.DataFrame(raw, columns=["timestamp", "open", "high", "low", "close", "volume"])
        df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
        df.set_index("timestamp", inplace=True)
        return df

    # ── Technical indicators ─────────────────────────────────────────────────

    @staticmethod
    def sma(series: pd.Series, period: int) -> pd.Series:
        return series.rolling(window=period).mean()

    @staticmethod
    def ema(series: pd.Series, period: int) -> pd.Series:
        return series.ewm(span=period, adjust=False).mean()

    @staticmethod
    def rsi(series: pd.Series, period: int = 14) -> pd.Series:
        delta = series.diff()
        gain = delta.clip(lower=0).rolling(window=period).mean()
        loss = (-delta.clip(upper=0)).rolling(window=period).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))

    def compute_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        df["sma_fast"] = self.sma(df["close"], self.cfg.SMA_FAST)
        df["sma_slow"] = self.sma(df["close"], self.cfg.SMA_SLOW)
        df["ema_fast"] = self.ema(df["close"], self.cfg.EMA_FAST)
        df["ema_slow"] = self.ema(df["close"], self.cfg.EMA_SLOW)
        df["rsi"] = self.rsi(df["close"], self.cfg.RSI_PERIOD)

        # Crossover signals
        df["sma_cross"] = (df["sma_fast"] > df["sma_slow"]).astype(int).diff()
        df["ema_cross"] = (df["ema_fast"] > df["ema_slow"]).astype(int).diff()

        # Buy: both crossovers bullish + RSI not overbought
        df["buy_signal"] = (
            (df["sma_cross"] == 1)
            & (df["ema_cross"] == 1)
            & (df["rsi"] < self.cfg.RSI_OVERBOUGHT)
        )
        # Sell: both crossovers bearish + RSI not oversold
        df["sell_signal"] = (
            (df["sma_cross"] == -1)
            & (df["ema_cross"] == -1)
            & (df["rsi"] > self.cfg.RSI_OVERSOLD)
        )
        return df

    # ── Trailing stop-loss ────────────────────────────────────────────────────

    def update_trailing_stop(self, current_price: float):
        if self.position == "long":
            stop = current_price * (1 - self.cfg.TRAILING_STOP_PCT)
            if self.trailing_stop is None or stop > self.trailing_stop:
                self.trailing_stop = stop
                log.info(f"Trailing stop updated → {self.trailing_stop:.4f}")

    def check_stop_loss(self, current_price: float) -> bool:
        if self.position == "long" and self.trailing_stop:
            if current_price <= self.trailing_stop:
                log.warning(f"Stop-loss triggered at {current_price:.4f}")
                return True
        return False

    # ── Order execution ───────────────────────────────────────────────────────

    def place_buy(self, amount: float):
        try:
            order = self.exchange.create_market_buy_order(self.symbol, amount)
            self.position = "long"
            self.entry_price = order["average"]
            self.trailing_stop = None
            log.info(f"BUY executed @ {self.entry_price:.4f} | amount: {amount}")
        except Exception as e:
            log.error(f"Buy order failed: {e}")

    def place_sell(self, amount: float):
        try:
            order = self.exchange.create_market_sell_order(self.symbol, amount)
            pnl = (order["average"] - self.entry_price) / self.entry_price * 100
            log.info(f"SELL executed @ {order['average']:.4f} | PnL: {pnl:.2f}%")
            self.position = None
            self.entry_price = None
            self.trailing_stop = None
        except Exception as e:
            log.error(f"Sell order failed: {e}")

    # ── Main loop ─────────────────────────────────────────────────────────────

    def run(self):
        log.info(f"Bot started | {self.symbol} | {self.timeframe}")
        while True:
            try:
                df = self.fetch_ohlcv()
                df = self.compute_signals(df)
                latest = df.iloc[-1]
                price = latest["close"]

                self.update_trailing_stop(price)

                if self.check_stop_loss(price) and self.position == "long":
                    balance = self.exchange.fetch_balance()
                    coin = self.symbol.split("/")[0]
                    self.place_sell(balance[coin]["free"])

                elif latest["buy_signal"] and self.position is None:
                    usdt = self.exchange.fetch_balance()["USDT"]["free"]
                    amount = (usdt * self.cfg.POSITION_SIZE) / price
                    self.place_buy(round(amount, 6))

                elif latest["sell_signal"] and self.position == "long":
                    coin = self.symbol.split("/")[0]
                    bal = self.exchange.fetch_balance()[coin]["free"]
                    self.place_sell(bal)

                log.info(f"Price: {price:.4f} | RSI: {latest['rsi']:.1f} | Position: {self.position}")
                time.sleep(self.cfg.POLL_INTERVAL)

            except KeyboardInterrupt:
                log.info("Bot stopped by user.")
                break
            except Exception as e:
                log.error(f"Loop error: {e}")
                time.sleep(30)


if __name__ == "__main__":
    bot = CryptoTradeBot(exchange_id="binance", symbol="BTC/USDT", timeframe="1h")
    bot.run()
