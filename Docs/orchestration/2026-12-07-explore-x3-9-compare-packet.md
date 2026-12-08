# Antigravity packet X3-9: Compare funds: up to three side by side, add-a-fund search, compare tray strip (S6; S9 d; S23 tray strip only)

**DRAFT** (8 Dec 2026). Not ready to send. It needs (1) X3-7 merged (`useCompareTray`, `compareIds.ts` with `parseCompareIds` and `COMPARE_MAX`, `getCompare`, the types `CompareResult`, `CompareFund`, `PairOverlap`, the path builder `paths.explore.compare(ids)`, the route `explore-compare.route.tsx`, `fixtures/compare.json`), (2) the X1 pieces it imports merged (`FundSearchBox.css` look, `searchFunds`, `SectionUnavailable`, `EmptyState`, `HeldBadge`), (3) X2-14 merged, (4) the X3 red tests (handoff **H3-RT1**, branch `batch/x3-rt1`, not yet written), (5) Claude's copy-key request in section 4 done, (6) the backend card **X3-2b** for the rows `Top 10 weight` and `Manager, since` (decided 8 Dec, open point 1; until it merges those two rows stay hidden), and (7) the owner's answer on the points still open in section 6: **the composed `Compare` toggle (open point 3, OD-5)** and the add-box Enter hint (open point 5). Decided 8 Dec: the tray limit is 3; the two missing rows come from X3-2b. S6, S9 d and the S23 tray strip are drawn.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x3-compare`. Branch: `ag/x3-compare`. New folder and project. Cut from `batch/x3 once X3-7 (handoff H3-5, branch batch/x3-fe) is merged, X1-15, X1-21 and X2-14 are merged and the X3 red tests exist`.

## 1. Status and parent
Plan card X3-9 (`Docs/superpowers/plans/2026-12-07-explore-x3-screener-compare-plan.md`, "Antigravity packet cards"), test id prefix `ex-compare-`. Backend merged on `batch/x3`: X3-2, `GET /explore/compare?ids=a,b,c` (`backend/app/api/explore_compare.py`, `backend/app/services/explore/compare.py`; golden `backend/tests/golden/explore/compare.json`). Foundation: X3-7 (the compare tray state and the compare path builder). **Naming:** the page is `FundComparePage`; `ComparePage` already exists for the held-funds overlap compare and must not be touched. **Out of this card (packet standard):** from S23 everything except the tray strip (the watchlist button belongs to X2-18; `Download PDF report`, `Month: Oct 2026`, `Ask about this fund` and the numbered notes are never built); mounting the tray strip and the toggle on list pages and the fund page (those files belong to other cards; Claude mounts them in the integration step X3-12, as the watchlist star is mounted in X2-22); the `Try in What-If` link (X3-7).

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S6 | 1 | `Docs/orchestration/explore-mockups/S6/01-three-funds.html` | `Docs/orchestration/explore-mockups/S6/01-three-funds.png` | `Docs/orchestration/explore-mockups/S6/01-three-funds.tree.json` |
| S9 | 4 | `Docs/orchestration/explore-mockups/S9/04-d-compare-add-a-fund.html` | `Docs/orchestration/explore-mockups/S9/04-d-compare-add-a-fund.png` | `Docs/orchestration/explore-mockups/S9/04-d-compare-add-a-fund.tree.json` |
| S23 | 1 | `Docs/orchestration/explore-mockups/S23/01-watchlist-compare-tray-month-picker-report-a.html` | `Docs/orchestration/explore-mockups/S23/01-watchlist-compare-tray-month-picker-report-a.png` | `Docs/orchestration/explore-mockups/S23/01-watchlist-compare-tray-month-picker-report-a.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: `/explore/compare` (shell placeholder route from X3-7, id `explore-compare`; Claude flips it live after review). **The funds are in the address:** `?ids=a,b,c` (up to three, order = column order), so the page can be shared. The tray strip is not a route: it is a component Claude mounts at the top of the Explore list pages and the fund page. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY: **S6 state 1, the whole page body below the shell:** the title `Compare funds`, its one-line description, the button `+ Add a fund`, and one card holding the comparison table: a header row of up to three fund columns (fund-house logo, fund name, fund house, and `× remove`), then these rows in this order: `Plan, category`; `1Y / 3Y / 5Y`; `3Y return` (a bar per fund); `Volatility, 3Y`; `Max drawdown, 3Y`; `Expense ratio`; `Fund size`; `Overlap with each other` (one cell across all fund columns); `Overlap with your portfolio`; `You hold`; and the small note under the card. The two overlap rows are tinted (the drawing's `hl` rows). **S9 state 4 ("Add a fund"):** pressing `+ Add a fund` opens the search box and its dropdown, the same dropdown as the Explore search with rows that say `Added` or `Add` instead of opening the fund: the typed text and its `×`, the group heading `Funds`, up to a handful of rows (logo, name, `<plan> · <category>`, then `Added` for a fund already in the comparison or `Add`), and the footer hints. **S23, ONLY the tray strip:** one card with the heading `Compare tray`, the count (`<n> of 3`), one dark pill per fund in the tray (`<fund name> ×`, the × removes it) and the green button `Compare side by side →`.

**Hidden regions (the mockup draws them, the compare answer cannot supply them; build nothing and render nothing, never an empty row):** the rows **`Top 10 weight`** and **`Manager, since`** (**waiting on backend card X3-2b**, decided 8 Dec, open point 1: hidden until X3-2b adds `top10_weight`, `manager_name` and `manager_since` to the compare answer; then one edit un-hides them). **Do NOT build from S23:** `Watchlist and report`, `★ In your watchlist`, `↓ Download PDF report`, `Month: Oct 2026`, `Ask about this fund`, the sample question and answer, the numbered notes 1 to 3. **Composed, owner approval still pending (open point 3, not yet put to the owner):** the `Compare` toggle button that puts a fund into the tray (no mockup draws it; without it nothing can fill the tray).

**Named differences, decided:** the tray limit is **3**, not S23's `3 of 5` (decision Q25 B, confirmed by the owner 8 Dec; the strip says `<n> of 3`); the drawing's pair labels use the first word of each fund (`Meridian–Harbor`), the API gives no short name, so pairs are labelled with the full fund names (open point 4); the formatter prints a negative as a hyphen-minus (`-14.2%`), the drawing uses a true minus sign; the 3Y bar scale is not given by the drawing (open point 6).

### S6 state 1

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
Compare funds
Up to three funds, side by side. The funds are in the address, so you can share it.
+ Add a fund
ME
Meridian Flexi Cap Fund
Meridian Mutual Fund
× remove
HA
Harbor Flexi Cap Fund
Harbor Mutual Fund
× remove
CE
Cedar Flexi Cap Fund
Cedar Mutual Fund
× remove
Plan, category
Direct, Flexi Cap
Direct, Flexi Cap
Direct, Flexi Cap
1Y / 3Y / 5Y
21.4 / 22.1 / 24.0%
18.9 / 20.4 / 22.3%
17.5 / 19.8 / 21.0%
3Y return
Volatility, 3Y
13.1%
14.8%
15.2%
Max drawdown, 3Y
−14.2%
−18.0%
−19.1%
Expense ratio
0.63%
0.77%
0.71%
Fund size
₹98,120 Cr
₹67,210 Cr
₹41,880 Cr
Top 10 weight
46%
52%
41%
Manager, since
Example Manager, 2019
Not available yet
Demo Manager, 2021
Overlap with each other
Meridian–Harbor 31% · Meridian–Cedar 22% · Harbor–Cedar 38%
Overlap with your portfolio
18%
41%
12%
You hold
Yes
No
No
Direct plans, to 6 Nov 2026. Past performance may not be indicative of future results. Overlap is by stock, from holdings files as of 30 Sep and 31 Oct 2026.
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
span.m-btn.ol |
div.m-card.nw |
div.m-tw |
table.m-t | min-width:420px
tr |
th.c |
div | display:flex; flex-direction:column; align-items:center; gap:3px
i.lg | background:#2563EB
b | font-size:10px
small | color:var(--a-mut); font-weight:500
span.m-note |
th.c |
div | display:flex; flex-direction:column; align-items:center; gap:3px
i.lg | background:#D97706
b | font-size:10px
small | color:var(--a-mut); font-weight:500
span.m-note |
th.c |
div | display:flex; flex-direction:column; align-items:center; gap:3px
i.lg | background:#0D9488
b | font-size:10px
small | color:var(--a-mut); font-weight:500
span.m-note |
tr |
td |
td.c |
td.c |
td.c |
tr |
td |
td.c |
td.c |
td.c |
tr |
td |
div.m-bar |
div.m-bar |
div.m-bar |
tr |
td |
td.c |
td.c |
td.c |
tr |
td |
td.c |
td.c |
td.c |
tr |
td |
td.c |
td.c |
td.c |
tr |
td |
td.c |
td.c |
td.c |
tr |
td |
td.c |
td.c |
td.c |
tr |
td |
td.c |
td.c |
td.c |
tr.hl |
td |
td.c |
tr.hl |
td |
td.c |
td.c |
td.c |
tr |
td |
td.c |
span.m-fchip |
td.c |
td.c |
p.m-note | margin-top:6px
i.mn |

Notes:
1. The rows that matter to Q1. Overlap between the chosen funds, overlap with the family’s portfolio, and whether the family holds each one. The last two need phase 2.
```

### S9 state 4

```text
Strings:
Compare funds
Up to three funds, side by side.
mer
×
Funds
ME
Meridian Flexi Cap Fund
Direct · Flexi Cap
Added
ME
Meridian Large Cap Fund
Direct · Large Cap
Add
ME
Meridian Midcap Opportunities
Direct · Mid Cap
Add
ME
Meridian Tax Saver (ELSS)
Direct · ELSS
Add
↑↓ move
Enter open
Esc close

Elements:
div.m-wrap |
div.m-app.h420 |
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
div.r |
i.lg | background:#2563EB
span.l |
small |
span.t |
div.r.sel |
i.lg | background:#2563EB
span.l |
small |
span.t.go |
div.r |
i.lg | background:#2563EB
span.l |
small |
span.t |
div.r |
i.lg | background:#2563EB
span.l |
small |
span.t |
div.foot |
span |
span |
span |

Notes:
```

### S23 state 1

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
Compare tray
3 of 5
Meridian Flexi Cap ×
Harbor Flexi Cap ×
Cedar Flexi Cap ×
Compare side by side →
1
Watchlist and report
★ In your watchlist
↓ Download PDF report
Month: Oct 2026 ▾
The report carries the standard risk disclaimer, the date of every figure and the same numbers as the page.
2
Ask about this fund
facts only, with sources
Has small-cap exposure increased?
WHAT THE DATA SHOWS
Small cap rose from 10% (May) to 14% (Oct 2026). Source: monthly portfolios, as of 31 Oct 2026.
HOW TO READ IT
A larger share in smaller companies can make the fund’s price move more. Not a suggestion.
3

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
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div | display:flex; gap:6px; flex-wrap:wrap
span.m-pill.on |
span.m-pill.on |
span.m-pill.on |
span.m-btn |
i.mn |
div.m-two | grid-template-columns:1fr 1fr; margin-top:10px
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div | display:flex; gap:6px; flex-wrap:wrap
span.m-btn.ol |
span.m-btn.ol |
span.m-sel |
p.m-note | margin-top:6px
i.mn |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div.m-in | margin-bottom:6px
div.m-warn | background:var(--a-posbg); color:var(--a-ink)
b | font-size:9px; color:var(--a-postext)
b | font-size:9px; color:var(--a-mut)
i.mn |

Notes:
1. Compare tray. The brief asks for up to five funds; the app’s only compare today takes two and is an overlap view (Q25).
2. Watchlist is the first user-owned data Explore would store (Q23); the PDF has no existing generator; the month picker needs history (Q18).
3. Ask about this fund. No assistant exists today. Answers split fact from interpretation as the brief asks, and need legal review before launch (section 15).
```

## 4. Every string, verbatim

All strings by key in `exploreCopy.ts` (read-only for you). The names, numbers and dates in the mockup are illustrative: they come from the API, never from copy. A string the mockup shows that has no key is reported under "strings flagged NEW" and left out of the code.

**Already in `exploreCopy.ts` and reused:** `exploreCopy.funds` (`FUNDS`, the group heading; the drawing's `Funds` is uppercased by the stylesheet), `moveHint` (`↑↓ move`), `openHint` (`Enter open`), `closeHint` (`Esc close`), `searchPlaceholder`, `heldBadge`, `variant.direct` and `variant.regular` (plan words), `fitCard.chipAtLeast` (`At least`, for a partial overlap).

**Copy-key request (for Claude, before this packet goes out; the X3 red-test handoff H3-RT1 adds each key with an exact-match test in a NEW exported object `exploreCompareCopy` at the end of `exploreCopy.ts`, **not** a namespace of `exploreCopy` (a new top-level key would break the `toEqual` test of `exploreCopy.test.ts`); text exactly as in the drawing):** `title` "Compare funds"; `subline` "Up to three funds, side by side. The funds are in the address, so you can share it."; `addFund` "+ Add a fund"; `remove` "× remove"; row labels `rowPlanCategory` "Plan, category", `rowReturns` "1Y / 3Y / 5Y", `rowReturn3y` "3Y return", `rowVolatility` "Volatility, 3Y", `rowDrawdown` "Max drawdown, 3Y", `rowCost` "Expense ratio", `rowSize` "Fund size", `rowPairs` "Overlap with each other", `rowPortfolio` "Overlap with your portfolio", `rowHeld` "You hold", `yes` "Yes", `no` "No"; footnote parts `footnotePlan` "{plan} plans, to {date}.", `footnoteDisclaimer` "Past performance may not be indicative of future results.", `footnoteOverlap` "Overlap is by stock, from holdings files as of {dates}."; S9 d: `added` "Added", `add` "Add" (the row's line `{plan} · {category}` is built from existing words and the data); S23: `trayTitle` "Compare tray", `trayCount` "{n} of 3" (the drawing says `3 of 5`: named difference), `trayGo` "Compare side by side →" (the chip text is the fund name plus ` ×`).

**NEW, no mockup text, owner to approve (defaults given):** `footnoteDate` "Prices to {date}." (used when the compared funds are not all the same plan); `footnoteOverlap` joins several dates with `and` and prints each in full (`30 Sep 2026 and 31 Oct 2026`; the drawing drops the first year); pair line `pairLine` "{a} – {b}: {pct}%" and `pairUnavailable` "{a} – {b}: not available ({reason})" with the reasons `reasonNoDisclosure` "holdings not published" and `reasonNoStockHoldings` "no stock holdings" (backend codes `no_disclosure`, `no_stock_holdings`); portfolio-overlap reasons (backend codes in brackets): `portfolioNeedsStatement` "Needs your statement" (`no_portfolio`), `portfolioNeedsConsent` "Needs your consent on a fund page" (`consent_required`), `portfolioNotAnalysed` "Not analysed yet" (`no_lookthrough`), `portfolioNoDisclosure` "No holdings published" (`no_disclosure`); `addHint` "Enter add" (open point 5; until approved the card uses `openHint` and reports); `addFull` "Compare takes up to 3 funds. Remove one to add another."; `addNoResults` uses the existing `exploreCopy.noFunds`; `emptyTitle` "Pick funds to compare" and `emptyDescription` "Add up to three funds to see them side by side."; `tooMany` "This link had more than 3 funds. Showing the first 3."; `notFoundTitle` "One of these funds could not be found."; `invalidTitle` "This link is not valid."; accessible names `removeFund` "Remove {name} from the comparison", `trayRemove` "Remove {name} from the compare tray", `clearSearch` (existing `exploreCopy.clearSearch`); `trayNeedTwo` "Add at least two funds."; `trayFallbackName` "Selected fund"; `toggleAdd` "+ Compare", `toggleIn` "In compare", `toggleFull` "Compare is full" (only if open point 3 is approved).

**Helper request (for Claude):** the Fund size row needs `₹98,120 Cr`: `formatRupees` plus the unit word (the existing `formatRupees` groups in the Indian way and keeps the sign), so the NEW key `sizeCr` "{amount} Cr" is requested. **Unit (decided 8 Dec, open point 7):** `aum` is ₹ lakh, so the amount is `aum / 100` (an exact decimal-string shift, never float); Claude supplies that conversion with the screener's (X3-8 section 4) before the red tests are written.

**Left out on purpose (listed so nothing is a surprise):** the rows `Top 10 weight` and `Manager, since` and the string `Not available yet` (waiting on X3-2b, open point 1), every S23 string except the strip's, and every string of the shell.

## 5. DOM, test ids, buttons, roles

**Files** (under `frontend/src/features/explore/`): new `FundComparePage.tsx` (default export, no props: the route component); new `components/CompareTable.tsx` `{ data: CompareResult; categoryNames: Readonly<Record<string, string>>; onRemove: (schemeId: string) => void }` (the table and its footnote); new `components/CompareAddFund.tsx` `{ selectedIds: readonly string[]; full: boolean; onAdd: (schemeId: string) => void }` (the S9 d search box and dropdown); new `components/CompareTray.tsx` (no props: the S23 strip; reads the tray itself); new `components/CompareToggle.tsx` `{ schemeId: string; fundName: string }` (**built only if open point 3 is approved**). Each component's props come from its contract `*.props.ts` written by H3-RT1 (read-only). Read the merged X3-7 files for the real exported names; the names above are descriptive.

**The page.** (1) *Address.* `parseCompareIds(location.search)` gives `{ ids, tooMany }`. With `tooMany` the page shows the NEW `tooMany` line (`role="status"`, `ex-compare-toomany`) and compares the first three. (2) *Fetch.* With one to three ids: `getCompare(ids)` (the answer is never cached: it holds the family's held flags and portfolio overlap). With no ids nothing is fetched and the NEW empty block shows. The page also reads `getCategories()` (cached) once to map a row's `category_key` to its name (the compare answer carries only the key); a key with no name shows `—` in that cell. (3) *Columns.* In the answer's order, which is the address order with repeats removed; the page never reorders. Fewer than three funds are allowed (one column with one fund; with one fund the `Overlap with each other` row is not drawn because there is no pair). (4) *Remove.* `× remove` navigates to `paths.explore.compare(remainingIds)` with `replace`, then moves focus to the `+ Add a fund` button. (5) *Add.* `+ Add a fund` opens `CompareAddFund` below the header; choosing a row navigates to `paths.explore.compare([...ids, newId])` with `replace`, closes the box and moves focus to the new fund's column header. With three funds the button is disabled (`aria-disabled`) and the NEW `addFull` line shows beside it. (6) *Tray.* The page neither reads nor writes the compare tray: opening a shared link must not overwrite someone's tray. (7) *Errors.* 404 with code `scheme_not_found`: `SectionUnavailable` with `notFoundTitle`; 422 with code `invalid_id` or `no_ids`: `SectionUnavailable` with `invalidTitle`; any other failure: `SectionState`'s error with retry. The header stays in every state. While loading, the X1 `SectionState` skeleton shows in the card.

**Table rows** (one `<tr>` each; the first cell is the row label; `—` for any missing figure, never a zero). Decimals are strings in **percent points**.

| Row (test id suffix) | Cell for fund `f` |
|---|---|
| header (`col`) | `SchemeLogo` (`amcName`, `schemeName`), `f.name` (bold), `f.amc_name` (small), then the `remove` button |
| plan, category (`plan`) | `<Direct or Regular>, <category name>`: the plan word from `f.plan_type` (`variant.direct` or `.regular`), the name from `categoryNames[f.category_key]`; a null plan prints the category only |
| 1Y / 3Y / 5Y (`returns`) | `formatPercent(ret_1y, { digits: 1 })`, `ret_3y`, `ret_5y` joined by ` / `, with the `%` only on the last figure (`21.4 / 22.1 / 24.0%`); a missing figure inside prints `—` |
| 3Y return bar (`bar`) | a bar (`ex-compare-bar`, `role="img"` with the accessible name `<name>: <3Y return>`) whose width is an **inline percentage on the element (`style.width`, for example `"83.3333%"`; the tests read it there)** equal to `ret_3y` divided by the largest positive `ret_3y` among the compared funds, so the best fund fills the bar; no bar for a null or negative value (open point 6) |
| volatility (`volatility`) | `formatPercent(volatility_3y, { digits: 1 })` |
| max drawdown (`drawdown`) | `formatPercent(max_drawdown_3y, { digits: 1 })` (a negative number) |
| expense ratio (`cost`) | `formatPercent(ter, { digits: 2 })` |
| fund size (`size`) | `sizeCr` with the crore amount `aum / 100` (`aum` is ₹ lakh: decided 8 Dec, open point 7) |
| overlap with each other (`pairs`) | **one cell across all fund columns**: every entry of `pair_overlaps` in the answer's order, joined by ` · `: `pairLine` with the two funds' full names and `overlap_pct` rounded to a whole percent when `status` is `ok`; `pairUnavailable` with the reason when it is `unavailable`; the row stays and the other pairs still show |
| overlap with your portfolio (`portfolio`) | `portfolio_overlap.status` `ok`: the whole percent (`formatPercent(overlap_pct, { digits: 0 })`), preceded by `fitCard.chipAtLeast` and a space when `partial` is true; `unavailable`: `—` and under it the small reason from the table in section 4 (an unknown reason prints only `—`) |
| you hold (`held`) | `held` true: a soft green chip (`--pos-bg`, `--pos-text`) reading `yes`; otherwise the plain word `no`. Nothing for `held_by_other_members` |

**Footnote** (`ex-compare-footnote`, under the card): if every compared fund has the same non-null `plan_type`, `footnotePlan` with that plan word and `formatDate(as_of)`; otherwise `footnoteDate` with the date; then `footnoteDisclaimer`; then `footnoteOverlap` with the distinct non-null `holdings_as_of` dates in ascending order, each through `formatDate`, joined by `and` (the sentence is left out when no fund has a `holdings_as_of`). The date is `as_of` of the answer (the oldest price date among the funds).

**`CompareAddFund`.** A search box in the page, not a navigating one: it reuses the look of the Explore search (`import "./FundSearchBox.css"` for the class names only; if a class is missing use tokens inline and report), the `searchFunds` call (the existing `GET /explore/search`), `useDebouncedValue(250)` and the 2-letter rule (`exploreCopy.typeMore`). `FundSearchBox` itself always navigates to the fund page and is X1-15 code: do not use or edit it. The dropdown shows one group headed `exploreCopy.funds` with the funds of `your_funds` then `all_funds` (repeats removed; managers, stocks and fund houses are not offered); each row is `SchemeLogo`, the fund name, a small line `<plan word> · <shortCategory(row.category)>`, and a pill at the end: `Added` (the row is disabled) when the id is in `selectedIds`, otherwise `Add` (the active row's pill uses the soft green look). Up/Down move, Home/End jump, Enter adds the active row, Esc closes, Tab leaves; the `×` clears the text. The footer shows `moveHint`, the Enter hint and `closeHint`. No results shows `exploreCopy.noFunds`; a failed search shows `exploreCopy.searchError`. The box is a `combobox` with `aria-expanded`, `aria-controls` and `aria-activedescendant`, the options `role="option"` with `aria-disabled` on `Added`.

**`CompareTray`** (the S23 strip). Reads `useCompareTray()`; renders nothing when `count` is 0. The heading `trayTitle` and `trayCount` (`<count> of 3`, from `COMPARE_MAX`), one dark pill per id and the button `trayGo`. The pills need names, and the tray stores only ids (the X3-7 contract): the strip resolves them with one `getCompare(ids)` call whenever the ids change (open point 8); until the names arrive, and if the call fails, a pill reads `trayFallbackName`. A pill is a button whose text is the name plus ` ×` and whose accessible name is `trayRemove`; pressing it calls `remove(id)`. The button is an `AppLink` to `tray.href` (`paths.explore.compare(ids)`) when `count` is 2 or more; with fewer it is `aria-disabled`, not a link, and `trayNeedTwo` shows beside it. It never changes the address by itself.

**`CompareToggle`** (only if open point 3 is approved). A small outline button; `useCompareTray()`: `has(schemeId)` true shows `toggleIn` with `aria-pressed="true"` and pressing it calls `remove`; false shows `toggleAdd` and pressing calls `add`; when the tray is `full` and the fund is not in it the button shows `toggleFull` and is `aria-disabled`. It never navigates. The accessible name adds the fund name (`<label>, <fundName>`). Claude mounts it on list rows and the fund header in X3-12.

**API contract.** `GET /explore/compare?ids=a,b,c` returns `{ as_of, computed_at, stale, max_funds: 3, rows, pair_overlaps }`. A row is the shared list row (`scheme_id, name, amc_name, category_key, plan_type, option_kind, nav, nav_date, ret_1y, ret_3y, ret_5y, aum, ter, sharpe_3y, rank, score, held, held_by_other_members, data_flags`) plus `volatility_3y, max_drawdown_3y, beta_3y` (decimal strings or null), `history_days` (a number or null), `holdings_as_of` (a date or null) and `portfolio_overlap { status: "ok" | "unavailable", overlap_pct, partial, caveats, reason }`. A pair is `{ a, b, status, overlap_pct, common_stock_count, as_of, reason: "no_disclosure" | "no_stock_holdings" | null, missing: uuid[] }`; **there is one pair per two funds** (three funds give three pairs). Errors: 422 with `detail.code` `no_ids`, `invalid_id` or `too_many` (with `max: 3`), 404 with `scheme_not_found`. **There is no `top10_weight`, no manager field and no `category` name in the answer (the first two wait on X3-2b). A missing field the packet names: stop and report.**

**Test ids:** `ex-compare-page`, `ex-compare-title`, `ex-compare-subtitle`, `ex-compare-add-button`, `ex-compare-toomany`, `ex-compare-table`, `ex-compare-col` (each header cell), `ex-compare-remove`, `ex-compare-row-plan`, `-returns`, `-bar`, `-volatility`, `-drawdown`, `-cost`, `-size`, `-pairs`, `-portfolio`, `-held` (each row), `ex-compare-bar`, `ex-compare-pair` (each pair entry), `ex-compare-footnote`, `ex-compare-empty`, `ex-compare-error`, `ex-compare-loading`; the add box `ex-compare-add-input`, `ex-compare-add-listbox`, `ex-compare-add-option`, `ex-compare-add-clear`, `ex-compare-add-full`; the strip `ex-compare-tray`, `ex-compare-tray-count`, `ex-compare-tray-chip`, `ex-compare-tray-go`, `ex-compare-tray-hint`; the toggle `ex-compare-toggle`. No clash with the held-funds `ComparePage` ids or with `ex-search-*`.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| three funds | `fixtures/compare.json` (golden copy: three rows, three pairs, one pair `ok` at 55, two `no_disclosure`, portfolio overlap `unavailable` with reason `no_portfolio`) with `?ids=<the three ids>` | title, description, `+ Add a fund`, three columns, the rows of section 5, the pair line with one percent and two `not available (holdings not published)`, `Needs your statement` under each portfolio cell, the footnote | S6 |
| the request | the address `?ids=a,b,c` | `GET /explore/compare?ids=a%2Cb%2Cc` (the comma is encoded by `URLSearchParams`; the tests decode it), `cache: no-store` | none |
| two funds | `fixtures/compare_two.json` (hand-written, golden shape: two rows, one pair `ok`) | two columns, one pair | S6 |
| one fund | `fixtures/compare_one.json` (one row, `pair_overlaps: []`) | one column, no `Overlap with each other` row | none |
| no funds | no `ids` in the address | the empty block with the `+ Add a fund` action; no request | none |
| held fund | a row with `held: true` | the green `Yes` chip; the others `No` | S6 |
| portfolio overlap ok | `compare_overlap.json` (hand-written: one `ok` at 18.00, one `ok` with `partial: true`, one `consent_required`) | `18%`, `At least 41%`, `—` with `Needs your consent on a fund page` | S6 |
| missing figures | `volatility_3y`, `max_drawdown_3y`, `ret_5y`, `ter` null on one row (the golden's rows two and three have no volatility) | `—` in those cells, no bar for a null 3Y return | none |
| 3Y bars | three rows with `ret_3y` 12, 10, null | widths 100 percent, about 83 percent, no bar | S6 |
| four ids | `?ids=a,b,c,d` | the `tooMany` line; three columns (the first three) | none |
| duplicate ids | `?ids=a,a,b` | two columns (repeats removed by the parser) | none |
| unknown fund | 404 `scheme_not_found` | `SectionUnavailable` with `notFoundTitle`; header stays | none |
| bad link | 422 `invalid_id` | `SectionUnavailable` with `invalidTitle` | none |
| failed | the request rejects | `SectionState` error with retry | none |
| loading | request pending | `SectionState` skeleton in the card; header shown | none |
| remove a fund | click `× remove` on the middle column | address becomes the other two ids (`replace`); focus on `+ Add a fund` | S6 |
| add a fund | open the box, type `mer`, press Enter on an `Add` row | address gains the id at the end; box closes | S9 d |
| add box rows | `search.json`-shaped answer with one fund already in the comparison | that row shows `Added` and is disabled; the others `Add` | S9 d |
| add box full | three ids in the address | the button is disabled, `addFull` shows, the box cannot open | none |
| add box empty / short / failed | no match / one letter / the search fails | `noFunds` / `typeMore` / `searchError` | S9 f |
| strip, three funds | tray holds three ids (`compare.json` answers the names) | `Compare tray`, `3 of 3`, three pills, the green button as a link to `/explore/compare?ids=a,b,c` | S23 |
| strip, one fund | tray holds one id | `1 of 3`, one pill, the button `aria-disabled`, `Add at least two funds.` | none |
| strip, empty | tray empty | nothing is rendered | none |
| strip, pill removed | press a pill | `remove(id)`; the strip updates | S23 |
| strip, names fail | `getCompare` rejects | pills read `Selected fund`; remove and the link still work | none |
| toggle | `has` false / true / full | `+ Compare` / `In compare` with `aria-pressed` / `Compare is full`, `aria-disabled` | none |

**Owner decisions of 8 Dec, and what stays open** (defaults in brackets for the open ones):

1. **`Top 10 weight` and `Manager, since` (S6 rows 8 and 9).** Decided 8 Dec: a small backend card **X3-2b** adds `top10_weight` (from the holdings batch the compare service already loads) and `manager_name` plus `manager_since` (from the manager table the fund page reads). **These two rows wait on X3-2b** (not yet built): hidden in this card's first build; after X3-2b merges they are un-hidden by one edit, with `Not available yet` for a missing manager.
2. **Tray limit.** Decided 8 Dec: three; the strip says `<n> of 3`.
3. **How a fund gets into the tray (OPEN, not yet put to the owner).** S23 draws the tray but no control adds a fund to it; `+ Add a fund` writes the address, not the tray. **Recommendation:** approve the composed `Compare` toggle (`+ Compare`, `In compare`, `Compare is full`): a small outline button from the existing button look, mounted by Claude on list rows and the fund header in X3-12. If declined, the strip is still built but stays empty and the toggle is dropped. The H3-RT1 prompt carries the answer as "toggle: yes/no".
4. **Pair labels.** Decided 8 Dec (recommendation accepted): full fund names, wrapping inside the cell.
5. **The `Enter open` footer of the add box (S9 d).** [`Enter add` (NEW key `addHint`). Until the owner approves it the card uses the existing `Enter open` and reports it.] Open with the X3 NEW strings.
6. **Scale of the 3Y bars.** Decided 8 Dec (recommendation accepted): the best fund of the compared set fills the bar, the others in proportion; the width is an inline `style.width` percent.
7. **Fund size unit.** Decided 8 Dec (Claude, against the backend and the live AMFI feed; evidence in the X2-17 packet, open point 6): `aum` is ₹ lakh; the row prints `aum / 100` with `Cr`.
8. **Names in the tray strip.** Decided 8 Dec (recommendation accepted): one compare call per tray change; the tray keeps only ids.
9. **A link with four ids.** Decided 8 Dec (recommendation accepted): the page says so and compares the first three.

The NEW strings of section 4 are not yet approved by the owner (the 8 Dec approval covered the X2 strings only); Claude raises them with the X3 red tests.

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (boxes below): the table sits in one card as wide as the content column; the label column is left-aligned, each fund column is centred and the same width, the header cell stacks logo, name (caption weight), fund house (muted) and `× remove` (muted note). The table has a minimum width in the drawing (420 px) inside a horizontally scrollable wrapper: keep the wrapper and let the columns share the width. The two overlap rows have a `--pos-bg` tint across the row; the `Overlap with each other` cell spans every fund column. The 3Y bar is a 7 px high pill track (`--ui-divider`) with a fill in `--c3`. The `You hold` chip is the soft green chip. The add box is as wide as the content column under the header; the dropdown is as wide as the box (the drawing's `m-dd left` with `width:100%`). The tray strip is one card (`m-card`, `--radius-lg`): heading and count on one line, then a row of dark pills (`--ui-text` fill, `--ui-page` text, pill radius) and the green primary button at the end, wrapping when the row is full. Read the exact boxes below.

### S6 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 612 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h600 | 16 | 42 | 1408 | 612 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card nw | 175 | 178 | 1232 | 433 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-tw | 191 | 192 | 1200 | 372 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-t | 191 | 192 | 1200 | 372 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-side | 33 | 59 | 132 | 578 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-hd | 175 | 116 | 1232 | 52 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| hl | 191 | 486 | 1200 | 25 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| hl | 191 | 511 | 1200 | 25 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| steps | 16 | 703 | 582 | 50 | 13.5px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| c | 477 | 486 | 914 | 25 | 10px 400 | rgb(17, 17, 17) | rgb(234, 251, 240) | 0px |
| c | 477 | 192 | 326 | 70 | 8.5px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| c | 803 | 192 | 300 | 70 | 8.5px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| c | 1104 | 192 | 287 | 70 | 8.5px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 660 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-note | 191 | 570 | 410 | 27 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| c | 477 | 536 | 326 | 28 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 803 | 536 | 300 | 28 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 477 | 261 | 326 | 25 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 477 | 286 | 326 | 25 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 477 | 336 | 326 | 25 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 477 | 361 | 326 | 25 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 477 | 386 | 326 | 25 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 477 | 411 | 326 | 25 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 477 | 436 | 326 | 25 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 477 | 461 | 326 | 25 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |

### S9 state 4: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 420 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h420 | 16 | 42 | 1408 | 420 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-dd left | 34 | 143 | 1372 | 208 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 14px |
| r | 35 | 168 | 1370 | 39 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r sel | 35 | 206 | 1370 | 39 | 11px 400 | rgb(17, 17, 17) | rgb(234, 251, 240) | 0px |
| r | 35 | 245 | 1370 | 39 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 35 | 284 | 1370 | 39 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-hd | 33 | 59 | 1374 | 37 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-sbox focus nw | 33 | 105 | 1374 | 33 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| l | 75 | 211 | 1278 | 29 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 250 | 1278 | 29 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 289 | 1278 | 29 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 173 | 1268 | 29 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| g | 35 | 144 | 1370 | 24 | 9px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| foot | 35 | 326 | 1370 | 24 | 9px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| st | 62 | 114 | 1319 | 15 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 468 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| c | 224 | 17 | 282 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| t  | 1351 | 179 | 42 | 17 | 9px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 99px |

### S23 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-two | 175 | 230 | 1232 | 280 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 175 | 116 | 1232 | 78 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card | 175 | 360 | 611 | 140 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card | 175 | 230 | 611 | 110 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-side | 33 | 59 | 132 | 451 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-disc | 18 | 838 | 518 | 56 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-warn | 191 | 429 | 449 | 57 | 9.5px 700 | rgb(17, 17, 17) | rgb(234, 251, 240) | 99px |
| m-ch | 191 | 130 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-note | 191 | 299 | 410 | 27 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 244 | 579 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 374 | 579 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 397 | 17 | 419 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 69 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| m-in | 191 | 397 | 174 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| m-btn | 529 | 153 | 144 | 27 | 10.5px 700 | rgb(255, 255, 255) | rgba(0, 0, 0, 0) | 99px |
| m-btn ol | 312 | 267 | 136 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| on nw | 33 | 115 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 458 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 485 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| m-btn ol | 191 | 267 | 115 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| m-pill on | 191 | 153 | 114 | 27 | 9.5px 700 | rgb(252, 252, 252) | rgb(17, 17, 17) | 99px |
| m-pill on | 311 | 153 | 106 | 27 | 9.5px 700 | rgb(252, 252, 252) | rgb(17, 17, 17) | 99px |
| m-sel | 453 | 267 | 104 | 27 | 10px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 8px |
| m-pill on | 423 | 153 | 100 | 27 | 9.5px 700 | rgb(252, 252, 252) | rgb(17, 17, 17) | 99px |

## 9. Accessibility and keyboard

Every control is a real button, link or native form control with a visible label or `aria-label`; focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. A region whose data is unavailable renders its state component, never an empty box. The table is a real `table` with `th scope="col"` on the fund headers and `th scope="row"` on the row labels; every `× remove` is a button named `removeFund` (the visible text alone is not enough). Colour is never the only signal: the `Yes` chip carries text. The bar has a text alternative (`role="img"` with the name and value). `tooMany` is a `role="status"` line. After a removal focus moves to `+ Add a fund`; after an add it moves to the new column's header. The add box follows the combobox pattern of the Explore search (Up/Down/Home/End, Enter, Esc, `aria-activedescendant`); an `Added` row is `aria-disabled` and skipped by Enter. The tray strip is a labelled region (`trayTitle`); each pill is a button named `trayRemove`; the disabled `Compare side by side` is `aria-disabled` with `trayNeedTwo` as its description (`aria-describedby`); changes of the count are announced through a polite live region.

## 10. Red tests and fixtures

Red tests (Codex, handoff **H3-RT1** `Docs/orchestration/2026-12-07-explore-h3-rt1-screener-compare-tests-handoff.md`, branch `batch/x3-rt1`, not yet written; all under `frontend/src/features/explore/`; each with its read-only `*.props.ts` contract): `FundComparePage.test.tsx`, `components/CompareTable.test.tsx`, `components/CompareAddFund.test.tsx`, `components/CompareTray.test.tsx`, `components/CompareToggle.test.tsx` (only if open point 3 is approved). Fixtures: `fixtures/compare.json` (X3-7's byte copy of the golden), `fixtures/compare_two.json`, `fixtures/compare_one.json`, `fixtures/compare_overlap.json` (hand-written to the golden shape and schema-checked by `fixtures/compareVariants.test.ts`), the search answer for the add box from the existing `fixtures/search.json`. One `it` per row of section 6. Named proofs: **no `Top 10 weight` and no `Manager, since` text and no `ex-compare-row-top10` or `-manager` element** for any fixture; the request carries the ids in the address order and `cache: no-store`; a row with a null figure prints `—` and never `0`; a null or negative 3Y return draws no bar and the largest fills the bar (`style.width` `"100%"`, the others as inline percentages); the pair line has one entry per pair, an unavailable pair keeps the row and the others show; a partial overlap prints `At least`; each unavailable portfolio reason maps to its sentence and an unknown reason prints only `—`; the footnote's three forms (same plan, mixed plans, no holdings dates); a link with four ids shows `tooMany` and requests only three; the page never reads or writes the tray (spy on `useCompareTray`: no call; storage untouched); removing a fund replaces the address and focuses `+ Add a fund`; the add box lists `Added` rows disabled, adds on Enter and on click, and never navigates to a fund page; the strip renders nothing at zero, `1 of 3` with the button disabled at one, `3 of 3` with a link whose `href` is `tray.href` at three, and falls back to `Selected fund` when the name call fails; the toggle's three states. The `exploreCopy.test.ts` exact-match tests of the new `exploreCompareCopy` object are added by the handoff. The tests import the tray hook and parser from their merged X3-7 files (use `resetCompareTrayForTests`); no literal colour in any test.

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/explore/FundComparePage.tsx`, `frontend/src/features/explore/components/CompareTable.tsx`, `frontend/src/features/explore/components/CompareAddFund.tsx`, `frontend/src/features/explore/components/CompareTray.tsx`, and, only if open point 3 is approved, `frontend/src/features/explore/components/CompareToggle.tsx`. Allowed: only the files named in this section. Forbidden: everything else, in particular `backend/**`, `frontend/src/shell/**` (Claude flips the route live after review and, in the integration step X3-12, mounts the pieces that live inside other cards' files), `frontend/src/features/individual-fund/**` (read it, import from it, never edit it), `frontend/src/features/mutual-funds/**` (the held-funds `ComparePage` lives there: never touch it), `exploreCopy.ts`, `types.ts`, `api.ts`, `exploreFormat.ts`, `compareIds.ts`, `useCompareTray.ts`, `screenerFilters.ts`, `whatIfLink.ts`, `components/ScreenerFilters.tsx`, `components/TryInWhatIfLink.tsx`, `useExploreSection.ts` and the other Codex foundation files (read-only: a string, type, api method or helper you need and cannot find is reported, not added), the components of X2-14 (`SortableTable`, `Pagination`, `FilterChips`: import them, never edit them), the fixtures, the red-test files, and any existing screen. A file you need outside the list is reported, not edited. Also forbidden: `components/FundSearchBox.tsx` and `FundSearchBox.css` (X1-15: import the stylesheet, never edit it), `SearchGroups.tsx`, `FundResultRow.tsx`, `FundHeader.tsx`, `HeldBadge.tsx`, `StaleNotice.tsx`, `EmptyState.tsx`, `SectionUnavailable.tsx`, and any list, category or fund-house file (the strip and the toggle are mounted there by Claude, never by this card).

## 12. Commands

Only `wave-fe-check.sh ag-explore-x3-compare test src/features/explore`, `types`, `lint src/features/explore`, and `build` at the end. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X3-9
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x3-compare (branch ag/x3-compare). Read this packet top to bottom, then the red tests listed in section 10. Show the tests failing, build only the allowed files until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. Build only the regions named in section 3; the mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only. Money is never added on the client. Mobile is not touched.
```

## Appendix A. Reference markup (verbatim, light)

### S6 state 1

```html
<div class="m-wrap"><div class="m-app h600"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-hd"><div><h1>Compare funds</h1><p>Up to three funds, side by side. The funds are in the address, so you can share it.</p></div><span class="m-btn ol">+ Add a fund</span></div><div class="m-card nw"><div class="m-tw"><table class="m-t" style="min-width:420px"><tr><th></th><th class="c"><div style="display:flex;flex-direction:column;align-items:center;gap:3px"><i class="lg " style="background:#2563EB">ME</i><b style="font-size:10px">Meridian Flexi Cap Fund</b><small style="color:var(--a-mut);font-weight:500">Meridian Mutual Fund</small><span class="m-note">&times; remove</span></div></th><th class="c"><div style="display:flex;flex-direction:column;align-items:center;gap:3px"><i class="lg " style="background:#D97706">HA</i><b style="font-size:10px">Harbor Flexi Cap Fund</b><small style="color:var(--a-mut);font-weight:500">Harbor Mutual Fund</small><span class="m-note">&times; remove</span></div></th><th class="c"><div style="display:flex;flex-direction:column;align-items:center;gap:3px"><i class="lg " style="background:#0D9488">CE</i><b style="font-size:10px">Cedar Flexi Cap Fund</b><small style="color:var(--a-mut);font-weight:500">Cedar Mutual Fund</small><span class="m-note">&times; remove</span></div></th></tr><tr><td>Plan, category</td><td class="c">Direct, Flexi Cap</td><td class="c">Direct, Flexi Cap</td><td class="c">Direct, Flexi Cap</td></tr><tr><td>1Y / 3Y / 5Y</td><td class="c">21.4 / 22.1 / 24.0%</td><td class="c">18.9 / 20.4 / 22.3%</td><td class="c">17.5 / 19.8 / 21.0%</td></tr><tr><td>3Y return</td><td><div class="m-bar"><i style="width:88%"></i></div></td><td><div class="m-bar"><i style="width:81%"></i></div></td><td><div class="m-bar"><i style="width:79%"></i></div></td></tr><tr><td>Volatility, 3Y</td><td class="c">13.1%</td><td class="c">14.8%</td><td class="c">15.2%</td></tr><tr><td>Max drawdown, 3Y</td><td class="c">&minus;14.2%</td><td class="c">&minus;18.0%</td><td class="c">&minus;19.1%</td></tr><tr><td>Expense ratio</td><td class="c">0.63%</td><td class="c">0.77%</td><td class="c">0.71%</td></tr><tr><td>Fund size</td><td class="c">&#8377;98,120 Cr</td><td class="c">&#8377;67,210 Cr</td><td class="c">&#8377;41,880 Cr</td></tr><tr><td>Top 10 weight</td><td class="c">46%</td><td class="c">52%</td><td class="c">41%</td></tr><tr><td>Manager, since</td><td class="c">Example Manager, 2019</td><td class="c">Not available yet</td><td class="c">Demo Manager, 2021</td></tr><tr class="hl"><td>Overlap with each other</td><td class="c" colspan="3">Meridian&ndash;Harbor 31% &middot; Meridian&ndash;Cedar 22% &middot; Harbor&ndash;Cedar 38%</td></tr><tr class="hl"><td>Overlap with your portfolio</td><td class="c">18%</td><td class="c">41%</td><td class="c">12%</td></tr><tr><td>You hold</td><td class="c"><span class="m-fchip">Yes</span></td><td class="c">No</td><td class="c">No</td></tr></table></div><p class="m-note" style="margin-top:6px">Direct plans, to 6 Nov 2026. Past performance may not be indicative of future results. Overlap is by stock, from holdings files as of 30 Sep and 31 Oct 2026.</p></div><i class="mn">1</i></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p>
<ol class="steps"><li><i class="mn">1</i><span><b>The rows that matter to Q1.</b> Overlap between the chosen funds, overlap with the family&rsquo;s portfolio, and whether the family holds each one. The last two need phase 2.</span></li></ol>
```

### S9 state 4

```html
<div class="m-wrap"><div class="m-app h420"><div class="m-hd" style="margin-bottom:8px"><div><h1>Compare funds</h1><p>Up to three funds, side by side.</p></div></div><div class="m-sbox focus nw" style="min-width:100%;padding:8px 11px;font-size:11px;position:relative"><span class="m-sic"></span><span class="st">mer<span class="m-car"></span></span><span class="m-x">&times;</span><div class="m-dd left" style="width:100%"><div class="g">Funds</div><div class="r"><i class="lg " style="background:#2563EB">ME</i><span class="l">Meridian Flexi Cap Fund<small>Direct &middot; Flexi Cap</small></span><span class="t ">Added</span></div><div class="r sel"><i class="lg " style="background:#2563EB">ME</i><span class="l">Meridian Large Cap Fund<small>Direct &middot; Large Cap</small></span><span class="t go">Add</span></div><div class="r"><i class="lg " style="background:#2563EB">ME</i><span class="l">Meridian Midcap Opportunities<small>Direct &middot; Mid Cap</small></span><span class="t ">Add</span></div><div class="r"><i class="lg " style="background:#2563EB">ME</i><span class="l">Meridian Tax Saver (ELSS)<small>Direct &middot; ELSS</small></span><span class="t ">Add</span></div><div class="foot"><span>&uarr;&darr; move</span><span>Enter open</span><span>Esc close</span></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p></div>
<div>
```

### S23 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-card"><div class="m-ch"><h3>Compare tray</h3><span class="m-sub">3 of 5</span></div><div style="display:flex;gap:6px;flex-wrap:wrap"><span class="m-pill on">Meridian Flexi Cap &times;</span><span class="m-pill on">Harbor Flexi Cap &times;</span><span class="m-pill on">Cedar Flexi Cap &times;</span><span class="m-btn">Compare side by side &rarr;</span></div></div><i class="mn">1</i><div class="m-two" style="grid-template-columns:1fr 1fr;margin-top:10px"><div class="m-card" ><div class="m-ch"><h3>Watchlist and report</h3><span class="m-sub"></span></div><div style="display:flex;gap:6px;flex-wrap:wrap"><span class="m-btn ol">&#9733; In your watchlist</span><span class="m-btn ol">&#8595; Download PDF report</span><span class="m-sel">Month: Oct 2026 &#9662;</span></div><p class="m-note" style="margin-top:6px">The report carries the standard risk disclaimer, the date of every figure and the same numbers as the page.</p></div><i class="mn">2</i><div class="m-card" ><div class="m-ch"><h3>Ask about this fund</h3><span class="m-sub">facts only, with sources</span></div><div class="m-in" style="margin-bottom:6px">Has small-cap exposure increased?</div><div class="m-warn" style="background:var(--a-posbg);color:var(--a-ink)"><b style="font-size:9px;color:var(--a-postext)">WHAT THE DATA SHOWS</b><br>Small cap rose from 10% (May) to 14% (Oct 2026). Source: monthly portfolios, as of 31 Oct 2026.<br><b style="font-size:9px;color:var(--a-mut)">HOW TO READ IT</b><br>A larger share in smaller companies can make the fund&rsquo;s price move more. Not a suggestion.</div></div><i class="mn">3</i></div></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo (existing SchemeLogo) instead of these initials; the logos cannot be used in this document. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p><ol><li>Compare tray. The brief asks for up to five funds; the app&rsquo;s only compare today takes two and is an overlap view (Q25).</li><li>Watchlist is the first user-owned data Explore would store (Q23); the PDF has no existing generator; the month picker needs history (Q18).</li><li>Ask about this fund. No assistant exists today. Answers split fact from interpretation as the brief asks, and need legal review before launch (section 15).</li></ol></div></section>

<section id="flows">
```
