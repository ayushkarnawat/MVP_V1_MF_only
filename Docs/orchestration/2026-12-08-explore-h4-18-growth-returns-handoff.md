# Handoff: explore-h4-18-growth-returns (H4-18: the Performance tab's "Growth of ₹10,000" chart and "Returns" table, backend endpoints plus red tests)
**Status:** READY (8 Dec 2026). **Parent:** owner decision 14 of 8 Dec (`decisions.md`, section "8 Dec 2026, evening (owner: recommendations accepted for all)", item 14: "Build now ... the Performance tab's "Growth of ₹10,000" chart and Returns table (S14). Codex red tests (and backend fields if missing), then Antigravity cards"), mockup S14 (`python3 Docs/orchestration/explore-mockups/packet_ref.py S14 1`, first and second cards), the X4-19 packet (`Docs/orchestration/2026-12-08-explore-x4-19-performance-packet.md`, about line 38: both were "Not built, asserted absent"), program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide"). The layout copies H4-RT1 (`Docs/orchestration/2026-12-08-explore-h4-rt1-overview-performance-expenses-tests-handoff.md`); its "Rules for every test" apply here unchanged (the section prefixes are `ex-perf-growth-` and `ex-perf-returns-`).
**Work in:** lane `C:\Users\Dell\lanes\unifolio-explore-h4-18`, branch `batch/h4-18`, **New**, cut from `batch/x4`. Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude. **Later builder:** Antigravity (`GrowthChart` and `ReturnsTable` and their two mount lines in `ExploreFundPage.tsx`), who gets your tests and must make them pass without editing them.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, `Docs/orchestration/explore-mockups/token-map.md`, then your base:
- Backend: `backend/app/services/explore/rolling_stats.py` (`_ten_year`, `BenchmarkReady`, `BenchmarkUnavailable`, `BenchmarkReason`, `Unavailable`: read only, **do not edit**, H4-17 refactors it), `calc_series.py` (`_aligned`, and the comment "There is no persisted category price series"), `overview.py` (how `return_3y_pct` is anchored), `peer_pool.py` (`resolve_subject`, `pool_for`), `peer_rule.py` (`peer_flag`), `benchmarks.py` (`benchmark_for`), `backend/app/services/fund_page/performance.py` (`months_back`, `_weekly`, `_thin`, `MAX_POINTS`, `_align_on_or_before`), `fund_page/returns.py` (`_return_pct`), `fund_page/summary.py` (`_latest_cached_on_or_before`), `fund_page/schemas.py` (`plain`), `backend/app/services/analytics/risk_metrics.py` (`years_ago`), `metrics_job.py` (about line 290: `ret_1m` ... `ret_5y` are percent, annualised above 12 months), `backend/app/api/explore_rolling_stats.py` and `backend/app/api/explore.py` (route pattern and registration), `backend/tests/services/explore/test_rolling_stats.py` (its fund and benchmark fixture), `backend/tests/api/test_explore_rolling_stats.py`.
- Front end: `frontend/src/features/explore/types.ts` (`BenchmarkReady`, `RollingBenchmarkUnavailable`, `rollingStatsSchema`), `api.ts` (`getRollingStats`), `api.research.test.ts`, `fixtures/researchFixtures.test.ts`, `components/RollingStatsCard.tsx` and its test (P14 asserts "Growth of ₹10,000", "Since launch", "Category avg" and `ex-perf-returns` absent **when `RollingStatsCard` renders alone**: still true, because the new cards are siblings, not children; do not edit that test), `ExploreFundPage.tsx` (the `performance` panel: `ScenarioTable`, `RollingStatsCard`, `CalculatorCard`), `ExploreFundPage.x4rt1.mount.test.tsx` (copy its mock and mount), `exploreCopy.ts` (`explorePerformanceCopy`, `exploreExpensesCopy.categoryReasons`, `exploreCopy.variant`), `exploreFormat.ts` (`formatPoints`), `frontend/src/lib/format.ts` (`formatPercent`, `formatRupees`, `formatDate`), `frontend/src/shell/testing.tsx`.

