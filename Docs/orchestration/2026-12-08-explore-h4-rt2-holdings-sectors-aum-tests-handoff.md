# Handoff: explore-h4-rt2-holdings-sectors-aum-tests (H4-RT2: red tests for the holdings tracker, allocation and sectors, and AUM and flows cards X4-17, X4-18 and X4-21)
**Status:** READY (8 Dec 2026). `batch/x4` has X4-15 and X4-15b (the sectors follow-up: `getFundSectors(schemeId, months, signal?)`, `SectorMonths = 12 | 24 | 36`, the types `SectorHistory`, `SectorHistoryUnavailable` and their parts, `sectorHistorySchema`, `fixtures/sector_history.json`) and the four formatters `formatRatio`, `formatPoints`, `formatCroreFromRupees`, `formatCompactCount` in `exploreFormat.ts`; the owner accepted every recommendation on 8 Dec (`decisions.md`, "8 Dec 2026 (owner: recommendations accepted for all)"), written into "Decisions already made" below. **Parent:** the plan `Docs/superpowers/plans/2026-12-07-explore-x4-research-depth-plan.md` ("Antigravity packet cards" table and its acceptance line, "Review Focus"), the owner's 8 Dec decisions (`decisions.md`, sections "8 Dec 2026: Explore owner decisions" and "8 Dec 2026 (owner: recommendations accepted for all)"), program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it). **No X4 card packet exists yet:** the per-card tables here are the specification; Claude writes the packets X4-17, X4-18, X4-21 from this file after your tests merge, and a packet may not contradict a test. Other cards: H4-RT1 (16, 19, 22), H4-RT3 (20, 23, 25), H4-RT4 (24, 26).
**Work in:** lane `C:\Users\Dell\lanes\unifolio-explore-x4-rt2`, branch `batch/x4-rt2`, **New**, cut from `batch/x4` (which has X4-15, X4-15b and the four formatters). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude. **Later builders:** Antigravity (X4-17 in `C:\Users\Dell\ag-explore-x4-track`, X4-18 in `...\ag-explore-x4-sect`, X4-21 in `...\ag-explore-x4-aum`), who get your tests and must make them pass without editing them.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, `Docs/orchestration/explore-mockups/token-map.md`, the plan above, the X4-15 handoff `Docs/orchestration/2026-12-08-explore-h4-15-fe-foundation-handoff.md`, **H4-RT1** `Docs/orchestration/2026-12-08-explore-h4-rt1-overview-performance-expenses-tests-handoff.md` (its "Rules for every test" apply here unchanged; read them there), then your base: `frontend/src/features/explore/` (`types.ts`, the block `// X4 research depth (H4-15)` and the sectors follow-up: `MonthRef`, `HoldingsMonths`, `HoldingsChanges`, `HoldingChangeRow`, `ChangeCounts`, `ChangesSummary`, `Comparison`, `HoldingsUnavailable`, `SectorHistory` and parts, `AumFlows`, `AumPoint`, `Growth1y`, `Outflow`, `FlowPoint`, `AumFlowsUnavailable`, schemas `holdingsMonthsSchema`, `holdingsChangesSchema`, `sectorHistorySchema`, `aumFlowsSchema`), `api.ts` (`getHoldingsMonths`, `getHoldingsChanges`, `getFundSectors`, `getAumFlows`), `fixtures/researchFixtures.test.ts`, `fixtures/holdings_months.json`, `holdings_changes.json`, `sector_history.json`, `aum_flows.json`, `exploreCopy.ts` (`exploreCopy.states`, `exploreMonthPickerCopy`) and its test, `exploreTerms.ts`, `exploreFormat.ts`, `components/MonthPicker.tsx` (`monthLabel`, the native `ex-month-picker` select) and its test, `fundTabs.render.test.tsx`, `ExploreFundPage.tsx`), `frontend/src/shell/testing.tsx`, `frontend/src/components/info/InfoPopover.tsx`, `frontend/src/lib/format.ts`, `frontend/src/features/individual-fund/components/SectionState.tsx`. Backend contracts (read-only): `backend/app/services/explore/holdings_changes.py`, `sector_history.py`, `aum_flows.py`, and the H4-6 handoff note "the front end shows the last six" (`Docs/orchestration/2026-12-07-explore-h4-6-sectors-allocation-handoff.md`, drift 6). Mockup text: `python3 Docs/orchestration/explore-mockups/packet_ref.py S12 1`, `S13 1`, `S16 1`, `S23 1` (month picker), `S8 4` (a section that cannot load).

