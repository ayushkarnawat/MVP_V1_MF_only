# Antigravity packet H4-18b (growth and returns): the Performance tab's "Growth of ₹10,000" chart and "Returns" table (S14)

> Precondition met: the seven NEW strings were approved by the owner on 8 Dec (decisions.md item 15). The TODO(copy) comment above `exploreGrowthReturnsCopy` in exploreCopy.ts is stale; leave it, Claude removes it at merge.

**READY** (8 Dec 2026). The red tests, the two backend routes, the types, the api functions, the fixtures and the copy are on `batch/h4-18` (H4-18, Codex, reviewed and committed by Claude as `4ca4d1cc`). `types.ts` already carries `GrowthPeriod`, `GrowthChartPoint`, `GrowthReady`, `ReturnsKey`, `ReturnsPeriod`, `ReturnsTable`, `PerfUnavailable` and their schemas (`growthSchema`, `growthReadySchema`, `returnsSchema`, `returnsReadySchema`); `api.ts` already has `getFundGrowth` and `getFundReturns`; `exploreGrowthReturnsCopy` exists in `exploreCopy.ts`; `GrowthChart.props.ts` and `ReturnsTable.props.ts` exist. Every decision is made (section 6); nothing is open for this card. **Naming:** H4-18 is the Codex card (backend plus red tests); this file is its Antigravity follow-up, H4-18b. **Type rename:** the handoff's `GrowthPoint` is `GrowthChartPoint` in `types.ts` (Claude renamed it at review: `GrowthPoint` already names the calculator's point type at `types.ts` line 85). No test or props file uses either name, so nothing else changes; if you need the point type, import `GrowthChartPoint`.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-h418`. Branch: `ag/h4-18`. New folder and project. Cloned by Claude from the lane `C:\Users\Dell\lanes\unifolio-explore-h4-18`, branch `batch/h4-18` at `4ca4d1cc` (the red tests, the props contracts, the fixtures, the copy keys, the api functions and the types are all there), before this packet is pasted. Claude also copies the S14 mockup picture and tree into the folder (section 2).

## 1. Status and parent
Parent: owner decision 14 of 8 Dec (`decisions.md`, "8 Dec 2026, evening (owner: recommendations accepted for all)", item 14: "Build now ... the Performance tab's "Growth of ₹10,000" chart and Returns table (S14). Codex red tests (and backend fields if missing), then Antigravity cards"). Red tests and backend: handoff H4-18 `Docs/orchestration/2026-12-08-explore-h4-18-growth-returns-handoff.md` (its "Decisions already made" are the rules of this card; section 6 repeats them). Backend: `backend/app/services/explore/growth.py`, `returns_table.py`, `backend/app/api/explore_growth.py` (read-only), goldens `backend/tests/golden/explore/growth.json` and `returns.json`. The Performance tab as built: X4-19 `Docs/orchestration/2026-12-08-explore-x4-19-performance-packet.md` (its "Not built, asserted absent" line is superseded for these two cards by decision 14; its P14 test stays valid). Test id prefixes `ex-perf-growth-` and `ex-perf-returns-`. Program rules: `Docs/orchestration/2026-12-07-explore-common-rules.md`.

**This card builds two new components, `components/GrowthChart.tsx` and `components/ReturnsTable.tsx`, and mounts them at the top of the existing Performance panel in `ExploreFundPage.tsx`. Nothing else.** There is no separate Performance tab component: the Performance tab is the `{tab.key === "performance" && (<> ... </>)}` block inside `ExploreFundPage.tsx` (today `ScenarioTable`, `RollingStatsCard`, `CalculatorCard`), and that block is the only wiring you touch. `ScenarioTable`, `RollingStatsCard` (with its `NavRangeChart`), `CalculatorCard` and the rest of the page stay exactly as they are.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report. Both cards are drawn in S14 state 1 (the first two cards):

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S14 | 1 | `Docs/orchestration/explore-mockups/S14/01-performance-tab-returns-rolling-returns-nav-.html` | `Docs/orchestration/explore-mockups/S14/01-performance-tab-returns-rolling-returns-nav-.png` | `Docs/orchestration/explore-mockups/S14/01-performance-tab-returns-rolling-returns-nav-.tree.json` |

Text dump: `python3 Docs/orchestration/explore-mockups/packet_ref.py S14 1` (run from `wt/docs`). The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet. Route: `/explore/funds/:schemeId` (Performance tab). Themes: the mockup is light; dark is correct when every colour is a live token with a dark value. The shell is the existing one and is not rebuilt.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY, at the top of the Performance panel of S14 state 1:
1. **The "Growth of ₹10,000" card** (`ex-perf-growth`): a heading row (`Growth of ₹10,000` / `NAV analysis`); a row with the eight period buttons on the left (`1M 3M 6M 1Y 3Y 5Y 10Y Max`, one pressed) and the legend on the right (`Fund`, `Benchmark`, `Category avg`); the line chart (fund line, benchmark line, three light gridlines); then, below the chart, the plain-words caption, and the clamped and benchmark notes when they apply.
2. **The "Returns" card** (`ex-perf-returns`): a heading row (`Returns` / `Direct plan, to 20 Nov 2026`); a table with an empty corner, seven period columns (`1M 6M 1Y 3Y 5Y 10Y Since launch`) and four rows (`This fund`, `Benchmark`, `Category avg`, `Difference`); then the annualised note, the category note and the benchmark note when it applies.

Excerpt of the S14 strings this card builds, in order:

```text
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
1.8%  7.9%  16.2%  18.4%  21.0%  15.6%  17.1%
Benchmark
1.5%  6.4%  13.9%  15.3%  18.2%  13.4%  14.0%
Category avg
1.2%  6.1%  11.9%  15.3%  17.6%  13.0%  —
Difference
+0.3  +1.5  +2.3  +3.1  +2.8  +2.2  +3.1
```
(The figures are S14's illustration; the built cards show the payload's.)

Elements (from the tree): the chart card is `div.m-card` with `div.m-ch` (`h3` + `span.m-sub`), a flex row holding `span.m-seg` (eight `span`s, the pressed one `.on`) and `div.m-lgd` (three `span`s each with an `i` swatch), then `svg.m-chart` (`role="img"`, three gridlines in a `g`, three `polyline`s). The returns card is `div.m-card` with `div.m-ch`, then `div.m-tw` (horizontal scroll) around `table.m-t` (a header row with an empty `th` and seven `th.r`; four body rows each a `td` label and seven `td.r`).

**Hidden regions (S14 draws them, this card never builds them):** the `Simple` / `Detailed` switch in the tab row; inside the chart card, `52-week range`, `₹71.40 – ₹88.90`, `· today ₹84.21 (5.3% below high)`, the range bar and `NAV alone does not show whether a fund is cheap or expensive.` (all of it is `NavRangeChart`, already built by X4-19 and mounted inside `RollingStatsCard`); the whole third card (`Rolling 3 year returns` ..., built by X4-19); the sidebar, top bar, fund header and tab row (built).

**Named differences, decided (not a conflict, do not stop on them):**
1. *The category line.* S14 draws a dashed grey "Category avg" line. No category price series exists (`category_average` is always `null`, reason `not_available`), so no third line is drawn; the legend keeps `Category avg` and shows `Not available yet.` beside it (the owner's Q2 rule for S14: shown, never hidden).
2. *The chart's accessible name and caption.* S14's `svg` is labelled `Illustrative chart` and has no caption. The built `svg` is named `growthChartName` and a visible `figcaption` carries the plain-words reading (`growthCaption`), as the tests require.
3. *The notes.* S14 draws none of the clamped note, the benchmark note, the annualised note or the category note; they come from the tests (section 6).
4. *The heading level.* S14 uses `h3`; build `h2`, as the sibling cards on this tab do (`RollingStatsCard` and `NavRangeChart` use `h2`). Visual size as section 8.
5. *The card order.* S14 has no scenario table; the two new cards go at the very top of the panel, above `ScenarioTable` (mount test M2 checks growth, then returns, then rolling).
6. *Table header style.* S14's `th` is uppercase with letter spacing; build the table header with the existing Explore table style (`AumChart.tsx`'s `thLeftStyle` / `thRightStyle`: caption size, `--type-h2-weight`, `--ui-text-muted`, no uppercase). Letter spacing has no token.
7. *No colour on the Difference row.* S14 draws the Difference row in plain ink; build it the same: no `data-tone`, no `--pos-text` / `--neg-text`. The sign in the text (`+3.1`, `-1.1`) carries the direction.

## 4. Every string, verbatim

All strings by key (`exploreCopy.ts` is read-only for you; every key below exists, `exploreGrowthReturnsCopy` is pinned by `exploreCopy.test.ts`):

| Key | Text | Source |
|---|---|---|
| `exploreGrowthReturnsCopy.growthTitle` | `Growth of ₹10,000` | mockup S14 |
| `exploreGrowthReturnsCopy.growthSub` | `NAV analysis` | mockup S14 |
| `exploreGrowthReturnsCopy.periodLabels` | `1M`, `3M`, `6M`, `1Y`, `3Y`, `5Y`, `10Y`, `Max` (keys `1M` ... `10Y`, `max`) | mockup S14 |
| `exploreGrowthReturnsCopy.legendFund` | `Fund` | mockup S14 |
| `exploreGrowthReturnsCopy.legendBenchmark` | `Benchmark` | mockup S14 |
| `exploreGrowthReturnsCopy.legendCategory` | `Category avg` | mockup S14 |
| `exploreGrowthReturnsCopy.growthChartName` | `Value of ₹10,000 over the chosen period, this fund and its benchmark` | NEW (approved) |
| `exploreGrowthReturnsCopy.growthCaption` | `₹10,000 put in on {start} would be {fund} on {end}; in the benchmark, {benchmark}.` | NEW (approved) |
| `exploreGrowthReturnsCopy.growthCaptionNoBenchmark` | `₹10,000 put in on {start} would be {fund} on {end}.` | NEW (approved) |
| `exploreGrowthReturnsCopy.growthClamped` | `Prices start {date}, so the chart starts there.` | NEW (approved) |
| `exploreGrowthReturnsCopy.returnsTitle` | `Returns` | mockup S14 |
| `exploreGrowthReturnsCopy.returnsSub` | `{plan} plan, to {date}` | mockup S14 |
| `exploreGrowthReturnsCopy.returnsSubNoPlan` | `To {date}` | NEW (approved) |
| `exploreGrowthReturnsCopy.columnLabels` | `1M`, `6M`, `1Y`, `3Y`, `5Y`, `10Y`, `Since launch` (keys `1M` ... `10Y`, `since_launch`) | mockup S14 |
| `exploreGrowthReturnsCopy.rowLabels` | `This fund`, `Benchmark`, `Category avg`, `Difference` (keys `fund`, `benchmark`, `category`, `difference`) | mockup S14 |
| `exploreGrowthReturnsCopy.returnsNote` | `Up to 1 year: total return. Longer periods: yearly average (annualised).` | NEW (approved) |
| `exploreGrowthReturnsCopy.categoryAsOf` | `Category avg of {peers} similar funds, as of {date}.` | NEW (approved) |
| `exploreCopy.variant.direct` / `.regular` (existing) | `Direct` / `Regular` (the `{plan}` of `returnsSub`) | X1 |
| `explorePerformanceCopy.categoryMedianMissing` (existing) | `Not available yet.` (legend category note; unknown-reason fallback) | X4 |
| `explorePerformanceCopy.benchmarkReasons.*` (existing) | `No benchmark for this category.` / `The benchmark's history is too short.` / `The benchmark's prices are out of date.` | X4 |
| `explorePerformanceCopy.unavailable.no_prices` / `.price_data_invalid` (existing) | `No price history for this fund yet.` / `This fund's price history could not be read.` | X4 |
| `exploreExpensesCopy.categoryReasons.*` (existing) | `Not worked out yet.` (`metrics_not_ready`) / `Too few similar funds to compare.` (`pool_under_minimum`) | X4 |
| SectionState (existing) | `Retry` (its own button, unchanged) | X1 |