## What the API carries today (checked on `batch/x4`)
| S14 element | Existing payload | Gap | This card |
|---|---|---|---|
| Growth of ₹10,000, Fund and Benchmark lines, 1M to Max | `/explore/funds/{id}/calc-series`: month-end fund NAV and benchmark TRI only (too coarse for 1M to 6M; benchmark chosen by `benchmark_for_scheme`). `/fund-page/{id}/performance`: daily/weekly rebased percent, periods 1M to 5Y and All, **no 10Y**, the fund page's declared benchmark | no Explore series at the 8 periods with the Explore category benchmark | **new endpoint** `GET /explore/funds/{id}/growth?period=` |
| Growth chart "Category avg" line | none (`calc_series.category_average` is always `null`, `not_available`; no stored category price series) | not computable without a peer series job | `category_average: null`, reason `not_available`; shown as "Not available yet." (Q2 precedent) |
| Returns table, This fund 1M to Since launch | `/fund-page/{id}/returns?mode=inception`: 1M, 3M, 6M, 1Y, 3Y, 5Y, since inception, **no 10Y**, no Difference row, declared benchmark | 10Y, Difference, Explore benchmark | **new endpoint** `GET /explore/funds/{id}/returns` |
| Returns table, Category avg | `explore_fund_metrics.ret_1m`, `ret_6m`, `ret_1y`, `ret_3y`, `ret_5y` per fund (nightly); no `ret_10y` (0078 has none), no since-launch average | 10Y and Since launch | mean of the peer pool per column; 10Y and Since launch `null` (`—`, as S14 draws for Since launch) |

**No migration.** Nothing is stored; both endpoints read `nav_history`, `benchmark_index_history`, `explore_fund_metrics`.

## Your task queue
1. **Backend, red first:** tests under "Backend tests", then `growth.py`, `returns_table.py`, the route file, the two goldens.
2. **Front-end types and api:** types, schemas, `getFundGrowth`, `getFundReturns`, their api test, golden byte copies.
3. **Copy:** append `exploreGrowthReturnsCopy` to `exploreCopy.ts`; one `it` in `exploreCopy.test.ts` pinning it with `toEqual`.
4. **Red component tests:** `GrowthChart` and `ReturnsTable` prop files and tests, the mount test `ExploreFundPage.h418.mount.test.tsx`, `fixtures/h418Fixtures.test.ts`. You write **no component code**.

## Files you may create or edit (nothing else)
Backend: `backend/app/services/explore/growth.py`, `returns_table.py`, `backend/app/api/explore_growth.py` (both routes), `backend/app/api/explore.py` (one import and one `include_router`), `backend/tests/services/explore/test_growth.py`, `test_returns_table.py`, `backend/tests/api/test_explore_growth.py`, `backend/tests/golden/explore/growth.json`, `returns.json` (new).
Front end, under `frontend/src/features/explore/`: `types.ts` (append one block), `api.ts` (append two functions), `api.h418.test.ts` (new), `fixtures/growth.json`, `fixtures/returns.json` (byte copies), `fixtures/h418Fixtures.test.ts`, `components/GrowthChart.props.ts` and `.test.tsx`, `components/ReturnsTable.props.ts` and `.test.tsx`, `ExploreFundPage.h418.mount.test.tsx`, `exploreCopy.ts` and `exploreCopy.test.ts` (**append only**). Never edit another lane's test, `rolling_stats.py`, `exploreTerms.ts`, `exploreFormat.ts` or another golden.

## Backend change
**Shared rules.** End row: the latest NAV on or before today (`_latest_cached_on_or_before`); leading zero or negative NAVs are skipped (as `period_series`). Benchmark: `benchmark_for(canonical_category(scheme.sebi_category))`, TRI rows from `benchmark_index_history`, database only (no live fetch). Arithmetic in `Decimal`; strings through `plain`. Unavailable: `{ status: "unavailable", reason: "no_prices" | "price_data_invalid" }` (reuse `rolling_stats.Unavailable` reasons by a local `Literal`, do not import-and-widen it).

