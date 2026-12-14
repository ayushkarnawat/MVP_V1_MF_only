# Antigravity packet X2-19: Score chip and the Rank and Score cells (built, switched off)

**READY** (8 Dec 2026). X2-14 is merged; the red tests of H2-RT1 (which also add the strings) are committed on `batch/x2-rt1` (commit b6c722fc); the owner accepted every open point on 8 Dec (section 6). Nothing blocks sending; this card merges before X2-15 and X2-16.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x2-score`. Branch: `ag/x2-score`. New folder and project. Cut from `batch/x2 once X2-14 and the H2-RT1 red tests are merged. This card merges BEFORE X2-15 and X2-16, which import its two components`.

## 1. Status and parent
Plan card X2-19 (`Docs/superpowers/plans/2026-12-07-explore-x2-metrics-categories-plan.md`), test id prefix `ex-score-`. Backend already merged on `batch/x2`: X2-8 (`explore_lists.py`: `rank` and `score` are `null` unless `explore.rank_visible.<page>` / `explore.score_visible` is on), X2-11 (score reader). Owner decision (7 Dec): scores and ranks are hidden by Admin flags; a test proves hidden-by-default. Cards that consume this one: X2-15 (`RankedFundTable`) and X2-16 (score only).

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S3 | 1 | `Docs/orchestration/explore-mockups/S3/01-flexi-cap-direct-plans.html` | `Docs/orchestration/explore-mockups/S3/01-flexi-cap-direct-plans.png` | `Docs/orchestration/explore-mockups/S3/01-flexi-cap-direct-plans.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: no route of its own: two cells used by the list tables of `/explore/categories/:categoryKey` (X2-15) and `/explore/amcs/:amcKey` (X2-16). Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY two small components, taken from the **Rank** and **Score** cells of the S3 table: (1) **`RankCell`**: the rank number in a small rounded pill (`m-rank`); ranks 1 to 3 use the highlighted pill (`m-rank.t`; its gradient has no token: use the solid `--pos` fill and list it as a named difference); an unranked fund shows the muted pill with an en dash (`m-rank.n`, the text `–`). (2) **`ScoreChip`**: a small ring (`m-ring`, an arc whose filled share is the score out of 100) with the whole-number score in its centre; the ring is the positive colour (`--pos`) at 70 or more and the caution colour (`--warn`) below 70 (the mockup's `.w` rings are 66 and 64); an unscored fund shows the same ring empty with an em dash (`—`).

**Both components render nothing at all (`null`, no wrapper element) unless the prop `visible` is `true`.** The page decides `visible` from the API: `true` only when the API sent a non-null `rank` / `score` for that column (X2-15 passes it; you do not read flags and do not fetch). With `visible` true and a null value, show the dash form above.

**Do not build and render nothing for:** (a) the amber banner above the table (`m-legal`, "Ranks and scores appear only after legal review. Until then this column is hidden."): it describes the hidden state to the owner, it is not product copy; it is not built in either state (decided 8 Dec, open point 1); (b) the Risk column (S3 `m-band`; no `risk` field in the list payload; not this card); (c) the column headers and sort buttons (X2-15 builds them and shows them only when `visible`); (d) the Unifolio score card on the fund page (decided 8 Dec, open point 3: a separate card).

### S3 state 1

```text
Strings:
Home
Portfolio
Explore
Liabilities
Planning
Profile
Help & Support
Ask Mira
+ Add data
Ask Mira
Family Combined ▾
☾
Explore ›
Flexi Cap
Flexi Cap funds
44 funds · Direct plans · prices as of 6 Nov 2026
Direct
Regular
What this category is
Source: SEBI categorisation circular, 26 Feb 2026
An open-ended equity scheme that can invest across large, mid and small companies with no fixed split between them. At least 65% is held in equity.
Read more ▾
1
Fund house ▾
Cost ▾
Size ▾
Hide funds I hold ×
Sort: Rank ▾
2
⚠ Ranks and scores appear only after legal review. Until then this column is hidden.
Rank of 44
Fund
1Y
3Y
5Y
Cost
Size (Cr)
Risk
Score
1
ME
Meridian Flexi Cap Fund
Meridian Mutual Fund
You hold this
21.4%
22.1%
24.0%
0.63%
98,120
High
78
2
HA
Harbor Flexi Cap Fund
Harbor Mutual Fund
18.9%
20.4%
22.3%
0.77%
67,210
High
71
3
CE
Cedar Flexi Cap Fund
Cedar Mutual Fund
17.5%
19.8%
21.0%
0.71%
41,880
High
66
4
NW
Northwind Flexi Cap Fund
Northwind Mutual Fund
16.2%
18.0%
19.9%
0.72%
25,300
High
64
–
SU
Summit Flexi Cap Fund
Summit Mutual Fund
Limited data
15.8%
—
—
—
9,040
High
—
–
OL
Olive Flexi Cap Fund
Olive Mutual Fund
Under 3 years
9.1%
—
—
0.55%
1,210
—
—
3
Returns are CAGR for the Direct plan to 6 Nov 2026 (up to one year: absolute). Past performance may not be indicative of future results.
How the score is calculated
1
2
›

Elements:
div.m-wrap |
div.m-app.h780 |
div | display:flex; gap:10px; min-width:0
div.m-side |
span |
span |
span.on.nw |
span |
span |
span.off |
span.off |
div | flex:1; min-width:0
div.m-topbar |
span.m-in.sp | flex:1; max-width:240px; display:flex; gap:6px; align-items:center
span.m-sic |
span.m-btn.ol |
span.m-btn.ol |
span.m-sel |
span.m-ico |
div | margin-top:12px
div.m-crumb |
b |
div.m-hd |
div |
h1 |
p |
span.m-seg |
span.on |
span |
div.m-card.nw |
div.m-ch |
h3 |
span.m-sub |
p | font-size:10.5px
a | color:var(--a-postext); font-weight:700
i.mn |
div.m-card.nw |
div.m-ch | margin-bottom:6px
div | display:flex; gap:5px; flex-wrap:wrap; align-items:center
span.m-pill |
span.m-pill |
span.m-pill |
span.m-fchip |
span.m-sub |
i.mn |
div.m-legal |
div.m-tw |
table.m-t |
tr |
th.c |
th |
th.r |
th.r |
th.r |
th.r |
th.r |
th.c |
th.c |
tr |
td.c |
span.m-rank.t |
td |
div.m-fund |
i.lg | background:#2563EB
span |
b |
small |
span.m-fchip |
td.r |
td.r |
td.r |
td.r |
td.r |
td.c |
span.m-band.h |
td.c |
span.m-ring | --p:78
span |
tr |
td.c |
span.m-rank.t |
td |
div.m-fund |
i.lg | background:#D97706
span |
b |
small |
td.r |
td.r |
td.r |
td.r |
td.r |
td.c |
span.m-band.h |
td.c |
span.m-ring | --p:71
span |
tr |
td.c |
span.m-rank.t |
td |
div.m-fund |
i.lg | background:#0D9488
span |
b |
small |
td.r |
td.r |
td.r |
td.r |
td.r |
td.c |
span.m-band.h |
td.c |
span.m-ring.w | --p:66
span |
tr |
td.c |
span.m-rank |
td |
div.m-fund |
i.lg | background:#8B5CF6
span |
b |
small |
td.r |
td.r |
td.r |
td.r |
td.r |
td.c |
span.m-band.h |
td.c |
span.m-ring.w | --p:64
span |
tr |
td.c |
span.m-rank.n |
td |
div.m-fund |
i.lg | background:#C1272D
span |
b |
small |
span.m-warn |
td.r |
td.r |
td.r |
td.r |
td.r |
td.c |
span.m-band.h |
td.c |
span.m-ring.w | --p:—
span |
tr |
td.c |
span.m-rank.n |
td |
div.m-fund |
i.lg | background:#6366F1
span |
b |
small |
span.m-warn |
td.r |
td.r |
td.r |
td.r |
td.r |
td.c |
span.m-band.m |
td.c |
span.m-ring.w | --p:—
span |
i.mn |
div.m-ch | margin-top:8px; margin-bottom:0
span.m-note |
a | color:var(--a-postext); font-weight:700
span.m-seg |
span.on |
span |
span |

Notes:
1. Explainer. One SEBI definition in plain words with its source and date, from the content file (Q7).
2. Filters and sort. Fund house, cost and size dropdowns, chips for what is on, and an optional “Hide funds I hold” (Q5).
3. Table. Same cells as the app: logo, name, percentages, ring. The held badge, the “Limited data” chip and “Under 3 years” show how rows with missing data read (Q8). A dash is shown for a missing figure, never a zero. Risk labels exist for equity only.
```

## 4. Every string, verbatim

All strings by key in `exploreCopy.ts` (read-only for you). The numbers, names and dates in the mockup are illustrative: they come from props or the API, never from copy. A string the mockup shows that has no key is reported under "strings flagged NEW" and left out of the code; the red-test handoff H2-RT1 adds the approved keys (it adds every string listed below under "Strings to be added by H2-RT1").

**Strings added by H2-RT1 for this card (namespace `exploreCopy.score`, approved by the owner 8 Dec):** `score.accessibleName` "Fund score {score} out of 100" (the wording `ScoreCard.tsx` already uses; the ring is `role="img"` with this name), and `score.notRanked` "Not ranked" and `score.notScored` "Not scored" as the accessible names of the two dash forms (not in the mockup). The rank number and the score digits come from props.

## 5. DOM, test ids, buttons, roles

Files and props (under `frontend/src/features/explore/components/`; contracts `RankCell.props.ts` and `ScoreChip.props.ts`, read-only): `RankCell.tsx` `{ rank: number | null; visible: boolean }`; `ScoreChip.tsx` `{ score: string | null; visible: boolean }` (`score` is the API decimal string, for example `"78.000000"`; show it as a whole number with the existing `formatWhole`; fill the ring with `Number(score)` clamped to 0 to 100; nothing is added, averaged or re-ranked on the client). Test ids: `ex-score-rank` (the pill, with `data-rank="top"` for 1 to 3, `data-rank="other"` for the rest, `data-rank="none"` for the dash), `ex-score-chip` (the ring), `ex-score-chip-value` (the digits). The ring is an SVG or a CSS conic fill built only from tokens; do not import `FundScoreRing` (the 64 px fund page ring, which uses `scoreBand` colours that differ from this table's two colours).

## 6. States table

| State | Trigger (props) | What shows | Reference |
|---|---|---|---|
| hidden (default) | `visible={false}` with any value | nothing: the container is empty | S3 (flags off) |
| rank, top three | `rank=1..3`, `visible` | highlighted pill with the number | S3 rows 1 to 3 |
| rank, other | `rank=4`, `visible` | plain ink pill with the number | S3 row 4 |
| not ranked | `rank=null`, `visible` | muted pill with `–` | S3 rows 5, 6 |
| score at 70 or more | `score="78.000000"`, `visible` | ring filled 78 percent, `--pos`, digits `78` | S3 row 1 |
| score below 70 | `score="66.000000"`, `visible` | ring filled 66 percent, `--warn`, digits `66` | S3 row 3 |
| not scored | `score=null`, `visible` | empty ring, `—` | S3 rows 5, 6 |
| default list fixture | `fixtures/category_funds_flexi.json` (all `rank` and `score` null) | no `ex-score-*` element anywhere in the table (proved in the X2-15 tests) | S3 |

Owner decisions of 8 Dec (all of Claude's recommendations accepted):
1. **The banner.** Decided 8 Dec: never built or shown.
2. **Ring colours.** Decided 8 Dec: the mockup's two colours in lists (`--pos` from 70, `--warn` below); the tests check the ring markup names `--pos` or `--warn`.
3. **The fund page `ScoreCard.tsx`.** Decided 8 Dec: not this card; a separate small card adapts it (or mounts an `ExploreScoreCard`) before `explore.score_visible` is switched on.
4. **Column visibility rule.** Decided 8 Dec: the page-level non-null rule holds for now; one backend line adding `rank_visible` and `score_visible` to the list envelope is a follow-up (Claude schedules it).

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Each component is one table cell's content: the pill and the ring sit centred in their cell (S3 `td.c`). The largest-boxes list below is dominated by big elements; measure the ring and the pill in the `.tree.json` (classes `m-ring` and `m-rank`) and map their sizes by role through the token map.

### S3 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card nw | 175 | 292 | 1232 | 398 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-tw | 191 | 384 | 1200 | 244 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-t | 191 | 384 | 1200 | 244 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| steps | 16 | 882 | 582 | 182 | 13.5px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-card nw | 175 | 185 | 1232 | 80 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-side | 33 | 59 | 132 | 640 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-hd | 175 | 138 | 1232 | 37 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-legal | 191 | 351 | 1200 | 25 | 9.5px 600 | rgb(180, 83, 9) | rgb(254, 243, 226) | 12px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 306 | 1200 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 652 | 1200 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 838 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 199 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 328 | 408 | 450 | 27 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 328 | 446 | 450 | 27 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 328 | 484 | 450 | 27 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 328 | 521 | 450 | 27 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 328 | 559 | 450 | 27 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 328 | 596 | 450 | 27 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 202 | 17 | 387 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 69 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| c | 191 | 403 | 131 | 38 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 191 | 440 | 131 | 38 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 191 | 478 | 131 | 38 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 191 | 516 | 131 | 38 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |

## 9. Accessibility and keyboard

Every control is a real button or link with a visible label or `aria-label`; focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. A region whose data is `unavailable` renders its state component, never an empty box. The ring has `role="img"` and an `aria-label`; the dash forms have an `aria-label` too, so a screen reader never reads a bare dash. Colour is never the only carrier: the digits are always shown.

## 10. Red tests and fixtures

Red tests (Codex, handoff H2-RT1, branch `batch/x2-rt1`, under `frontend/src/features/explore/`): `components/ScoreChip.test.tsx`, `components/RankCell.test.tsx`, and the `score` block of `exploreCopy.test.ts`. Prop contracts (read-only): `components/ScoreChip.props.ts`, `components/RankCell.props.ts`. One test per row of the states table; one proves the empty container when `visible` is false for every value (including out-of-range scores `-1` and `101`); strings are imported from `exploreCopy.ts`; digits are checked with `formatWhole`; no literal colour in any test (only the token names `--pos` and `--warn` in the ring markup). The table-level proof that ranks and scores are absent in the default fixture and present in the flag-on fixture is in the X2-15 tests.

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/explore/components/ScoreChip.tsx`, `frontend/src/features/explore/components/RankCell.tsx`. Allowed: only the files named in this section. Forbidden: everything else, in particular `backend/**`, `frontend/src/shell/**` (Claude flips the route live after review), `frontend/src/features/individual-fund/**` (read it, import from it, never edit it), `components/SortableTable.tsx`, `components/Pagination.tsx`, `components/FilterChips.tsx` (X2-14, read-only), `exploreCopy.ts`, `types.ts`, `api.ts` and the other Codex foundation files (read-only: a string, type or helper you need and cannot find is reported, not added), the red-test files and the `*.props.ts` contracts, and any existing screen. A file you need outside the list is reported, not edited.

## 12. Commands

Only `wave-fe-check.sh ag-explore-x2-score test src/features/explore`, `types`, `lint src/features/explore`, and `build` at the end. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X2-19
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x2-score (branch ag/x2-score). Read this packet top to bottom, then the red tests listed in section 10. Show the tests failing, build only the allowed files until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. Build only the regions named in section 3; the mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only.
```

## Appendix A. Reference markup (verbatim, light)

### S3 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; <b>Flexi Cap</b></div><div class="m-hd"><div><h1>Flexi Cap funds</h1><p>44 funds &middot; Direct plans &middot; prices as of 6 Nov 2026</p></div><span class="m-seg"><span class="on">Direct</span><span>Regular</span></span></div><div class="m-card nw"><div class="m-ch"><h3>What this category is</h3><span class="m-sub">Source: SEBI categorisation circular, 26 Feb 2026</span></div><p style="font-size:10.5px">An open-ended equity scheme that can invest across large, mid and small companies with no fixed split between them. At least 65% is held in equity. <a style="color:var(--a-postext);font-weight:700">Read more &#9662;</a></p></div><i class="mn">1</i><div class="m-card nw"><div class="m-ch" style="margin-bottom:6px"><div style="display:flex;gap:5px;flex-wrap:wrap;align-items:center"><span class="m-pill">Fund house &#9662;</span><span class="m-pill">Cost &#9662;</span><span class="m-pill">Size &#9662;</span><span class="m-fchip">Hide funds I hold &times;</span></div><span class="m-sub">Sort: Rank &#9662;</span></div><i class="mn">2</i><div class="m-legal">&#9888; Ranks and scores appear only after legal review. Until then this column is hidden.</div><div class="m-tw"><table class="m-t"><tr><th class="c">Rank of 44</th><th>Fund</th><th class="r">1Y</th><th class="r">3Y</th><th class="r">5Y</th><th class="r">Cost</th><th class="r">Size (Cr)</th><th class="c">Risk</th><th class="c">Score</th></tr><tr><td class="c"><span class="m-rank t">1</span></td><td><div class="m-fund"><i class="lg " style="background:#2563EB">ME</i><span><b>Meridian Flexi Cap Fund</b><small>Meridian Mutual Fund</small></span> <span class="m-fchip">You hold this</span></div></td><td class="r">21.4%</td><td class="r">22.1%</td><td class="r">24.0%</td><td class="r">0.63%</td><td class="r">98,120</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring " style="--p:78"><span>78</span></span></td></tr><tr><td class="c"><span class="m-rank t">2</span></td><td><div class="m-fund"><i class="lg " style="background:#D97706">HA</i><span><b>Harbor Flexi Cap Fund</b><small>Harbor Mutual Fund</small></span></div></td><td class="r">18.9%</td><td class="r">20.4%</td><td class="r">22.3%</td><td class="r">0.77%</td><td class="r">67,210</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring " style="--p:71"><span>71</span></span></td></tr><tr><td class="c"><span class="m-rank t">3</span></td><td><div class="m-fund"><i class="lg " style="background:#0D9488">CE</i><span><b>Cedar Flexi Cap Fund</b><small>Cedar Mutual Fund</small></span></div></td><td class="r">17.5%</td><td class="r">19.8%</td><td class="r">21.0%</td><td class="r">0.71%</td><td class="r">41,880</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring w" style="--p:66"><span>66</span></span></td></tr><tr><td class="c"><span class="m-rank">4</span></td><td><div class="m-fund"><i class="lg " style="background:#8B5CF6">NW</i><span><b>Northwind Flexi Cap Fund</b><small>Northwind Mutual Fund</small></span></div></td><td class="r">16.2%</td><td class="r">18.0%</td><td class="r">19.9%</td><td class="r">0.72%</td><td class="r">25,300</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring w" style="--p:64"><span>64</span></span></td></tr><tr><td class="c"><span class="m-rank n">&ndash;</span></td><td><div class="m-fund"><i class="lg " style="background:#C1272D">SU</i><span><b>Summit Flexi Cap Fund</b><small>Summit Mutual Fund</small></span> <span class="m-warn">Limited data</span></div></td><td class="r">15.8%</td><td class="r">&mdash;</td><td class="r">&mdash;</td><td class="r">&mdash;</td><td class="r">9,040</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring w" style="--p:&mdash;"><span>&mdash;</span></span></td></tr><tr><td class="c"><span class="m-rank n">&ndash;</span></td><td><div class="m-fund"><i class="lg " style="background:#6366F1">OL</i><span><b>Olive Flexi Cap Fund</b><small>Olive Mutual Fund</small></span> <span class="m-warn">Under 3 years</span></div></td><td class="r">9.1%</td><td class="r">&mdash;</td><td class="r">&mdash;</td><td class="r">0.55%</td><td class="r">1,210</td><td class="c"><span class="m-band m">&mdash;</span></td><td class="c"><span class="m-ring w" style="--p:&mdash;"><span>&mdash;</span></span></td></tr></table></div><i class="mn">3</i><div class="m-ch" style="margin-top:8px;margin-bottom:0"><span class="m-note">Returns are CAGR for the Direct plan to 6 Nov 2026 (up to one year: absolute). Past performance may not be indicative of future results. <a style="color:var(--a-postext);font-weight:700">How the score is calculated</a></span><span class="m-seg"><span class="on">1</span><span>2</span><span>&rsaquo;</span></span></div></div></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p>
<ol class="steps"><li><i class="mn">1</i><span><b>Explainer.</b> One SEBI definition in plain words with its source and date, from the content file (Q7).</span></li><li><i class="mn">2</i><span><b>Filters and sort.</b> Fund house, cost and size dropdowns, chips for what is on, and an optional &ldquo;Hide funds I hold&rdquo; (Q5).</span></li><li><i class="mn">3</i><span><b>Table.</b> Same cells as the app: logo, name, percentages, ring. The held badge, the &ldquo;Limited data&rdquo; chip and &ldquo;Under 3 years&rdquo; show how rows with missing data read (Q8). A dash is shown for a missing figure, never a zero. Risk labels exist for equity only.</span></li></ol>
```
