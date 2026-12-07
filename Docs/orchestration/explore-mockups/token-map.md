# Explore mockups: token map (Task M2, step 4; Claude, 7 Dec 2026)

For every Antigravity packet and the fidelity gate. A mockup value is always built as the **live token** in the right-hand column, never as a literal colour, size or radius. Source of the live tokens: `frontend/src/styles/palette-tokens.css` (colours, light and dark), `tokens.css` (type, space, radius, shadow). Mockup values: `_plan.css` (the `--a-*` set on `.m-app`).

## Colour: the mockup variable to the live token

| Mockup (light / dark) | Live token | Used for |
|---|---|---|
| `--a-page` #FCFCFC / #111111 | `--ui-page` | page background |
| `--a-card` #F5F5F5 / #1A1A1A | `--ui-card` | cards, input fill |
| `--a-elev` #FFFFFF / #212121 | `--ui-elevated` | raised surfaces, pop-ups |
| `--a-div` #ECECEC / #2E2E2E | `--ui-divider` (borders: `--ui-border`) | dividers, borders |
| `--a-in` #DFDFDF / #2E2E2E | `--ui-disabled-border` | input borders, disabled outline |
| `--a-ink` #111111 / #FCFCFC | `--ui-text` | headings, primary text |
| `--a-body` #4B4B4B / #A3A3A3 | `--ui-text-muted` (secondary text) | body text |
| `--a-mut` #717171 / #A3A3A3 | `--ui-text-muted` (`--nt`) | captions, helper text |
| `--a-ico` #9B9B9B / #737373 | `--ui-disabled-text` is lighter; **no exact token**: use `--ui-text-muted` at 0.8 opacity and list it as a named difference | icons |
| `--a-pos` #22C55E | `--pos` | positive solid |
| `--a-postext` #15803D / #34D399 | `--pos-text` | positive text |
| `--a-posbg` #EAFBF0 | `--pos-bg` | positive tint |
| `--a-neg` #E5484D / #F87171 | `--neg` | negative solid |
| `--a-negtext` #C1272D / #F87171 | `--neg-text` | negative text |
| `--a-negbg` #FDECEC | `--neg-bg` | negative tint |
| `--a-warn` #D97706 / #FBBF24 | `--warn` | caution solid |
| `--a-warntext` #B45309 / #FBBF24 | `--warn-text` | caution text |
| `--a-warnbg` #FEF3E2 | `--warn-bg` | caution tint |
| `--a-hover` #ECECEC / #212121 | `--ui-row-hover` | row hover |
| `--a-c3` #2563EB / #60A5FA | `--c3` | chart series 3 |
| `--a-c4` #6366F1 / #818CF8 | `--c4` | chart series 4, info accent |
| `--a-shadow`, `--a-scrim` | `--shadow-md` for shadow; scrim `rgba(17,17,17,.28)` light / `rgba(0,0,0,.5)` dark has **no token**: reuse the shell's existing modal scrim class | pop-up shadow and overlay |
| `--accent` / #22C55E brand green | `--ui-focus` for focus rings, `--pos` for solid green fills | brand accents |

Hard-coded colours in the drawings that are not variables (`#0f1511`, `#16A34A`, `#4cc582`, `#3BD97C`, `#6366F1` and similar): they come from the plan page's own chrome and its dark preview, not the app. A packet never copies them; where one appears inside `.m-app`, the packet names the token above it stands for. Series colours beyond `--c3`/`--c4` use `--c1`..`--c8` in order.

## Type

Fonts: DM Sans for headings and numbers (`--font-display`), Manrope for body (`--font-body`). The drawings are at a smaller scale than the live app: **live size = drawing size x about 1.3**. Measured from the two scales: body 11.5 to 15 px, caption 10 to 13 px, data-large 15.4 to 20 px, display 24.6 to 32 px.

| Drawing size | Live token |
|---|---|
| 8.5 to 10.5 px | `--type-caption-size` (13 px, weight 400) |
| 11 to 12.5 px | `--type-body-size` (15 px) |
| 13 to 14.5 px, weight 600 or 700 | `--type-body-medium-size` (15 px, weight 500) or `--type-data-size` for numbers |
| 15 to 19 px | `--type-h2-size` (18 px) or `--type-data-large-size` (20 px, weight 600) |
| 24 to 27 px | `--type-h1-size` (24 px) or `--type-display-size` (32 px) |

Weights in the drawings: 700 for headings and key numbers, 600 for sub-headings and chips, 500 for labels. Use the matching `--type-*-weight` of the token chosen above; where a drawing's weight differs from the token's, the packet states the weight as a named difference.

**To confirm in M2 step 3** (not assumed): the 1.3 factor against three real `.tree.json` files. If the factor is not close to 1.3 the fidelity gate compares proportions (the ratio of a heading to the body, the gaps to the font size), and this table is corrected.

## Radius, space, shadow

| Drawing | Live token |
|---|---|
| 4 to 6 px | `--radius-sm` is 8 px; use `--radius-sm` for chips and inputs, listed as the nearest |
| 8 to 10 px | `--radius-sm` (8 px) |
| 12 to 14 px | `--radius-md` (12 px), cards |
| 16 to 22 px | `--radius-lg` (20 px), large cards and pop-ups |
| 99 px, 50% | pill and circle: literal `999px` / `50%`, the same in the app's existing chips |
| padding and gaps (4, 8, 12, 16 ... as drawn) | `--space-1` (4), `--space-2` (8), `--space-3` (12), `--space-4` (16), `--space-6` (24), `--space-8` (32); drawing values are scaled by 1.3, so a 6 px gap is `--space-2` and a 10 px gap is `--space-3` |
| `--a-shadow` | `--shadow-md` for pop-ups; none for cards |

## Rules for packets and for the gate

1. No literal colour, font size, radius or spacing in any built file: tokens only (a lint check on the diff).
2. Dark is correct when every colour used is a token above that has a dark value in `palette-tokens.css` (they all do except the two noted rows); it is also checked by eye against the live app's dark theme.
3. A row marked "no exact token" or "named difference" is listed in the packet's section 5 so the owner accepts it once; it never turns into a silent literal.
4. The shell (sidebar, top bar) is the existing one; the mockups' shell drawing is not rebuilt.
