# Antigravity packet X2-15: Category page: explainer, ranked fund table, in-list search

**READY** (8 Dec 2026). Owner decisions of 8 Dec are written in place (section 6). The red tests of H2-RT1 are committed on `batch/x2-rt1` (commit b6c722fc, merged with `batch/x2`). Send after (1) X2-19 is merged (this card imports `ScoreChip` and `RankCell`) and (2) **Claude has applied the AUM test fix** (open point 8 and X2-17 open point 6: `RankedFundTable.test.tsx:72` and its fixtures; the builder never edits tests). X2-14 and the explainer payload (X2-13 step 2) are merged.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x2-category`. Branch: `ag/x2-category`. New folder and project. Cut from `batch/x2 once X2-14, X2-19 and the H2-RT1 red tests are merged`.

## 1. Status and parent
Plan card X2-15 (`Docs/superpowers/plans/2026-12-07-explore-x2-metrics-categories-plan.md`), test id prefix `ex-cat-`. Backend merged on `batch/x2`: X2-8 (`GET /explore/categories`, `GET /explore/categories/{key}/funds`; goldens `categories.json`, `category_funds.json`), X2-9 (seven groups, top funds). The explainer is merged: `GET /explore/categories/{key}/funds` carries `explainer` (type `CategoryFundList.explainer`, hyphenated content keys already mapped by the backend). The `q` parameter is not built (decided, open point 2). Foundation: X2-14 (shared table, pagination, chips, route `/explore/categories/:categoryKey`). Sibling cards: X2-19 (rank and score cells, merged first), X2-16 (fund-house page, built after this card; it reuses `RankedFundTable`).

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S3 | 1 | `Docs/orchestration/explore-mockups/S3/01-flexi-cap-direct-plans.html` | `Docs/orchestration/explore-mockups/S3/01-flexi-cap-direct-plans.png` | `Docs/orchestration/explore-mockups/S3/01-flexi-cap-direct-plans.tree.json` |
| S9 | 2 | `Docs/orchestration/explore-mockups/S9/02-b-category-page-typing-har.html` | `Docs/orchestration/explore-mockups/S9/02-b-category-page-typing-har.png` | `Docs/orchestration/explore-mockups/S9/02-b-category-page-typing-har.tree.json` |
| S9 | 3 | `Docs/orchestration/explore-mockups/S9/03-c-same-page-after-enter.html` | `Docs/orchestration/explore-mockups/S9/03-c-same-page-after-enter.png` | `Docs/orchestration/explore-mockups/S9/03-c-same-page-after-enter.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: `/explore/categories/:categoryKey` (shell route from X2-14; the page reads `categoryKey`, for example `flexi_cap`, and the address keeps `?plan=`, `sort=`, `dir=`, `page=` and `q=`). Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build: (S3) the breadcrumb "Explore › {category}", the page title and subline, the **Direct / Regular** segment, the category **explainer card** ("What this category is", source line, text, "Read more"), the sort control, and the **fund table** with its footnote and pagination; (S9 b and c: **not built in this card**, decided 8 Dec, open point 2; the red tests assert `ex-cat-search` is absent). The shell, sidebar and top bar of the drawing are not rebuilt.

**Table columns:** (rank, shown only when visible) Fund (logo via `SchemeLogo`, name as a link to `paths.explore.fund(scheme_id)`, fund house on a small second line, the held badge, the "Limited data" or "Under 3 years" chip), 1Y, 3Y, 5Y, Cost, Size (Cr), (score, shown only when visible). A missing figure is a dash, **never a zero**. Rows come in the API's order; the page never re-sorts. A held fund shows the badge on every row it appears in.

**Chips:** "Limited data": the row's `data_flags` is non-empty (the chip opens the X1-21 `LimitedDataTip` with the missing items); "Under 3 years": `data_flags` is empty, `ret_3y` is null and `ret_1y` is not null. Both are the caution chip (`m-fchip.w`). (J2's flag vocabulary is not merged yet, so the rule is data-driven: decided, open point 7.)

**Rank and score columns:** use `RankCell` and `ScoreChip` from X2-19, and add the two column headers (and their sort) **only** when the page sees a non-null `rank` / `score` on the current page. Default fixture: neither column exists in the DOM; a test proves it. Rank and score values are never computed or reordered on the client.

