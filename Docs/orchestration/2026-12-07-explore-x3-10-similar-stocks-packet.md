# Antigravity packet X3-10: Stock lookup page (composed screen); the similar funds block is split off as X3-10b

**X3-10 (stock lookup page): READY** (8 Dec 2026). **X3-10b (similar funds block): READY** (8 Dec 2026). H3-3 (handoff `Docs/orchestration/2026-12-08-explore-h3-3-similar-funds-handoff.md`: the X3-3 endpoint, the H3-5b foundation and the SimilarFunds red tests) is **merged on `batch/x3`** (commit `658e9a76`, merge `f755e863`). **The card is split into two separate sends:** the X3-10 send builds the stock page only (Part A of section 3, paste-ready prompt 14a); the X3-10b send builds the similar funds block only (Part B, every paragraph marked **X3-10b**, paste-ready prompt 14b, folder `ag-explore-x3-similar`, branch `ag/x3-similar`). Neither send builds the other's part. **COMPOSED SCREEN (packet standard, OD-5): there is no mockup of the stock lookup page.** Claude composed it from named regions of existing mockups (section 3); the owner accepted the composition and every open point on 8 Dec (section 6): eight columns, no sorting (by weight), no Rank, Score or Risk; NEW strings approved; S22's stock row becomes a link to this page once it ships (Claude's one-line change after review, not this card). The H3-RT2 red tests for the page are merged on `batch/x3` (merge `8fb495ef`). No other card is a send condition.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x3-stocks`. Branch: `ag/x3-stocks`. New folder and project. Cut from `batch/x3` (X3-4, X3-7, X2-14 and the H3-RT2 stock-page red tests are merged there; it can be sent now, in parallel with X3-9 and X3-11).
- X3-10b (separate send): Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x3-similar`. Branch: `ag/x3-similar`. New folder and project. Cut from `batch/x3` (H3-3 with X3-3, H3-5b and the SimilarFunds red tests is merged there; it can be sent now, in parallel with the X3-10 stock page, X3-9 and X3-11: it touches no file they touch).

## 1. Status and parent
Plan card X3-10 (`Docs/superpowers/plans/2026-12-07-explore-x3-screener-compare-plan.md`), test id prefix `ex-stock-` (`ex-similar-` belongs to X3-10b). Backend: X3-4 `GET /explore/stocks/{isin}/funds` is merged on `batch/x3` (golden `stock_funds.json`, service `backend/app/services/explore/stock_funds.py`). X3-3 `GET /explore/funds/{scheme_id}/similar` is merged on `batch/x3` by H3-3 (X3-10b only; golden `backend/tests/golden/explore/similar.json`, service `backend/app/services/explore/similar.py`; foundation H3-5b: type `SimilarFundsResult`, schema `similarFundsSchema`, api `getSimilarFunds(schemeId, signal)`, fixture `fixtures/similar.json`). Foundation: X3-7 / H3-5 (route `/explore/stocks/:isin` with `paths.explore.stock(isin)`, types `StockFundsResult` and `StockFundRow`, schema `stockFundsSchema`, api `getStockFunds(isin, query, signal)`, fixture `stock_funds.json`). Siblings: X2-14 (shared `Pagination`, `FilterChips`, `SortableTable`), X1 (`HeldBadge`, `EmptyState`, `SectionState`, `SchemeLogo`).

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S3 | 1 | `Docs/orchestration/explore-mockups/S3/01-flexi-cap-direct-plans.html` | `Docs/orchestration/explore-mockups/S3/01-flexi-cap-direct-plans.png` | `Docs/orchestration/explore-mockups/S3/01-flexi-cap-direct-plans.tree.json` |
| S12 | 1 | `Docs/orchestration/explore-mockups/S12/01-portfolio-tab-stock-holdings-and-monthly-cha.html` | `Docs/orchestration/explore-mockups/S12/01-portfolio-tab-stock-holdings-and-monthly-cha.png` | `Docs/orchestration/explore-mockups/S12/01-portfolio-tab-stock-holdings-and-monthly-cha.tree.json` |
| S22 | 1 | `Docs/orchestration/explore-mockups/S22/01-search-that-also-finds-managers-and-stocks.html` | `Docs/orchestration/explore-mockups/S22/01-search-that-also-finds-managers-and-stocks.png` | `Docs/orchestration/explore-mockups/S22/01-search-that-also-finds-managers-and-stocks.tree.json` |
| S25 | 1 | `Docs/orchestration/explore-mockups/S25/01-overview-layered-instead-of-switched.html` | `Docs/orchestration/explore-mockups/S25/01-overview-layered-instead-of-switched.png` | `Docs/orchestration/explore-mockups/S25/01-overview-layered-instead-of-switched.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: `/explore/stocks/:isin` (placeholder shell route from H3-5, id `explore-stock`; Claude flips it live after review; the page reads `isin` and the address keeps `?plan=` and `?page=`). (X3-10b: the Overview tab of `/explore/funds/:schemeId`, live already; no route change.) **Composed screen: no mockup of its own; the owner approved the composition (OD-5) on 8 Dec.** The S25 drawing in the table above serves only X3-10b. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

**Composition rule (OD-5).** Two screens, neither has its own drawing. The four drawings below are the regions they borrow. Nothing outside the regions named here is built; everything else in the drawings (shell, search dropdown, fund header, tabs, charts, holdings changes) belongs to other cards.

**A. Stock lookup page `/explore/stocks/:isin` (layout, eight columns and the no-sort rule all decided 8 Dec; THIS CARD)**

| Part | Taken from | How |
|---|---|---|
| Breadcrumb | S3 state 1, `div.m-crumb` | "Explore › {stock name}" (S3 reads "Explore › Flexi Cap") |
| Title and subline | S3 state 1, `div.m-hd` (h1 and p); the subline wording from S22 state 1, STOCKS group, second line | h1 is the stock's name (the ISIN when the name is null). Subline: "Held by {n} funds · among funds with published holdings" (S22 reads "Held by 214 funds · among funds with published holdings"). |
| Plan segment | S3 state 1, `span.m-seg` | Direct / Regular, through `FilterChips` (exclusive) |
| Table card | S3 state 1, `div.m-card.nw` > `div.m-tw` > `table.m-t` | same cells as S3: logo, name link, fund house on a small second line, the held chip, right-aligned percentages and sizes, dash for a missing figure |
| Extra column "Weight" | S12 state 1, the "Weight" column of "Stock holdings" | the fund's share in this stock, two decimals, for example 8.25% |
| Extra column "Holdings as of" | S12 state 1, the sub-title "disclosure as of 31 Oct 2026" | one date per row, because every fund's latest disclosure has its own date |
| Footnote and pager | S3 state 1, the closing `m-note` line and `span.m-seg` | footnote wording changes (section 4); the pager is the shared `Pagination` |

Columns in order: Fund, Weight, 1Y, 3Y, 5Y, Cost, Size (Cr), Holdings as of. Rows come in the API's order (weight, largest first); **the page never sorts and has no sort control** (the lookup has no sort parameter). A held fund shows the badge on its row. A missing figure is a dash, never a zero.

**Not built, render nothing for:** the Rank, Score and Risk columns, the "Fund house", "Cost" and "Size" filters, "Hide funds I hold", sorting, the amber ranks banner, any chart, "Learn" links, the "Limited data" and "Under 3 years" chips (this page is about holdings; missing returns show dashes), anything for `held_by_other_members`.

**B. X3-10b, READY 8 Dec, SEPARATE SEND (prompt 14b; the X3-10 stock-page send builds nothing from part B): similar funds block (a card on the fund page's Overview tab; layout accepted 8 Dec).**

| Part | Taken from | How |
|---|---|---|
| Card and heading | S25 state 1, a `div.m-card` with `div.m-ch` (h3 and `span.m-sub`), as "Fund report card" or "Fit with your portfolio" | h3 "Similar funds", sub-line "Same category, in order of shared stocks" |
| Rows | S3 state 1, `table.m-t` rows with the `div.m-fund` cell | at most five rows; columns Fund (logo, name link, fund house small, held chip), 1Y, 3Y, Cost |
| Footer line | S25 state 1, the closing `p.m-note` of "Fund report card" | the existing sentence `exploreCopy.disclosureCaveat` |

Placement (X3-10b; the worker mounts it, section 5): in `components/OverviewTab.tsx`, directly after the "Fit with your portfolio" slot (`ex-fund-fit-slot`) and before the calculator slot (`ex-fund-calc-slot`); "What changed this month" is not built yet and will go below it. The block takes `schemeId` and fetches by itself. **Where it is not mounted at all (owner, 8 Dec):** an IDCW variant page (the page's own variant has option `idcw_payout` or `idcw_reinvest`) and every debt fund (category starts with "Debt Scheme"); there the block is absent and no request is made. **Fewer than five rows is fine (owner, 8 Dec):** one to five rows render as they come; no padding, no "only N found" line. **The order of the rows is the whole meaning (most shared stocks first); the block never sorts, never shows a rank number and never uses the words "best" or "recommended".** No overlap percentage is shown (the API stores only the ids, point 3). **Not built:** an "Add to compare" button (card X3-9), any score, any link other than the fund name.

If the API answers with no rows the block renders nothing (no empty card).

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

### S12 state 1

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
Explore › Flexi Cap ›
Meridian Flexi Cap Fund
ME
Meridian Flexi Cap Fund
Direct
Growth
Flexi Cap
Meridian Mutual Fund
☆ Add to watchlist
+ Add to compare
Overview
Portfolio
Performance
Risk
AUM & Flows
Fund Manager
Expenses
News
Scheme Details
Simple
Detailed
New 3
Exited 2
Increased 14
Decreased 11
Unchanged 32
Month: Oct 2026 vs Sep 2026 ▾
1
Stock holdings
disclosure as of 31 Oct 2026
Stock
Sector
Weight
Prev.
Change
Shares
Status
Sample Bank Ltd
Banking
8.42%
7.90%
+0.52
1.21 Cr
▲ Added
Example Software Ltd
IT
6.10%
6.85%
−0.75
84.2 L
▼ Trimmed
Demo Motors Ltd
Auto
2.05%
—
+2.05
22.6 L
New
Sample Foods Ltd
FMCG
3.30%
3.28%
+0.02
40.1 L
No change
Sample Metals Ltd
Metals
—
1.40%
−1.40
—
Exited
Sample Pharma Ltd
Healthcare
4.76%
4.10%
+0.66
55.0 L
▲ Added
2
Top 5 weight
29.8%
Top 10 weight
47.1%
Number of stocks
62
Biggest increase
Demo Motors Ltd
+2.05 pts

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
div.m-title |
div.l |
i.lg.xl | background:#2563EB
div |
h1 | font-size:16px
div.m-tags |
span.m-pill |
span.m-pill |
span.m-pill |
span.m-pill |
div | display:flex; gap:6px
span.m-btn.ol |
span.m-btn.ol |
div.m-tabs |
div.m-tl |
span.m-tp |
span.m-tp.on |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-seg |
span.on |
span |
div.m-cap2 | display:flex; justify-content:space-between; align-items:center; margin-bottom:8px
div | display:flex; gap:6px
span.m-fchip |
span.m-fchip | background:var(--a-negbg); color:var(--a-negtext)
span.m-fchip |
span.m-fchip | background:var(--a-negbg); color:var(--a-negtext)
span.m-fchip | background:var(--a-card); color:var(--a-mut)
span.m-sel |
i.mn |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div.m-tw |
table.m-t |
tr |
th |
th |
th.r |
th.r |
th.r |
th.r |
th.r |
tr |
td |
td |
td.r |
td.r |
td.r |
b.m-pos |
td.r |
td.r |
span.m-fchip |
tr |
td |
td |
td.r |
td.r |
td.r |
b.m-neg |
td.r |
td.r |
span.m-fchip | background:var(--a-negbg); color:var(--a-negtext)
tr |
td |
td |
td.r |
td.r |
td.r |
b.m-pos |
td.r |
td.r |
span.m-fchip |
tr |
td |
td |
td.r |
td.r |
td.r |
td.r |
td.r |
span.m-fchip | background:var(--a-card); color:var(--a-mut)
tr |
td |
td |
td.r |
td.r |
td.r |
b.m-neg |
td.r |
td.r |
span.m-fchip | background:var(--a-negbg); color:var(--a-negtext)
tr |
td |
td |
td.r |
td.r |
td.r |
b.m-pos |
td.r |
td.r |
span.m-fchip |
i.mn |
div.m-tiles4 | margin-top:8px
div.m-tile |
small |
b |
div.m-tile |
small |
b |
div.m-tile |
small |
b |
div.m-tile |
small |
b |
small |

Notes:
1. Month picker and change counts. Any month we have a disclosure for. Green is added or increased, red is exited or decreased, grey is no change, always with a sign or arrow as well.
2. Table. Weight, previous month, change, shares, status. Click a stock for its detail and for which funds hold it (E10). Holdings history is capped at 6 months today; the brief needs more (Q18).
```

### S22 state 1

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
sample×
FUNDS
ME
Meridian Flexi Cap Fund
Direct · Flexi Cap · ₹98,120 Cr · 3Y 22.1%
HA
Harbor Flexi Cap Fund
Direct · Flexi Cap · ₹67,210 Cr · 3Y 20.4%
FUND MANAGERS
EM
Example Manager
Manages 3 schemes
STOCKS
SB
Sample Bank Ltd
Held by 214 funds · among funds with published holdings
FUND HOUSES
ME
Meridian Mutual Fund
38 funds
1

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
div.m-hero |
div.m-sbox.focus | max-width:440px; width:100%
span.m-sic |
div.m-dd | max-width:440px; margin-top:4px
b.m-t | font-size:9px
div.m-fund |
i.lg | background:#2563EB
span |
small |
div.m-fund |
i.lg | background:#0D9488
span |
small |
b.m-t | font-size:9px
div.m-fund |
i.lg | background:#7C3AED
span |
small |
b.m-t | font-size:9px
div.m-fund |
i.lg | background:#9B9B9B
span |
small |
b.m-t | font-size:9px
div.m-fund |
i.lg | background:#2563EB
span |
small |
i.mn |

Notes:
1. Two new groups. A manager row opens the manager tab of their first fund (until a manager page exists); a stock row opens the list of funds that hold it. Manager names need a clean list (no master table today); stocks use the stock master. Phase and data limits in section 7 and Q18, Q19.
```

### S25 state 1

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
Explore › Flexi Cap ›
Meridian Flexi Cap Fund
ME
Meridian Flexi Cap Fund
Direct
Growth
Flexi Cap
Meridian Mutual Fund
✓ You already hold this fund
★ In watchlist
+ Compare (1 of 3)
✎ Note
Overview
Portfolio
Performance
Risk
AUM & Flows
Fund Manager
Expenses
News
Scheme Details
Fund at a glance
as of 20 Nov 2026
₹84.21
▲ 0.84% today
NAV
i
In simple words.
Invests in companies of any size across India, with no fixed split between large, mid and small. Its returns move with the stock market, so values can fall a lot in some years.
ⓘ A NAV of ₹84 isn’t cheaper or dearer than one of ₹840: it is just the price of one unit. Compare returns, not NAVs.
Fund size
₹98,120 Cr
Oct 2026
Expense ratio
0.63%
Direct plan
Category rank
1 of 44
3Y return
Riskometer
Very High
Oct 2026
52W high / low
88.9 / 71.4
5% below high
Min SIP
₹100
Lumpsum ₹500
₹5,000 a month since launch
₹22.6 L
invested ₹8.3 L · open calculator
Benchmark
Nifty 500 TRI
beats it by 3.1% (3Y)
Fund report card
vs similar funds
Returns
Better than 82% of flexi cap funds (3Y)
Above avg
Consistency
Beat its benchmark in 7 of 10 rolling 3Y periods
High
Risk
Very High on the SEBI riskometer
Very High
Cost
Cheaper than 61% of similar funds
Average
Fund size
Among the largest in its category
Large
Manager
Managing this fund for 7 years
7 yrs
Neutral descriptions from comparison with similar funds, not advice.
How tags are set
Fit with your portfolio
Family Combined
You already hold this fund (Rahul, Priya).
18%
of its stocks overlap with the rest of your funds.
What changed this month
Oct 2026 vs Sep 2026
+ 3 new stocks
− 2 stocks exited
▲ Banking exposure up
▼ IT exposure down
= Same fund manager
= Expense ratio unchanged
Every tab follows the same order: the plain answer first, then charts, then full tables behind “Show all”. No Simple/Detailed switch.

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
span.m-sel |
span.m-ico |
div | margin-top:12px
div.m-crumb |
b |
div.m-title |
div.l |
i.lg.xl | background:#2563EB
div |
h1 | font-size:16px
div.m-tags |
span.m-pill |
span.m-pill |
span.m-pill |
span.m-pill |
span.m-pill.nw | background:var(--a-posbg); color:var(--a-postext)
div | display:flex; gap:6px
span.m-btn.ol.nw |
span.m-btn.ol |
span.m-btn.ol.nw |
div.m-tabs |
div.m-tl |
span.m-tp.on |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
div.m-two | grid-template-columns:minmax(0,1.5fr) minmax(0,1fr); margin-bottom:10px
div |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div | display:flex; gap:14px; align-items:baseline
div | font:700 24px 'DM Sans'
b.m-pos | font-size:11px
span.m-note |
span.m-ico |
p | font-size:10.5px; margin:6px 0
b |
p.m-note.nw | background:var(--a-card); padding:6px 8px; border-radius:8px
div.m-tiles4 | margin-top:8px
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
small |
div.m-tile.nw |
small |
b.m-pos |
small |
div.m-tile |
small |
b |
small |
div |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
table.m-t |
tr |
td |
td |
td.r |
b |
tr |
td |
td |
td.r |
b |
tr |
td |
td |
td.r |
b |
tr |
td |
td |
td.r |
b |
tr |
td |
td |
td.r |
b |
tr |
td |
td |
td.r |
b |
p.m-note | margin-top:6px
a | color:var(--a-postext); font-weight:700
div.m-card.nw | margin-top:8px
div.m-ch |
h3 |
span.m-sub |
p | font-size:10.5px; margin:0
b |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div | display:flex; gap:6px; flex-wrap:wrap
span.m-fchip |
span.m-fchip | background:var(--a-negbg); color:var(--a-negtext)
span.m-fchip |
span.m-fchip | background:var(--a-negbg); color:var(--a-negtext)
span.m-fchip | background:var(--a-card); color:var(--a-mut)
span.m-fchip | background:var(--a-card); color:var(--a-mut)
p.m-note | margin-top:8px

Notes:
```

## 4. Every string, verbatim

All strings by key in `exploreCopy.ts` (read-only for you). The numbers, names and dates in the mockups are illustrative: they come from props or the API, never from copy. A string with no key is reported under "strings flagged NEW" and left out of the code. H3-RT2 added every key below, each with an exact-match test, in the exported objects `exploreStockCopy` (this card) and `exploreSimilarCopy` (X3-10b) at the end of `exploreCopy.ts` (not namespaces of `exploreCopy`). **The NEW wording among them was approved by the owner on 8 Dec (later) as written.**

**Existing keys reused:** `exploreCopy.heldBadge` ("You hold this"), `exploreCopy.variant.direct` and `.regular` (the plan names), `exploreCopy.states.holdingsAsOf` ("Holdings as of {date}."), `exploreCopy.disclosureCaveat` ("Based on the stocks each fund held in its latest monthly disclosure, which can be several weeks old."), `exploreListCopy` (the pager labels).

**`exploreStockCopy` (added by H3-RT2; placeholders are written in braces and filled by the component, as in X3-8 and X3-9):** `crumbRoot` "Explore"; `heldBy` "Held by {n} funds" (S22) and `heldByOne` "Held by 1 fund" (NEW); `basis` "among funds with published holdings" (S22; it equals the API's `basis` literal); column headings `colFund` "Fund", `colWeight` "Weight" (S12), `col1y` "1Y", `col3y` "3Y", `col5y` "5Y", `colCost` "Cost", `colSize` "Size (Cr)", `colAsOf` "Holdings as of"; `footnote` "Returns are CAGR for the {plan} plan to {date} (up to one year: absolute). Past performance may not be indicative of future results." (S3's sentence; `{date}` is the newest `nav_date` among the rows on the page); `notFoundTitle` "We do not have this stock." and `notFoundDescription` "Check the ISIN, or search for the stock by name." (NEW, reason `unknown_isin`); `noHoldingsTitle` "No fund lists this stock." and `noHoldingsDescription` "None of the funds with published holdings lists it in its latest disclosure." (NEW, reason `no_published_holdings`).

**`exploreSimilarCopy` (X3-10b only; added by H3-RT2, used only by the X3-10b send; loading and error labels use `title`, the footer line is `exploreCopy.disclosureCaveat`, "Retry" comes from the shared `SectionState`):** `title` "Similar funds"; `subline` "Same category, in order of shared stocks"; `colFund` "Fund", `col1y` "1Y", `col3y` "3Y", `colCost` "Cost".

**Left out on purpose:** every word that suggests advice ("best", "recommended", "top", "buy"), a "Compare" label (card X3-9), any text for an overlap percentage.

## 5. DOM, test ids, buttons, roles

Files and props (under `frontend/src/features/explore/`):

- `StockFundsPage.tsx` (default export, the route component, no props). Reads `isin` from the route, `plan` and `page` from the address. Calls only `getStockFunds(isin, { plan, page, size: 25 }, signal)` (X3-7; the `isin` is passed exactly as it is in the address, the server upper-cases it). The address holds `plan` only when it is `regular` and `page` only when it is above 1; changing the plan resets the page. Renders `ex-stock-crumb`, title block, plan segment (`FilterChips`, exclusive, options Direct and Regular), the table, the footnote lines, `Pagination`. Loading is `SectionState` in the table region only (the header already shows the ISIN); failure is `SectionState` error with retry in the same region. Empty (`total` 0): X1 `EmptyState` with the strings of `reason` (`unknown_isin` or `no_published_holdings`), no table.
- **X3-10b (separate send, not the stock page):** `components/SimilarFunds.tsx` (named export `SimilarFunds`, props `SimilarFundsProps` from `components/SimilarFunds.props.ts`: `{ schemeId: string }`). Calls only `getSimilarFunds(schemeId, signal)` (H3-5b, in `api.ts`) once per `schemeId`, aborting on unmount; retry calls it again. Root `ex-similar-block` (a card, S25 `div.m-card`), heading row `div.m-ch` with the h3 `ex-similar-title` (`exploreSimilarCopy.title`) and `ex-similar-sub` (`subline`). Ready: the table wrapper `ex-similar-table` is the `table` element itself or carries `aria-label` = `title` (the test reads `getByRole("table", { name: title })` and expects it to be the `ex-similar-table` node: pass `ariaLabel={copy.title}` and put the test id on the table, or wrap so the two coincide); `SortableTable<ListFundRow>` with every column `sortable: false`, `sort={null}`, `rowTestId="ex-similar-row"` (the prop already exists on `batch/x3`; do not edit `SortableTable.tsx`). Four cells per row: Fund (`SchemeLogo`, the name as a link `ex-similar-row-link` to `paths.explore.fund(scheme_id)`, `amc_name` small on a second line, `HeldBadge` when `held`), 1Y `formatPercent(ret_1y, { digits: 1 })`, 3Y `formatPercent(ret_3y, { digits: 1 })`, Cost `formatPercent(ter, { digits: 2 })`; a null figure is the dash "—", never `0`. Only the first five rows of `rows`, in API order (no sort, no rank number, no button, no overlap figure). Footer `p` `ex-similar-note` = `exploreCopy.disclosureCaveat`. `rows` empty (whatever `reason`: `no_similar` or `metrics_not_ready`): render nothing at all (no card, no heading). Loading: the card with `ex-similar-loading` holding `SectionState` (role `status`). Failure (any rejection, including a 404 `scheme_not_found`, and a payload that fails `similarFundsSchema.check`): the card with `ex-similar-error` = the `SectionState` error region (role `alert`, its "Retry" button refetches). Loading and failure stay inside the block; nothing outside it changes.
- **X3-10b mount (separate send):** in `components/OverviewTab.tsx` only: one import and one element, `<SimilarFunds schemeId={summary.scheme.id} />` placed between the `ex-fund-fit-slot` div and the `ex-fund-calc-slot` div, rendered only when `showSimilar(summary)` is true. `showSimilar` is a private function in the same file: false when the page's own variant (`summary.variants?.find(v => v.scheme_id === summary.scheme.id)?.option`) is `idcw_payout` or `idcw_reinvest` (owner, 8 Dec: IDCW variant pages show no similar block), false when `summary.scheme.category` starts with `"Debt Scheme"` (owner, 8 Dec: debt funds never show the block; the AMFI category string, as in the summary fixtures), true otherwise (including when `variants` is absent). Nothing else in `OverviewTab.tsx` changes; `OverviewTab.props.ts`, `ExploreFundPage.tsx` and `fundTabs.ts` are not touched. (Why `OverviewTab.tsx` and not `ExploreFundPage.tsx`: the fit and calculator slots live there, `summary` is already a prop, and X3-11 edits `ExploreFundPage.tsx` in parallel.) The existing `OverviewTab.test.tsx` and `ExploreFundPage.test.tsx` must stay green unedited: their fetch stubs do not know `/similar` (the page test answers an unknown path with `{"status":"unavailable", ...}`, which has no `rows`), so `SimilarFunds` must check the payload with `similarFundsSchema.check` and show its error state, never crash, on a payload without `rows`.

**Table (stock page):** built on `SortableTable<StockFundRow>` (`StockFundRow` is exported by `types.ts`) with every column `sortable: false` and `sort={null}`, so no sort button exists (the tests assert no `ex-table-sort-*`), `rowTestId="ex-stock-row"` (the prop this card adds, below) and the table wrapped in an element with `data-testid="ex-stock-table"`. Cells in this order (the tests read them by index; eight cells per row): Fund: `SchemeLogo` (`@/components/SchemeLogo`, its own `scheme-logo` id; `amcName`, `schemeName`), the name as a link (`ex-stock-row-link`) to `paths.explore.fund(scheme_id)`, `amc_name` on a small second line, `HeldBadge` (`ex-held-badge`) when `held`. Weight (`ex-stock-weight`): `formatPercent(weight, { digits: 2 })` (the API sends a two-decimal percent string such as `"8.25"`). 1Y, 3Y, 5Y: `formatPercent(value, { digits: 1 })` (percent points: `"12.000000"` is 12.0%). Cost: `formatPercent(ter, { digits: 2 })`. Size (Cr): `formatCrore(lakhToCrore(aum))`: `formatCrore` (in `exploreFormat.ts`, read-only) takes **crore**, `aum` is **₹ lakh** (decided 8 Dec, point 9), and `lakhToCrore` is a **private function inside `StockFundsPage.tsx`** that moves the decimal point two places left on the string (`"100.0000"` gives `"1.000000"`, `"9812000.0000"` gives `"98120.000000"`; null stays null), never `Number` or `parseFloat` (Claude folds the private copies of X3-8, X3-9 and X3-10 into one shared helper in X3-12). Holdings as of (`ex-stock-asof`): `formatDate(holdings_as_of)`. A missing figure is a dash, never `0`.

**`SortableTable` edit (this card, allowed in section 11).** The tests need one id on every row (`ex-stock-row`) and `SortableTable` always writes `ex-table-row-{key}`. Add one optional prop to `SortableTableProps<T>`: `rowTestId?: string`; when given, every body `tr` gets `data-testid={rowTestId}` instead of `ex-table-row-{key}`; when absent nothing changes. No other change in the file: every other id (`ex-table`, `ex-table-sort-*`, `ex-table-empty`), the header and the styles stay as they are, so `components/SortableTable.test.tsx` and the X2 tables stay green (they run with the explore tests). X3-8 (screener) uses the same prop and adds its own column field after this card merges.

**Page header values:** title is `stock_name ?? isin` (both from the payload). Subline is `heldBy` (`heldByOne` for exactly one fund) with `{n}` replaced by `total`, then " · ", then `basis`; when `total` is 0 the subline is omitted. Under the table: `states.holdingsAsOf` with `{date}` replaced by `formatDate(as_of)` (the newest holdings date among all matching funds), then `footnote` with `{plan}` the plan label and `{date}` `formatDate` of the newest `nav_date` on the page, then `exploreCopy.disclosureCaveat`.

**Test ids** (stock page): `ex-stock-page`, `ex-stock-crumb`, `ex-stock-title` (the one h1), `ex-stock-subline`, `ex-stock-plan` (wraps `FilterChips`, buttons with `aria-pressed`), `ex-stock-table` (wrapper of the table), `ex-stock-row` (one per fund, through `rowTestId`), `ex-stock-row-link`, `ex-stock-weight`, `ex-stock-asof` (per row), `ex-stock-asof-line`, `ex-stock-footnote`, `ex-stock-caveat`, `ex-stock-pagination`, `ex-stock-empty`, `ex-stock-loading`, `ex-stock-error`; never `ex-stock-col-rank` or any rank, score or risk header. The held badge is `ex-held-badge`; the shared table, chips and pager keep their own ids (`ex-table`, `ex-chips`, `ex-pagination-*`); wrap them in the ids above. (X3-10b ids, not this card: `ex-similar-block`, `ex-similar-title`, `ex-similar-sub`, `ex-similar-table`, `ex-similar-row`, `ex-similar-row-link`, `ex-similar-note`, `ex-similar-loading`, `ex-similar-error`.)

**Stock lookup payload** (`StockFundsResult`, golden `backend/tests/golden/explore/stock_funds.json`, byte copy in `fixtures/stock_funds.json`): `isin, stock_name (nullable), basis, plan, rows, total, page, size, as_of (nullable), computed_at, reason (nullable: "unknown_isin" or "no_published_holdings")`; each row is the list row (`scheme_id, name, amc_name, category_key, plan_type, option_kind, nav, nav_date, ret_1y, ret_3y, ret_5y, aum, ter, sharpe_3y, rank, score, held, held_by_other_members, data_flags`) plus `weight` (a non-null decimal string) and `holdings_as_of` (a non-null date). `rank` and `score` are always null on this page. A field this packet names that is missing from the payload: stop and report.

**Similar funds payload (X3-10b only; merged H3-3 shape, `SimilarFundsResult` in `types.ts`, golden `backend/tests/golden/explore/similar.json`, byte copy `fixtures/similar.json`: three rows, one held, the third with null `ret_1y` and `ter`):** `{ scheme_id, rows: ListFundRow[] (0 to 5, already in shared-stock order), as_of: date | null, computed_at: datetime | null, reason: "metrics_not_ready" | "no_similar" | null }`. Each row is the shared list row; `rank` and `score` are always null (never shown). `reason` is `metrics_not_ready` (no metrics row yet, `as_of` and `computed_at` null) or `no_similar` (no peer shares a stock) only when `rows` is empty; the block renders nothing for both. Unknown scheme: 404 `scheme_not_found` (the block's error state; in practice the fund page itself fails first).

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| stock page, ready | `fixtures/stock_funds.json` (golden: four funds, weights 8.25, 6.50, 6.50, 3.50; one held) | crumb, title, subline "Held by 4 funds · among funds with published holdings", plan segment, table in API order, holdings-as-of line, footnote, caveat | composed from S3, S12, S22 |
| held fund | a row with `held: true` | badge on that row only | S3 row 1 |
| plan Regular | `?plan=regular` | refetch with `plan: "regular"`; footnote names the Regular plan | S3 |
| more than one page | `total` above 25 | `Pagination`; next writes `?page=2` and refetches | S3 |
| unknown ISIN | `reason: "unknown_isin"`, `rows: []`, `stock_name: null` | title is the ISIN; `EmptyState` with the "We do not have this stock." strings; no table, no subline | none |
| known, no fund lists it | `reason: "no_published_holdings"`, `rows: []` | title is the stock's name; `EmptyState` with the "No fund lists this stock." strings | none |
| loading | pending call | header with the ISIN; skeleton in the table region only | none |
| failed | rejected call | `SectionState` error with retry in the table region; header stays | none |
| X3-10b: similar block, ready | `fixtures/similar.json` (three rows, one held, one with null 1Y and Cost) | card, one to five rows in API order (fewer than five is fine), dashes for nulls, caveat line | composed from S25, S3 |
| X3-10b: more than five rows | six rows built in the test | only the first five | none |
| X3-10b: similar block, no rows | `rows: []` with `reason` `no_similar` or `metrics_not_ready` | nothing is rendered; siblings unaffected | none |
| X3-10b: similar block, loading / failed | pending / rejected (or a payload failing `similarFundsSchema`) | `SectionState` status / error with retry inside the card only; the rest of the Overview tab is unaffected | none |
| X3-10b: IDCW variant page | page's own variant option `idcw_payout` / `idcw_reinvest` | block not mounted, no request | none |
| X3-10b: debt fund | `summary.scheme.category` starts with "Debt Scheme" | block not mounted, no request | none |

Owner decisions of 8 Dec (all of Claude's recommendations accepted; nothing stays open for the stock page):
1. **The composition (OD-5).** Decided 8 Dec: as drawn in section 3 (stock page = category-page layout with Weight and Holdings as of; similar funds, X3-10b = a Fund-report-card-style card with a five-row table).
2. **How does a user reach the stock page?** Decided 8 Dec (later): once this page ships, the S22 stock row becomes a link to `paths.explore.stock(isin)` (a one-line change in the X1-15 search component, done by Claude after review; not this card). Until then the page is reachable by its address.
3. **The similar-funds API shape.** Decided 8 Dec (recommendation accepted): order only, no overlap number; a fund with no holdings file shows nothing (the block is hidden).
4. **Placement of the block.** Decided 8 Dec (recommendation accepted): Overview tab, below "Fit with your portfolio", above "What changed this month".
5. **Foundation follow-up.** Decided 8 Dec (recommendation accepted): H3-5b (`SimilarFundsResult` type and schema, `getSimilarFunds`, fixture `similar_funds.json`) follows X3-3, both in H3-3. Settled 8 Dec (later): the card is split; the stock page (this card) goes now, the similar block becomes X3-10b after H3-3.
6. **The wording "among funds with published holdings".** Decided 8 Dec: always on the page when funds are listed.
7. **Stock page columns.** Decided 8 Dec (later): eight columns, Fund, Weight, 1Y, 3Y, 5Y, Cost, Size (Cr), Holdings as of.
8. **No sorting and no Rank, Score or Risk on the stock page.** Decided 8 Dec (later): accepted; rows in the API's order (weight, largest holder first), no sort control, no Rank, Score or Risk column.
9. **Units.** Decided 8 Dec: returns and cost are percent points; `weight` is a two-decimal percent; `aum` is **₹ lakh** (Claude's check against the backend and the live AMFI feed; evidence in the X2-17 packet, open point 6), so Size (Cr) is `formatCrore(lakhToCrore(aum))` with the private string-shift helper of section 5 (never float). If the first real payload looks like `0.12` for a return, stop and report.
10. **Held flags.** Decided 8 Dec (recommendation accepted): the family view, like the other Explore lists.
11. **X3-10b: IDCW variant pages.** Decided 8 Dec (owner): an IDCW variant's fund page shows no similar block (not mounted, no request; section 5 mount).
12. **X3-10b: fewer than five.** Decided 8 Dec (owner): fewer than five rows, or none, is fine; one to five rows render as they come, none renders nothing.
13. **X3-10b: debt funds.** Decided 8 Dec (owner): debt funds never show the block (not mounted; the backend also yields no rows for them, since it compares equity holdings only).
14. **X3-10b foundation names.** Settled 8 Dec on merge: the fixture is `fixtures/similar.json` (not `similar_funds.json` as point 5 proposed) and the payload carries `reason`; the merged names in section 5 win.

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Both screens are composed, so there is no measured box for them. The stock page uses the S3 content column, title block, card and table boxes unchanged (listed below), with the Weight and Holdings as of columns added at the table's right-aligned numeric width and the Fund column taking the free width. The similar-funds block uses the S25 card (padding, radius, heading row) with the S3 row height. Between cards use `--space-4`, inside cells `--space-3`. At 1280 and 1536 px the Fund column flexes and the other columns keep their width. Desktop only.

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

### S12 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 175 | 292 | 1232 | 239 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-tw | 191 | 329 | 1200 | 188 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-t | 191 | 329 | 1200 | 188 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-side | 33 | 59 | 132 | 566 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tiles4 | 175 | 565 | 1232 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-tabs | 175 | 194 | 1232 | 38 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 16px |
| m-cap2 | 175 | 244 | 1232 | 24 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 838 | 518 | 56 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-tile | 175 | 565 | 302 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 485 | 565 | 302 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 795 | 565 | 302 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 1105 | 565 | 302 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-ch | 191 | 306 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 346 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tl | 182 | 201 | 601 | 24 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tags | 221 | 160 | 300 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 1167 | 347 | 224 | 28 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 1167 | 376 | 224 | 28 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 1167 | 404 | 224 | 28 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 1167 | 432 | 224 | 28 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 1167 | 460 | 224 | 28 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 69 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| r | 1167 | 489 | 224 | 28 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |

### S22 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-hero | 175 | 116 | 1232 | 81 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 18px |
| m-dd | 1066 | 206 | 340 | 210 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 14px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-sbox focus | 194 | 147 | 1194 | 35 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| m-side | 33 | 59 | 132 | 254 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 838 | 518 | 56 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 1067 | 224 | 338 | 29 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 1067 | 252 | 338 | 29 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 1067 | 297 | 338 | 29 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 1067 | 342 | 338 | 29 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 1067 | 387 | 338 | 29 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 355 | 17 | 426 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 69 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| on nw | 33 | 115 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 261 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 288 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| m-sel | 1258 | 70 | 106 | 24 | 10px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 8px |
| m-btn ol | 1105 | 68 | 74 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| m-btn ol | 1187 | 68 | 64 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| tag open | 16 | 19 | 61 | 17 | 11px 500 | rgb(168, 97, 10) | rgb(251, 239, 217) | 99px |

### S25 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-two | 175 | 244 | 1232 | 336 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tiles4 | 175 | 413 | 733 | 166 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 175 | 244 | 733 | 160 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card | 918 | 244 | 489 | 219 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-t | 934 | 281 | 700 | 149 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 175 | 590 | 1232 | 68 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-side | 33 | 59 | 132 | 635 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-tabs | 175 | 194 | 1232 | 38 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 16px |
| m-card nw | 918 | 473 | 489 | 66 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 499 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 838 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 604 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-note nw | 191 | 351 | 410 | 39 | 9.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 8px |
| m-tl | 182 | 201 | 600 | 24 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-note | 175 | 668 | 410 | 27 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-tags | 221 | 160 | 453 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 258 | 701 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tile | 281 | 413 | 98 | 85 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 493 | 413 | 98 | 85 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 704 | 413 | 98 | 85 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 175 | 413 | 98 | 85 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 387 | 413 | 98 | 85 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 599 | 413 | 98 | 85 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |

## 9. Accessibility and keyboard

Every control is a real button or link with a visible label or `aria-label`; focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. A region whose data is `unavailable` or failed renders its state component, never an empty box. The tables are real `table` elements with `th scope="col"`; no header is a sort button on this card. The plan segment is `FilterChips` (`aria-pressed`). Each fund name is a link whose accessible name is the fund name. The loading region is `role="status"` and the error region `role="alert"` (the shared `SectionState`). The block's heading is an h3 and the table has `aria-label` equal to the heading. The stock page has one h1.

## 10. Red tests and fixtures

Red tests (Codex, handoff H3-RT2 `Docs/orchestration/2026-12-07-explore-h3-rt2-stocks-scenarios-tests-handoff.md`; **merged on `batch/x3`**, commit `9e6ed5c9`, merge `8fb495ef`): `StockFundsPage.test.tsx` and the `exploreStockCopy` cases of `exploreCopy.test.ts`. Contract (read-only): `StockFundsPage.props.ts`. (`components/SimilarFunds.test.tsx` belongs to X3-10b: below.)

**X3-10b red tests (separate send; Codex, handoff H3-3, merged on `batch/x3`, commit `658e9a76`, merge `f755e863`):** `frontend/src/features/explore/components/SimilarFunds.test.tsx` (seven cases). Contract (read-only): `components/SimilarFunds.props.ts` (`SimilarFundsProps = { schemeId: string }`). Fixture: only `fixtures/similar.json` (byte copy of the golden); variants are built inside the tests and checked with `similarFundsSchema`. Named proofs: the request is `getSimilarFunds(schemeId, AbortSignal)`; one h3 `ex-similar-title` equal to `title` and `ex-similar-sub` equal to `subline`; the table's accessible name is `title` and it is the `ex-similar-table` node; four column headers Fund, 1Y, 3Y, Cost with `scope="col"` and no button, no `ex-table-sort-*`; three `ex-similar-row` in API order, four cells each, the link (accessible name = fund name, `href` = `paths.explore.fund(scheme_id)`) and `scheme-logo` and `amc_name` in cell 1, 1Y and 3Y at one decimal and Cost at two decimals by `formatPercent`; the held badge on the held row only; the null 1Y and Cost of row 3 are "—" with no "0"; `ex-similar-note` equals `exploreCopy.disclosureCaveat`; reversed API order is kept; of six rows only the first five; no "best", "recommended", "top", "compare" or "rank", no button, no `*overlap*` id and no "%" outside the figure cells; for `no_similar` and `metrics_not_ready` nothing (`ex-similar-block` absent) and a sibling stays; loading is `ex-similar-loading` with role `status` inside the block; an `ApiError(500)` gives `ex-similar-error` with role `alert` inside the block, and its "Retry" refetches to the table. Must also stay green, unedited: `components/OverviewTab.test.tsx`, `ExploreFundPage.test.tsx`, `components/SortableTable.test.tsx` (the mount runs inside them). The IDCW and debt gates of the mount have no red test: Claude checks them at review. Fixtures: only `fixtures/stock_funds.json` (the golden copy from X3-7); variants (an `unknown_isin` payload, a `no_published_holdings` payload, a regular plan, 60 funds for paging, null figures, a lakh value of `9812000.0000`, one fund, a `held_by_other_members` entry) are built inside the tests from the golden and checked with `stockFundsSchema`. Named proofs: one h1, the title, crumb and subline for the golden; eight header cells with `scope="col"` and no button, no `ex-table-sort-*`; rows in the API's order; weight with two decimals; Size equals `formatCrore` of the lakh-to-crore string shift; the held badge only on the held row; the request is `getStockFunds(isin as typed, { plan, page, size: 25 }, signal)` with no `scope`; the address keeps `plan` (only `regular`) and `page` (only above 1), an unknown plan reads as Direct, a plan change resets the page; a missing figure is a dash and never `0%`; the basis wording on the page; both empty reasons with no table, subline or pager; the header stays while loading and on failure, and retry refetches; nothing changes for `held_by_other_members`; no rank, score or risk header, no search box, no "best", "recommended", "buy" or `Hide funds I hold`.

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/explore/StockFundsPage.tsx`. Allowed to edit: `frontend/src/features/explore/components/SortableTable.tsx` (only the optional `rowTestId` prop of section 5, nothing else). Allowed: only the files named in this section. Forbidden: everything else, in particular **every red-test file and every `*.props.ts` contract** (`StockFundsPage.test.tsx`, `exploreCopy.test.ts`, `components/SortableTable.test.tsx`, `StockFundsPage.props.ts`), `components/SimilarFunds.tsx` (X3-10b), `backend/**`, `frontend/src/shell/**` (Claude flips the route live after review and makes the S22 stock row a link), `frontend/src/features/individual-fund/**` and `features/explore/components/OverviewTab.tsx`, `ExploreFundPage.tsx`, `FundHeader.tsx`, the search components (read, never edit), `components/Pagination.tsx`, `components/FilterChips.tsx` (X2-14, read-only), `exploreCopy.ts`, `exploreFormat.ts`, `types.ts`, `api.ts` and the other foundation files (read-only: a string, type or helper you need and cannot find is reported, not added), the fixtures, and any existing screen. A file you need outside the list is reported, not edited.

**X3-10b (separate send).** Allowed to create: `frontend/src/features/explore/components/SimilarFunds.tsx`. Allowed to edit: `frontend/src/features/explore/components/OverviewTab.tsx` (the mount only, section 5: one import, the private `showSimilar` function and the one gated `<SimilarFunds schemeId={summary.scheme.id} />` between the fit slot and the calculator slot; nothing else). Allowed: only these two files. Forbidden: everything else, in particular **every red-test file and every `*.props.ts` contract** (`components/SimilarFunds.test.tsx`, `components/SimilarFunds.props.ts`, `components/OverviewTab.test.tsx`, `components/OverviewTab.props.ts`, `ExploreFundPage.test.tsx`, `components/SortableTable.test.tsx`, `exploreCopy.test.ts`), `fundTabs.ts`, `ExploreFundPage.tsx` (X3-11 edits it in parallel), `StockFundsPage.tsx` (X3-10), `components/SortableTable.tsx` (its `rowTestId` prop already exists), `components/HeldBadge.tsx`, `components/FundHeader.tsx`, `backend/**`, `frontend/src/shell/**`, `frontend/src/features/individual-fund/**` (including `SectionState`: import only), `@/components/SchemeLogo` (import only), `exploreCopy.ts`, `exploreFormat.ts`, `types.ts`, `api.ts`, `useExploreSection.ts` and the other foundation files (read-only: a string, type or helper you need and cannot find is reported, not added), the fixtures, and any existing screen. A file you need outside the list is reported, not edited.

## 12. Commands

Only `wave-fe-check.sh ag-explore-x3-stocks test src/features/explore`, `types`, `lint src/features/explore`, and `build` at the end. No other command.

X3-10b: only `wave-fe-check.sh ag-explore-x3-similar test src/features/explore`, `types`, `lint src/features/explore`, and `build` at the end. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X3-10
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

X3-10b:

```
ANTIGRAVITY REPORT: X3-10b
files changed:
tests shown failing, then passing (paths and names):
existing tests kept green (OverviewTab.test.tsx, ExploreFundPage.test.tsx, SortableTable.test.tsx):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

**14a. X3-10 (stock lookup page):**

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x3-stocks (branch ag/x3-stocks, cut from batch/x3). Read this packet top to bottom, then the red tests listed in section 10 (they are already on your branch; never edit them or any *.props.ts file). Build the STOCK LOOKUP PAGE only (part A of section 3); every part marked X3-10b (the similar funds block) is not built in this card. The page is COMPOSED from named mockup regions (section 3): build exactly the composition the owner approved, nothing more. Show the tests failing, build only the allowed files until they pass (StockFundsPage.tsx, and in SortableTable.tsx only the optional rowTestId prop), run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. The mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only. Every visible string comes from exploreStockCopy, exploreListCopy or exploreCopy by key: never type a string literal into a component; a string with no key is left out and reported. Money is never parsed as a float.
```

**14b. X3-10b (similar funds block; a separate send, separate folder):**

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x3-similar (branch ag/x3-similar, cut from batch/x3). Read this packet top to bottom (Docs/orchestration/2026-12-07-explore-x3-10-similar-stocks-packet.md), then the X3-10b red tests in section 10: frontend/src/features/explore/components/SimilarFunds.test.tsx and the contract components/SimilarFunds.props.ts (already on your branch; never edit them or any other test or *.props.ts file). Build the SIMILAR FUNDS BLOCK only: part B of section 3 and every paragraph marked X3-10b; the stock lookup page (part A) is not built in this send. The block is COMPOSED from named mockup regions (S25 card, S3 table rows): build exactly that, nothing more. Show the tests failing, then build only the two allowed files of section 11 (X3-10b) until they pass: create components/SimilarFunds.tsx, and in components/OverviewTab.tsx add only the gated mount of section 5 (between the fit slot and the calculator slot; not mounted on IDCW variant pages or debt funds). Do not touch fundTabs.ts, ExploreFundPage.tsx, SortableTable.tsx or any *.props.ts. OverviewTab.test.tsx, ExploreFundPage.test.tsx and SortableTable.test.tsx must stay green unedited. Run only the X3-10b commands in section 12, and end with the ANTIGRAVITY REPORT: X3-10b block from section 13. Rows keep the API's order, at most five; fewer than five is fine; no rows renders nothing. Never sort, never show a rank, score, overlap figure, button or the words best, recommended, top or compare. The mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11 (X3-10b). No literal colours, sizes, radii or spacing: tokens only. Every visible string comes from exploreSimilarCopy or exploreCopy by key: never type a string literal into a component; a string with no key is left out and reported. Figures are formatted from their strings with formatPercent, never parsed as a float.
```

## Appendix A. Reference markup (verbatim, light)

### S3 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; <b>Flexi Cap</b></div><div class="m-hd"><div><h1>Flexi Cap funds</h1><p>44 funds &middot; Direct plans &middot; prices as of 6 Nov 2026</p></div><span class="m-seg"><span class="on">Direct</span><span>Regular</span></span></div><div class="m-card nw"><div class="m-ch"><h3>What this category is</h3><span class="m-sub">Source: SEBI categorisation circular, 26 Feb 2026</span></div><p style="font-size:10.5px">An open-ended equity scheme that can invest across large, mid and small companies with no fixed split between them. At least 65% is held in equity. <a style="color:var(--a-postext);font-weight:700">Read more &#9662;</a></p></div><i class="mn">1</i><div class="m-card nw"><div class="m-ch" style="margin-bottom:6px"><div style="display:flex;gap:5px;flex-wrap:wrap;align-items:center"><span class="m-pill">Fund house &#9662;</span><span class="m-pill">Cost &#9662;</span><span class="m-pill">Size &#9662;</span><span class="m-fchip">Hide funds I hold &times;</span></div><span class="m-sub">Sort: Rank &#9662;</span></div><i class="mn">2</i><div class="m-legal">&#9888; Ranks and scores appear only after legal review. Until then this column is hidden.</div><div class="m-tw"><table class="m-t"><tr><th class="c">Rank of 44</th><th>Fund</th><th class="r">1Y</th><th class="r">3Y</th><th class="r">5Y</th><th class="r">Cost</th><th class="r">Size (Cr)</th><th class="c">Risk</th><th class="c">Score</th></tr><tr><td class="c"><span class="m-rank t">1</span></td><td><div class="m-fund"><i class="lg " style="background:#2563EB">ME</i><span><b>Meridian Flexi Cap Fund</b><small>Meridian Mutual Fund</small></span> <span class="m-fchip">You hold this</span></div></td><td class="r">21.4%</td><td class="r">22.1%</td><td class="r">24.0%</td><td class="r">0.63%</td><td class="r">98,120</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring " style="--p:78"><span>78</span></span></td></tr><tr><td class="c"><span class="m-rank t">2</span></td><td><div class="m-fund"><i class="lg " style="background:#D97706">HA</i><span><b>Harbor Flexi Cap Fund</b><small>Harbor Mutual Fund</small></span></div></td><td class="r">18.9%</td><td class="r">20.4%</td><td class="r">22.3%</td><td class="r">0.77%</td><td class="r">67,210</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring " style="--p:71"><span>71</span></span></td></tr><tr><td class="c"><span class="m-rank t">3</span></td><td><div class="m-fund"><i class="lg " style="background:#0D9488">CE</i><span><b>Cedar Flexi Cap Fund</b><small>Cedar Mutual Fund</small></span></div></td><td class="r">17.5%</td><td class="r">19.8%</td><td class="r">21.0%</td><td class="r">0.71%</td><td class="r">41,880</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring w" style="--p:66"><span>66</span></span></td></tr><tr><td class="c"><span class="m-rank">4</span></td><td><div class="m-fund"><i class="lg " style="background:#8B5CF6">NW</i><span><b>Northwind Flexi Cap Fund</b><small>Northwind Mutual Fund</small></span></div></td><td class="r">16.2%</td><td class="r">18.0%</td><td class="r">19.9%</td><td class="r">0.72%</td><td class="r">25,300</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring w" style="--p:64"><span>64</span></span></td></tr><tr><td class="c"><span class="m-rank n">&ndash;</span></td><td><div class="m-fund"><i class="lg " style="background:#C1272D">SU</i><span><b>Summit Flexi Cap Fund</b><small>Summit Mutual Fund</small></span> <span class="m-warn">Limited data</span></div></td><td class="r">15.8%</td><td class="r">&mdash;</td><td class="r">&mdash;</td><td class="r">&mdash;</td><td class="r">9,040</td><td class="c"><span class="m-band h">High</span></td><td class="c"><span class="m-ring w" style="--p:&mdash;"><span>&mdash;</span></span></td></tr><tr><td class="c"><span class="m-rank n">&ndash;</span></td><td><div class="m-fund"><i class="lg " style="background:#6366F1">OL</i><span><b>Olive Flexi Cap Fund</b><small>Olive Mutual Fund</small></span> <span class="m-warn">Under 3 years</span></div></td><td class="r">9.1%</td><td class="r">&mdash;</td><td class="r">&mdash;</td><td class="r">0.55%</td><td class="r">1,210</td><td class="c"><span class="m-band m">&mdash;</span></td><td class="c"><span class="m-ring w" style="--p:&mdash;"><span>&mdash;</span></span></td></tr></table></div><i class="mn">3</i><div class="m-ch" style="margin-top:8px;margin-bottom:0"><span class="m-note">Returns are CAGR for the Direct plan to 6 Nov 2026 (up to one year: absolute). Past performance may not be indicative of future results. <a style="color:var(--a-postext);font-weight:700">How the score is calculated</a></span><span class="m-seg"><span class="on">1</span><span>2</span><span>&rsaquo;</span></span></div></div></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p>
<ol class="steps"><li><i class="mn">1</i><span><b>Explainer.</b> One SEBI definition in plain words with its source and date, from the content file (Q7).</span></li><li><i class="mn">2</i><span><b>Filters and sort.</b> Fund house, cost and size dropdowns, chips for what is on, and an optional &ldquo;Hide funds I hold&rdquo; (Q5).</span></li><li><i class="mn">3</i><span><b>Table.</b> Same cells as the app: logo, name, percentages, ring. The held badge, the &ldquo;Limited data&rdquo; chip and &ldquo;Under 3 years&rdquo; show how rows with missing data read (Q8). A dash is shown for a missing figure, never a zero. Risk labels exist for equity only.</span></li></ol>
```

### S12 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; Flexi Cap &rsaquo; <b>Meridian Flexi Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">ME</i><div><h1 style="font-size:16px">Meridian Flexi Cap Fund</h1><div class="m-tags"><span class="m-pill">Direct</span><span class="m-pill">Growth</span><span class="m-pill">Flexi Cap</span><span class="m-pill">Meridian Mutual Fund</span></div></div></div><div style="display:flex;gap:6px"><span class="m-btn ol">&#9734; Add to watchlist</span><span class="m-btn ol">+ Add to compare</span></div></div><div class="m-tabs"><div class="m-tl"><span class="m-tp">Overview</span><span class="m-tp on">Portfolio</span><span class="m-tp">Performance</span><span class="m-tp">Risk</span><span class="m-tp">AUM &amp; Flows</span><span class="m-tp">Fund Manager</span><span class="m-tp">Expenses</span><span class="m-tp">News</span><span class="m-tp">Scheme Details</span></div><span class="m-seg"><span class="on">Simple</span><span>Detailed</span></span></div><div class="m-cap2" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px"><div style="display:flex;gap:6px"><span class="m-fchip">New 3</span><span class="m-fchip" style="background:var(--a-negbg);color:var(--a-negtext)">Exited 2</span><span class="m-fchip">Increased 14</span><span class="m-fchip" style="background:var(--a-negbg);color:var(--a-negtext)">Decreased 11</span><span class="m-fchip" style="background:var(--a-card);color:var(--a-mut)">Unchanged 32</span></div><span class="m-sel">Month: Oct 2026 vs Sep 2026 &#9662;</span></div><i class="mn">1</i><div class="m-card" ><div class="m-ch"><h3>Stock holdings</h3><span class="m-sub">disclosure as of 31 Oct 2026</span></div><div class="m-tw"><table class="m-t"><tr><th>Stock</th><th>Sector</th><th class="r">Weight</th><th class="r">Prev.</th><th class="r">Change</th><th class="r">Shares</th><th class="r">Status</th></tr><tr><td>Sample Bank Ltd</td><td>Banking</td><td class="r">8.42%</td><td class="r">7.90%</td><td class="r"><b class="m-pos">+0.52</b></td><td class="r">1.21 Cr</td><td class="r"><span class="m-fchip">&#9650; Added</span></td></tr><tr><td>Example Software Ltd</td><td>IT</td><td class="r">6.10%</td><td class="r">6.85%</td><td class="r"><b class="m-neg">&minus;0.75</b></td><td class="r">84.2 L</td><td class="r"><span class="m-fchip" style="background:var(--a-negbg);color:var(--a-negtext)">&#9660; Trimmed</span></td></tr><tr><td>Demo Motors Ltd</td><td>Auto</td><td class="r">2.05%</td><td class="r">&mdash;</td><td class="r"><b class="m-pos">+2.05</b></td><td class="r">22.6 L</td><td class="r"><span class="m-fchip">New</span></td></tr><tr><td>Sample Foods Ltd</td><td>FMCG</td><td class="r">3.30%</td><td class="r">3.28%</td><td class="r">+0.02</td><td class="r">40.1 L</td><td class="r"><span class="m-fchip" style="background:var(--a-card);color:var(--a-mut)">No change</span></td></tr><tr><td>Sample Metals Ltd</td><td>Metals</td><td class="r">&mdash;</td><td class="r">1.40%</td><td class="r"><b class="m-neg">&minus;1.40</b></td><td class="r">&mdash;</td><td class="r"><span class="m-fchip" style="background:var(--a-negbg);color:var(--a-negtext)">Exited</span></td></tr><tr><td>Sample Pharma Ltd</td><td>Healthcare</td><td class="r">4.76%</td><td class="r">4.10%</td><td class="r"><b class="m-pos">+0.66</b></td><td class="r">55.0 L</td><td class="r"><span class="m-fchip">&#9650; Added</span></td></tr></table></div></div><i class="mn">2</i><div class="m-tiles4" style="margin-top:8px"><div class="m-tile"><small>Top 5 weight</small><b class="">29.8%</b><small></small></div><div class="m-tile"><small>Top 10 weight</small><b class="">47.1%</b><small></small></div><div class="m-tile"><small>Number of stocks</small><b class="">62</b><small></small></div><div class="m-tile"><small>Biggest increase</small><b class="">Demo Motors Ltd</b><small>+2.05 pts</small></div></div></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo (existing SchemeLogo) instead of these initials; the logos cannot be used in this document. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p><ol><li>Month picker and change counts. Any month we have a disclosure for. Green is added or increased, red is exited or decreased, grey is no change, always with a sign or arrow as well.</li><li>Table. Weight, previous month, change, shares, status. Click a stock for its detail and for which funds hold it (E10). Holdings history is capped at 6 months today; the brief needs more (Q18).</li></ol>
```

### S22 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-hero"><div class="m-sbox focus" style="max-width:440px;width:100%"><span class="m-sic"></span>sample&times;</div><div class="m-dd" style="max-width:440px;margin-top:4px"><b class="m-t" style="font-size:9px">FUNDS</b><div class="m-fund"><i class="lg" style="background:#2563EB">ME</i><span>Meridian Flexi Cap Fund<small>Direct &middot; Flexi Cap &middot; &#8377;98,120 Cr &middot; 3Y 22.1%</small></span></div><div class="m-fund"><i class="lg" style="background:#0D9488">HA</i><span>Harbor Flexi Cap Fund<small>Direct &middot; Flexi Cap &middot; &#8377;67,210 Cr &middot; 3Y 20.4%</small></span></div><b class="m-t" style="font-size:9px">FUND MANAGERS</b><div class="m-fund"><i class="lg" style="background:#7C3AED">EM</i><span>Example Manager<small>Manages 3 schemes</small></span></div><b class="m-t" style="font-size:9px">STOCKS</b><div class="m-fund"><i class="lg" style="background:#9B9B9B">SB</i><span>Sample Bank Ltd<small>Held by 214 funds &middot; among funds with published holdings</small></span></div><b class="m-t" style="font-size:9px">FUND HOUSES</b><div class="m-fund"><i class="lg" style="background:#2563EB">ME</i><span>Meridian Mutual Fund<small>38 funds</small></span></div></div></div><i class="mn">1</i></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo (existing SchemeLogo) instead of these initials; the logos cannot be used in this document. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p><ol><li>Two new groups. A manager row opens the manager tab of their first fund (until a manager page exists); a stock row opens the list of funds that hold it. Manager names need a clean list (no master table today); stocks use the stock master. Phase and data limits in section 7 and Q18, Q19.</li></ol>
```

### S25 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; Flexi Cap &rsaquo; <b>Meridian Flexi Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">ME</i><div><h1 style="font-size:16px">Meridian Flexi Cap Fund</h1><div class="m-tags"><span class="m-pill">Direct</span><span class="m-pill">Growth</span><span class="m-pill">Flexi Cap</span><span class="m-pill">Meridian Mutual Fund</span><span class="m-pill nw" style="background:var(--a-posbg);color:var(--a-postext)">&#10003; You already hold this fund</span></div></div></div><div style="display:flex;gap:6px"><span class="m-btn ol nw">&#9733; In watchlist</span><span class="m-btn ol">+ Compare (1 of 3)</span><span class="m-btn ol nw">&#9998; Note</span></div></div><div class="m-tabs"><div class="m-tl"><span class="m-tp on">Overview</span><span class="m-tp">Portfolio</span><span class="m-tp">Performance</span><span class="m-tp">Risk</span><span class="m-tp">AUM &amp; Flows</span><span class="m-tp">Fund Manager</span><span class="m-tp">Expenses</span><span class="m-tp">News</span><span class="m-tp">Scheme Details</span></div></div>
<div class="m-two" style="grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);margin-bottom:10px"><div>
<div class="m-card"><div class="m-ch"><h3>Fund at a glance</h3><span class="m-sub">as of 20 Nov 2026</span></div>
<div style="display:flex;gap:14px;align-items:baseline"><div style="font:700 24px 'DM Sans'">&#8377;84.21</div><b class="m-pos" style="font-size:11px">&#9650; 0.84% today</b><span class="m-note">NAV <span class="m-ico" title="info">i</span></span></div>
<p style="font-size:10.5px;margin:6px 0"><b>In simple words.</b> Invests in companies of any size across India, with no fixed split between large, mid and small. Its returns move with the stock market, so values can fall a lot in some years.</p>
<p class="m-note nw" style="background:var(--a-card);padding:6px 8px;border-radius:8px">&#9432; A NAV of &#8377;84 isn&rsquo;t cheaper or dearer than one of &#8377;840: it is just the price of one unit. Compare returns, not NAVs.</p></div>
<div class="m-tiles4" style="margin-top:8px"><div class="m-tile"><small>Fund size</small><b>&#8377;98,120 Cr</b><small>Oct 2026</small></div><div class="m-tile"><small>Expense ratio</small><b>0.63%</b><small>Direct plan</small></div><div class="m-tile"><small>Category rank</small><b>1 of 44</b><small>3Y return</small></div><div class="m-tile"><small>Riskometer</small><b>Very High</b><small>Oct 2026</small></div><div class="m-tile"><small>52W high / low</small><b>88.9 / 71.4</b><small>5% below high</small></div><div class="m-tile"><small>Min SIP</small><b>&#8377;100</b><small>Lumpsum &#8377;500</small></div><div class="m-tile nw"><small>&#8377;5,000 a month since launch</small><b class="m-pos">&#8377;22.6 L</b><small>invested &#8377;8.3 L &middot; open calculator</small></div><div class="m-tile"><small>Benchmark</small><b>Nifty 500 TRI</b><small>beats it by 3.1% (3Y)</small></div></div></div>
<div><div class="m-card"><div class="m-ch"><h3>Fund report card</h3><span class="m-sub">vs similar funds</span></div><table class="m-t">
<tr><td>Returns</td><td>Better than 82% of flexi cap funds (3Y)</td><td class="r"><b>Above avg</b></td></tr><tr><td>Consistency</td><td>Beat its benchmark in 7 of 10 rolling 3Y periods</td><td class="r"><b>High</b></td></tr><tr><td>Risk</td><td>Very High on the SEBI riskometer</td><td class="r"><b>Very High</b></td></tr><tr><td>Cost</td><td>Cheaper than 61% of similar funds</td><td class="r"><b>Average</b></td></tr><tr><td>Fund size</td><td>Among the largest in its category</td><td class="r"><b>Large</b></td></tr><tr><td>Manager</td><td>Managing this fund for 7 years</td><td class="r"><b>7 yrs</b></td></tr></table>
<p class="m-note" style="margin-top:6px">Neutral descriptions from comparison with similar funds, not advice. <a style="color:var(--a-postext);font-weight:700">How tags are set</a></p></div>
<div class="m-card nw" style="margin-top:8px"><div class="m-ch"><h3>Fit with your portfolio</h3><span class="m-sub">Family Combined</span></div><p style="font-size:10.5px;margin:0">You already hold this fund (Rahul, Priya). <b>18%</b> of its stocks overlap with the rest of your funds.</p></div></div></div>
<div class="m-card"><div class="m-ch"><h3>What changed this month</h3><span class="m-sub">Oct 2026 vs Sep 2026</span></div><div style="display:flex;gap:6px;flex-wrap:wrap"><span class="m-fchip">+ 3 new stocks</span><span class="m-fchip" style="background:var(--a-negbg);color:var(--a-negtext)">&minus; 2 stocks exited</span><span class="m-fchip">&#9650; Banking exposure up</span><span class="m-fchip" style="background:var(--a-negbg);color:var(--a-negtext)">&#9660; IT exposure down</span><span class="m-fchip" style="background:var(--a-card);color:var(--a-mut)">= Same fund manager</span><span class="m-fchip" style="background:var(--a-card);color:var(--a-mut)">= Expense ratio unchanged</span></div></div>
<p class="m-note" style="margin-top:8px">Every tab follows the same order: the plain answer first, then charts, then full tables behind &ldquo;Show all&rdquo;. No Simple/Detailed switch.</p></div></div></div></div></div><p class="m-disc">Fund names and prices are made up. In the app each fund house shows its official logo. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p>
```