**`growth.py`, `GET /explore/funds/{scheme_id}/growth?period=1Y`** (`period: Literal["1M","3M","6M","1Y","3Y","5Y","10Y","max"] = "1Y"`, 422 for anything else):
```python
class GrowthPoint(BaseModel):
    date: date
    fund: str               # 10000 * nav / nav_start, 2 places
    benchmark: str | None   # 10000 * tri / tri_start, 2 places; None where the TRI does not reach

class GrowthReady(BaseModel):
    status: Literal["ready"] = "ready"
    scheme_id: UUID; as_of: date; computed_at: datetime
    period: Literal[...]; start_date: date; end_date: date
    clamped: bool            # the fund's first price is after the period start; the chart starts there
    principal: str = "10000"
    points: list[GrowthPoint]
    benchmark: BenchmarkReady | BenchmarkUnavailable   # rolling_stats types, imported
    category_average: None = None
    category_average_reason: Literal["not_available"] = "not_available"
```
Start: `months_back(end, n)` for 1M, 3M, 6M; `years_ago(end, n)` for 1Y, 3Y, 5Y, 10Y (the 1Y/3Y/10Y anchors then match the overview and the 10-year card); `max` is the first price. The first point is the anchor row, the latest NAV on or before the start (the same row the Returns table uses, so the two agree), then every price after it to the end row. Sampling as `period_series`: every price up to 1Y, `_weekly` beyond, then `_thin(..., MAX_POINTS)`; first and last kept. Benchmark aligned on or before each point's date with `_align_on_or_before`; its base is the aligned level at the first point; no alignment at the first point gives `BenchmarkUnavailable(reason="benchmark_history_short")`, no category benchmark gives `no_category_benchmark`.

**`returns_table.py`, `GET /explore/funds/{scheme_id}/returns`:**
```python
ReturnsKey = Literal["1M", "6M", "1Y", "3Y", "5Y", "10Y", "since_launch"]   # S14's columns, in this order

class ReturnsPeriod(BaseModel):
    key: ReturnsKey
    annualised: bool         # 3Y, 5Y, 10Y; since_launch when over 365 days (Q16)
    start_date: date | None  # the fund's anchor row; None when the fund is too new
    fund_pct: str | None
    benchmark_pct: str | None
    category_pct: str | None
    difference_pts: str | None   # fund minus benchmark, subtracted before rounding

class ReturnsTable(BaseModel):
    status: Literal["ready"] = "ready"
    scheme_id: UUID; as_of: date; computed_at: datetime
    plan: Literal["direct", "regular"] | None
    end_date: date
    periods: list[ReturnsPeriod]          # always the seven keys, in order
    benchmark: BenchmarkReady | BenchmarkUnavailable
    category_pool_size: int | None
    category_as_of: date | None           # the metrics rows' source_nav_date (max over the pool)
    category_reason: Literal["metrics_not_ready", "pool_under_minimum"] | None
```
Fund cells: anchor as the growth starts (`months_back` for 1M and 6M, `years_ago` for years), the anchor row is the latest NAV on or before it, and the fund's first price must be on or before the anchor, else `None` (as `overview`'s 3-year rule). `_return_pct` with `annualised` as above. Benchmark cells: exactly `_ten_year`'s rule per column (TRI on or before the anchor target and on or before the end date; the end level must be after the anchor). Category cells: `resolve_subject` then `pool_for`; no subject gives `metrics_not_ready`; `peer_flag(len(pool)) == "not_ranked"` gives `pool_under_minimum`; otherwise each of 1M, 6M, 1Y, 3Y, 5Y is the arithmetic mean of the pool's non-null `ret_*` (`plain(sum / count, 4)`, `None` when none); 10Y and since_launch always `None`.

**Consistency (asserted by tests):** on the `test_rolling_stats.py` fixture extended to ten years, the 10Y row's `fund_pct`, `benchmark_pct`, `difference_pts` equal `rolling_stats(...).ten_year`'s; on `test_overview.py`'s fixture the 3Y `fund_pct` equals `overview(...).facts.return_3y_pct`; on any fixture the growth chart's last `fund` point divided by `principal` equals `1 + period return` of the matching Returns column (1Y) to 2 places.

