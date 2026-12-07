# Antigravity packet X1-18: SIP and lumpsum calculator (card, chart and Overview tile)

**DRAFT** (7 Dec 2026). Not ready to send. It needs (1) the Codex foundation merged (X1-13 parts a and b), (2) the red tests of handoff H1-RT3, and (3) the owner's yes on the open points in section 6.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x1-calc`. Branch: `ag/x1-calc`. New folder and project. Cut from `batch/explore-candidate after X1 is merged (until then `batch/x1`)`.

## 1. Status and parent
Plan card X1-18 (`Docs/superpowers/plans/2026-12-07-explore-x1-search-fund-page-plan.md`), test id prefix `ex-calc-`. Backend: Task X1-11 (`GET /explore/funds/{id}/calc-series`). Maths: the front end replay engine `calc/replay.ts` (X1-13 part b, merged); this card adds no maths.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S24 | 1 | `Docs/orchestration/explore-mockups/S24/01-sip-and-lumpsum-calculator.html` | `Docs/orchestration/explore-mockups/S24/01-sip-and-lumpsum-calculator.png` | `Docs/orchestration/explore-mockups/S24/01-sip-and-lumpsum-calculator.tree.json` |
| S14 | 1 | `Docs/orchestration/explore-mockups/S14/01-performance-tab-returns-rolling-returns-nav-.html` | `Docs/orchestration/explore-mockups/S14/01-performance-tab-returns-rolling-returns-nav-.png` | `Docs/orchestration/explore-mockups/S14/01-performance-tab-returns-rolling-returns-nav-.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: Performance tab of `/explore/funds/:schemeId`, plus the tile on the Overview tab. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY: the calculator card (note 1: SIP or lumpsum switch, amount with slider and quick chips, period presets, SIP date and frequency, optional yearly step-up), the four answers that update as you drag (note 2: invested, value today, gain, XIRR or CAGR), the growth chart with the fund, the benchmark and the money put in plus the one plain line about the biggest fall (note 3), and the assumptions text and disclaimer under every result (note 4). Also the Overview tile: "₹5,000 a month since launch" with the result and an "open calculator" link (S25). From S14 build only the part that already exists in the app: the returns table and the NAV chart are **reused from `features/individual-fund`** by the page, not rebuilt here. **Do not build:** rolling returns, 10 year view, the category line when `category_average` is null (the chart simply omits that series), "Copy link to this result", "Save to Journal" and "Try in What-If" (they render only if the optional props `onShare`, `onSaveToJournal`, `onTryWhatIf` are passed; the page passes none in release 1).

### S24 state 1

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
What if I had invested?
real past prices
SIP
Lumpsum
Monthly amount
₹5,000
Period
SIP date
5th of the month ▾
Monthly ▾
Raise my SIP by
10%
every year
Actual past prices of this plan and option. Units bought on the SIP date or the next working day. No tax, exit load or stamp duty taken off. Past performance may or may not be sustained in future.
Growth of your investment
Copy link to this result
✎ Save to Journal
Try in What-If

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
span.m-tp |
span.m-tp |
span.m-tp.on |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
div.m-two | grid-template-columns:minmax(0,0.9fr) minmax(0,1.6fr); gap:10px
div.m-card.nw |
div.m-ch |
h3 |
span.m-sub |
div.m-seg | margin-bottom:10px
span.on |
span |
div | font-size:10.5px; color:var(--a-mut)
div | display:flex; align-items:center; gap:8px
b | font:700 18px 'DM Sans'
div | font-size:10.5px; color:var(--a-mut)
div |
div | display:flex; gap:10px; align-items:center; font-size:10.5px; margin-bottom:6px
span | color:var(--a-mut)
span.m-sel |
span.m-sel |
label | display:flex; gap:6px; align-items:center; font-size:10.5px
b |
p.m-note | margin-top:10px
div |
div.m-tiles4 |
div.m-card | margin-top:8px
div.m-ch |
h3 |
span.m-sub |
div | display:flex; gap:6px; margin-top:8px
span.m-btn.ol |
span.m-btn.ol |
span.m-btn.ol |

Notes:
1. Inputs on one card: SIP or Lumpsum, amount (slider and quick chips), period presets, SIP date and frequency, optional yearly step-up.
2. Four answers that update as you drag: invested, value today, gain, XIRR or CAGR.
3. The chart adds the same money in the benchmark and the money put in; one plain insight line about the biggest fall on the way.
4. Assumptions in plain words and the disclaimer under every result. Share, save to Journal, try in What-If.
```

