import os
import time
import pyotp
import binascii
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

# Load environment variables from .env file
load_dotenv()

USERID = os.getenv("KITE_USERID")
PASSWORD = os.getenv("KITE_PASSWORD")
TOTP_SECRET = os.getenv("KITE_TOTP_SECRET")

# Calculate absolute path to data/state.json
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_FILE = os.path.join(base_dir, "data", "state.json")


def login_kite():
    if not all([USERID, PASSWORD]):
        print("Error: Please set KITE_USERID and KITE_PASSWORD in your .env file.")
        return

    with sync_playwright() as p:
        # Launch browser. Set headless=False to see the browser window.
        browser = p.chromium.launch(headless=False)

        # 1. Attempt to load existing session
        session_loaded = False
        if os.path.exists(STATE_FILE):
            print("Found existing session state. Attempting to restore...")
            context = browser.new_context(storage_state=STATE_FILE)
            page = context.new_page()

            # Navigate directly to the dashboard to test if the session is still active
            try:
                page.goto("https://kite.zerodha.com/dashboard")
                # Wait to see if we are on the dashboard (indicated by .avatar)
                page.wait_for_selector(".avatar", state="visible", timeout=5000)
                print("Successfully restored session! No login required.")
                session_loaded = True
            except Exception:
                print("Session expired or invalid. Proceeding to login...")
                page.close()
                context.close()

        # 2. Perform fresh login if session not loaded
        if not session_loaded:
            context = browser.new_context()
            page = context.new_page()

            # Apply stealth to bypass bot detection
            from playwright_stealth import Stealth

            Stealth().apply_stealth_sync(page)

            print("Navigating to Kite login page...")
            page.goto("https://kite.zerodha.com/")

            # Enter User ID and Password
            print("Entering credentials...")
            page.fill("#userid", USERID)
            page.fill("#password", PASSWORD)
            page.click("button[type='submit']")

            # Handle TOTP
            print("Waiting for TOTP input...")
            totp_input_selector = "input[type='number']"
            try:
                page.wait_for_selector(
                    totp_input_selector, state="visible", timeout=10000
                )

                otp_code = None
                if TOTP_SECRET and len(TOTP_SECRET) > 6:
                    try:
                        print("Generating TOTP from secret...")
                        totp = pyotp.TOTP(TOTP_SECRET)
                        otp_code = totp.now()
                    except (binascii.Error, TypeError):
                        print(
                            "Warning: KITE_TOTP_SECRET is invalid. It should be a base32 string."
                        )

                if not otp_code:
                    otp_code = input("Enter your 6-digit App Code (TOTP): ").strip()

                print(f"Entering TOTP: {otp_code}")
                page.fill(totp_input_selector, otp_code)

                # Zerodha sometimes auto-submits once 6 digits are typed.
                # We try clicking the submit button, but ignore failures if it auto-submitted.
                try:
                    page.click("button[type='submit']", timeout=3000)
                except Exception:
                    pass

            except Exception as e:
                print(f"Could not find TOTP input or it was bypassed. Error: {e}")

            # Verify Login Success and Save State
            print("Waiting for dashboard to load...")
            try:
                page.wait_for_selector(".avatar", state="visible", timeout=15000)
                print("Successfully logged into Kite Zerodha!")

                # Save session state for future runs
                context.storage_state(path=STATE_FILE)
                print(f"Session state saved to {STATE_FILE} for future authentication.")

            except Exception as e:
                print(f"Login failed or timed out. Error: {e}")
                page.screenshot(path="login_error.png")
                print("Saved screenshot to login_error.png")
                browser.close()
                return

        # 3. Perform Post-Login Actions (Hold the browser open briefly)
        # TODO: Add your Kite Jada app logic here
        time.sleep(5)

        print("Closing browser...")
        browser.close()


if __name__ == "__main__":
    login_kite()
