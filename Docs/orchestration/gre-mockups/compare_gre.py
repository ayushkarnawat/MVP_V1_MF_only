#!/usr/bin/env python3
"""Compare captured 1440x810 trees against gold/property light and dark mockup trees (case-driven)."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

EXACT_STYLE_PROPS = (
    "font-size",
    "font-weight",
    "color",
    "background-color",
    "border-radius",
    "padding",
    "gap",
)

PX_RE = re.compile(r"^(-?\d+(?:\.\d+)?)px$")
BORDER_RE = re.compile(r"^\s*([^\s]+)\s+([^\s]+)\s+(.+?)\s*$")


def selector_for(node: dict[str, Any]) -> str:
    tag = node.get("tag", "div")
    cls = (node.get("class") or "").strip().split()
    if cls:
        return f"{tag}.{'.'.join(cls[:2])}"
    return tag


def find_ref_tree(mockups_dir: Path, set_key: str, num_str: str, theme: str = "light") -> Path | None:
    set_dir = mockups_dir / set_key
    if not set_dir.is_dir():
        return None
    suffix = ".dark.tree.json" if theme == "dark" else ".tree.json"
    matches = sorted(path for path in set_dir.glob(f"{num_str}-*{suffix}")
                     if theme == "dark" or not path.name.endswith(".dark.tree.json"))
    return matches[0] if matches else None


def box_bounds(node: dict[str, Any]) -> tuple[float, float, float, float]:
    box = node.get("box", {})
    x = float(box.get("x", 0))
    y = float(box.get("y", 0))
    w = float(box.get("w", 0))
    h = float(box.get("h", 0))
    return x, y, x + w, y + h


def parse_px(value: Any) -> float | None:
    if not isinstance(value, str):
        return None
    m = PX_RE.match(value.strip())
    return float(m.group(1)) if m else None


def parse_border(value: Any) -> tuple[float, str, str]:
    if not isinstance(value, str) or not value.strip():
        return 0.0, "none", ""
    m = BORDER_RE.match(value)
    if not m:
        return 0.0, "none", value.strip()
    w_str, style, color = m.group(1), m.group(2), m.group(3)
    width = parse_px(w_str)
    return (width if width is not None else 0.0), style, color


def has_visible_bg(node: dict[str, Any]) -> bool:
    bg = (node.get("background-color") or "").strip().lower()
    return bool(bg) and bg not in ("rgba(0, 0, 0, 0)", "transparent")


def compare_case(
    case_id: str,
    theme: str,
    built: list[dict[str, Any]],
    ref: list[dict[str, Any]],
) -> tuple[list[str], list[str], list[str]]:
    style_diffs: list[str] = []
    missing_diffs: list[str] = []
    text_diffs: list[str] = []

    ref_by_text: dict[str, list[tuple[int, dict[str, Any]]]] = {}
    for idx, node in enumerate(ref):
        txt = node.get("text", "")
        if txt:
            ref_by_text.setdefault(txt, []).append((idx, node))

    used_ref: set[int] = set()
    matched_pairs: list[tuple[dict[str, Any], dict[str, Any], str]] = []

    for b_node in built:
        txt = b_node.get("text", "")
        if not txt:
            continue
        sel = selector_for(b_node)
        candidates = [(i, r) for i, r in ref_by_text.get(txt, []) if i not in used_ref]
        if not candidates:
            text_diffs.append(f"{case_id} | {theme} | {sel} | TEXT_NOT_IN_REFERENCE | found={txt!r}")
            continue
        r_idx, r_node = candidates[0]
        used_ref.add(r_idx)
        matched_pairs.append((b_node, r_node, txt))

    for b_node, r_node, txt in matched_pairs:
        sel = selector_for(b_node)

        for prop in EXACT_STYLE_PROPS:
            rv = r_node.get(prop)
            bv = b_node.get(prop)
            if rv != bv:
                style_diffs.append(f"{case_id} | {theme} | {sel} ({prop}) | expected={rv!r} | found={bv!r}")

        # line-height: ignore if either side is "normal" or diff <= 1.5px
        r_lh = r_node.get("line-height")
        b_lh = b_node.get("line-height")
        if r_lh != "normal" and b_lh != "normal" and r_lh != b_lh:
            r_lh_px = parse_px(r_lh)
            b_lh_px = parse_px(b_lh)
            if r_lh_px is not None and b_lh_px is not None:
                if abs(r_lh_px - b_lh_px) > 1.5:
                    style_diffs.append(f"{case_id} | {theme} | {sel} (line-height) | expected={r_lh!r} | found={b_lh!r}")
            else:
                style_diffs.append(f"{case_id} | {theme} | {sel} (line-height) | expected={r_lh!r} | found={b_lh!r}")

        # border: skip if both widths are 0; otherwise compare width, style, color separately
        rw, r_style, r_col = parse_border(r_node.get("border"))
        bw, b_style, b_col = parse_border(b_node.get("border"))
        if rw > 0.0 or bw > 0.0:
            if abs(rw - bw) > 0.01:
                style_diffs.append(f"{case_id} | {theme} | {sel} (border.width) | expected={rw:g}px | found={bw:g}px")
            if r_style != b_style:
                style_diffs.append(f"{case_id} | {theme} | {sel} (border.style) | expected={r_style!r} | found={b_style!r}")
            if r_col != b_col:
                style_diffs.append(f"{case_id} | {theme} | {sel} (border.color) | expected={r_col!r} | found={b_col!r}")

        # box width/height: only elements with own text or visible background, diff > 3px
        if txt or has_visible_bg(b_node) or has_visible_bg(r_node):
            r_box = r_node.get("box", {})
            b_box = b_node.get("box", {})
            for axis in ("w", "h"):
                rv = float(r_box.get(axis, 0))
                bv = float(b_box.get(axis, 0))
                if abs(rv - bv) > 3.0:
                    style_diffs.append(f"{case_id} | {theme} | {sel} (box.{axis}) | expected={rv:.1f} | found={bv:.1f}")

    # REFERENCE_TEXT_MISSING: region from matched pairs with len(text) >= 6 and unique in reference
    anchor_bounds = [
        box_bounds(r_node)
        for _, r_node, txt in matched_pairs
        if len(txt) >= 6 and len(ref_by_text.get(txt, [])) == 1
    ]
    if anchor_bounds:
        min_x = min(b[0] for b in anchor_bounds) - 8.0
        min_y = min(b[1] for b in anchor_bounds) - 8.0
        max_x2 = max(b[2] for b in anchor_bounds) + 8.0
        max_y2 = max(b[3] for b in anchor_bounds) + 8.0

        for r_idx, r_node in enumerate(ref):
            if r_idx in used_ref:
                continue
            r_txt = r_node.get("text", "")
            if not r_txt:
                continue
            rx1, ry1, rx2, ry2 = box_bounds(r_node)
            if rx1 >= min_x and ry1 >= min_y and rx2 <= max_x2 and ry2 <= max_y2:
                r_sel = selector_for(r_node)
                missing_diffs.append(
                    f"{case_id} | {theme} | {r_sel} | REFERENCE_TEXT_MISSING | expected={r_txt!r} | found=<missing>"
                )

    return style_diffs, missing_diffs, text_diffs


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare captured 1440x810 trees with mockup trees.")
    parser.add_argument("out_dir", help="Capture output directory")
    parser.add_argument("mockups_dir", nargs="?", default=str(Path(__file__).resolve().parent),
                        help="Mockups root directory (default: beside this script)")
    parser.add_argument("--case", action="append", dest="cases", help="Case ID to print detail for (repeatable)")
    parser.add_argument("--summary", action="store_true", help="Print one-line summary per case")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    mockups_dir = Path(args.mockups_dir)
    selected_cases = set(args.cases or [])
    summary_mode = args.summary or not selected_cases

    built_trees = sorted(out_dir.glob("*/*.1440x810.tree.json"))
    for built_path in built_trees:
        set_key = built_path.parent.name
        parts = built_path.name.split(".")
        if len(parts) < 4:
            continue
        num_str, theme = parts[0], parts[1]
        case_id = f"{set_key}/{num_str}"
        if selected_cases and case_id not in selected_cases:
            continue

        ref_path = find_ref_tree(mockups_dir, set_key, num_str, theme)
        if ref_path is None:
            print(f"{case_id} | {theme} | NO_REFERENCE")
            continue

        built = json.loads(built_path.read_text(encoding="utf-8"))
        ref = json.loads(ref_path.read_text(encoding="utf-8"))
        style_diffs, missing_diffs, text_diffs = compare_case(case_id, theme, built, ref)

        if summary_mode:
            print(f"{case_id} | {theme} | style={len(style_diffs)} | missing={len(missing_diffs)} | text={len(text_diffs)}")
        else:
            for line in style_diffs:
                print(line)
            for line in missing_diffs:
                print(line)
            if text_diffs:
                print(f"{case_id} | {theme} | data or wording differs (check against the mockup):")
                for line in text_diffs:
                    print(line)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
