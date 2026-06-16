import yfinance as yf
import pandas as pd
import time
from datetime import datetime
import os
import pyotp
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth

# Load environment variables
load_dotenv()


class RenkoKiteBot:
    def __init__(self):
        self.box_size = 1000.0
        self.symbol = "^NSEBANK"
        self.bricks = []
        self.last_price = 0
        self.current_position = 0  # 1 for Long, -1 for Short
        self.ui_mode = False
        self.pending_signal = None

        print("Initializing Renko Kite Bot Engine...")
        self._bootstrap_historical_data()

    def _bootstrap_historical_data(self):
        """Fetches historical data to build the current state of Renko bricks."""
        print(f"Fetching historical daily close data for {self.symbol}...")
        df = yf.download(self.symbol, period="1y", interval="1d")
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.droplevel(1)

        closes = df["Close"].dropna().values
        self.last_price = closes[0]

        for price in closes[1:]:
            self._process_price(price)

        print(f"Bootstrap complete. Current Brick Count: {len(self.bricks)}")
        if len(self.bricks) > 0:
            print(
                f"Current Market State: {'GREEN' if self.bricks[-1] == 1 else 'RED'} (Last Brick Level: {self.last_price})"
            )

    def _process_price(self, price):
        """Process a single closing price to build bricks."""
        if len(self.bricks) == 0:
            diff = price - self.last_price
            if abs(diff) >= self.box_size:
                num_bricks = int(abs(diff) / self.box_size)
                direction = 1 if diff > 0 else -1
                for _ in range(num_bricks):
                    self.bricks.append(direction)
                    self.last_price += direction * self.box_size
            return

        diff = price - self.last_price
        last_direction = self.bricks[-1]

        if last_direction == 1:
            if diff >= self.box_size:
                num_bricks = int(diff / self.box_size)
                for _ in range(num_bricks):
                    self.bricks.append(1)
                    self.last_price += self.box_size
            elif diff <= -(2 * self.box_size):
                num_bricks = int(abs(diff) / self.box_size) - 1
                for _ in range(num_bricks):
                    self.bricks.append(-1)
                    self.last_price -= self.box_size
        else:
            if diff <= -self.box_size:
                num_bricks = int(abs(diff) / self.box_size)
                for _ in range(num_bricks):
                    self.bricks.append(-1)
                    self.last_price -= self.box_size
            elif diff >= (2 * self.box_size):
                num_bricks = int(diff / self.box_size) - 1
                for _ in range(num_bricks):
                    self.bricks.append(1)
                    self.last_price += self.box_size

    def check_market_close(self):
        """Called daily at 3:30 PM to fetch the final close and check for signals."""
        print(
            f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Checking Daily Close..."
        )
        # Get today's data
        df = yf.download(self.symbol, period="1d", interval="1d")
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.droplevel(1)

        today_close = df["Close"].dropna().values[-1]
        print(f"Today's Close: {today_close:.2f}")

        prev_brick_count = len(self.bricks)
        prev_direction = self.bricks[-1] if self.bricks else 0

        self._process_price(today_close)

        new_brick_count = len(self.bricks)
        new_direction = self.bricks[-1] if self.bricks else 0

        if new_brick_count > prev_brick_count:
            print(
                f"*** NEW BRICK FORMED! Direction: {'GREEN' if new_direction == 1 else 'RED'} ***"
            )

            # Check for Reversals (Our entry signals)
            if prev_direction == -1 and new_direction == 1:
                self.trigger_buy_signal()
            elif prev_direction == 1 and new_direction == -1:
                self.trigger_sell_signal()
        else:
            print("No new brick formed today. Holding current position.")

    def trigger_buy_signal(self):
        print("\n" + "=" * 50)
        print("🚨🚨 ALGO SIGNAL: 1st GREEN BRICK FORMED! 🚨🚨")
        print("ACTION: GO LONG (BUY)")
        print("TARGET: +2000 Points")
        print("STOP LOSS: -2000 Points (Next Red Brick)")
        print("=" * 50)
        self.request_user_confirmation("BUY_LONG")

    def trigger_sell_signal(self):
        print("\n" + "=" * 50)
        print("🚨🚨 ALGO SIGNAL: 1st RED BRICK FORMED! 🚨🚨")
        print("ACTION: GO SHORT (SELL)")
        print("TARGET: +2000 Points")
        print("STOP LOSS: -2000 Points (Next Green Brick)")
        print("=" * 50)
        self.request_user_confirmation("SELL_SHORT")

    def request_user_confirmation(self, action):
        """Implement the strict double-confirmation rule."""
        print(f"\n[URGENT] The bot has generated a {action} signal.")
        print(
            "Awaiting your explicit authorization to launch Playwright and place the order."
        )

        if getattr(self, "ui_mode", False):
            print(f"UI Mode Active. Sending {action} signal to dashboard for approval...")
            self.pending_signal = action
            return

        # In a real environment, this might send a Telegram/Discord message
        # For the terminal script, we use input()

        choice = (
            input(f"Do you want to proceed with {action}? (yes/no): ").strip().lower()
        )
        if choice == "yes":
            choice2 = input(
                "DOUBLE CONFIRMATION: Are you absolutely sure? Type 'CONFIRM': "
            ).strip()
            if choice2 == "CONFIRM":
                print("Authorization granted. Launching Kite Playwright Module...")
                self.execute_kite_trade(action)
            else:
                print("Trade aborted at double confirmation.")
        else:
            print("Trade aborted by user.")

    def execute_kite_trade(self, action):
        """
        Connects to Playwright to log into Kite and execute the Continuous SAR trade.
        """
        self.pending_signal = None  # Clear the signal if we are executing
        print(f"Launching Playwright to execute {action} on Zerodha Kite...")

        userid = os.getenv("KITE_USERID")
        password = os.getenv("KITE_PASSWORD")
        totp_secret = os.getenv("KITE_TOTP_SECRET")

        # Calculate absolute path to data/state.json relative to this script
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        state_file = os.path.join(base_dir, "data", "state.json")

        if not all([userid, password]):
            print("Error: KITE_USERID and KITE_PASSWORD missing from .env")
            return

        with sync_playwright() as p:
            # We use headed mode so the user can visually verify the order placement
            browser = p.chromium.launch(headless=False)

            session_loaded = False
            if os.path.exists(state_file):
                print("Found existing session state. Restoring...")
                context = browser.new_context(storage_state=state_file)
                page = context.new_page()
                try:
                    page.goto("https://kite.zerodha.com/dashboard")
                    page.wait_for_selector(".avatar", state="visible", timeout=5000)
                    print("Session valid!")
                    session_loaded = True
                except Exception:
                    print("Session invalid. Fresh login required.")
                    page.close()
                    context.close()

            if not session_loaded:
                context = browser.new_context()
                page = context.new_page()
                Stealth().apply_stealth_sync(page)

                print("Navigating to Kite login...")
                page.goto("https://kite.zerodha.com/")
                page.fill("#userid", userid)
                page.fill("#password", password)
                page.click("button[type='submit']")

                print("Waiting for TOTP...")
                totp_input = "input[type='number']"
                try:
                    page.wait_for_selector(totp_input, state="visible", timeout=10000)
                    otp_code = None
                    if totp_secret and len(totp_secret) > 6:
                        try:
                            otp_code = pyotp.TOTP(totp_secret).now()
                        except Exception:
                            pass

                    if not otp_code:
                        otp_code = input("Enter 6-digit TOTP: ").strip()

                    page.fill(totp_input, otp_code)
                    try:
                        page.click("button[type='submit']", timeout=3000)
                    except Exception:
                        pass
                except Exception:
                    pass

                try:
                    page.wait_for_selector(".avatar", state="visible", timeout=15000)
                    context.storage_state(path=state_file)
                    print("Login successful! Session saved.")
                except Exception as e:
                    print(f"Login failed: {e}")
                    browser.close()
                    return

            # We are on the dashboard. Now execute the order.
            print(f"--> PREPARING TO EXECUTE: {action}")
            print("Search for BANKNIFTY FUT...")
            # For safety during testing, we don't click the final buy/sell button.
            # We will just open the order window.
            try:
                page.click(
                    "input[placeholder='Search eg: infy bse, nifty fut, nifty weekly, gold mcx']"
                )
                page.fill(
                    "input[placeholder='Search eg: infy bse, nifty fut, nifty weekly, gold mcx']",
                    "BANKNIFTY FUT",
                )
                time.sleep(2)  # Wait for search results

                # Select the first result (Current Month Future)
                # Note: This is an example selector, exact Kite DOM varies.
                # Hovering to reveal Buy/Sell buttons
                page.hover("ul.search-result-list > li:nth-child(1)")

                if action == "BUY_LONG":
                    page.click("button.button-blue.buy")
                    print("Opened BUY order window for BANKNIFTY FUT.")
                else:
                    page.click("button.button-orange.sell")
                    print("Opened SELL order window for BANKNIFTY FUT.")

                print("Waiting 10 seconds for user to review order window...")
                time.sleep(10)

            except Exception as e:
                print(f"Error navigating to order placement: {e}")

            print("Closing browser.")
            browser.close()


if __name__ == "__main__":
    bot = RenkoKiteBot()
    print("\nStarting Continuous Intraday Monitoring...")
    print("The bot is now running in the background. Do not close this terminal.")

    while True:
        try:
            bot.check_market_close()  # We'll reuse this function to check the current live price
            time.sleep(60)  # Wait 60 seconds before checking the live price again
        except KeyboardInterrupt:
            print("\nBot stopped by user.")
            break
        except Exception as e:
            print(f"Error during live monitoring: {e}")
            time.sleep(60)
