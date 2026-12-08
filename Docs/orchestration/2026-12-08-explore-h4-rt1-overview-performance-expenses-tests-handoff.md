# Handoff: explore-h4-rt1-overview-performance-expenses-tests (H4-RT1: red tests for the overview extras, performance remainder and expenses cards X4-16, X4-19 and X4-22)
**Status:** READY (8 Dec 2026). `batch/x4` has X4-15 and X4-15b (the sector and updates front-end types) and the four formatters `formatRatio`, `formatPoints`, `formatCroreFromRupees`, `formatCompactCount` in `exploreFormat.ts`; the owner accepted every recommendation on 8 Dec (`decisions.md`, "8 Dec 2026 (owner: recommendations accepted for all)"), written into "Decisions already made" below. **Parent:** the plan `Docs/superpowers/plans/2026-12-07-explore-x4-research-depth-plan.md` ("Antigravity packet cards" table and its acceptance line), the owner's 8 Dec decisions (`decisions.md`, sections "8 Dec 2026: Explore owner decisions" and "8 Dec 2026 (owner: recommendations accepted for all)"), program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide"). **No X4 card packet exists yet:** the per-card tables in this file are the specification; Claude writes the packets X4-16, X4-19 and X4-22 from this file after your tests merge, and a packet may not contradict a test. The cards X4-17, X4-18, X4-21 are H4-RT2; X4-20, X4-23, X4-25 are H4-RT3; X4-24 and X4-26 are H4-RT4.
**Work in:** lane `C:\Users\Dell\lanes\unifolio-explore-x4-rt1`, branch `batch/x4-rt1`, **New**, cut from `batch/x4` (which has X4-15, X4-15b and the four formatters). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude. **Later builders:** Antigravity (X4-16 in `C:\Users\Dell\ag-explore-x4-ov`, X4-19 in `...\ag-explore-x4-perf`, X4-22 in `...\ag-explore-x4-exp`), who get your tests and must make them pass without editing them.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, `Docs/orchestration/explore-mockups/token-map.md`, the plan above, the X4-15 handoff `Docs/orchestration/2026-12-08-explore-h4-15-fe-foundation-handoff.md` (what is already built in your base), then your base: `frontend/src/features/explore/` (`types.ts`, the block `// X4 research depth (H4-15)`: `OverviewResult`, `ReportCard`, `ReportUnavailable`, `LevelTag`, `ConsistencyTag`, `RiskometerTag`, `ManagerTag`, `MissingTag`, `Pool`, `Band`, `NumbersWithContext`, `ContextItem`, `WhatChanged` and its line types, `RollingStats`, `RollingReady`, `RollingHistoryShort`, `RollingUnavailable`, `RollingTenYearShort`, `TenYearReady`, `NavRangeReady`, `BenchmarkReady`, `RollingBenchmarkUnavailable`, `ExpenseHistory`, `ExpenseUnavailable`, `PlanHistory`, `CategoryExpense`, `ExpenseChange`, `LongRun`, `LongRunLine`, and the schemas `overviewSchema`, `rollingStatsSchema`, `expenseHistorySchema`), `api.ts` (`getFundOverview`, `getRollingStats`, `getExpenseHistory`), `api.research.test.ts`, `fixtures/researchFixtures.test.ts` (how a golden and a hand-written variant are schema-checked), `fixtures/overview.json`, `rolling_stats.json`, `expenses.json`, `exploreCopy.ts` and its test, `exploreTerms.ts`, `exploreFormat.ts`, `components/MonthPicker.tsx` (`monthLabel`), `fundTabs.ts`, `fundTabs.render.test.tsx` (how `fundTabs` is mocked and the page is mounted), `ExploreFundPage.tsx` and its test, `components/OverviewTab.tsx` (read only: where the overview blocks will be mounted), `components/SectionUnavailable.tsx`, `useExploreSection.ts`), `frontend/src/shell/testing.tsx` (`renderInShell`), `frontend/src/components/info/InfoPopover.tsx`, `frontend/src/lib/format.ts` (`formatPercent`, `formatDate`, `formatCompactRupees`), `frontend/src/features/individual-fund/fundFormat.ts` (`formatNav`), `frontend/src/features/individual-fund/components/SectionState.tsx`. Backend contracts (read-only): `backend/app/services/explore/report_card.py`, `rolling_stats.py`, `expenses.py`. Mockup text: `python3 Docs/orchestration/explore-mockups/packet_ref.py S25 1`, `S11 1`, `S14 1`, `S17 1`, `S15 1` (the "Better than" line), `S8 2` (if Python is missing, read `Docs/orchestration/explore-mockups/<S>/*.html`; this file quotes what you need).

## Your task queue
Write the **red tests, type-only prop files, fixtures and copy additions** for three cards, in this order. You write **no component implementation**. Front end only; you cannot run the front-end checks, so list the exact commands under "For Claude to run:" and finish as DONE.

