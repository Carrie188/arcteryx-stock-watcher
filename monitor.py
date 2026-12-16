
import os
import re
import sys
import urllib.request
from playwright.sync_api import sync_playwright

PRODUCT_URL = "https://arcteryx.com/ca/en/shop/mens/gamma-hoody-9905"

BLACK = '[data-testid="colour-swatch-Black"]'
SIZE_L = '[data-testid="option-button-size-L"]'


def notify(message):
    topic = os.getenv("NTFY_TOPIC", "").strip()
    if not topic:
        raise RuntimeError("NTFY_TOPIC is missing")

    request = urllib.request.Request(
        f"https://ntfy.sh/{topic}",
        data=message.encode("utf-8"),
        headers={
            "Title": "Arc'teryx stock alert",
            "Priority": "urgent",
            "Click": PRODUCT_URL
        },
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        print(f"Notification sent: HTTP {response.status}")


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(locale="en-CA")

        try:
            response = page.goto(
                PRODUCT_URL,
                wait_until="domcontentloaded",
                timeout=60000
            )

            if not response or response.status >= 400:
                raise RuntimeError("Product page unavailable")

            page.wait_for_timeout(6000)

            body = page.locator("body").inner_text().lower()
            if any(marker in body for marker in (
                "access denied",
                "verify you are human",
                "captcha"
            )):
                raise RuntimeError("Verification page detected")

            # Step 1: Select Black
            black = page.locator(BLACK).filter(visible=True)

            if black.count() != 1 or black.is_disabled():
                print("Black unavailable")
                return 0

            if black.get_attribute("aria-checked") != "true":
                black.click()

            page.wait_for_timeout(4000)

            if black.get_attribute("aria-checked") != "true":
                print("Black not selected")
                return 0

            print("Black selected")

            # Step 2: Select L
            size_l = page.locator(SIZE_L).filter(visible=True)

            if size_l.count() != 1 or size_l.is_disabled():
                print("L size unavailable")
                return 0

            if size_l.get_attribute("aria-checked") != "true":
                size_l.click()

            page.wait_for_timeout(6000)
            print("Final URL:", page.url)
            print("Black HTML:", black.evaluate("el => el.outerHTML"))
            print("L HTML:", size_l.evaluate("el => el.outerHTML"))
            print("PAGE TEXT:", page.locator("body").inner_text())
                        add_to_cart = page.get_by_role(
                "button",
                name=re.compile(r"^Add to cart$", re.I)
            ).filter(visible=True)

            if add_to_cart.count() == 1 and add_to_cart.is_enabled():
                print("Attempting to add Black L to cart")
                add_to_cart.click(timeout=10000)
                page.wait_for_timeout(8000)

                print("AFTER CART CLICK:")
                print(page.locator("body").inner_text())
            else:
                print("Add to cart unavailable")

            page.screenshot(path="stock-debug.png", full_page=True)
            return 0
            
            # Step 3: Verify availability repeatedly
            for attempt in range(3):

                if black.get_attribute("aria-checked") != "true":
                    print("Black not selected")
                    return 0

                if size_l.get_attribute("aria-checked") != "true":
                    print("L not selected")
                    return 0

                classes = size_l.get_attribute("class") or ""

                if "no--stock" in classes.split():
                    print("Black L is OUT OF STOCK")
                    return 0

                notify_me = page.get_by_role(
                    "button",
                    name=re.compile(r"^Notify me", re.I)
                ).filter(visible=True)

                if notify_me.count() > 0:
                    print("Notify me displayed. OUT OF STOCK")
                    return 0

                add_to_cart = page.get_by_role(
                    "button",
                    name=re.compile(r"^Add to cart$", re.I)
                ).filter(visible=True)

                if add_to_cart.count() != 1:
                    print("Add to cart unavailable")
                    return 0

                if not add_to_cart.is_enabled():
                    print("Add to cart disabled")
                    return 0

                # Check actionability without actually clicking.
                add_to_cart.click(trial=True, timeout=5000)

                print(f"Stock verification {attempt + 1}/3 passed")

                if attempt < 2:
                    page.wait_for_timeout(2500)

            # Step 4: Send notification
            notify(
                "Gamma Hoody Men's - Black - L: "
                "Add to cart is available. "
                "Verify stock now: " + PRODUCT_URL
            )

            return 0

        except Exception as error:
            print(f"Monitor error: {error}")
            return 1

        finally:
            browser.close()


if __name__ == "__main__":
    sys.exit(main())
