# Antigravity packet X2-16: Fund-house page (composed from S3, no mockup of its own)

**READY** (8 Dec 2026). **COMPOSED SCREEN (packet standard, OD-5): there is no mockup of the fund-house page.** Claude composed it from the S3 category page, as described in section 3; the owner approved the composition and every open point on 8 Dec (section 6). The red tests of H2-RT1 are committed on `batch/x2-rt1` (commit b6c722fc). Send after (1) X2-19 and X2-15 are merged (this card imports `RankedFundTable` and `ScoreChip`) and (2) **Claude has applied the AUM test fix** (open point 5: `AmcHeader.test.tsx:21` and `fixtures/amcs_meridian.json`; the builder never edits tests).

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x2-amc`. Branch: `ag/x2-amc`. New folder and project. Cut from `batch/x2 once X2-14, X2-19, X2-15 and the H2-RT1 red tests are merged (this card imports `RankedFundTable` from X2-15 and `ScoreChip` from X2-19)`.

## 1. Status and parent
Plan card X2-16 (`Docs/superpowers/plans/2026-12-07-explore-x2-metrics-categories-plan.md`), test id prefix `ex-amc-`. Backend merged on `batch/x2`: X2-8 (`GET /explore/amcs`, `GET /explore/amcs/{key}/funds`; goldens `amcs.json`, `amc_funds.json`). Foundation: X2-14 (shell route `/explore/amcs/:amcKey`). Reuses the table of X2-15 and the cells of X2-19.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S3 | 1 | `Docs/orchestration/explore-mockups/S3/01-flexi-cap-direct-plans.html` | `Docs/orchestration/explore-mockups/S3/01-flexi-cap-direct-plans.png` | `Docs/orchestration/explore-mockups/S3/01-flexi-cap-direct-plans.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: `/explore/amcs/:amcKey` (shell route from X2-14; `amcKey` is the directory key, for example `example_mutual_fund`; the address keeps `?plan=`, `sort=`, `dir=`, `page=`). **Composed screen: no mockup of its own; built from the S3 header and table; the owner approves the composition (OD-5) before this packet is sent**. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

**Composition rule (OD-5):** this page is the S3 category page with a fund-house header, and nothing else. The drawing below is S3; read it as follows.

**Taken from S3 unchanged:** the breadcrumb pattern ("Explore › {fund house}"), the title block, the subline pattern ("{count} funds · {plan} plans · prices as of {date}"), the **Direct / Regular** segment, the sort control, the fund table (cells, chips, dashes, logos, held badge, pagination), and the footnote.

**Changed from S3:** (1) the title is the fund house's name (no "funds" suffix), taken from the `GET /explore/amcs` row whose `key` equals `amcKey`; (2) **no explainer card** (there is no fund-house explainer); (3) **no Rank column** (`showRank={false}`: the stored rank is the rank inside a category, which means nothing across a fund house's mixed categories); the Score column follows the X2-15 rule (shown only when the API sends a non-null `score`); (4) the second line under each fund name shows its **category** (`secondLine="category"`, `shortCategory(name)` from the `GET /explore/categories` row with the same `key`) instead of the fund house, which would repeat on every row; (5) no "Fund house ▾" filter, no Cost or Size filter, no "Hide funds I hold" (same reasons as X2-15), no Risk column; (6) an optional **stats line** under the subline built from the directory row, in the wording pattern of the S26 category card: "{count} schemes · AUM ₹{total} Cr" and "Avg. 3Y return {x}%" (approved 8 Dec, open point 2).

**Not found:** an `amcKey` with no directory row shows an `EmptyState` in `ex-amc-not-found` (`amc.notFoundTitle`, `amc.notFoundDescription`, a link "Explore" to `paths.explore.root()`), not a blank page. **Do not build and render nothing for:** the explainer, the Rank column, the filters, the Risk column, the banner, "How the score is calculated".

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

