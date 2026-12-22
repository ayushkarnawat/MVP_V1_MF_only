"""Build one Antigravity packet from its delta file and the rendered mockups.

Usage: python make_packet_amc.py U1        (run ../amc-mockups/extract_amc.py first)

The delta (<packet>.delta.md) starts with a JSON header: title, states, folder, branch, base, tests, and optionally
panel_part (true: only the right-side panel of an Admin state). The rest of the delta goes into the packet unchanged.
The script stops when a visible string is missing from the element table or a colour has no token.
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MOCKUPS = HERE.parent / "amc-mockups"
sys.path.insert(0, str(HERE.parent / "gre-mockups"))
import packet_ref_gre as reference  # noqa: E402

reference.ROOT = MOCKUPS
TOKENS = json.loads((MOCKUPS / "tokens.json").read_text(encoding="utf-8"))
HOUSE_RULES = """## House rules, checked by the Admin's own guard tests

- Every `<button` tag carries `data-clickable=""` and `data-effect="<verb-noun>"` (for example `open-house`), written **before** `onClick`: the guard reads only up to the first `>`, and an arrow function contains one.
- Colours only as `var(--ui-*)`, `var(--shell-*)`, `var(--pos*)`, `var(--neg*)`, `var(--warn*)`, `var(--info-*)`, or a `color-mix` of these. No hex, `rgb()`, `rgba()` or `hsl()` anywhere, comments included. Shadows are `var(--shadow-sm)` and `var(--shadow-md)`.
- No `any`, `console`, `Intl.`, `parseFloat` or `toFixed`. For dates use `toLocaleDateString` and `toLocaleTimeString` with `timeZone: "Asia/Kolkata"`; a plain date such as `2026-12-31` is read and shown in UTC.
- Class names start with `amc-`. Never `ad-`, `ads-` or `ad_`: ad blockers hide them.
- Nothing is imported from another feature's folder. Sample data is imported by tests only.
- A table's own `td` colour beats a single class: write a muted cell as `.amc-x-table td.amc-muted`, and check every grey text in the element table this way.
- `index.css` hides the border of every focused input inside a `div`. An input of yours sets its focus border and shadow with `!important`.
- The panel's parts already exist in `panel/`: `PanelShell`, `PanelButton`, `ResultLine`, `panel.css` (`amc-sec`, `amc-hint`, `amc-mu2`, `amc-er`, `amc-next-actions`, the tone classes). Reuse them; never copy or edit them.

**Your report goes into ONE fenced code block** (three backticks), so that it can be copied with one click. Nothing before or after the block.

