import yfinance as yf
import pandas as pd


def continuous_sar_backtest():
    print("Downloading ALL AVAILABLE Bank Nifty Data for Continuous SAR Backtest...")
    df = yf.download("^NSEBANK", period="max", interval="1d")
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.droplevel(1)

    closes = df["Close"].dropna().values
    box_size = 1000.0
    lot_size = 15

    bricks = []
    last_price = closes[0]

    # We will track trades precisely.
    # A trade opens on a reversal brick. It closes on the next reversal brick.
    current_position = 0  # 1 for Long, -1 for Short

    for price in closes[1:]:
        if len(bricks) == 0:
            diff = price - last_price
            if abs(diff) >= box_size:
                num_bricks = int(abs(diff) / box_size)
                direction = 1 if diff > 0 else -1
                for _ in range(num_bricks):
                    bricks.append(direction)
                    last_price += direction * box_size

                # Initial Trade Setup
                current_position = bricks[-1]

        else:
            diff = price - last_price
            last_direction = bricks[-1]

            if last_direction == 1:
                if diff >= box_size:  # Trend continues Up
                    num_bricks = int(diff / box_size)
                    for _ in range(num_bricks):
                        bricks.append(1)
                        last_price += box_size
                elif diff <= -(2 * box_size):  # REVERSAL DOWN
                    num_bricks = int(abs(diff) / box_size) - 1

                    # A red brick just formed. Close the LONG position.
                    if current_position == 1:
                        # We lost 2 box sizes from the absolute peak to form this reversal brick
                        # But wait, since we just hold forever, the profit of the LONG trade is:
                        # (Number of green bricks formed * 1000) - 2000 (the reversal cost)
                        # Actually, let's just calculate it based on entry and exit prices.
                        pass  # Calculate below

                    for _ in range(num_bricks):
                        bricks.append(-1)
                        last_price -= box_size

            else:
                if diff <= -box_size:  # Trend continues Down
                    num_bricks = int(abs(diff) / box_size)
                    for _ in range(num_bricks):
                        bricks.append(-1)
                        last_price -= box_size
                elif diff >= (2 * box_size):  # REVERSAL UP
                    num_bricks = int(diff / box_size) - 1
                    for _ in range(num_bricks):
                        bricks.append(1)
                        last_price += box_size

    # A simpler way to calculate SAR is to just look at the brick sequence.
    # Every time the brick changes color, we close the previous trade and open a new one.
    sar_trades = []
    current_trade_profit = 0

    for i in range(1, len(bricks)):
        prev_brick = bricks[i - 1]
        curr_brick = bricks[i]

        if prev_brick == 1 and curr_brick == 1:
            current_trade_profit += 1000
        elif prev_brick == -1 and curr_brick == -1:
            current_trade_profit += 1000

        elif prev_brick == 1 and curr_brick == -1:
            # Reversal down! Close Long trade, Open Short trade.
            current_trade_profit -= 2000
            sar_trades.append(("LONG", current_trade_profit))
            current_trade_profit = 0  # Start new short trade

        elif prev_brick == -1 and curr_brick == 1:
            # Reversal up! Close Short trade, Open Long trade.
            current_trade_profit -= 2000
            sar_trades.append(("SHORT", current_trade_profit))
            current_trade_profit = 0  # Start new long trade

    print("\n=== CONTINUOUS SAR (STOP & REVERSE) BACKTEST ===")
    print("Rule: Always in the market. Long on Green, Short on Red. No fixed targets.")

    total_trades = len(sar_trades)
    wins = [t[1] for t in sar_trades if t[1] > 0]
    losses = [t[1] for t in sar_trades if t[1] <= 0]

    print(f"\nTotal Trades Executed: {total_trades}")
    print(f"Winning Trades: {len(wins)}")
    print(f"Losing Trades: {len(losses)}")
    print(f"Win Rate: {(len(wins) / total_trades) * 100 if total_trades else 0:.2f}%")

    avg_win = sum(wins) / len(wins) if wins else 0
    avg_loss = sum(losses) / len(losses) if losses else 0

    print(f"\nAverage Profit per Win: +{avg_win:.0f} points")
    print(f"Average Loss per Loss: {avg_loss:.0f} points")
    print(f"Risk:Reward Ratio = 1 : {abs(avg_win / avg_loss) if avg_loss else 0:.2f}")

    net_points = sum([t[1] for t in sar_trades])
    cash_profit = net_points * lot_size

    print(f"\nNet Total Points Captured: {net_points} points")
    print(f"Net Total Profit (1 Lot Futures, ₹15/pt): ₹ {cash_profit:,.2f}")


if __name__ == "__main__":
    continuous_sar_backtest()
