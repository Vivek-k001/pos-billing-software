"""
Screenshot capture script for POS Billing Software
Captures screenshots of all major pages for use in the PDF guide.
"""
import os
import time
from playwright.sync_api import sync_playwright

BASE_URL = "http://localhost:5000"
SCREENSHOT_DIR = os.path.join(os.path.dirname(__file__), "screenshots")

os.makedirs(SCREENSHOT_DIR, exist_ok=True)

def capture_screenshots():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 860})
        page = context.new_page()

        print("Opening POS app...")
        page.goto(BASE_URL, wait_until="networkidle", timeout=15000)
        time.sleep(2)

        # --- LOGIN ---
        print("Logging in...")
        page.fill('input[id="username"]', 'admin')
        page.fill('input[id="password"]', 'admin123')
        page.click('button[type="submit"]')
        page.wait_for_url("**/dashboard", timeout=10000)
        time.sleep(2)

        # --- DASHBOARD ---
        print("Capturing dashboard...")
        page.screenshot(path=os.path.join(SCREENSHOT_DIR, "dashboard.png"), full_page=False)
        print("  Saved dashboard.png")

        # --- PRODUCTS ---
        print("Navigating to Products...")
        page.click('text=Products')
        time.sleep(2)
        page.screenshot(path=os.path.join(SCREENSHOT_DIR, "products.png"), full_page=False)
        print("  Saved products.png")

        # --- INVOICE ENTRY ---
        print("Navigating to Invoice Entry...")
        page.click('text=Invoice Entry')
        time.sleep(2)
        page.screenshot(path=os.path.join(SCREENSHOT_DIR, "billing.png"), full_page=False)
        print("  Saved billing.png")

        # --- INVOICE HISTORY ---
        print("Navigating to Invoice History...")
        page.click('text=Invoice History')
        time.sleep(2)
        page.screenshot(path=os.path.join(SCREENSHOT_DIR, "history.png"), full_page=False)
        print("  Saved history.png")

        # --- DAILY REPORT ---
        print("Navigating to Daily Report...")
        page.click('text=Daily Report')
        time.sleep(2)
        page.screenshot(path=os.path.join(SCREENSHOT_DIR, "daily_report.png"), full_page=False)
        print("  Saved daily_report.png")

        # --- MONTHLY REPORT ---
        print("Navigating to Monthly Report...")
        page.click('text=Monthly Report')
        time.sleep(2)
        page.screenshot(path=os.path.join(SCREENSHOT_DIR, "monthly_report.png"), full_page=False)
        print("  Saved monthly_report.png")

        # --- BACKUP WIDGET (Dashboard) ---
        print("Navigating back to Dashboard for backup widget...")
        page.click('text=Dashboard')
        time.sleep(2)
        # Try to click the gear button to show backup config
        try:
            backup_btn = page.locator('button[title="Configure OneDrive Backup"]')
            backup_btn.click()
            time.sleep(1)
        except:
            pass
        page.screenshot(path=os.path.join(SCREENSHOT_DIR, "dashboard_backup.png"), full_page=False)
        print("  Saved dashboard_backup.png")

        browser.close()
        print("\nAll screenshots captured successfully!")
        print(f"Saved in: {SCREENSHOT_DIR}")

if __name__ == "__main__":
    capture_screenshots()
