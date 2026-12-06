"""Preview UI checks: forced password change redirect, role gating, idle logout.

Build and serve the preview with a 1-minute idle limit, then run this script:
  cd web && VITE_IDLE_LOGOUT_MIN=1 npm run build:preview && npm run serve:preview
  .venv/Scripts/python tests/ui/ui_check.py        # SEISRA_PREVIEW_URL overrides the URL
Needs playwright (`pip install playwright && playwright install chromium`). Takes about 2 minutes."""
import os
import sys
import time

from playwright.sync_api import sync_playwright

BASE = os.getenv("SEISRA_PREVIEW_URL", "http://127.0.0.1:5174").rstrip("/")
results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail and not ok else ""))


def path_of(page):
    return page.url.split("?")[0]


with sync_playwright() as p:
    browser = p.chromium.launch()

    # must_change_password: every page redirects to /config/account
    context = browser.new_context()
    page = context.new_page()
    page.goto(BASE + "/config/plan?mustchange=1", wait_until="load")
    page.wait_for_timeout(4000)
    check("mustchange: /config/plan redirects to /config/account", path_of(page).endswith("/config/account"), page.url)
    page.goto(BASE + "/workbench", wait_until="load")
    page.wait_for_timeout(3000)
    check("mustchange: /workbench redirects to /config/account", path_of(page).endswith("/config/account"), page.url)
    context.close()

    # role gating: operator has no audit log, viewer has no Workbench
    for role, route, marker in (("operator", "/config/audit", "Log Audit"), ("viewer", "/workbench", "Workbench")):
        context = browser.new_context()
        page = context.new_page()
        page.goto(BASE + f"{route}?role={role}", wait_until="load")
        page.wait_for_timeout(3000)
        blocked = not path_of(page).endswith(route) or marker not in page.inner_text("body")
        check(f"{role} cannot open {route}", blocked, page.url)
        context.close()

    # idle logout after VITE_IDLE_LOGOUT_MIN=1 minute without input
    context = browser.new_context()
    page = context.new_page()
    page.goto(BASE + "/", wait_until="load")
    page.wait_for_timeout(3000)
    check("idle: signed in at start", page.locator("text=Pengaturan").count() > 0)
    start, warned, logged_out = time.time(), False, False
    while time.time() - start < 100:
        page.wait_for_timeout(2000)
        try:
            text = page.inner_text("body")
        except Exception:  # the page is reloading after logout
            continue
        warned = warned or "Sesi akan berakhir dalam 1 menit" in text
        if page.locator("input[type=password]").count() > 0:
            logged_out = True
            break
    check("idle: warning shown", warned)
    check("idle: login form after about 60 s", logged_out, f"{time.time() - start:.0f}s")
    context.close()
    browser.close()

print(f"{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
