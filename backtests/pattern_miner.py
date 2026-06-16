import yfinance as yf
import pandas as pd
import numpy as np

pd.set_option("display.max_columns", None)


def mine_patterns():
    print("Downloading 15 years of Bank Nifty WEEKLY data for Deep Mining...")
    df = yf.download("^NSEBANK", period="15y", interval="1wk")
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.droplevel(1)

    # Calculate basic candle properties
    df["Range"] = df["High"] - df["Low"]
    df["Body"] = abs(df["Close"] - df["Open"])

    # 1. Color
    df["Color"] = np.where(df["Close"] > df["Open"], "Green", "Red")

    # 2. Gap
    df["Prev_Close"] = df["Close"].shift(1)
    df["Gap"] = np.where(
        df["Open"] > df["Prev_Close"],
        "GapUp",
        np.where(df["Open"] < df["Prev_Close"], "GapDown", "FlatOpen"),
    )

    # 3. Close Strength (Where did it close relative to its high/low range?)
    # Avoid division by zero
    range_safe = df["Range"].replace(0, 1)
    df["Close_Pos"] = (df["Close"] - df["Low"]) / range_safe
    df["Strength"] = np.where(
        df["Close_Pos"] > 0.75,
        "StrongClose",
        np.where(df["Close_Pos"] < 0.25, "WeakClose", "MidClose"),
    )

    # 4. Bar Type
    df["Prev_High"] = df["High"].shift(1)
    df["Prev_Low"] = df["Low"].shift(1)
    df["BarType"] = np.where(
        (df["High"] < df["Prev_High"]) & (df["Low"] > df["Prev_Low"]),
        "Inside",
        np.where(
            (df["High"] > df["Prev_High"]) & (df["Low"] < df["Prev_Low"]),
            "Outside",
            "Normal",
        ),
    )

    # Next Week Outcome
    df["Next_Week_Return"] = df["Close"].shift(-1) - df["Close"]
    df["Next_Week_Is_Green"] = df["Next_Week_Return"] > 0
    df["Next_Week_Pct_Return"] = (
        (df["Close"].shift(-1) - df["Close"]) / df["Close"] * 100
    )

    # Create a unified 'State' for each week
    df["State"] = df["Color"] + "_" + df["Gap"] + "_" + df["Strength"]

    # Let's look at 2-Week Patterns (Last Week's State + This Week's State -> Next Week's Outcome)
    df["Pattern_1Week"] = df["State"]
    df["Pattern_2Week"] = df["State"].shift(1) + " -> " + df["State"]

    print(
        "\nMining 1-Week Patterns (Minimum 20 occurrences for statistical validity)..."
    )
    stats_1w = df.groupby("Pattern_1Week").agg(
        Occurrences=("Next_Week_Is_Green", "count"),
        WinRate=("Next_Week_Is_Green", "mean"),
        AvgReturn=("Next_Week_Pct_Return", "mean"),
    )
    stats_1w["WinRate"] = stats_1w["WinRate"] * 100
    valid_1w = stats_1w[stats_1w["Occurrences"] >= 20].sort_values(
        "AvgReturn", ascending=False
    )
    print("Top 5 by MASSIVE Average Weekly Return:")
    print(valid_1w.head(5))

    print("\nMining 2-Week Sequences (Minimum 10 occurrences)...")
    stats_2w = df.groupby("Pattern_2Week").agg(
        Occurrences=("Next_Week_Is_Green", "count"),
        WinRate=("Next_Week_Is_Green", "mean"),
        AvgReturn=("Next_Week_Pct_Return", "mean"),
    )
    stats_2w["WinRate"] = stats_2w["WinRate"] * 100
    valid_2w = stats_2w[stats_2w["Occurrences"] >= 10].sort_values(
        "AvgReturn", ascending=False
    )
    print("Top 5 by MASSIVE Average Weekly Return:")
    print(valid_2w.head(5))


if __name__ == "__main__":
    mine_patterns()
