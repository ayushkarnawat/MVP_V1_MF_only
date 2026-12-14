# Antigravity packet SV2-SF-3: "Fund scores" group on Other Analytics (the table)

**DRAFT** (9 Dec 2026). READY once Claude has cloned `batch/sv2` into the folder above and copied the three SV3 pictures and trees in. The red tests, the contract (`FundScoresGroup.props.ts`), the shared module, the fixtures and the backend route `GET /analytics/fund-scores` are all on the branch. The owner approved the SV3 mockups and the 3 Dec wording on 9 Dec.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-sv2-fs-table`. Branch: `ag/sv2-fs-table`. New folder and project (cloned by Claude from the lane, then the mockup pictures copied in). Cut from `batch/sv2 (merge 50a604f6 or later: the route, goldens, the 3 Dec card wording and the red tests are all there)`.

## 1. Status and parent
Plan card SF-3 (`Docs/superpowers/plans/2026-12-09-scorer-v2-frontend-packets-plan.md`). Backend: SB-10 `GET /analytics/fund-scores` (merged; goldens `backend/tests/golden/scorer_v2/fund_scores.json` and `fund_scores_hidden.json`). Red tests and contract: SB-17, Codex-9 (merged). **This card builds one new component, `features/mutual-funds/other/FundScoresGroup.tsx`, and mounts it in `OtherAnalyticsPage.tsx` in the place where the hidden V1 scorer group sits. Nothing else.**

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| SV3 | 1 | `Docs/orchestration/explore-mockups/SV3/01-table.html` | `Docs/orchestration/explore-mockups/SV3/01-table.png` | `Docs/orchestration/explore-mockups/SV3/01-table.tree.json` |
| SV3 | 2 | `Docs/orchestration/explore-mockups/SV3/02-long-names.html` | `Docs/orchestration/explore-mockups/SV3/02-long-names.png` | `Docs/orchestration/explore-mockups/SV3/02-long-names.tree.json` |
| SV3 | 3 | `Docs/orchestration/explore-mockups/SV3/03-none-scored.html` | `Docs/orchestration/explore-mockups/SV3/03-none-scored.png` | `Docs/orchestration/explore-mockups/SV3/03-none-scored.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: `/portfolio/mutual-funds/other-analytics` (Other Analytics, desktop, 768 px and wider; below that the mobile list SF-4 is shown by the existing mobile view). Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY the card titled `Fund scores` (everything below the page heading `Other Analytics` in the drawing). The shell (sidebar, top bar), the breadcrumb and the page heading are the existing ones.

| Part | Taken from | Rule |
|---|---|---|
| Group title | `fundScoresCopy.groupTitle` | the existing `Group` wrapper in `OtherAnalyticsPage.tsx` draws the card and title; you render its children (see section 5) |
| Count line | `countLine(data.counts)` | above the table, muted note style |
| Table | one row per `data.rows` entry sorted immutably (copy first, never mutate the prop): score descending, rows without a score last, ties by `fund_name` then `scheme_id` (the test renders reversed rows and expects this order) | seven columns, labels from `fundScoresColumns` |
| Fund cell | `row.fund_name` as a button | truncates with `title` = full name, `min-width:0`; under it, only when `row.idcw_growth_twin`, the line `exploreScoreCardCopy.growthTwin` |
| Member | `row.member` | plain text |
| Band | a small coloured **pill** holding `row.band` (`data-testid="score-band-pill"`), as the mockup draws it; **not** Explore's numeric ring `ScoreChip` | a not-scored row shows `notScoredLine(row.text_key)` here and no pill |
| Score | `row.score` string, 1 dp | `—` when null |
| Rank | `rankText(row)` | `—` when null |
| Change | `changeText(row)` | positive uses the positive token, negative the negative token, `—` neutral; sign is words and symbol, never colour alone |
| Flags | `flagChips(row)` | one small chip per flag, warn tokens |

No total row, no portfolio-level number, no heading other than the group title.

