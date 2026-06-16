from playwright.sync_api import sync_playwright


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto("https://kite.zerodha.com/")
        page.wait_for_selector("form", timeout=10000)

        inputs = page.locator("input").all()
        for i in inputs:
            try:
                print(
                    f"Type: {i.get_attribute('type')}, Placeholder: {i.get_attribute('placeholder')}, ID: {i.get_attribute('id')}"
                )
            except Exception as e:
                print(e)

        browser.close()


if __name__ == "__main__":
    run()
