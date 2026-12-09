# Mockup variables to live tokens (master plan Task M0 step 3)

The mockups in `2026-11-26-mf-new-features-plan.html` draw with the `.app` variables below. A worker uses the **live token** in the right column, never the hex. Live tokens switch in dark mode by themselves (`frontend/src/styles/palette-tokens.css`, shell tokens in the shell CSS), so the `.dark.html` reference must match through the same names. Read on 1 Dec 2026 from the spec page and `palette-tokens.css`.

| Mockup var | Light hex | Live token | Note |
|---|---|---|---|
| `--p` | #FCFCFC | `--ui-page` (shell: `--shell-page`) | page background |
| `--cd` | #F5F5F5 | `--ui-card` (shell: `--shell-card`) | card |
| `--el` | #FFFFFF | `--ui-elevated` | raised surface, popovers, inputs |
| `--dv` | #ECECEC | `--ui-divider` (shell: `--shell-divider`) | borders and rules |
| `--tx` | #111111 | `--ui-text` (shell: `--shell-text`) | main text |
| `--tb` | #4B4B4B | `--shell-text-body` | body text |
| `--tm` | #717171 | `--ui-text-muted` (shell: `--shell-text-secondary`) | muted text |
| `--bi` | #DFDFDF | `--shell-border-input` | input borders |
| `--dis` | #C4C4C4 | `--shell-text-disabled` (`--ui-disabled-text`) | disabled text |
| `--ac` | #22C55E | `--shell-accent` (also `--pos`, `--ui-focus`) | accent, unread dot, focus |
| `--pos` | #15803D | `--pos-text` | **mockup `--pos` is the text green, not live `--pos`** |
| `--posbg` | #EAFBF0 | `--pos-bg` | |
| `--wt` | #B45309 | `--warn-text` | |
| `--wbg` | #FEF3E2 | `--warn-bg` | |
| `--nt` | #C1272D | `--neg-text` | |
| `--nbg` | #FDECEC | `--neg-bg` | |
| `--it` | #3730A3 | `--info-text` | |
| `--ibg` | #EEEDFC | `--info-bg` | |
| `--ibd` | #D2CFF6 | `--info-border` | |
| `--hov` | #ECECEC | `--ui-row-hover` | |
| `--c1` to `--c7` | chart colours | `--c1` to `--c7` | same names live (guards allow `--c[1-7]` and `--info-*`, 1 Dec) |
| shadows | rgba in mockup | `--shadow-sm`, `--shadow-md` | never raw rgba |

## No live token (escalated to the owner; a worker never hard-codes these)

| Mockup var | Light hex | Proposed handling |
|---|---|---|
| `--ln` | #F3F3F3 | a lighter row rule; proposed: use `--ui-divider` (one step darker) |
| `--sk` | #EFEFEF | skeleton fill; proposed: use the existing skeleton component's colour |
| `--wbd` | #FCE0B0 | **Owner, 1 Dec: no new token; use `--warn`** (warning cards read a shade stronger than the mockup; accepted difference at M3) |

## Type, size and shape

- Font: Manrope (fallback Inter, system-ui), base 14px, line-height 1.45; the app's existing type scale classes apply. Figures use tabular numbers as the app does.
- Common radii in the mockups: 4, 6, 8, 10, 12, 14, 16 px and 99px (pills). Use the app's radius utilities where one equals the value; otherwise the packet names the exact value.
- Canvas width 1440px; the fidelity gate also checks 1280 and 1536 (master Task M3).