### S14 state 1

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
Growth of ₹10,000
NAV analysis
1M
3M
6M
1Y
3Y
5Y
10Y
Max
Fund
Benchmark
Category avg
52-week range
₹71.40 – ₹88.90
· today ₹84.21 (5.3% below high)
NAV alone does not show whether a fund is cheap or expensive.
1
Returns
Direct plan, to 20 Nov 2026
1M
6M
1Y
3Y
5Y
10Y
Since launch
This fund
1.8%
7.9%
16.2%
18.4%
21.0%
15.6%
17.1%
Benchmark
1.5%
6.4%
13.9%
15.3%
18.2%
13.4%
14.0%
Category avg
1.2%
6.1%
11.9%
15.3%
17.6%
13.0%
—
Difference
+0.3
+1.5
+2.3
+3.1
+2.8
+2.2
+3.1
2
Rolling 3 year returns
7 and 10 year views need more history
Average
16.8%
Best
29.4%
Worst
6.2%
Positive
100%
Median
16.1%
Beat benchmark
78%
of periods
Windows
1Y 3Y 5Y 7Y 10Y
Category median
15.0%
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
span.m-tp |
span.m-tp.on |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-seg |
span.on |
span |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div | display:flex; justify-content:space-between; align-items:center
span.m-seg |
span |
span |
span |
span.on |
span |
span |
span |
span |
div.m-lgd |
span |
span |
span |
svg.m-chart |
div | font-size:9.5px
b |
div.m-rng |
p.m-note |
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
tr |
td |
td.r |
td.r |
td.r |
td.r |
td.r |
td.r |
td.r |
i.mn |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div.m-tiles4 |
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
div.m-tiles4 | margin-top:6px
div.m-tile |
small |
b |
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
div.m-tile |
small |
b |
i.mn |

