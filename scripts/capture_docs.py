"""Screenshots and diagrams for the release documents (docs/deliverables/img/).

    cd web && npm run serve:preview                 # UI preview with fixture data on :5174
    .venv/Scripts/python scripts/capture_docs.py    # every screenshot + every diagram
    .venv/Scripts/python scripts/capture_docs.py diagrams

Needs Playwright (`uv pip install playwright` + `python -m playwright install chromium`), a
writing tool, not an application dependency. Screenshots come from the preview build, so they
show fixture data; diagrams are docs/deliverables/diagrams/*.mmd rendered with Mermaid.
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs" / "deliverables"
OUT = DOCS / "img"
BASE = "http://127.0.0.1:5174"
MERMAID = "https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.min.js"
DESKTOP, PHONE = {"width": 1440, "height": 900}, {"width": 390, "height": 844}

# (file slug, route with preview knobs ?role=&plan=&credits=&degraded=, extra variants)
SHOTS = [
    ("login", "/", ()),
    ("signup", "/signup", ()),
    ("home", "/", ("dark", "phone")),
    ("home-degraded", "/?credits=0&degraded=1", ()),
    ("events", "/eq-view", ()),
    ("stations", "/station-view", ()),
    ("trace", "/trace-view", ()),
    ("origin-locator", "/origin-locator-view/events", ()),
    ("workbench", "/workbench?role=operator", ("dark", "phone")),
    ("workbench-run", "/workbench/runs/preview-run-a?role=operator", ()),
    ("config-plan", "/config/plan", ()),
    ("config-pipeline", "/config/pipeline", ("dark", "phone")),
    ("config-pipeline-viewer", "/config/pipeline?role=viewer", ()),
    ("config-station", "/config/station", ()),
    ("config-user", "/config/user", ()),
    ("config-organization", "/config/organization", ()),
    ("config-billing", "/config/billing", ()),
    ("config-account", "/config/account", ()),
    ("config-audit", "/config/audit", ()),
    ("invoice-print", "/config/billing/print/preview-inv-1", ()),
    ("admin-catalog", "/admin/catalog?role=superadmin", ()),
]


def screenshot(browser, slug, route, variant):
    context = browser.new_context(viewport=PHONE if variant == "phone" else DESKTOP, device_scale_factor=1)
    theme = "dark" if variant == "dark" else "light"
    signed_out = "sessionStorage.setItem('preview-booted', '1');" if slug == "login" else ""
    context.add_init_script(f"localStorage.setItem('seisra-theme', '{theme}'); {signed_out}")
    page = context.new_page()
    page.goto(BASE + route, wait_until="load")
    page.wait_for_timeout(3000)  # charts, map tiles and fake sockets settle
    name = f"{slug}-{variant}.png"
    page.screenshot(path=OUT / name)
    context.close()
    print(name)


def diagrams(browser):
    page = browser.new_page(device_scale_factor=2, viewport={"width": 1600, "height": 1200})
    page.set_content(f"<html><body style='background:#fff;margin:0'><div id='d'></div><script src='{MERMAID}'></script></body></html>")
    page.wait_for_function("window.mermaid !== undefined")
    page.evaluate("mermaid.initialize({startOnLoad:false, theme:'neutral', fontFamily:'Arial'})")
    for source in sorted((DOCS / "diagrams").glob("*.mmd")):
        svg = page.evaluate("async (code) => (await mermaid.render('g' + Date.now(), code)).svg", source.read_text(encoding="utf-8"))
        page.evaluate("(svg) => { document.getElementById('d').innerHTML = svg }", svg)
        page.locator("#d svg").screenshot(path=OUT / f"diagram-{source.stem}.png")
        print(f"diagram-{source.stem}.png")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    only = set(sys.argv[1:])
    with sync_playwright() as p:
        browser = p.chromium.launch()
        if not only or "diagrams" in only:
            diagrams(browser)
        if not only or "screens" in only:
            for slug, route, extra in SHOTS:
                for variant in ("light", *extra):
                    screenshot(browser, slug, route, variant)
        browser.close()
