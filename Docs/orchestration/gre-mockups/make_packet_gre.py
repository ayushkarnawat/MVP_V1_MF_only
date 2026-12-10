"""Assemble an Antigravity packet draft for Gold and Real Estate from the mockup reference.

Usage: python make_packet.py <card-key>     (card keys are in CARDS below)

The generated parts (strings, elements, notes, markup, boxes) come from the mockups through packet_ref.py and
the .tree.json files that render.py wrote; Claude fills the rest by hand in the CARDS entry. Output:
Docs/orchestration/2026-12-10-gre-<card-key>-packet.md. A packet is a DRAFT until the red tests exist,
the golden payload is merged and the owner has approved any composed screen (packet standard, OD-5).
"""

import json
import re
import sys
from pathlib import Path

import packet_ref_gre as packet_ref

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
SHELL_NOTE = (
    "The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not "
    "rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, "
    "Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context."
)


def state_file(set_id: str, state: int) -> Path:
    manifest = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
    for row in manifest:
        if row["set"] == set_id and row["state"] == state:
            return HERE / row["file"]
    raise SystemExit(f"no mockup {set_id} state {state}")


def wrap_markup(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    # GRE frames have no m-wrap (Explore only): start at the container that carries the asset hue id (class mkroot).
    found = re.search(r'<div class="m-wrap"[^>]*>', text) or re.search(r'<div id="[^"]*" class="mkroot">', text)
    start = found.start()
    end = text.rfind("</body>")
    return text[start:end].strip()


def boxes(path: Path, limit: int = 28) -> str:
    tree_path = path.with_suffix(".tree.json")
    if not tree_path.exists():
        return "(run render.py first)"
    tree = json.loads(tree_path.read_text(encoding="utf-8"))
    rows = [e for e in tree if e["class"] and e["box"]["w"] > 40 and e["box"]["h"] > 14]
    rows.sort(key=lambda e: -(e["box"]["w"] * e["box"]["h"]))
    out = ["| class | x | y | w | h | font | colour | background | radius |", "|---|---|---|---|---|---|---|---|---|"]
    for e in rows[:limit]:
        b = e["box"]
        out.append(
            f"| {e['class'][:40]} | {b['x']:.0f} | {b['y']:.0f} | {b['w']:.0f} | {b['h']:.0f} | "
            f"{e['font-size']} {e['font-weight']} | {e['color']} | {e['background-color']} | {e['border-radius']} |"
        )
    return "\n".join(out)


def build(card: dict) -> str:
    parts = [f"# Antigravity packet {card['id']}: {card['title']}", ""]
    parts += [
        f"**DRAFT** ({card['date']}). {card['draft_note']}",
        "",
        "## Header",
        f"- Worker: Antigravity. Open this folder: `{card.get('folder') or 'C:' + chr(92) + 'Users' + chr(92) + 'Dell' + chr(92) + 'ag-gre-' + card['lane']}`. Branch: `ag/{card['branch']}`. {card['new_or_reuse']}. Cut from `{card['cut_from']}`.",
        "",
        "## 1. Status and parent",
        card["parent"],
        "",
        "## 2. Reference and \"the mockup wins\"",
        "The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.",
        "",
        "| Set | State | File | Picture | Tree |",
        "|---|---|---|---|---|",
    ]
    files = []
    for set_id, state in card["states"]:
        f = state_file(set_id, state)
        files.append((set_id, state, f))
        rel = f.relative_to(OUT.parent.parent).as_posix()
        parts.append(f"| {set_id} | {state} | `{rel}` | `{rel[:-5]}.png` | `{rel[:-5]}.tree.json` |")
    parts += ["", "The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup."]
    parts += ["", f"Route: {card['route']}. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.", "", SHELL_NOTE, ""]
    parts += ["## 3. What the user sees, top to bottom (generated from the mockup)", "", card["regions"], ""]
    for set_id, state, f in files:
        out = packet_ref.render_state(set_id, state)
        parts += [f"### {set_id} state {state}", "", "```text", out.strip(), "```", ""]
    parts += ["## 4. Every string, verbatim", "", card["strings_note"], ""]
    parts += ["## 5. DOM, test ids, buttons, roles", "", card["dom"], ""]
    parts += ["## 6. States table", "", card["states_table"], ""]
    parts += ["## 7. Tokens", "", "Map every value through `Docs/orchestration/gre-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked \"named difference\" is listed in your report and never turned into a literal.", ""]
    parts += ["## 8. Layout (measured from the rendered tree, 1440 px)", "", card["layout_note"], ""]
    for set_id, state, f in files:
        parts += [f"### {set_id} state {state}: the largest boxes", "", boxes(f), ""]
    parts += ["## 9. Accessibility and keyboard", "", card["a11y"], ""]
    parts += ["## 10. Red tests and fixtures", "", card["tests"], ""]
    parts += ["## 11. Allowed and forbidden files", "", card["files"], ""]
    parts += ["## 12. Commands", "", card["commands"], ""]
    parts += ["## 13. Report block", "", "```", f"ANTIGRAVITY REPORT: {card['id']}", "files changed:", "tests shown failing, then passing (paths and names):", "strings flagged NEW:", "tokens escalated (value, where):", "differences from the reference I could not remove (selector, expected, found):", "```", ""]
    parts += ["## 14. Paste-ready prompt", "", "```", card["prompt"], "```", ""]
    parts += ["## Appendix A. Reference markup (verbatim, light)", ""]
    for set_id, state, f in files:
        parts += [f"### {set_id} state {state}", "", "```html", wrap_markup(f), "```", ""]
    return "\n".join(parts)


CARDS = {}
for _f in sorted(HERE.glob("packet_cards_gre*.json")):  # packet_cards.json (X1) plus packet_cards_x2*.json, x3, x4
    CARDS.update(json.loads(_f.read_text(encoding="utf-8")))

if __name__ == "__main__":
    key = sys.argv[1]
    text = build(CARDS[key])
    target = OUT / (CARDS[key].get("out") or f"2026-12-10-gre-{key}-packet.md")
    target.write_text(text, encoding="utf-8", newline="\n")
    print(target, len(text))