Notes:
1. Interactive chart and 52 week range. The existing performance chart, with the 10Y range added. The note on NAV is from the brief.
2. Returns table. Existing, plus 10 year and the difference row. Up to a year is absolute, longer is annualised (Q16).
3. Rolling returns. Today the app offers 1, 3 and 5 year windows as a chart only. Average, best, worst, median, share positive, share beating the benchmark and the 7 and 10 year windows are new.
```

## 4. Every string, verbatim

All strings by key in `exploreCopy.ts` (read-only for you). The numbers, names and dates in the mockup are illustrative: they come from props or the API, never from copy. A string the mockup shows that has no key is reported under "strings flagged NEW" and left out of the code; the red-test handoff adds approved keys.

## 5. DOM, test ids, buttons, roles

Files and props (under `frontend/src/features/explore/`): `components/CalculatorCard.tsx` `{ series: CalcSeries; initial?: Partial<CalcInput>; onShare?; onSaveToJournal?; onTryWhatIf? }` (calls `replay(series.fund, input)` from `calc/replay.ts`; no network after the series is loaded), `components/CalcResultChart.tsx` `{ result: CalcResult }`, `components/CalcTile.tsx` `{ series: CalcSeries; onOpen: () => void }` (default SIP ₹5,000 monthly since launch). Defaults from the brief: ₹5,000 a month since launch; ₹1 lakh lumpsum. Test ids: `ex-calc-card`, `ex-calc-mode`, `ex-calc-amount`, `ex-calc-period`, `ex-calc-result-invested`, `ex-calc-result-value`, `ex-calc-result-gain`, `ex-calc-result-return`, `ex-calc-chart`, `ex-calc-insight`, `ex-calc-disclaimer`, `ex-calc-tile`.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| SIP default | `calc_series.json`, default input | card with SIP defaults, four answers, chart, insight, disclaimer | S24 |
| lumpsum | mode switched | amount default ₹1 lakh, no SIP date or step-up controls | S24 |
| step-up | step-up on | invested grows yearly; the golden replay numbers | S24 |
| young fund | `longest_period_months` smaller than a preset | presets longer than the fund are disabled with the "too new" note | S8 f |
| no benchmark | `benchmark` values null | chart without the benchmark line, no error | S24 |
| series loading or failed | pending or failed | `SectionState`; the Overview tile shows nothing | S8 d |

Open points for the owner: (1) The S14 returns table and chart are reused as built; confirm that is what "returns table and chart only" means. (2) Share, Journal and What-If controls are props only in release 1 (X3-7 adds the What-If link).

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Two columns at 1440 (inputs left, answers and chart right), stacked under 1024. The sliders and chips share a row. Read the exact boxes below.

### S24 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-two | 175 | 244 | 1232 | 383 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 625 | 312 | 782 | 278 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card nw | 175 | 244 | 440 | 324 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-side | 33 | 59 | 132 | 568 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-tiles4 | 625 | 244 | 782 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tabs | 175 | 194 | 1232 | 38 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 16px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 499 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 838 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-note | 191 | 514 | 408 | 40 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-tl | 182 | 201 | 601 | 24 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tile | 822 | 244 | 190 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 1217 | 244 | 190 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 625 | 244 | 190 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 1020 | 244 | 190 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-ch | 641 | 326 | 750 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tags | 221 | 160 | 453 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 237 | 17 | 389 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 69 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| m-ch | 191 | 258 | 408 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-btn ol | 625 | 600 | 133 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| m-pill nw | 525 | 160 | 149 | 23 | 9.5px 700 | rgb(21, 128, 61) | rgb(234, 251, 240) | 99px |
| on nw | 33 | 115 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 575 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |

### S14 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 1161 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 1161 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 175 | 244 | 1232 | 530 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-chart | 191 | 306 | 1200 | 412 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 175 | 800 | 1232 | 169 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card | 175 | 995 | 1232 | 165 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-side | 33 | 59 | 132 | 1127 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tw | 191 | 837 | 1200 | 118 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-t | 191 | 837 | 1200 | 118 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tiles4 | 191 | 1086 | 1200 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tiles4 | 191 | 1032 | 1200 | 48 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-tabs | 175 | 194 | 1232 | 38 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 16px |
| m-disc | 18 | 1209 | 518 | 56 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 258 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 814 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 1009 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tile | 191 | 1086 | 294 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 493 | 1086 | 294 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 795 | 1086 | 294 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 1097 | 1086 | 294 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| l | 175 | 138 | 346 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tl | 182 | 201 | 601 | 24 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tile | 191 | 1032 | 294 | 48 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 493 | 1032 | 294 | 48 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 795 | 1032 | 294 | 48 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |

## 9. Accessibility and keyboard

Every control is a real button or link with a visible label or `aria-label`; focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. A region whose data is `unavailable` renders its state component, never an empty box. Sliders are `input type=range` with an accessible name and a live value; the four answers are in an `aria-live=polite` region that announces on change, throttled; chips are buttons with `aria-pressed`.

## 10. Red tests and fixtures

Red tests (Codex, handoff H1-RT3): `CalculatorCard.test.tsx`, `CalcResultChart.test.tsx`, `CalcTile.test.tsx`. The numbers come from `calc/replay.golden.json`. One test counts fetches and fails if any occurs after the first series load; one asserts a slider change updates the answers in under 50 ms (fake timers and a performance mark).

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/explore/components/CalculatorCard.tsx`, `CalcResultChart.tsx`, `CalcTile.tsx`. Allowed: only the files named in this section. Forbidden: everything else, in particular `backend/**`, `frontend/src/shell/**` (Claude flips the route live after review), `frontend/src/features/individual-fund/**` (read it, import from it, never edit it), `exploreCopy.ts` and the other Codex foundation files (read-only: a string or helper you need and cannot find is reported, not added), the red-test files, and any existing screen. A file you need outside the list is reported, not edited.

## 12. Commands

