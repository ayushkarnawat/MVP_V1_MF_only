# Antigravity packet X1-21: Shared states: stale prices, too-new fund, section unavailable, limited data

**DRAFT** (7 Dec 2026). Not ready to send. It needs (1) the Codex foundation merged (X1-13 parts a and b), (2) the red tests of H1-RT3, which also **add the missing strings to `exploreCopy.ts`** (you cannot), and (3) the owner's yes on the open point in section 6.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x1-states`. Branch: `ag/x1-states`. New folder and project. Cut from `batch/explore-candidate after X1 is merged (until then `batch/x1`)`.

## 1. Status and parent
Plan card X1-21 (`Docs/superpowers/plans/2026-12-07-explore-x1-search-fund-page-plan.md`), test id prefix `ex-state-`. Uses the existing `SectionState` and the foundation `EmptyState`; adds only what is missing. S8 a (empty filter result) belongs to X3 and is not built here.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S8 | 2 | `Docs/orchestration/explore-mockups/S8/02-b-prices-are-stale.html` | `Docs/orchestration/explore-mockups/S8/02-b-prices-are-stale.png` | `Docs/orchestration/explore-mockups/S8/02-b-prices-are-stale.tree.json` |
| S8 | 3 | `Docs/orchestration/explore-mockups/S8/03-c-no-portfolio-yet.html` | `Docs/orchestration/explore-mockups/S8/03-c-no-portfolio-yet.png` | `Docs/orchestration/explore-mockups/S8/03-c-no-portfolio-yet.tree.json` |
| S8 | 4 | `Docs/orchestration/explore-mockups/S8/04-d-a-section-that-cannot-load.html` | `Docs/orchestration/explore-mockups/S8/04-d-a-section-that-cannot-load.png` | `Docs/orchestration/explore-mockups/S8/04-d-a-section-that-cannot-load.tree.json` |
| S8 | 5 | `Docs/orchestration/explore-mockups/S8/05-e-limited-data-tooltip.html` | `Docs/orchestration/explore-mockups/S8/05-e-limited-data-tooltip.png` | `Docs/orchestration/explore-mockups/S8/05-e-limited-data-tooltip.tree.json` |
| S8 | 6 | `Docs/orchestration/explore-mockups/S8/06-f-fund-too-new.html` | `Docs/orchestration/explore-mockups/S8/06-f-fund-too-new.png` | `Docs/orchestration/explore-mockups/S8/06-f-fund-too-new.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: any Explore page that shows prices, a section or a fund list row. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY: the stale-prices notice (S8 b), the "ONE STEP TO UNLOCK" prompt as a bold block (S8 c; reuse `StatementPrompt` from the home card if merged, otherwise this card's own version with the same props, and say which), the section-cannot-load block (S8 d, built on `SectionState`), the limited-data tip on a list row (S8 e) and the fund-too-new note (S8 f).

### S8 state 2

```text
Strings:
Prices as of 4 Nov 2026. Today’s update has not arrived yet.
Why?
Flexi Cap funds
Lists stay usable. Every figure keeps its own “as of” date.

Elements:
div.m-wrap |
div.m-app.h300 |
div.m-banner |
span | text-decoration:underline
div.m-card |
div.m-ch |
h3 |
p.m-note |

Notes:
```

### S8 state 3

```text
Strings:
ONE STEP TO UNLOCK

Elements:
div.m-wrap |
div.m-app.h300 |
div.m-cta | grid-template-columns:1fr
div |
span.m-eyebrow |

Notes:
```

### S8 state 4

```text
Strings:
Top 10 holdings
Holdings not available yet
This fund house’s holdings file is not available to us yet. Other sections on this page are not affected.

Elements:
div.m-wrap |
div.m-app.h300 |
div.m-card |
div.m-ch |
h3 |
div | text-align:center; padding:12px 8px
b |
p.m-note | margin-top:4px

