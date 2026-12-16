# Arc'teryx Gamma Hoody stock monitor

Monitors the official Men's Gamma Hoody product page:

https://arcteryx.com/ca/en/shop/mens/gamma-hoody-9905

## Important limitations

- Runs in GitHub Actions, so your iPhone does not need to stay awake.
- The scheduled workflow checks every 5 minutes (GitHub may delay scheduled runs).
- The monitor fails closed: it only alerts when it can identify Black as selected,
  select the exact L size, confirm L as selected, and see one enabled exact
  "Add to cart" button.
- Arc'teryx may change its page markup. If the page cannot be interpreted safely,
  the script will not claim stock; inspect the workflow logs.
- It stops when it detects a CAPTCHA or anti-bot/verification page. It does not
  attempt to bypass those protections.
- It does not sign in, add to the user's cart, or check out. A cloud browser without
  your authenticated Arc'teryx session cannot reliably add an item to your account.
  On an alert, open the official page and complete the cart action yourself.
- Do not put passwords, cookies, payment details, or access tokens in the code.

## Push notifications

This uses ntfy. Install the ntfy app on your iPhone and subscribe to a private,
hard-to-guess topic. Add that topic in GitHub:

Repository -> Settings -> Secrets and variables -> Actions -> New repository secret

Name: `NTFY_TOPIC`
Value: your private topic name

Keep the topic private; anyone who knows it may be able to publish messages to it.

## Enable and test

1. Upload these files to the repository, preserving their paths.
2. Open Actions and enable workflows if GitHub asks.
3. Open "Gamma Hoody stock monitor" and select "Run workflow" for a manual test.
4. Open the run and inspect logs. A safe no-alert result is expected if the page
   selectors do not match; do not loosen the checks without verifying the page.
5. Confirm the scheduled workflow is enabled.

## Schedule

The workflow requests a check every 5 minutes. GitHub Actions schedules are best
effort and may be delayed, especially during periods of high GitHub load.
