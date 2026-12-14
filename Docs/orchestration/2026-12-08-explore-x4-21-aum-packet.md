# Antigravity packet X4-21: AUM and flows tab: four tiles, estimated-flows chart, AUM history table (S16)

**READY** (8 Dec 2026). Red tests, props contracts and the three copy objects are merged on `batch/x4` (handoff H4-RT2 `Docs/orchestration/2026-12-08-explore-h4-rt2-holdings-sectors-aum-tests-handoff.md`, commit `4bee4985`, merge `312098ae`), the owner approved every NEW string on 8 Dec (`decisions.md`, "8 Dec 2026 (owner: recommendations accepted for all)"), and the owner's open questions are decided in the handoff's "Decisions already made" and copied below. **No composed screen:** every region is drawn in the mockups named in section 2. **Send condition (one):** `components/TermTip.tsx` (built by card X4-20, props `{ term: TermKey; label: string }`) must already be on `batch/x4` when this lane is cut, because the "Current AUM" tile and the flows legend use it (build order (c) of the H4-RT3 handoff: X4-20 ships `TermTip` before X4-21 is integrated). Nothing else blocks it. Mount proofs M1 and M3 need the other two cards and stay red in this lane (section 10); M2 is this card's.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x4-aum`. Branch: `ag/x4-aum`. New folder and project. Cut from `batch/x4 once the X4-20 TermTip build is merged there (H4-RT2 red tests merged, 312098ae)`.

## 1. Status and parent
Plan card X4-21 (`Docs/superpowers/plans/2026-12-07-explore-x4-research-depth-plan.md`, "Antigravity packet cards"), test id prefix `ex-aum-`. Backend merged on `batch/x4`: X4-10, `GET /explore/funds/{id}/aum-flows` (`backend/app/api/explore_aum_flows.py`, `backend/app/services/explore/aum_flows.py`; golden `aum_flows.json`; amounts are **rupees** (`unit: "rupees"`), the quarterly AMFI series is the main basis and a monthly disclosure series is the other; every flow is an estimate). Foundation (X4-15, merged): `getAumFlows(schemeId, signal?)`, the types `AumFlows`, `AumPoint`, `Growth1y`, `Outflow`, `FlowPoint`, `AumFlowsUnavailable`, the schema `aumFlowsSchema`, `fixtures/aum_flows.json`, the formatter `formatCroreFromRupees` in `exploreFormat.ts`, `exploreTerms.ts` (`aum`, `flows`), `monthLabel` from `components/MonthPicker.tsx`, and the copy object `exploreAumFlowsCopy`. Sibling cards: X4-17 and X4-18 in the Portfolio tab. **Out of this card (packet standard):** the S16 numbered note (design commentary); making the AUM and Flows tab visible (`fundTabs.ts` is Claude's flip). **Needs from card X4-20 (read-only import):** `components/TermTip.tsx`.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S16 | 1 | `Docs/orchestration/explore-mockups/S16/01-aum-and-flows-tab.html` | `Docs/orchestration/explore-mockups/S16/01-aum-and-flows-tab.png` | `Docs/orchestration/explore-mockups/S16/01-aum-and-flows-tab.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: no route of its own: the content of the AUM and Flows tab (`#ex-fund-panel-aum-flows`) of `/explore/funds/:schemeId`. The tab is hidden in the live app until Claude flips `ready` at integration. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY: **S16 state 1, everything below the tab bar:** (a) a row of **four tiles** (`Current AUM` with the amount and `Sep 2026 average` under it, `1Y growth`, `Highest AUM` with a month, `Biggest outflow` with a month and the small word `estimated`); (b) one card with the title `AUM change each quarter`, the sub-line `₹ Cr, split by cause (flows are estimated)`, a **bar chart** with one bar per period split into market movement and estimated investor flow, the two-item legend (`Market movement`, `Estimated net investor flow`) and the one-paragraph method note under it; (c) one card `AUM history` with the sub-line `average AUM, quarterly` and a four-column table (`Quarter`, `AUM (Cr)`, `Change`, `Growth`), newest row first.

**Composed from the tests, no drawing (owner-approved NEW wording, 8 Dec):** the `i` term tip beside `Current AUM` and beside `Estimated net investor flow`, the sentences for a missing growth figure, a missing outflow and a period with no estimate, the segment labels, the monthly variants of the titles and the sentence for a fund with no AUM history. **Not built (hidden):** see "Open points" at the end of section 6.

**Named differences, decided:** the drawing's sample numbers (`₹98,120 Cr`, `+38%`) are illustrative; the app shows what the API sends in crore through `formatCroreFromRupees` (the golden's `9800000000.00` rupees reads `₹980 Cr`), never the lakh rule of the list rows; the formatter prints a negative with a hyphen-minus (`-3,100`) where the drawing uses a true minus (`−3,100`); the drawing's tiles `Highest AUM` and `Biggest outflow` show a **month, not an amount** (owner decision 8 Dec; the amount of the outflow is in the chart's segment label); the AUM table is **newest first** as drawn while the chart runs **oldest to newest** (left to right); the drawing colours its sample bars by sign (green up, red down) while its legend names two series colours: the app follows the **legend** (colour = cause; above or below the zero line = direction), because the red test needs two segments per period named by cause.