### SV3 state 1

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
Family Combined ▾
☾
Portfolio › Mutual Funds ›
Other Analytics
Other Analytics
Fund scores
7 of 9 funds scored; 2 not scored yet
Fund
Member
Band
Score
Rank
Change
Flags
Meridian Flexi Cap Fund
Asha
Excellent
84.2
1 of 23
+0.4
Harbor Large Cap Fund
Asha
Good
77.7
2 of 25
+1.2
Orbit ELSS Tax Saver
Asha
Good
69.0
9 of 30
+2.3
Summit Mid Cap Fund
Vikram
Average
58.3
11 of 19
−0.8
Pinnacle Multi Cap Fund
Vikram
Average
55.4
4 of 8
—
SMALL PEER GROUP
Crest Small Cap Fund
Vikram
Below Average
41.9
14 of 18
−6.1
DATA INCOMPLETE: IR
Zenith Value Fund
Asha
Weak
22.6
12 of 12
−4.4
Lotus Balanced Advantage Fund
Asha
Not scored yet: our score covers diversified equity funds for now
—
—
Nimbus Corporate Bond Fund
Vikram
Not scored yet: our score covers diversified equity funds for now
—
—

Elements:
div.m-wrap |
div.m-app.h780 |
div | display:flex; gap:10px; min-width:0
div.m-side |
span |
span.on.nw |
span |
span |
span |
span.off |
span.off |
div | flex:1; min-width:0
div.m-topbar |
span.m-in.sp | flex:1; max-width:240px
span.m-btn.ol |
span.m-sel |
span.m-ico |
div | margin-top:12px
div.m-crumb |
b |
h1 | font-size:16px; margin:8px 0
div.m-card |
div.m-ch |
h3 |
p.m-note | margin-bottom:6px
table.sv-tbl |
tr |
th |
th |
th |
th |
th |
th |
th |
tr |
td |
b |
td |
td |
span.sv-band.sv-ex |
td |
td |
td |
tr |
td |
b |
td |
td |
span.sv-band.sv-gd |
td |
td |
td |
tr |
td |
b |
td |
td |
span.sv-band.sv-gd |
td |
td |
td |
tr |
td |
b |
td |
td |
span.sv-band.sv-av |
td |
td |
td |
tr |
td |
b |
td |
td |
span.sv-band.sv-av |
td |
td |
td |
td |
span.sv-chip |
tr |
td |
b |
td |
td |
span.sv-band.sv-bl |
td |
td |
td |
td |
span.sv-chip |
tr |
td |
b |
td |
td |
span.sv-band.sv-wk |
td |
td |
td |
tr |
td |
b |
td |
td.m-note |
td |
td |
tr |
td |
b |
td |
td.m-note |
td |
td |

Notes:
```

### SV3 state 2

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
Family Combined ▾
☾
Portfolio › Mutual Funds ›
Other Analytics
Other Analytics
Fund scores
3 of 3 funds scored; 0 not scored yet
Fund
Member
Band
Score
Rank
Change
Flags
Meridian Flexi Cap Fund - Direct Plan - Growth Option (Formerly Known As Old Name)
Asha
Excellent
84.2
1 of 23
+0.4
Harbor Large Cap Fund - Direct Plan - Growth Option (Formerly Known As Old Name)
Asha
Good
77.7
2 of 25
+1.2
Summit Mid Cap Fund - Direct Plan - Growth Option (Formerly Known As Old Name)
Vikram
Average
58.3
11 of 19
−0.8

Elements:
div.m-wrap |
div.m-app.h780 |
div | display:flex; gap:10px; min-width:0
div.m-side |
span |
span.on.nw |
span |
span |
span |
span.off |
span.off |
div | flex:1; min-width:0
div.m-topbar |
span.m-in.sp | flex:1; max-width:240px
span.m-btn.ol |
span.m-sel |
span.m-ico |
div | margin-top:12px
div.m-crumb |
b |
h1 | font-size:16px; margin:8px 0
div.m-card |
div.m-ch |
h3 |
p.m-note | margin-bottom:6px
table.sv-tbl |
tr |
th |
th |
th |
th |
th |
th |
th |
tr |
td |
b |
td |
td |
span.sv-band.sv-ex |
td |
td |
td |
tr |
td |
b |
td |
td |
span.sv-band.sv-gd |
td |
td |
td |
tr |
td |
b |
td |
td |
span.sv-band.sv-av |
td |
td |
td |

Notes:
```

