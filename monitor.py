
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
            "verified in cloud cart. Check Canada website now!"
        ).encode("utf-8"),
        headers={
            "Title": "Arc'teryx IN STOCK",
            "Priority": "urgent",
            "Click": PRODUCT_URL,
            "Tags": "tada,shopping_cart"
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

            if not page.url.startswith("https://arcteryx.com/ca/en/"):
                print("WRONG_REGION")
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
                print("COLOR_SELECTION_FAILED")
                return

            if size.get_attribute("aria-checked") != "true":
                print("SIZE_SELECTION_FAILED")
                return

            if "no--stock" in (size.get_attribute("class") or "").split():
                print("OUT_OF_STOCK")
                return

            add = page.get_by_role(
                "button",
                name=re.compile(r"^Add to cart$", re.I)
            ).filter(visible=True)

            if add.count() != 1 or not add.is_enabled():
                print("CART_UNAVAILABLE")
                return

            print("POSSIBLE_STOCK")

            add.click(timeout=10000)
            page.wait_for_timeout(8000)

            page.goto(
                CART_URL,
                wait_until="domcontentloaded",
                timeout=60000
            )

            page.wait_for_timeout(5000)

            content = page.locator("body").inner_text()
            print("CART CONTENT:")
            print(content)

            if "service disruption" in content.lower():
                print("CART_ERROR")
                return

            if "READY TO FILL YOUR CART" in content.upper():
                print("CART_EMPTY")
                return

            product = page.get_by_text(
                re.compile(r"^Gamma Hoody Men.s$", re.I)
            ).filter(visible=True)

            if product.count() == 1:
                item = product.locator(
                    "xpath=ancestor::*["
                    ".//button[contains("
                    "translate(@aria-label,"
                    "'ABCDEFGHIJKLMNOPQRSTUVWXYZ',"
                    "'abcdefghijklmnopqrstuvwxyz'),"
                    "'remove')]][1]"
                )

                if item.count() == 1:
                    details = item.inner_text()

                    if (
                        re.search(r"\bBlack\b", details, re.I)
                        and re.search(
                            r"\bSize\s*:?\s*L\b",
                            details,
                            re.I
                        )
                    ):
                        print("IN_STOCK_CONFIRMED")
                        notify()
                        return

            print("CART_UNVERIFIED")

        finally:
            browser.close()

if __name__ == "__main__":
    main()