**Do not build and render nothing for:** the filters "Fund house ▾", "Cost ▾", "Size ▾" and "Hide funds I hold" (decided, open point 1); the Risk column (decided, open point 4); the amber ranks banner (X2-19); "How the score is calculated"; `TopFundsStrip` (decided, open point 6); the in-list search bar (decided, open point 2); anything for `held_by_other_members` (the mockup draws none).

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

### S9 state 2

```text
Strings:
Flexi Cap funds
44 funds · Direct plans · prices as of 6 Nov 2026
har
×
On this page
☰
1 of 44 Flexi Cap funds match
The list below is filtering as you type
Enter
Other funds named “har”
HA
Harbor Mid Cap Fund
Direct · Mid Cap · Harbor Mutual Fund
open
HA
Harbor Large Cap Fund
Direct · Large Cap · Harbor Mutual Fund
open
⌄
See all 9 results
expand
Fund houses
HA
Harbor Mutual Fund
23 funds
browse
↑↓ move
Enter open
Esc close

Elements:
div.m-wrap |
div.m-app.h480 |
div.m-hd | margin-bottom:8px
div |
h1 |
p |
div.m-sbox.focus.nw | min-width:100%; padding:8px 11px; font-size:11px; position:relative
span.m-sic |
span.st |
span.m-car |
span.m-x |
div.m-dd.left | width:100%
div.g |
div.r.sel |
span.ic.o |
span.l |
small |
span.t.go |
div.g |
div.r |
i.lg | background:#0F766E
span.l |
small |
span.t |
div.r |
i.lg | background:#0F766E
span.l |
small |
span.t |
div.r |
span.ic.o |
span.l |
span.t |
div.g |
div.r |
i.lg | background:#0F766E
span.l |
small |
span.t |
div.foot |
span |
span |
span |

Notes:
```

### S9 state 3

```text
Strings:
Flexi Cap funds
1 of 44 funds · Direct plans
har
×
har ×
Showing 1 of 44.
Clear search
HA
Harbor Flexi Cap Fund
Harbor Mutual Fund · 18.9% 1Y · 0.77% cost
open
No other fund in this category matches.
Search all funds for “har”

Elements:
div.m-wrap |
div.m-app.h480 |
div.m-hd | margin-bottom:8px
div |
h1 |
p |
div.m-sbox.nw | min-width:100%; padding:8px 11px; font-size:11px
span.m-sic |
span.st |
span.m-x |
div | display:flex; gap:6px; margin:8px 0
span.m-fchip |
span.m-note |
a | color:var(--a-postext); font-weight:700
div.m-dd.left | position:static; width:100%
div.r |
i.lg | background:#0F766E
span.l |
small |
span.t |
p.m-note | margin-top:8px
a | color:var(--a-postext); font-weight:700

Notes:
```

## 4. Every string, verbatim

All strings by key in `exploreCopy.ts` (read-only for you). The numbers, names and dates in the mockup are illustrative: they come from props or the API, never from copy. A string the mockup shows that has no key is reported under "strings flagged NEW" and left out of the code; the red-test handoff H2-RT1 adds the approved keys (it adds every string listed below under "Strings to be added by H2-RT1").

