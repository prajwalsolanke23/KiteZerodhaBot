import os
from playwright.sync_api import sync_playwright

STATE_FILE = "state.json"


def inspect():
    if not os.path.exists(STATE_FILE):
        print("Error: No session found. Please run login.py first.")
        return

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(storage_state=STATE_FILE)
        page = context.new_page()

        # Navigate to holdings
        print("Navigating to holdings...")
        page.goto("https://kite.zerodha.com/holdings")

        try:
            # Wait for holdings table or empty state
            page.wait_for_selector(".holdings", timeout=10000)
            print("Found holdings page content.")

            # Let's print the table headers and some rows to see classes/structures
            headers = page.locator(".holdings table th").all_inner_texts()
            print("Holdings Headers:", headers)

            # Dump the table html or text
            table_text = page.locator(".holdings table").inner_text()
            print("Table text sample:\n", table_text[:500])
        except Exception as e:
            print("Holdings load error or empty:", e)
            page.screenshot(path="holdings_error.png")

        # Navigate to positions
        print("Navigating to positions...")
        page.goto("https://kite.zerodha.com/positions")
        try:
            page.wait_for_selector(".positions", timeout=10000)
            print("Found positions page content.")
            headers = page.locator(".positions table th").all_inner_texts()
            print("Positions Headers:", headers)
        except Exception as e:
            print("Positions load error or empty:", e)
            page.screenshot(path="positions_error.png")

        browser.close()


if __name__ == "__main__":
    inspect()
