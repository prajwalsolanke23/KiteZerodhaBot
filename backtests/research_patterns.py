import yfinance as yf
import pandas as pd
import numpy as np


def analyze_patterns():
    print("Downloading 15 years of Bank Nifty data...")
    df = yf.download("^NSEBANK", period="15y", interval="1d")

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.droplevel(1)

    df["Return"] = df["Close"].pct_change() * 100
    df["DayOfWeek"] = df.index.day_name()
    df["Month"] = df.index.month_name()
    df["Year"] = df.index.year

    print("\n=== PATTERN 1: Day of the Week Returns ===")
    dow_stats = (
        df.groupby("DayOfWeek")["Return"]
        .agg(["mean", "sum", "count"])
        .sort_values("mean", ascending=False)
    )
    print(dow_stats)

    print("\n=== PATTERN 2: Monthly Seasonality ===")
    month_stats = (
        df.groupby("Month")["Return"]
        .agg(["mean", "sum", "count"])
        .sort_values("mean", ascending=False)
    )
    print(month_stats)

    print("\n=== PATTERN 3: Consecutive Days ===")
    df["Direction"] = np.where(df["Return"] > 0, 1, np.where(df["Return"] < 0, -1, 0))
    # Count streaks
    streaks = (
        df["Direction"]
        .groupby((df["Direction"] != df["Direction"].shift()).cumsum())
        .cumsum()
    )
    max_up_streak = streaks.max()
    max_down_streak = streaks.min()
    print(f"Longest continuous winning streak: {max_up_streak} days")
    print(f"Longest continuous losing streak: {abs(max_down_streak)} days")

    print("\n=== PATTERN 4: Volatility / Big Moves ===")
    big_up = len(df[df["Return"] > 2.0])
    big_down = len(df[df["Return"] < -2.0])
    print(f"Days with > +2% Return (Extraordinary Gains): {big_up} days")
    print(f"Days with < -2% Return (Extraordinary Losses): {big_down} days")

    print("\n=== HIGH PROBABILITY PATTERN 1: The 'Turnaround Tuesday' ===")
    # Probability of a Green Tuesday following a Red Monday
    df["Is_Red_Monday"] = (df["DayOfWeek"] == "Monday") & (df["Return"] < 0)
    df["Next_Day_Return"] = df["Return"].shift(-1)

    red_mondays = df[df["Is_Red_Monday"]]
    green_tuesdays = red_mondays[red_mondays["Next_Day_Return"] > 0]
    prob_tuesday_bounce = (
        (len(green_tuesdays) / len(red_mondays)) * 100 if len(red_mondays) > 0 else 0
    )
    print(f"Total Red Mondays: {len(red_mondays)}")
    print(f"Green Tuesdays following a Red Monday: {len(green_tuesdays)}")
    print(f"Probability of 'Turnaround Tuesday': {prob_tuesday_bounce:.2f}%")
    print(
        f"Average Return on those Tuesdays: {green_tuesdays['Next_Day_Return'].mean():.3f}%"
    )

    print("\n=== HIGH PROBABILITY PATTERN 2: Gap Down Reversals ===")
    df["Gap"] = (df["Open"] - df["Close"].shift(1)) / df["Close"].shift(1) * 100
    df["Intraday_Return"] = (df["Close"] - df["Open"]) / df["Open"] * 100

    gap_downs = df[df["Gap"] < -1.0]  # Gapped down more than 1%
    gap_down_recoveries = gap_downs[gap_downs["Intraday_Return"] > 0]
    prob_recovery = (
        (len(gap_down_recoveries) / len(gap_downs)) * 100 if len(gap_downs) > 0 else 0
    )

    print(f"Total days gapping down > 1%: {len(gap_downs)}")
    print(f"Days that bought the dip (Intraday Return > 0): {len(gap_down_recoveries)}")
    print(f"Probability of Intraday Recovery after 1% Gap Down: {prob_recovery:.2f}%")

    print("\n=== HIGH PROBABILITY PATTERN 3: The '3-Day Drop' Rule ===")
    # If the market drops for 3 consecutive days, what happens on the 4th?
    df["Is_Down"] = df["Return"] < 0
    df["3_Day_Drop"] = df["Is_Down"] & df["Is_Down"].shift(1) & df["Is_Down"].shift(2)

    three_day_drops = df[df["3_Day_Drop"]]
    bounce_on_4th = three_day_drops[three_day_drops["Next_Day_Return"] > 0]
    prob_3_day_bounce = (
        (len(bounce_on_4th) / len(three_day_drops)) * 100
        if len(three_day_drops) > 0
        else 0
    )

    print(f"Occurrences of 3 consecutive red days: {len(three_day_drops)}")
    print(f"Occurrences of the 4th day being green: {len(bounce_on_4th)}")
    print(f"Probability of buying the 3-day dip: {prob_3_day_bounce:.2f}%")

    print("\n=== HIGH PROBABILITY PATTERN 4: Inside Bar Breakouts ===")
    df["Inside_Bar"] = (df["High"] < df["High"].shift(1)) & (
        df["Low"] > df["Low"].shift(1)
    )

    # Calculate magnitude of next day's move (absolute return)
    df["Next_Day_Abs_Return"] = df["Next_Day_Return"].abs()

    inside_bars = df[df["Inside_Bar"]]

    avg_normal_move = df["Next_Day_Abs_Return"].mean()
    avg_post_inside_move = inside_bars["Next_Day_Abs_Return"].mean()

    print(f"Total Inside Bars (Indecision days): {len(inside_bars)}")
    print(f"Average daily move across all 15 years: {avg_normal_move:.3f}%")
    print(f"Average daily move following an Inside Bar: {avg_post_inside_move:.3f}%")


if __name__ == "__main__":
    analyze_patterns()
