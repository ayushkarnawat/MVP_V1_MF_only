#!/usr/bin/env python3
"""Compare captured 1440x810 trees against mockup reference .tree.json files."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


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


def compare_case(case_id: str, built: list[dict[str, Any]], ref: list[dict[str, Any]]) -> list[str]:
    lines: list[str] = []

    ref_texts = [(i, n.get("text", ""), selector_for(n)) for i, n in enumerate(ref) if n.get("text")]
    built_texts = [(i, n.get("text", ""), selector_for(n)) for i, n in enumerate(built) if n.get("text")]

    built_by_text: dict[str, list[tuple[int, dict[str, Any]]]] = {}
    for idx, node in enumerate(built):
        txt = node.get("text", "")
        if txt:
            built_by_text.setdefault(txt, []).append((idx, node))

    ref_text_set = {t for _, t, _ in ref_texts}
    built_text_set = {t for _, t, _ in built_texts}

    # 1. Text missing or different (verbatim)
    for _, txt, sel in ref_texts:
        if txt not in built_text_set:
            lines.append(f"  TEXT_MISSING {sel}: {txt!r}")
    for _, txt, sel in built_texts:
        if txt not in ref_text_set:
            lines.append(f"  TEXT_EXTRA {sel}: {txt!r}")

    # 2. Element order (for shared text nodes)
    shared_ref_order = [t for _, t, _ in ref_texts if t in built_text_set]
    shared_built_order = [t for _, t, _ in built_texts if t in ref_text_set]
    if shared_ref_order != shared_built_order:
        for pos, (rt, bt) in enumerate(zip(shared_ref_order, shared_built_order)):
            if rt != bt:
                lines.append(f"  ORDER_DIFF index={pos}: expected={rt!r} found={bt!r}")
                break

    # 3. Typography, colour, and geometry (>2px) for matched text elements
    used_built: set[int] = set()
    for r_node in ref:
        txt = r_node.get("text", "")
        if not txt or txt not in built_by_text:
            continue
        candidates = [(i, b) for i, b in built_by_text[txt] if i not in used_built]
        if not candidates:
            continue
        b_idx, b_node = candidates[0]
        used_built.add(b_idx)
        sel = selector_for(b_node)

        for prop in ("font-size", "font-weight"):
            rv = r_node.get(prop)
            bv = b_node.get(prop)
            if rv != bv:
                lines.append(f"  TYPO_DIFF {sel} ({txt!r}) {prop}: expected={rv!r} found={bv!r}")

        for prop in ("color", "background-color"):
            rv = r_node.get(prop)
            bv = b_node.get(prop)
            if rv != bv:
                lines.append(f"  COLOR_DIFF {sel} ({txt!r}) {prop}: expected={rv!r} found={bv!r}")

        r_box = r_node.get("box", {})
        b_box = b_node.get("box", {})
        for axis in ("x", "y", "w", "h"):
            rv = float(r_box.get(axis, 0))
            bv = float(b_box.get(axis, 0))
            if abs(rv - bv) > 2.0:
                lines.append(
                    f"  BOX_DIFF {sel} ({txt!r}) {axis}: expected={rv:.1f} found={bv:.1f}"
                )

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
            print(f"{case_id} ({theme}): NO_REFERENCE")
            continue

        built = json.loads(built_path.read_text(encoding="utf-8"))
        ref = json.loads(ref_path.read_text(encoding="utf-8"))
        diffs = compare_case(case_id, built, ref)
        print(f"{case_id} ({theme}) vs {ref_path.name}:")
        if diffs:
            for line in diffs:
                print(line)
        else:
            print("  NO_DIFF")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