**Strings added by H2-RT1 (now in `exploreCopy.ts`, namespace `exploreCopy.category`; approved by the owner 8 Dec; exact text from the drawing, parameters in braces):** `crumbRoot` "Explore" and the separator "›"; `title` "{name} funds"; `subline` "{count} funds · {plan} plans · prices as of {date}"; `sublineFiltered` "{shown} of {total} funds · {plan} plans" (S9 c); `planDirect` "Direct", `planRegular` "Regular"; `explainerTitle` "What this category is"; `explainerSource` "Source: SEBI categorisation circular, {date}" (**not rendered in this card**: decided, open point 3c); `crumbSeparator` "›"; `readMore` "Read more ▾" and `readLess` "Read less ▴"; column headers `colRank` "Rank of {total}", `colFund` "Fund", `col1y` "1Y", `col3y` "3Y", `col5y` "5Y", `colCost` "Cost", `colSize` "Size (Cr)", `colScore` "Score"; `sortLabel` "Sort: {column} ▾"; sort menu labels `sort3y` "3 year return", `sort1y` "1 year return", `sort5y` "5 year return", `sortCost` "Cost", `sortSize` "Size", `sortName` "Fund name", plus `sortRank` "Rank" and `sortScore` "Score", which are offered only when visible; `footnote` "Returns are CAGR for the {plan} plan to {date} (up to one year: absolute). Past performance may not be indicative of future results."; `emptyTitle` "No funds in this plan" and `emptyDescription` "Try the other plan to see available funds."; **not added (search not built, open point 2), listed for the follow-up card only:** S9 c `sublineFiltered`, `showing` "Showing {shown} of {total}.", `clearSearch` "Clear search", `noMatchInCategory` "No other fund in this category matches.", `searchAll` "Search all funds for “{q}”"; S9 b dropdown: `onThisPage` "On this page", `matchCount` "{shown} of {total} {category} funds match", `filteringHint` "The list below is filtering as you type", `otherFundsNamed` "Other funds named “{q}”", `seeAll` "See all {n} results" with `expand`, `fundHousesGroup` "Fund houses", `fundCount` "{n} funds", `browse` "browse", `openWord` "open" (the three keyboard hints already exist as `moveHint`, `openHint`, `closeHint`). Already in `exploreCopy.ts` and reused: "You hold this" (`heldBadge`), "Limited data" and "Under 3 years" (`states.limitedData`, `states.underThreeYears`), the stale line (`states.staleNotice`), and the pagination labels (`exploreListCopy`). **Left out on purpose (no data or no destination; listed so nothing is a surprise):** "Fund house ▾", "Cost ▾", "Size ▾", "Hide funds I hold ×" (open point 1), the Risk column and its labels (open point 4), the S9 b and c search strings (open point 2), the banner "⚠ Ranks and scores appear only after legal review. Until then this column is hidden." (X2-19), and the link "How the score is calculated" (no destination; no key).

## 5. DOM, test ids, buttons, roles