## Backend tests (red first; Codex runs the synchronous ones)
`test_growth.py`: B1 default period 1Y, first point `fund == "10000.00"` and `benchmark == "10000.00"`; B2 every period returns its start (`months_back` / `years_ago`), and `max` starts at the first price; B3 a fund younger than the period: `clamped: true`, start = first price; B4 daily points up to 1Y, weekly beyond, never more than `MAX_POINTS`; B5 benchmark reasons (no category benchmark, history starting after the start); B6 no prices: `no_prices`; B7 a zero NAV first row is skipped; B8 values are `Decimal`-exact for a hand-computed case (e.g. NAV 10 to 12.5 gives `"12500.00"`); B9 `category_average is None` and reason `not_available`; B10 the golden (`growth.json`, period 1Y). `test_returns_table.py`: R1 seven periods in order; R2 absolute up to 1Y, annualised from 3Y, since_launch by the 365-day rule; R3 a too-new fund: 3Y, 5Y, 10Y `None` with `start_date None`; R4 difference is `plain(fund_raw - bench_raw, 4)`; R5 category mean over a pool of the minimum size, `metrics_not_ready`, `pool_under_minimum`; R6 10Y and since_launch category always `None`; R7 the consistency checks above; R8 the golden (`returns.json`: fund 1M to 5Y and since_launch filled, 10Y `None`, benchmark ready, category filled for at least 1Y and 3Y; list the values in the report). `tests/api/test_explore_growth.py` (Claude runs it): login required (401), golden through TestClient for both routes, `?period=2Y` gives 422, unknown scheme 404.

## Front-end types and api (append)
```ts
// H4-18 growth of 10,000 and returns table (decision 14, 8 Dec)
export type GrowthPeriod = "1M" | "3M" | "6M" | "1Y" | "3Y" | "5Y" | "10Y" | "max";
export interface GrowthPoint { date: string; fund: string; benchmark: string | null }
export interface GrowthReady { status: "ready"; scheme_id: string; as_of: string; computed_at: string; period: GrowthPeriod;
  start_date: string; end_date: string; clamped: boolean; principal: string; points: GrowthPoint[];
  benchmark: BenchmarkReady | RollingBenchmarkUnavailable; category_average: null; category_average_reason: "not_available" }
export type ReturnsKey = "1M" | "6M" | "1Y" | "3Y" | "5Y" | "10Y" | "since_launch";
export interface ReturnsPeriod { key: ReturnsKey; annualised: boolean; start_date: string | null; fund_pct: string | null;
  benchmark_pct: string | null; category_pct: string | null; difference_pts: string | null }
export interface ReturnsTable { status: "ready"; scheme_id: string; as_of: string; computed_at: string; plan: "direct" | "regular" | null;
  end_date: string; periods: ReturnsPeriod[]; benchmark: BenchmarkReady | RollingBenchmarkUnavailable;
  category_pool_size: number | null; category_as_of: string | null; category_reason: "metrics_not_ready" | "pool_under_minimum" | null }
export interface PerfUnavailable { status: "unavailable"; reason: "no_prices" | "price_data_invalid" }
export const growthSchema = either(obj<GrowthReady>({ ... }), perfUnavailableSchema);
export const returnsSchema = either(obj<ReturnsTable>({ ... }), perfUnavailableSchema);
```
`api.ts`: `getFundGrowth(schemeId: string, period?: GrowthPeriod, signal?: AbortSignal): Promise<GrowthReady | PerfUnavailable>` (no `period` param when undefined: the server default is 1Y) and `getFundReturns(schemeId: string, signal?: AbortSignal): Promise<ReturnsTable | PerfUnavailable>`, as `getRollingStats`. `api.h418.test.ts` proves the two paths, the query and the signal, as `api.research.test.ts` does. Byte-copy both goldens; `fixtures/h418Fixtures.test.ts` checks both against their schema and byte-identity with the backend goldens (the `fixtures.test.ts` pattern, `skipIf` the backend file is absent).

## Props (one `.props.ts` each; named exports of `components/<Name>.tsx`)
- `GrowthChartProps = { schemeId: string }` (fetches `getFundGrowth` itself; owns the period buttons).
- `ReturnsTableProps = { schemeId: string }` (fetches `getFundReturns` itself). The component name clashes with the data type: import the type as `import type { ReturnsTable as ReturnsTableData }`.

## Tests: `components/GrowthChart.test.tsx` (S14, first card, without the 52-week range which is `NavRangeChart`'s)
Test ids: `ex-perf-growth` (card root), `ex-perf-growth-period` (group, one button per period with `aria-pressed`), `ex-perf-growth-figure` (the `figure`), `ex-perf-growth-series` (`data-series` `fund` or `benchmark`, `data-points`), `ex-perf-growth-legend`, `ex-perf-growth-category` (legend item), `ex-perf-growth-clamped`, `ex-perf-growth-benchmark-note`, `ex-perf-growth-unavailable`, `ex-perf-growth-loading`, `ex-perf-growth-error`.