**Strings added by H2-RT1 (namespace `exploreCopy.amc`; everything else is reused from `exploreCopy.category` of X2-15; approved by the owner 8 Dec):** `statsLine` "{count} schemes · AUM ₹{total} Cr" and `statsAvg` "Avg. 3Y return {pct}" (composed from S26's "31 schemes · AUM ₹4.1 L Cr" and "Cat. avg 3Y"); `notFoundTitle` "Fund house not found" and `notFoundDescription` "Return to Explore to browse fund houses.". The title is the API's house name, not a string. The subline, plan names, column headers (except Rank), footnote, held badge, "Limited data" and "Under 3 years" are the X2-15 keys and must not be duplicated.

## 5. DOM, test ids, buttons, roles

Files and props (under `frontend/src/features/explore/`): `AmcPage.tsx` (route component, named export `AmcPage`, contract `AmcPage.props.ts`, no props: reads `amcKey`, `plan`, `sort`, `dir`, `page`; loads `GET /explore/amcs/{key}/funds?plan=&sort=&dir=&page=&size=25`, `GET /explore/amcs?plan=` for the house row and `GET /explore/categories` for category names, all through the X2-14 api methods and `useExploreSection`; renders `AmcHeader`, `StaleNotice` when `stale`, `RankedFundTable`, `Pagination`). `components/AmcHeader.tsx` (contract `components/AmcHeader.props.ts`, read-only) `{ name: string; fundCount: number; plan: "direct" | "regular"; onPlan: (plan: "direct" | "regular") => void; asOf: string | null; totalAum: string | null; averageRet3y: string | null }` (breadcrumb, title, subline, plan segment through `FilterChips`, stats line; `totalAum` is **₹ lakh** (decided 8 Dec, open point 5): the stats line prints `totalAum / 100` crore with decimal-string arithmetic, whole number, Indian grouping; `averageRet3y` is percent points; both strings; a null value hides its half of the stats line, never shows a zero). The table is X2-15's `RankedFundTable` with `idPrefix="ex-amc"`, `showRank={false}`, `rankVisible={false}`, `secondLine="category"`, `categoryNames` built from the categories call (key to `shortCategory(name)`), and `scoreVisible` from the non-null rule. Sort options: the X2-15 list **without Rank** (and without Score unless visible). Test ids: `ex-amc-page`, `ex-amc-header`, `ex-amc-crumb`, `ex-amc-name`, `ex-amc-subline`, `ex-amc-stats`, `ex-amc-plan`, `ex-amc-sort`, `ex-amc-table`, `ex-amc-row`, `ex-amc-row-link`, `ex-amc-col-score`, `ex-amc-footnote`, `ex-amc-pagination`, `ex-amc-empty`, `ex-amc-not-found`, `ex-amc-stale`, `ex-amc-error`, `ex-amc-loading`. The held badge is `HeldBadge`; the logo is `SchemeLogo`. Shared pieces: X2-14 (Codex, merged before this packet goes out) supplies, under `frontend/src/features/explore/components/`: `SortableTable<T>({ columns, rows, sort, onSort, rowKey })`, `Pagination({ page, pages, onPage })`, `FilterChips({ options, value, onChange, ariaLabel })`, plus the shell routes, the `paths.ts` entries, the `api.ts` list methods and the list types and fixtures copied from the backend goldens (`categories.json`, `category_funds.json`, `amcs.json`, `amc_funds.json`). This packet uses only those three signatures; read the merged files for the real column type and the real names of the list types and api methods (the real types: `ListFundRow`, `FundList`, `AmcDirectory`, `CategoriesResult` in `types.ts`). List row (`Row` in `backend/app/services/explore/lists.py`; decimals are strings in **percent points, not fractions**: the golden has `"ret_3y": "12.000000"`; format returns with the existing `formatPercent`): `scheme_id, name, amc_name, category_key, plan_type, option_kind, nav, nav_date, ret_1y, ret_3y, ret_5y, aum, ter, sharpe_3y, rank, score, held, held_by_other_members, data_flags`. `aum` is **₹ lakh** (decided 8 Dec; the X2-15 table already formats Size (Cr) as `aum / 100`); `ter` is a percent (`formatPercent(ter, { digits: 2 })`). `rank` and `score` are `null` unless the Admin flag is on **and** the fund is ranked: ranks and scores are hidden by default (the default fixture has none). Envelope: `as_of, computed_at, category, plan, stale, rows, total, page, size`. A field the packet names that is missing from the payload: stop and report.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| ready, default | `fixtures/amc_funds_meridian.json` (hand-written to the golden shape, rows in several categories, `rank` and `score` null) and `fixtures/amcs_meridian.json` | header, table without Rank and Score columns, category on each row's second line | S3 (composed) |
| score on | the same rows with non-null `score` | Score column appears; **no Rank column even if `rank` is non-null** | S3 (composed) |
| held fund | `held: true` | badge on that row | S3 row 1 |
| limited data / under 3 years | as X2-15 | same chips | S3 rows 5, 6 |
| plan Regular | `?plan=regular` | refetch; "Regular plans" in the subline | S3 |
| stale | `stale: true` | X1-21 `StaleNotice` | S8 b |
| house not found | no directory row for `amcKey` | `EmptyState` in `ex-amc-not-found` (`amc.notFound*`, link back to Explore), no table | none |
| house with no funds in this plan | `total` 0 | X1 `EmptyState` (the X2-15 empty strings) | none |
| loading / failed | pending / failing call | `SectionState` in the affected region only | none |

Owner decisions of 8 Dec (all of Claude's recommendations accepted; the red tests on `batch/x2-rt1` assume exactly these):
1. **The composition (OD-5).** Decided 8 Dec: approved as section 3 describes (S3 with a fund-house header; no explainer, no Rank column, category on the second line).
2. **The stats line.** Decided 8 Dec: kept, with the approved keys `amc.statsLine` and `amc.statsAvg`; a null half is hidden, both null hides `ex-amc-stats`.
3. **No Rank column on this page.** Decided 8 Dec: never shown, even when the API sends a rank (the red tests prove it with the ranked payload).
4. **Category on the second line.** Decided 8 Dec: names from the categories call; if that call fails the second line is empty, never the slug (tested).
5. **X2-15's filters (1), Risk column (4), units (8) and chips (7).** Decided 8 Dec, unchanged here. Units: `aum` and `total_aum` are ₹ lakh (evidence in X2-17 open point 6). **Note for Claude (before sending):** `components/AmcHeader.test.tsx:21` expects `"4,10,000"` for `total_aum` `"410000.0000"` (a crore reading); under the lakh unit the correct text is `"4,100"`. Fix by setting `total_aum` to `"41000000.0000"` in `fixtures/amcs_meridian.json` and keep the expectation; scale the rows' `aum` in `fixtures/amc_funds_meridian.json` by 100 for realism.

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Same grid as S3 (see X2-15). The header has no explainer card below it, so the table follows the title block directly; the stats line sits under the subline in the caption role. Read the exact S3 boxes below at 1440; the composed page uses the table boxes unchanged, minus the Rank column (the Fund column takes its width).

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

Every control is a real button or link with a visible label or `aria-label`; focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. A region whose data is `unavailable` renders its state component, never an empty box. The table, sort headers, segment and links follow X2-15. The not-found block is a labelled region with a link back to Explore.

## 10. Red tests and fixtures

Red tests (Codex, handoff H2-RT1, branch `batch/x2-rt1`, all under `frontend/src/features/explore/`): `AmcPage.test.tsx`, `components/AmcHeader.test.tsx`, and the `amc` block of `exploreCopy.test.ts`. Prop contracts (read-only): `AmcPage.props.ts`, `components/AmcHeader.props.ts`. Fixtures: `fixtures/amc_funds_meridian.json`, `fixtures/amcs_meridian.json`, and X2-15's `fixtures/categories_flexi.json` for the category names (hand-written to the shape of the X2-14 golden copies). The tests mock `fetch` for `/explore/amcs/meridian_mutual_fund/funds`, `/explore/amcs` and `/explore/categories`. Named proofs: no Rank column for any fixture (including a payload that carries a non-null `rank`); no Score column for the default fixture; the second line of each row is its category name, empty (never the slug) when the categories call fails; the title is the directory row's name; a not-found `amcKey`; a directory failure stays local; the page size sent is 25; the address keeps plan, sort, dir, page.

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/explore/AmcPage.tsx`, `frontend/src/features/explore/components/AmcHeader.tsx`. Allowed: only the files named in this section. Forbidden in addition: `components/RankedFundTable.tsx` (X2-15), `components/ScoreChip.tsx` and `components/RankCell.tsx` (X2-19): import only. Forbidden: everything else, in particular `backend/**`, `frontend/src/shell/**` (Claude flips the route live after review), `frontend/src/features/individual-fund/**` (read it, import from it, never edit it), `components/SortableTable.tsx`, `components/Pagination.tsx`, `components/FilterChips.tsx` (X2-14, read-only), `exploreCopy.ts`, `types.ts`, `api.ts` and the other Codex foundation files (read-only: a string, type or helper you need and cannot find is reported, not added), the red-test files and the `*.props.ts` contracts, and any existing screen. A file you need outside the list is reported, not edited.

## 12. Commands

Only `wave-fe-check.sh ag-explore-x2-amc test src/features/explore`, `types`, `lint src/features/explore`, and `build` at the end. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X2-16
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x2-amc (branch ag/x2-amc). Read this packet top to bottom, then the red tests listed in section 10. Show the tests failing, build only the allowed files until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. Build only the regions named in section 3; the mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only.
```

## Appendix A. Reference markup (verbatim, light)

### S3 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; <b>Flexi Cap</b></div><div class="m-hd"><div><h1>Flexi Cap funds</h1><p>44 funds &middot; Direct plans &middot; prices as of 6 Nov 2026</p></div><span class="m-seg"><span class="on">Direct</span><span>Regular</span></span></div><div class="m-card nw"><div class="m-ch"><h3>What this category is</h3><span class="m-sub">Source: SEBI categorisation circular, 26 Feb 2026</span></div><p style="font-size:10.5px">An open-ended equity scheme that can invest across large, mid and small companies with no fixed split between them. At least 65% is held in equity. <a style="color:var(--a-postext);font-weight:700">Read more &#9662;</a></p></div><i class="mn">1</i><div class="m-card nw"><div class="m-ch" style="margin-bottom:6px"><div style="display:flex;gap:5px;flex-wrap:wrap;align-items:center"><span class="m-pill">Fund house &#9662;</span><span class="m-pill">Cost &#9662;</span><span class="m-pill">Size &#9662;</span><span class="m-fchip">Hide funds I hold &times;</span></div><span class="m-sub">Sort: Rank &#9662;</span></div><i class="mn">2</i><div class="m-legal">&#9888; Ranks and scores appear only after legal review. Until then this column is hidden.</div><div class="m-tw"><table class="m-t"><tr><th class="c">Rank of 44</th><th>Fund</th><th class="r">1Y</th><th class="r">3Y</th><th class="r">5Y</th><th class="r">Cost</th><th class="r">Size (Cr)</th><th class="c">Risk</th><th class="c">Score</th></tr><tr><td class="c"><span class="m-rank t">1</span></td><td><div class="m-fund"><i class="lg " style="background:#2563EB">ME</i><span><b>Meridian Flexi Cap Fund</b><small>Meridian Mutual Fund</small></span> <span class="m-fchip">You hold this</span></div></td><td class="r">21.4%</td><td class="r">22.1%</td><td class="r">24.0%</td><td class="r">0.63%</td><td class="r">98,120</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring " style="--p:78"><span>78</span></span></td></tr><tr><td class="c"><span class="m-rank t">2</span></td><td><div class="m-fund"><i class="lg " style="background:#D97706">HA</i><span><b>Harbor Flexi Cap Fund</b><small>Harbor Mutual Fund</small></span></div></td><td class="r">18.9%</td><td class="r">20.4%</td><td class="r">22.3%</td><td class="r">0.77%</td><td class="r">67,210</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring " style="--p:71"><span>71</span></span></td></tr><tr><td class="c"><span class="m-rank t">3</span></td><td><div class="m-fund"><i class="lg " style="background:#0D9488">CE</i><span><b>Cedar Flexi Cap Fund</b><small>Cedar Mutual Fund</small></span></div></td><td class="r">17.5%</td><td class="r">19.8%</td><td class="r">21.0%</td><td class="r">0.71%</td><td class="r">41,880</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring w" style="--p:66"><span>66</span></span></td></tr><tr><td class="c"><span class="m-rank">4</span></td><td><div class="m-fund"><i class="lg " style="background:#8B5CF6">NW</i><span><b>Northwind Flexi Cap Fund</b><small>Northwind Mutual Fund</small></span></div></td><td class="r">16.2%</td><td class="r">18.0%</td><td class="r">19.9%</td><td class="r">0.72%</td><td class="r">25,300</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring w" style="--p:64"><span>64</span></span></td></tr><tr><td class="c"><span class="m-rank n">&ndash;</span></td><td><div class="m-fund"><i class="lg " style="background:#C1272D">SU</i><span><b>Summit Flexi Cap Fund</b><small>Summit Mutual Fund</small></span> <span class="m-warn">Limited data</span></div></td><td class="r">15.8%</td><td class="r">&mdash;</td><td class="r">&mdash;</td><td class="r">&mdash;</td><td class="r">9,040</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring w" style="--p:&mdash;"><span>&mdash;</span></span></td></tr><tr><td class="c"><span class="m-rank n">&ndash;</span></td><td><div class="m-fund"><i class="lg " style="background:#6366F1">OL</i><span><b>Olive Flexi Cap Fund</b><small>Olive Mutual Fund</small></span> <span class="m-warn">Under 3 years</span></div></td><td class="r">9.1%</td><td class="r">&mdash;</td><td class="r">&mdash;</td><td class="r">0.55%</td><td class="r">1,210</td><td class="c"><span class="m-band m">&mdash;</span></td><td class="c"><span class="m-ring w" style="--p:&mdash;"><span>&mdash;</span></span></td></tr></table></div><i class="mn">3</i><div class="m-ch" style="margin-top:8px;margin-bottom:0"><span class="m-note">Returns are CAGR for the Direct plan to 6 Nov 2026 (up to one year: absolute). Past performance may not be indicative of future results. <a style="color:var(--a-postext);font-weight:700">How the score is calculated</a></span><span class="m-seg"><span class="on">1</span><span>2</span><span>&rsaquo;</span></span></div></div></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p>
<ol class="steps"><li><i class="mn">1</i><span><b>Explainer.</b> One SEBI definition in plain words with its source and date, from the content file (Q7).</span></li><li><i class="mn">2</i><span><b>Filters and sort.</b> Fund house, cost and size dropdowns, chips for what is on, and an optional &ldquo;Hide funds I hold&rdquo; (Q5).</span></li><li><i class="mn">3</i><span><b>Table.</b> Same cells as the app: logo, name, percentages, ring. The held badge, the &ldquo;Limited data&rdquo; chip and &ldquo;Under 3 years&rdquo; show how rows with missing data read (Q8). A dash is shown for a missing figure, never a zero. Risk labels exist for equity only.</span></li></ol>
```
