"""
Backtesting Module — Crypto Trade Bot
Tests strategy performance on historical OHLCV data.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from bot import CryptoTradeBot
from config import Config


class Backtester:
    def __init__(self, df: pd.DataFrame, initial_capital: float = 10_000.0):
        self.df = df.copy()
        self.initial_capital = initial_capital
        self.cfg = Config()

    def run(self) -> dict:
        bot = CryptoTradeBot.__new__(CryptoTradeBot)
        bot.cfg = self.cfg

        df = bot.compute_signals(self.df)

        capital = self.initial_capital
        position = None
        entry_price = 0.0
        trailing_stop = None
        trades = []
        equity_curve = []

        for i, (ts, row) in enumerate(df.iterrows()):
            price = row["close"]

            # Trailing stop update
            if position == "long":
                stop = price * (1 - self.cfg.TRAILING_STOP_PCT)
                if trailing_stop is None or stop > trailing_stop:
                    trailing_stop = stop

            # Stop-loss exit
            if position == "long" and trailing_stop and price <= trailing_stop:
                pnl = (price - entry_price) / entry_price
                capital *= 1 + pnl
                trades.append({"type": "sell_stop", "price": price, "pnl": pnl, "ts": ts})
                position = None
                trailing_stop = None

            # Signal-based entry / exit
            elif row["buy_signal"] and position is None:
                position = "long"
                entry_price = price
                trailing_stop = None
                trades.append({"type": "buy", "price": price, "pnl": 0, "ts": ts})

            elif row["sell_signal"] and position == "long":
                pnl = (price - entry_price) / entry_price
                capital *= 1 + pnl
                trades.append({"type": "sell", "price": price, "pnl": pnl, "ts": ts})
                position = None
                trailing_stop = None

            equity_curve.append({"ts": ts, "equity": capital})

        eq = pd.DataFrame(equity_curve).set_index("ts")
        return self._metrics(trades, eq)

    def _metrics(self, trades: list, eq: pd.DataFrame) -> dict:
        sell_trades = [t for t in trades if t["type"].startswith("sell")]
        pnls = [t["pnl"] for t in sell_trades]

        if not pnls:
            return {"error": "No completed trades"}

        total_return = (eq["equity"].iloc[-1] - self.initial_capital) / self.initial_capital
        win_rate = sum(p > 0 for p in pnls) / len(pnls)

        # Sharpe ratio (annualised, assuming hourly bars)
        daily_returns = eq["equity"].pct_change().dropna()
        sharpe = (daily_returns.mean() / daily_returns.std()) * np.sqrt(8760) if daily_returns.std() > 0 else 0

        # Max drawdown
        roll_max = eq["equity"].cummax()
        drawdown = (eq["equity"] - roll_max) / roll_max
        max_dd = drawdown.min()

        metrics = {
            "total_return_pct": round(total_return * 100, 2),
            "win_rate_pct": round(win_rate * 100, 2),
            "num_trades": len(sell_trades),
            "sharpe_ratio": round(sharpe, 3),
            "max_drawdown_pct": round(max_dd * 100, 2),
            "final_capital": round(eq["equity"].iloc[-1], 2),
        }

        print("\n── Backtest Results ────────────────────")
        for k, v in metrics.items():
            print(f"  {k:<25} {v}")
        print("────────────────────────────────────────\n")

        self._plot(eq)
        return metrics

    def _plot(self, eq: pd.DataFrame):
        fig, ax = plt.subplots(figsize=(12, 5))
        ax.plot(eq.index, eq["equity"], color="#7B6CF6", linewidth=1.5, label="Portfolio Value")
        ax.fill_between(eq.index, eq["equity"], self.initial_capital, alpha=0.08, color="#7B6CF6")
        ax.axhline(self.initial_capital, color="#5CE8C6", linewidth=0.8, linestyle="--", label="Initial Capital")
        ax.set_title("Equity Curve", fontsize=13, fontweight="bold")
        ax.set_xlabel("Date")
        ax.set_ylabel("Portfolio (USDT)")
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
        ax.legend()
        plt.tight_layout()
        plt.savefig("equity_curve.png", dpi=150, bbox_inches="tight")
        plt.show()
        print("Equity curve saved → equity_curve.png")


if __name__ == "__main__":
    import ccxt

    exchange = ccxt.binance({"enableRateLimit": True})
    raw = exchange.fetch_ohlcv("BTC/USDT", "1h", limit=2000)
    df = pd.DataFrame(raw, columns=["timestamp", "open", "high", "low", "close", "volume"])
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
    df.set_index("timestamp", inplace=True)

    bt = Backtester(df, initial_capital=10_000)
    results = bt.run()
