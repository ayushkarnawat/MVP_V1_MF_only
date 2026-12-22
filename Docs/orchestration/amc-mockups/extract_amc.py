"""Extract the ten Collector and Admin mockups from the AMC artifact, in live design tokens, and render them.

Usage: python extract_amc.py            (needs internet once: the mockups' fonts come from Google Fonts)

Each state becomes `<id>.html` (its markup, inside a `.mock` element), pictures `<id>.png` and `<id>.dark.png`, and
element trees `<id>.tree.json` and `<id>.dark.tree.json`. Colours are replaced through tokens.json, so the pictures show
what a correct build looks like in both themes. The drawn fund-house page behind the panel is left out.
"""

import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gre-mockups"))
import render_gre  # noqa: E402

ARTIFACT = HERE.parent / "2026-11-27-amc-data-pipelines-plan.html"
PALETTE = HERE.parents[2] / "frontend/src/styles/palette-tokens.css"
TOKENS = json.loads((HERE / "tokens.json").read_text(encoding="utf-8"))
SETS = (("A2C", "a2c", 6), ("ADM", "adm", 4))
FONTS = ("file:", "https://fonts.googleapis.com/", "https://fonts.gstatic.com/")
PANEL_WIDTH, HEIGHT = 440, 900
# The Admin site asks for Manrope but does not load it, so its text is the system font. The owner chose to keep that
# (22 Dec 2026): the pictures are drawn in it. Headings stay DM Sans, which the Admin loads.
ADMIN_TEXT = '-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif'
_VARS = re.compile(r"var\((--[a-z0-9]+)\)")
_HEX = re.compile(r"#[0-9A-Fa-f]{3,6}\b")


def to_tokens(text: str) -> str:
    """Replace the drawing's own variables and fixed colours by live tokens. Unknown colours stay and fail the test."""
    text = _VARS.sub(lambda m: f"var({TOKENS['vars'].get(m[1], m[1])})", text)
    for prop, token in TOKENS["white"].items():
        text = re.sub(rf"(?i)(?<![-\w]){prop}:\s*#fff(?:fff)?\b", f"{prop}:var({token})", text)
    known = {**{k: f"var({v})" for k, v in TOKENS["hex"].items()}, **TOKENS["mixes"]}
    return _HEX.sub(lambda m: known.get(m[0].upper(), m[0]), text)


def stylesheet(html: str) -> str:
    """The artifact's own rules (app, panel and base elements), then the live tokens."""
    lines = []
    for block in re.findall(r"<style>(.*?)</style>", html, re.S):
        for line in block.splitlines():
            if re.match(r"\s*(--|width:1440px;min-height:900px|\.app(\.dk)?\{|@media \(prefers|body\{|main\{|section\{)", line):
                continue  # the drawing's own variables and the article's page layout
            lines.append(to_tokens(line) if re.match(r"\s*\.(app|spn|pb|mu2)\b", line) else line)
    app = re.search(r"width:1440px;min-height:900px;[^}]*\}", html)[0]
    return ("\n".join(lines) + "\n.app{" + to_tokens(app) + "\nhtml,body{margin:0;padding:0;background:var(--ui-page)}\n"
            + PALETTE.read_text(encoding="utf-8")
            + '\n:root{--color-text-secondary:#5C5C5C}[data-theme="dark"]{--color-text-secondary:#A3A3A3}\n')


def crop(path: Path) -> None:
    with Image.open(path) as picture:
        picture.crop((0, 0, PANEL_WIDTH, HEIGHT)).save(path)


def render_state(row: dict) -> None:
    render_gre.render(HERE / row["file"], allow=FONTS)
    if row["panel_only"]:
        for suffix in (".png", ".dark.png"):
            crop((HERE / row["file"]).with_suffix(suffix))


def main() -> None:
    source = ARTIFACT.read_text(encoding="utf-8")
    source = re.sub(r"'?Manrope'?,Inter,(?:system-ui,)?sans-serif", ADMIN_TEXT, source)
    fonts = re.search(r'<link rel="stylesheet" href="https://fonts[^>]*>', source)[0]
    (HERE / "amc.css").write_text(stylesheet(source), encoding="utf-8", newline="\n")
    manifest = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1600, "height": 1000})
        page.goto(ARTIFACT.as_uri(), wait_until="domcontentloaded")
        for key, prefix, count in SETS:
            tabs = page.locator(f'.desk[data-k="{key}"] .desk-tabs button')
            assert tabs.count() == count, (key, tabs.count())
            for number in range(1, count + 1):
                tabs.nth(number - 1).click()
                panel_only = prefix == "a2c" and number > 1
                markup = page.evaluate(
                    "([k, sel]) => document.querySelector(`.desk[data-k=\"${k}\"] .desk-sc ${sel}`).outerHTML",
                    [key, ".spn" if panel_only else ".app"])
                caption = page.locator(f'.desk[data-k="{key}"] .desk-cap').inner_text()
                manifest.append({"set": prefix, "state": number, "label": tabs.nth(number - 1).inner_text(),
                                 "caption": caption, "file": f"{prefix}-{number}.html", "panel_only": panel_only,
                                 "markup": to_tokens(markup)})
        browser.close()
    for row in manifest:
        size = f"width:{PANEL_WIDTH}px;min-height:{HEIGHT}px;display:block" if row["panel_only"] else "width:1440px"
        inner = f'<div class="app" style="{size}">{row.pop("markup")}</div>' if row["panel_only"] else row.pop("markup")
        (HERE / row["file"]).write_text(
            f'<!doctype html><html data-theme="light"><head><meta charset="utf-8"><title>{row["label"]}</title>{fonts}'
            f'<link rel="stylesheet" href="amc.css"></head><body><div class="mock">{inner}</div></body></html>\n',
            encoding="utf-8", newline="\n")
    with ProcessPoolExecutor(max_workers=4) as pool:  # one browser per state; four at a time keeps the laptop usable
        list(pool.map(render_state, manifest))
    (HERE / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(len(manifest), "states")


if __name__ == "__main__":
    main()
