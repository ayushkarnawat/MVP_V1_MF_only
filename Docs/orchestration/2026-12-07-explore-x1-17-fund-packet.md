# Antigravity packet X1-17: Explore fund page: header, facts band, Overview tab

**DRAFT** (7 Dec 2026). Not ready to send. It needs (1) the Codex foundation merged (X1-13 parts a and b), (2) the red tests of handoff H1-RT3, (3) the fund page frame from X1-14 merged (it is), and (4) the owner's yes on the open points in section 6 (several items in the S25 mockup have no data in release 1).

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x1-fund`. Branch: `ag/x1-fund`. New folder and project. Cut from `batch/explore-candidate after X1 is merged (until then `batch/x1`)`.

## 1. Status and parent
Plan card X1-17 (`Docs/superpowers/plans/2026-12-07-explore-x1-search-fund-page-plan.md`), test id prefix `ex-fund-`. Backend: Tasks X1-4 (not-held summary), X1-10 (`GET /explore/funds/{id}/overview`). Frame: Task X1-14 (`FundPageFrame` with `mode="explore"`). Owner decisions OD-1 (tabs hidden until ready), OD-2 (report card and what-changed hidden).

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S25 | 1 | `Docs/orchestration/explore-mockups/S25/01-overview-layered-instead-of-switched.html` | `Docs/orchestration/explore-mockups/S25/01-overview-layered-instead-of-switched.png` | `Docs/orchestration/explore-mockups/S25/01-overview-layered-instead-of-switched.tree.json` |
| S4 | 1 | `Docs/orchestration/explore-mockups/S4/01-meridian-flexi-cap-fund-overview.html` | `Docs/orchestration/explore-mockups/S4/01-meridian-flexi-cap-fund-overview.png` | `Docs/orchestration/explore-mockups/S4/01-meridian-flexi-cap-fund-overview.tree.json` |
| S4 | 2 | `Docs/orchestration/explore-mockups/S4/02-same-page-for-a-fund-the-family-holds.html` | `Docs/orchestration/explore-mockups/S4/02-same-page-for-a-fund-the-family-holds.png` | `Docs/orchestration/explore-mockups/S4/02-same-page-for-a-fund-the-family-holds.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: `/explore/funds/:schemeId` (`paths.explore.fund(id)`), Overview tab. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY: the fund header (logo tile, name, plan and option pills, category, fund house, the held badge, the Note control; the star and compare-count controls are optional props that render nothing until X2 and X3), the nine-tab strip showing **only tabs whose `ready` is true** (Overview, Portfolio, Performance, Risk; OD-1), and on the Overview tab: the fund-at-a-glance facts band (NAV with its as-of date, fund size, expense ratio, 3 year return, 52 week high and low, "launched about"), the held tiles above it when the fund is held (S4 state 2: reuse the existing `StatBand` from `features/individual-fund/overview`, import it, do not copy it), and two named slots that other cards fill: `fitSlot` (X1-19) and `calcSlot` (X1-18). **Do not build and render nothing for:** the Unifolio score and rank (flag off), the fund report card and "what changed this month" (OD-2: their payload says `unavailable, not_computed_yet`), the "In simple words" paragraph (needs the category explainers of X2), minimum SIP, category rank, riskometer and the benchmark beats-it line (no field in the release 1 payload; X4 adds them).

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

