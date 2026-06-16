import matplotlib

matplotlib.use("Agg")
import backtrader as bt
import yfinance as yf
import pandas as pd


class MACDRSIStrategy(bt.Strategy):
    """
    A MACD + RSI Strategy for Bank Nifty
    Buy when MACD line crosses above Signal line and RSI is not overbought.
    Sell when MACD line crosses below Signal line or RSI is overbought.
    """

    params = (
        ("macd1", 12),
        ("macd2", 26),
        ("macdsig", 9),
        ("rsi_period", 14),
        ("rsi_overbought", 70),
        ("rsi_oversold", 30),
    )

    def __init__(self):
        self.macd = bt.indicators.MACD(
            self.data.close,
            period_me1=self.p.macd1,
            period_me2=self.p.macd2,
            period_signal=self.p.macdsig,
        )
        self.rsi = bt.indicators.RSI_SMA(self.data.close, period=self.p.rsi_period)
        self.crossover = bt.indicators.CrossOver(self.macd.macd, self.macd.signal)

    def next(self):
        if not self.position:  # not in the market
            # Buy condition: MACD crossover and RSI not overbought
            if self.crossover > 0 and self.rsi < self.p.rsi_overbought:
                self.buy(size=1)  # 1 qty
        else:
            # Sell condition: MACD crossunder or RSI overbought
            if self.crossover < 0 or self.rsi > self.p.rsi_overbought:
                self.close()


def main():
    cerebro = bt.Cerebro()

    # Add the Strategy
    cerebro.addstrategy(MACDRSIStrategy)

    print("Fetching Bank Nifty Data...")
    # Fetch Bank Nifty Spot data (^NSEBANK) using yfinance
    # Let's get the last 15 years of daily data for a large-scale backtest
    data_df = yf.download("^NSEBANK", period="15y", interval="1d")

    # yfinance now returns multi-index columns for single tickers, which breaks backtrader
    if isinstance(data_df.columns, pd.MultiIndex):
        data_df.columns = data_df.columns.droplevel(1)

    # Indices often have 0 volume, which causes backtrader to reject order executions.
    # Force a large volume to allow fills.
    data_df["Volume"] = 10000000

    # Backtrader data feed
    data = bt.feeds.PandasData(dataname=data_df)
    cerebro.adddata(data)

    # Set initial cash
    start_cash = 1000000.0
    cerebro.broker.setcash(start_cash)

    # Set commission (typical zero brokerage for equity/delivery, but F&O has Rs 20/order)
    # Let's set a flat fee commission
    cerebro.broker.setcommission(commission=20.0, margin=None, mult=1.0)

    # Add analyzers for advanced metrics
    cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name="trades")
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name="drawdown")

    print(f"Starting Portfolio Value: {cerebro.broker.getvalue():.2f}")

    # Run over everything
    results = cerebro.run()
    strat = results[0]

    end_cash = cerebro.broker.getvalue()
    print("\\n--- BACKTEST RESULTS (15 YEARS) ---")
    print(f"Final Portfolio Value: {end_cash:.2f}")
    print(f"Total Return: {((end_cash - start_cash) / start_cash) * 100:.2f}%")

    # Print Analyzer Metrics
    trades = strat.analyzers.trades.get_analysis()
    drawdown = strat.analyzers.drawdown.get_analysis()

    total_trades = trades.get("total", {}).get("closed", 0)
    won = trades.get("won", {}).get("total", 0)
    lost = trades.get("lost", {}).get("total", 0)
    win_rate = (won / total_trades * 100) if total_trades > 0 else 0

    print(f"Total Trades Closed: {total_trades}")
    print(f"Winning Trades: {won}")
    print(f"Losing Trades: {lost}")
    print(f"Win Rate: {win_rate:.2f}%")
    print(f"Max Drawdown: {drawdown.max.drawdown:.2f}%")
    print("-----------------------------------")


if __name__ == "__main__":
    main()