Files and props (under `frontend/src/features/explore/`): `CategoryPage.tsx` (route component, no props: reads `categoryKey`, `plan`, `sort`, `dir`, `page` from the router and address (no `q`); loads the list with the X2-14 api method for `GET /explore/categories/{key}/funds?plan=&sort=&dir=&page=&size=25`, and the category's name, fund count and explainer from `GET /explore/categories` through `useExploreSection`; builds the title from `shortCategory(name)` (the `name` is the raw SEBI string, for example "Equity Scheme - Flexi Cap Fund"); renders the header, `CategoryExplainer`, the sort control, `RankedFundTable`, `Pagination`, and the X1-21 `StaleNotice` (wrapped in `ex-cat-stale`, a `status` role, above the table) when `stale`). The default export name is `CategoryPage` (named export; the tests `import { CategoryPage } from "./CategoryPage"`); its props contract is `CategoryPage.props.ts` (`Record<string, never>`). `components/RankedFundTable.tsx` (contract `components/RankedFundTable.props.ts`, read-only) `{ rows: ListFundRow[]; total: number; sort: { key: ListSortKey; dir: "asc" | "desc" }; onSort: (key: ListSortKey) => void; rankVisible: boolean; scoreVisible: boolean; showRank?: boolean; secondLine?: "amc" | "category"; categoryNames?: Record<string, string>; idPrefix: "ex-cat" | "ex-amc" }` (built on `SortableTable`; `ListFundRow` is the X2-14 type in `types.ts`; `ListSortKey` is declared in `RankedFundTable.props.ts` because X2-14 has no column sort union, and is the API allow-list: `name, ret_1y, ret_3y, ret_5y, size, cost, rank, score`; the API also accepts `risk_adjusted` and `volatility`, but no column uses them). `showRank`, `secondLine`, `categoryNames` and `idPrefix` exist for X2-16, which reuses this table: defaults `showRank` true, `secondLine="amc"`; `rankVisible` and `scoreVisible` are passed by the page from the non-null rule. `components/CategoryExplainer.tsx` `{ explainer: { invests: string; drivers: string; risks: string; horizon: string; costs: string; reviewed_on: string } | null }` (contract `components/CategoryExplainer.props.ts`; field names from `backend/app/content/explore_category_explainers.json`; the payload is `explainer` on the list response and also carries `key`, `title`, `body`, `version`, which the card ignores; `reviewed_on` is not printed; `null` renders nothing; collapsed shows `invests`; "Read more" (`aria-expanded`) shows `drivers`, `risks`, `horizon`, `costs` as four more paragraphs with no labels). `components/CategorySearchBar.tsx`: **not built** (decided, open point 2). **Sort control:** a native `select` (label "Sort: {column} ▾") whose options are the columns above; **"Rank" and "Score" are offered only when visible** (the API answers 422 for `sort=rank` or `sort=score` while the flag is off). Default `sort=ret_3y&dir=desc` (the API default). Header clicks: first click descending for returns, size and score, ascending for name, cost and rank; a second click flips. Changing sort or plan resets `page` to 1. Test ids: `ex-cat-page`, `ex-cat-crumb`, `ex-cat-title`, `ex-cat-subline`, `ex-cat-plan` (the segment, via `FilterChips`), `ex-cat-explainer`, `ex-cat-explainer-more`, `ex-cat-sort`, `ex-cat-table`, `ex-cat-row` (one per fund), `ex-cat-row-link`, `ex-cat-col-rank`, `ex-cat-col-score`, `ex-cat-chip-limited`, `ex-cat-chip-young`, `ex-cat-footnote`, `ex-cat-pagination`, `ex-cat-empty`, `ex-cat-stale`, `ex-cat-error`, `ex-cat-loading` (`ex-cat-search` must not exist). The held badge is the existing `HeldBadge` (`ex-held-badge`); the logo is `SchemeLogo` with `amcName` and `schemeName`. Shared pieces: X2-14 (Codex, merged before this packet goes out) supplies, under `frontend/src/features/explore/components/`: `SortableTable<T>({ columns, rows, sort, onSort, rowKey })`, `Pagination({ page, pages, onPage })`, `FilterChips({ options, value, onChange, ariaLabel })`, plus the shell routes, the `paths.ts` entries, the `api.ts` list methods and the list types and fixtures copied from the backend goldens (`categories.json`, `category_funds.json`, `amcs.json`, `amc_funds.json`). This packet uses only those three signatures; read the merged files for the real column type and the real names of the list types and api methods (the names in this packet are descriptive). List row (`Row` in `backend/app/services/explore/lists.py`; decimals are strings in **percent points, not fractions**: the golden has `"ret_3y": "12.000000"`; format returns with the existing `formatPercent`): `scheme_id, name, amc_name, category_key, plan_type, option_kind, nav, nav_date, ret_1y, ret_3y, ret_5y, aum, ter, sharpe_3y, rank, score, held, held_by_other_members, data_flags`. `aum` is **₹ lakh** (decided 8 Dec, see open point 8 and X2-17 open point 6): the mockup's "Size (Cr)" is `aum / 100` with decimal-string arithmetic (never float), whole number, Indian digit grouping; `ter` is a percent (`formatPercent(ter, { digits: 2 })`). `rank` and `score` are `null` unless the Admin flag is on **and** the fund is ranked: ranks and scores are hidden by default (the default fixture has none). Envelope: `as_of, computed_at, category, plan, stale, rows, total, page, size`. A field the packet names that is missing from the payload: stop and report.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| ready, default | `fixtures/category_funds_flexi.json` (hand-written to the golden shape, 6 rows, all `rank` and `score` null) | title, subline with total and date, explainer, table without Rank and Score columns | S3 |
| ranks and scores on | `fixtures/category_funds_flexi_ranked.json` (the same rows, ranks 1 to 4 and scores for four rows) | Rank and Score columns and their sort options appear; unranked rows show the dash forms | S3 |
| held fund | a row with `held: true` | badge on that row | S3 row 1 |
| limited data | a row with non-empty `data_flags`, `ret_3y` null | chip and tip; dashes for missing figures | S3 row 5 |
| under 3 years | a row with empty `data_flags`, `ret_3y` null, `ret_1y` set | chip; dashes | S3 row 6 |
| plan Regular | `?plan=regular` | refetch; "Regular plans" in the subline; footnote names the Regular plan | S3 |
| stale | `stale: true` | X1-21 `StaleNotice` with `as_of` above the table; the table stays usable | S8 b |
| category has no funds | `total` 0 | X1 `EmptyState` in `ex-cat-empty` with `category.emptyTitle` and `category.emptyDescription`; no `ex-cat-table` | none |
| loading | list pending | `SectionState` skeleton in the table region; header from the categories call | none |
| failed | list or categories call fails | `SectionState` error with retry, in the failed region only | none |
| explainer missing | explainer `null` | no explainer card, no empty box | S3 |
| held by another member | `held_by_other_members` non-empty | nothing extra (no mockup) | none |

Owner decisions of 8 Dec (all of Claude's recommendations accepted; the red tests on `batch/x2-rt1` assume exactly these):
1. **Filters and "Hide funds I hold" (S3 note 2).** Decided 8 Dec: none is built (the list API has no fund-house, cost, size or held filter, and a client-side filter would make the count wrong); Cost and Size are sortable columns. The red tests assert the four controls are absent.
2. **The in-list search (S9 b and c).** Decided 8 Dec: not built in this card; the red tests assert `ex-cat-search` is absent. The `q` parameter on `GET /explore/categories/{key}/funds` and the search bar are a follow-up backend line plus packet (note for Claude: the owner's acceptance of the recommendation "commission the `q` line first" is carried by that follow-up, not by this card).
3. **Explainer.** Decided 8 Dec: (a) and (b) are closed by the merged X2-13 step 2 (the payload carries `explainer`, keys mapped); (c) the source line is not rendered, because the payload has no circular date (`reviewed_on` is a review date, not the circular's); `category.explainerSource` stays unused until the content carries the circular date.
4. **Risk column.** Decided 8 Dec: left out; the red tests assert no Risk header. (Note for Claude: list rows on `batch/x2` now carry optional `risk_band` and `risk_tone`, from the screener work; adding the column is a follow-up, not this card.)
5. **Sort and rank header.** Decided 8 Dec: default `sort=ret_3y&dir=desc`; "Rank of {total}" uses `total`; Claude rechecks the denominator when ranks go live.
6. **`TopFundsStrip.tsx`.** Decided 8 Dec: dropped from this card (the Top 5 lives on the home, X2-17).
7. **Limited data and Under 3 years.** Decided 8 Dec: the data-driven rule of section 3; an unknown flag code gives the chip without a list line.
8. **Units.** Decided 8 Dec: returns are percent points (as the golden); `aum` is ₹ lakh (Claude's check against the backend and the live AMFI feed, evidence in X2-17 open point 6), so Size (Cr) = `aum / 100`. **Note for Claude (before sending):** `components/RankedFundTable.test.tsx:72` expects `"98,120"` for `aum` `"98120.0000"` (a crore reading); under the lakh unit the correct text is `"981"`. Fix by setting the first row's `aum` to `"9812000.0000"` in `fixtures/category_funds_flexi.json` and `fixtures/category_funds_flexi_ranked.json` (scale every row's `aum` by 100 for realism) and keep the expectation.

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Title block, explainer card and table share the content column; desktop only. The Fund column takes the free width, the numeric columns are right-aligned, the rank and score columns are centred. Read the exact boxes below at 1440; at 1280 and 1536 the Fund column flexes and the other columns keep their widths. The S9 dropdown is anchored under the search box and as wide as it.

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

### S9 state 2: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 480 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h480 | 16 | 42 | 1408 | 480 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-dd left | 34 | 143 | 1372 | 285 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 14px |
| r sel | 35 | 168 | 1370 | 39 | 11px 400 | rgb(17, 17, 17) | rgb(234, 251, 240) | 0px |
| r | 35 | 230 | 1370 | 39 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 35 | 269 | 1370 | 39 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 35 | 361 | 1370 | 39 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-hd | 33 | 59 | 1374 | 37 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-sbox focus nw | 33 | 105 | 1374 | 33 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| r | 35 | 307 | 1370 | 30 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 235 | 1274 | 29 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 274 | 1274 | 29 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 173 | 1273 | 29 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 366 | 1265 | 29 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| g | 35 | 144 | 1370 | 24 | 9px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| g | 35 | 206 | 1370 | 24 | 9px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| g | 35 | 337 | 1370 | 24 | 9px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| foot | 35 | 404 | 1370 | 24 | 9px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| st | 62 | 114 | 1319 | 15 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 315 | 1265 | 15 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 528 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| c | 256 | 17 | 271 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| t | 1348 | 314 | 45 | 17 | 9px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 99px |
| t  | 1348 | 372 | 45 | 17 | 9px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 99px |

### S9 state 3: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 480 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h480 | 16 | 42 | 1408 | 480 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-dd left | 33 | 171 | 1374 | 41 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 14px |
| r | 34 | 172 | 1372 | 39 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-hd | 33 | 59 | 1374 | 37 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-sbox nw | 33 | 105 | 1374 | 33 | 11px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 12px |
| l | 74 | 177 | 1276 | 29 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| st | 62 | 114 | 1319 | 15 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 528 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| c | 216 | 17 | 296 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-note | 77 | 146 | 126 | 17 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |

## 9. Accessibility and keyboard

Every control is a real button or link with a visible label or `aria-label`; focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. A region whose data is `unavailable` renders its state component, never an empty box. The table is a real `table` with `th scope="col"`; the sortable headers are buttons announcing `aria-sort`; the plan segment is `FilterChips` (`aria-pressed`); "Read more" is a button with `aria-expanded`; the search box is a `combobox` with the keys of the X1 search (Up/Down move, Enter selects, Esc closes); the stale notice is `role="status"`; each fund name is a link whose accessible name is the fund name.

## 10. Red tests and fixtures

Red tests (Codex, handoff H2-RT1, branch `batch/x2-rt1`, all under `frontend/src/features/explore/`): `CategoryPage.test.tsx`, `components/RankedFundTable.test.tsx`, `components/CategoryExplainer.test.tsx`, and the `category` block of `exploreCopy.test.ts`. Prop contracts (read-only, implement against them): `CategoryPage.props.ts`, `components/RankedFundTable.props.ts`, `components/CategoryExplainer.props.ts`. There is no `CategorySearchBar` test (open point 2). Fixtures: `fixtures/category_funds_flexi.json` (6 rows, no rank or score, with an `explainer`), `fixtures/category_funds_flexi_ranked.json` (ranks and scores on four rows), `fixtures/categories_flexi.json` (hand-written to the X2-14 golden shape). Named proofs: no `ex-cat-col-rank`, `ex-cat-col-score`, `ex-score-rank` or `ex-score-chip` element for the default fixture and no "Rank" or "Score" sort option; they exist only for the ranked fixture (and independently when only one has values); a dash (never `0`) for a null figure; one test per chip; the page size sent is 25; the address keeps plan, sort, dir, page; first header clicks are descending for returns, size and score, ascending for name, cost and rank. The tests mock `fetch` (not the hooks) and import `ScoreChip` and `RankCell` from X2-19 (merged first).

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/explore/CategoryPage.tsx`, `frontend/src/features/explore/components/RankedFundTable.tsx`, `frontend/src/features/explore/components/CategoryExplainer.tsx`. Allowed: only the files named in this section. Forbidden in addition: `components/ScoreChip.tsx` and `components/RankCell.tsx` (X2-19, import only). Forbidden: everything else, in particular `backend/**`, `frontend/src/shell/**` (Claude flips the route live after review), `frontend/src/features/individual-fund/**` (read it, import from it, never edit it), `components/SortableTable.tsx`, `components/Pagination.tsx`, `components/FilterChips.tsx` (X2-14, read-only), `exploreCopy.ts`, `types.ts`, `api.ts` and the other Codex foundation files (read-only: a string, type or helper you need and cannot find is reported, not added), the red-test files and the `*.props.ts` contracts, and any existing screen. A file you need outside the list is reported, not edited.

## 12. Commands

Only `wave-fe-check.sh ag-explore-x2-category test src/features/explore`, `types`, `lint src/features/explore`, and `build` at the end. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X2-15
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x2-category (branch ag/x2-category). Read this packet top to bottom, then the red tests listed in section 10. Show the tests failing, build only the allowed files until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. Build only the regions named in section 3; the mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only.
```

## Appendix A. Reference markup (verbatim, light)

### S3 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; <b>Flexi Cap</b></div><div class="m-hd"><div><h1>Flexi Cap funds</h1><p>44 funds &middot; Direct plans &middot; prices as of 6 Nov 2026</p></div><span class="m-seg"><span class="on">Direct</span><span>Regular</span></span></div><div class="m-card nw"><div class="m-ch"><h3>What this category is</h3><span class="m-sub">Source: SEBI categorisation circular, 26 Feb 2026</span></div><p style="font-size:10.5px">An open-ended equity scheme that can invest across large, mid and small companies with no fixed split between them. At least 65% is held in equity. <a style="color:var(--a-postext);font-weight:700">Read more &#9662;</a></p></div><i class="mn">1</i><div class="m-card nw"><div class="m-ch" style="margin-bottom:6px"><div style="display:flex;gap:5px;flex-wrap:wrap;align-items:center"><span class="m-pill">Fund house &#9662;</span><span class="m-pill">Cost &#9662;</span><span class="m-pill">Size &#9662;</span><span class="m-fchip">Hide funds I hold &times;</span></div><span class="m-sub">Sort: Rank &#9662;</span></div><i class="mn">2</i><div class="m-legal">&#9888; Ranks and scores appear only after legal review. Until then this column is hidden.</div><div class="m-tw"><table class="m-t"><tr><th class="c">Rank of 44</th><th>Fund</th><th class="r">1Y</th><th class="r">3Y</th><th class="r">5Y</th><th class="r">Cost</th><th class="r">Size (Cr)</th><th class="c">Risk</th><th class="c">Score</th></tr><tr><td class="c"><span class="m-rank t">1</span></td><td><div class="m-fund"><i class="lg " style="background:#2563EB">ME</i><span><b>Meridian Flexi Cap Fund</b><small>Meridian Mutual Fund</small></span> <span class="m-fchip">You hold this</span></div></td><td class="r">21.4%</td><td class="r">22.1%</td><td class="r">24.0%</td><td class="r">0.63%</td><td class="r">98,120</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring " style="--p:78"><span>78</span></span></td></tr><tr><td class="c"><span class="m-rank t">2</span></td><td><div class="m-fund"><i class="lg " style="background:#D97706">HA</i><span><b>Harbor Flexi Cap Fund</b><small>Harbor Mutual Fund</small></span></div></td><td class="r">18.9%</td><td class="r">20.4%</td><td class="r">22.3%</td><td class="r">0.77%</td><td class="r">67,210</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring " style="--p:71"><span>71</span></span></td></tr><tr><td class="c"><span class="m-rank t">3</span></td><td><div class="m-fund"><i class="lg " style="background:#0D9488">CE</i><span><b>Cedar Flexi Cap Fund</b><small>Cedar Mutual Fund</small></span></div></td><td class="r">17.5%</td><td class="r">19.8%</td><td class="r">21.0%</td><td class="r">0.71%</td><td class="r">41,880</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring w" style="--p:66"><span>66</span></span></td></tr><tr><td class="c"><span class="m-rank">4</span></td><td><div class="m-fund"><i class="lg " style="background:#8B5CF6">NW</i><span><b>Northwind Flexi Cap Fund</b><small>Northwind Mutual Fund</small></span></div></td><td class="r">16.2%</td><td class="r">18.0%</td><td class="r">19.9%</td><td class="r">0.72%</td><td class="r">25,300</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring w" style="--p:64"><span>64</span></span></td></tr><tr><td class="c"><span class="m-rank n">&ndash;</span></td><td><div class="m-fund"><i class="lg " style="background:#C1272D">SU</i><span><b>Summit Flexi Cap Fund</b><small>Summit Mutual Fund</small></span> <span class="m-warn">Limited data</span></div></td><td class="r">15.8%</td><td class="r">&mdash;</td><td class="r">&mdash;</td><td class="r">&mdash;</td><td class="r">9,040</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring w" style="--p:&mdash;"><span>&mdash;</span></span></td></tr><tr><td class="c"><span class="m-rank n">&ndash;</span></td><td><div class="m-fund"><i class="lg " style="background:#6366F1">OL</i><span><b>Olive Flexi Cap Fund</b><small>Olive Mutual Fund</small></span> <span class="m-warn">Under 3 years</span></div></td><td class="r">9.1%</td><td class="r">&mdash;</td><td class="r">&mdash;</td><td class="r">0.55%</td><td class="r">1,210</td><td class="c"><span class="m-band m">&mdash;</span></td><td class="c"><span class="m-ring w" style="--p:&mdash;"><span>&mdash;</span></span></td></tr></table></div><i class="mn">3</i><div class="m-ch" style="margin-top:8px;margin-bottom:0"><span class="m-note">Returns are CAGR for the Direct plan to 6 Nov 2026 (up to one year: absolute). Past performance may not be indicative of future results. <a style="color:var(--a-postext);font-weight:700">How the score is calculated</a></span><span class="m-seg"><span class="on">1</span><span>2</span><span>&rsaquo;</span></span></div></div></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p>
<ol class="steps"><li><i class="mn">1</i><span><b>Explainer.</b> One SEBI definition in plain words with its source and date, from the content file (Q7).</span></li><li><i class="mn">2</i><span><b>Filters and sort.</b> Fund house, cost and size dropdowns, chips for what is on, and an optional &ldquo;Hide funds I hold&rdquo; (Q5).</span></li><li><i class="mn">3</i><span><b>Table.</b> Same cells as the app: logo, name, percentages, ring. The held badge, the &ldquo;Limited data&rdquo; chip and &ldquo;Under 3 years&rdquo; show how rows with missing data read (Q8). A dash is shown for a missing figure, never a zero. Risk labels exist for equity only.</span></li></ol>
```

### S9 state 2

```html
<div class="m-wrap"><div class="m-app h480"><div class="m-hd" style="margin-bottom:8px"><div><h1>Flexi Cap funds</h1><p>44 funds &middot; Direct plans &middot; prices as of 6 Nov 2026</p></div></div><div class="m-sbox focus nw" style="min-width:100%;padding:8px 11px;font-size:11px;position:relative"><span class="m-sic"></span><span class="st">har<span class="m-car"></span></span><span class="m-x">&times;</span><div class="m-dd left" style="width:100%"><div class="g">On this page</div><div class="r sel"><span class="ic o">&#9776;</span><span class="l">1 of 44 Flexi Cap funds match<small>The list below is filtering as you type</small></span><span class="t go">Enter</span></div><div class="g">Other funds named &ldquo;har&rdquo;</div><div class="r"><i class="lg " style="background:#0F766E">HA</i><span class="l">Harbor Mid Cap Fund<small>Direct &middot; Mid Cap &middot; Harbor Mutual Fund</small></span><span class="t ">open</span></div><div class="r"><i class="lg " style="background:#0F766E">HA</i><span class="l">Harbor Large Cap Fund<small>Direct &middot; Large Cap &middot; Harbor Mutual Fund</small></span><span class="t ">open</span></div><div class="r"><span class="ic o">&#8964;</span><span class="l">See all 9 results</span><span class="t">expand</span></div><div class="g">Fund houses</div><div class="r"><i class="lg " style="background:#0F766E">HA</i><span class="l">Harbor Mutual Fund<small>23 funds</small></span><span class="t ">browse</span></div><div class="foot"><span>&uarr;&darr; move</span><span>Enter open</span><span>Esc close</span></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p></div>
<div>
```

### S9 state 3

```html
<div class="m-wrap"><div class="m-app h480"><div class="m-hd" style="margin-bottom:8px"><div><h1>Flexi Cap funds</h1><p>1 of 44 funds &middot; Direct plans</p></div></div><div class="m-sbox nw" style="min-width:100%;padding:8px 11px;font-size:11px"><span class="m-sic"></span><span class="st">har</span><span class="m-x">&times;</span></div><div style="display:flex;gap:6px;margin:8px 0"><span class="m-fchip">har &times;</span><span class="m-note">Showing 1 of 44. <a style="color:var(--a-postext);font-weight:700">Clear search</a></span></div><div class="m-dd left" style="position:static;width:100%"><div class="r"><i class="lg " style="background:#0F766E">HA</i><span class="l">Harbor Flexi Cap Fund<small>Harbor Mutual Fund &middot; 18.9% 1Y &middot; 0.77% cost</small></span><span class="t ">open</span></div></div><p class="m-note" style="margin-top:8px">No other fund in this category matches. <a style="color:var(--a-postext);font-weight:700">Search all funds for &ldquo;har&rdquo;</a></p></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p></div></div>
  <div class="m-trio">
<div>
```
