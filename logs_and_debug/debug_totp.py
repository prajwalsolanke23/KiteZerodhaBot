import os
import time
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

load_dotenv()
USERID = os.getenv("KITE_USERID")
PASSWORD = os.getenv("KITE_PASSWORD")


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto("https://kite.zerodha.com/")
        page.fill("#userid", USERID)
        page.fill("#password", PASSWORD)
        page.click("button[type='submit']")

        # Wait a moment for the TOTP page to load
        time.sleep(3)

        # Print all inputs on the current page
        inputs = page.locator("input").all()
        print(f"Found {len(inputs)} inputs on the next page:")
        for i in inputs:
            try:
                print(
                    f"Type: {i.get_attribute('type')}, Placeholder: {i.get_attribute('placeholder')}, ID: {i.get_attribute('id')}, Class: {i.get_attribute('class')}"
                )
            except Exception as e:
                print(e)

        # Take a screenshot to be absolutely sure what's on screen
        page.screenshot(path="totp_page.png")
        print("Saved screenshot to totp_page.png")
        browser.close()


if __name__ == "__main__":
    run()