**How to work:** use the file tools only. Run no shell command and no git command; this machine blocks them and a blocked command stops the task. Claude runs the tests, types, lint and the comparison with the pictures. Read the test file first: it is the contract, and if it disagrees with this packet, follow the test and say so in the report. Do not stop for a small doubt: build everything else and list the doubt."""
SHELL = ("sb", "chrome")  # the live sidebar; the drawn browser bar


def _parse(state: str) -> reference.Element:
    parser = reference.MockupParser()
    parser.feed((MOCKUPS / f"{state}.html").read_text(encoding="utf-8"))
    return next(node for node in parser.root.walk() if "mock" in node.classes)


def _strings(node: reference.Element) -> list[str]:
    out = []
    for child in node.children:
        if isinstance(child, str):
            out += [reference.collapse(child)] if reference.collapse(child) else []
        elif not child.hidden and not set(child.classes) & set(SHELL):
            out += _strings(child)
    return out


def _panel(node: reference.Element) -> reference.Element:
    return next(child for child in node.walk() if "spn" in child.classes)


def _inside(box: dict, outer: dict) -> bool:
    return (box["x"] >= outer["x"] - 1 and box["y"] >= outer["y"] - 1
            and box["x"] + box["w"] <= outer["x"] + outer["w"] + 1 and box["y"] + box["h"] <= outer["y"] + outer["h"] + 1)


def _tree(state: str, panel_part: bool, theme: str = "") -> list[dict]:
    tree = json.loads((MOCKUPS / f"{state}{theme}.tree.json").read_text(encoding="utf-8"))
    tree = [e for e in tree if e["tag"] not in ("html", "body") and e["class"] != "mock"]
    side = next((e["box"] for e in tree if "sb" in e["class"].split()), None)
    if panel_part:
        frame = next(e["box"] for e in tree if e["class"] == "spn")
        tree = [e for e in tree if _inside(e["box"], frame)]
    elif side:
        tree = [e for e in tree if not _inside(e["box"], side)]
    return tree


def token_names() -> dict[str, dict[str, str]]:
    """Computed colour -> live token, per theme, read from the live palette."""
    css = (HERE.parents[2] / "frontend/src/styles/palette-tokens.css").read_text(encoding="utf-8")
    light = css[css.index(":root {"):css.index("@media (prefers-color-scheme: dark)")]
    dark = css[css.index('[data-theme="dark"] {'):]
    used = list(dict.fromkeys([*TOKENS["vars"].values(), *TOKENS["hex"].values(), *TOKENS["white"].values()]))
    result = {}
    for theme, text in (("", light), (".dark", dark)):
        values = dict(re.findall(r"(--[\w-]+):\s*([^;]+);", text))
        values["--shell-text-body"] = "#A3A3A3" if theme else "#4B4B4B"
        result[theme] = {}
        for token in used:
            value = values.get(token)
            if value is None:
                raise SystemExit(f"token {token} is not in the live palette")
            result[theme].setdefault(_rgb(value), token)
    return result


def dark_values() -> dict[str, str]:
    css = (HERE.parents[2] / "frontend/src/styles/palette-tokens.css").read_text(encoding="utf-8")
    values = dict(re.findall(r"(--[\w-]+):\s*(#\w{6}|rgba\([^)]*\));", css[css.index('[data-theme="dark"] {'):]))
    return {token: _rgb(value) for token, value in {**values, "--shell-text-body": "#A3A3A3"}.items()}


def _rgb(value: str) -> str:
    value = value.strip()
    if value.startswith("#"):
        return "rgb({}, {}, {})".format(*(int(value[i:i + 2], 16) for i in (1, 3, 5)))
    numbers = [float(n) for n in re.findall(r"[\d.]+", value)]
    return "rgba({:g}, {:g}, {:g}, {:g})".format(*numbers)


def table(state: str, panel_part: bool, tokens: dict[str, str]) -> tuple[str, str]:
    """The element table and the text it holds. Positions are from the left and top of the picture (or of the panel)."""
    tree = _tree(state, panel_part)
    x0 = next(e["box"]["x"] for e in tree if e["class"] == "spn") if panel_part else 0
    unknown = set()

    def colour(value: str) -> str:
        if value in ("rgba(0, 0, 0, 0)", "transparent"):
            return "–"
        if value.startswith("color(srgb") or value == "rgba(17, 17, 17, 0.45)":  # a mix or the dialog shade: see the rules
            return "see rules"
        if value not in tokens:
            unknown.add(value)
        return tokens.get(value, value)

    rows = ["| element | text | x | y | w | h | font | line | colour | background | border | radius | padding | gap |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for e in tree:
        box, name = e["box"], ".".join([e["tag"], *e["class"].split()])
        if e["tag"] in ("path", "circle", "line", "polyline", "rect"):
            continue
        text = reference.collapse(e["text"]).replace("|", "\\|")
        width, style, paint = re.match(r"([\d.]+px) (\w+) (.*)", e["border"]).groups() if re.match(r"[\d.]+px \w+ ", e["border"]) else ("0px", "", "")
        border = "–" if width == "0px" else f"{width} {style} {colour(paint)}"
        rows.append(f"| {name} | {text} | {box['x'] - x0:.0f} | {box['y']:.0f} | {box['w']:.0f} | {box['h']:.0f} | "
                    f"{e['font-size']}/{e['font-weight']} | {e['line-height']} | {"--ui-on-green" if e["color"] == "rgb(255, 255, 255)" else colour(e["color"])} | {colour(e['background-color'])} | "
                    f"{border} | {e['border-radius']} | {e['padding']} | {e['gap']} |")
    if unknown:
        raise SystemExit(f"{state}: colours without a token: {sorted(unknown)}")
    return "\n".join(rows), " ".join(reference.collapse(e["text"]) for e in tree)


def rules(states: list[str]) -> str:
    """The drawing's own style rules for the classes these states use."""
    used = {name for state in states for node in _parse(state).walk() for name in node.classes}
    keep = []
    for line in (MOCKUPS / "amc.css").read_text(encoding="utf-8").splitlines():
        for rule in re.findall(r"[^{}]+\{[^{}]*\}", line):
            selector = rule.split("{")[0]
            if re.match(r"\s*\.(app|spn|pb|mu2)\b", selector) and set(re.findall(r"\.([\w-]+)", selector)) <= used:
                keep.append(rule.strip())
    css = "\n".join(keep)
    # The Admin's guard test refuses raw colours: use its own shadows and dialog shade (small, accepted differences).
    css = css.replace("background:rgba(17,17,17,.45)", "background:color-mix(in srgb, var(--ui-tooltip-bg) 55%, transparent)")
    css = re.sub(r"box-shadow:0 1px 2px rgba\([^)]*\)", "box-shadow:var(--shadow-sm)", css)
    css = re.sub(r"box-shadow:0 \d+px \d+px rgba\([^)]*\)", "box-shadow:var(--shadow-md)", css)
    if "rgba(" in css:
        raise SystemExit("a raw colour is left in the style rules: " + re.search(r"[^{}]*\{[^}]*rgba[^}]*\}", css)[0])
    return css


