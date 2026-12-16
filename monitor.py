
import os
import re
import urllib.request
from playwright.sync_api import sync_playwright

PRODUCT_URL = "https://arcteryx.com/ca/en/shop/mens/gamma-hoody-9905"
CART_URL = "https://arcteryx.com/ca/en/cart"

def notify():
    topic = os.environ["NTFY_TOPIC"].strip()

    request = urllib.request.Request(
        f"https://ntfy.sh/{topic}",
        data=(
            "Gamma Hoody Men's - Black - L "
            "successfully verified in cloud cart."
        ).encode("utf-8"),
        headers={
            "Title": "Arc'teryx Stock Alert",
            "Priority": "urgent",
            "Click": PRODUCT_URL
        },
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        print("Notification sent:", response.status)

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        page = browser.new_page(
            locale="en-CA",
            timezone_id="America/Vancouver"
        )

        try:
            page.goto(
                PRODUCT_URL,
                wait_until="domcontentloaded",
                timeout=60000
            )

            page.wait_for_timeout(6000)

            if not page.url.startswith("https://arcteryx.com/ca/en/"):
                print("Wrong country URL")
                return

            black = page.locator(
                '[data-testid="colour-swatch-Black"]'
            ).filter(visible=True)

            black.click()
            page.wait_for_timeout(3000)

            size = page.locator(
                '[data-testid="option-button-size-L"]'
            ).filter(visible=True)

            size.click()
            page.wait_for_timeout(5000)

            if black.get_attribute("aria-checked") != "true":
                return

            if size.get_attribute("aria-checked") != "true":
                return

            if "no--stock" in (size.get_attribute("class") or "").split():
                print("OUT OF STOCK")
                return

            add = page.get_by_role(
                "button",
                name=re.compile(r"^Add to cart$", re.I)
            ).filter(visible=True)

            if add.count() != 1 or not add.is_enabled():
                print("OUT OF STOCK")
                return

            add.click(timeout=10000)
            page.wait_for_timeout(8000)

            page.goto(
                CART_URL,
                wait_until="domcontentloaded",
                timeout=60000
            )

            page.wait_for_timeout(5000)

            print("Cart URL:", page.url)
            print("CART CONTENT:")
            print(page.locator("body").inner_text())

            page.screenshot(
                path="cart-debug.png",
                full_page=True
            )

            print("Cart verification pending.")
            # Notification remains disabled
            # until cart structure is verified.

        finally:
            browser.close()

if __name__ == "__main__":
    main()
