"""
Collect AWS credit info across all accounts from AWS Identity Center portal.

Prerequisites:
  1. Chrome running with on the Docker/devcontainer host: 
       google-chrome --remote-debugging-port=9222 --remote-debugging-address=0.0.0.0 --user-data-dir=/tmp/chrome-debug-profile
  2. Already logged into your AWS Identity Center portal page in that Chrome instance.
  3. This project running as a devcontainer (Docker container) in VS Code
"""

import asyncio
import json
import os
from playwright.async_api import async_playwright

# This is the IP address of the Docker host from the perspective of the devcontainer.
#  Adjust if needed.
CDP_URL = os.environ.get("CDP_URL", "http://localhost:9222")

CREDITS_URL = "https://us-east-1.console.aws.amazon.com/billing/home#/credits"

TARGET_ROLE = os.environ.get("TARGET_ROLE", "AWSAdministratorAccess")


async def expand_all_accounts(portal):
    """Click each account cell to expand and reveal federation links."""
    cells = portal.locator('[data-testid="account-list-cell"]')
    count = await cells.count()
    print(f"Found {count} account(s)")
    for i in range(count):
        cell = cells.nth(i)
        if await cell.get_attribute("aria-expanded") != "true":
            await cell.click()
            await portal.wait_for_timeout(300)


async def get_admin_links(portal):
    """Collect all TARGET_ROLE federation links with account info."""
    links = portal.locator('a[data-testid="federation-link"]')
    results = []
    for i in range(await links.count()):
        link = links.nth(i)
        text = (await link.inner_text()).strip()
        href = await link.get_attribute("href") or ""
        if TARGET_ROLE in text and "account_id=" in href:
            acct_id = href.split("account_id=")[1].split("&")[0]
            # Get account name from the nearby account cell
            name = await link.evaluate("""el => {
                let node = el;
                while (node && !node.querySelector('[data-testid="account-list-cell"]')) {
                    node = node.parentElement;
                }
                const cell = node?.querySelector('[data-testid="account-list-cell"]');
                return cell ? cell.querySelector('strong')?.textContent?.trim() || '' : '';
            }""")
            results.append({"name": name or acct_id, "id": acct_id, "element": link})
    return results


async def scrape_credits(page):
    """Navigate to credits page and extract credit rows. Returns (status, credits)."""
    try:
        await page.goto(CREDITS_URL, wait_until="domcontentloaded", timeout=60000)
        # Wait for any redirects to settle (SCP blocks redirect after initial load)
        await page.wait_for_timeout(5000)
    except Exception:
        return "error: timed out loading billing page (possibly blocked by SCP)", []

    # Check for SCP/access error after redirects have settled
    page_text = await page.inner_text("body")
    if "something went wrong" in page_text.lower():
        return "error: billing page blocked (SCP or permissions issue)", []

    try:
        await page.wait_for_selector("table", timeout=15000)
    except Exception:
        return "no credits table found (may have no credits, or page is restricted)", []

    credits = []
    rows = page.locator("table tbody tr")
    for i in range(await rows.count()):
        cells = rows.nth(i).locator("td")
        if await cells.count() >= 5:
            credits.append({
                "credit_name": (await cells.nth(0).inner_text()).strip(),
                "amount_issued": (await cells.nth(1).inner_text()).strip(),
                "expiration_date": (await cells.nth(2).inner_text()).strip(),
                "amount_used": (await cells.nth(3).inner_text()).strip(),
                "amount_remaining": (await cells.nth(4).inner_text()).strip(),
            })
    return "ok", credits


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp(CDP_URL, is_local=True)
        context = browser.contexts[0]
        portal = context.pages[0]

        print("Connected to browser. Reading SSO portal...")
        await portal.wait_for_load_state("networkidle")

        await expand_all_accounts(portal)
        await portal.wait_for_timeout(500)

        admin_links = await get_admin_links(portal)
        print(f"Found {len(admin_links)} AWSAdministratorAccess link(s)\n")

        report = {}
        for acct in admin_links:
            label = f"{acct['name']} ({acct['id']})"
            print(f"Processing: {label}")
            try:
                async with context.expect_page(timeout=30000) as new_page_info:
                    await acct["element"].click()
                console_page = await new_page_info.value
                # Wait for SSO federation redirects to complete and land on the console
                await console_page.wait_for_url("**/console.aws.amazon.com/**", timeout=60000)

                status, credits = await scrape_credits(console_page)
                report[label] = {"status": status, "credits": credits}
                if status == "ok":
                    print(f"  Found {len(credits)} credit(s)")
                else:
                    print(f"  {status}")
                await console_page.close()
            except Exception as e:
                msg = "error: failed to open console (timeout or access denied)"
                print(f"  {msg}")
                report[label] = {"status": msg, "credits": []}
                # Try to close any stray pages
                for pg in context.pages:
                    if pg != portal:
                        await pg.close()
            # Brief pause between accounts to avoid SSO rate limiting
            await portal.wait_for_timeout(1000)

        # Print report
        print("\n" + "=" * 70)
        print("AWS CREDITS REPORT")
        print("=" * 70)
        for account, data in report.items():
            print(f"\n{account}")
            print("-" * len(account))
            if data["status"] != "ok":
                print(f"  ⚠ {data['status']}")
            elif not data["credits"]:
                print("  No credits found.")
            else:
                for c in data["credits"]:
                    print(f"  Credit:     {c['credit_name']}")
                    print(f"  Issued:     {c['amount_issued']}")
                    print(f"  Expires:    {c['expiration_date']}")
                    print(f"  Used:       {c['amount_used']}")
                    print(f"  Remaining:  {c['amount_remaining']}")
                    print()

        with open("credits_report.json", "w") as f:
            json.dump(report, f, indent=2)
        print("JSON report saved to credits_report.json")


if __name__ == "__main__":
    asyncio.run(main())