## Your task queue
Write the **red tests, type-only prop files and copy additions** for three cards, in this order. You write **no component implementation**. Front end only; list the exact commands under "For Claude to run:" and finish as DONE.

1. **Copy first.** Append three NEW exported objects at the end of `exploreCopy.ts`, exactly as under "Copy" below: `exploreHoldingsTrackerCopy`, `exploreAllocationCopy`, `exploreAumFlowsCopy`; one appended `it` each at the end of `exploreCopy.test.ts` pinning the whole object with `toEqual`.
2. **X4-17 holdings tracker:** prop files and tests for `HoldingsTracker` and `ChangeBadge`.
3. **X4-18 allocation and sectors:** prop files and tests for `AllocationCard` and `SectorRotation`.
4. **X4-21 AUM and flows:** prop files and tests for `AumChart` and `FlowsChart`.
5. **Mount points:** `ExploreFundPage.x4rt2.mount.test.tsx`.

## Files you may create or edit (nothing else)
Under `frontend/src/features/explore/`: `components/HoldingsTracker.props.ts` and `.test.tsx`, `ChangeBadge.props.ts` and `.test.tsx`, `AllocationCard.props.ts` and `.test.tsx`, `SectorRotation.props.ts` and `.test.tsx`, `AumChart.props.ts` and `.test.tsx`, `FlowsChart.props.ts` and `.test.tsx`; `ExploreFundPage.x4rt2.mount.test.tsx`; `exploreCopy.ts` and `exploreCopy.test.ts` (**append only**). **No new fixture files:** the four goldens are the fixtures; every variant is built inside the test from `structuredClone` of a golden and passed through `checked(schema, value)` (the helper of H4-RT1's rules) with the X4-15 or follow-up schema. Never edit another lane's test, `types.ts`, `api.ts`, `exploreFormat.ts`, `MonthPicker.*` or a golden.

## Props (one `.props.ts` each; named exports of `components/<Name>.tsx`)
- `HoldingsTrackerProps = { schemeId: string }` (fetches months and changes itself; renders `MonthPicker`, the counts, the table with `ChangeBadge`, the summary).
- `ChangeBadgeProps = { kind: HoldingChangeRow["kind"]; wasName: string | null }`.
- `AllocationCardProps = { schemeId: string }` (fetches `getFundSectors` itself, owns the 12/24/36 choice, renders `SectorRotation`).
- `SectorRotationProps = { rotation: SectorHistory["rotation"]; months: SectorMonths; onMonths: (months: SectorMonths) => void }`.
- `AumChartProps = { schemeId: string }` (the AUM and flows section: fetches `getAumFlows`, renders the tiles, `FlowsChart` and the history table).
- `FlowsChartProps = { series: readonly FlowPoint[]; basis: AumFlows["basis"] }`.

## Rules for every test
Exactly H4-RT1's "Rules for every test" (strings by import and `fill`, real formatters and `monthLabel`, never `exact: true` (use `name: (n: string) => n === X`), test ids as listed, loading/failure/sibling per fetching section with `expect.any(AbortSignal)`, reason sentences inside `ex-<prefix>-unavailable`, `—` never `0`, API order, colour never alone, charts as `<figure>` + `role="img"` + `<figcaption>`, term tips by "name includes the label" then `exploreTerms[key]`, no score or rank text and no `ex-score-` element, api spies, `checked` variants, no today's date). Prefixes: X4-17 `ex-track-`, X4-18 `ex-sector-`, X4-21 `ex-aum-`. The one exception to "API order" is named in F8.

