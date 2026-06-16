import yfinance as yf
import pandas as pd


def robust_renko_analysis():
    print("Downloading ALL AVAILABLE Bank Nifty Data for Deep Renko Backtest...")
    df = yf.download("^NSEBANK", period="max", interval="1d")
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.droplevel(1)

    closes = df["Close"].dropna().values
    box_size = 1000.0
    lot_size = 15  # Current Bank Nifty Futures Lot Size

    bricks = []
    last_price = closes[0]

    for price in closes[1:]:
        if len(bricks) == 0:
            diff = price - last_price
            if abs(diff) >= box_size:
                num_bricks = int(abs(diff) / box_size)
                direction = 1 if diff > 0 else -1
                for _ in range(num_bricks):
                    bricks.append(direction)
                    last_price += direction * box_size
        else:
            diff = price - last_price
            last_direction = bricks[-1]
            if last_direction == 1:
                if diff >= box_size:
                    num_bricks = int(diff / box_size)
                    for _ in range(num_bricks):
                        bricks.append(1)
                        last_price += box_size
                elif diff <= -(2 * box_size):
                    num_bricks = int(abs(diff) / box_size) - 1
                    for _ in range(num_bricks):
                        bricks.append(-1)
                        last_price -= box_size
            else:
                if diff <= -box_size:
                    num_bricks = int(abs(diff) / box_size)
                    for _ in range(num_bricks):
                        bricks.append(-1)
                        last_price -= box_size
                elif diff >= (2 * box_size):
                    num_bricks = int(diff / box_size) - 1
                    for _ in range(num_bricks):
                        bricks.append(1)
                        last_price += box_size

    print(f"Total History Analyzed: {len(closes)} trading days.")
    print(f"Total Renko Bricks Formed (1000 pts each): {len(bricks)}")

    # Analyze Streak Probabilities exactly as requested
    print("\n=== PROBABILITY ANALYSIS (What happens after the FIRST candle?) ===")
    green_streaks = []
    red_streaks = []
    curr_streak = 0
    curr_color = bricks[0]

    for b in bricks:
        if b == curr_color:
            curr_streak += 1
        else:
            if curr_color == 1:
                green_streaks.append(curr_streak)
            else:
                red_streaks.append(curr_streak)
            curr_color = b
            curr_streak = 1

    # Add the last streak
    if curr_color == 1:
        green_streaks.append(curr_streak)
    else:
        red_streaks.append(curr_streak)

    def print_probs(streaks, name):
        total = len(streaks)
        at_least_2 = len([s for s in streaks if s >= 2])
        at_least_3 = len([s for s in streaks if s >= 3])
        print(f"When 1st {name} candle forms:")
        print(
            f" - Probability of hitting 2nd candle (+1000 pt target): {(at_least_2 / total) * 100:.2f}%"
        )
        print(
            f" - Probability of hitting 3rd candle (+2000 pt target): {(at_least_3 / total) * 100:.2f}%"
        )

    print_probs(green_streaks, "GREEN")
    print_probs(red_streaks, "RED")

    # Backtesting the user's specific rules:
    # Rule: Always in the market.
    # Go LONG on 1st Green. Go SHORT on 1st Red.
    # Target = 2000 points (2 more candles). Stop Loss = Reverse Candle.

    trades = []
    current_position = 0  # 1 for Long, -1 for Short
    current_brick_count_in_trade = 0

    for i in range(1, len(bricks)):
        prev_brick = bricks[i - 1]
        curr_brick = bricks[i]

        # Signal Generation
        if prev_brick == -1 and curr_brick == 1:  # Buy Signal
            if current_position == -1:  # Close Short
                trades.append(
                    ("SHORT_STOP", -2000)
                )  # Reversal means we lost 2000 from peak
            current_position = 1
            current_brick_count_in_trade = 1

        elif prev_brick == 1 and curr_brick == -1:  # Sell Signal
            if current_position == 1:  # Close Long
                trades.append(("LONG_STOP", -2000))
            current_position = -1
            current_brick_count_in_trade = 1

        elif current_position == 1 and curr_brick == 1:  # Holding Long
            current_brick_count_in_trade += 1
            if (
                current_brick_count_in_trade == 3
            ):  # Hit 2000 pt target (1 entry + 2 more)
                trades.append(("LONG_TARGET", 2000))
                current_position = 0  # Flat

        elif current_position == -1 and curr_brick == -1:  # Holding Short
            current_brick_count_in_trade += 1
            if current_brick_count_in_trade == 3:  # Hit 2000 pt target
                trades.append(("SHORT_TARGET", 2000))
                current_position = 0  # Flat

    points_gained = sum([t[1] for t in trades])
    cash_profit = points_gained * lot_size

    print("\n=== SYSTEMATIC TRADING BACKTEST (Targets vs Reversals) ===")
    print(f"Total Trades Executed: {len(trades)}")

    targets_hit = len([t for t in trades if "TARGET" in t[0]])
    stops_hit = len([t for t in trades if "STOP" in t[0]])

    print(f"Trades hitting +2000pt Target: {targets_hit}")
    print(f"Trades hitting Reverse Stop Loss: {stops_hit}")
    print(
        f"Systematic Win Rate: {(targets_hit / len(trades)) * 100 if trades else 0:.2f}%"
    )

    print(f"\nNet Total Points Captured: {points_gained} points")
    print(f"Net Total Profit (1 Lot Futures, ₹15/pt): ₹ {cash_profit:,.2f}")


if __name__ == "__main__":
    robust_renko_analysis()
