# Antigravity packet X3-8: Screener: filter the whole catalogue, applied-filter chips, sortable result table (S5; S8 a empty result)

**READY** (8 Dec 2026), with send conditions. The red tests are merged on `batch/x3` (H3-RT1, merge `8b08ee97`); X3-7 (H3-5), X2-14 (`SortableTable`, `Pagination`, `FilterChips`) and the x2 red tests are merged; `exploreScreenerPageCopy` and `formatCrore` exist; the owner decided every open point on 8 Dec (section 6) and approved the NEW strings. **Send this packet only after (1) X2-19 (`ScoreChip`) and X2-21 (`EmptyFilterResult`, `ListStaleNotice`) are merged into `batch/x3`** (the red tests import all three; today the files do not exist, so the test files cannot even load), **and (2) X3-10 (stock page) is merged**, because that card adds the `rowTestId` prop to `SortableTable` which this card needs for `ex-screen-row` (section 5); this card then makes the second small `SortableTable` edit itself (a per-column `testId` on the header cell, for `ex-screen-col-score`), so the two edits never run in parallel. If this card must go first, it makes both edits and X3-10's allowance is dropped. The backend card X3-2b is **not** a condition: the Risk column is not built in this card (the red tests assert it absent; section 3). **No composition approval is needed: S5 and S8 a are drawn mockups.** The one composed state is the `no_funds` empty state (decided, point 7).

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x3-screen`. Branch: `ag/x3-screen`. New folder and project. Cut from `batch/x3` after X2-19 and X2-21 are merged into it and X3-10 (stock page, with the `SortableTable` `rowTestId` prop) is merged.

## 1. Status and parent
Plan card X3-8 (`Docs/superpowers/plans/2026-12-07-explore-x3-screener-compare-plan.md`, "Antigravity packet cards"), test id prefix `ex-screen-` (X3-7's `ScreenerFilters` already owns `ex-screen-filters` and `ex-screen-filter-*`; the ids in section 5 do not clash). Backend merged on `batch/x3`: X3-1, `GET /explore/funds` (`backend/app/api/explore_screener.py`, `backend/app/services/explore/screener.py`; golden `backend/tests/golden/explore/screener.json`). Foundation: X3-7 (handoff `Docs/orchestration/2026-12-07-explore-h3-5-fe-foundation-handoff.md`). **Out of this card:** the compare tray and its add button (X3-9), the watchlist star (X2-18), the plan-variant expander (X2-20; screener rows carry `variants` after the x2 merge, S5 draws none), the two S5 switches (open point 1), and anything for `held_by_other_members` (S5 draws none).

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S5 | 1 | `Docs/orchestration/explore-mockups/S5/01-flexi-cap-direct-size-and-cost-bounds.html` | `Docs/orchestration/explore-mockups/S5/01-flexi-cap-direct-size-and-cost-bounds.png` | `Docs/orchestration/explore-mockups/S5/01-flexi-cap-direct-size-and-cost-bounds.tree.json` |
| S8 | 1 | `Docs/orchestration/explore-mockups/S8/01-a-empty-filter-result.html` | `Docs/orchestration/explore-mockups/S8/01-a-empty-filter-result.png` | `Docs/orchestration/explore-mockups/S8/01-a-empty-filter-result.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: `/explore/screener` (shell placeholder route from X3-7, id `explore-screener`; Claude flips it live after review). The address keeps the filters under the backend's own names: `category`, `amc`, `plan`, `cost_max`, `size_min`, `ret3y_min`, `risk`, `history_min`, plus `sort`, `dir`, `page`. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY, from **S5 state 1** (the numbered note 1 below says what the filter panel holds): **(1) the page header:** the title `Screener` and the one-line description under it. **(2) the left filter card:** this is the component `ScreenerFilters` from X3-7. Import it and mount it; never rebuild or edit it. This card only loads the Category and Fund house options and wires `value` and `onChange`. **(3) the right card:** (a) its head row, left to right: the match count in bold (`<n> funds match`), the applied-filter chips each with `×`, and, pushed right, the sort control `Sort: 3Y return ▾`; (b) the result table with the columns Fund, 1Y, 3Y, 5Y, Cost, Size (Cr), Risk, Score; each Fund cell is the fund-house logo, the fund name, the fund house on a small second line and, for a fund the family holds, the held badge; (c) under the table the line `Showing 1 to 25 of 112.` and the page control. **From S8 state 1 (empty filter result):** when the answer has no rows, the whole table region is replaced by the X2-21 block `EmptyFilterResult` (`0 funds match`, the two lines and `Reset filters`). Import it; do not rebuild it.

