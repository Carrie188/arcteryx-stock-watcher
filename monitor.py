
import re
from playwright.sync_api import sync_playwright

PRODUCT_URL = "https://arcteryx.com/ca/en/shop/mens/gamma-hoody-9905"

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        page = browser.new_page(
            locale="en-CA",
            timezone_id="America/Vancouver",
            extra_http_headers={
                "Accept-Language": "en-CA,en;q=0.9"
            }
        )

        try:
            page.goto(
                PRODUCT_URL,
                wait_until="domcontentloaded",
                timeout=60000
            )

            page.wait_for_timeout(6000)
            print("Final URL:", page.url)

            if not page.url.startswith("https://arcteryx.com/ca/en/"):
                print("Wrong country URL")
                return

            black = page.locator(
                '[data-testid="colour-swatch-Black"]'
            ).filter(visible=True)

            black.click()
            page.wait_for_timeout(4000)

            size_l = page.locator(
                '[data-testid="option-button-size-L"]'
            ).filter(visible=True)

            size_l.click()
            page.wait_for_timeout(5000)

            if black.get_attribute("aria-checked") != "true":
                print("Black not selected")
                return

            if size_l.get_attribute("aria-checked") != "true":
                print("L not selected")
                return

            print("Black L selected")
            print("Size HTML:", size_l.evaluate("el => el.outerHTML"))

            if "no--stock" in (size_l.get_attribute("class") or "").split():
                print("OUT OF STOCK")
                return

            add = page.get_by_role(
                "button",
                name=re.compile(r"^Add to cart$", re.I)
            ).filter(visible=True)

            if add.count() != 1 or not add.is_enabled():
                print("Add to cart unavailable")
                return

            print("Attempting to add Black L to cart")

            add.click(timeout=10000)
            page.wait_for_timeout(8000)

            print("AFTER CART CLICK:")
            print(page.locator("body").inner_text())

            page.screenshot(
                path="stock-debug.png",
                full_page=True
            )

        finally:
            browser.close()

if __name__ == "__main__":
    main()
