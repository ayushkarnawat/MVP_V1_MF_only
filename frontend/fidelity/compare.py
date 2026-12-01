#!/usr/bin/env python3
"""Compare captured 1440x810 trees against mockup reference .tree.json files (case-driven)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

STYLE_PROPS = (
    "font-size",
    "font-weight",
    "line-height",
    "color",
    "background-color",
    "border",
    "border-radius",
    "padding",
    "gap",
)


def selector_for(node: dict[str, Any]) -> str:
    tag = node.get("tag", "div")
    cls = (node.get("class") or "").strip().split()
    if cls:
        return f"{tag}.{'.'.join(cls[:2])}"
    return tag


def find_ref_tree(mockups_dir: Path, set_key: str, num_str: str) -> Path | None:
    set_dir = mockups_dir / set_key
    if not set_dir.is_dir():
        return None
    matches = sorted(set_dir.glob(f"{num_str}-*.tree.json"))
    return matches[0] if matches else None


def box_bounds(node: dict[str, Any]) -> tuple[float, float, float, float]:
    box = node.get("box", {})
    x = float(box.get("x", 0))
    y = float(box.get("y", 0))
    w = float(box.get("w", 0))
    h = float(box.get("h", 0))
    return x, y, x + w, y + h


def compare_case(case_id: str, theme: str, built: list[dict[str, Any]], ref: list[dict[str, Any]]) -> list[str]:
    lines: list[str] = []

    ref_by_text: dict[str, list[tuple[int, dict[str, Any]]]] = {}
    for idx, node in enumerate(ref):
        txt = node.get("text", "")
        if txt:
            ref_by_text.setdefault(txt, []).append((idx, node))

    used_ref: set[int] = set()
    matched_pairs: list[tuple[dict[str, Any], dict[str, Any]]] = []

    for b_node in built:
        txt = b_node.get("text", "")
        if not txt:
            continue
        sel = selector_for(b_node)
        candidates = [(i, r) for i, r in ref_by_text.get(txt, []) if i not in used_ref]
        if not candidates:
            lines.append(f"{case_id} | {theme} | {sel} | TEXT_NOT_IN_REFERENCE | found={txt!r}")
            continue
        r_idx, r_node = candidates[0]
        used_ref.add(r_idx)
        matched_pairs.append((b_node, r_node))

    for b_node, r_node in matched_pairs:
        sel = selector_for(b_node)
        for prop in STYLE_PROPS:
            rv = r_node.get(prop)
            bv = b_node.get(prop)
            if rv != bv:
                lines.append(f"{case_id} | {theme} | {sel} ({prop}) | expected={rv!r} | found={bv!r}")

        r_box = r_node.get("box", {})
        b_box = b_node.get("box", {})
        for axis in ("w", "h"):
            rv = float(r_box.get(axis, 0))
            bv = float(b_box.get(axis, 0))
            if abs(rv - bv) > 2.0:
                lines.append(f"{case_id} | {theme} | {sel} (box.{axis}) | expected={rv:.1f} | found={bv:.1f}")

    if matched_pairs:
        bounds = [box_bounds(r_node) for _, r_node in matched_pairs]
        min_x = min(b[0] for b in bounds)
        min_y = min(b[1] for b in bounds)
        max_x2 = max(b[2] for b in bounds)
        max_y2 = max(b[3] for b in bounds)

        for r_idx, r_node in enumerate(ref):
            if r_idx in used_ref:
                continue
            r_txt = r_node.get("text", "")
            if not r_txt:
                continue
            rx1, ry1, rx2, ry2 = box_bounds(r_node)
            if rx1 >= min_x - 2.0 and ry1 >= min_y - 2.0 and rx2 <= max_x2 + 2.0 and ry2 <= max_y2 + 2.0:
                r_sel = selector_for(r_node)
                lines.append(f"{case_id} | {theme} | {r_sel} | REFERENCE_TEXT_MISSING | expected={r_txt!r} | found=<missing>")

    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare captured 1440x810 trees with mockup trees.")
    parser.add_argument("out_dir", help="Capture output directory")
    parser.add_argument("mockups_dir", help="Mockups root directory")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    mockups_dir = Path(args.mockups_dir)

    built_trees = sorted(out_dir.glob("*/*.1440x810.tree.json"))
    for built_path in built_trees:
        set_key = built_path.parent.name
        parts = built_path.name.split(".")
        if len(parts) < 4:
            continue
        num_str, theme = parts[0], parts[1]
        case_id = f"{set_key}/{num_str}"
        ref_path = find_ref_tree(mockups_dir, set_key, num_str)
        if ref_path is None:
            print(f"{case_id} | {theme} | NO_REFERENCE")
            continue

        built = json.loads(built_path.read_text(encoding="utf-8"))
        ref = json.loads(ref_path.read_text(encoding="utf-8"))
        diffs = compare_case(case_id, theme, built, ref)
        for line in diffs:
            print(line)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
