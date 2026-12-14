"""Render extracted mockups using the backend venv: python render.py XR | all.

Light trees are flat lists in DOM order. CSS keys retain their computed CSS
names; boxes use document coordinates in CSS pixels and text excludes children.
"""

import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright


def render(state_html: Path) -> None:
    """Write a full-page PNG and, for a light state, its visible-element tree."""
    state_html = state_html.resolve(strict=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 810})
            # Explore mockups link web fonts; offline the screenshot waits for them forever. Block every non-file request so the system fallback font is used (sizes, boxes and colours in the tree are unaffected).
            page.route("**/*", lambda route: route.continue_() if route.request.url.startswith("file:") else route.abort())
            page.goto(state_html.as_uri(), wait_until="load")
            page.evaluate("() => document.fonts.ready")
            page.screenshot(path=str(state_html.with_suffix(".png")), full_page=True)
            if not state_html.name.endswith(".dark.html"):
                tree = page.evaluate(
                    """() => Array.from(document.querySelectorAll('*')).flatMap(el => {
                        const box = el.getBoundingClientRect();
                        if (!el.checkVisibility({checkOpacity: true,
                                checkVisibilityCSS: true, contentVisibilityAuto: true})
                                || box.width <= 0 || box.height <= 0) return [];
                        const style = getComputedStyle(el);
                        const properties = ['font-size', 'font-weight', 'line-height',
                            'color', 'background-color', 'border', 'border-radius',
                            'padding', 'gap'];
                        return [{
                            tag: el.tagName.toLowerCase(),
                            class: el.getAttribute('class') || '',
                            text: Array.from(el.childNodes)
                                .filter(node => node.nodeType === Node.TEXT_NODE)
                                .map(node => node.textContent).join('').trim(),
                            box: {x: box.x + window.scrollX, y: box.y + window.scrollY,
                                w: box.width, h: box.height},
                            ...Object.fromEntries(properties.map(name =>
                                [name, style.getPropertyValue(name)]))
                        }];
                    })"""
                )
                state_html.with_suffix(".tree.json").write_text(
                    json.dumps(tree, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
        finally:
            browser.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sets", nargs="+", metavar="set-key", help="set folders, or all")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    folders = {folder.name: folder for folder in root.iterdir() if folder.is_dir()
               and next(folder.glob("*.html"), None) is not None}
    if "all" in args.sets and args.sets != ["all"]:
        parser.error("use all by itself")
    keys = sorted(folders) if args.sets == ["all"] else list(dict.fromkeys(args.sets))
    if not keys:
        parser.error("no extracted sets found; run extract.mjs first")
    for key in keys:
        if key not in folders:
            parser.error(f"unknown or empty set: {key}")
    for key in keys:
        for state_html in sorted(folders[key].glob("*.html")):
            render(state_html)
        print(f"Rendered {key}")


if __name__ == "__main__":
    main()