1. **Copy first.** Append three NEW exported objects at the end of `exploreCopy.ts`, exactly as written under "Copy" below: `exploreOverviewExtrasCopy`, `explorePerformanceCopy`, `exploreExpensesCopy`; and one appended `it` each at the end of `exploreCopy.test.ts` that pins the whole object with `toEqual` (literals live only there).
2. **X4-16 overview extras:** prop files and tests for `ReportCard`, `ContextNumber`, `WhatChangedStrip`, `InSimpleWords`; the fixture `fixtures/overview_report_ready.json`.
3. **X4-19 performance remainder:** prop files and tests for `RollingStatsCard` and `NavRangeChart`.
4. **X4-22 expenses:** prop files and tests for `ExpenseHistory` and `LongRunEffect`.
5. **Mount points and fixtures:** `ExploreFundPage.x4rt1.mount.test.tsx` and `fixtures/x4Rt1Fixtures.test.ts`.

## Files you may create or edit (nothing else)
Under `frontend/src/features/explore/`: `components/ReportCard.props.ts` and `.test.tsx`, `ContextNumber.props.ts` and `.test.tsx`, `WhatChangedStrip.props.ts` and `.test.tsx`, `InSimpleWords.props.ts` and `.test.tsx`, `RollingStatsCard.props.ts` and `.test.tsx`, `NavRangeChart.props.ts` and `.test.tsx`, `ExpenseHistory.props.ts` and `.test.tsx`, `LongRunEffect.props.ts` and `.test.tsx`; `ExploreFundPage.x4rt1.mount.test.tsx`; `fixtures/overview_report_ready.json`, `fixtures/x4Rt1Fixtures.test.ts`; `exploreCopy.ts` and `exploreCopy.test.ts` (**append only**: three new exports at the end, new `it`s at the end; do not touch an existing line). Prop files export the props type exactly as written below and nothing else. Never edit another lane's test, `types.ts`, `api.ts`, `exploreTerms.ts`, `exploreFormat.ts` or a golden.