Only `wave-fe-check.sh ag-explore-x1-calc test src/features/explore`, `types`, `lint src/features/explore`, and `build` at the end. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X1-18
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x1-calc (branch ag/x1-calc). Read this packet top to bottom, then the red tests listed in section 10. Show the tests failing, build only the allowed files until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. Build only the regions named in section 3; the mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only.
```

## Appendix A. Reference markup (verbatim, light)

### S24 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; Flexi Cap &rsaquo; <b>Meridian Flexi Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">ME</i><div><h1 style="font-size:16px">Meridian Flexi Cap Fund</h1><div class="m-tags"><span class="m-pill">Direct</span><span class="m-pill">Growth</span><span class="m-pill">Flexi Cap</span><span class="m-pill">Meridian Mutual Fund</span><span class="m-pill nw" style="background:var(--a-posbg);color:var(--a-postext)">&#10003; You already hold this fund</span></div></div></div><div style="display:flex;gap:6px"><span class="m-btn ol nw">&#9733; In watchlist</span><span class="m-btn ol">+ Compare (1 of 3)</span><span class="m-btn ol nw">&#9998; Note</span></div></div><div class="m-tabs"><div class="m-tl"><span class="m-tp">Overview</span><span class="m-tp">Portfolio</span><span class="m-tp on">Performance</span><span class="m-tp">Risk</span><span class="m-tp">AUM &amp; Flows</span><span class="m-tp">Fund Manager</span><span class="m-tp">Expenses</span><span class="m-tp">News</span><span class="m-tp">Scheme Details</span></div></div>
<div class="m-two" style="grid-template-columns:minmax(0,0.9fr) minmax(0,1.6fr);gap:10px">
<div class="m-card nw" id="c24"><div class="m-ch"><h3>What if I had invested?</h3><span class="m-sub">real past prices</span></div>
<div class="m-seg" style="margin-bottom:10px"><span class="on" data-m="sip">SIP</span><span data-m="lump">Lumpsum</span></div>
<div style="font-size:10.5px;color:var(--a-mut)" id="c24-albl">Monthly amount</div>
<div style="display:flex;align-items:center;gap:8px"><b style="font:700 18px 'DM Sans'" id="c24-amt">&#8377;5,000</b></div>
<input type="range" id="c24-r" min="500" max="100000" step="500" value="5000" style="width:100%;accent-color:#22C55E" aria-label="Amount">
<div style="display:flex;gap:5px;flex-wrap:wrap;margin:4px 0 10px" id="c24-chips"></div>
<div style="font-size:10.5px;color:var(--a-mut)">Period</div>
<div style="display:flex;gap:5px;flex-wrap:wrap;margin:4px 0 10px" id="c24-per"></div>
<div id="c24-sipopts"><div style="display:flex;gap:10px;align-items:center;font-size:10.5px;margin-bottom:6px"><span style="color:var(--a-mut)">SIP date</span><span class="m-sel">5th of the month &#9662;</span><span class="m-sel">Monthly &#9662;</span></div>
<label style="display:flex;gap:6px;align-items:center;font-size:10.5px"><input type="checkbox" id="c24-step"> Raise my SIP by <b>10%</b> every year</label></div>
<p class="m-note" style="margin-top:10px">Actual past prices of this plan and option. Units bought on the SIP date or the next working day. No tax, exit load or stamp duty taken off. Past performance may or may not be sustained in future.</p>
</div>
<div><div class="m-tiles4" id="c24-res"></div>
<div class="m-card" style="margin-top:8px"><div class="m-ch"><h3>Growth of your investment</h3><span class="m-sub" id="c24-legend"></span></div>
<svg id="c24-svg" viewBox="0 0 520 180" style="width:100%;height:190px" aria-label="Growth chart"></svg>
<p style="font-size:10.5px;margin:4px 0 0" id="c24-insight"></p></div>
<div style="display:flex;gap:6px;margin-top:8px"><span class="m-btn ol">Copy link to this result</span><span class="m-btn ol">&#9998; Save to Journal</span><span class="m-btn ol">Try in What-If</span></div>
</div></div></div></div></div></div></div><p class="m-disc">Fund names and prices are made up. In the app each fund house shows its official logo. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p><ol><li>Inputs on one card: SIP or Lumpsum, amount (slider and quick chips), period presets, SIP date and frequency, optional yearly step-up.</li><li>Four answers that update as you drag: invested, value today, gain, XIRR or CAGR.</li><li>The chart adds the same money in the benchmark and the money put in; one plain insight line about the biggest fall on the way.</li><li>Assumptions in plain words and the disclaimer under every result. Share, save to Journal, try in What-If.</li></ol><script>/*c24*/(function(){
var root=document.getElementById('c24');if(!root)return;
function rng(s){return function(){s=(s*16807)%2147483647;return (s-1)/2147483646;};}
var r=rng(7),N=[],B=[],C=[],n=100,b=100,c=100,y0=2013;
for(var i=0;i<167;i++){var y=y0+Math.floor(i/12),m=i%12;var shock=(y===2020&&m===2)?-0.24:(y===2020&&m===1)?-0.07:(y===2022&&m<6)?-0.02:0;
var e=(r()-0.5)*0.09;n*=1+0.0125+e+shock;b*=1+0.0105+e*0.85+shock*0.95;c*=1+0.0112+e*0.9+shock;N.push(n);B.push(b);C.push(c);}
var L=N.length,mode='sip',amt=5000,per='Max',step=false;
var MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
function lbl(i){return MON[i%12]+' '+(y0+Math.floor(i/12));}
function inr(v){v=Math.round(v);if(v>=1e7)return '₹'+(v/1e7).toFixed(2)+' Cr';if(v>=1e5)return '₹'+(v/1e5).toFixed(2)+' L';return '₹'+v.toLocaleString('en-IN');}
function xirr(fl){var rr=0.12;for(var k=0;k<60;k++){var f=0,d=0;fl.forEach(function(x){var t=x[0]/12;f+=x[1]/Math.pow(1+rr,t);d+=-t*x[1]/Math.pow(1+rr,t+1);});var nr=rr-f/d;if(!isFinite(nr))break;if(Math.abs(nr-rr)<1e-7){rr=nr;break;}rr=Math.max(-0.95,nr);}return rr;}
function run(series,start){var units=0,inv=0,flows=[],vals=[],invs=[],a=amt;
 for(var i=start;i<L;i++){if(mode==='sip'){if(step&&i>start&&(i-start)%12===0)a=Math.round(a*1.1);units+=a/series[i];inv+=a;flows.push([i-start,-a]);}
  else if(i===start){units=amt/series[i];inv=amt;flows.push([0,-amt]);}
  vals.push(units*series[i]);invs.push(inv);}
 var v=units*series[L-1];flows.push([L-1-start,v]);return {v:v,inv:inv,vals:vals,invs:invs,flows:flows};}
function render(){var yrs={'3Y':3,'5Y':5,'10Y':10,'15Y':15,'Max':99}[per];var start=Math.max(0,L-1-yrs*12);var f=run(N,start),bm=run(B,start);
 var years=(L-1-start)/12;var rate=mode==='sip'?xirr(f.flows):Math.pow(f.v/f.inv,1/years)-1;var gain=f.v-f.inv;
 document.getElementById('c24-amt').textContent=inr(amt);document.getElementById('c24-albl').textContent=mode==='sip'?'Monthly amount':'One-time amount';
 document.getElementById('c24-sipopts').style.display=mode==='sip'?'':'none';
 var t=function(l,v,s,cl){return '<div class="m-tile"><small>'+l+'</small><b class="'+(cl||'')+'">'+v+'</b><small>'+s+'</small></div>';};
 document.getElementById('c24-res').innerHTML=t('Invested',inr(f.inv),mode==='sip'?(L-start)+' instalments':'on '+lbl(start))+t('Value today',inr(f.v),'as of '+lbl(L-1))+t('Gain',(gain>=0?'+':'−')+inr(Math.abs(gain)),(gain/f.inv*100).toFixed(1)+'% on money put in',gain>=0?'m-pos':'')+t(mode==='sip'?'XIRR':'CAGR',(rate*100).toFixed(1)+'%','a year, since '+lbl(start));
 var mx=Math.max.apply(null,f.vals.concat(bm.vals)),W=520,H=170,nn=f.vals.length;function pts(a){return a.map(function(v,i){return (i/(nn-1)*W).toFixed(1)+','+(H-v/mx*(H-10)).toFixed(1);}).join(' ');}
 document.getElementById('c24-svg').innerHTML='<polyline fill="none" stroke="#94A3B8" stroke-width="1.5" stroke-dasharray="4 3" points="'+pts(f.invs)+'"/><polyline fill="none" stroke="#A78BFA" stroke-width="1.5" points="'+pts(bm.vals)+'"/><polyline fill="none" stroke="#22C55E" stroke-width="2.5" points="'+pts(f.vals)+'"/><text x="2" y="'+(H+9)+'" font-size="9" fill="#888">'+lbl(start)+'</text><text x="'+(W-48)+'" y="'+(H+9)+'" font-size="9" fill="#888">'+lbl(L-1)+'</text>';
 document.getElementById('c24-legend').innerHTML='<b style="color:#22C55E">━</b> Your value &nbsp;<b style="color:#A78BFA">━</b> Same money in Nifty 500 TRI ('+inr(bm.v)+') &nbsp;<b style="color:#94A3B8">┄</b> Money put in';
 var pk=0,dd=0,at=start;for(var i=start;i<L;i++){if(N[i]>pk)pk=N[i];var d=N[i]/pk-1;if(d<dd){dd=d;at=i;}}
 document.getElementById('c24-insight').innerHTML=dd<-0.05?'The fund’s biggest fall in this period: <b>'+(dd*100).toFixed(0)+'%</b> by '+lbl(at)+'. Staying invested through it is part of the result above.':'No fall of more than 5% in this period.';
 [].forEach.call(root.querySelectorAll('[data-m]'),function(s){s.className=s.getAttribute('data-m')===mode?'on':'';});
 [].forEach.call(document.querySelectorAll('#c24-per span'),function(s){s.className='m-pill'+(s.textContent===per?' on':'');});}
var per0=['3Y','5Y','10Y','15Y','Max'];document.getElementById('c24-per').innerHTML=per0.map(function(p){return '<span class="m-pill" style="cursor:pointer">'+p+'</span>';}).join('');
function chips(){var cs=mode==='sip'?[1000,5000,10000,25000]:[50000,100000,500000];document.getElementById('c24-chips').innerHTML=cs.map(function(v){return '<span class="m-fchip" style="cursor:pointer" data-v="'+v+'">'+inr(v)+'</span>';}).join('');
 var rg=document.getElementById('c24-r');rg.max=mode==='sip'?100000:2000000;rg.step=mode==='sip'?500:10000;}
root.addEventListener('click',function(e){var t=e.target;if(t.getAttribute('data-m')){mode=t.getAttribute('data-m');amt=mode==='sip'?5000:100000;chips();document.getElementById('c24-r').value=amt;render();}
 if(t.getAttribute('data-v')){amt=+t.getAttribute('data-v');document.getElementById('c24-r').value=amt;render();}
 if(t.parentNode&&t.parentNode.id==='c24-per'){per=t.textContent;render();}});
document.getElementById('c24-r').addEventListener('input',function(e){amt=+e.target.value;render();});
document.getElementById('c24-step').addEventListener('change',function(e){step=e.target.checked;render();});
chips();render();})();</script>
```