### S16 state 1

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
Current AUM
₹98,120 Cr
Sep 2026 average
1Y growth
+38%
Highest AUM
Sep 2026
Biggest outflow
Aug 2026
estimated
AUM change each quarter
₹ Cr, split by cause (flows are estimated)
Market movement
Estimated net investor flow
Estimated flow = change in average AUM minus what the market return alone would have added. AMFI does not publish this per scheme; the estimate carries that label.
1
AUM history
average AUM, quarterly
Quarter
AUM (Cr)
Change
Growth
Sep 2026
98,120
+7,610
+8.4%
Jun 2026
90,510
+5,200
+6.1%
Mar 2026
85,310
−3,100
−3.5%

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
span.m-tp |
span.m-tp |
span.m-tp.on |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-seg |
span.on |
span |
div.m-tiles4 | margin-bottom:10px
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
div.m-tile |
small |
b |
small |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
svg.m-chart |
div.m-lgd |
span |
span |
p.m-note |
i.mn |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div.m-tw |
table.m-t |
tr |
th |
th.r |
th.r |
th.r |
tr |
td |
td.r |
td.r |
td.r |
tr |
td |
td.r |
td.r |
td.r |
tr |
td |
td.r |
td.r |
td.r |

Notes:
1. Chart and tiles. Today the app stores a quarterly average AUM per scheme. Monthly AUM and any net flow figure are not stored; a flow figure would be an estimate and is labelled so (Q20 note, section 8).
```

## 4. Every string, verbatim

All strings by key in `exploreCopy.ts` (read-only for you). The numbers, names and dates in the mockup are illustrative: they come from the API, never from copy. A string the mockup shows that has no key is reported under "strings flagged NEW" and left out of the code. H4-RT2 added every key below, each pinned by an exact-match test, in the exported object `exploreAumFlowsCopy` at the end of `exploreCopy.ts` (not a namespace of `exploreCopy`); the owner approved all NEW wording on 8 Dec.

**Mockup strings (S16), by key:** `tileLatest` "Current AUM"; `crore` "₹{value} Cr"; `averageOf` "{month} average"; `tileGrowth` "1Y growth"; `tileHighest` "Highest AUM"; `tileOutflow` "Biggest outflow"; `estimated` "estimated"; `chartTitle.amfi_quarterly` "AUM change each quarter"; `chartSub` "₹ Cr, split by cause (flows are estimated)"; `legendMarket` "Market movement"; `legendFlow` "Estimated net investor flow"; `method` (the note under the chart); `tableTitle` "AUM history"; `tableSub.amfi_quarterly` "average AUM, quarterly"; `columns` `{ period: { amfi_quarterly: "Quarter", disclosure_monthly: "Month" }, aum: "AUM (Cr)", change: "Change", growth: "Growth" }`.

**NEW keys already in `exploreAumFlowsCopy` (read the file for the exact text):** `growthShort`, `noOutflow`, `chartTitle.disclosure_monthly`, `chartName`, `segment` "{label}, {period}: {value}", `flowReasons` (`first_point`, `no_price_history`, `gap_over_quarter`, `no_price_near_period_end`), `tableSub.disclosure_monthly`, `columns.period.disclosure_monthly`, `unavailable`. Term tips use `exploreTerms.aum` and `exploreTerms.flows` through `TermTip` (you pass `term` and `label`, never the definition text).

**Formatters (never hand-format a figure):** AUM and the rupee amounts `formatCroreFromRupees(v)` (and `{ signed: true }` for a change or a flow); the 1Y growth `formatPercent(v, { digits: 0, signed: true })` and the table's growth `formatPercent(v, { digits: 1, signed: true })` from `@/lib/format`; months `monthLabel(period)` from `./MonthPicker` (a period such as `2026-09-30` reads `Sep 2026`). A null figure is `—` (the formatters return it); never `0`.

**Copy-key requests: none.** The `SectionState` label is `exploreAumFlowsCopy.tableTitle`; the term-tip labels are `tileLatest` and `legendFlow` (their visible texts).

## 5. DOM, test ids, buttons, roles

**Files** (under `frontend/src/features/explore/`): new `components/AumChart.tsx` (named export `AumChart`, props exactly `AumChartProps` from the read-only `components/AumChart.props.ts`: `{ schemeId: string }`; the whole AUM and Flows section: it fetches and renders the tiles, `FlowsChart` and the history table); new `components/FlowsChart.tsx` (named export `FlowsChart`, props exactly `FlowsChartProps` from `components/FlowsChart.props.ts`: `{ series: readonly FlowPoint[]; basis: AumFlows["basis"] }`). Edit `ExploreFundPage.tsx` for the mount only (below).

**How the data reaches the card.** The card fetches by itself: it calls the `api.ts` function named in section 5 directly (never through `useExploreSection`, never `fetch`), with its own `AbortController` per `schemeId`; a new `schemeId` aborts the old call and refetches; an aborted call is never shown as a failure; Retry calls again. The tests spy on the `api` module (`vi.spyOn(api, "<name>")`), so import the function by name from `../api` and call it as `<name>(...)`. **Loading and failure** use the shared `SectionState` (`@/features/individual-fund/components/SectionState`, import only) wrapped in an element that carries the card's `-loading` or `-error` test id, inside the card root, so a sibling element on the page is never affected; failure shows a button named `Retry` (it is `SectionState`'s own). **Colour is never the only cue.** Set a `data-tone` attribute (`pos`, `neg`) **only** on an element whose own text contains one of `+ - ▲ ▼ = ≠` (the closing test of each card fails otherwise); choose the tone from the **displayed** text (a value that rounds to `0` or `0.0` is neutral and gets no `data-tone`). Words such as New, Exited, No change and a dash carry no `data-tone`: colour them from the element's `data-kind` instead. **No score and no rank** anywhere in the card (no text matching `rank` or `score`, no `ex-score-` element).

**Data flow (AumChart).** Call `getAumFlows(schemeId, signal)` on mount and on Retry; pass `data.series` and `data.basis` to `FlowsChart`. **Payload (`AumFlows`; golden `aum_flows.json`; wire names):** `basis ("amfi_quarterly" | "disclosure_monthly"), unit ("rupees"), flows_are_estimates, method, latest { period, aum }, growth_1y_pct { value | null, reason | null }, highest { period, aum }, biggest_outflow { period, flow, estimate } | null, series[] { period, aum, change | null, growth_pct | null, market_move | null, flow | null, estimate, flow_reason | null }` (**oldest first**). Unavailable: `{ status: "unavailable", reason: "no_aum" }`. A field this packet names that is missing from the payload: stop and report.

**Root:** `ex-aum-card` (rendered in every state; it holds the loading, error and unavailable regions too). **Unavailable:** inside the root a single paragraph `ex-aum-unavailable` whose text is **exactly** `unavailable`; no tile, no chart, no table.

**Tiles:** four `ex-aum-tile` (`data-key` `latest`, `growth`, `highest`, `outflow`, in that order), each with its label (a small caption), a value `ex-aum-tile-value` and, where listed, a note `ex-aum-tile-note`. `latest`: label `tileLatest` with `<TermTip term="aum" label={copy.tileLatest} />` beside it (the tip's button name contains the label; opening it shows `exploreTerms.aum`); value is **exactly** `crore` with `{value}` = `formatCroreFromRupees(latest.aum)`; note `averageOf` with `{month}` = `monthLabel(latest.period)` **only when `basis` is `amfi_quarterly`** (decision: the "average" wording is the quarterly series' own; for the monthly basis there is no note). `growth`: label `tileGrowth`; value `formatPercent(growth_1y_pct.value, { digits: 0, signed: true })`, or **`—` with the note `growthShort`** when the value is null (reason `history_under_12_months`). `highest`: label `tileHighest`; value `monthLabel(highest.period)` **only the month** (no amount); no note. `outflow`: label `tileOutflow`; value `monthLabel(biggest_outflow.period)` and, next to or under it, a small chip `ex-aum-estimate` with the text `estimated` (this chip is not tagged as the tile note); when `biggest_outflow` is null the value is `—`, there is **no chip**, and the note is `noOutflow` (`ex-aum-tile-note`).

**Flows chart (FlowsChart):** a `figure` `ex-aum-flows` holding the `h3` `chartTitle[basis]`, the sub-line `chartSub`, a legend with two items `legendMarket` and `legendFlow` (each with its colour swatch; **`<TermTip term="flows" label={copy.legendFlow} />`** beside the `legendFlow` item: exactly one button whose name contains that label), exactly one descendant with `role="img"` and `aria-label` = `chartName` holding the bars, and exactly one `figcaption` whose text is **exactly** `method`. One slot per series point **in API order, oldest at the left**, `data-testid="ex-aum-flow-period"`, `data-period` = the period, and `data-flow-reason` = the point's `flow_reason` **when it is not null** (omit the attribute otherwise). Each slot also shows `monthLabel(period)` as a small caption under it (not in the drawing; a chart needs its periods named). **A point with `flow !== null`** draws two segments inside its slot: `ex-aum-seg-market` and `ex-aum-seg-flow`, each with `aria-label` = `segment` with `{label}` = `legendMarket` or `legendFlow`, `{period}` = `monthLabel(period)`, `{value}` = `formatCroreFromRupees(market_move or flow, { signed: true })`. Geometry: one shared scale for all slots, the largest absolute `market_move` or `flow` mapped to the half-height of the plot; a zero line across the plot; positive segments stack upward from the zero line, negative ones downward; draw a segment only if its value is not null; the segments are not given `data-tone` (they have no text). **A point with no estimate** (`flow` null; the first point of a quarterly series always is): no segment at all and the sentence `flowReasons[flow_reason]` as text **inside that slot**: visible in the slot when it is at least 96 px wide, otherwise revealed on hover and keyboard focus of the slot (give the slot `tabIndex={0}` then); in both cases the text is in the DOM (the test reads the slot's text). Build the bars as plain HTML boxes (flex columns, heights in percent), not an SVG, so the sentences wrap with the slot.

**History table:** the card `AUM history`: an `h3` with exactly `tableTitle`, the sub-line `tableSub[basis]`, a real `table` `ex-aum-table` with four `th scope="col"` in this order with exactly this text and nothing else: `columns.period[basis]`, `columns.aum`, `columns.change`, `columns.growth`. One `tr` per series point **newest first (the one exception to API order, as the drawing shows it)**, `data-testid="ex-aum-row"`, `data-period` = the period; four `td`: `monthLabel(period)`, `formatCroreFromRupees(aum)`, `formatCroreFromRupees(change, { signed: true })`, `formatPercent(growth_pct, { digits: 1, signed: true })` (the oldest row's change and growth are `—`). Numeric columns right-aligned. `data-tone` on the change and growth cells only when their text starts with `+` or `-`.

**The mount (this card, `ExploreFundPage.tsx`).** In the tab-panel loop add one block: the panel whose `tab.key` is `"aum-flows"` renders `<AumChart schemeId={schemeId} />` (one import and one line; `schemeId` already exists in the component; the panel holds nothing else from this card). Do not edit `fundTabs.ts`, the Overview branch, the tab bar or `READY_TABS`. **Parallel edits of `ExploreFundPage.tsx`:** other X4 cards (RT1, RT3, RT4 groups) add their own one-line blocks to the same tab-panel loop. Add only your own block, as a separate sibling line, and touch nothing else in the file; Claude resolves the textual merge conflicts in the integration step.

## 6. States table

| State | Trigger (test input) | What shows | Reference |
|---|---|---|---|
| ready, default | golden `aum_flows.json` (quarterly, five points, rupees) | four tiles, the flows chart with five slots, the history table with five rows newest first | S16 |
| the call | mount | `getAumFlows(ID, AbortSignal)` | none |
| tiles | golden | `latest`: `₹980 Cr`, note `Sep 2026 average`, term tip; `growth`: `+23%` (from `22.5000`, half-up); `highest`: `Sep 2026`; `outflow`: `Jun 2026` with the chip `estimated` | S16 |
| growth too new | `growth_1y_pct: { value: null, reason: "history_under_12_months" }` | value `—`, note `Needs a year of history.` | none |
| no outflow | `biggest_outflow: null` | value `—`, note `No period with money taken out.`, no chip | none |
| the chart | golden series | title `AUM change each quarter`, sub, legend with the flows tip, five slots oldest first, caption = the method sentence | S16 |
| segments | period `2025-12-31` | market segment label `Market movement, Dec 2025: +40`; flow segment `Estimated net investor flow, Dec 2025: +10` (crore, signed) | S16 |
| no estimate | first point (`first_point`) and the other three reasons | that slot has no segment, `data-flow-reason` = the reason, and its sentence | none |
| the table | golden | `AUM history`, `average AUM, quarterly`, headers `Quarter`, `AUM (Cr)`, `Change`, `Growth`; rows Sep 2026 `980`, `+30`, `+3.2%` down to Sep 2025 `800`, `—`, `—` | S16 |
| monthly basis | `basis: "disclosure_monthly"` | `AUM change each month`, `AUM, monthly`, first column `Month`; no "average" note on the first tile | none |
| no AUM | `unavailable`, `no_aum` | the `unavailable` sentence in `ex-aum-unavailable`; no tile, chart or table | none |
| units | golden | no text matching `lakh` or `\d L`; the first tile reads exactly `₹980 Cr` | none |
| loading | call pending | skeleton in `ex-aum-loading`; no figure; a sibling element stays | none |
| failed | the call rejects | `SectionState` error with Retry in `ex-aum-error`; Retry calls again | none |
| new scheme | rerender with another `schemeId` | `getAumFlows(NEW_ID, AbortSignal)` | none |
| no score, no rank | golden | no text `rank` or `score`, no `ex-score-` element, every `data-tone` text carries a sign | none |

### Open points (hidden or decided here; nothing else is hidden)
1. **`TermTip` comes from X4-20.** Section 1 and the header: the lane is cut after it is merged. If it is not there, stop and report; do not write your own tip and do not use `InfoPopover` directly.
2. **Tiles show months, not amounts** for `Highest AUM` and `Biggest outflow` (owner decision 8 Dec, as the drawing); the outflow's amount appears only in the chart segment label. The `highest.aum` amount and the `biggest_outflow.flow` amount are therefore not shown as text.
3. **No "average" note on the monthly basis.** `averageOf` ("{month} average") is the AMFI quarterly series' wording; the monthly disclosure series has no such note (decision; not tested). **Owner question in the summary.**
4. **Colour by cause, direction by position.** The drawing's sample bars are green and red by sign while its legend names two series; built per the legend: market `--pos`, flow `--c3` (the drawing's `#2563EB`), above or below the zero line for the sign. No value labels on the bars (the drawing has none; the signed amounts are in each segment's `aria-label` and the table).
5. **Period captions added.** `monthLabel(period)` under each slot is not drawn (the drawing is illustrative) but a chart cannot be read without it; it is data, not copy.
6. **Sentence for a missing estimate.** Visible when the slot is wide enough, otherwise on hover and focus (section 5); no legend entry is added for it.
7. **S16 note 1** (what is stored today, Q20) is design commentary and is not built.
8. **The `role="img"` area.** The bars sit inside a `role="img"` element (the tests need it), so a screen reader reads the figure name and caption, not each slot; the history table below carries every figure as text.
9. **The mount proofs.** M2 (this card's tab) passes in this lane; M1 and M3 need the Portfolio cards (X4-17 and X4-18) and stay red until they are merged. Do not stub them.

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (boxes below; the content column is 1232 px). Four tiles in one row with `--space-2` gaps and `--space-3` below the row (the drawing's `m-tiles4`: 302 px wide, 60 px high, radius 14 px = `--radius-md`): label in caption role (muted), value in the data-large role weight 600, the note in caption role (muted); the term-tip `i` sits on the label line. The chart card: radius `--radius-lg`, padding `--space-4`, heading row (h3 left, sub-line right in muted caption role), the plot about 400 px high at 1440 (the drawing's 412 px box), the legend row under it (swatch 8 px, caption role, `--space-3` between items), then the method note in muted caption role. The history card follows with `--space-3` between cards: heading row, then the table in the caption/body role with the first column left-aligned and the three numeric columns right-aligned; row height as drawn (about 28 px). A segment is at least 2 px wide per slot gap and has a 2 px radius; slot gap `--space-1`. Desktop only; at narrower widths the table scrolls horizontally and the tiles wrap to two per row.

### S16 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 984 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 984 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 175 | 314 | 1232 | 515 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-chart | 191 | 351 | 1200 | 412 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 175 | 855 | 1232 | 144 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-side | 33 | 59 | 132 | 950 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tw | 191 | 892 | 1200 | 93 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-t | 191 | 892 | 1200 | 93 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tiles4 | 175 | 244 | 1232 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-tabs | 175 | 194 | 1232 | 38 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 16px |
| m-disc | 18 | 1032 | 518 | 56 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-tile | 175 | 244 | 302 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 485 | 244 | 302 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 795 | 244 | 302 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 1105 | 244 | 302 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-ch | 191 | 328 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 869 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 346 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tl | 182 | 201 | 602 | 24 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-note | 191 | 789 | 410 | 27 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| r | 525 | 911 | 332 | 25 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 525 | 936 | 332 | 25 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 525 | 961 | 332 | 24 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tags | 221 | 160 | 300 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 186 | 17 | 361 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |

## 9. Accessibility and keyboard

Every control is a real button, link or native form control with a visible label or `aria-label`; focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. A region whose data is unavailable renders its state, never an empty box. Colour never carries meaning alone: every signed or directional figure carries `+`, `-`, `▲` or `▼` in its text. Each chart is a `<figure>` holding exactly one descendant with `role="img"` and the `aria-label` named in section 5 (the drawn bars or grid sit inside it) and exactly one `<figcaption>` whose text equals the caption key; titles, controls and legends sit inside the figure but outside the `role="img"` element. Skeleton and loading regions are `role="status"`, failure is `role="alert"` (both are `SectionState`'s). The two term tips are `TermTip` (a real button named `About <label>`, dialog on press, Escape closes and returns focus: all inside `TermTip`); the slot of a point with no estimate is focusable only when its sentence is revealed by hover or focus; every segment has an `aria-label` naming the cause, the period and the signed amount in crore; the table is a real `table` with `th scope="col"` and an `aria-label` equal to `tableTitle`.

## 10. Red tests and fixtures

Red tests (Codex, handoff H4-RT2, **merged on `batch/x4`**: commit `4bee4985`, merge `312098ae`; all under `frontend/src/features/explore/`): `components/AumChart.test.tsx` (F1 to F4, F5 mount of the figure, F8 to F12 and a closing test: no score or rank text, every tone has a sign), `components/FlowsChart.test.tsx` (F5 to F7 and F9 for the chart alone), the `exploreAumFlowsCopy` case of `exploreCopy.test.ts`, and the mount test `ExploreFundPage.x4rt2.mount.test.tsx` (M1 to M3, shared with X4-17 and X4-18). Contracts (read-only): `components/AumChart.props.ts`, `components/FlowsChart.props.ts`. Fixture: only the golden `fixtures/aum_flows.json`; every variant is built inside the test from `structuredClone` and checked with `aumFlowsSchema`.

Named proofs to read before building: **F2** four tiles in order, the exact values, the note `averageOf` on the first tile, the estimate chip on the fourth, and a click on the button whose name contains `Current AUM` shows `exploreTerms.aum`; **F5** `ex-aum-flows` is a `FIGURE` with the title, sub, both legend labels, one `role="img"` named `chartName`, one `figcaption` equal to `method`, five slots with the periods in API order, and a click on the button whose name contains `Estimated net investor flow` shows `exploreTerms.flows`; **F6** the segment `aria-label` strings and that every flow segment's label contains the flow legend; **F7** the four no-estimate reasons give no segment, `data-flow-reason` and the sentence; **F8** the table's headers, rows newest first and cell texts, the oldest row's `—`; **F9** the monthly titles and first column; **F10** the unavailable sentence and no tile, chart or table; **F11** no `lakh` or `L` text and the exact first-tile value; **F12** loading, failure, retry, sibling, a new `schemeId`.

**What can and cannot go green in your lane:** M2 (the AUM tab holds `ex-aum-card` with `ex-aum-flows`) can and must pass. **M1 and M3 stay red** (they need the Portfolio cards of X4-17 and X4-18). Do not stub, copy or fake those cards; report M1 to M3 with the one-line failure of each and name the missing sibling. Tests of other X4 cards also exist on your branch and fail for their missing components; ignore them and run only the files named in section 12.

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/explore/components/AumChart.tsx` and `frontend/src/features/explore/components/FlowsChart.tsx`. Allowed to edit: `frontend/src/features/explore/ExploreFundPage.tsx` (the mount only, section 5: one import and one panel block). Allowed to import, read-only: `components/TermTip.tsx` (X4-20), `components/MonthPicker.tsx` (`monthLabel` only), `@/features/individual-fund/components/SectionState`, `exploreFormat.ts`, `@/lib/format`, `api.ts`, `types.ts`, `exploreCopy.ts`. Allowed: only the files named in this section. Forbidden: everything else, in particular **every test file and every `*.props.ts` contract** (`components/*.test.tsx`, `ExploreFundPage.x4rt*.mount.test.tsx`, `exploreCopy.test.ts`, `components/*.props.ts`), `exploreCopy.ts`, `types.ts`, `api.ts`, `exploreFormat.ts`, `exploreTerms.ts`, `fundTabs.ts` (the tabs' `ready` flags are Claude's flip at integration; the mount test mocks them), `components/SortableTable.tsx`, `components/MonthPicker.tsx` (import only), the fixtures, `frontend/src/shell/**`, `frontend/src/features/individual-fund/**` (read it, import from it, never edit it; this includes `SectionState` and `FundPageFrame`), `backend/**`, `components/OverviewTab.tsx` and any existing screen. A string, type, helper or file you need and cannot find is reported, not added. A file you need outside the list is reported, not edited. `components/TermTip.tsx` is X4-20's: import only.

## 12. Commands

Only these (the lane name resolves to `C:\Users\Dell\ag-explore-x4-aum`, through the `ag-explore-*` rule of the script): `wave-fe-check.sh ag-explore-x4-aum test src/features/explore/components/AumChart.test.tsx src/features/explore/components/FlowsChart.test.tsx src/features/explore/ExploreFundPage.x4rt2.mount.test.tsx src/features/explore/exploreCopy.test.ts`, `wave-fe-check.sh ag-explore-x4-aum types` (errors `TS2307` for other cards' missing components are expected; any other error is yours), `wave-fe-check.sh ag-explore-x4-aum lint src/features/explore/components/AumChart.tsx src/features/explore/components/FlowsChart.tsx src/features/explore/ExploreFundPage.tsx`, and `wave-fe-check.sh ag-explore-x4-aum build` at the end. No other command, and no `git` command.

## 13. Report block

```
ANTIGRAVITY REPORT: X4-21
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x4-aum (branch ag/x4-aum, cut from batch/x4 after the X4-20 TermTip build is merged there). Read this packet top to bottom, then the red tests listed in section 10 (they are already on your branch; never edit them, any *.props.ts file, exploreCopy.ts or any file outside section 11). Check first that components/TermTip.tsx exists; if it does not, stop and report. Show AumChart.test.tsx and FlowsChart.test.tsx failing, build only the allowed files (FlowsChart.tsx first, then AumChart.tsx, then the one-line mount in ExploreFundPage.tsx) until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. The mount proofs M1 and M3 need the Portfolio cards of X4-17 and X4-18 and stay red in your lane: report them, never fake the siblings. Build only the regions named in section 3; the mockup wins over every sentence in the packet, but a red test wins over the mockup (the packet names where); if the mockup and a decision disagree, or a field or string is missing, stop and report. No literal colours, sizes, radii or spacing: tokens only. Every visible string comes from exploreAumFlowsCopy by key: never type a string literal into a component; a string with no key is left out and reported. Money is never converted by your own arithmetic: show the API's rupee amounts through formatCroreFromRupees; the only client arithmetic allowed is bar heights.
```

## Appendix A. Reference markup (verbatim, light)

### S16 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; Flexi Cap &rsaquo; <b>Meridian Flexi Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">ME</i><div><h1 style="font-size:16px">Meridian Flexi Cap Fund</h1><div class="m-tags"><span class="m-pill">Direct</span><span class="m-pill">Growth</span><span class="m-pill">Flexi Cap</span><span class="m-pill">Meridian Mutual Fund</span></div></div></div><div style="display:flex;gap:6px"><span class="m-btn ol">&#9734; Add to watchlist</span><span class="m-btn ol">+ Add to compare</span></div></div><div class="m-tabs"><div class="m-tl"><span class="m-tp">Overview</span><span class="m-tp">Portfolio</span><span class="m-tp">Performance</span><span class="m-tp">Risk</span><span class="m-tp on">AUM &amp; Flows</span><span class="m-tp">Fund Manager</span><span class="m-tp">Expenses</span><span class="m-tp">News</span><span class="m-tp">Scheme Details</span></div><span class="m-seg"><span class="on">Simple</span><span>Detailed</span></span></div><div class="m-tiles4" style="margin-bottom:10px"><div class="m-tile"><small>Current AUM</small><b class="">&#8377;98,120 Cr</b><small>Sep 2026 average</small></div><div class="m-tile"><small>1Y growth</small><b class="">+38%</b><small></small></div><div class="m-tile"><small>Highest AUM</small><b class="">Sep 2026</b><small></small></div><div class="m-tile"><small>Biggest outflow</small><b class="">Aug 2026</b><small>estimated</small></div></div><div class="m-card" ><div class="m-ch"><h3>AUM change each quarter</h3><span class="m-sub">&#8377; Cr, split by cause (flows are estimated)</span></div><svg class="m-chart" viewBox="0 0 320 110" role="img" aria-label="Illustrative chart"><line x1="10" y1="55" x2="316" y2="55" stroke="var(--a-div)"/><rect x="12.0" y="41.0" width="33.5" height="14.0" rx="2" fill="var(--a-pos)"/><rect x="49.5" y="33.0" width="33.5" height="22.0" rx="2" fill="var(--a-pos)"/><rect x="87.0" y="55.0" width="33.5" height="6.0" rx="2" fill="var(--a-neg)"/><rect x="124.5" y="37.0" width="33.5" height="18.0" rx="2" fill="var(--a-pos)"/><rect x="162.0" y="29.0" width="33.5" height="26.0" rx="2" fill="var(--a-pos)"/><rect x="199.5" y="43.0" width="33.5" height="12.0" rx="2" fill="var(--a-pos)"/><rect x="237.0" y="55.0" width="33.5" height="10.0" rx="2" fill="var(--a-neg)"/><rect x="274.5" y="35.0" width="33.5" height="20.0" rx="2" fill="var(--a-pos)"/></svg><div class="m-lgd"><span><i style="background:var(--a-pos)"></i>Market movement</span><span><i style="background:#2563EB"></i>Estimated net investor flow</span></div><p class="m-note">Estimated flow = change in average AUM minus what the market return alone would have added. AMFI does not publish this per scheme; the estimate carries that label.</p></div><i class="mn">1</i><div class="m-card" ><div class="m-ch"><h3>AUM history</h3><span class="m-sub">average AUM, quarterly</span></div><div class="m-tw"><table class="m-t"><tr><th>Quarter</th><th class="r">AUM (Cr)</th><th class="r">Change</th><th class="r">Growth</th></tr><tr><td>Sep 2026</td><td class="r">98,120</td><td class="r">+7,610</td><td class="r">+8.4%</td></tr><tr><td>Jun 2026</td><td class="r">90,510</td><td class="r">+5,200</td><td class="r">+6.1%</td></tr><tr><td>Mar 2026</td><td class="r">85,310</td><td class="r">&minus;3,100</td><td class="r">&minus;3.5%</td></tr></table></div></div></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo (existing SchemeLogo) instead of these initials; the logos cannot be used in this document. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p><ol><li>Chart and tiles. Today the app stores a quarterly average AUM per scheme. Monthly AUM and any net flow figure are not stored; a flow figure would be an estimate and is labelled so (Q20 note, section 8).</li></ol>
```