### SV3 state 3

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
Family Combined ▾
☾
Portfolio › Mutual Funds ›
Other Analytics
Other Analytics
Fund scores
0 of 2 funds scored; 2 not scored yet
Fund
Member
Band
Score
Rank
Change
Flags
Lotus Balanced Advantage Fund
Asha
Not scored yet: our score covers diversified equity funds for now
—
—
Nimbus Corporate Bond Fund
Vikram
Not scored yet: our score covers diversified equity funds for now
—
—

Elements:
div.m-wrap |
div.m-app.h780 |
div | display:flex; gap:10px; min-width:0
div.m-side |
span |
span.on.nw |
span |
span |
span |
span.off |
span.off |
div | flex:1; min-width:0
div.m-topbar |
span.m-in.sp | flex:1; max-width:240px
span.m-btn.ol |
span.m-sel |
span.m-ico |
div | margin-top:12px
div.m-crumb |
b |
h1 | font-size:16px; margin:8px 0
div.m-card |
div.m-ch |
h3 |
p.m-note | margin-bottom:6px
table.sv-tbl |
tr |
th |
th |
th |
th |
th |
th |
th |
tr |
td |
b |
td |
td.m-note |
td |
td |
tr |
td |
b |
td |
td.m-note |
td |
td |

Notes:
```

## 4. Every string, verbatim

**Every visible string** comes from one of three places, never typed in a component: (1) `fundScoresCopy` and `fundScoresColumns` in `frontend/src/features/fund-scores/fundScoresLogic.ts` (group title, mobile heading, the seven column labels); (2) the helpers in the same file (`countLine`, `rankText`, `mobileRankText`, `changeText`, `notScoredLine`, `flagChips`); (3) the payload itself (fund names, member names, band words, scores) and `exploreScoreCardCopy` from `features/explore/exploreCopy.ts` for the not-scored reasons and the line `Scored on the Growth plan of this fund`. The approved 3 Dec wording is already there. **If the mockup shows a sentence that none of these produces, stop and report; never type it.** Money and ratios are decimal strings from the payload; do not `Number()` them (the only allowed `Number()` is none: this card draws no chart).

New sentences in this card: **none**.

## 5. DOM, test ids, buttons, roles

Files: new `frontend/src/features/mutual-funds/other/FundScoresGroup.tsx` exporting `FundScoresGroup({ data, onOpenFund })` exactly as `FundScoresGroup.props.ts` says (read it: it is the contract and lists every `data-testid`). A semantic `<table>` with `<caption>` (visually hidden is fine; text = `fundScoresCopy.groupTitle`), `<th scope="col">` headers, one `<tr>` per row. Test ids: `fund-scores-group` (root), `fund-scores-count`, `fund-scores-table`; per row `fund-scores-row-<scheme_id>`, `fund-scores-name-<scheme_id>` (the button), `-member-`, `-band-`, `-score-`, `-rank-`, `-change-`, `-flags-`, `-growth-` (the IDCW line). The fund-name button calls `onOpenFund(row.scheme_id)`; there is no other click target. When `data.status` is not `"ready"` render **nothing at all** (return `null`).

**Mount** (`OtherAnalyticsPage.tsx`, the only edit there): replace the `{SHOW_FUND_QUALITY_SCORES && (<Group id="scorer" ...><ScorerGroup /></Group>)}` block with an unconditional `<Group id="scorer" index={1} title={fundScoresCopy.groupTitle} description=...>` holding `<FundScoresGroup data={...} onOpenFund={...} />`. Fetch with `fetchFundScores(scope)` from `@/features/fund-scores/api` using the same loading and error pattern as the neighbouring groups in that file and the scope the page already has; while loading or on error show what the neighbours show; when the payload is `unavailable` the **whole Group is omitted** (not an empty card) and the `index` of the groups below stays continuous (they used `SHOW_FUND_QUALITY_SCORES ? 2 : 1`; make it depend on whether this group is shown). The `description` is a sentence the owner has not approved: **leave it out** (pass no description if `Group` allows, else an empty string) and flag it under `strings flagged NEW`. `onOpenFund` navigates to `/explore/funds/${schemeId}` with the router's `navigate` (the Explore fund page, where the score card lives). Do **not** delete the `SHOW_FUND_QUALITY_SCORES` constant or the `ScorerGroup` import file; just stop using them at this mount (a later task removes them).

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| ready, mixed | `fund_scores.json` | 7 of 9 funds scored; 2 not scored yet; 9 rows, scored first by score descending, then the two not-scored rows | SV3 state 1 |
| long names | `fund_scores_long_names.json` | names truncate with a tooltip; nothing overflows the card or wraps the table out of its column | SV3 state 2 |
| none scored | a payload with `counts` 0 of 2 and two not-scored rows | the count line `0 of 2 funds scored; 2 not scored yet` and two rows with the reason and dashes | SV3 state 3 |
| IDCW | a row with `idcw_growth_twin: true` | the line `Scored on the Growth plan of this fund` under the fund name | not drawn: text from the helper |
| hidden | `fund_scores_hidden.json` (`unavailable`, `score_off`) | nothing; the group is not in the page | none |
| loading, error | the page's existing states | as the neighbouring groups | none |

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px from SV3 state 1. The table fills the card width; the Fund column takes the free space and the other six are content-width with `white-space:nowrap`; row height and cell padding come from the same tokens the other Other Analytics tables use (read `CostValuationGroup.tsx` and copy its table styling, **do not invent new CSS**). Numbers in Score, Rank and Change are right-aligned with tabular figures; text is left-aligned. Dark mode is correct when every colour is a token. The boxes below are for proportions only.

### SV3 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 175 | 164 | 1232 | 383 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| sv-tbl | 191 | 220 | 1200 | 312 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-side | 33 | 59 | 132 | 498 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 178 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-note | 572 | 474 | 414 | 30 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-note | 572 | 504 | 414 | 29 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 68 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| on nw | 33 | 87 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 504 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 532 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| m-sel | 1258 | 69 | 106 | 24 | 10px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 8px |
| m-btn ol | 1177 | 68 | 74 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| sv-chip | 1177 | 418 | 114 | 16 | 8.5px 700 | rgb(75, 75, 75) | rgb(245, 245, 245) | 6px |
| sv-chip | 1177 | 385 | 108 | 16 | 8.5px 700 | rgb(75, 75, 75) | rgb(245, 245, 245) | 6px |
| sv-band sv-bl | 580 | 417 | 85 | 17 | 9.5px 700 | rgb(217, 119, 6) | color(srgb 0.973176 0.904 0.824235) | 99px |
| sv-band sv-av | 580 | 349 | 57 | 19 | 9.5px 700 | rgb(75, 75, 75) | rgb(245, 245, 245) | 99px |
| sv-band sv-av | 580 | 383 | 57 | 19 | 9.5px 700 | rgb(75, 75, 75) | rgb(245, 245, 245) | 99px |
| sv-band sv-ex | 580 | 253 | 60 | 17 | 9.5px 700 | rgb(255, 255, 255) | rgb(34, 197, 94) | 99px |
| sv-band sv-gd | 580 | 285 | 43 | 17 | 9.5px 700 | rgb(21, 128, 61) | rgb(234, 251, 240) | 99px |
| sv-band sv-gd | 580 | 317 | 43 | 17 | 9.5px 700 | rgb(21, 128, 61) | rgb(234, 251, 240) | 99px |
| sv-band sv-wk | 580 | 449 | 43 | 17 | 9.5px 700 | rgb(229, 72, 77) | color(srgb 0.985726 0.899529 0.902274) | 99px |

### SV3 state 2: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 175 | 164 | 1232 | 193 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| sv-tbl | 191 | 220 | 1200 | 123 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-side | 33 | 59 | 132 | 308 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 178 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 68 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| on nw | 33 | 87 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 315 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 343 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| m-sel | 1258 | 69 | 106 | 24 | 10px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 8px |
| m-btn ol | 1177 | 68 | 74 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| sv-band sv-av | 963 | 317 | 57 | 19 | 9.5px 700 | rgb(75, 75, 75) | rgb(245, 245, 245) | 99px |
| sv-band sv-ex | 963 | 253 | 60 | 17 | 9.5px 700 | rgb(255, 255, 255) | rgb(34, 197, 94) | 99px |
| sv-band sv-gd | 963 | 285 | 43 | 17 | 9.5px 700 | rgb(21, 128, 61) | rgb(234, 251, 240) | 99px |

### SV3 state 3: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 175 | 164 | 1232 | 155 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| sv-tbl | 191 | 220 | 1200 | 84 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-side | 33 | 59 | 132 | 270 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 178 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-note | 630 | 246 | 477 | 30 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-note | 630 | 276 | 477 | 29 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 68 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| on nw | 33 | 87 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 276 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 304 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| m-sel | 1258 | 69 | 106 | 24 | 10px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 8px |
| m-btn ol | 1177 | 68 | 74 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |

## 9. Accessibility and keyboard

Real `<table>`; `th scope="col"`; the fund name is a real `<button>` (accessible name = the fund name) with the `--ui-focus` ring and the table's tab order is the visual order; the row is not itself a button. A not-scored row's reason is text, not an icon. Colour never carries meaning alone: the band is a word, the change has a sign. `prefers-reduced-motion` removes transitions. The truncated name keeps its full text in `title`.

## 10. Red tests and fixtures

Red tests (Codex-9, merged): `frontend/src/features/mutual-funds/other/FundScoresGroup.test.tsx` (the 7 plan cases plus `renders_nothing_when_unavailable`): `renders_count_line_7_of_9_with_2_not_scored_yet`, `sorts_by_score_desc_unscored_last`, `not_scored_row_shows_reason_and_dashes`, `row_click_opens_fund_page`, `idcw_row_shows_growth_note`, `renders_nothing_when_unavailable`, `no_total_or_portfolio_row`. Contract: `FundScoresGroup.props.ts`.

Shared tests that are already green and must stay green: `frontend/src/features/fund-scores/fundScoresLogic.test.ts`, `fundScoresCopy.test.ts`, `api.test.ts`. Fixtures (byte copies of the backend goldens; never edit): `features/fund-scores/fixtures/fund_scores.json` (7 of 9 scored), `fund_scores_hidden.json`, and the hand-built `fund_scores_long_names.json`. Types: `features/fund-scores/types.ts` (read-only).

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/mutual-funds/other/FundScoresGroup.tsx`. Allowed to edit: `frontend/src/features/mutual-funds/other/OtherAnalyticsPage.tsx` (the scorer block and its group-index arithmetic only), `frontend/src/features/mutual-funds/other/otherLogic.ts` (only if the group list there needs the title; otherwise untouched). Nothing else.