## X4-17 holdings tracker (S12, S23 month picker, S8 d)
Test ids: `ex-track-card` (root), `ex-track-compare`, `ex-track-history-from`, `ex-track-source`, `ex-track-count` (`data-kind`), `ex-track-no-comparison`, `ex-track-table`, `ex-track-asof`, `ex-track-row` (`data-kind`, `data-highlighted`), `ex-track-big-move` (inside a highlighted row), `ex-track-show-all` (button), `ex-track-summary-item` (`data-key` `top5`, `top10`, `count`, `biggest`), `ex-track-unavailable`, `ex-track-loading`, `ex-track-error`; `ex-track-badge` (`data-kind`, the `ChangeBadge` root). The picker is X4-15's `ex-month-picker` (not re-tested beyond what is below).

| # | HoldingsTracker state | Input | Expected |
|---|---|---|---|
| T1 | calls | goldens `holdings_months.json`, `holdings_changes.json` | `getHoldingsMonths(ID, AbortSignal)` and `getHoldingsChanges(ID, undefined, AbortSignal)` (latest month, no `month`) |
| T2 | ready | goldens | picker named `exploreMonthPickerCopy.label` with value `2026-10-01` and 36 options; `ex-track-compare` = `compare` with `monthLabel("2026-09-01")` |
| T3 | month not held (picker) | goldens | the option `2026-07-01` is disabled and reads `exploreMonthPickerCopy.notHeld(monthLabel("2026-07-01"), "not_disclosed")`; `2026-05-01` disabled with `before_history_start` |
| T4 | choose a month | change the select to `2026-09-01` | `getHoldingsChanges(ID, "2026-09-01", AbortSignal)`; no call for a disabled month |
| T5 | too new (history start) | goldens (`history_from` `2026-06-01`, 4 held) | `ex-track-history-from` = `historyFrom` with `monthLabel("2026-06-01")` |
| T6 | counts | golden | chips in order New, Exited, Increased, Decreased, Unchanged: `countLabels.new` with 1, `.exited` 1, `.increased` 2, `.decreased` 1, `.unchanged` 2; a `renamed` count of 0 has no chip, 2 gives `countLabels.renamed` with 2 |
| T7 | table | golden | title `tableTitle`, `ex-track-asof` = `asOf` with `formatDate("2026-10-31")`; seven column headers `columns.*` in order; seven `ex-track-row` in API order; per row weight and previous `formatPercent(v, { digits: 2 })`, change `formatPoints(v, { digits: 2 })`, shares `formatCompactCount(v)`, nulls `—` (Sample Metals: weight and shares `—`; Demo Motors: previous `—`) |
| T8 | badges | golden | each row's `ex-track-badge` `data-kind` equals the row's `kind` |
| T9 | big moves | golden (Demo Motors and Sample Metals highlighted) | those two rows have `data-highlighted="true"` and an `ex-track-big-move` with `bigMove`; no other row has one |
| T10 | show all | variant with 12 rows (copy rows, unique `key`) | 10 rows and `ex-track-show-all` = `showAll` with 12; press: 12 rows, button gone |
| T11 | summary | golden | four items: `summary.top5` `formatPercent("24.6300", { digits: 1 })`, `summary.top10`, `summary.count` `6`, `summary.biggest` `Demo Motors` and `biggestDelta` with `formatPoints("2.0500", { digits: 2 })`; variant `biggest_increase: null` gives `—` |
| T12 | from stored history | variant `source: "history"` | `ex-track-source` = `historySource`; absent on the golden (`main`) |
| T13 | no disclosure (first month) | variant `comparison: null`, all counts null, previous and change null, kinds `no_comparison` | no `ex-track-count`, no `ex-track-compare`; `ex-track-no-comparison` = `noComparison`; previous and change `—` |
| T14 | gap in months | variant `comparison: { previous_month: "2026-08-01", gap_months: 1 }` | `ex-track-compare` = `compareGap` with `monthLabel("2026-08-01")` |
| T15 | month not held (payload) | changes `{ status: "unavailable", reason: "not_disclosed", month: "2026-07-01" }` | `ex-track-unavailable` = `monthNotHeld` with `exploreMonthPickerCopy.notHeld(monthLabel("2026-07-01"), "not_disclosed")`; the picker stays; same reason without `month` gives `notHeldReasons.not_disclosed` |
| T16 | unavailable, no holdings (S8 d) | months `{ status: "unavailable", reason: "no_holdings" }` | `ex-track-unavailable` holds `exploreCopy.states.holdingsUnavailable` and `exploreCopy.states.sectionUnavailable`; no picker, no table |
| T17 | no stocks | changes `no_equity_holdings` | `noEquity` |
| T18 | loading, failure, sibling, no score or rank | | per the rules (failure of either call shows `ex-track-error`; Retry calls both again) |
| T19 | stale | — | not applicable (no stale signal; the disclosure date is T7's `asOf`) |

| # | ChangeBadge | Input | Expected |
|---|---|---|---|
| B1 | every kind | the eight `kind` literals | text `badge[kind]`; `renamed` with `wasName="Old Name Ltd"` reads `badgeRenamed` with that name |
| B2 | colour never alone | `increased`, `decreased` | text starts with `▲` / `▼` |

## X4-18 allocation and sectors (S13)
Test ids: `ex-sector-card` (root), `ex-sector-asset-item` (`data-key` `equity`, `debt`, `cash`, `other`), `ex-sector-cap-item` (`large`, `mid`, `small`, `other`), `ex-sector-mix` (figure), `ex-sector-mix-point` (`data-month`), `ex-sector-vs` (figure), `ex-sector-vs-row` (`data-sector`), `ex-sector-vs-unavailable`, `ex-sector-history-from`, `ex-sector-unavailable`, `ex-sector-loading`, `ex-sector-error`; `ex-sector-rotation` (figure, the `SectorRotation` root), `ex-sector-rotation-months` (group; buttons with `aria-pressed`), `ex-sector-rotation-head` (`aria-label`), `ex-sector-rotation-row` (`data-sector`), `ex-sector-rotation-cell` (`data-month`).

| # | AllocationCard / SectorRotation state | Input | Expected |
|---|---|---|---|
| A1 | call | golden `sector_history.json` | `getFundSectors(ID, 12, AbortSignal)` |
| A2 | asset allocation | golden | title `assetTitle`, month `monthLabel("2026-10-01")` (the last of `months`); items `assetLabels[key]` with `formatPercent(v, { digits: 0 })` for equity, debt, cash; a zero share (`other` `0.0000`) has no item |
| A3 | market-cap split | golden | title `capTitle`; large, mid, other items; `small` (`0.0000`) has no item |
| A4 | how the mix changed (too new) | golden (`limited: true`, 4 months) | figure `ex-sector-mix`: `mixTitle`, sub `mixSubLimited` with 4, four `ex-sector-mix-point` in month order, `role="img"` named `mixChartName`, figcaption `mixCaption` with `monthLabel("2026-07-01")` and `monthLabel("2026-10-01")`; a variant with 9 months and `limited: false` shows the last 6 points and `mixSub` with 6 |
| A5 | history start | golden | `ex-sector-history-from` = `historyFrom` with `monthLabel("2026-07-01")`; absent when `limited` is false |
| A6 | sectors vs category | golden | figure `ex-sector-vs`: `vsTitle`, legend `vsLegend`, three rows in API order with the sector name, `formatPercent(weight, { digits: 0 })` and `vsDifference` with `formatPoints(difference, { digits: 1 })`; `role="img"` named `vsChartName`; figcaption `vsCaption` |
| A7 | vs category unavailable | three variants (`pool_under_minimum`, `no_equity_holdings`, `metrics_not_ready`) | `ex-sector-vs-unavailable` = `vsReasons[reason]`; the asset, cap and rotation parts still render |
| A8 | rotation | golden | figure `ex-sector-rotation`: `rotationTitle`, sub `rotationSub` with 12; one `ex-sector-rotation-head` per `rotation.months` with `aria-label` `monthLabel(m)` and text its first letter; rows in API order; each cell `formatPoints(v, { digits: 0 })` (`+1`, `-2`); `role="img"` named `rotationChartName`; figcaption `rotationCaption` |
| A9 | months choice | press `monthsOptions[24]` | `onMonths(24)` (SectorRotation alone); in AllocationCard the second call is `getFundSectors(ID, 24, AbortSignal)` and that button is pressed |
| A10 | no disclosure | `{ status: "unavailable", reason: "no_holdings" }` | `ex-sector-unavailable` holds `exploreCopy.states.holdingsUnavailable` and `.sectionUnavailable` |
| A11 | loading, failure, sibling, no score or rank | | per the rules |
| A12 | stale, month not held | — | not applicable beyond A4 and A5 (the payload lists only held months) |

## X4-21 AUM and flows (S16)
Units: the payload is **rupees** (`unit: "rupees"`, owner 8 Dec); crore is shown through `formatCroreFromRupees` (never the lakh rule of the list rows). Test ids: `ex-aum-card` (root), `ex-aum-tile` (`data-key` `latest`, `growth`, `highest`, `outflow`), `ex-aum-tile-value`, `ex-aum-tile-note`, `ex-aum-estimate` (chip), `ex-aum-table`, `ex-aum-row` (`data-period`), `ex-aum-unavailable`, `ex-aum-loading`, `ex-aum-error`; `ex-aum-flows` (figure, the `FlowsChart` root), `ex-aum-flow-period` (`data-period`, `data-flow-reason` when the flow is null), `ex-aum-seg-market`, `ex-aum-seg-flow` (each with `aria-label`).

| # | AumChart / FlowsChart state | Input | Expected |
|---|---|---|---|
| F1 | call | golden `aum_flows.json` | `getAumFlows(ID, AbortSignal)` |
| F2 | tiles | golden | four tiles in order; `latest`: label `tileLatest`, value `crore` with `formatCroreFromRupees("9800000000.00")`, note `averageOf` with `monthLabel("2026-09-30")`, term tip `aum`; `growth`: `tileGrowth`, `formatPercent("22.5000", { digits: 0, signed: true })`; `highest`: `tileHighest`, value `monthLabel("2026-09-30")`; `outflow`: `tileOutflow`, value `monthLabel("2026-06-30")` and an `ex-aum-estimate` with `estimated` |
| F3 | too new (growth) | variant `growth_1y_pct: { value: null, reason: "history_under_12_months" }` | growth value `—`, note `growthShort` |
| F4 | no outflow | variant `biggest_outflow: null` | value `—`, note `noOutflow`, no `ex-aum-estimate` in that tile |
| F5 | flows chart | golden `series`, `basis` `amfi_quarterly` | figure `ex-aum-flows`: `chartTitle.amfi_quarterly`, `chartSub`, legend `legendMarket` and `legendFlow` (term tip `flows` on `legendFlow`), five `ex-aum-flow-period` in API order (oldest first); `role="img"` named `chartName`; figcaption `method` |
| F6 | segments | golden | period `2025-12-31`: `ex-aum-seg-market` `aria-label` = `segment` with `legendMarket`, `monthLabel("2025-12-31")`, `formatCroreFromRupees("400000000.00", { signed: true })`; its `ex-aum-seg-flow` the same with `legendFlow` and `"100000000.00"`; every flow segment's label contains `legendFlow` (flows are always labelled estimates) |
| F7 | no flow | golden first point (`flow_reason: "first_point"`) and variants for the other three reasons | that period has no segment, `data-flow-reason` equals the reason, and its text is `flowReasons[reason]` |
| F8 | history table (newest first: the one exception to API order, as S16 draws it) | golden | `tableTitle`, sub `tableSub.amfi_quarterly`; headers `columns.period.amfi_quarterly`, `columns.aum`, `columns.change`, `columns.growth`; five rows newest first; AUM `formatCroreFromRupees(aum)`, change `formatCroreFromRupees(change, { signed: true })`, growth `formatPercent(g, { digits: 1, signed: true })`; the oldest row's change and growth `—` |
| F9 | monthly basis | variant `basis: "disclosure_monthly"` | `chartTitle.disclosure_monthly`, `tableSub.disclosure_monthly`, `columns.period.disclosure_monthly` |
| F10 | unavailable | `{ status: "unavailable", reason: "no_aum" }` | `ex-aum-unavailable` = `unavailable`; no tile, chart or table |
| F11 | units | golden | no text in the card matches `/\blakh\b|\d L\b/`; the latest tile reads exactly `fill(crore, { value: formatCroreFromRupees("9800000000.00") })` |
| F12 | loading, failure, sibling, no score or rank | | per the rules |
| F13 | stale, no disclosure, month not held | — | not applicable (F9 is the basis label) |

## Mount points (`ExploreFundPage.x4rt2.mount.test.tsx`)
Copy the mock and mount of `fundTabs.render.test.tsx` with **every tab `ready: true`** (tab visibility is Claude's flip at integration, never tested here). Stub `fetch` by path: `/months` `holdings_months.json`, `/holdings-changes` `holdings_changes.json`, `/sectors` `sector_history.json`, `/aum-flows` `aum_flows.json`, the rest as that file does. Proofs: (M1) press the tab named `exploreCopy.tabs.portfolio`: `#ex-fund-panel-portfolio` contains `ex-track-card` and `ex-sector-card`, in that order (S12 before S13); (M2) press `exploreCopy.tabs.aumFlows`: `#ex-fund-panel-aum-flows` contains `ex-aum-card` and `ex-aum-flows`; (M3) the Overview panel never contains an `ex-track-`, `ex-sector-` or `ex-aum-` element.

## Copy (append exactly; every NEW string is owner-approved, 8 Dec)
```ts
// X4-17 holdings tracker. Mockup S12 except where marked NEW.
// NEW keys drafted by Claude 8 Dec, owner-approved 8 Dec: compareGap, historyFrom, historySource, countLabels.renamed, noComparison, badge.renamed/demerger/no_comparison, badgeRenamed, bigMove, showAll, monthNotHeld, notHeldReasons, noEquity.
export const exploreHoldingsTrackerCopy = {
  compare: "vs {previous}",
  compareGap: "vs {previous}, the nearest earlier month we hold",
  historyFrom: "History from {month}",
  historySource: "From our stored history of past disclosures.",
  countLabels: { new: "New {n}", exited: "Exited {n}", increased: "Increased {n}", decreased: "Decreased {n}", unchanged: "Unchanged {n}", renamed: "Renamed {n}" },
  noComparison: "No earlier month we hold to compare with.",
  tableTitle: "Stock holdings",
  asOf: "disclosure as of {date}",
  columns: { stock: "Stock", sector: "Sector", weight: "Weight", previous: "Prev.", change: "Change", shares: "Shares", status: "Status" },
  badge: { increased: "▲ Added", decreased: "▼ Trimmed", new: "New", unchanged: "No change", exited: "Exited", renamed: "Renamed", demerger: "Demerger", no_comparison: "Not compared" },
  badgeRenamed: "Renamed, was {was}",
  bigMove: "Big move",
  showAll: "Show all {n} stocks",
  summary: { top5: "Top 5 weight", top10: "Top 10 weight", count: "Number of stocks", biggest: "Biggest increase" },
  biggestDelta: "{delta} pts",
  monthNotHeld: "No holdings for {month}.",
  notHeldReasons: { before_history_start: "This month is before our records start.", not_disclosed: "The fund house did not publish this month." },
  noEquity: "This fund holds no stocks, so there are no stock changes to show.",
} as const;

// X4-18 allocation and sectors. Mockup S13 except where marked NEW.
// NEW keys drafted by Claude 8 Dec, owner-approved 8 Dec: mixSub, mixChartName, historyFrom, vsDifference, vsChartName, vsCaption, vsReasons, monthsOptions (24, 36), rotationChartName, rotationCaption; mixCaption uses full month labels where S13 shows "May to Oct".
export const exploreAllocationCopy = {
  assetTitle: "Asset allocation",
  assetLabels: { equity: "Equity {pct}", debt: "Debt {pct}", cash: "Cash {pct}", other: "Other {pct}" },
  capTitle: "Market-cap split",
  capLabels: { large: "Large {pct}", mid: "Mid {pct}", small: "Small {pct}", other: "Other {pct}" },
  mixTitle: "How the mix changed",
  mixSubLimited: "last {n} months (more needs stored history)",
  mixSub: "last {n} months",
  mixChartName: "Large-cap share each month",
  mixCaption: "Large-cap share, {from} to {to}. Month by month.",
  historyFrom: "History from {month}",
  vsTitle: "Sector weights vs category",
  vsLegend: "| = category average",
  vsDifference: "{pts} pts vs category",
  vsChartName: "Sector weights of this fund against the category average",
  vsCaption: "Each bar is the fund's share in a sector; the mark is the average of similar funds.",
  vsReasons: {
    pool_under_minimum: "Too few similar funds to compare.",
    no_equity_holdings: "This fund holds no stocks to compare by sector.",
    metrics_not_ready: "The category average is not worked out yet.",
  },
  rotationTitle: "Sector rotation",
  rotationSub: "{n} months, weight change in points",
  monthsOptions: { 12: "12 months", 24: "24 months", 36: "36 months" },
  rotationChartName: "Change in each sector's weight, month by month",
  rotationCaption: "Each cell is the change in a sector's weight from the month before, in percentage points.",
} as const;

// X4-21 AUM and flows. Mockup S16 except where marked NEW.
// NEW keys drafted by Claude 8 Dec, owner-approved 8 Dec: growthShort, noOutflow, chartTitle.disclosure_monthly, chartName, segment, flowReasons, tableSub.disclosure_monthly, columns.period.disclosure_monthly, unavailable.
export const exploreAumFlowsCopy = {
  tileLatest: "Current AUM",
  crore: "₹{value} Cr",
  averageOf: "{month} average",
  tileGrowth: "1Y growth",
  growthShort: "Needs a year of history.",
  tileHighest: "Highest AUM",
  tileOutflow: "Biggest outflow",
  estimated: "estimated",
  noOutflow: "No period with money taken out.",
  chartTitle: { amfi_quarterly: "AUM change each quarter", disclosure_monthly: "AUM change each month" },
  chartSub: "₹ Cr, split by cause (flows are estimated)",
  legendMarket: "Market movement",
  legendFlow: "Estimated net investor flow",
  chartName: "Change in fund size, split into market movement and estimated investor flow",
  segment: "{label}, {period}: {value}",
  method: "Estimated flow = change in average AUM minus what the market return alone would have added. AMFI does not publish this per scheme; the estimate carries that label.",
  flowReasons: {
    first_point: "No estimate: first period we hold.",
    no_price_history: "No estimate: no price history for this period.",
    gap_over_quarter: "No estimate: the gap since the last figure is too long.",
    no_price_near_period_end: "No estimate: no price near the end of this period.",
  },
  tableTitle: "AUM history",
  tableSub: { amfi_quarterly: "average AUM, quarterly", disclosure_monthly: "AUM, monthly" },
  columns: { period: { amfi_quarterly: "Quarter", disclosure_monthly: "Month" }, aum: "AUM (Cr)", change: "Change", growth: "Growth" },
  unavailable: "Fund size history is not available for this fund.",
} as const;
```
In the report, list mockup and NEW strings separately.

## Decisions already made (so you do not stop to ask)
- **Copy lives in new exports;** existing keys (`exploreCopy.states.holdingsUnavailable`, `.sectionUnavailable`, `exploreCopy.tabs.*`, `exploreMonthPickerCopy`) are imported, never copied.
- **Deviations from the mockups (Claude copies them into the packets):** formatter output wins over mockup digits and minus signs (`-0.75` where S12 prints `−0.75`, `₹980 Cr` from the golden); a zero share has no item (S13 draws no zero); rotation headers show the month's first letter as S13 does, with the full month as the accessible name; a highlighted row gets the visible word "Big move" because colour may not carry it alone (S12 shows no marker); S16's Highest AUM and Biggest outflow tiles show the month (as drawn), not an amount; the AUM table is newest first (as drawn) while the chart runs oldest to newest.
- **The month picker is X4-15's**: the tracker passes `months`, `value` and `onChange` and nothing else; not-held months are disabled there, so a not-held month can reach the payload only from an old address (T15).
- **"Show all"** follows S25's note "full tables behind Show all": ten rows first.
- **Base names:** `getFundSectors`, `SectorHistory`, `SectorHistoryUnavailable`, `sectorHistorySchema` and the three formatters are on `batch/x4`; use the real names and list any that differ from this file under drift.
- Tokens only; no literal colour. No test may use today's date.
- **Q1 decided (owner 8 Dec), "Big move":** yes, highlighted rows carry the visible word "Big move", as written.
- **Q2 decided (owner 8 Dec), biggest outflow tile:** month only, as S16 draws it; the amount is in the chart.
- **Q3 decided (owner 8 Dec):** every NEW string in this file is approved as written.

## Report
End with the CODEX REPORT block (DONE / PARTIAL / BLOCKED; "For Claude to run:" with the commands below and the expected failure ("every component and mount test fails because the component files do not exist; the copy tests pass"); "Decisions"; strings added (mockup and NEW separately); drift found, including the sectors type names you used). `git status: unavailable in sandbox, Claude runs it` if so; the encoding check `git diff | grep -n "Ã¢\|â‚¬\|â€"` (or a file search) prints nothing. A missing document or a wrong path is yours to work around and report.

For Claude to run (after the work):
- `export MSYS_NO_PATHCONV=1; wsl.exe -d Ubuntu -- bash "/mnt/c/Users/Dell/Desktop/MVP v1/wt/docs/Docs/orchestration/wave-fe-check.sh" ex-x4-rt2 test src/features/explore/exploreCopy.test.ts` (expected green), then the same with `src/features/explore/ExploreFundPage.x4rt2.mount.test.tsx src/features/explore/components/HoldingsTracker.test.tsx src/features/explore/components/ChangeBadge.test.tsx src/features/explore/components/AllocationCard.test.tsx src/features/explore/components/SectorRotation.test.tsx src/features/explore/components/AumChart.test.tsx src/features/explore/components/FlowsChart.test.tsx` (expected: red only for the missing components), then `ex-x4-rt2 types` (expected: only missing-module errors).
- `git -C C:/Users/Dell/lanes/unifolio-explore-x4-rt2 status --short` shows only the files listed above.

**Before dispatch (Claude):** (a) cut the lane: `git -C C:/Users/Dell/lanes/unifolio-explore-x4 worktree add C:/Users/Dell/lanes/unifolio-explore-x4-rt2 -b batch/x4-rt2 batch/x4`; (b) the sectors follow-up, the lane `ex-x4-rt2` in `wave-fe-check.sh` and the four formatters are already in place (8 Dec); (c) at merge keep every side of `exploreCopy.ts` and `exploreCopy.test.ts`; (d) propagate this file (commit in wt/docs, copy to the candidate, merge candidate into `batch/x4`) before cutting the lane.