| # | State | Input | Expected |
|---|---|---|---|
| G1 | first call | golden `growth.json` | `getFundGrowth(ID, undefined, expect.any(AbortSignal))` |
| G2 | ready | golden | heading `growthTitle`; sub `growthSub`; eight buttons in order named `periodLabels[p]` for `1M` ... `max`; the payload's `period` (1Y) pressed, the others not |
| G3 | chart contract | golden | `ex-perf-growth-figure` holds one `role="img"` named `growthChartName` and a `figcaption` = `fill(growthCaption, { start: formatDate(start_date), fund: formatRupees(last fund), end: formatDate(end_date), benchmark: formatRupees(last benchmark) })`; two `ex-perf-growth-series` with `data-points` = the number of points with a value |
| G4 | legend | golden | legend names `legendFund`, `legendBenchmark`, `legendCategory`; `ex-perf-growth-category` contains `explorePerformanceCopy.categoryMedianMissing` |
| G5 | change period | press `periodLabels["5Y"]` | second call `getFundGrowth(ID, "5Y", AbortSignal)`; that button pressed after the answer |
| G6 | clamped | variant `clamped: true` | `ex-perf-growth-clamped` = `fill(growthClamped, { date: formatDate(start_date) })`; absent on the golden |
| G7 | benchmark unavailable | variants `no_category_benchmark`, `benchmark_history_short` (every `benchmark` null) | one series (`fund`); caption `growthCaptionNoBenchmark`; `ex-perf-growth-benchmark-note` = `explorePerformanceCopy.benchmarkReasons[reason]` |
| G8 | unavailable | `no_prices`, `price_data_invalid` | `ex-perf-growth-unavailable` = `explorePerformanceCopy.unavailable[reason]`; no figure; the period buttons stay |
| G9 | unknown reason | `{ status: "unavailable", reason: "not_computed_yet" }` cast (other lanes' mount tests answer unknown paths with it) | `ex-perf-growth-unavailable` = `explorePerformanceCopy.categoryMedianMissing`; nothing throws |
| G10 | loading, failure, sibling, new `schemeId`, no score or rank | | per the RT1 common rules (`ex-perf-growth-loading`, `ex-perf-growth-error`, `Retry`) |
| G11 | no forecast | golden | text matches none of `/\b(will|guarantee\w*|expected|forecast)\b/i` |

## Tests: `components/ReturnsTable.test.tsx` (S14, second card)
Test ids: `ex-perf-returns` (root), `ex-perf-returns-row` (`data-key` `fund`, `benchmark`, `category`, `difference`), `ex-perf-returns-cell` (`data-key` = period key), `ex-perf-returns-note`, `ex-perf-returns-benchmark-note`, `ex-perf-returns-category-note`, `ex-perf-returns-unavailable`, `ex-perf-returns-loading`, `ex-perf-returns-error`.

| # | State | Input | Expected |
|---|---|---|---|
| T1 | call | golden `returns.json` | `getFundReturns(ID, expect.any(AbortSignal))` |
| T2 | ready | golden | heading `returnsTitle`; sub `fill(returnsSub, { plan: exploreCopy.variant.direct, date: formatDate(end_date) })`; `getByRole("table", { name: n => n === returnsTitle })`; column headers in order `columnLabels[key]` |
| T3 | rows | golden | four rows in order, row headers `rowLabels.fund`, `.benchmark`, `.category`, `.difference`; seven cells each, in the payload's period order |
| T4 | values | golden | fund, benchmark, category cells `formatPercent(v, { digits: 1 })`; difference cells `formatPoints(v, { digits: 1 })` (`+3.1`); every null cell `—`, never `0` |
| T5 | annualised note | golden | `ex-perf-returns-note` = `returnsNote` |
| T6 | category note | golden | `ex-perf-returns-category-note` = `fill(categoryAsOf, { peers: category_pool_size, date: formatDate(category_as_of) })` |
| T7 | category reasons | variants `metrics_not_ready`, `pool_under_minimum` (every `category_pct` null) | the category row all `—`; note = `exploreExpensesCopy.categoryReasons[reason]` |
| T8 | benchmark unavailable | variants `no_category_benchmark`, `benchmark_history_short`, `benchmark_stale` | benchmark and difference rows all `—`; `ex-perf-returns-benchmark-note` = `explorePerformanceCopy.benchmarkReasons[reason]` |
| T9 | too new | variant 3Y, 5Y, 10Y all null | those cells `—` in every row |
| T10 | plan unknown | variant `plan: null` | sub `fill(returnsSubNoPlan, { date: formatDate(end_date) })` |
| T11 | unavailable and unknown reason | `no_prices`, `price_data_invalid`, and `not_computed_yet` cast | `explorePerformanceCopy.unavailable[reason]`, and `categoryMedianMissing` for the unknown one; no table |
| T12 | colour never alone | golden plus a negative-difference variant | every element with `data-tone` has `+`, `-` or `=` in its text |
| T13 | loading, failure, sibling, new `schemeId`, no score or rank | | per the RT1 common rules |

## Mount test (`ExploreFundPage.h418.mount.test.tsx`)
Copy the mock and mount of `ExploreFundPage.x4rt1.mount.test.tsx` (every tab `ready: true`); stub `/growth` with `growth.json`, `/returns` with `returns.json`, `/rolling-stats` with `rolling_stats.json`, the rest as that file. (M1) press the tab named `exploreCopy.tabs.performance`: `#ex-fund-panel-performance` contains `ex-perf-growth` and `ex-perf-returns`; (M2) document order is `ex-perf-growth`, then `ex-perf-returns`, then `ex-perf-rolling` (S14's order; the builder puts the two new cards at the top of the panel).

## Copy (append exactly; mockup text pre-approved under decision 14; NEW strings need approval)
```ts
// H4-18 growth of 10,000 and returns table. Mockup S14 except where marked NEW.
// TODO(copy): NEW keys drafted by Claude 8 Dec, need owner approval: growthChartName, growthCaption, growthCaptionNoBenchmark, growthClamped, returnsSubNoPlan, returnsNote, categoryAsOf.
export const exploreGrowthReturnsCopy = {
  growthTitle: "Growth of ₹10,000",
  growthSub: "NAV analysis",
  periodLabels: { "1M": "1M", "3M": "3M", "6M": "6M", "1Y": "1Y", "3Y": "3Y", "5Y": "5Y", "10Y": "10Y", max: "Max" },
  legendFund: "Fund",
  legendBenchmark: "Benchmark",
  legendCategory: "Category avg",
  growthChartName: "Value of ₹10,000 over the chosen period, this fund and its benchmark",
  growthCaption: "₹10,000 put in on {start} would be {fund} on {end}; in the benchmark, {benchmark}.",
  growthCaptionNoBenchmark: "₹10,000 put in on {start} would be {fund} on {end}.",
  growthClamped: "Prices start {date}, so the chart starts there.",
  returnsTitle: "Returns",
  returnsSub: "{plan} plan, to {date}",
  returnsSubNoPlan: "To {date}",
  columnLabels: { "1M": "1M", "6M": "6M", "1Y": "1Y", "3Y": "3Y", "5Y": "5Y", "10Y": "10Y", since_launch: "Since launch" },
  rowLabels: { fund: "This fund", benchmark: "Benchmark", category: "Category avg", difference: "Difference" },
  returnsNote: "Up to 1 year: total return. Longer periods: yearly average (annualised).",
  categoryAsOf: "Category avg of {peers} similar funds, as of {date}.",
} as const;
```
Existing approved keys are imported, never copied: `explorePerformanceCopy.categoryMedianMissing` ("Not available yet."), `.benchmarkReasons`, `.unavailable`; `exploreExpensesCopy.categoryReasons`; `exploreCopy.variant.direct` / `.regular`; `exploreCopy.tabs.performance`. Mockup-derived: `growthTitle`, `growthSub`, `periodLabels`, the three legend labels, `returnsTitle`, `returnsSub` (S14 "Direct plan, to 20 Nov 2026"), `columnLabels`, `rowLabels`. NEW: the seven in the TODO line.

## Decisions already made (so you do not stop to ask)
- **Decision 14 (owner, 8 Dec):** build both now; S14's words pre-approved.
- **Benchmark:** the Explore category benchmark (`benchmarks.benchmark_for`), as the rolling returns and the 10-year card: S14's 10Y column (15.6 / 13.4 / +2.2) is the 10-year card's, and its 3Y Difference (+3.1) is S25's "beats it by 3.1%" (H4-17), so all four must agree. The fund page's declared benchmark (`/fund-page/.../performance`) is not reused.
- **Category avg:** a simple mean of the peer pool's nightly returns (the word "avg" is the mockup's and `lists.py` already shows a category average); 10Y and Since launch have no stored peer value and show `—`; the growth chart's category line shows "Not available yet." (the owner's Q2 rule for S14: shown, never hidden), because no category price series exists.
- **Columns:** S14's seven (no 3M column in the table; the chart has 3M). Up to a year absolute, longer annualised (S14 note 2, Q16).
- **Not built here:** the Simple/Detailed switch; the 52-week range inside the chart card (it is `NavRangeChart`, X4-19); a hidden data table for the chart (not drawn; the caption carries the end values).
- **Charts are tested by contract, not pixels.** The builder may turn decimal strings into numbers only for SVG coordinates; every figure shown goes through `formatRupees` / `formatPercent` / `formatPoints` of the payload string. No float on money on the backend.
- Tokens only; no literal colour; no test uses today's date; role queries never `exact: true`.

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED per task and overall; "For Claude to run:" with the commands below and the expected result ("backend green; copy, api, fixture and golden byte-copy tests green; `GrowthChart`, `ReturnsTable` and the mount test red only because the components do not exist; `RollingStatsCard.test.tsx` still green"); "Decisions" (the goldens' values and any value you chose); strings added (mockup and NEW listed separately); drift found (every name that differed from this file); Open questions; `git status: unavailable in sandbox, Claude runs it` and the files you changed). Codex runs the synchronous backend tests itself, one pytest at a time, waiting up to 5 minutes before judging a run stalled. Before reporting run `git diff | grep -n "Ã¢\|â‚¬\|â€"` (or a file search of your changed files) and make it print nothing. A missing document or a wrong path is yours to work around and report, not a reason to stop.

For Claude to run (after the work):
- From `backend/` on the lane, one at a time: `python -m pytest tests/services/explore/test_growth.py tests/services/explore/test_returns_table.py -q`, then `python -m pytest tests/services/explore/test_rolling_stats.py tests/services/explore/test_overview.py -q`, then `python -m pytest tests/api/test_explore_growth.py tests/api/test_explore_rolling_stats.py -q` (expected green).
- `export MSYS_NO_PATHCONV=1; wsl.exe -d Ubuntu -- bash "/mnt/c/Users/Dell/Desktop/MVP v1/wt/docs/Docs/orchestration/wave-fe-check.sh" ex-h4-18 test src/features/explore/exploreCopy.test.ts src/features/explore/api.h418.test.ts src/features/explore/fixtures/h418Fixtures.test.ts src/features/explore/components/RollingStatsCard.test.tsx` (expected green), then the same with `src/features/explore/components/GrowthChart.test.tsx src/features/explore/components/ReturnsTable.test.tsx src/features/explore/ExploreFundPage.h418.mount.test.tsx` (expected: red only for the missing components), then `ex-h4-18 types` (expected: only missing-module errors).
- `git -C C:/Users/Dell/lanes/unifolio-explore-h4-18 status --short` shows only the files listed above.

**Before dispatch (Claude):** (a) cut the lane: `git -C C:/Users/Dell/lanes/unifolio-explore-x4 worktree add C:/Users/Dell/lanes/unifolio-explore-h4-18 -b batch/h4-18 batch/x4`; (b) add `ex-h4-18) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-h4-18/frontend" ;;` to `Docs/orchestration/wave-fe-check.sh`; (c) H4-17 and H4-18 both append to `exploreCopy.ts`, `exploreCopy.test.ts`, `types.ts`: keep every side at merge; H4-17 refactors `rolling_stats._ten_year` into `vs_benchmark(years)`, which this card must not touch; after both merge, Claude may point `returns_table.py`'s year columns at `vs_benchmark` (the R7 consistency tests guard it) and adds one cross-check that H4-17's glance `difference_pts` equals the 3Y `difference_pts` here; (d) the X4-19 packet's "Not built, asserted absent" line is superseded for these two cards by decision 14 (P14 itself stays valid); (e) propagate this file (commit in wt/docs, copy to the candidate, merge candidate into `batch/x4`) before cutting the lane; (f) get the owner's approval of the seven NEW strings before the Antigravity packet.
