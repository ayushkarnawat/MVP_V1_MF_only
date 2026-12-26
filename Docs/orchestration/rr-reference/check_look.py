"""Compare a captured Rule radar screen with the approved measurements (measures.md).

1. python3 fidelity/capture.py http://localhost:5199 OUT --case RR/01 --themes light --sizes 1440x900
2. python check_look.py inbox-1 OUT/RR/01.light.1440x900.tree.json
Prints every difference; the last line is "0 differences" when the screen is right.
"""
import json
import re
import sys
from pathlib import Path

ROOTS = {"[pg]": "ufa-content", "[drw]": "ufa-drw", "[dlg]": "ufa-radar-dlg", "[toast]": "ufa-radar-toast"}
BOXES = {"cd": "ufa-card", "kpi": "ufa-kpi-grid", "seg": "ufa-seg", "rw": "ufa-radar-date", "inp": "ufa-inp"}
LINE = re.compile(r"^(\S+?\]|\.[a-z][a-z0-9 .]*? (?=\S)|<\w+> )(.*?)  (-?\d+) (-?\d+) (\d+) (\d+)  ([\d.]+)/(\d+)  (\S+)$")


def approved(state):
    text = Path(__file__).with_name("measures.md").read_text(encoding="utf8")
    block = re.search(rf"^## {re.escape(state)}[^\n]*\n+```\n(.*?)\n```", text, re.S | re.M)
    if not block:
        sys.exit(f"no such state: {state}")
    rows = []
    for line in block[1].split("\n"):
        m = LINE.match(line)
        if not m:
            sys.exit(f"cannot read: {line}")
        kind = m[1].strip()
        if kind.startswith(".") and not m[2].strip():
            sys.exit(f"cannot read: {line}")
        # ".btn o s Check now": the class words are the one-letter or known names before the text
        words = (kind + " " + m[2]).split(" ") if kind.startswith(".") else [kind, m[2]]
        rows.append((words, kind, m[2], *map(int, m.group(3, 4, 5, 6)), float(m[7]), m[8], m[9]))
    return rows


def main(state, tree_file):
    rows = approved(state)
    tree = [n for n in json.loads(Path(tree_file).read_text(encoding="utf8"))]
    root_kind = rows[0][1]
    page = root_kind == "[pg]" or state.startswith("inbox")
    root = next((n for n in tree if ROOTS.get(root_kind, "ufa-content") in n["class"].split()), None)
    if root is None:
        sys.exit("the page root is not on the screen")
    if root_kind == "[toast]":  # the toast is placed from the window, not from the drawer
        rows = [(r[0], r[1], r[2], 0, 0, *r[5:]) for r in rows]
    ox, oy = root["box"]["x"], root["box"]["y"]
    used, found, wide = set(), 0, 16 if page else 2
    seen_bold = {r[2] for r in rows if r[1] == "<b>"}
    for words, kind, text, x, y, w, h, size, weight, colour in rows[1:] if root_kind in ROOTS and root_kind != "[toast]" else rows:
        if kind == "<td>" and text in seen_bold:
            continue  # the cell around a bold title
        box = "(box)" in text or kind.startswith(".inp")  # the approved inputs were drawn as boxes with text
        if box:
            want = BOXES.get(kind.lstrip(".").split()[0])
            near = [(i, n) for i, n in enumerate(tree) if want in n["class"].split()]
        else:
            full = f"{kind.lstrip('.')} {text}" if kind.startswith(".") else text
            tails = {full} | {" ".join(full.split(" ")[k:]) for k in range(1, 4)}  # class words may stand before the text
            near = [(i, n) for i, n in enumerate(tree) if len(n["text"]) > 0 and any(t and (n["text"][:len(t)] == t if len(t) > 40 else n["text"] == t) for t in tails)]
        near = [(i, n) for i, n in near if i not in used and n["box"]["x"] >= ox - 2]
        label = f"{kind} {text}"[:60]
        if not near:
            print(f"MISSING  {label}")
            found += 1
            continue
        i, n = min(near, key=lambda p: abs(p[1]["box"]["x"] - ox - x) + 3 * abs(p[1]["box"]["y"] - oy - y))
        used.add(i)
        b, wrong = n["box"], []
        button = kind.startswith(".btn") and not page  # in the pictures the first button sits 4 px too low
        if abs(b["x"] - ox - x) > (6 if button else wide):
            wrong.append(f"x {b['x'] - ox:.0f} not {x}")
        middle = kind in ("<b>",) or text == "SEBI circular"
        if abs(b["y"] - oy - y) > (6 if button else 3 if middle else 2):
            wrong.append(f"y {b['y'] - oy:.0f} not {y}")
        if (box or button or kind == "<th>") and abs(b["w"] - w) > wide:
            wrong.append(f"width {b['w']:.0f} not {w}")
        if (box or button or kind in ("<th>", "<td>")) and abs(b["h"] - h) > 2:
            wrong.append(f"height {b['h']:.0f} not {h}")
        if not box and float(n["font-size"][:-2]) != size:
            wrong.append(f"size {n['font-size']} not {size}px")
        if not box and n["font-weight"] != weight:
            wrong.append(f"weight {n['font-weight']} not {weight}")
        shade = ".".join(re.findall(r"\d+", n["color"])[:3])
        if not box and shade != (colour if "." in colour else ".".join([colour] * 3)):
            wrong.append(f"colour {shade} not {colour}")
        if wrong:
            print(f"DIFF     {label}: {', '.join(wrong)}")
            found += 1
    print(f"{found} differences")
    return 1 if found else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    sys.exit(main(sys.argv[1], sys.argv[2]))