def markup(state: str, panel_part: bool) -> str:
    html = (MOCKUPS / f"{state}.html").read_text(encoding="utf-8")
    body = re.search(r'<div class="mock">(.*)</div></body>', html, re.S)[1]
    if panel_part:
        return body[body.index('<div class="spn">'):]
    return re.sub(r'<aside class="sb.*?</aside>', "<!-- live sidebar -->", body, flags=re.S)


def build(packet: str) -> str:
    source = (HERE / f"{packet}.delta.md").read_text(encoding="utf-8")
    head, delta = re.match(r"```json\n(.*?)\n```\n(.*)", source, re.S).groups()
    card = json.loads(head)
    part = card.get("panel_part", False)
    names = token_names()
    out = [f"# Packet {packet}: {card['title']}", "",
           f"**Worker:** Antigravity (front end only). **Folder:** `{card['folder']}`. **Branch:** `{card['branch']}`. **Base:** `{card['base']}`.",
           "", "**The mockup wins.** Position, size, spacing, weight, wording, order and icons are copied from it. If a sentence here and the "
           "mockup disagree, follow the mockup and say so in the report. Names, numbers and dates in it are samples: the copy table says which data fills them.", "",
           "Open these pictures first (light, then dark):", ""]
    for state in card["states"]:
        out.append(f"- `Docs/orchestration/amc-mockups/{state}.png` and `{state}.dark.png`"
                   + (" (only the panel at the right is yours)" if part and state.startswith("adm") else ""))
    out += ["", delta.strip(), "", HOUSE_RULES, "", "## Colours", "", "Only live tokens, never a hex value. The drawing's rules below already use them.", "",
            "| Token | Light | Dark |", "|---|---|---|"]
    dark = dark_values()
    out += [f"| `{token}` | {value} | {dark[token]} |" for value, token in names[""].items()]
    out += ["", "## The drawing's style rules, in live tokens", "", "```css", rules(card["states"]), "```", ""]
    for state in card["states"]:
        only_panel = part and state.startswith("adm")
        drawn = _parse(state)
        rows, shown = table(state, only_panel, names[""])
        missing = [text for text in _strings(_panel(drawn) if only_panel else drawn) if text not in shown]
        if missing:
            raise SystemExit(f"{state}: strings not in the element table: {missing}")
        out += [f"## Mockup {state}: every element, measured", "",
                "Pixels from the left and top of the " + ("panel" if only_panel or state.startswith("a2c") and state != "a2c-1" else "page")
                + ". Font is size/weight.", "", rows, "", f"## Mockup {state}: markup, word for word", "", "```html", markup(state, only_panel), "```", ""]
    return "\n".join(out)


if __name__ == "__main__":
    key = sys.argv[1]
    text = build(key)
    target = HERE / f"{key}-packet.md"
    target.write_text(text, encoding="utf-8", newline="\n")
    print(target.name, len(text), "characters")