Forbidden: every test file (`*.test.*`), every `*.props.ts`, every fixture, `features/fund-scores/**`, `features/explore/**` (import from it, never edit it: especially `exploreCopy.ts`, `ScoreChip.tsx`), the V1 score files (`ScorerGroup.tsx`, `ScorerSection.tsx`, `FundScoreCard.tsx`, `SHOW_FUND_QUALITY_SCORES` stays declared; they are removed in a later task), `frontend/src/components/**`, `frontend/src/shell/**`, `frontend/src/lib/**`, `frontend/src/styles/**`, `frontend/package.json`, `backend/**`. A file you need outside the list is reported, not edited. **One exception to the test rule:** an EXISTING test that asserts the old V1 scorer section you replace (for example the line in `MobileAnalyticsView.test.tsx` that expects `Fund Quality Scorer & Composite Ratings`, or an `OtherAnalyticsPage` test that counts the hidden scorer group) may be edited ONLY to remove or redirect that one assertion; list each in your report. New red tests and contracts stay untouchable. **If `wsl.exe` cannot run from your sandbox, do not stop:** finish the build, state `tests: not run (WSL unavailable)` in the report and Claude runs them against your folder.

## 12. Commands

Only these, from the Ubuntu shell (the lane name resolves through the existing `ag-*` rule; the env variable points it at this laptop's folder):
- `wsl.exe -d Ubuntu -- env UNIFOLIO_AG_ROOT=/mnt/c/Users/Dell bash "/mnt/c/Users/Dell/ag-sv2-fs-table/Docs/orchestration/wave-fe-check.sh" ag-sv2-fs-table test src/features/mutual-funds/other/FundScoresGroup.test.tsx` (first to show the 7 tests failing, then green);
- the same with `test src/features/fund-scores src/features/mutual-funds/other` (shared tests and the neighbouring groups stay green);
- the same with `types`, `lint src/features/mutual-funds/other`, and `build` at the end.
No other command; no full suite.

## 13. Report block

```
ANTIGRAVITY REPORT: SV2-SF-3
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio (Antigravity). Open the folder C:\Users\Dell\ag-sv2-fs-table (branch ag/sv2-fs-table, cloned from batch/sv2). Read this packet top to bottom (Docs/orchestration/2026-12-09-sv2-sf3-fund-scores-table-packet.md), then frontend/src/features/mutual-funds/other/FundScoresGroup.props.ts and FundScoresGroup.test.tsx and the shared module frontend/src/features/fund-scores (they are on your branch; never edit tests, *.props.ts files, fixtures, the fund-scores folder or exploreCopy.ts). Show the 7 tests failing, then create FundScoresGroup.tsx and mount it in OtherAnalyticsPage.tsx as section 5 says, until they pass. The mockup (SV3 states 1 to 3) wins over every sentence in this packet; if it and a decision disagree, or a string or field is missing, stop and report. No literal colours, sizes or spacing: tokens only; no new copy: every string comes from the helpers and copy objects named in section 4. Run only the commands in section 12 and end with the ANTIGRAVITY REPORT block from section 13 with status "done".
```

## Appendix A. Reference markup (verbatim, light)

### SV3 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span>Home</span><span class="on nw">Portfolio</span><span>Explore</span><span>Liabilities</span><span>Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px">Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Portfolio &rsaquo; Mutual Funds &rsaquo; <b>Other Analytics</b></div><h1 style="font-size:16px;margin:8px 0">Other Analytics</h1><div class="m-card"><div class="m-ch"><h3>Fund scores</h3></div><p class="m-note" style="margin-bottom:6px">7 of 9 funds scored; 2 not scored yet</p><table class="sv-tbl"><tr><th>Fund</th><th>Member</th><th>Band</th><th>Score</th><th>Rank</th><th>Change</th><th>Flags</th></tr><tr><td><b>Meridian Flexi Cap Fund</b></td><td>Asha</td><td><span class="sv-band sv-ex">Excellent</span></td><td>84.2</td><td>1 of 23</td><td>+0.4</td><td></td></tr><tr><td><b>Harbor Large Cap Fund</b></td><td>Asha</td><td><span class="sv-band sv-gd">Good</span></td><td>77.7</td><td>2 of 25</td><td>+1.2</td><td></td></tr><tr><td><b>Orbit ELSS Tax Saver</b></td><td>Asha</td><td><span class="sv-band sv-gd">Good</span></td><td>69.0</td><td>9 of 30</td><td>+2.3</td><td></td></tr><tr><td><b>Summit Mid Cap Fund</b></td><td>Vikram</td><td><span class="sv-band sv-av">Average</span></td><td>58.3</td><td>11 of 19</td><td>&minus;0.8</td><td></td></tr><tr><td><b>Pinnacle Multi Cap Fund</b></td><td>Vikram</td><td><span class="sv-band sv-av">Average</span></td><td>55.4</td><td>4 of 8</td><td>&mdash;</td><td><span class=sv-chip>SMALL PEER GROUP</span></td></tr><tr><td><b>Crest Small Cap Fund</b></td><td>Vikram</td><td><span class="sv-band sv-bl">Below Average</span></td><td>41.9</td><td>14 of 18</td><td>&minus;6.1</td><td><span class=sv-chip>DATA INCOMPLETE: IR</span></td></tr><tr><td><b>Zenith Value Fund</b></td><td>Asha</td><td><span class="sv-band sv-wk">Weak</span></td><td>22.6</td><td>12 of 12</td><td>&minus;4.4</td><td></td></tr><tr><td><b>Lotus Balanced Advantage Fund</b></td><td>Asha</td><td colspan="2" class="m-note">Not scored yet: our score covers diversified equity funds for now</td><td>&mdash;</td><td>&mdash;</td><td></td></tr><tr><td><b>Nimbus Corporate Bond Fund</b></td><td>Vikram</td><td colspan="2" class="m-note">Not scored yet: our score covers diversified equity funds for now</td><td>&mdash;</td><td>&mdash;</td><td></td></tr></table></div></div></div></div></div></div>
```

### SV3 state 2

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span>Home</span><span class="on nw">Portfolio</span><span>Explore</span><span>Liabilities</span><span>Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px">Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Portfolio &rsaquo; Mutual Funds &rsaquo; <b>Other Analytics</b></div><h1 style="font-size:16px;margin:8px 0">Other Analytics</h1><div class="m-card"><div class="m-ch"><h3>Fund scores</h3></div><p class="m-note" style="margin-bottom:6px">3 of 3 funds scored; 0 not scored yet</p><table class="sv-tbl"><tr><th>Fund</th><th>Member</th><th>Band</th><th>Score</th><th>Rank</th><th>Change</th><th>Flags</th></tr><tr><td><b>Meridian Flexi Cap Fund - Direct Plan - Growth Option (Formerly Known As Old Name)</b></td><td>Asha</td><td><span class="sv-band sv-ex">Excellent</span></td><td>84.2</td><td>1 of 23</td><td>+0.4</td><td></td></tr><tr><td><b>Harbor Large Cap Fund - Direct Plan - Growth Option (Formerly Known As Old Name)</b></td><td>Asha</td><td><span class="sv-band sv-gd">Good</span></td><td>77.7</td><td>2 of 25</td><td>+1.2</td><td></td></tr><tr><td><b>Summit Mid Cap Fund - Direct Plan - Growth Option (Formerly Known As Old Name)</b></td><td>Vikram</td><td><span class="sv-band sv-av">Average</span></td><td>58.3</td><td>11 of 19</td><td>&minus;0.8</td><td></td></tr></table></div></div></div></div></div></div>
```

### SV3 state 3

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span>Home</span><span class="on nw">Portfolio</span><span>Explore</span><span>Liabilities</span><span>Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px">Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Portfolio &rsaquo; Mutual Funds &rsaquo; <b>Other Analytics</b></div><h1 style="font-size:16px;margin:8px 0">Other Analytics</h1><div class="m-card"><div class="m-ch"><h3>Fund scores</h3></div><p class="m-note" style="margin-bottom:6px">0 of 2 funds scored; 2 not scored yet</p><table class="sv-tbl"><tr><th>Fund</th><th>Member</th><th>Band</th><th>Score</th><th>Rank</th><th>Change</th><th>Flags</th></tr><tr><td><b>Lotus Balanced Advantage Fund</b></td><td>Asha</td><td colspan="2" class="m-note">Not scored yet: our score covers diversified equity funds for now</td><td>&mdash;</td><td>&mdash;</td><td></td></tr><tr><td><b>Nimbus Corporate Bond Fund</b></td><td>Vikram</td><td colspan="2" class="m-note">Not scored yet: our score covers diversified equity funds for now</td><td>&mdash;</td><td>&mdash;</td><td></td></tr></table></div></div></div></div></div></div>
```