### S4 state 1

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
Flexi Cap
Meridian Mutual Fund
Not in your portfolio
+ Add to compare
Add Investment
1
Overview
Insights
Fund facts
replaces “Your holding”
NAV
₹84.21
as of 6 Nov
Fund size
₹98,120 Cr
Sep 2026 average
Expense ratio
0.63%
Direct plan
3 year return
22.1%
CAGR
78
Good
Unifolio Fund Score, within Flexi Cap Direct plans
How this is calculated
2
Fit with your portfolio
Look-through as of 31 Oct 2026
18%
overlap by stock
Shares
11 stocks
with
4 of your funds
. Descriptive only: it shows what you already own, not what to do.
Shared stock
In this fund
In your portfolio
Held via
Sample Bank Ltd
6.1%
3.9%
3 of your funds
Example Software Ltd
5.4%
2.8%
2 of your funds
Demo Motors Ltd
4.3%
1.7%
2 of your funds
Sample Energy Ltd
3.9%
1.1%
1 of your funds
3
Performance
1M
3M
6M
1Y
3Y
5Y
All
Fund 21.4%
Nifty 500 TRI 17.9%
Category 16.2%
60%
40%
20%
0%
Nov 2025
Mar 2026
Nov 2026
4
Returns
Inception view only here
1M
3M
6M
1Y
3Y
5Y
Since launch
Fund
1.8%
4.2%
9.6%
21.4%
22.1%
24.0%
19.7%
Nifty 500 TRI
1.1%
3.0%
7.1%
17.9%
18.6%
20.4%
16.0%
Category
1.3%
3.4%
7.9%
16.2%
18.9%
20.0%
15.2%
Up to one year absolute, longer periods annualised. Direct plan, to 6 Nov 2026.
Risk metrics
(3Y)
Volatility
13.1%
Moderate
Max drawdown
−14.2%
Low
Sharpe
1.08
Good
Beta
0.94
Lower risk
Top 10 holdings
(38 stocks)
View all ›
1 · Sample Bank Ltd
6.10%
2 · Example Software Ltd
5.42%
3 · Demo Motors Ltd
4.31%
4 · Sample Energy Ltd
3.88%
5 · Example Finance Ltd
3.54%
Disclosure as of 30 Sep 2026.
Fund allocation
Market cap
Sector
Asset type
Large cap 62%
Mid cap 22%
Small cap 16%
Fund manager
EM
Example Manager
Managing since Apr 2019 · 7.6 years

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
div.m-title.chg |
div.l |
i.lg.xl | background:#2563EB
div |
h1 | font-size:16px
div.m-tags |
span.m-pill |
span.m-pill |
span.m-pill |
span.m-pill.pos |
div | display:flex; gap:6px
span.m-btn.ol |
span.m-btn.dis |
i.mn |
div.m-tabs |
div.m-tl |
span.m-tp.on |
span.m-tp |
div.m-grid2 | grid-template-columns:minmax(0,1.9fr) minmax(0,1fr); margin-bottom:10px
div.m-card.chg | margin:0
div.m-ch |
h3 |
span.m-sub |
div.m-tiles4 |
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
b.m-pos |
small |
div.m-card | margin:0; display:flex; gap:10px; align-items:center
span.m-ring.lgr | --p:78
span |
div |
b | font-size:12px
p.m-note |
a.m-note | color:var(--a-postext); font-weight:700
i.mn |
div.m-card.nw |
div.m-ch |
h3 |
span.m-sub |
div | display:flex; gap:14px; align-items:center; flex-wrap:wrap
div |
div | font:700 24px 'DM Sans'
p.m-note |
div | flex:1; min-width:160px
div.m-bar |
p | font-size:10px; margin-top:5px
b |
b |
div.m-tw | margin-top:8px
table.m-t |
tr |
th |
th.r |
th.r |
th |
tr |
td |
td.r |
td.r |
td |
tr |
td |
td.r |
td.r |
td |
tr |
td |
td.r |
td.r |
td |
tr |
td |
td.r |
td.r |
td |
i.mn |
div.m-two |
div |
div.m-card |
div.m-ch |
h3 |
span.m-seg |
span |
span |
span |
span.on |
span |
span |
span |
div.m-lgd |
span |
span |
span |
svg.m-chart |
text |
text |
text |
text |
text |
text |
text |
i.mn |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div.m-tw |
table.m-t |
tr |
th.r |
th.r |
th.r |
th.r |
th.r |
th.r |
th.r |
tr |
td |
td.r |
td.r |
td.r |
td.r |
td.r |
td.r |
td.r |
tr |
td |
td.r |
td.r |
td.r |
td.r |
td.r |
td.r |
td.r |
tr |
td |
td.r |
td.r |
td.r |
td.r |
td.r |
td.r |
td.r |
p.m-note | margin-top:4px
div |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div.m-kv |
span |
span |
span.m-band.m |
span |
span |
span.m-band.l |
span |
span |
span.m-band.l |
span |
span |
span.m-band.l |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
span.m-sub |
div.m-ch | margin-bottom:5px
span |
b |
div.m-ch | margin-bottom:5px
span |
b |
div.m-ch | margin-bottom:5px
span |
b |
div.m-ch | margin-bottom:5px
span |
b |
div.m-ch | margin-bottom:5px
span |
b |
p.m-note |
div.m-card |
div.m-ch |
h3 |
span.m-seg |
span.on |
span |
span |
div | display:flex; gap:10px; align-items:center
div.m-donut | background:conic-gradient(#2563EB 0 62%,#0D9488 62% 84%,#D97706 84% 100%)
div | font-size:9.5px; line-height:1.7
div |
i.m-lgd | margin:0
div |
i.m-lgd | margin:0
div |
i.m-lgd | margin:0
div.m-card |
div.m-ch |
h3 |
div | display:flex; gap:8px; align-items:center
span.lg | background:#6B7280; width:26px; height:26px; border-radius:50%
div |
b |
p.m-note |

Notes:
1. Header. Breadcrumb starts at Explore (today it is hard-wired to Investments). A “Not in your portfolio” pill. “Add to compare” is new; “Add Investment” stays greyed with “Coming soon”.
2. Fund facts and score. Replace the five personal tiles. The score card is the existing one, shown here (Q4 answered C), subject to legal sign-off.
3. Fit with your portfolio. New. Overlap by stock with what the family holds, from the stored look-through (section 7, E7). Wording stays descriptive. Ships in Phase 1 with the fund page (Q12 answered 12 Nov). Locked with a prompt when there is no portfolio (S4b).
4. Everything else is the page as built: chart, returns (Inception only), risk, holdings, allocation, manager. Hidden in this mode: Your Investment Details, the Actual XIRR toggle, folios and rupee amounts in the donut.
```

### S4 state 2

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
Harbor Flexi Cap Fund
HA
Harbor Flexi Cap Fund
Direct
Flexi Cap
Harbor Mutual Fund
You already hold this fund
+ Add to compare
Add Investment
Your holding
Family Combined
Current value
₹3,42,100
7.4% of portfolio
Invested
₹2,80,000
Total gain
+₹62,100
22.2%
XIRR
18.9%
A fund the family holds opens the usual page with the family’s own tiles, from either entry point. Nothing is hidden and nothing redirects.

Elements:
div.m-wrap |
div.m-app.h420 |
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
i.lg.xl | background:#D97706
div |
h1 | font-size:16px
div.m-tags |
span.m-pill |
span.m-pill |
span.m-pill |
span.m-fchip.nw |
div | display:flex; gap:6px
span.m-btn.ol |
span.m-btn.dis |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div.m-tiles4 |
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
div.m-tile |
small |
b.m-pos |
small.m-pos |
div.m-tile |
small |
b |
p.m-note |

Notes:
```

## 4. Every string, verbatim

All strings by key in `exploreCopy.ts` (read-only for you). The numbers, names and dates in the mockup are illustrative: they come from props or the API, never from copy. A string the mockup shows that has no key is reported under "strings flagged NEW" and left out of the code; the red-test handoff adds approved keys.

## 5. DOM, test ids, buttons, roles

Files and props (under `frontend/src/features/explore/`): `ExploreFundPage.tsx` (route component: reads `schemeId`, loads the not-held-capable summary through the existing individual-fund summary hook and the overview through `useExploreSection<OverviewResponse>`; renders `FundPageFrame mode="explore"` and the active tab), `components/FundHeader.tsx` `{ summary: FundSummary; held: boolean; onNote?: () => void; star?: ReactNode; compare?: ReactNode }`, `components/FundFactsBand.tsx` `{ facts: OverviewFacts; asOf: string }`, `components/OverviewTab.tsx` `{ summary; overview; fitSlot: ReactNode; calcSlot: ReactNode }`. Test ids: `ex-fund-page`, `ex-fund-header`, `ex-fund-held-badge`, `ex-fund-tabs`, `ex-fund-facts`, `ex-fund-fit-slot`, `ex-fund-calc-slot`.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| not held | `summary_not_held.json`, `overview.json` | header with "Not in your portfolio", facts band, both slots | S4 state 1, S25 |
| held | a held summary fixture | header with the held badge, the existing holding tiles above the facts band | S4 state 2 |
| overview loading or failed | overview pending or failed | `SectionState` in the facts band only; header and tabs always show | S8 d |
| hidden regions | default flags | no score, rank, report card or what-changed element in the DOM (a test proves it) | S25 |
| young fund | `facts.return_3y_pct` null | the 3 year tile shows the "too new" note (X1-21 component) | S8 f |

Open points for the owner: (1) The mockup shows items with no data in release 1 (listed in section 3); they are left out, not faked. (2) **Note** control: no destination exists in release 1; it renders only when `onNote` is passed, and the page passes nothing yet. (3) The held view reuses the portfolio tiles exactly as the frame renders them (X1-14); no second design.

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Header and tab strip full width of the content column; the facts band is a grid of tiles with equal gaps, wrapping at narrow widths; the slots stack below it in the order fit then calculator. Read the exact boxes below at 1440; at 1280 and 1536 tiles reflow, the gaps stay.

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

### S4 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 1170 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 1170 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-two | 175 | 640 | 1232 | 555 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card nw | 175 | 397 | 1232 | 217 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card | 175 | 640 | 756 | 350 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-chart | 191 | 705 | 724 | 271 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| steps | 16 | 1261 | 582 | 259 | 13.5px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-side | 33 | 59 | 132 | 1136 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tw | 191 | 482 | 1200 | 118 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-t | 191 | 482 | 1200 | 118 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-grid2 | 175 | 260 | 1232 | 111 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 175 | 1016 | 756 | 161 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card chg | 175 | 260 | 801 | 111 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card | 941 | 772 | 466 | 170 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-tw | 191 | 1053 | 724 | 93 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-t | 191 | 1053 | 724 | 93 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 941 | 952 | 466 | 143 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card | 941 | 640 | 466 | 121 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-title chg | 175 | 138 | 1232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-card | 986 | 260 | 421 | 111 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-tabs | 175 | 210 | 1232 | 38 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 16px |
| m-tiles4 | 191 | 297 | 769 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 941 | 1105 | 466 | 80 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-kv | 957 | 677 | 434 | 70 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 1218 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 407 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |

### S4 state 2: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 420 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h420 | 16 | 42 | 1408 | 420 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 175 | 194 | 1232 | 111 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-tiles4 | 191 | 231 | 1200 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-side | 33 | 59 | 132 | 282 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 468 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 414 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 208 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tile | 191 | 231 | 294 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 493 | 231 | 294 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 795 | 231 | 294 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 1097 | 231 | 294 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-note | 175 | 315 | 410 | 27 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| c | 258 | 17 | 489 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-tags | 221 | 160 | 368 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 69 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| m-btn ol | 1190 | 147 | 109 | 29 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| on nw | 33 | 115 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 289 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 317 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| m-fchip nw | 457 | 160 | 131 | 23 | 9.5px 700 | rgb(21, 128, 61) | rgba(0, 0, 0, 0) | 99px |
| m-btn dis | 1304 | 147 | 103 | 29 | 10.5px 700 | rgb(155, 155, 155) | rgb(245, 245, 245) | 99px |
| m-pill | 340 | 160 | 113 | 23 | 9.5px 700 | rgb(113, 113, 113) | rgb(255, 255, 255) | 99px |
| m-sel | 1258 | 70 | 106 | 24 | 10px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 8px |
| m-btn ol | 1105 | 68 | 74 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |

## 9. Accessibility and keyboard

Every control is a real button or link with a visible label or `aria-label`; focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. A region whose data is `unavailable` renders its state component, never an empty box. The tab strip is a `tablist` with `tab` roles and arrow-key navigation; only the active panel is in the tab order.

## 10. Red tests and fixtures

Red tests (Codex, handoff H1-RT3, branch `batch/x1-rt3`): `ExploreFundPage.test.tsx`, `components/FundHeader.test.tsx`, `FundFactsBand.test.tsx`, `OverviewTab.test.tsx`. Fixtures from the merged goldens (`overview.json`, `summary_not_held.json`) plus a hand-written held summary. One test proves the hidden regions are absent from the DOM; one proves only ready tabs render.

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/explore/ExploreFundPage.tsx`, `components/FundHeader.tsx`, `components/FundFactsBand.tsx`, `components/OverviewTab.tsx`. Allowed: only the files named in this section. Forbidden: everything else, in particular `backend/**`, `frontend/src/shell/**` (Claude flips the route live after review), `frontend/src/features/individual-fund/**` (read it, import from it, never edit it), `exploreCopy.ts` and the other Codex foundation files (read-only: a string or helper you need and cannot find is reported, not added), the red-test files, and any existing screen. A file you need outside the list is reported, not edited.

## 12. Commands

Only `wave-fe-check.sh ag-explore-x1-fund test src/features/explore`, `types`, `lint src/features/explore`, and `build` at the end. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X1-17
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x1-fund (branch ag/x1-fund). Read this packet top to bottom, then the red tests listed in section 10. Show the tests failing, build only the allowed files until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. Build only the regions named in section 3; the mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only.
```

## Appendix A. Reference markup (verbatim, light)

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

### S4 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; Flexi Cap &rsaquo; <b>Meridian Flexi Cap Fund</b></div><div class="m-title chg"><div class="l"><i class="lg xl" style="background:#2563EB">ME</i><div><h1 style="font-size:16px">Meridian Flexi Cap Fund</h1><div class="m-tags"><span class="m-pill">Direct</span><span class="m-pill">Flexi Cap</span><span class="m-pill">Meridian Mutual Fund</span><span class="m-pill pos">Not in your portfolio</span></div></div></div><div style="display:flex;gap:6px"><span class="m-btn ol">+ Add to compare</span><span class="m-btn dis">Add Investment</span></div></div><i class="mn">1</i><div class="m-tabs"><div class="m-tl"><span class="m-tp on">Overview</span><span class="m-tp">Insights</span></div></div><div class="m-grid2" style="grid-template-columns:minmax(0,1.9fr) minmax(0,1fr);margin-bottom:10px"><div class="m-card chg" style="margin:0"><div class="m-ch"><h3>Fund facts</h3><span class="m-sub">replaces &ldquo;Your holding&rdquo;</span></div><div class="m-tiles4"><div class="m-tile"><small>NAV</small><b>&#8377;84.21</b><small>as of 6 Nov</small></div><div class="m-tile"><small>Fund size</small><b>&#8377;98,120 Cr</b><small>Sep 2026 average</small></div><div class="m-tile"><small>Expense ratio</small><b>0.63%</b><small>Direct plan</small></div><div class="m-tile"><small>3 year return</small><b class="m-pos">22.1%</b><small>CAGR</small></div></div></div><div class="m-card" style="margin:0;display:flex;gap:10px;align-items:center"><span class="m-ring lgr" style="--p:78"><span>78</span></span><div><b style="font-size:12px">Good</b><p class="m-note">Unifolio Fund Score, within Flexi Cap Direct plans</p><a class="m-note" style="color:var(--a-postext);font-weight:700">How this is calculated</a></div></div></div><i class="mn">2</i><div class="m-card nw"><div class="m-ch"><h3>Fit with your portfolio</h3><span class="m-sub">Look-through as of 31 Oct 2026</span></div><div style="display:flex;gap:14px;align-items:center;flex-wrap:wrap"><div><div style="font:700 24px 'DM Sans'">18%</div><p class="m-note">overlap by stock</p></div><div style="flex:1;min-width:160px"><div class="m-bar"><i style="width:18%;background:var(--a-pos)"></i></div><p style="font-size:10px;margin-top:5px">Shares <b>11 stocks</b> with <b>4 of your funds</b>. Descriptive only: it shows what you already own, not what to do.</p></div></div><div class="m-tw" style="margin-top:8px"><table class="m-t"><tr><th>Shared stock</th><th class="r">In this fund</th><th class="r">In your portfolio</th><th>Held via</th></tr><tr><td>Sample Bank Ltd</td><td class="r">6.1%</td><td class="r">3.9%</td><td>3 of your funds</td></tr><tr><td>Example Software Ltd</td><td class="r">5.4%</td><td class="r">2.8%</td><td>2 of your funds</td></tr><tr><td>Demo Motors Ltd</td><td class="r">4.3%</td><td class="r">1.7%</td><td>2 of your funds</td></tr><tr><td>Sample Energy Ltd</td><td class="r">3.9%</td><td class="r">1.1%</td><td>1 of your funds</td></tr></table></div></div><i class="mn">3</i><div class="m-two"><div><div class="m-card"><div class="m-ch"><h3>Performance</h3><span class="m-seg"><span>1M</span><span>3M</span><span>6M</span><span class="on">1Y</span><span>3Y</span><span>5Y</span><span>All</span></span></div><div class="m-lgd"><span><i style="background:#0D9488"></i>Fund 21.4%</span><span><i style="background:#2563EB"></i>Nifty 500 TRI 17.9%</span><span><i style="background:#9B9B9B"></i>Category 16.2%</span></div><svg class="m-chart" viewBox="0 0 320 120" role="img" aria-label="Performance chart, illustrative"><g stroke="var(--a-div)" stroke-width="0.6"><line x1="20" y1="15" x2="316" y2="15"/><line x1="20" y1="45" x2="316" y2="45"/><line x1="20" y1="75" x2="316" y2="75"/><line x1="20" y1="105" x2="316" y2="105"/></g><text x="2" y="18">60%</text><text x="2" y="48">40%</text><text x="2" y="78">20%</text><text x="8" y="108">0%</text><polyline fill="none" stroke="#9B9B9B" stroke-width="1.4" points="20,105 50,98 80,96 110,84 140,80 170,70 200,64 230,58 260,48 290,44 316,38"/><polyline fill="none" stroke="#2563EB" stroke-width="1.4" points="20,105 50,97 80,94 110,80 140,76 170,64 200,58 230,50 260,40 290,35 316,30"/><polyline fill="none" stroke="#0D9488" stroke-width="1.8" points="20,105 50,95 80,90 110,72 140,68 170,52 200,46 230,36 260,26 290,22 316,16"/><text x="22" y="117">Nov 2025</text><text x="150" y="117">Mar 2026</text><text x="280" y="117">Nov 2026</text></svg></div><i class="mn">4</i><div class="m-card"><div class="m-ch"><h3>Returns</h3><span class="m-sub">Inception view only here</span></div><div class="m-tw"><table class="m-t"><tr><th></th><th class="r">1M</th><th class="r">3M</th><th class="r">6M</th><th class="r">1Y</th><th class="r">3Y</th><th class="r">5Y</th><th class="r">Since launch</th></tr><tr><td>Fund</td><td class="r">1.8%</td><td class="r">4.2%</td><td class="r">9.6%</td><td class="r">21.4%</td><td class="r">22.1%</td><td class="r">24.0%</td><td class="r">19.7%</td></tr><tr><td>Nifty 500 TRI</td><td class="r">1.1%</td><td class="r">3.0%</td><td class="r">7.1%</td><td class="r">17.9%</td><td class="r">18.6%</td><td class="r">20.4%</td><td class="r">16.0%</td></tr><tr><td>Category</td><td class="r">1.3%</td><td class="r">3.4%</td><td class="r">7.9%</td><td class="r">16.2%</td><td class="r">18.9%</td><td class="r">20.0%</td><td class="r">15.2%</td></tr></table></div><p class="m-note" style="margin-top:4px">Up to one year absolute, longer periods annualised. Direct plan, to 6 Nov 2026.</p></div></div><div><div class="m-card"><div class="m-ch"><h3>Risk metrics <span class="m-sub">(3Y)</span></h3></div><div class="m-kv"><span>Volatility</span><span>13.1% <span class="m-band m">Moderate</span></span><span>Max drawdown</span><span>&minus;14.2% <span class="m-band l">Low</span></span><span>Sharpe</span><span>1.08 <span class="m-band l">Good</span></span><span>Beta</span><span>0.94 <span class="m-band l">Lower risk</span></span></div></div><div class="m-card"><div class="m-ch"><h3>Top 10 holdings <span class="m-sub">(38 stocks)</span></h3><span class="m-sub">View all &rsaquo;</span></div><div class="m-ch" style="margin-bottom:5px"><span>1 &middot; Sample Bank Ltd</span><b>6.10%</b></div><div class="m-ch" style="margin-bottom:5px"><span>2 &middot; Example Software Ltd</span><b>5.42%</b></div><div class="m-ch" style="margin-bottom:5px"><span>3 &middot; Demo Motors Ltd</span><b>4.31%</b></div><div class="m-ch" style="margin-bottom:5px"><span>4 &middot; Sample Energy Ltd</span><b>3.88%</b></div><div class="m-ch" style="margin-bottom:5px"><span>5 &middot; Example Finance Ltd</span><b>3.54%</b></div><p class="m-note">Disclosure as of 30 Sep 2026.</p></div><div class="m-card"><div class="m-ch"><h3>Fund allocation</h3><span class="m-seg"><span class="on">Market cap</span><span>Sector</span><span>Asset type</span></span></div><div style="display:flex;gap:10px;align-items:center"><div class="m-donut" style="background:conic-gradient(#2563EB 0 62%,#0D9488 62% 84%,#D97706 84% 100%)"></div><div style="font-size:9.5px;line-height:1.7"><div><i class="m-lgd" style="margin:0"><i style="background:#2563EB"></i></i>Large cap 62%</div><div><i class="m-lgd" style="margin:0"><i style="background:#0D9488"></i></i>Mid cap 22%</div><div><i class="m-lgd" style="margin:0"><i style="background:#D97706"></i></i>Small cap 16%</div></div></div></div><div class="m-card"><div class="m-ch"><h3>Fund manager</h3></div><div style="display:flex;gap:8px;align-items:center"><span class="lg" style="background:#6B7280;width:26px;height:26px;border-radius:50%">EM</span><div><b>Example Manager</b><p class="m-note">Managing since Apr 2019 &middot; 7.6 years</p></div></div></div></div></div></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p>
<ol class="steps"><li><i class="mn">1</i><span><b>Header.</b> Breadcrumb starts at Explore (today it is hard-wired to Investments). A &ldquo;Not in your portfolio&rdquo; pill. &ldquo;Add to compare&rdquo; is new; &ldquo;Add Investment&rdquo; stays greyed with &ldquo;Coming soon&rdquo;.</span></li><li><i class="mn">2</i><span><b>Fund facts and score.</b> Replace the five personal tiles. The score card is the existing one, shown here (Q4 answered C), subject to legal sign-off.</span></li><li><i class="mn">3</i><span><b>Fit with your portfolio.</b> New. Overlap by stock with what the family holds, from the stored look-through (section 7, E7). Wording stays descriptive. Ships in Phase 1 with the fund page (Q12 answered 12 Nov). Locked with a prompt when there is no portfolio (S4b).</span></li><li><i class="mn">4</i><span><b>Everything else</b> is the page as built: chart, returns (Inception only), risk, holdings, allocation, manager. Hidden in this mode: Your Investment Details, the Actual XIRR toggle, folios and rupee amounts in the donut.</span></li></ol>
```

### S4 state 2

```html
<div class="m-wrap"><div class="m-app h420"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; Flexi Cap &rsaquo; <b>Harbor Flexi Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#D97706">HA</i><div><h1 style="font-size:16px">Harbor Flexi Cap Fund</h1><div class="m-tags"><span class="m-pill">Direct</span><span class="m-pill">Flexi Cap</span><span class="m-pill">Harbor Mutual Fund</span><span class="m-fchip nw">You already hold this fund</span></div></div></div><div style="display:flex;gap:6px"><span class="m-btn ol">+ Add to compare</span><span class="m-btn dis">Add Investment</span></div></div><div class="m-card"><div class="m-ch"><h3>Your holding</h3><span class="m-sub">Family Combined</span></div><div class="m-tiles4"><div class="m-tile"><small>Current value</small><b>&#8377;3,42,100</b><small>7.4% of portfolio</small></div><div class="m-tile"><small>Invested</small><b>&#8377;2,80,000</b></div><div class="m-tile"><small>Total gain</small><b class="m-pos">+&#8377;62,100</b><small class="m-pos">22.2%</small></div><div class="m-tile"><small>XIRR</small><b>18.9%</b></div></div></div><p class="m-note">A fund the family holds opens the usual page with the family&rsquo;s own tiles, from either entry point. Nothing is hidden and nothing redirects.</p></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p>
```
