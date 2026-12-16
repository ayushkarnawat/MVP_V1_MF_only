"""Render each mk-<n>.html to mk-<n>.png (light) and mk-<n>.dark.png at 1280 px. Needs playwright + chromium."""
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
with sync_playwright() as p:
    b = p.chromium.launch()
    for scheme, suffix in (("light", ""), ("dark", ".dark")):
        ctx = b.new_context(viewport={"width": 1280, "height": 900}, color_scheme=scheme)
        pg = ctx.new_page()
        for f in sorted(HERE.glob("mk-*.html"), key=lambda x: int(x.stem.split("-")[1])):
            pg.goto(f.as_uri())
            pg.locator("section.mk").first.screenshot(path=str(HERE / f"{f.stem}{suffix}.png"))
    b.close()
print("rendered")