**Hidden regions (the mockup draws them, the backend cannot supply them; build nothing and render nothing, never an empty box):** (a) the two switches `Hide funds I hold` and `Require complete data` (decided 8 Dec, point 1: hidden, the API has no parameter for either; the red tests assert no such switch); (b) the **Risk** column (**not built in this card**: it waits on backend card X3-2b, point 3; the page always passes `showRisk={false}` and `ScreenerTable` renders no Risk header, cell or pill; the red tests assert `ex-screen-col-risk` absent for every fixture, the ranked one included; X3-2b's follow-up adds the column with its own tests); (c) the **Score** column, until a row on the page carries a non-null `score` (ranks and scores are hidden by an Admin flag: point 2). The Score column follows the same rule as the category page (X2-15): the header and the cells exist only when at least one row on the current page has a score (`showScore`); the default fixture has none, `screener_ranked.json` has two.

**Named differences from S5 that are decided, not open:** the Plan control reads `Direct Growth` in the drawing; X3-7 builds it as the `Direct / Regular` segment (the API filters on plan only). The History control reads `More than 3 years`; the API keeps funds with at least that many years of history (`history_min`), and the label is X3-7's `historyValue`. The drawing's page control is numbered segments (`1 2 3 ›`); the foundation `Pagination` is `Previous / Page x of y / Next` and is used unchanged. The `Plan` filter is not an applied chip (S5 draws none for it).

### S5 state 1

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
Screener
Filter the whole catalogue. Funds with a recent price only.
Filters
Reset
Category
Flexi Cap
▾
Plan
Direct Growth
▾
Fund house
Any
▾
Fund size
₹1,000 Cr and above
0
1,00,000 Cr
Expense ratio
up to 1.0%
0%
2.5%
3Y return
15% and above
0%
35%
History
More than 3 years
▾
Risk
Any
▾
Hide funds I hold
Require complete data
112 funds match
Flexi Cap ×
Size ≥ ₹1,000 Cr ×
Cost ≤ 1.0% ×
3Y ≥ 15% ×
Sort: 3Y return ▾
Fund
1Y
3Y
5Y
Cost
Size (Cr)
Risk
Score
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
Showing 1 to 25 of 112.
1
2
3
›
1

Elements:
div.m-wrap |
div.m-app.h600 |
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
div.m-hd |
div |
h1 |
p |
div | display:grid; grid-template-columns:150px minmax(0,1fr); gap:10px; align-items:start
div.m-card.nw | margin:0
div.m-ch |
h3 |
span.m-sub |
div.m-sh |
span |
div.m-flt |
span |
span |
div.m-sh |
span |
div.m-flt |
span |
span |
div.m-sh |
span |
div.m-flt |
span |
span |
div.m-sh |
span |
span |
div.m-rng |
div.m-sh | margin-bottom:6px
span |
span |
div.m-sh |
span |
span |
div.m-rng |
div.m-sh | margin-bottom:6px
span |
span |
div.m-sh |
span |
span |
div.m-rng |
div.m-sh | margin-bottom:6px
span |
span |
div.m-sh |
span |
div.m-flt |
span |
span |
div.m-sh |
span |
div.m-flt |
span |
span |
div.m-chk |
div.m-chk |
div |
div.m-card | margin:0
div.m-ch |
div | display:flex; gap:5px; flex-wrap:wrap; align-items:center
b | font-size:11px
span.m-fchip |
span.m-fchip |
span.m-fchip |
span.m-fchip |
span.m-sub |
div.m-tw |
table.m-t |
tr |
th |
th.r |
th.r |
th.r |
th.r |
th.r |
th.c |
th.c |
tr |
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
div.m-ch | margin:8px 0 0
span.m-note |
span.m-seg |
span.on |
span |
span |
span |
i.mn |

Notes:
1. Filter panel. Category, plan, fund house, size, cost, return, history, risk. “Hide funds I hold” is an option, off by default; “Require complete data” hides rows with gaps (Q8).
```

### S8 state 1

```text
Strings:
0 funds match
No funds match these filters.
Loosen cost or size, or reset the filters.
Reset filters

Elements:
div.m-wrap |
div.m-app.h300 |
div.m-card |
div.m-ch |
h3 |
div | text-align:center; padding:14px 8px
b |
p.m-note | margin-top:4px
p | margin-top:8px
span.m-btn.ol |

Notes:
```

## 4. Every string, verbatim

All strings by key in `exploreCopy.ts` (read-only for you). The numbers, names and dates in the mockup are illustrative: they come from props or the API, never from copy. A string the mockup shows that has no key is reported under "strings flagged NEW" and left out of the code.

**Already in `exploreCopy.ts` and reused:** X3-7's `exploreScreenerCopy` (Filters, Reset, Category, Plan, Fund house, Fund size, Expense ratio, 3Y return, History, Risk, Any, Low, Moderate, High and the four value templates; the filter card is the only user of most of them), `exploreCopy.heldBadge` (`You hold this`), `exploreCopy.variant.direct` and `.regular`, `exploreListCopy` (the pagination words), and the four S8 a strings owned by X2-21's `EmptyFilterResult`.

**Copy keys (done: H3-RT1 added them, each with an exact-match test, in the exported object `exploreScreenerPageCopy` at the end of `exploreCopy.ts`; not a namespace of `exploreCopy`; read the file for the exact text):** `title`, `subline`, `matchCount`, `matchCountOne`, column headers `colFund`, `col1y`, `col3y`, `col5y`, `colCost`, `colSize`, `colRisk` (unused until X3-2b), `colScore`; `sortLabel` ("Sort: {column} ▾"); chip templates `chipSize`, `chipCost`, `chipReturn`, `chipRisk`, `chipHistory` (the category and fund-house chips show the option's own label); `showing`; `removeFilter`; `appliedLabel`; `resultsLabel`; `noFundsTitle`, `noFundsDescription`; the object `sortLabels` (`ret_3y`, `ret_1y`, `ret_5y`, `cost`, `size`, `name`, `score`, in that order; the select offers the first six, plus `score` only when the Score column exists). Placeholders are in braces and filled by the component.

**NEW strings: approved by the owner on 8 Dec as written** (`matchCountOne`, `sortLabels`, `chipRisk`, `chipHistory`, `removeFilter`, `appliedLabel`, `resultsLabel`, `noFundsTitle`, `noFundsDescription`). Nothing in this card is left to flag unless you find a visible string with no key.

**Size helpers (settled):** `formatCrore(value)` exists in `exploreFormat.ts` and takes **crore** (whole crore, Indian grouping, no rupee sign; read-only for you). The chip's `size_min` is already crore as the user typed it: `chipSize` uses `formatCrore(size_min)`. The row's `aum` is **₹ lakh** (decided 8 Dec, point 4), so the Size cell is `formatCrore(lakhToCrore(aum))`, where `lakhToCrore` is a **private function inside `components/ScreenerTable.tsx`** that moves the decimal point two places left on the string (`"9812000.0000"` gives `"98120.000000"`, `"100.0000"` gives `"1.000000"`, null stays null), never `Number` or `parseFloat`; the red tests compute the expected text with the same string shift. Do not add it to `exploreFormat.ts` (forbidden; X3-9 and X3-10 carry the same private helper and Claude folds the three into one shared helper in X3-12).

**Left out on purpose (listed so nothing is a surprise):** `Hide funds I hold`, `Require complete data`, the Risk and Score columns while the data is absent, `Direct Growth` as a plan label, the numbered page segments, and every string of the shell.

## 5. DOM, test ids, buttons, roles

**Files** (under `frontend/src/features/explore/`): new `ScreenerPage.tsx` (default export, no props: the route component; contract `ScreenerPage.props.ts`); new `components/ScreenerTable.tsx` (named export `ScreenerTable`; props exactly `ScreenerTableProps` from `components/ScreenerTable.props.ts`: `{ rows: ScreenerResult["rows"]; sort: SortState; onSort: (next: SortState) => void; showRisk: boolean; showScore: boolean }`; there is **no `ScreenerRow` export**, use `ScreenerResult["rows"]` and its element type `ScreenerResult["rows"][number]`; `SortState` is exported by `SortableTable.tsx`); new `components/AppliedFilters.tsx` (named export `AppliedFilters`; props exactly `AppliedFiltersProps` from `components/AppliedFilters.props.ts`: `{ values: ScreenerFilterValues; categories: readonly { value: string; label: string }[]; amcs: readonly { value: string; label: string }[]; total: number | null; onChange: (next: ScreenerFilterValues) => void }`; renders the match count and the chips). `ScreenerTable` is built on `SortableTable` and passes `rowTestId="ex-screen-row"` (the optional prop X3-10 adds; without it the rows carry `ex-table-row-{key}` and the tests cannot find them), `ariaLabel={resultsLabel}`, and wraps the table in an element with `data-testid="ex-screen-table"`.

**`SortableTable` edit (this card, allowed in section 11).** The Score header must carry `ex-screen-col-score`, and `SortableTable` has no hook for a header id (`SortableColumn.label` is a plain string). Add one optional field to `SortableColumn<T>`: `testId?: string`, rendered as `data-testid` on that column's `th` (absent when not given). Nothing else in the file changes: no default changes, every existing id (`ex-table`, `ex-table-sort-*`, `ex-table-row-*`, `ex-table-empty`) and the `rowTestId` prop from X3-10 stay as they are, so `components/SortableTable.test.tsx` and the X2 tables stay green (run it with the explore tests). The Score column passes `testId: "ex-screen-col-score"`.

**The page.** (1) *Address to values.* A private function inside `ScreenerPage.tsx` reads the address into a `ScreenerFilterValues` plus `sort`, `dir`, `page`. It never trusts the address: `plan` other than `direct` or `regular` gives `direct`; `risk` outside `low`, `moderate`, `high` gives null; `cost_max`, `size_min`, `ret3y_min` are kept only when they match `^\d+(\.\d+)?$` (kept as the typed string, no float arithmetic), otherwise null; `history_min` is kept only when it is one of `SCREENER_HISTORY_YEARS`; `sort` outside the allow-list below gives `ret_3y`; `dir` other than `asc` gives `desc`; `page` below 1 or not a whole number gives 1. (2) *Values to address.* Only values that differ from the defaults are written (`plan` `direct`, `sort` `ret_3y`, `dir` `desc`, `page` 1 and every null filter are left out). A change of any filter, of the sort or of the direction resets `page` to 1 and replaces the history entry; a change of page adds one. (3) *Fetch.* `getScreener(toScreenerQuery(values, { sort, dir, page, size: 25 }), signal)` after a 300 ms `useDebouncedValue` of the query (sliders fire on every step); the previous request is aborted. `size` is always 25 (the API allows 25 to 50). The page never sends `scope` (the server default `family` applies; if the red tests say otherwise, follow them and report). The first request is exactly, for the address `?category=flexi_cap&cost_max=1.0`: `/explore/funds?category=flexi_cap&plan=direct&cost_max=1.0&sort=ret_3y&dir=desc&page=1&size=25` (the order is the contract's: category, amc, plan, cost_max, size_min, ret3y_min, risk, history_min, sort, dir, page, size). (4) *Filter options.* `getCategories()` gives the Category options (`rows`: value `key`, label `name`; the name is already short, e.g. `Flexi Cap`) and `getAmcs()` the Fund house options (`rows`: value `key`, label `name`), both through the cached GET. If either call fails the matching select holds only `Any` and the page works; no error block for it. (5) *Result.* While a new answer is pending the previous table stays, with `aria-busy="true"` on the right card; the very first load shows the X1 `SectionState` skeleton in the table region. A failed request (including a 422) shows `SectionState`'s error with retry in the table region only; the filter card stays usable.

**Sort control and headers.** A native `select` labelled with `sortLabel`, options from the allow-list `name, ret_1y, ret_3y, ret_5y, cost, size`, plus `score` only when the Score column exists (the API answers 422 for `sort=score` while the flag is off). The API also accepts `rank`, `risk_adjusted` and `volatility`; S5 draws none of them, so none is offered. The sortable headers are the `SortableTable` buttons (Fund, 1Y, 3Y, 5Y, Cost, Size (Cr); Risk and Score are not sortable headers). First click descending for returns, size and score, ascending for name and cost; a second click flips. The select and the headers write the same `sort` and `dir`.

**Applied chips** come from the address values, not from the response's `applied_filters` (which names the filters the server applied and is used only by a test): category (option label), fund house (option label), `chipSize` (`formatCrore(size_min)`), `chipCost` (`formatPercent(cost_max, { digits: 1 })` without the sign), `chipReturn` (`formatPercent(ret3y_min, { digits: 0 })` without the sign), `chipRisk`, `chipHistory`; in that order; `plan` is not a chip. A chip is a button; pressing it sets that one filter to null (a complete new `ScreenerFilterValues`, the others untouched) and resets the page. Focus after a removal goes to the next chip's button, or to the count element (`tabIndex={-1}`) when none is left. The count reads `matchCount` (`matchCountOne` for exactly one) from the answer's `total`; while the first answer is pending the count is empty.

**Table cells.** Fund: `SchemeLogo` (`@/components/SchemeLogo`; `amcName`, `schemeName`), the name as a link (`ex-screen-row-link`) to `paths.explore.fund(scheme_id)`, `amc_name` on a small second line, then `HeldBadge` (`ex-held-badge`) when `held`. 1Y, 3Y, 5Y: `formatPercent(value, { digits: 1 })`. Cost: `formatPercent(ter, { digits: 2 })`. Size: `formatCrore(lakhToCrore(aum))` (section 4). Risk: not built (section 3). Score (only when `showScore`): X2-19's `ScoreChip` (`ex-score-chip`) with `score` and `visible`. A missing figure is a dash, **never a zero**. Rows come in the API's order; the page never re-sorts. Cell order: Fund, 1Y, 3Y, 5Y, Cost, Size (Cr), then Score when shown (the tests read cells by index).

**Below the table.** `showing` with `from = (page - 1) * size + 1`, `to = from + rows.length - 1`, `total`; then the foundation `Pagination` with `pages = ceil(total / size)` (it renders nothing for one page). `ListStaleNotice` (X2-21) above the table with `stale` and `as_of` when the answer says `stale`.

**Empty answers.** `total` 0 and `hint` `loosen_filters` (filters are set): `EmptyFilterResult` with `onReset` that sets the values to `DEFAULT_SCREENER_FILTERS`, resets the page and moves focus to the first filter control (`ex-screen-filter-category`). `total` 0 and `hint` `no_funds` (no filter is set, so the catalogue itself has nothing): the foundation `EmptyState` with the two NEW strings and no button.

**API contract.** `GET /explore/funds` returns `{ as_of, computed_at, category, plan, stale, rows, total, page, size, hint, applied_filters }`; `hint` is `loosen_filters`, `no_funds` or `null`; a row is the shared list row (`scheme_id, name, amc_name, category_key, plan_type, option_kind, nav, nav_date, ret_1y, ret_3y, ret_5y, aum, ter, sharpe_3y, rank, score, held, held_by_other_members, data_flags`, and after the x2 merge `holdings_as_of, risk_band, risk_tone, variants`). Decimals are strings in **percent points** (`"ret_3y": "15.000000"` is 15 percent). `aum` is the stored size in **₹ lakh** (decided 8 Dec, open point 4). `rank` and `score` are `null` while their Admin flags are off (`explore.rank_visible.screener`, `explore.score_visible`); there is no flag-on golden. The server answers 422 for a bad sort, risk, history or range. **A missing field: stop and report.**

**Test ids** (the ones the red tests read are marked *): `ex-screen-page`, `ex-screen-title`*, `ex-screen-subtitle`*, `ex-screen-count`*, `ex-screen-chips`*, `ex-screen-chip`* (each chip), `ex-screen-chip-remove`*, `ex-screen-sort`*, `ex-screen-table`* (wrapper of the table), `ex-screen-row`* (one per fund, through `rowTestId`), `ex-screen-row-link`*, `ex-screen-col-score`* (the Score header), `ex-screen-col-risk` (must not exist in this card), `ex-screen-showing`*, `ex-screen-pagination`*, `ex-screen-empty`*, `ex-screen-nofunds`*, `ex-screen-stale`*, `ex-screen-error`*, `ex-screen-loading`*. The filter card keeps X3-7's `ex-screen-filters` and `ex-screen-filter-*`; the held badge is `ex-held-badge`; the score chip `ex-score-chip`; the pager keeps `ex-pagination-*`; the table keeps `SortableTable`'s `ex-table` and `ex-table-sort-*` ids.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| default | `fixtures/screener.json` (golden copy: 2 rows, `hint` null, `rank` and `score` null) with the address `?category=flexi_cap&cost_max=1.0` | title, description, filter card, `2 funds match`, chips `Flexi Cap ×` and `Cost ≤ 1.0% ×`, two rows, no Risk or Score column | S5 |
| many rows | the golden patched to `total: 112`, `size: 25`, `page: 1` (inside the test) | `Showing 1 to 25 of 112.` and `Page 1 of 5` | S5 |
| page 2 | `?page=2` and `page: 2` in the answer | the request has `page=2`; `Showing 26 to 50 of 112.`; the address keeps `page=2` | S5 |
| all four sliders | `?size_min=1000&cost_max=1.0&ret3y_min=15&history_min=3` | chips `Size ≥ ₹1,000 Cr ×`, `Cost ≤ 1.0% ×`, `3Y ≥ 15% ×`, `History: <label> ×`; the request carries the four values as typed | S5 |
| filter changed | `ScreenerFilters` calls `onChange` | address replaced, page reset to 1, one request after 300 ms | none |
| chip removed | press `×` on a chip | that filter is null in the next request, the others stay | none |
| sort by select | choose `Cost` | `sort=cost&dir=asc` in the address and the request | S5 |
| sort by header | click the `3Y` header twice | `dir=desc` then `dir=asc`; `aria-sort` follows | S5 |
| held fund | a row with `held: true` | `HeldBadge` after the name | S5 row 1 |
| missing figure | a row with `ret_3y` null | `—` in that cell, never `0` | none |
| score on | `fixtures/screener_ranked.json` (hand-written to the golden shape, `score` set on both rows) | the Score column (`ex-screen-col-score`) and two `ScoreChip`s appear; the sort select offers `Score`; **no Risk column** (waits on X3-2b) | S5 |
| stale | `stale: true` | X2-21 `ListStaleNotice` above the table; the table stays usable | S8 b |
| empty, filters set | `fixtures/screener_empty.json` (`total: 0`, `rows: []`, `hint: "loosen_filters"`, `applied_filters: ["category", "cost_max"]`) | X2-21 `EmptyFilterResult`; no table, no pagination | S8 a |
| reset from empty | press `Reset filters` | values become the defaults, request without filters, focus on the Category select | S8 a |
| empty, no filters | `screener_empty.json` with `hint: "no_funds"` | `EmptyState` with the two NEW strings | none |
| loading, first | request pending, no earlier answer | `SectionState` skeleton in the table region; header and filter card shown | none |
| loading, later | request pending, an earlier answer exists | the earlier table stays; `aria-busy="true"` on the right card | none |
| failed | request rejects or answers 422 | `SectionState` error with retry in the table region; filters stay usable | none |
| options fail | `getCategories` or `getAmcs` rejects | that select holds only `Any`; the page works | none |
| bad address | `?plan=other&risk=extreme&history_min=7&sort=bogus&page=0` | read as the defaults; the request is the default request | none |

**Owner decisions of 8 Dec** (all decided; nothing stays open for this card):

1. **The two switches `Hide funds I hold` and `Require complete data` (S5 note 1, Q8).** Decided 8 Dec: hidden; neither is built (no API parameter; a client-side filter would break the count and the paging). `Hide funds I hold` later is one backend parameter plus one switch in a small follow-up packet.
2. **Score column.** Decided 8 Dec (recommendation accepted): built, shown only when a row on the page has a score; the default fixture and the live app show none.
3. **Risk column.** Decided 8 Dec: a small backend card **X3-2b** passes the sibling data to `_decorate` so the screener rows carry `risk_band` and `risk_tone` like the category lists. **Not built in this card**: the red tests assert the column absent for every fixture; after X3-2b merges, a small follow-up (red tests first) adds the Risk header, the toned pill and the `showRisk` rule.
4. **Fund size unit.** Decided 8 Dec (Claude, against the backend and the live AMFI feed): `aum` is **₹ lakh**. (a) The Size cell is `formatCrore(lakhToCrore(aum))` (section 4). (b) `size_min` stays crore in the address, the chip and the request; the backend card X3-2b multiplies it by 100 before comparing with `aum` (owner, 8 Dec, later). This card does neither conversion on the request.
5. **Both sort controls.** Decided 8 Dec (recommendation accepted): both, writing the same sort.
6. **Wording of `History`.** Decided 8 Dec (recommendation accepted): X3-7's label kept; the one-year step reads `More than 1 year`.
7. **`no_funds` empty state.** Decided 8 Dec (recommendation accepted): composed from the foundation `EmptyState` with the two NEW strings.
8. **The page control.** Decided 8 Dec (recommendation accepted): the foundation `Pagination` unchanged; the named difference is reported.

The NEW strings of section 4 were approved by the owner on 8 Dec (later) as written.

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (boxes below): a two-column grid under the title, the filter card 150 px wide in the drawing (the live column takes the width `ScreenerFilters` needs; the results card takes the rest, with a gap of `--space-3`). The results card head row holds the count, chips and sort on one line (chips wrap); the table's numeric columns are right-aligned, Risk and Score centred; Fund takes the free width. The Risk pill is a small rounded pill (`m-band`); the applied chips are the soft pill (`m-fchip` look: `--pos-bg` and `--pos-text`, the same look as the held badge). The `m-ring` in the Score column is X2-19's `ScoreChip`. Read the exact boxes below; at 1280 and 1536 the Fund column flexes and the other columns keep their widths.

### S5 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 652 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h600 | 16 | 42 | 1408 | 652 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 335 | 178 | 1072 | 215 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-tw | 351 | 217 | 1040 | 131 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-t | 351 | 217 | 1040 | 131 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-side | 33 | 59 | 132 | 618 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card nw | 175 | 178 | 150 | 483 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-hd | 175 | 116 | 1232 | 52 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| steps | 16 | 743 | 582 | 50 | 13.5px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 351 | 356 | 1040 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 700 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 351 | 192 | 1040 | 17 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 357 | 241 | 437 | 27 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 357 | 279 | 437 | 27 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 357 | 316 | 437 | 27 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 68 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| r | 1106 | 236 | 117 | 38 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 1106 | 273 | 117 | 38 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 1106 | 311 | 117 | 37 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 1223 | 236 | 92 | 38 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 1223 | 273 | 92 | 38 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 1223 | 311 | 92 | 37 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-flt | 191 | 230 | 118 | 26 | 10px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 10px |
| m-flt | 191 | 279 | 118 | 26 | 10px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 10px |
| m-flt | 191 | 327 | 118 | 26 | 10px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 10px |
| m-flt | 191 | 527 | 118 | 26 | 10px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 10px |

### S8 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 300 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h300 | 16 | 42 | 1408 | 300 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 33 | 59 | 1374 | 147 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 49 | 73 | 1342 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 348 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-btn ol | 265 | 151 | 80 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |

## 9. Accessibility and keyboard

Every control is a real button, link or native form control with a visible label or `aria-label`; focus ring is the live token `--ui-focus`; the tab order follows the visual order (filter card, count and chips, sort, table, pagination); reduced motion removes transitions; contrast comes from the tokens. The count is a `role="status"` element so a change in the number of matches is announced. The chip group has the accessible name `appliedLabel`; each chip's remove button is named `removeFilter` with the chip's own text. The table is a real `table` named `resultsLabel` with `th scope="col"`; sortable headers are buttons announcing `aria-sort`; each fund name is a link whose accessible name is the fund name; The sort select has a visible label (`sortLabel`) bound to it. A region whose data is unavailable renders its state component, never an empty box. After `Reset filters` focus moves to the first filter control.

## 10. Red tests and fixtures

Red tests (Codex, handoff H3-RT1 `Docs/orchestration/2026-12-07-explore-h3-rt1-screener-compare-tests-handoff.md`; **merged on `batch/x3`**, commit `0233762c`, merge `8b08ee97`; all under `frontend/src/features/explore/`): `ScreenerPage.test.tsx` (one case per row of section 6 plus the request-URL and debounce proofs), `components/ScreenerTable.test.tsx`, `components/AppliedFilters.test.tsx`, `fixtures/screenerVariants.test.ts` (schema check of the two hand-written fixtures), and the `exploreScreenerPageCopy` cases of `exploreCopy.test.ts`. Prop contracts (read-only): `ScreenerPage.props.ts`, `components/ScreenerTable.props.ts`, `components/AppliedFilters.props.ts`. Fixtures: `fixtures/screener.json` (X3-7's byte copy of the golden), `fixtures/screener_ranked.json` (hand-written, scores set; schema-checked), `fixtures/screener_empty.json` (two `hint` variants patched in the test), `fixtures/categories.json` and `fixtures/amcs.json` for the options. Pagination and stale cases patch the golden inside the test. Named proofs: no `ex-screen-col-risk` for any fixture; no `ex-screen-col-score`, no `ex-score-chip` and no `Score` option for the default fixture, all three present for the ranked fixture; no switch named `Hide funds I hold` or `Require complete data`; a dash and never `0` for a null figure; Size cells equal `formatCrore` of the lakh-to-crore string shift; the exact first request for `?category=flexi_cap&cost_max=1.0` with `size=25` and no `scope`; a filter change, a chip removal and a sort change each reset `page` to 1 while a page change keeps the filters; the address keeps only non-default values; a bad address is read as the defaults; `Reset filters` restores the default request and focuses `ex-screen-filter-category`; one settled request per change after 300 ms (fake timers); the chip-focus order after a removal. `ScreenerPage.test.tsx` imports `EmptyFilterResult`, `ListStaleNotice` and `ScoreChip` from their X2 files (hence the send condition). No literal colour in any test.

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/explore/ScreenerPage.tsx`, `frontend/src/features/explore/components/ScreenerTable.tsx`, `frontend/src/features/explore/components/AppliedFilters.tsx`. Allowed to edit: `frontend/src/features/explore/components/SortableTable.tsx` (only the optional `SortableColumn.testId` field on the header cell, section 5). Allowed: only the files named in this section. Forbidden: everything else, in particular **every red-test file and every `*.props.ts` contract** (`ScreenerPage.test.tsx`, `components/ScreenerTable.test.tsx`, `components/AppliedFilters.test.tsx`, `fixtures/screenerVariants.test.ts`, `exploreCopy.test.ts`, `ScreenerPage.props.ts`, `components/ScreenerTable.props.ts`, `components/AppliedFilters.props.ts`), `backend/**`, `frontend/src/shell/**` (Claude flips the route live after review and, in the integration step X3-12, mounts the pieces that live inside other cards' files), `frontend/src/features/individual-fund/**` (read it, import from it, never edit it), `frontend/src/features/mutual-funds/**` (the held-funds `ComparePage` lives there: never touch it), `exploreCopy.ts`, `types.ts`, `api.ts`, `exploreFormat.ts`, `compareIds.ts`, `useCompareTray.ts`, `screenerFilters.ts`, `whatIfLink.ts`, `components/ScreenerFilters.tsx`, `components/TryInWhatIfLink.tsx`, `useExploreSection.ts` and the other Codex foundation files (read-only: a string, type, api method or helper you need and cannot find is reported, not added), the components of X2-14 (`Pagination`, `FilterChips`: import them, never edit them; `SortableTable.tsx` only for the one optional column field `testId` of section 5, nothing else; `rowTestId` comes from X3-10), the fixtures, and any existing screen. A file you need outside the list is reported, not edited. Also forbidden (import only): `components/EmptyFilterResult.tsx`, `ListStaleNotice.tsx`, `ScoreChip.tsx`, `StaleNotice.tsx`, `EmptyState.tsx`, `SectionUnavailable.tsx`, `HeldBadge.tsx`.

## 12. Commands

Only `wave-fe-check.sh ag-explore-x3-screen test src/features/explore`, `types`, `lint src/features/explore`, and `build` at the end. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X3-8
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x3-screen (branch ag/x3-screen, cut from batch/x3). Read this packet top to bottom, then the red tests listed in section 10 (they are already on your branch; never edit them or any *.props.ts file). Show the tests failing, build only the allowed files until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. Build only the regions named in section 3; the Risk column and the two switches are not built; the mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only. Every visible string comes from exploreScreenerPageCopy, exploreScreenerCopy, exploreListCopy or exploreCopy by key. Money is never added on the client and never parsed as a float. Mobile is not touched.
```

## Appendix A. Reference markup (verbatim, light)

### S5 state 1

```html
<div class="m-wrap"><div class="m-app h600"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-hd"><div><h1>Screener</h1><p>Filter the whole catalogue. Funds with a recent price only.</p></div></div><div style="display:grid;grid-template-columns:150px minmax(0,1fr);gap:10px;align-items:start"><div class="m-card nw" style="margin:0"><div class="m-ch"><h3>Filters</h3><span class="m-sub">Reset</span></div><div class="m-sh"><span>Category</span></div><div class="m-flt"><span>Flexi Cap</span><span>&#9662;</span></div><div class="m-sh"><span>Plan</span></div><div class="m-flt"><span>Direct Growth</span><span>&#9662;</span></div><div class="m-sh"><span>Fund house</span></div><div class="m-flt"><span>Any</span><span>&#9662;</span></div><div class="m-sh"><span>Fund size</span><span>&#8377;1,000 Cr and above</span></div><div class="m-rng"><i style="left:22%;right:0"></i><u style="left:22%"></u><u style="right:0"></u></div><div class="m-sh" style="margin-bottom:6px"><span>0</span><span>1,00,000 Cr</span></div><div class="m-sh"><span>Expense ratio</span><span>up to 1.0%</span></div><div class="m-rng"><i style="left:0;right:50%"></i><u style="left:0"></u><u style="right:50%"></u></div><div class="m-sh" style="margin-bottom:6px"><span>0%</span><span>2.5%</span></div><div class="m-sh"><span>3Y return</span><span>15% and above</span></div><div class="m-rng"><i style="left:45%;right:0"></i><u style="left:45%"></u><u style="right:0"></u></div><div class="m-sh" style="margin-bottom:6px"><span>0%</span><span>35%</span></div><div class="m-sh"><span>History</span></div><div class="m-flt"><span>More than 3 years</span><span>&#9662;</span></div><div class="m-sh"><span>Risk</span></div><div class="m-flt"><span>Any</span><span>&#9662;</span></div><div class="m-chk"><i></i>Hide funds I hold</div><div class="m-chk"><i class="on"></i>Require complete data</div></div><div><div class="m-card" style="margin:0"><div class="m-ch"><div style="display:flex;gap:5px;flex-wrap:wrap;align-items:center"><b style="font-size:11px">112 funds match</b><span class="m-fchip">Flexi Cap &times;</span><span class="m-fchip">Size &ge; &#8377;1,000 Cr &times;</span><span class="m-fchip">Cost &le; 1.0% &times;</span><span class="m-fchip">3Y &ge; 15% &times;</span></div><span class="m-sub">Sort: 3Y return &#9662;</span></div><div class="m-tw"><table class="m-t"><tr><th>Fund</th><th class="r">1Y</th><th class="r">3Y</th><th class="r">5Y</th><th class="r">Cost</th><th class="r">Size (Cr)</th><th class="c">Risk</th><th class="c">Score</th></tr><tr><td><div class="m-fund"><i class="lg " style="background:#2563EB">ME</i><span><b>Meridian Flexi Cap Fund</b><small>Meridian Mutual Fund</small></span> <span class="m-fchip">You hold this</span></div></td><td class="r">21.4%</td><td class="r">22.1%</td><td class="r">24.0%</td><td class="r">0.63%</td><td class="r">98,120</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring " style="--p:78"><span>78</span></span></td></tr><tr><td><div class="m-fund"><i class="lg " style="background:#D97706">HA</i><span><b>Harbor Flexi Cap Fund</b><small>Harbor Mutual Fund</small></span></div></td><td class="r">18.9%</td><td class="r">20.4%</td><td class="r">22.3%</td><td class="r">0.77%</td><td class="r">67,210</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring " style="--p:71"><span>71</span></span></td></tr><tr><td><div class="m-fund"><i class="lg " style="background:#0D9488">CE</i><span><b>Cedar Flexi Cap Fund</b><small>Cedar Mutual Fund</small></span></div></td><td class="r">17.5%</td><td class="r">19.8%</td><td class="r">21.0%</td><td class="r">0.71%</td><td class="r">41,880</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring w" style="--p:66"><span>66</span></span></td></tr></table></div><div class="m-ch" style="margin:8px 0 0"><span class="m-note">Showing 1 to 25 of 112.</span><span class="m-seg"><span class="on">1</span><span>2</span><span>3</span><span>&rsaquo;</span></span></div></div></div></div><i class="mn">1</i></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p>
<ol class="steps"><li><i class="mn">1</i><span><b>Filter panel.</b> Category, plan, fund house, size, cost, return, history, risk. &ldquo;Hide funds I hold&rdquo; is an option, off by default; &ldquo;Require complete data&rdquo; hides rows with gaps (Q8).</span></li></ol>
```

### S8 state 1

```html
<div class="m-wrap"><div class="m-app h300"><div class="m-card"><div class="m-ch"><h3>0 funds match</h3></div><div style="text-align:center;padding:14px 8px"><b>No funds match these filters.</b><p class="m-note" style="margin-top:4px">Loosen cost or size, or reset the filters.</p><p style="margin-top:8px"><span class="m-btn ol">Reset filters</span></p></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p></div><div>
```
