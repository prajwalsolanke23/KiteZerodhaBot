import yfinance as yf
import pandas as pd


def simulate_renko(closes, box_size):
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

    trades = []
    current_profit = 0
    in_trade = False

    for i in range(1, len(bricks)):
        if bricks[i - 1] == -1 and bricks[i] == 1:
            in_trade = True
            current_profit = 0
        elif in_trade:
            if bricks[i] == 1:
                current_profit += box_size
            elif bricks[i] == -1:
                current_profit -= 2 * box_size
                trades.append(current_profit)
                in_trade = False

    wins = [t for t in trades if t > 0]
    [t for t in trades if t <= 0]
    win_rate = (len(wins) / len(trades)) * 100 if trades else 0
    net_points = sum(trades)
    return len(trades), win_rate, net_points


def main():
    print("Testing Renko Strategy across multiple Timeframes and Box Sizes...\n")

    configs = [
        {"tf": "1d", "box": 500},
        {"tf": "1d", "box": 1000},
        {"tf": "1wk", "box": 500},
        {"tf": "1wk", "box": 1000},
    ]

    for cfg in configs:
        df = yf.download("^NSEBANK", period="15y", interval=cfg["tf"])
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.droplevel(1)

        closes = df["Close"].dropna().values
        trades, win_rate, net = simulate_renko(closes, cfg["box"])

        print(f"Timeframe: {cfg['tf'].upper()} | Box Size: {cfg['box']}")
        print(
            f"-> Total Trades: {trades} | Win Rate: {win_rate:.2f}% | Net Points: {net}"
        )
        print("-" * 50)


if __name__ == "__main__":
    main()