### S14 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; Flexi Cap &rsaquo; <b>Meridian Flexi Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">ME</i><div><h1 style="font-size:16px">Meridian Flexi Cap Fund</h1><div class="m-tags"><span class="m-pill">Direct</span><span class="m-pill">Growth</span><span class="m-pill">Flexi Cap</span><span class="m-pill">Meridian Mutual Fund</span></div></div></div><div style="display:flex;gap:6px"><span class="m-btn ol">&#9734; Add to watchlist</span><span class="m-btn ol">+ Add to compare</span></div></div><div class="m-tabs"><div class="m-tl"><span class="m-tp">Overview</span><span class="m-tp">Portfolio</span><span class="m-tp on">Performance</span><span class="m-tp">Risk</span><span class="m-tp">AUM &amp; Flows</span><span class="m-tp">Fund Manager</span><span class="m-tp">Expenses</span><span class="m-tp">News</span><span class="m-tp">Scheme Details</span></div><span class="m-seg"><span class="on">Simple</span><span>Detailed</span></span></div><div class="m-card" ><div class="m-ch"><h3>Growth of &#8377;10,000</h3><span class="m-sub">NAV analysis</span></div><div style="display:flex;justify-content:space-between;align-items:center"><span class="m-seg"><span>1M</span><span>3M</span><span>6M</span><span class="on">1Y</span><span>3Y</span><span>5Y</span><span>10Y</span><span>Max</span></span><div class="m-lgd"><span><i style="background:#0D9488"></i>Fund</span><span><i style="background:#2563EB"></i>Benchmark</span><span><i style="background:#9B9B9B"></i>Category avg</span></div></div><svg class="m-chart" viewBox="0 0 320 110" role="img" aria-label="Illustrative chart"><g stroke="var(--a-div)" stroke-width="0.6"><line x1="10" y1="20" x2="316" y2="20"/><line x1="10" y1="55" x2="316" y2="55"/><line x1="10" y1="90" x2="316" y2="90"/></g><polyline fill="none" stroke="#0D9488" stroke-width="1.5" points="10,95 60,88 110,80 160,70 210,58 260,44 310,32"/><polyline fill="none" stroke="#2563EB" stroke-width="1.5" points="10,95 60,90 110,84 160,77 210,66 260,55 310,46"/><polyline fill="none" stroke="#9B9B9B" stroke-width="1.5" stroke-dasharray="4 3" points="10,95 60,92 110,88 160,82 210,74 260,66 310,58"/></svg><div style="font-size:9.5px">52-week range <b>&#8377;71.40 &ndash; &#8377;88.90</b> &middot; today &#8377;84.21 (5.3% below high)</div><div class="m-rng"><i style="left:0;right:0"></i><u style="left:74%"></u></div><p class="m-note">NAV alone does not show whether a fund is cheap or expensive.</p></div><i class="mn">1</i><div class="m-card" ><div class="m-ch"><h3>Returns</h3><span class="m-sub">Direct plan, to 20 Nov 2026</span></div><div class="m-tw"><table class="m-t"><tr><th></th><th class="r">1M</th><th class="r">6M</th><th class="r">1Y</th><th class="r">3Y</th><th class="r">5Y</th><th class="r">10Y</th><th class="r">Since launch</th></tr><tr><td>This fund</td><td class="r">1.8%</td><td class="r">7.9%</td><td class="r">16.2%</td><td class="r">18.4%</td><td class="r">21.0%</td><td class="r">15.6%</td><td class="r">17.1%</td></tr><tr><td>Benchmark</td><td class="r">1.5%</td><td class="r">6.4%</td><td class="r">13.9%</td><td class="r">15.3%</td><td class="r">18.2%</td><td class="r">13.4%</td><td class="r">14.0%</td></tr><tr><td>Category avg</td><td class="r">1.2%</td><td class="r">6.1%</td><td class="r">11.9%</td><td class="r">15.3%</td><td class="r">17.6%</td><td class="r">13.0%</td><td class="r">&mdash;</td></tr><tr><td>Difference</td><td class="r">+0.3</td><td class="r">+1.5</td><td class="r">+2.3</td><td class="r">+3.1</td><td class="r">+2.8</td><td class="r">+2.2</td><td class="r">+3.1</td></tr></table></div></div><i class="mn">2</i><div class="m-card" ><div class="m-ch"><h3>Rolling 3 year returns</h3><span class="m-sub">7 and 10 year views need more history</span></div><div class="m-tiles4"><div class="m-tile"><small>Average</small><b class="">16.8%</b><small></small></div><div class="m-tile"><small>Best</small><b class="">29.4%</b><small></small></div><div class="m-tile"><small>Worst</small><b class="">6.2%</b><small></small></div><div class="m-tile"><small>Positive</small><b class="">100%</b><small></small></div></div><div class="m-tiles4" style="margin-top:6px"><div class="m-tile"><small>Median</small><b class="">16.1%</b><small></small></div><div class="m-tile"><small>Beat benchmark</small><b class="">78%</b><small>of periods</small></div><div class="m-tile"><small>Windows</small><b class="">1Y 3Y 5Y 7Y 10Y</b><small></small></div><div class="m-tile"><small>Category median</small><b class="">15.0%</b><small></small></div></div></div><i class="mn">3</i></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo (existing SchemeLogo) instead of these initials; the logos cannot be used in this document. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p><ol><li>Interactive chart and 52 week range. The existing performance chart, with the 10Y range added. The note on NAV is from the brief.</li><li>Returns table. Existing, plus 10 year and the difference row. Up to a year is absolute, longer is annualised (Q16).</li><li>Rolling returns. Today the app offers 1, 3 and 5 year windows as a chart only. Average, best, worst, median, share positive, share beating the benchmark and the 7 and 10 year windows are new.</li></ol>
```
