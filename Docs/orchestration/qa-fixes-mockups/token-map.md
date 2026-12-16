# Gold and property mockup tokens

Source: the plan page style blocks, copied without substitutions to _plan.css.
Use frontend/src/styles/palette-tokens.css and tokens.css for implementation.
The reference drawings keep the plan's values; the live app uses existing tokens.

| Plan variable | Live token | Fidelity note |
|---|---|---|
| --bg | --ui-page | Exact light/dark page colours |
| --surface | --ui-elevated | Mock dark surface #1A1A1A is live --ui-card, not --ui-elevated |
| --card | --ui-card | Mock dark card #212121 is live --ui-elevated |
| --line | --ui-divider / --ui-border | Exact light/dark colours |
| --text | --ui-text | Exact light/dark colours |
| --body | --ui-text-muted | Plan light #4B4B4B has no exact live token; mock dark #A3A3A3 matches |
| --muted | --ui-text-muted | Exact light/dark colours |
| --faint | --ui-text-muted | No exact token for #9B9B9B / #737373; record a named difference |
| --accent | --pos | Use --ui-focus for focus rings |
| --accent-ink / --accent-soft | --pos-text / --pos-bg | Exact semantic colours |
| --warn / --warn-soft | --warn-text / --warn-bg | Plan --warn is text, not live solid --warn |
| --bad / --bad-soft | --neg-text / --neg-bg | Exact semantic colours |
| --info / --info-soft | --c3 / existing info treatment | Plan is blue; live --info is indigo, with no exact blue tint token |
| --gold / --gold-soft | --c6 / --warn-bg | Gold series and tint |
| --brick / --brick-soft | --c4 / --info-bg | Indigo series; tints differ slightly, record the difference |
| --hue / --hue-soft / --hue-line | Asset series / existing semantic tint and border | Gold G, indigo R, green S; no exact light hue-border tokens |
| --code | Existing code surface | No exact live palette token |
| --shadow | --shadow-md | Plan shadows differ; record a named difference |
| --font-head | --font-display | DM Sans |
| --font-body / --font-mono | --font-body | Manrope; plan mono is not a monospace font |
| --font-code | Existing monospace stack | Code only |

Spacing uses existing --space-* tokens where equal (4, 8, 12, 16, 24, 32,
48, 64px); the plan also uses other measurements. Radius tokens are 8, 12,
20px; the drawings also use 10, 11, 14, 22px and pills. These are named
fidelity differences, not permission to add global tokens or alter the drawing.

Set both data-theme and data-app on the document root for each theme: the
plan's page uses the former and its mock frames use the latter. Keep each
frame's original container ID so the G/R/S asset hues inherit correctly.
V and W wrappers use mkroot, as on the plan page.

External requests are blocked during extraction and rendering. Web fonts
therefore use the same system fallback on both captures; compare on the same
machine with the same installed fonts. PNGs and both theme trees are ignored.

Manifest filenames use the caption (falling back to the label), lowercase ASCII
letters/digits with hyphen separators, limited to 80 characters. States sort by
ID prefix, numeric part, suffix, then state number. No timestamps are written.

Source reconciliation: the page has 57 frames including G1b, rather than the
plan task's 56. All frames are retained. Only G15, S6 and S7 are out of program.
Narrow follows each rendered .mock.narrow marker, including V3=false and
W6=false; the handoff's parenthetical frame list is not an override of source.

Commands for Claude (backend venv, from the repository root):

~~~text
python Docs/orchestration/gre-mockups/extract_gre.py
python -m unittest discover -s Docs/orchestration/gre-mockups -p test_extract_gre.py
python Docs/orchestration/gre-mockups/render_gre.py all
python Docs/orchestration/gre-mockups/packet_ref_gre.py G1
python Docs/orchestration/gre-mockups/compare_gre.py <capture-output> --summary
~~~

The comparator defaults to this folder's references; its optional second
positional argument selects another reference root. Dark captures resolve only
.dark.tree.json, and light captures only .tree.json. Capture inputs retain the
fidelity harness convention <set>/<NN>.<theme>.1440x810.tree.json.

## Added for the QA fixes artifact (16 Dec)
The artifact draws its mockups in a calm fixed palette. Map each to the live token that plays the same role on existing screens (check the Gold and Real Estate rows above for the exact token names):
- accent `#166534` / `#16a34a` -> the same primary/positive accent token the Gold and Real Estate screens use for primary buttons and positive figures
- text `#111827` / muted `#6b7280` -> primary text / secondary text tokens
- borders `#e8eaed` -> the standard card border token; surfaces `#f9fafb`, `#f3f4f6` -> the subtle surface tokens
- warning/neutral callouts (grey) -> the neutral surface token, never an amber or red fill
If a role has no token, stop and report; do not hard-code a colour.
