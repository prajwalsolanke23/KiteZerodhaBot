import os
import json
from playwright.sync_api import sync_playwright

STATE_FILE = "state.json"
OUTPUT_FILE = "portfolio_data.json"


def get_value_by_label(page, label):
    """
    Robust helper to find a numeric value associated with a text label
    by looking at the parent element's text.
    """
    try:
        # Locate the element containing the label text
        # Using a case-insensitive match
        elem = page.locator(f"text={label}").first
        if elem.count() > 0:
            parent_text = elem.locator("xpath=..").inner_text()
            lines = [line.strip() for line in parent_text.split("\n") if line.strip()]
            # Look for a line that isn't the label and contains a number
            for line in lines:
                if label.lower() not in line.lower() and any(c.isdigit() for c in line):
                    return line
    except Exception:
        pass
    return "N/A"


def scrape_table(page, container_selector):
    """
    Helper to scrape tables dynamically mapping rows to headers.
    """
    try:
        table = page.locator(f"{container_selector} table").first
        if table.count() == 0:
            return []

        headers = [
            h.strip() for h in table.locator("th").all_inner_texts() if h.strip()
        ]
        # Filter out empty headers or actions columns
        headers = [h for h in headers if h not in ["", "Actions"]]

        # We get the rows
        rows = table.locator("tbody tr").all()
        data = []
        for r in rows:
            # Get cell texts
            cells = [c.strip() for c in r.locator("td").all_inner_texts()]
            # Filter out empty strings from cells that might happen due to styling elements
            # but preserve position! Usually cells match headers perfectly.
            if not cells or len(cells) < len(headers):
                continue

            row_dict = {}
            for idx, header in enumerate(headers):
                if idx < len(cells):
                    row_dict[header] = cells[idx]

            # Clean up keys and values
            cleaned_row = {}
            for k, v in row_dict.items():
                # Remove newlines and clean whitespace
                clean_k = k.replace("\n", " ").strip()
                clean_v = v.replace("\n", " ").strip()
                cleaned_row[clean_k] = clean_v

            if cleaned_row:
                data.append(cleaned_row)
        return data
    except Exception as e:
        print(f"Error scraping table {container_selector}: {e}")
        return []


def main():
    if not os.path.exists(STATE_FILE):
        print(f"Error: Session state file ({STATE_FILE}) not found.")
        print("Please run 'login.py' first in your terminal to authenticate.")
        return

    portfolio = {
        "holdings": [],
        "holdings_summary": {},
        "positions": [],
        "positions_summary": {},
        "funds": {},
    }

    with sync_playwright() as p:
        print("Launching browser using saved session...")
        # Running headed as requested so the user can watch
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(storage_state=STATE_FILE)
        page = context.new_page()

        def dismiss_disclosures():
            # If the SEBI risk disclosure popup appears, click "I understand"
            try:
                if page.locator("text=I understand").count() > 0:
                    page.click("text=I understand", timeout=3000)
                    print("Dismissed SEBI risk disclosure popup.")
            except Exception:
                pass

        # --- 1. SCRAPE HOLDINGS ---
        print("Navigating to Holdings...")
        page.goto("https://kite.zerodha.com/holdings")
        dismiss_disclosures()
        try:
            page.wait_for_selector(".holdings", timeout=15000)
            print("Holdings loaded.")

            # Scrape Table
            portfolio["holdings"] = scrape_table(page, ".holdings")

            # Scrape Summary
            portfolio["holdings_summary"] = {
                "Total investment": get_value_by_label(page, "Total investment"),
                "Current value": get_value_by_label(page, "Current value"),
                "Total P&L": get_value_by_label(page, "Total P&L"),
                "Day's P&L": get_value_by_label(page, "Day's P&L"),
            }
            print("Successfully scraped Holdings.")
        except Exception as e:
            print(f"Failed to scrape Holdings: {e}")
            page.screenshot(path="holdings_error.png")

        # --- 2. SCRAPE POSITIONS ---
        print("Navigating to Positions...")
        page.goto("https://kite.zerodha.com/positions")
        dismiss_disclosures()
        try:
            page.wait_for_selector(".positions", timeout=15000)
            print("Positions loaded.")

            portfolio["positions"] = scrape_table(page, ".positions")

            # Scrape Positions Summary (e.g. Day's P&L)
            portfolio["positions_summary"] = {
                "Total P&L": get_value_by_label(page, "Total P&L")
            }
            print("Successfully scraped Positions.")
        except Exception as e:
            print(f"Failed to scrape Positions: {e}")
            page.screenshot(path="positions_error.png")

        # --- 3. SCRAPE FUNDS ---
        print("Navigating to Funds...")
        page.goto("https://kite.zerodha.com/funds")
        dismiss_disclosures()
        try:
            # Funds page may not have .funds class, wait for "Available margin" text instead
            page.wait_for_selector("text=Available margin", timeout=15000)
            print("Funds page loaded.")

            # Extract main funds values
            portfolio["funds"] = {
                "Available margin": get_value_by_label(page, "Available margin"),
                "Used margin": get_value_by_label(page, "Used margin"),
                "Available cash": get_value_by_label(page, "Available cash"),
                "Opening balance": get_value_by_label(page, "Opening balance"),
            }
            print("Successfully scraped Funds.")
        except Exception as e:
            print(f"Failed to scrape Funds: {e}")
            page.screenshot(path="funds_error.png")

        # Close browser
        browser.close()

    # Save to file
    with open(OUTPUT_FILE, "w") as f:
        json.dump(portfolio, f, indent=4)
    print(f"Portfolio data saved successfully to {OUTPUT_FILE}!")


if __name__ == "__main__":
    main()