## Props (one `.props.ts` each; components are named exports of `components/<Name>.tsx`)
- `ReportCardProps = { card: ReportCard | ReportUnavailable; categoryLabel: string }` (import the data type as `import type { ReportCard as ReportCardData }`: the component has the same name).
- `ContextNumberProps = { data: NumbersWithContext | ReportUnavailable }` (one block with the five items; the plan's file name is kept).
- `WhatChangedStripProps = { data: WhatChanged | ReportUnavailable }`.
- `InSimpleWordsProps = { invests: string | null; objective: string | null }` (data-agnostic: the owner decided the source, see "Decisions already made"; the parent passes the category explainer's `invests` sentence and the scheme's `objective`).
- `RollingStatsCardProps = { schemeId: string }` (fetches `getRollingStats` itself and renders `NavRangeChart` and the ten-year block from the same payload).
- `NavRangeChartProps = { range: NavRangeReady | RollingUnavailable }`.
- `ExpenseHistoryProps = { schemeId: string }` (fetches `getExpenseHistory` itself and renders `LongRunEffect`).
- `LongRunEffectProps = { longRun: LongRun | null; reason: "plan_or_ter_unknown" | null; planLabel: string }`.

## Rules for every test (all three cards)
- **One `it` per row of each card's states table below**, named in plain words, plus the listed proofs. Strings by **import from `exploreCopy.ts`** (the new exports and the existing keys named here), filled with a one-line `fill(template, values)` helper declared in each test file that needs it; figures expected through the real formatters (`formatPercent`, `formatDate`, `formatNav`, `formatCompactRupees`, `formatRatio`, `formatPoints`, `monthLabel`), never hand-typed. Months are written with `monthLabel` from `./MonthPicker`, dates with `formatDate` of fixed strings; no test uses today's date.
- **Role queries never use `exact: true`.** An exact accessible name is `getByRole("button", { name: (n: string) => n === X })`; a partial one `name: (n: string) => n.includes(X)`.
- **Test ids exactly as listed** (X4-16 prefix `ex-ov-`, X4-19 `ex-perf-`, X4-22 `ex-exp-`).
- **Each fetching section loads and fails on its own:** a pending promise (`new Promise(() => {})`) shows `ex-<prefix>-loading` (the builder wraps the shared `SectionState` in it) and no figure; `mockRejectedValue(new ApiError(500, "x"))` shows `ex-<prefix>-error` with a button named `Retry` that calls the api again; a sibling `<p data-testid="sibling">` rendered beside the section stays in the document in both states; a new `schemeId` prop calls again; the call is asserted with `mock.calls[0]` and `expect.any(AbortSignal)`.
- **An unavailable payload shows the card's own reason sentence** from its copy inside `ex-<prefix>-unavailable` (never an empty box, never `0`), except where the table says "renders nothing" (then `container` has no element of the card).
- **A null figure is `—`, never `0`.** **Rows and items keep the API's order.**
- **Colour never alone:** every signed or directional figure carries its sign or arrow in its text (`+`, `-`, `▲`, `▼`, `=`, `≠`); for every element with a `data-tone` attribute, its text contains one of those characters. No literal colour in any test.
- **Every chart has a plain-words caption:** each chart is a `<figure>` with the listed test id, holding one element with `role="img"` and the listed accessible name, and a `<figcaption>` whose text equals the listed caption copy.
- **Term tips:** where a row says "term tip `<key>`", an info button whose accessible name includes the visible label sits next to it; `fireEvent.click` on it, then `await screen.findByText(exploreTerms.<key>)`. (The exact trigger name is pinned by the `TermTip` test in H4-RT3; here only "includes the label".)
- **No score or rank in these cards:** each card has one test that its text matches neither `/\brank\b/i` nor `/\bscore\b/i` and that no `[data-testid^="ex-score-"]` element exists (scores and ranks are X4-26's, behind `explore.score_visible` and `explore.rank_visible.fund_page`).
- **Data:** fetching sections spy on the api module (`import * as api from "../api"`; `vi.spyOn(api, "getRollingStats").mockResolvedValue(rolling as RollingStats)`); `ApiError` from `@/lib/apiClient`; `afterEach(() => vi.restoreAllMocks())`. A variant is `structuredClone(golden)` patched in the test and passed through a helper `checked(schema, value)` declared in the file (throws when `schema.check(value, "$")` returns errors), so a bad variant fails loudly. Render with `renderInShell(<Component .../>)`.

## X4-16 overview extras (S25; S11 where S25 is silent)
Test ids: `ex-ov-report` (card root), `ex-ov-report-tag` (one per tag, `data-key` = tag key), `ex-ov-report-word` (inside a tag; absent for a missing tag), `ex-ov-report-line` (inside a tag), `ex-ov-report-small-group`, `ex-ov-report-disclaimer`, `ex-ov-report-how` (button, `aria-expanded`), `ex-ov-report-how-body`, `ex-ov-report-unavailable`; `ex-ov-context` (block root), `ex-ov-context-item` (`data-key`), `ex-ov-context-value`, `ex-ov-context-placement`; `ex-ov-changed` (root), `ex-ov-changed-compare`, `ex-ov-changed-line` (`data-key`, `data-direction`), `ex-ov-changed-unavailable`; `ex-ov-simple` (root).
**Fixture** `fixtures/overview_report_ready.json` (hand-written; schema-checked with `overviewSchema`): the golden `overview.json` with every field kept and these three sections replaced, every other field each type requires filled with a plain value you choose and list in the report: `report_card` ready, `pool: { size: 44, flag: "none", category_key: "flexi_cap", plan: "direct" }`, `bands` the five floors (`top` 90, `above` 65, `middle` 35, `below` 10, `bottom` 0), tags in this order: returns (`LevelTag`, band `above`, word `Above avg`, pct `82.0`, peers 44, basis `ret_3y`), consistency (`ConsistencyTag`, band `top`, word `High`, pct `90.0`, peers 40, wins 31, total 37), risk (`RiskometerTag`, word `Very High`), cost (`LevelTag`, band `middle`, word `Average`, pct `39.0`, basis `ter`), fund_size (`LevelTag`, band `above`, word `Large`, pct `70.0`, basis `aum`), manager (`ManagerTag`, tenure_years `7.6`, manager_count 1); `numbers_with_context` ready with the five items in the backend order (`ret_3y` `18.4000` percent higher placement `{pct: "82.0", peers: 44}`; `sharpe_3y` `1.1200` ratio higher `{pct: "75.0", peers: 44}`; `volatility_3y` `13.2000` percent lower `{pct: "60.0", peers: 44}`; `max_drawdown_3y` `-24.8000` percent higher placement null, `placement_reason: "pool_under_minimum"`; `ter` null percent lower placement null `no_value`); `what_changed` ready, month `2026-10-01`, previous_month `2026-09-01`, lines `new_stocks` up 3, `exited_stocks` down 2, `sector` up `Banking` `2.10`, `sector` down `IT` `-2.40`, `manager` same, `cost` same from `0.63` to `0.63`.

| # | ReportCard state | Input | Expected |
|---|---|---|---|
| R1 | ready | fixture, `categoryLabel="Flexi Cap"` | heading `exploreCopy.fund.reportCard`, sub `reportSub`, six `ex-ov-report-tag` in payload order with labels from `tagLabels`, `ex-ov-report-disclaimer` = `disclaimer` |
| R2 | returns line | fixture | line `returnsLine` with `{pct}` = `formatPercent("82.0", { digits: 0 })`, `{category}` = `"flexi cap"` (the label lower-cased); word `Above avg` (from the payload) |
| R3 | consistency | fixture | `consistencyLine` with 31 and 37; word `High` |
| R4 | risk from the riskometer | fixture | `riskometerLine` with `Very High`; word `Very High` |
| R5 | risk from volatility | variant: risk tag `LevelTag` basis `volatility_3y`, pct `70.0`, word `Above avg` | `riskLevelLine` with `formatPercent("70.0", { digits: 0 })` |
| R6 | cost | fixture | `costLine` with `formatPercent("61.0", { digits: 0 })`: the complement of the payload's level pct `39.0` (the backend sends the level; "cheaper than" is `100 - pct`; write the `"61.0"` constant with a comment saying so) |
| R7 | fund size | fixture | `sizeLine` with `formatPercent("70.0", { digits: 0 })`; word `Large` |
| R8 | manager | fixture | `managerLine` with `7.6`; word `managerValue` with `7.6` |
| R9 | too new | variant: returns tag `{ key: "returns", status: "unavailable", reason: "history_under_3_years" }` | that tag's line is `missing.history_under_3_years`; no `ex-ov-report-word` inside it; no `%` in it |
| R10 | every missing reason | eight variants in one `it` (loop over the reason literals of `MissingTag`) | each line equals `missing[reason]` |
| R11 | small peer group | variant `pool.flag: "small_peer_group"`, size 7 | `ex-ov-report-small-group` = `smallPeerGroup` with 7; absent on the fixture (`flag: "none"`) |
| R12 | how tags are set | fixture | `ex-ov-report-how` button named `howTagsSet`, `aria-expanded="false"`, no body; press: `aria-expanded="true"` and `ex-ov-report-how-body` = `howTagsBody` with 44 |
| R13 | unavailable, not computed (hidden: OD-2) | golden `overview.json`'s `report_card` | renders nothing |
| R14 | unavailable, pool under minimum | `{ status: "unavailable", reason: "pool_under_minimum" }` | heading present, `ex-ov-report-unavailable` = `poolUnderMinimum`, no tag |
| R15 | neutral words | fixture | the card's text matches none of `/\b(best|worst|buy|sell|avoid|recommend\w*|good|bad)\b/i` |
| R16 | no score or rank | fixture | per the common rule |
| R17 | stale, no disclosure, month not held | — | not applicable (the overview carries no stale or month signal for this card; no test) |

| # | ContextNumber state | Input | Expected |
|---|---|---|---|
| C1 | ready | fixture's `numbers_with_context` | heading `contextTitle`; five `ex-ov-context-item` in payload order, labels `contextLabels[key]` |
| C2 | values | fixture | percent items `formatPercent(value, { digits: 1 })` (drawdown keeps its `-`), ratio items `formatRatio(value)` (`1.12`) |
| C3 | placement | fixture | `ret_3y` placement = `contextBetter` with `formatPercent("82.0", { digits: 0 })`; `sharpe_3y` with `75` |
| C4 | placement missing | fixture | `max_drawdown_3y` placement = `contextNoPlacement`; `ter` value `—` and no `ex-ov-context-placement` in it |
| C5 | unavailable (either reason) | `not_computed_yet`, `pool_under_minimum` | renders nothing (the report card states the reason) |

| # | WhatChangedStrip state | Input | Expected |
|---|---|---|---|
| W1 | ready | fixture's `what_changed` | heading `exploreCopy.fund.whatChanged`; `ex-ov-changed-compare` = `compare` with `monthLabel("2026-10-01")` and `monthLabel("2026-09-01")`; six lines in payload order |
| W2 | line texts | fixture | `newStocks` with 3, `exitedStocks` with 2, `sectorUp` with `Banking`, `sectorDown` with `IT`, `managerSame`, `costSame` |
| W3 | singular counts | variant counts 1 | `newStock`, `exitedStock` |
| W4 | manager changed | variant `{ key: "manager", direction: "changed", names_added: ["A Rao"], names_removed: ["B Shah", "C Iyer"] }` | `managerChanged`, then `managerJoined` with `A Rao` and `managerLeft` with `B Shah, C Iyer`; an empty list leaves out its sentence |
| W5 | cost up and down | variants | `costUp` / `costDown` with `formatPercent(from, { digits: 2 })` and `to` |
| W6 | no disclosure (no previous month) | `{ status: "unavailable", reason: "no_previous_month" }` | `ex-ov-changed-unavailable` = `noPreviousMonth` |
| W7 | not computed (hidden: OD-2) | golden | renders nothing |
| W8 | facts lines only | variant `month: null`, `previous_month: null`, lines manager same and cost same | no `ex-ov-changed-compare`; two lines |
| W9 | colour never alone | fixture | every line's text starts with one of `+ − ▲ ▼ = ≠` |

| # | InSimpleWords state | Input | Expected |
|---|---|---|---|
| S1 | both | `invests="Invests in companies of any size."`, `objective="Long-term capital growth."` | heading `exploreCopy.fund.simpleWords`; the invests text; `objectiveLine` with the objective; `sourceLine` |
| S2 | one of them | each alone | only that sentence plus `sourceLine` |
| S3 | none | both null | renders nothing |
| S4 | no advice words | S1 | text matches none of `/\b(should|suitable|recommend\w*|best)\b/i` |

## X4-19 performance remainder (S14: rolling returns, NAV range, 10-year; the calculator is X1-18; the "Growth of ₹10,000" chart and the 1M to Since launch "Returns" table are not this card: asserted absent)
Test ids: `ex-perf-rolling` (root), `ex-perf-window` (group; one button per window with `aria-pressed`), `ex-perf-tile` (`data-key` one of `average`, `best`, `worst`, `share_positive`, `median`, `share_beating_benchmark`, `category_median`), `ex-perf-tile-value`, `ex-perf-period`, `ex-perf-benchmark`, `ex-perf-rolling-unavailable`, `ex-perf-ten-year`, `ex-perf-ten-year-unavailable`, `ex-perf-unavailable` (whole payload unavailable), `ex-perf-loading`, `ex-perf-error`; `ex-perf-nav-range` (the figure), `ex-perf-nav-range-unavailable`.

| # | RollingStatsCard state | Input | Expected |
|---|---|---|---|
| P1 | first call | golden `rolling_stats.json` | `getRollingStats(ID, undefined, AbortSignal)` (no window: the server default is 36) |
| P2 | ready | golden | title `rollingTitle` with `windowLabels[36]`; window buttons in order 12, 36, 60, 84, 120 named `windowLabels[n]`, the payload's `window_months` (36) pressed and the others not |
| P3 | tiles | golden | seven tiles in the order of `data-key` above; labels `tileLabels`; values `formatPercent(v, { digits: 1 })` for average, best, worst, median; `formatPercent(v, { digits: 0 })` for the two shares, each followed by `ofPeriods`; `ex-perf-period` = `period` with `formatDate(first_window_end)`, `formatDate(last_window_end)`, `13` |
| P4 | benchmark named | golden | `ex-perf-benchmark` = `benchmarkLine` with `Nifty 500` |
| P5 | benchmark unavailable | three variants (`no_category_benchmark`, `benchmark_history_short`, `benchmark_stale`, share null) | the share tile value `—`; `ex-perf-benchmark` = `benchmarkReasons[reason]` |
| P6 | category median (Q2) | golden (`category_median: null`, reason `not_available`) | the tile shows `—` and `categoryMedianMissing` |
| P7 | change window | press `windowLabels[60]` | second call `getRollingStats(ID, 60, AbortSignal)`; that button pressed after the answer |
| P8 | too new | variant `rolling: { status: "unavailable", reason: "history_too_short", months_needed: 60, months_held: 40 }` | `ex-perf-rolling-unavailable` = `historyShort` with 60 and 40; no tile; the window buttons stay |
| P9 | stale | variant: whole payload `{ status: "unavailable", reason: "prices_stale" }` | `ex-perf-unavailable` = `unavailable.prices_stale`; no tile, no range |
| P10 | unavailable | `no_prices`, `price_data_invalid`, `no_prices_in_52_weeks` | `unavailable[reason]` each |
| P11 | ten year short (too new) | golden (`history_under_10_years`, first price `2022-12-31`) | `ex-perf-ten-year-unavailable` = `tenYearShort` with `formatDate("2022-12-31")` |
| P12 | ten year ready | variant `ten_year` ready, fund `15.6000`, benchmark `13.4000`, difference `2.2000` | `tenYearTitle`; labels `thisFund`, `benchmark`, `difference`; values `formatPercent(.., { digits: 1 })` and `formatPoints("2.2000", { digits: 1 })` (`+2.2`); `tenYearPeriod` with both dates |
| P13 | ten year benchmark missing | variant ready with benchmark and difference null, `benchmark_reason: "no_category_benchmark"` | both `—`; `benchmarkReasons.no_category_benchmark` |
| P14 | not built | golden | no text `Growth of ₹10,000`, `Since launch`, `Category avg`; no `ex-perf-returns` |
| P15 | loading, failure, sibling, no score or rank | | per the common rules |
| P16 | no disclosure, month not held | — | not applicable (no test) |

| # | NavRangeChart state | Input | Expected |
|---|---|---|---|
| N1 | ready | golden `nav_range` | figure `ex-perf-nav-range`; title `rangeTitle`; `rangeText` with `formatNav(low_52_week)` and `formatNav(high_52_week)`; `todayLine` with `formatNav(nav)` and `formatPercent("4.58", { digits: 1 })`; note `navNote`; `role="img"` named `rangeChartName`; figcaption `rangeCaption`; term tip `nav` on `rangeTitle` |
| N2 | dates | golden | `rangeDates` with `formatDate(low_date)` and `formatDate(high_date)` |
| N3 | at the high | variant `pct_below_high: "0.00"` | `todayAtHigh` with `formatNav(nav)`; no `below high` text |
| N4 | unavailable | `{ status: "unavailable", reason: "no_prices_in_52_weeks" }` | `ex-perf-nav-range-unavailable` = `unavailable.no_prices_in_52_weeks`; no figure |

## X4-22 expenses (S17)
Test ids: `ex-exp-card` (root), `ex-exp-tile` (`data-key` `direct`, `regular`, `category`, `change`), `ex-exp-tile-value`, `ex-exp-tile-note`, `ex-exp-history` (figure), `ex-exp-history-series` (`data-plan`, `data-points`), `ex-exp-history-from`, `ex-exp-unavailable`, `ex-exp-loading`, `ex-exp-error`; `ex-exp-long-run` (figure), `ex-exp-long-run-line` (`data-key`), `ex-exp-long-run-unavailable`.

| # | ExpenseHistory state | Input | Expected |
|---|---|---|---|
| E1 | call | golden `expenses.json` | `getExpenseHistory(ID, AbortSignal)` |
| E2 | ready tiles | golden | four tiles in the order above: labels `tileDirect`, `tileRegular`, `tileCategory` with `exploreCopy.variant.direct`, `tileChange`; values `formatPercent("0.63", { digits: 2 })`, `"1.54"`, `formatPercent("0.6650", { digits: 2 })` |
| E3 | too new (12-month change) | golden (`history_under_12_months`) | change value `—`, note `changeShort` |
| E4 | change shown | variant `change_12m: { value: "-0.09", reason: null }`, and `"0.05"` | `changeDown` with `formatPercent("0.09", { digits: 2 })` (sign moved into the arrow); `changeUp` with `0.05`; `0.00` gives `changeSame` |
| E5 | history chart | golden | figure `ex-exp-history`: `historyTitle`, `historySub`, `role="img"` named `historyChartName`, figcaption `historyCaption`, one `ex-exp-history-series` per plan (`data-plan` `direct`, `regular`) each with `data-points="4"`, a legend naming `exploreCopy.variant.direct` and `.regular`; term tip `expense_ratio` on `historyTitle` |
| E6 | history start label | golden | `ex-exp-history-from` = `historyFrom` with `monthLabel("2026-08-01")` |
| E7 | one plan only | variant `regular: null` | Regular tile value `—`; one series; legend has Direct only |
| E8 | category reasons | variants `median: null` with `metrics_not_ready` and `pool_under_minimum` | category value `—`, note `categoryReasons[reason]` |
| E9 | category plan unknown | variant `category.plan: null` | label `tileCategoryNoPlan` |
| E10 | unavailable | `{ status: "unavailable", reason: "no_ter_history" }` | `ex-exp-unavailable` = `unavailable`; no tile, no chart |
| E11 | loading, failure, sibling, no score or rank | | per the common rules |
| E12 | stale, no disclosure, month not held | — | not applicable (no test) |

| # | LongRunEffect state | Input | Expected |
|---|---|---|---|
| L1 | ready | golden `long_run`, `planLabel="Direct"` | figure `ex-exp-long-run`: `longRunTitle` with 15, `longRunSub` with `formatCompactRupees("1000000")` and `formatPercent("12", { digits: 0 })`, `endsAt`; three `ex-exp-long-run-line` in payload order, labels `lineThisFund` with Direct, `lineCategory` with Direct, `lineOtherPlan` with `exploreCopy.variant.regular`, values `formatCompactRupees(end_value)`; `role="img"` named `longRunChartName`; figcaption `longRunCaption`; note `illustration` |
| L2 | unknown plan or cost | `longRun: null`, `reason: "plan_or_ter_unknown"` | `ex-exp-long-run-unavailable` = `longRunUnknown` |
| L3 | nothing | `longRun: null`, `reason: null` | renders nothing |
| L4 | no forecast promise | L1 | text matches none of `/\b(will|guarantee\w*|expected)\b/i` |

## Mount points (`ExploreFundPage.x4rt1.mount.test.tsx`)
Copy the mock and mount of `fundTabs.render.test.tsx`, with **every tab `ready: true`** (the owner set Portfolio, Performance, Risk not ready until X4 integrates; Claude flips them at integration, so these tests never depend on `fundTabs.ts`). Stub `fetch` by path: `/overview` returns `overview_report_ready.json` (with the summary's `scheme_id`), `/rolling-stats` `rolling_stats.json`, `/expense-history` `expenses.json`, the rest as that file does. Proofs: (M1) inside `#ex-fund-panel-overview` the elements `ex-ov-report`, `ex-ov-context`, `ex-ov-changed` appear; (M2) with the golden `overview.json` instead none of them exists and the panel still shows `exploreCopy.fund.glance` (the Overview is unchanged while the sections are not computed); (M3) press the tab named `exploreCopy.tabs.performance`: `#ex-fund-panel-performance` contains `ex-perf-rolling` and `ex-perf-nav-range`; (M4) press `exploreCopy.tabs.expenses`: `#ex-fund-panel-expenses` contains `ex-exp-card` and `ex-exp-long-run`. Also in M1, `ex-ov-context` comes after `ex-ov-report` in document order and before any other section (one row under the report card, owner 8 Dec). `InSimpleWords` has no mount test here: its two sources (category explainer and `scheme_details`) are wired by the X4-16 packet, which adds that mount test.

## Fixture test (`fixtures/x4Rt1Fixtures.test.ts`)
`overview_report_ready.json` passes `overviewSchema`; each of its three sections is `status: "ready"`; its `report_card.tags` has one tag of each of the five kinds `LevelTag`, `ConsistencyTag`, `RiskometerTag`, `ManagerTag` (the `MissingTag` lives in the R9 variant).

## Copy (append exactly; every NEW string is owner-approved, 8 Dec)
```ts
// X4-16 overview extras. Mockup S25 except where marked NEW.
// NEW keys drafted by Claude 8 Dec, owner-approved 8 Dec: riskLevelLine, sizeLine, howTagsBody, smallPeerGroup, poolUnderMinimum, missing.*, contextTitle, contextNoPlacement, contextLabels.ret_3y wording, newStock, exitedStock, managerChanged, managerJoined, managerLeft, costUp, costDown, noPreviousMonth, objectiveLine, sourceLine (S11 wording).
export const exploreOverviewExtrasCopy = {
  reportSub: "vs similar funds",
  tagLabels: { returns: "Returns", consistency: "Consistency", risk: "Risk", cost: "Cost", fund_size: "Fund size", manager: "Manager" },
  returnsLine: "Better than {pct} of {category} funds (3Y)",
  consistencyLine: "Beat its benchmark in {wins} of {total} rolling 3Y periods",
  riskometerLine: "{word} on the SEBI riskometer",
  riskLevelLine: "Moves up and down more than {pct} of similar funds",
  costLine: "Cheaper than {pct} of similar funds",
  sizeLine: "Larger than {pct} of similar funds",
  managerLine: "Managing this fund for {years} years",
  managerValue: "{years} yrs",
  disclaimer: "Neutral descriptions from comparison with similar funds, not advice.",
  howTagsSet: "How tags are set",
  howTagsBody: "Each tag compares this fund with {peers} funds in the same category and plan. The words say where the fund sits, not whether that is good or bad.",
  smallPeerGroup: "Compared with a small group of {peers} funds.",
  poolUnderMinimum: "Too few similar funds to compare yet.",
  missing: {
    history_under_3_years: "Under 3 years of returns.",
    history_under_48_months: "Needs 4 years of prices.",
    no_category_benchmark: "No benchmark for this category.",
    no_risk_data: "No risk data yet.",
    no_cost_data: "Expense ratio not available.",
    no_size_data: "Fund size not available.",
    no_manager_rows: "Manager details not available yet.",
    pool_under_minimum: "Too few similar funds to compare.",
  },
  contextTitle: "Key numbers against similar funds",
  contextLabels: { ret_3y: "3Y return", sharpe_3y: "Sharpe ratio", volatility_3y: "Standard deviation", max_drawdown_3y: "Max drawdown", ter: "Expense ratio" },
  contextBetter: "Better than {pct} of similar funds",
  contextNoPlacement: "Too few similar funds to compare.",
  compare: "{month} vs {previous}",
  newStocks: "+ {n} new stocks",
  newStock: "+ 1 new stock",
  exitedStocks: "− {n} stocks exited",
  exitedStock: "− 1 stock exited",
  sectorUp: "▲ {sector} exposure up",
  sectorDown: "▼ {sector} exposure down",
  managerSame: "= Same fund manager",
  managerChanged: "≠ Fund manager changed",
  managerJoined: "{names} joined.",
  managerLeft: "{names} left.",
  costSame: "= Expense ratio unchanged",
  costUp: "▲ Expense ratio up from {from} to {to}",
  costDown: "▼ Expense ratio down from {from} to {to}",
  noPreviousMonth: "Nothing to compare yet: we hold only one month of this fund's holdings.",
  objectiveLine: "The scheme's own documents say it aims for: {objective}",
  sourceLine: "Source: scheme documents. Not a suggestion of who should invest.",
} as const;

// X4-19 performance remainder. Mockup S14 except where marked NEW.
// NEW keys drafted by Claude 8 Dec, owner-approved 8 Dec: rollingTitle pattern, period, benchmarkLine, benchmarkReasons, categoryMedianMissing, historyShort, unavailable, tenYear*, rangeDates, todayAtHigh, rangeChartName, rangeCaption.
export const explorePerformanceCopy = {
  rollingTitle: "Rolling {window} returns",
  windowLabels: { 12: "1Y", 36: "3Y", 60: "5Y", 84: "7Y", 120: "10Y" },
  tileLabels: { average: "Average", best: "Best", worst: "Worst", share_positive: "Positive", median: "Median", share_beating_benchmark: "Beat benchmark", category_median: "Category median" },
  ofPeriods: "of periods",
  period: "{first} to {last}, {n} periods",
  benchmarkLine: "Benchmark: {label}",
  benchmarkReasons: {
    no_category_benchmark: "No benchmark for this category.",
    benchmark_history_short: "The benchmark's history is too short.",
    benchmark_stale: "The benchmark's prices are out of date.",
  },
  categoryMedianMissing: "Not available yet.",
  historyShort: "Needs {needed} months of prices; this fund has {held}.",
  unavailable: {
    no_prices: "No price history for this fund yet.",
    prices_stale: "Prices are out of date. These figures return after the next update.",
    price_data_invalid: "This fund's price history could not be read.",
    no_prices_in_52_weeks: "No prices in the last 52 weeks.",
  },
  tenYearTitle: "10 year return",
  thisFund: "This fund",
  benchmark: "Benchmark",
  difference: "Difference",
  tenYearPeriod: "{start} to {end}, a year on average",
  tenYearShort: "Needs 10 years of prices. Prices start {date}.",
  rangeTitle: "52-week range",
  rangeText: "{low} – {high}",
  todayLine: "· today {nav} ({pct} below high)",
  todayAtHigh: "· today {nav}, at its 52-week high",
  rangeDates: "Low on {low}, high on {high}.",
  navNote: "NAV alone does not show whether a fund is cheap or expensive.",
  rangeChartName: "Where today's NAV sits in its 52-week range",
  rangeCaption: "The bar runs from the lowest to the highest NAV of the last 52 weeks; the mark is today's NAV.",
} as const;

// X4-22 expenses. Mockup S17 except where marked NEW.
// NEW keys drafted by Claude 8 Dec, owner-approved 8 Dec: tileCategory ("median", not "avg": the payload is a median), tileCategoryNoPlan, changeShort, changeSame, categoryReasons, historyFrom, historyChartName, historyCaption, unavailable, lineCategory, longRunUnknown, longRunChartName, longRunCaption.
export const exploreExpensesCopy = {
  tileDirect: "Direct plan",
  tileRegular: "Regular plan",
  tileCategory: "Category median ({plan})",
  tileCategoryNoPlan: "Category median",
  tileChange: "Change in 12 months",
  changeUp: "▲ {pct}",
  changeDown: "▼ {pct}",
  changeSame: "= no change",
  changeShort: "Needs 12 months of history.",
  categoryReasons: {
    metrics_not_ready: "Not worked out yet.",
    pool_under_minimum: "Too few similar funds to compare.",
  },
  historyTitle: "Expense ratio history",
  historySub: "monthly, from AMFI",
  historyFrom: "History from {month}",
  historyChartName: "Expense ratio each month, Direct and Regular plans",
  historyCaption: "Each line is one plan's yearly fee, month by month, as AMFI publishes it.",
  unavailable: "No expense ratio history for this fund yet.",
  longRunTitle: "Cost over {years} years",
  longRunSub: "{principal} at an assumed {rate} gross return",
  endsAt: "Ends at",
  lineThisFund: "This fund ({plan})",
  lineCategory: "Category median ({plan})",
  lineOtherPlan: "{plan} plan",
  illustration: "An illustration with an assumed return, not a forecast.",
  longRunUnknown: "We cannot show this without the plan and its expense ratio.",
  longRunChartName: "What the same money could grow to under each expense ratio",
  longRunCaption: "Same money, same assumed return; only the yearly fee differs, so the gap is the cost.",
} as const;
```
In the report, list mockup and NEW strings separately (the TODO lines list the NEW keys).

## Decisions already made (so you do not stop to ask)
- **Copy lives in new exports** (a new top-level key of `exploreCopy` would break its first test). Placeholders are braces filled by the components; existing keys (`exploreCopy.fund.reportCard`, `.whatChanged`, `.simpleWords`, `.glance`, `.variant.direct`, `.variant.regular`, `.tabs.*`) are imported, never copied.
- **OD-2 (report card and "what changed" hidden until X4-8):** X4-8's backend is merged, so the switch is the payload: `not_computed_yet` renders nothing (R13, W7, C5, M2).
- **Mockup versus payload:** the mockup wins on words, the payload on what exists. Deviations taken here (Claude copies them into the packets): S25's "Among the largest in its category" becomes the percentile `sizeLine` (one wording for every band); S17's "Category avg" is "Category median" (the payload is a median); S14's whole-number tenure "7 yrs" shows the payload's one decimal (`7.6 yrs`); formatter digits win over mockup digits (`₹10.00 L` where S17 shows `₹10 L`); the S14 sub-line "7 and 10 year views need more history" is replaced by the per-window reason P8 (the card cannot know in advance which windows are short).
- **Charts are tested by contract, not pixels:** role, name, caption, series count, legend; never a coordinate.
- **Formatters:** import `formatRatio`, `formatPoints` from `../exploreFormat` (they are on `batch/x4`); any name that differs from this file goes under drift.
- Tokens only; no literal colour. No test may use today's date.
- **Q1 decided (owner 8 Dec), "In simple words":** the category explainer's approved `invests` sentence (X2) plus the scheme's own `objective` from `scheme_details`, with S11's source line. `InSimpleWords` stays props-only here (S1 to S4).
- **Q2 decided (owner 8 Dec), S14's "Category median" tile:** shown with `—` and "Not available yet." (`categoryMedianMissing`, P6); never hidden.
- **Q3 decided (owner 8 Dec), "numbers with context":** one row under the report card, titled "Key numbers against similar funds" (`contextTitle`; M1 checks the order).
- **Q4 decided (owner 8 Dec):** every NEW string in this file is approved as written, including the tag lines that replace S25's band-specific phrases.

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED; "For Claude to run:" with the commands below and the expected failure ("every component and mount test fails because the component files do not exist; the copy tests and the fixture test pass"); "Decisions" (including the values you chose for the fixture's other fields); strings added (mockup text and NEW listed separately); drift found, including every name that differed from this file). `git status: unavailable in sandbox, Claude runs it` if so. Before reporting run `git diff | grep -n "Ã¢\|â‚¬\|â€"` (or a file search of your changed files) and make it print nothing. A missing document or a wrong path is yours to work around and report, not a reason to stop.

For Claude to run (after the work):
- `export MSYS_NO_PATHCONV=1; wsl.exe -d Ubuntu -- bash "/mnt/c/Users/Dell/Desktop/MVP v1/wt/docs/Docs/orchestration/wave-fe-check.sh" ex-x4-rt1 test src/features/explore/exploreCopy.test.ts src/features/explore/fixtures/x4Rt1Fixtures.test.ts` (expected green), then the same with `src/features/explore/ExploreFundPage.x4rt1.mount.test.tsx src/features/explore/components/ReportCard.test.tsx src/features/explore/components/ContextNumber.test.tsx src/features/explore/components/WhatChangedStrip.test.tsx src/features/explore/components/InSimpleWords.test.tsx src/features/explore/components/RollingStatsCard.test.tsx src/features/explore/components/NavRangeChart.test.tsx src/features/explore/components/ExpenseHistory.test.tsx src/features/explore/components/LongRunEffect.test.tsx` (expected: red only for the missing components), then `ex-x4-rt1 types` (expected: only missing-module errors).
- `git -C C:/Users/Dell/lanes/unifolio-explore-x4-rt1 status --short` shows only the files listed above.

**Before dispatch (Claude):** (a) cut the lane: `git -C C:/Users/Dell/lanes/unifolio-explore-x4 worktree add C:/Users/Dell/lanes/unifolio-explore-x4-rt1 -b batch/x4-rt1 batch/x4`; (b) the lanes `ex-x4-rt1` to `ex-x4-rt4` are in `Docs/orchestration/wave-fe-check.sh` (added 8 Dec); the four formatters are on `batch/x4` (done); the lane board lists H4-RT1 to RT4 by data affinity (RT1 16, 19, 22; RT2 17, 18, 21; RT3 20, 23, 25; RT4 24, 26) (done 8 Dec); (c) all four RT lanes append to `exploreCopy.ts` and `exploreCopy.test.ts`: at merge keep every side (the known hot spot); several Antigravity cards will each edit `ExploreFundPage.tsx` to mount their sections: merge them one at a time; (d) propagate this file (commit in wt/docs, copy to the candidate, merge candidate into `batch/x4`), before cutting the lane.
