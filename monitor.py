"""Fail-closed Arc'teryx Gamma Hoody variant monitor.

Checks the public product page only. It does not sign in, add to a cart,
or bypass anti-bot checks. A positive result is a prompt to verify manually.
"""
import os
import re
import sys
import urllib.request

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

PRODUCT_URL = "https://arcteryx.com/ca/en/shop/mens/gamma-hoody-9905"


def notify(message: str) -> None:
    topic = os.getenv("NTFY_TOPIC", "").strip()
    if not topic:
        print("NTFY_TOPIC is not configured; push notification skipped.")
        return

    request = urllib.request.Request(
        f"https://ntfy.sh/{topic}",
        data=message.encode("utf-8"),
        headers={"Title": "Arc'teryx stock alert", "Priority": "urgent"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        print(f"Push notification sent (HTTP {response.status}).")


def main() -> int:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(locale="en-CA")
        try:
            response = page.goto(
                PRODUCT_URL, wait_until="domcontentloaded", timeout=60000
            )
            page.wait_for_timeout(6000)

            if response is None or response.status >= 400:
                status = getattr(response, "status", "no response")
                raise RuntimeError(f"Product page unavailable (HTTP {status}).")

            body = page.locator("body").inner_text(timeout=15000)
            lowered = body.lower()
            anti_bot_markers = (
                "verify you are human",
                "access denied",
                "captcha",
                "unusual traffic",
                "robot or human",
                "security check",
            )
            if any(marker in lowered for marker in anti_bot_markers):
                raise RuntimeError(
                    "Anti-bot/verification page detected. Stopping without bypassing it."
                )
            
            # Temporary diagnostics: inspect size-related DOM elements.
            size_diagnostics = page.locator("*").evaluate_all("""
                elements => elements
                    .filter(el => {
                        const text = (el.innerText || el.textContent || "").trim();
                        const testid = el.getAttribute("data-testid") || "";
                        const label = el.getAttribute("aria-label") || "";
                        const title = el.getAttribute("title") || "";
                        const cls = typeof el.className === "string" ? el.className : "";
                        const isSizeText = /^(XS|S|M|L|XL|XXL|2XL|3XL)$/i.test(text);
                        const hasSizeAttribute = /size/i.test(
                            testid + " " + label + " " + title + " " + cls
                        );
                        return el.children.length === 0 &&
                            (isSizeText || hasSizeAttribute);
                    })
                    .slice(0, 40)
                    .map(el => ({
                        tag: el.tagName,
                        text: (el.innerText || el.textContent || "").trim(),
                        ariaLabel: el.getAttribute("aria-label"),
                        ariaChecked: el.getAttribute("aria-checked"),
                        ariaSelected: el.getAttribute("aria-selected"),
                        title: el.getAttribute("title"),
                        testid: el.getAttribute("data-testid"),
                        parentHTML: el.parentElement
                            ? el.parentElement.outerHTML.slice(0, 1200)
                            : ""
                    }))
            """)
            print("SIZE_DIAGNOSTICS:", size_diagnostics)

            # Fail closed: require Black to be explicitly marked selected.
            selected_states = (
                '[aria-pressed="true"], [aria-checked="true"], '
                '[aria-selected="true"], [data-selected="true"], '
                '.selected, .is-selected'
            )
            black_selected = page.locator(
    '[data-testid="colour-swatch-Black"][aria-checked="true"]'
)
            if black_selected.count() != 1:
                print(
                    "Black is not uniquely confirmed as selected. "
                    "No stock alert; inspect the page selectors if this persists."
                )
                return 0

                        # Select the exact L size using its unique test ID.
            size_buttons = page.locator(
                '[data-testid="option-button-size-L"]'
            )

            if size_buttons.count() != 1:
                print("L size button was not uniquely identified.")
                return 0

            size_button = size_buttons.first

            if not size_button.is_visible() or size_button.is_disabled():
                print("L size is unavailable or disabled.")
                return 0

            size_button.click(timeout=10000)
            page.wait_for_timeout(1500)

            # Confirm that the exact L button is now selected.
            selected_l = page.locator(
                '[data-testid="option-button-size-L"][aria-checked="true"]'
            )

            if selected_l.count() != 1:
                print("L was not confirmed as selected. No stock alert.")
                return 0

            add_buttons = page.get_by_role(
                "button", name=re.compile(r"^Add to cart$", re.I)
            )
            if add_buttons.count() != 1:
                print("No unique exact Add to cart button for the selected variant.")
                return 0

            add_button = add_buttons.first
            if not add_button.is_visible() or add_button.is_disabled():
                print("Add to cart is not visible and enabled for Black / L.")
                return 0

            message = (
                "Possible stock: Men's Gamma Hoody / Black / L. "
                "The page showed Black and L selected with an enabled Add to cart "
                "button. Verify on the official product page and add it yourself: "
                + PRODUCT_URL
            )
            print(message)
            notify(message)

            # Intentionally do not click Add to cart: this anonymous cloud session
            # cannot add the item to the user's authenticated Arc'teryx account.
            return 0

        except PlaywrightTimeoutError as error:
            print(f"Timed out while checking the product page: {error}")
            return 1
        finally:
            browser.close()


if __name__ == "__main__":
    sys.exit(main())