**Strings flagged NEW:** the seven marked NEW above (`growthChartName`, `growthCaption`, `growthCaptionNoBenchmark`, `growthClamped`, `returnsSubNoPlan`, `returnsNote`, `categoryAsOf`): drafted by Claude, **approved by the owner on 8 Dec (decisions.md item 15)**; no precondition remains. You add no string. The only literal characters you write are the dash `—` (the formatters return it; never write `0` for a missing value) and the placeholders filled in code (`{start}`, `{fund}`, `{end}`, `{benchmark}`, `{date}`, `{plan}`, `{peers}`). Fill placeholders with a private `fill` helper inside each component (`template.replace(/\{(\w+)\}/g, ...)`, as the tests do); no shared helper is added.

**Left out on purpose:** every hidden-region string of section 3.

## 5. DOM, test ids, buttons, roles

**Files:** `frontend/src/features/explore/components/GrowthChart.tsx` (new, named export `GrowthChart`), `frontend/src/features/explore/components/ReturnsTable.tsx` (new, named export `ReturnsTable`), `frontend/src/features/explore/ExploreFundPage.tsx` (two imports and two mount lines).

**Props contracts (unchanged, read-only):** `GrowthChart({ schemeId }: GrowthChartProps)` from `./GrowthChart.props`; `ReturnsTable({ schemeId }: ReturnsTableProps)` from `./ReturnsTable.props`. The component name `ReturnsTable` clashes with the data type: import the type as `import type { ReturnsTable as ReturnsTableData } from "../types"`.