Notes:
```

### S8 state 5

```text
Strings:
SU
Summit Flexi Cap Fund
Summit Mutual Fund
Limited data
Expense ratio not available. Manager details not available yet. Holdings as of 31 Aug.

Elements:
div.m-wrap |
div.m-app.h300 |
div.m-card |
div.m-fund |
i.lg | background:#C1272D
span |
b |
small |
span.m-warn |
div | margin:8px 0 0 28px; background:#2A2A2A; color:#fff; border-radius:8px; padding:6px 9px; font-size:9.5px; max-width:200px

Notes:
```

### S8 state 6

```text
Strings:
Olive Flexi Cap Fund
Under 3 years
Too new to show a 3 or 5 year return. Showing 1 year.
Funds under one year show no return figure.

Elements:
div.m-wrap |
div.m-app.h300 |
div.m-card |
div.m-ch |
h3 |
span.m-warn |
p | font-size:10.5px
p.m-note | margin-top:6px

Notes:
```

## 4. Every string, verbatim

All strings by key in `exploreCopy.ts` (read-only for you). The numbers, names and dates in the mockup are illustrative: they come from props or the API, never from copy. A string the mockup shows that has no key is reported under "strings flagged NEW" and left out of the code; the red-test handoff adds approved keys.

## 5. DOM, test ids, buttons, roles

Files and props (under `frontend/src/features/explore/components/`): `StaleNotice.tsx` `{ asOf: string; scopeLabel?: string }`, `SectionUnavailable.tsx` `{ title: string; reason?: string }`, `LimitedDataTip.tsx` `{ missing: string[] }`, `FundTooNewNote.tsx` `{ yearsShown: number }`. Test ids: `ex-state-stale`, `ex-state-unlock`, `ex-state-unavailable`, `ex-state-limited`, `ex-state-too-new`.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| stale | `asOf` older than 4 days | the notice with the date and the "Why?" control | S8 b |
| no portfolio | no portfolio | the bold unlock block | S8 c |
| section cannot load | a section reports `unavailable` | title and the other-sections-unaffected line | S8 d |
| limited data | missing fields listed | the dark tooltip with the missing items | S8 e |
| fund too new | younger than 3 years | the note with the years shown | S8 f |

Open points for the owner: (1) the "Why?" control has no destination page in release 1; it renders as an inert link (`aria-disabled`).

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Each state is a block that takes the width of its container; the tooltip is anchored to its row and flips to stay on screen. Read the exact boxes below.

### S8 state 2: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 300 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h300 | 16 | 42 | 1408 | 300 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 33 | 97 | 1374 | 64 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-banner | 33 | 59 | 1374 | 28 | 10px 600 | rgb(180, 83, 9) | rgb(254, 243, 226) | 12px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 49 | 111 | 1342 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 348 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |

### S8 state 3: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 300 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h300 | 16 | 42 | 1408 | 300 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-cta | 33 | 59 | 1374 | 68 | 11.5px 400 | rgb(255, 255, 255) | rgba(0, 0, 0, 0) | 22px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| c | 137 | 17 | 162 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |

### S8 state 4: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 300 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h300 | 16 | 42 | 1408 | 300 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 33 | 59 | 1374 | 122 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 49 | 73 | 1342 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 348 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-note | 57 | 128 | 410 | 27 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |

### S8 state 5: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 300 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h300 | 16 | 42 | 1408 | 300 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 33 | 59 | 1374 | 117 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-fund | 49 | 73 | 1342 | 29 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 348 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-warn | 201 | 79 | 72 | 17 | 9.5px 700 | rgb(180, 83, 9) | rgb(254, 243, 226) | 99px |

### S8 state 6: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 300 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h300 | 16 | 42 | 1408 | 300 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 33 | 59 | 1374 | 87 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 49 | 73 | 1342 | 17 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 348 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-warn | 1314 | 73 | 77 | 17 | 9.5px 700 | rgb(180, 83, 9) | rgb(254, 243, 226) | 99px |

## 9. Accessibility and keyboard

Every control is a real button or link with a visible label or `aria-label`; focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. A region whose data is `unavailable` renders its state component, never an empty box. The tooltip opens on focus and hover and closes on Esc; the stale notice is `role=status`; the unlock block is a labelled region with a real button.

## 10. Red tests and fixtures

Red tests (Codex, handoff H1-RT3): `StaleNotice.test.tsx`, `SectionUnavailable.test.tsx`, `LimitedDataTip.test.tsx`, `FundTooNewNote.test.tsx`; the same handoff adds the strings to `exploreCopy.ts` with exact-match tests.

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/explore/components/StaleNotice.tsx`, `SectionUnavailable.tsx`, `LimitedDataTip.tsx`, `FundTooNewNote.tsx`. Allowed: only the files named in this section. Forbidden: everything else, in particular `backend/**`, `frontend/src/shell/**` (Claude flips the route live after review), `frontend/src/features/individual-fund/**` (read it, import from it, never edit it), `exploreCopy.ts` and the other Codex foundation files (read-only: a string or helper you need and cannot find is reported, not added), the red-test files, and any existing screen. A file you need outside the list is reported, not edited.

