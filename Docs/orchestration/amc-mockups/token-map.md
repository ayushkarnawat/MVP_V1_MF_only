# AMC mockups: colours to live tokens

`tokens.json` is the working copy; `extract_amc.py` applies it and `test_extract_amc.py` fails on a colour that is not in it.
The pictures in this folder are already drawn with these tokens, in both themes.

**Same colour in the artifact and in the app (light):** page, card, elevated, divider, text, muted text, green, green text,
green tint, amber text `#B45309`, amber tint, red text `#C1272D`, red tint, indigo tints, `#DFDFDF` borders.

**Small differences, on purpose.** The artifact used a one-off shade; the build uses the app's token.

| Drawn | Token | Shown as | Where |
|---|---|---|---|
| `#B42318` | `--neg-text` | `#C1272D` | "failed", crosses |
| `#92400E` | `--warn-text` | `#B45309` | "missing", "needs a look" |
| `#F3F3F3` | `--ui-divider` | `#ECECEC` | lines between rows |
| `#FDF1DE`, `#F3D9A8` | `--warn-bg`, `--warn-border` | `#FEF3E2`, `#FCE0B0` | amber note box |
| `#BDBDBD` | `--ui-border-hover` | `#B8B8B8` | drop area's dashed border |
| `#9A9A9A` | `--ui-text-muted` | `#717171` | grey clock icons |
| `#4B4B4B` | `--color-text-secondary` | `#5C5C5C` | subtitles on the page |
| `#F6FDF8`, `#F3FBF6`, `#DCEFE2` | `--pos` at 4, 6 and 18% over `--ui-elevated` | within 1 to 3 steps | "Now" card, hint box and its border |

Dark pictures use the live dark values; the artifact never drew the panel in dark.
Shadows and the dialog shade (`rgba(0,0,0,…)`, `rgba(17,17,17,.45)`) have no token and stay as drawn.