**`ExploreFundPage.tsx`:** add `import { GrowthChart } from "./components/GrowthChart";` and `import { ReturnsTable } from "./components/ReturnsTable";` (alphabetical with the existing imports), and put `<GrowthChart schemeId={schemeId} />` then `<ReturnsTable schemeId={schemeId} />` as the first two children of the existing Performance fragment, above `<ScenarioTable schemeId={schemeId} />`. Do not gate them on `activeTab` (the existing Performance cards are not gated). No other change to `ExploreFundPage.tsx`; if a mount test proves more is needed, stop and report it.

**Fetching (both components, the `AumChart.tsx` / `RollingStatsCard.tsx` pattern).** Each component fetches its own data in a `useEffect` with an `AbortController`, aborts on cleanup, ignores answers after abort, and keeps a retry counter: `getFundGrowth(schemeId, period, controller.signal)` and `getFundReturns(schemeId, controller.signal)` from `../api`. Loading: `<div data-testid="ex-perf-growth-loading"><SectionState status="loading" label={copy.growthTitle}>{null}</SectionState></div>` (returns: `ex-perf-returns-loading`, label `returnsTitle`). Failure: `<div data-testid="ex-perf-growth-error"><SectionState status="error" label={...} onRetry={retry}>{null}</SectionState></div>` (returns: `ex-perf-returns-error`); its `Retry` button re-fetches with the same arguments. A sibling is never removed by either state.

**GrowthChart: the period.** The first request sends `period` `undefined` (the server default is 1Y; G1). Pressing a button requests that period. Store the choice with the scheme it belongs to (`{ schemeId, period }`) and derive `requested = choice?.schemeId === schemeId ? choice.period : undefined`, so a new `schemeId` fetches with `undefined` again (test "fetches a new scheme id"); Retry re-sends `requested` (test "fails independently ...": `undefined`). `aria-pressed="true"` goes on the payload's `period` when the data is ready (G2, G5: pressed after the answer); while loading or unavailable, on `requested` (none before the first answer).