## 12. Commands

Only `wave-fe-check.sh ag-explore-x1-states test src/features/explore`, `types`, `lint src/features/explore`, and `build` at the end. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X1-21
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x1-states (branch ag/x1-states). Read this packet top to bottom, then the red tests listed in section 10. Show the tests failing, build only the allowed files until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. Build only the regions named in section 3; the mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only.
```

## Appendix A. Reference markup (verbatim, light)

### S8 state 2

```html
<div class="m-wrap"><div class="m-app h300"><div class="m-banner">Prices as of 4 Nov 2026. Today&rsquo;s update has not arrived yet.<span style="text-decoration:underline">Why?</span></div><div class="m-card"><div class="m-ch"><h3>Flexi Cap funds</h3></div><p class="m-note">Lists stay usable. Every figure keeps its own &ldquo;as of&rdquo; date.</p></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p></div><div>
```

### S8 state 3

```html
<div class="m-wrap"><div class="m-app h300"><div class="m-cta" style="grid-template-columns:1fr"><div><span class="m-eyebrow">ONE STEP TO UNLOCK</span>
```

### S8 state 4

```html
<div class="m-wrap"><div class="m-app h300"><div class="m-card"><div class="m-ch"><h3>Top 10 holdings</h3></div><div style="text-align:center;padding:12px 8px"><b>Holdings not available yet</b><p class="m-note" style="margin-top:4px">This fund house&rsquo;s holdings file is not available to us yet. Other sections on this page are not affected.</p></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p></div><div>
```

### S8 state 5

```html
<div class="m-wrap"><div class="m-app h300"><div class="m-card"><div class="m-fund"><i class="lg " style="background:#C1272D">SU</i><span><b>Summit Flexi Cap Fund</b><small>Summit Mutual Fund</small></span> <span class="m-warn">Limited data</span></div><div style="margin:8px 0 0 28px;background:#2A2A2A;color:#fff;border-radius:8px;padding:6px 9px;font-size:9.5px;max-width:200px">Expense ratio not available. Manager details not available yet. Holdings as of 31 Aug.</div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p></div><div>
```

### S8 state 6

```html
<div class="m-wrap"><div class="m-app h300"><div class="m-card"><div class="m-ch"><h3>Olive Flexi Cap Fund</h3><span class="m-warn">Under 3 years</span></div><p style="font-size:10.5px">Too new to show a 3 or 5 year return. Showing 1 year.</p><p class="m-note" style="margin-top:6px">Funds under one year show no return figure.</p></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p></div></div>
  </div>
  <div id="mockups3" data-app="light" data-hl="off">
```
