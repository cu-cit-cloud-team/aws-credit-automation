"""Debug: inspect what appears after expanding an account on the SSO portal."""

import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp("http://localhost:9222")
        context = browser.contexts[0]
        portal = context.pages[0]
        await portal.wait_for_load_state("networkidle")

        # Click first account to expand
        first = portal.locator('[data-testid="account-list-cell"]').first
        await first.click()
        await portal.wait_for_timeout(1500)

        # Get the parent element's HTML to see siblings (permission sets)
        parent_html = await first.evaluate("el => el.parentElement.innerHTML")
        print("--- PARENT HTML (first 5000 chars) ---")
        print(parent_html[:5000])

        # Also search the whole page for "AWSAdministratorAccess" text
        print("\n--- ELEMENTS CONTAINING 'AWSAdministratorAccess' ---")
        matches = portal.locator("text=AWSAdministratorAccess")
        count = await matches.count()
        print(f"Found {count} matches")
        for i in range(min(count, 3)):
            tag = await matches.nth(i).evaluate("el => el.tagName")
            outer = await matches.nth(i).evaluate("el => el.outerHTML")
            print(f"\n[{i}] tag={tag}")
            print(outer[:500])

        # Look for "Management console" too
        print("\n--- ELEMENTS CONTAINING 'Management console' ---")
        mgmt = portal.locator("text=Management console")
        count = await mgmt.count()
        print(f"Found {count} matches")
        for i in range(min(count, 3)):
            outer = await mgmt.nth(i).evaluate("el => el.outerHTML")
            print(f"\n[{i}]")
            print(outer[:500])

if __name__ == "__main__":
    asyncio.run(main())