**GrowthChart DOM (test ids):**
- Root `section` `data-testid="ex-perf-growth"`, always rendered. Inside it, always: the heading row (`h2` = `growthTitle`, a caption `span` = `growthSub`) and the controls row.
- Period group: `div` `data-testid="ex-perf-growth-period"` `role="group"` `aria-labelledby` = the heading's `useId`; eight `button type="button"` with `aria-pressed`, text `periodLabels[p]`, in the order `1M`, `3M`, `6M`, `1Y`, `3Y`, `5Y`, `10Y`, `max`. **The group stays rendered in every state** (ready, unavailable, loading, error), so the controls are reachable after an unavailable answer (G8).
- Legend: `div` `data-testid="ex-perf-growth-legend"` (ready only), three items, each label in its **own** `span` whose text is exactly the label (the test uses `getByText`): `Fund`; `Benchmark` (only when the benchmark line is drawn); and the category item `span data-testid="ex-perf-growth-category"` holding a swatch, `<span>{legendCategory}</span>`, a space and `<span>{explorePerformanceCopy.categoryMedianMissing}</span>`. Swatches are `aria-hidden="true"`.
- Figure (ready only): `figure` `data-testid="ex-perf-growth-figure"` holding exactly one element with `role="img"`: the `svg` with `aria-label={growthChartName}`. Inside the `svg`, one `g` per series: `data-testid="ex-perf-growth-series"` with `data-series="fund"` or `"benchmark"` and `data-points` = the number of points whose value for that series is not null (as a string). The fund series always; the benchmark series only when `benchmark.status === "ready"` and at least one point has a non-null `benchmark` (G7: one series when unavailable). Null values break the line (draw runs of consecutive values, as `CalcResultChart.tsx`'s `buildSegments`; a lone point is a small circle). Gridlines: three horizontal lines in a `g`, no axis text (the caption carries the dates and values).
- `figcaption` (inside the figure, after the `svg`): its `textContent` is **exactly** `fill(growthCaption, { start: formatDate(start_date), fund: formatRupees(last.fund), end: formatDate(end_date), benchmark: formatRupees(last.benchmark) })` where `last` is the last point; when the benchmark series is not drawn, `fill(growthCaptionNoBenchmark, { start, fund, end })`. Nothing else inside the `figcaption`.
- Below the figure, outside the `figcaption`: `p data-testid="ex-perf-growth-clamped"` = `fill(growthClamped, { date: formatDate(start_date) })` only when `clamped` is true (absent otherwise, G6); `p data-testid="ex-perf-growth-benchmark-note"` = `explorePerformanceCopy.benchmarkReasons[reason]` only when `benchmark.status === "unavailable"`.
- Unavailable: `p data-testid="ex-perf-growth-unavailable"` = `explorePerformanceCopy.unavailable[reason]` for `no_prices` / `price_data_invalid`; for any other reason (the `not_computed_yet` other lanes' mount tests answer with), `explorePerformanceCopy.categoryMedianMissing` (G9; check with `Object.hasOwn(explorePerformanceCopy.unavailable, reason)`, never throw). No figure, no legend; the heading and the period group stay.

**ReturnsTable DOM (test ids):**
- Root `section` `data-testid="ex-perf-returns"`, always rendered. Heading row (ready only): `h2` = `returnsTitle` (with a `useId`), and a caption `span`: `plan` not null gives `fill(returnsSub, { plan: plan === "direct" ? exploreCopy.variant.direct : exploreCopy.variant.regular, date: formatDate(end_date) })` (`Direct plan, to 30 Nov 2026`); `plan` null gives `fill(returnsSubNoPlan, { date: formatDate(end_date) })`.
- Table (ready only), inside a horizontal-scroll `div` (`overflowX: "auto"`): `table` with `aria-labelledby` = the heading id, so its accessible name is exactly `Returns`. `thead`: one row, an empty corner `td` (no text), then one `th scope="col"` per entry of `periods` in payload order, text `columnLabels[period.key]`. `tbody`: four `tr`, `data-testid="ex-perf-returns-row"`, `data-key` `fund`, `benchmark`, `category`, `difference` in that order; each row is one `th scope="row"` with `rowLabels[key]` then seven `td` (iterate `periods`, never a hard-coded key list), each `data-testid="ex-perf-returns-cell"` `data-key={period.key}`.
- Cell text: fund `formatPercent(fund_pct, { digits: 1 })`, benchmark `formatPercent(benchmark_pct, { digits: 1 })`, category `formatPercent(category_pct, { digits: 1 })`, difference `formatPoints(difference_pts, { digits: 1 })` (signed by default: `+5.9`, `-1.1`). A null gives the formatter's `—`; never `0`, never an empty cell. **No `data-tone` attribute anywhere** in the card (named difference 7; T12 holds trivially).
- Notes below the table (ready only), each a caption `p`: `ex-perf-returns-note` = `returnsNote`, always; `ex-perf-returns-category-note` = `exploreExpensesCopy.categoryReasons[category_reason]` when `category_reason` is not null, else `fill(categoryAsOf, { peers: category_pool_size, date: formatDate(category_as_of) })` when both are not null, else no note; `ex-perf-returns-benchmark-note` = `explorePerformanceCopy.benchmarkReasons[reason]` only when `benchmark.status === "unavailable"`.
- Unavailable: `p data-testid="ex-perf-returns-unavailable"` = `explorePerformanceCopy.unavailable[reason]` for `no_prices` / `price_data_invalid`, `categoryMedianMissing` for any other reason; no table.

**Decimal rule (both components, state it in a one-line comment above the chart's scaling helper).** Every payload number is a decimal string and stays one. **Pixel positions may use `Number`; displayed values must come from formatters on the decimal strings.** `Number(...)` is allowed only inside the private SVG coordinate code of `GrowthChart.tsx` (turning `point.fund` / `point.benchmark` into x/y, finding the min and max for the y scale, `toFixed(1)` on coordinates); a `Number` result is never shown, never formatted, never compared to decide a word. Every visible figure is `formatRupees`, `formatPercent`, `formatDate` (from `@/lib/format`) or `formatPoints` (from `../exploreFormat`) applied to the payload string. `ReturnsTable.tsx` has no `Number`, `parseFloat`, `Math` or float arithmetic at all.

**Chart geometry.** A fixed `viewBox` in SVG user units (S14 draws `0 0 320 110`, about 2.9 : 1; a wider unit box with the same ratio is fine), `width: 100%`, `height: auto`. x by point index (the backend already samples daily up to 1Y and weekly beyond); y scaled between the minimum and maximum of all drawn values with a small top and bottom pad, so both lines fit. Stroke widths and the gridline width are SVG user-unit attributes as in `CalcResultChart.tsx` (fund `2`, benchmark `1.5`, gridlines `0.6`), not CSS sizes. Use hand-built SVG like the existing Explore charts (`CalcResultChart.tsx` polylines; `FlowsChart.tsx` and `NavRangeChart.tsx` are `figure` + `role="img"` + `figcaption`): no chart library, not `d3-shape`, not `src/components/ui/charts/*`.

No new test id beyond these, no new prop, no component file beyond the two, no new helper file; private helpers (`fill`, the segment builder, the scale) live inside each component. The only focusable elements added are the eight period buttons (and SectionState's existing Retry).

**API contract (unchanged, read-only):** `GrowthReady`, `GrowthChartPoint`, `ReturnsTable`, `ReturnsPeriod`, `PerfUnavailable`, `BenchmarkReady`, `RollingBenchmarkUnavailable` in `types.ts`; `getFundGrowth(schemeId, period?, signal?)`, `getFundReturns(schemeId, signal?)` in `api.ts`. A field the packet names that is missing from `types.ts`: stop and report.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| growth first call | `fixtures/growth.json` | `getFundGrowth(ID, undefined, signal)` | none |
| growth ready | golden (period `1Y`, five points, benchmark `Nifty 500` ready) | heading, sub, eight buttons with `1Y` pressed, legend (Fund, Benchmark, Category avg + `Not available yet.`), figure with two series (`data-points` 5 and 5), caption `₹10,000 put in on 30 Nov 2025 would be ₹13,889 on 30 Nov 2026; in the benchmark, ₹12,500.` | S14 |
| growth period change | press `5Y` | second call `getFundGrowth(ID, "5Y", signal)`; `5Y` pressed after the answer | S14 |
| growth clamped | `clamped: true` | `Prices start 30 Nov 2025, so the chart starts there.` below the figure; absent on the golden | none |
| growth benchmark unavailable | `no_category_benchmark`, `benchmark_history_short`, every `benchmark` null | one series (`fund`); caption `growthCaptionNoBenchmark`; benchmark note = the reason line | none |
| growth unavailable | `no_prices`, `price_data_invalid` | the reason line in `ex-perf-growth-unavailable`; no figure; eight buttons stay | none |
| growth unknown reason | `not_computed_yet` (cast) | `Not available yet.`; nothing throws | none |
| returns call | `fixtures/returns.json` | `getFundReturns(ID, signal)` | none |
| returns ready | golden (`direct`, end `2026-11-30`, pool 6) | `Returns` / `Direct plan, to 30 Nov 2026`; table named `Returns`; seven columns; four rows; e.g. fund 1M `4.2%`, difference 1M `-1.1`, 1Y `+13.9`; 10Y all `—`; since-launch category `—` | S14 |
| returns notes | golden | `Up to 1 year: total return. Longer periods: yearly average (annualised).`; `Category avg of 6 similar funds, as of 30 Nov 2026.` | none |
| category unavailable | `metrics_not_ready`, `pool_under_minimum`, every `category_pct` null | category row all `—`; note `Not worked out yet.` / `Too few similar funds to compare.` | none |
| benchmark unavailable | `no_category_benchmark`, `benchmark_history_short`, `benchmark_stale` | benchmark and difference rows all `—`; benchmark note = the reason line | none |
| too new | 3Y, 5Y, 10Y all null | those cells `—` in every row | none |
| plan unknown | `plan: null` | sub `To 30 Nov 2026` | none |
| returns unavailable | `no_prices`, `price_data_invalid`, `not_computed_yet` (cast) | the reason line / `Not available yet.`; no table | none |
| negative difference | `periods[2].difference_pts = "-3.1000"` | `-3.1`, no colour, no `data-tone` | none |
| loading, failure | api pending / rejected | `ex-perf-*-loading`; `ex-perf-*-error` with `Retry`; a sibling stays | none |
| mount (M1, M2) | `ExploreFundPage` with every tab ready | Performance panel holds `ex-perf-growth`, then `ex-perf-returns`, then `ex-perf-rolling` | S14 |

**Decisions (made; nothing is open for this card):**
1. Benchmark is the Explore category benchmark (`benchmarks.benchmark_for`), the same as rolling returns, the 10-year card and the glance "beats it by" tile (H4-18 "Benchmark"); the fund page's declared benchmark is not reused.
2. Category avg is a simple mean of the peer pool's nightly returns; 10Y and Since launch have no stored peer value and show `—`; the chart's category line shows `Not available yet.` (shown, never hidden; named difference 1).
3. Columns are S14's seven (no 3M column in the table; the chart has 3M). Up to a year absolute, longer annualised (S14 note 2, Q16): the `returnsNote` says so.
4. Not built here: the Simple / Detailed switch; the 52-week range inside the chart card (`NavRangeChart`, X4-19); **a hidden data table for the chart** (H4-18 "Not built here": the chart's text alternative is its accessible name plus the visible `figcaption`, which carries the start and end values; adding a hidden table would add strings nobody approved).
5. Charts are tested by contract, not pixels: pixel positions may use `Number`; displayed values come from formatters on the decimal strings (section 5).
6. Direction is words and signs, never colour alone; neutral words, no forecast (`would be` is the only conditional, G11), no score or rank anywhere.

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md`. Cards: the existing Performance card style (`RollingStatsCard.tsx` / `AumChart.tsx` `cardStyle`: `--ui-elevated`, `1px solid var(--ui-border)`, `--radius-lg`, `--space-4` padding, `--space-3` gap, `--font-body`). Heading: `--font-display`, `--type-h2-size`, `--type-h2-weight`, `--type-h2-line-height`, `--ui-text`. Sub-lines, legend, notes, caption: `--type-caption-size`, `--type-caption-line-height`, `--ui-text-muted` (`--a-mut`, `--a-body`), `margin: 0`. Period group: copy `RollingStatsCard.tsx`'s window group exactly (`--ui-card` background (`--a-card`), `999px` pill, `--space-1` padding and gap; pressed button `--ui-elevated` with `--shadow-md` and `--ui-text`; others transparent with `--ui-text-muted`; `--type-caption-size`, `--type-body-medium-weight`; its `focus-visible` outline class with `--ui-focus`). Lines: fund `--c2` (S14 `#0D9488` is `--c2`'s light value; dark `#2DD4BF`), benchmark `--c3` (`--a-c3`, `#2563EB`), gridlines `--ui-divider` (`--a-div`). Legend swatches: `--c2`, `--c3`, and for Category avg `--ui-text-muted` at `opacity: 0.8` (`--a-ico` `#9B9B9B` has no exact token: token-map's rule; list it in your report as a named difference); swatch size `var(--space-2)` square, `calc(var(--space-1) / 2)` radius (as `FlowsChart.tsx`). Table: `AumChart.tsx`'s `thLeftStyle` / `thRightStyle` / `tdLeftStyle` / `tdRightStyle` values (`--ui-divider` rules, `--space-2` padding, `tabular-nums` on figures, numbers right-aligned, row headers left-aligned). No new colour, size, radius or spacing; hex only in token CSS. A value with no token is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

| element | class | x | y | w | h | font | colour | background | radius | padding |
|---|---|---|---|---|---|---|---|---|---|---|
| growth card | `div.m-card` | 175 | 243 | 1232 | 530 (includes the hidden 52-week range) | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) (`--ui-elevated`) | 18px | 13px 15px |
| growth heading | `h3` | 191 | 257 | 110 | 14 | 13px 700 | rgb(17, 17, 17) | none | 0 | 0 |
| period group | `span.m-seg` | 191 | 281 | 252 | 23 | 9.5px 600 | rgb(113, 113, 113) | rgb(245, 245, 245) (`--ui-card`) | 99px | 3px, gap 2px |
| pressed period | `span.on` | 288 | 284 | 25 | 17 | 9.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 99px | 2px 8px |
| legend | `div.m-lgd` | 1211 | 286 | 179 | 13 | 9.5px 400 | rgb(75, 75, 75) | none | 0 | gap 10px |
| chart | `svg.m-chart` | 191 | 305 | 1200 | 412 | n/a | n/a | none | 0 | 0 |
| returns card | `div.m-card` | 175 | 800 | 1232 | 168 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px | 13px 15px |
| returns heading | `h3` | 191 | 814 | 45 | 14 | 13px 700 | rgb(17, 17, 17) | none | 0 | 0 |
| table | `table.m-t` | 191 | 837 | 1200 | 118 | 10px 400 | rgb(17, 17, 17) | none | 0 | 0 |
| corner header | `th` | 191 | 837 | 231 | 18 | 8.5px 700 | rgb(113, 113, 113) | none | 0 | 4px 6px |
| period header | `th.r` | 422 | 837 | 108 to 126 (`Since launch` 243) | 18 | 8.5px 700 | rgb(113, 113, 113) | none | 0 | 4px 6px |

The period group sits left and the legend right on one row, wrapping under each other on narrow widths (`flex-wrap`). The chart spans the card's width. The table scrolls sideways inside its card on narrow widths, never squeezes or truncates a figure (`white-space: nowrap` on cells, as S14's `.m-t td`). The two cards stack with the panel's existing gap above `ScenarioTable`.

## 9. Accessibility and keyboard

Each card is a `section` whose `h2` names it. The period buttons are a labelled `role="group"`; each button has `aria-pressed` and its visible text as its name; Tab reaches them in order, Space / Enter presses (native buttons). The chart is one `role="img"` with the name `growthChartName`; its series `g` elements carry no role; the `figcaption` gives the plain-words values, so nothing in the chart depends on seeing it. Legend swatches are `aria-hidden="true"`. The returns table is a real `table` named `Returns`, with `scope="col"` column headers and `scope="row"` row headers, so a screen reader announces "This fund, 1Y, 38.9%". Colour is never the only signal: the Difference row's sign is in its text; a missing value is `—` with a reason in words. Nothing else new is focusable.

## 10. Red tests and fixtures

Red tests (Codex, handoff **H4-18** `Docs/orchestration/2026-12-08-explore-h4-18-growth-returns-handoff.md`; committed on `batch/h4-18` as `4ca4d1cc`), all under `frontend/src/features/explore/`. **Red today, green after this card: 32 tests** (names verbatim). The two component suites fail to load today (`./GrowthChart` and `./ReturnsTable` do not exist), so every `it` in them is red; the mount suite loads and its 2 tests fail.

`components/GrowthChart.test.tsx` (14 red)
- **G1** `requests the server default period with cancellation`
- **G2** `shows the heading and all eight periods in order with the payload period pressed`
- **G3** `provides the named image, plain caption and series point counts`
- **G4** `keeps all legend labels and the unavailable category explanation`
- **G5** `requests and presses a changed period after the answer`
- **G6** `explains a clamped start and omits the note otherwise`
- **G7** `keeps only the fund series and its caption for each unavailable benchmark`
- **G8** `explains each unavailable price state while keeping the period controls`
- **G9** `handles an unknown unavailable reason without throwing`
- **G10a** `loads independently and leaves a sibling visible`
- **G10b** `fails independently and retries without removing its sibling`
- **G10c** `fetches a new scheme id`
- **G10d** `shows no score or rank`
- **G11** `makes no forecast`

`components/ReturnsTable.test.tsx` (16 red)
- **T1** `requests returns with cancellation`
- **T2** `names the table and shows the plan, end date and seven columns in order`
- **T3** `keeps all four row headers and seven cells per row in payload order`
- **T4** `formats each percentage and point difference and keeps nulls as dashes`
- **T5** `explains absolute and annualised returns`
- **T6** `dates the category average and names its pool size`
- **T7** `explains each unavailable category and keeps all its cells as dashes`
- **T8** `explains each unavailable benchmark and keeps benchmark and difference as dashes`
- **T9** `shows dashes in every row for the long periods of a young fund`
- **T10** `uses the dated subline when the plan is unknown`
- **T11** `explains unavailable prices and falls back safely for an unknown reason`
- **T12** `never uses colour alone for signed figures`
- **T13a** `loads independently while a sibling remains visible`
- **T13b** `fails independently and retries while a sibling remains visible`
- **T13c** `fetches when the scheme id changes`
- **T13d** `shows no score or rank`

`ExploreFundPage.h418.mount.test.tsx` (2 red)
- **M1** `mounts growth and returns inside the Performance panel`
- **M2** `orders growth before returns before rolling statistics`

**Guards, green before and after (must stay green):** `components/RollingStatsCard.test.tsx` (P14 asserts `Growth of ₹10,000`, `Since launch`, `Category avg` and `ex-perf-returns` absent when `RollingStatsCard` renders alone: still true, the new cards are siblings, not children); `ExploreFundPage.test.tsx` (F13: the calculator tile opens the Performance tab); `ExploreFundPage.x4rt1.mount.test.tsx` (its fetch stub answers `/growth` and `/returns` with `not_computed_yet`: G9 and T11's fallback keep it green); `api.h418.test.ts`; `fixtures/h418Fixtures.test.ts` (schema plus byte-identity with the backend goldens); `exploreCopy.test.ts` (pins `exploreGrowthReturnsCopy`).

Fixtures (read-only): `fixtures/growth.json` (byte copy of the backend golden: scheme `00000000-0000-0000-0000-000000000418`, period `1Y`, `2025-11-30` to `2026-11-30`, not clamped, principal `10000`, five points from `10000.00` / `10000.00` to `13888.89` / `12500.00`, benchmark `nifty_500` / `Nifty 500` ready, `category_average` null, reason `not_available`), `fixtures/returns.json` (byte copy: plan `direct`, end `2026-11-30`, seven periods; 1M fund `4.1667` benchmark `5.2632` category `3.5000` difference `-1.0965`; 10Y all null; since-launch category null; benchmark ready; pool 6 as of `2026-11-30`; `category_reason` null). The tests build every other case with `structuredClone` and pass it through `growthSchema` / `returnsSchema`.

## 11. Allowed and forbidden files

Allowed to edit: `frontend/src/features/explore/components/GrowthChart.tsx` (new), `frontend/src/features/explore/components/ReturnsTable.tsx` (new), `frontend/src/features/explore/ExploreFundPage.tsx` (only the two imports and the two mount lines at the top of the `tab.key === "performance"` fragment). Nothing else.

Forbidden: every test file (`components/GrowthChart.test.tsx`, `components/ReturnsTable.test.tsx`, `ExploreFundPage.h418.mount.test.tsx`, `ExploreFundPage.test.tsx`, `ExploreFundPage.x4rt*.mount.test.tsx`, `components/RollingStatsCard.test.tsx`, `api.h418.test.ts`, `fixtures/*.test.ts`, `exploreCopy.test.ts`, and every other `*.test.*`), every `*.props.ts` contract (`components/GrowthChart.props.ts`, `components/ReturnsTable.props.ts`, all others), every fixture, `exploreCopy.ts`, `types.ts`, `api.ts`, `exploreFormat.ts`, `exploreTerms.ts`, `fundTabs.ts`, `useExploreSection.ts`, every other component (`RollingStatsCard.tsx`, `NavRangeChart.tsx`, `ScenarioTable.tsx`, `CalculatorCard.tsx`, `CalcResultChart.tsx`, `AumChart.tsx`, `FlowsChart.tsx`, ...), `frontend/src/components/**`, `frontend/src/shell/**`, `frontend/src/lib/**`, `frontend/src/styles/**`, `frontend/src/features/individual-fund/**`, `frontend/src/features/mutual-funds/**`, `frontend/package.json`, `backend/**`. A file you need outside the list is reported, not edited.

## 12. Commands

Only these (run from the Ubuntu shell, `wave-fe-check.sh` in `wt/docs/Docs/orchestration/`; the lane name `ag-explore-h418` resolves through the existing `ag-explore-*` rule):
- `wave-fe-check.sh ag-explore-h418 test src/features/explore/components/GrowthChart.test.tsx src/features/explore/components/ReturnsTable.test.tsx src/features/explore/ExploreFundPage.h418.mount.test.tsx` (first to show the 32 tests of section 10 failing, then green),
- `wave-fe-check.sh ag-explore-h418 test src/features/explore/components/RollingStatsCard.test.tsx src/features/explore/ExploreFundPage.test.tsx src/features/explore/ExploreFundPage.x4rt1.mount.test.tsx src/features/explore/api.h418.test.ts src/features/explore/fixtures/h418Fixtures.test.ts src/features/explore/exploreCopy.test.ts` (green before and after),
- `wave-fe-check.sh ag-explore-h418 types`, `lint src/features/explore`, and `build` at the end.
No other command; no full suite run.

## 13. Report block

```
ANTIGRAVITY REPORT: H4-18b (growth and returns)
status: done | partial | blocked
files changed:
tests shown failing, then passing (paths and names; expected 32: G1 to G11 with G10a to G10d (14), T1 to T13 with T13a to T13d (16), M1, M2):
guards still green (paths):
strings flagged NEW:
Number() uses (file, line, what it computes; expected: only SVG coordinates in GrowthChart.tsx):
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-h418 (branch ag/h4-18, cloned from batch/h4-18). Read this packet top to bottom (Docs/orchestration/2026-12-08-explore-h4-18b-growth-returns-packet.md), then the red tests listed in section 10 (they are already on your branch; never edit them, any *.props.ts file, any fixture, exploreCopy.ts, types.ts, api.ts or exploreFormat.ts). Show the 32 tests failing, then create components/GrowthChart.tsx (the "Growth of ₹10,000" card: eight period buttons, legend, a hand-built SVG line chart with role="img", its name and a figcaption) and components/ReturnsTable.tsx (the "Returns" table: seven period columns, four rows, its notes), each fetching its own data, and mount both at the top of the existing Performance fragment in ExploreFundPage.tsx (two imports, two lines, above ScenarioTable), until they pass; run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13 with status "done" and the 32 tests turned green. Both cards are drawn in mockup S14 state 1; the mockup wins over every sentence in the packet; if it and a decision disagree, or a field or string is missing, stop and report. No literal colours, sizes, radii or spacing: tokens only. Every visible string comes from exploreCopy.ts by key (exploreGrowthReturnsCopy, explorePerformanceCopy, exploreExpensesCopy, exploreCopy.variant). Decimals stay strings: pixel positions may use Number, displayed values must come from formatRupees, formatPercent, formatDate or formatPoints on the decimal strings; ReturnsTable has no Number, Math or float at all. No data-tone and no colour on the Difference row. No chart library. Mobile is not touched.
```

## Appendix A. Reference markup (verbatim, light)

### S14 state 1

The first two cards, verbatim from the drawing (inside the chart card, the `52-week range` line, the `m-rng` bar and the `NAV alone ...` note are hidden regions; the `i.mn` markers are the plan's numbered notes, not part of the app):

```html
<div class="m-card" ><div class="m-ch"><h3>Growth of &#8377;10,000</h3><span class="m-sub">NAV analysis</span></div><div style="display:flex;justify-content:space-between;align-items:center"><span class="m-seg"><span>1M</span><span>3M</span><span>6M</span><span class="on">1Y</span><span>3Y</span><span>5Y</span><span>10Y</span><span>Max</span></span><div class="m-lgd"><span><i style="background:#0D9488"></i>Fund</span><span><i style="background:#2563EB"></i>Benchmark</span><span><i style="background:#9B9B9B"></i>Category avg</span></div></div><svg class="m-chart" viewBox="0 0 320 110" role="img" aria-label="Illustrative chart"><g stroke="var(--a-div)" stroke-width="0.6"><line x1="10" y1="20" x2="316" y2="20"/><line x1="10" y1="55" x2="316" y2="55"/><line x1="10" y1="90" x2="316" y2="90"/></g><polyline fill="none" stroke="#0D9488" stroke-width="1.5" points="10,95 60,88 110,80 160,70 210,58 260,44 310,32"/><polyline fill="none" stroke="#2563EB" stroke-width="1.5" points="10,95 60,90 110,84 160,77 210,66 260,55 310,46"/><polyline fill="none" stroke="#9B9B9B" stroke-width="1.5" stroke-dasharray="4 3" points="10,95 60,92 110,88 160,82 210,74 260,66 310,58"/></svg><div style="font-size:9.5px">52-week range <b>&#8377;71.40 &ndash; &#8377;88.90</b> &middot; today &#8377;84.21 (5.3% below high)</div><div class="m-rng"><i style="left:0;right:0"></i><u style="left:74%"></u></div><p class="m-note">NAV alone does not show whether a fund is cheap or expensive.</p></div><i class="mn">1</i><div class="m-card" ><div class="m-ch"><h3>Returns</h3><span class="m-sub">Direct plan, to 20 Nov 2026</span></div><div class="m-tw"><table class="m-t"><tr><th></th><th class="r">1M</th><th class="r">6M</th><th class="r">1Y</th><th class="r">3Y</th><th class="r">5Y</th><th class="r">10Y</th><th class="r">Since launch</th></tr><tr><td>This fund</td><td class="r">1.8%</td><td class="r">7.9%</td><td class="r">16.2%</td><td class="r">18.4%</td><td class="r">21.0%</td><td class="r">15.6%</td><td class="r">17.1%</td></tr><tr><td>Benchmark</td><td class="r">1.5%</td><td class="r">6.4%</td><td class="r">13.9%</td><td class="r">15.3%</td><td class="r">18.2%</td><td class="r">13.4%</td><td class="r">14.0%</td></tr><tr><td>Category avg</td><td class="r">1.2%</td><td class="r">6.1%</td><td class="r">11.9%</td><td class="r">15.3%</td><td class="r">17.6%</td><td class="r">13.0%</td><td class="r">&mdash;</td></tr><tr><td>Difference</td><td class="r">+0.3</td><td class="r">+1.5</td><td class="r">+2.3</td><td class="r">+3.1</td><td class="r">+2.8</td><td class="r">+2.2</td><td class="r">+3.1</td></tr></table></div></div><i class="mn">2</i>
```

The mockup CSS for these classes (`_plan.css`, for proportions only; build with tokens; the later `_plan.css` overrides are folded in where they change a value):

```css
.m-card{background:var(--a-elev);border:1px solid var(--a-div);border-radius:16px;padding:12px 14px;margin-bottom:10px;min-width:0}
.m-card h3{font-size:12.5px;font-weight:700}
.m-ch{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px}
.m-sub{color:var(--a-mut);font-size:10px}
.m-seg{display:inline-flex;border:1px solid var(--a-div);border-radius:99px;padding:2px;gap:2px}
.m-seg span{font-size:9.5px;font-weight:600;padding:2px 8px;border-radius:99px;color:var(--a-mut)}
.m-seg span.on{background:var(--a-card);color:var(--a-ink);box-shadow:0 1px 2px rgba(0,0,0,.12)}
/* override */ .m-seg{background:var(--a-card);border:0;padding:3px}
/* override */ .m-seg span.on{background:var(--a-elev);box-shadow:0 2px 6px -2px rgba(8,26,18,.25)}
.m-lgd{display:flex;gap:10px;flex-wrap:wrap;font-size:9.5px;color:var(--a-body);margin:6px 0}
.m-lgd i{display:inline-block;width:8px;height:8px;border-radius:2px;margin-right:4px;vertical-align:-1px}
.m-chart{width:100%;height:auto;display:block}
.m-chart text{font-family:'Manrope',sans-serif;fill:var(--a-mut);font-size:7px}
.m-note{font-size:9.5px;color:var(--a-mut)}
.m-tw{overflow-x:auto}
.m-t{width:100%;border-collapse:collapse;font-size:10px}
.m-t th{text-align:left;font-weight:600;color:var(--a-mut);padding:4px 6px;border-bottom:1px solid var(--a-div);white-space:nowrap}
/* override */ .m-t th{text-transform:uppercase;letter-spacing:.06em;font-size:8.5px;font-weight:700}
.m-t td{padding:5px 6px;border-bottom:1px solid var(--a-div);vertical-align:middle;white-space:nowrap}
.m-t tr:last-child td{border-bottom:0}
.m-t td.r,.m-t th.r{text-align:right}
```
