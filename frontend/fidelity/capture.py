#!/usr/bin/env python3
"""Capture screenshots and DOM measurement trees for the fidelity harness."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

TREE_JS = """
() => {
  const skipTags = new Set(["script", "style", "noscript", "link", "meta", "head", "title"]);
  const out = [];
  const root = document.documentElement;
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
  let node = walker.currentNode;
  while (node) {
    const tag = node.tagName.toLowerCase();
    if (!skipTags.has(tag)) {
      const cs = getComputedStyle(node);
      const rect = node.getBoundingClientRect();
      if (cs.display !== "none" && cs.visibility !== "hidden" && (rect.width > 0 || rect.height > 0)) {
        let ownText = "";
        for (const child of node.childNodes) {
          if (child.nodeType === Node.TEXT_NODE) {
            ownText += child.textContent || "";
          }
        }
        ownText = ownText.replace(/\\s+/g, " ").trim();
        const cls = typeof node.className === "string"
          ? node.className
          : (node.getAttribute("class") || "");
        out.push({
          tag,
          class: cls,
          text: ownText,
          box: { x: rect.x, y: rect.y, w: rect.width, h: rect.height },
          "font-size": cs.fontSize,
          "font-weight": cs.fontWeight,
          "line-height": cs.lineHeight,
          color: cs.color,
          "background-color": cs.backgroundColor,
          border: cs.border,
          "border-radius": cs.borderRadius,
          padding: cs.padding,
          gap: cs.gap,
        });
      }
    }
    node = walker.nextNode();
  }
  return out;
}
"""


def parse_sizes(raw: str) -> list[tuple[int, int, str]]:
    sizes: list[tuple[int, int, str]] = []
    for part in raw.split(","):
        token = part.strip()
        if not token:
            continue
        w_str, h_str = token.lower().split("x", 1)
        sizes.append((int(w_str), int(h_str), token))
    return sizes


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture fidelity harness screens.")
    parser.add_argument("base_url", help="Harness base URL, e.g. http://localhost:5199")
    parser.add_argument("out_dir", help="Output directory for PNG and .tree.json files")
    parser.add_argument("--case", action="append", dest="cases", help="Case ID (repeatable)")
    parser.add_argument("--themes", default="light,dark", help="Comma-separated themes")
    parser.add_argument("--sizes", default="1440x810,1280x600,1536x730", help="Comma-separated WxH sizes")
    args = parser.parse_args()

    base_url = args.base_url.rstrip("/")
    out_dir = Path(args.out_dir)
    themes = [t.strip() for t in args.themes.split(",") if t.strip()]
    sizes = parse_sizes(args.sizes)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page()
            case_ids = args.cases
            if not case_ids:
                page.goto(f"{base_url}/?list=1", wait_until="networkidle")
                page.wait_for_selector("#fidelity-list")
                case_ids = json.loads(page.locator("#fidelity-list").inner_text())

            for case_id in case_ids:
                if "/" not in case_id:
                    continue
                set_key, num_str = case_id.split("/", 1)
                case_dir = out_dir / set_key
                case_dir.mkdir(parents=True, exist_ok=True)

                for theme in themes:
                    for w, h, size_label in sizes:
                        page.set_viewport_size({"width": w, "height": h})
                        url = f"{base_url}/?case={case_id}&theme={theme}"
                        page.goto(url, wait_until="networkidle")
                        page.wait_for_function(
                            "() => { const r = document.querySelector('#fidelity-root'); return r && r.children.length > 0 && r.getAttribute('data-ready') === 'true'; }"
                        )
                        page.wait_for_load_state("networkidle")

                        stem = f"{num_str}.{theme}.{size_label}"
                        page.screenshot(path=str(case_dir / f"{stem}.png"), full_page=True)
                        tree = page.evaluate(TREE_JS)
                        (case_dir / f"{stem}.tree.json").write_text(
                            json.dumps(tree, indent=2),
                            encoding="utf-8",
                        )
        finally:
            browser.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
