# Antigravity packet X4-19: Performance remainder: rolling returns, 10 year return, 52-week NAV range (S14; the calculator is X1-18)

**READY** (8 Dec 2026). The red tests are merged on `batch/x4` (H4-RT1: `RollingStatsCard.test.tsx`, `NavRangeChart.test.tsx`, mount case M3 of `ExploreFundPage.x4rt1.mount.test.tsx`), the copy object `explorePerformanceCopy` exists, and the owner approved every NEW string on 8 Dec. **Two regions are composed (OD-5):** S14 draws the 10-year return only as a column of its Returns table and the 52-week range only inside its chart card, so the ten-year block and the range card are built from the S14 tile, table-row and range-bar styles, as the red tests define. The Performance tab stays hidden (`ready: false` in `fundTabs.ts`) until Claude flips it at integration; **this card mounts its block in the Performance panel and does not touch `fundTabs.ts`.** Read the Open points at the end of section 6 before you start.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x4-perf`. Branch: `ag/x4-perf`. New folder and project. Cut from `batch/x4` once H4-RT1 (merged) and the X4-20 card (it ships `components/TermTip.tsx`, which this card imports) are merged there; if `components/TermTip.tsx` is missing from your branch when you start, stop and report, do not write it.

## 1. Status and parent
Plan card X4-19 (`Docs/superpowers/plans/2026-12-07-explore-x4-research-depth-plan.md`), test id prefix `ex-perf-`. Red-test handoff `Docs/orchestration/2026-12-08-explore-h4-rt1-overview-performance-expenses-tests-handoff.md`. Backend merged on `batch/x4`: X4-6 `GET /explore/funds/{id}/rolling-stats?window=` (service `backend/app/services/explore/rolling_stats.py`, golden `rolling_stats.json`). Foundation (read-only): api `getRollingStats(schemeId, window?, signal?)`, types `RollingStats`, `RollingReady`, `RollingHistoryShort`, `RollingUnavailable`, `RollingTenYearShort`, `TenYearReady`, `NavRangeReady`, `BenchmarkReady`, `RollingBenchmarkUnavailable`, `RollingWindow`, schema `rollingStatsSchema`, fixture `fixtures/rolling_stats.json`, `exploreTerms` (`nav`), formatters `formatPoints` (`exploreFormat.ts`), `formatNav` (`features/individual-fund/fundFormat`), `formatPercent`, `formatDate` (`@/lib/format`). **The Performance panel also receives the Scenarios block (X3-11) as its first card once that card is merged; this card's block goes after it.** The "Growth of ₹10,000" chart, the 1M to Since launch Returns table and the calculator are other cards and are asserted **absent** by a test.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S14 | 1 | `Docs/orchestration/explore-mockups/S14/01-performance-tab-returns-rolling-returns-nav-.html` | `Docs/orchestration/explore-mockups/S14/01-performance-tab-returns-rolling-returns-nav-.png` | `Docs/orchestration/explore-mockups/S14/01-performance-tab-returns-rolling-returns-nav-.tree.json` |
| S8 | 6 | `Docs/orchestration/explore-mockups/S8/06-f-fund-too-new.html` | `Docs/orchestration/explore-mockups/S8/06-f-fund-too-new.png` | `Docs/orchestration/explore-mockups/S8/06-f-fund-too-new.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: the Performance panel (`#ex-fund-panel-performance`) of `/explore/funds/:schemeId` (no route of its own; mounted in `ExploreFundPage.tsx`). Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY what the table lists. S14 state 1 is the reference (its third card, "Rolling 3 year returns", and the 52-week range line under its chart); S8 state 6 is a reference for the wording style of a "too new" sentence only (no chip is built).

| Block | Component | Taken from | How |
|---|---|---|---|
| Rolling returns | `RollingStatsCard` (root `ex-perf-rolling`) | S14, third card: `div.m-card` > `div.m-ch` (`h3` "Rolling 3 year returns", `span.m-sub`) > two rows of `div.m-tiles4` > `div.m-tile` (small label, bold value, optional small sub-line) | a card: heading with the selected window, the window control, the dated period line, **seven tiles** (Average, Best, Worst, Positive / Median, Beat benchmark, Category median), the benchmark line |
| Window control | inside `RollingStatsCard` | S14: the "Windows 1Y 3Y 5Y 7Y 10Y" tile, and the segmented control `span.m-seg` of the chart card (1M 3M 6M 1Y ...) | the tile cannot be pressable text, so the five windows are a segmented control of five buttons in the card's header row (named difference, Open point 2) |
| 10 year return | inside `RollingStatsCard` (its own card, root `ex-perf-ten-year`) | **composed.** S14 Returns table: the 10Y column of rows "This fund", "Benchmark", "Difference" | a card titled `tenYearTitle`, three small tiles (This fund, Benchmark, Difference) and a dated caption |
| 52-week range | `NavRangeChart` (the `figure` `ex-perf-nav-range`) | S14, first card: `div` "52-week range **₹71.40 – ₹88.90** · today ₹84.21 (5.3% below high)", `div.m-rng` (grey track, green fill `i`, circular marker `u` at the NAV's place) and `p.m-note` "NAV alone does not show whether a fund is cheap or expensive." | its own card: title with an "i" tip, the range text, the today line, the bar with the marker, the two dates, the caption, the note |

**Order inside the panel (S14's own order, without its first and second cards):** the 52-week range card, then the 10 year return card, then the rolling returns card. All three come from **one payload and one fetch** made by `RollingStatsCard`, which renders `NavRangeChart` and the ten-year card itself (the mount test finds `ex-perf-rolling` and `ex-perf-nav-range` in the panel from one mount line).

**Not built, asserted absent by a test:** "Growth of ₹10,000", the NAV chart and its 1M to Max control, the Returns table ("Since launch", "Category avg", "Difference" row of the table), the S14 sub-line "7 and 10 year views need more history" (replaced by the per-window reason), the Simple/Detailed switch.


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

### S8 state 6

```text
Strings:
Olive Flexi Cap Fund
Under 3 years
Too new to show a 3 or 5 year return. Showing 1 year.
Funds under one year show no return figure.

Elements:
div.m-wrap |
div.m-app.h300 |
div.m-card |
div.m-ch |
h3 |
span.m-warn |
p | font-size:10.5px
p.m-note | margin-top:6px

Notes:
```

## 4. Every string, verbatim

All strings by key in `exploreCopy.ts` (read-only for you; **never type a string literal into a component**). Numbers, names and dates in the mockups are illustrative. A placeholder is a brace name filled with `.replace("{x}", value)`. The keys exist (H4-RT1 merged them, each pinned by an exact-match test).

**`explorePerformanceCopy` (import as `copy`):**
- Rolling card: `rollingTitle` ("Rolling {window} returns", `{window}` = `windowLabels[n]`); `windowLabels` (keys 12, 36, 60, 84, 120 = 1Y, 3Y, 5Y, 7Y, 10Y); `tileLabels` (keys `average`, `best`, `worst`, `share_positive`, `median`, `share_beating_benchmark`, `category_median`); `ofPeriods`; `period` (`{first}`, `{last}`, `{n}`); `benchmarkLine` (`{label}`); `benchmarkReasons` (keys `no_category_benchmark`, `benchmark_history_short`, `benchmark_stale`); `categoryMedianMissing`; `historyShort` (`{needed}`, `{held}`); `unavailable` (keys `no_prices`, `prices_stale`, `price_data_invalid`, `no_prices_in_52_weeks`).
- Ten year: `tenYearTitle`; `thisFund`; `benchmark`; `difference`; `tenYearPeriod` (`{start}`, `{end}`); `tenYearShort` (`{date}`).
- Range: `rangeTitle`; `rangeText` (`{low}`, `{high}`); `todayLine` (`{nav}`, `{pct}`); `todayAtHigh` (`{nav}`); `rangeDates` (`{low}`, `{high}`); `navNote`; `rangeChartName`; `rangeCaption`.

**Existing keys elsewhere:** `exploreCopy.tabs.performance` ("Performance"), used as the `label` of the shared `SectionState` ("Loading Performance", "Couldn't load Performance."); `exploreTerms.nav` (the tip text; you never type it, `TermTip` shows it).

**Mockup text versus the live copy (the copy wins; the tests pin it):** S14's heading "Rolling 3 year returns" is `rollingTitle` ("Rolling 3Y returns"); S14's "Windows" tile is the window control; S14's "Beat benchmark / of periods" is the tile label plus `ofPeriods`; S14's "Positive 100%" keeps its label with the payload's share; the whole-number mockup digits give way to the formatter digits named in section 5.

**NEW keys requested:** none.


## 5. DOM, test ids, buttons, roles

Files (under `frontend/src/features/explore/`): new `components/RollingStatsCard.tsx` (named export `RollingStatsCard`, props exactly `RollingStatsCardProps = { schemeId: string }` from the read-only `RollingStatsCard.props.ts`) and `components/NavRangeChart.tsx` (named export `NavRangeChart`, props exactly `NavRangeChartProps = { range: NavRangeReady | RollingUnavailable }`). Edit `ExploreFundPage.tsx` for the mount only (end of this section). Both are fine to build with the inline-style pattern of `components/FundFactsBand.tsx` and `CalcResultChart.tsx` (read them; no chart library: the existing charts are hand-built SVG or CSS).

### RollingStatsCard
**Fetching.** It calls `getRollingStats(schemeId, window, signal)` from `../api` **directly** (import the named function; the tests spy on the module), with its own `AbortController` per call, in a `useEffect` of the same shape as `useFundSection` (`features/individual-fund/useFundSection.ts`: read it, do not edit it). The first call is `(schemeId, undefined, signal)` (no window: the server default is 36). Pressing a window button calls `(schemeId, n, signal)`. A new `schemeId` aborts the old call, forgets the chosen window and calls `(newId, undefined, signal)`. **Unlike `useFundSection`, keep the previous answer on screen while only the window changes** (dim it and set `aria-busy="true"` on `ex-perf-rolling`), so the five buttons never unmount under a keyboard user's focus; the very first load shows the skeleton. The pressed button is the chosen window if there is one, else the payload's `rolling.window_months`, else 3Y.
- Loading (first load or new scheme): `<div data-testid="ex-perf-loading">` wrapping `<SectionState status="loading" label={exploreCopy.tabs.performance}>` (from `@/features/individual-fund/components/SectionState`). No figure, no tile.
- Failure: `<div data-testid="ex-perf-error">` wrapping `<SectionState status="error" label=... onRetry={...}>`; its "Retry" button refetches the same arguments. The rest of the Performance panel is unaffected.
- Whole payload `status: "unavailable"` (reasons `no_prices`, `prices_stale`, `price_data_invalid`, `no_prices_in_52_weeks`): one card with `<p data-testid="ex-perf-unavailable">` holding exactly `copy.unavailable[reason]`; no tile, no window control, no range, no ten-year card (they all come from this payload).

**Ready payload: three cards in this order inside one wrapper (`display: grid`, gap `--space-4`, no test id on the wrapper):**
1. `NavRangeChart range={data.nav_range}` (below).
2. The ten-year card (below).
3. The rolling card, `<section data-testid="ex-perf-rolling" aria-labelledby={headingId}>`:
   - header row: `<h2 id={headingId}>` whose text is exactly `copy.rollingTitle` with `{window}` = `copy.windowLabels[selected window]`; on the right `<span data-testid="ex-perf-period">` with exactly `copy.period` filled with `formatDate(first_window_end)`, `formatDate(last_window_end)` and `windows_counted` (only when `rolling.status === "ready"`).
   - window control: `<div data-testid="ex-perf-window" role="group" aria-labelledby={headingId}>` with five `<button type="button" aria-pressed>` **in the order 12, 36, 60, 84, 120**, each containing only `copy.windowLabels[n]` (the tests read the button text and the accessible name, so no icon, no extra text). Always shown in the rolling card, also when the window has too little history.
   - `rolling.status === "ready"`: seven `<div data-testid="ex-perf-tile" data-key>` **in this order**: `average`, `best`, `worst`, `share_positive`, `median`, `share_beating_benchmark`, `category_median`; each has its label (own element, `copy.tileLabels[key]`) and `<b data-testid="ex-perf-tile-value">`. Values: `average`, `best`, `worst`, `median` are `formatPercent(v, { digits: 1 })`; `share_positive` and `share_beating_benchmark` are `formatPercent(v, { digits: 0 })` and, when there is a value, a sub-line `copy.ofPeriods`; a null share (benchmark unavailable) shows `—` and no sub-line; `category_median` is always `—` (the payload sends null) with a sub-line `copy.categoryMedianMissing`. **Never a `0` for a missing figure.**
   - benchmark line, always present in the ready state: `<p data-testid="ex-perf-benchmark">` with exactly `copy.benchmarkLine` filled with `benchmark.label` when `benchmark.status === "ready"`, else exactly `copy.benchmarkReasons[benchmark.reason]`.
   - `rolling.status === "unavailable"` with `reason: "history_too_short"`: no tiles; `<p data-testid="ex-perf-rolling-unavailable">` with exactly `copy.historyShort` filled with `months_needed` and `months_held`; the window control stays. Any other unavailable `rolling.reason` uses `<p data-testid="ex-perf-rolling-unavailable">` with exactly `copy.unavailable[reason]`.
   - colour: none on any figure (S14 colours none). No `data-tone`.

**The ten-year card** (its own card, same frame):
- `ten_year.status === "ready"`: `<section data-testid="ex-perf-ten-year">` with `h2` = `copy.tenYearTitle`; three small tiles in this order, each its own label element and value element: `copy.thisFund` with `formatPercent(fund_pct, { digits: 1 })`; `copy.benchmark` with `formatPercent(benchmark_pct, { digits: 1 })`; `copy.difference` with `formatPoints(difference_pts, { digits: 1 })` (from `../exploreFormat`; it carries its own `+` or `-`); a caption with exactly `copy.tenYearPeriod` filled with `formatDate(start_date)` and `formatDate(end_date)`. A null `benchmark_pct` and a null `difference_pts` each show `—` (**exactly two dashes in the card, so put no other dash in it**) and, when `benchmark_reason` is set, one sentence `copy.benchmarkReasons[benchmark_reason]`.
- `ten_year.reason === "history_under_10_years"`: no section root; only `<p data-testid="ex-perf-ten-year-unavailable">` (inside a card frame) with exactly `copy.tenYearShort` filled with `formatDate(first_price_date)`.
- any other unavailable `ten_year.reason` (`no_prices` and the rest): the same `ex-perf-ten-year-unavailable` element with exactly `copy.unavailable[reason]`.

### NavRangeChart (the `figure` `data-testid="ex-perf-nav-range"`)
- `range.status === "unavailable"`: **no `figure` at all**; `<p data-testid="ex-perf-nav-range-unavailable">` (inside a card frame) with exactly `copy.unavailable[reason]`.
- Ready: a `<figure>` (the card; `margin: 0` plus the card frame) containing, in this order:
  - the title: an `h2` holding the visible text `copy.rangeTitle` (once) followed by `<TermTip term="nav" label={copy.rangeTitle} />` from `./TermTip` (X4-20; props `{ term: TermKey; label: string }`). **Amended 8 Dec after X4-20 was built: `TermTip` prints ONLY the "i" button, never a label, so the `h2` must print the title itself.** The test finds `copy.rangeTitle` by text and expects one element, so the text appears once.
  - `<span>` with exactly `copy.rangeText` filled with `formatNav(low_52_week)` and `formatNav(high_52_week)` (bold); and a separate `<span>` with exactly `copy.todayLine` filled with `formatNav(nav)` and `formatPercent(pct_below_high, { digits: 1 })`. **When `pct_below_high` is zero** (`"0"`, `"0.00"`): that span is instead exactly `copy.todayAtHigh` filled with `formatNav(nav)`, and nothing on the card says "below high". Each of these strings is **one text node in its own element** (build the whole string first, then render it).
  - the bar: `<div role="img" aria-label={copy.rangeChartName}>` (the **only** `role="img"` in the figure) drawing a grey track (`--ui-divider`), a filled part (`--pos`) and a circular marker (`--ui-elevated` fill, 2px `--pos` border) at `left = clamp((nav - low) / (high - low), 0, 1) * 100%` (display arithmetic only; if high equals low, put the marker at 100%).
  - `<span>` with exactly `copy.rangeDates` filled with `formatDate(low_date)` and `formatDate(high_date)`.
  - `<figcaption>` with exactly `copy.rangeCaption`.
  - `<p>` with exactly `copy.navNote` (S14's `p.m-note`).

### Mount (this card edits `ExploreFundPage.tsx`, nothing else outside the two new files)
In the panel loop, add one import (`RollingStatsCard`) and one branch: `{tab.key === "performance" && <RollingStatsCard schemeId={schemeId} />}` next to the existing `overview` branch. If the Scenarios block (`ScenarioTable`, X3-11) is already there as the panel's first child, keep it first and put `RollingStatsCard` after it. Nothing else changes: not `READY_TABS`, the tab bar, the `hidden` rule, the overview branch or `fundTabs.ts` (the Performance tab stays `ready: false`; the mount test turns it on inside its own harness). Other cards edit this file too: keep it to one import and one branch.

**Test ids (all):** `ex-perf-rolling`, `ex-perf-window`, `ex-perf-tile`, `ex-perf-tile-value`, `ex-perf-period`, `ex-perf-benchmark`, `ex-perf-rolling-unavailable`, `ex-perf-ten-year`, `ex-perf-ten-year-unavailable`, `ex-perf-unavailable`, `ex-perf-loading`, `ex-perf-error`, `ex-perf-nav-range`, `ex-perf-nav-range-unavailable`.


## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| first call | `fixtures/rolling_stats.json` (golden) | one call `(id, undefined, AbortSignal)` | none |
| ready | the golden (window 36, 13 periods, Nifty 500) | heading "Rolling 3Y returns"; five window buttons, 3Y pressed; period "31 Dec 2025 to 31 Dec 2026, 13 periods" (dates through `formatDate`); seven tiles; "Benchmark: Nifty 500" | S14 card 3 |
| tiles | the golden | Average, Best, Worst, Median to one digit; Positive and Beat benchmark to zero digits with "of periods"; Category median dash with "Not available yet." | S14 card 3 |
| benchmark unavailable | three variants (`no_category_benchmark`, `benchmark_history_short`, `benchmark_stale`, share null) | the share tile dash, the benchmark line shows the reason sentence | NEW wording |
| change window | press 5Y | second call `(id, 60, AbortSignal)`; previous tiles stay (dimmed) until the answer; 5Y pressed after it | S14 segmented control |
| too new for the window | variant `rolling: history_too_short` (60 needed, 40 held) | the sentence "Needs 60 months of prices; this fund has 40."; no tile; the five buttons stay | S8 state 6 (sentence style) |
| prices stale | whole payload `prices_stale` | one sentence; no tile, no range, no ten-year card | S8 state 2 |
| other unavailable | `no_prices`, `price_data_invalid`, `no_prices_in_52_weeks` | each reason's sentence | NEW wording |
| ten year too new | the golden (`history_under_10_years`, first price 31 Dec 2022) | "Needs 10 years of prices. Prices start 31 Dec 2022." | composed |
| ten year ready | variant fund 15.6, benchmark 13.4, difference 2.2 | "10 year return"; 15.6%, 13.4%, +2.2; "31 Dec 2016 to 31 Dec 2026, a year on average" | S14 Returns table, 10Y column |
| ten year, no benchmark | variant with null benchmark and difference, reason `no_category_benchmark` | exactly two dashes and the reason sentence | composed |
| range, ready | `nav_range` of the golden | "52-week range", "₹150.29 – ₹167.67", "· today ₹160.00 (4.6% below high)", the bar with its marker, "Low on 31 Jan 2026, high on 31 Dec 2026.", caption, note | S14 card 1 |
| at the 52-week high | variant `pct_below_high: "0.00"` | "· today ₹167.67, at its 52-week high"; no "below high" | NEW wording |
| range unavailable | `{ status: "unavailable", reason: "no_prices_in_52_weeks" }` | one sentence, no figure | NEW wording |
| deferred blocks | the golden | no "Growth of ₹10,000", "Since launch", "Category avg"; no `ex-perf-returns` | S14 (not built) |
| loading | pending call | skeleton (`ex-perf-loading`); sibling content stays | none |
| failed | rejected call | `ex-perf-error` with Retry; Retry calls again; a new scheme id calls again | none |
| stale (list), no disclosure, month not held | not applicable (this tab has no such signal beyond `prices_stale`) | none | none |

**Open points for the owner (the mockup and the payload or the tests disagree, or a region has no data; each is built the safe way and listed here):**
1. **Composed regions.** The ten-year card and the range card are Claude's composition from S14 (see section 3); the fidelity gate confirms the look.
2. **Window control.** S14 draws "Windows 1Y 3Y 5Y 7Y 10Y" as a read-only tile; the red tests need pressable buttons (P2, P7), so it is a segmented control in the card's header row. S14's sub-line "7 and 10 year views need more history" is replaced by each window's own reason.
3. **Category median tile.** S14 shows a value; the payload always sends null, so the tile shows a dash and "Not available yet." (owner decision Q2, 8 Dec).
4. **Tile order against S14.** S14's second row has the window tile third; with the window control moved, the seven tiles keep the red test's order (`category_median` last).
5. **Hidden, no data:** nothing in S14's Performance tab beyond the regions in section 3 is built; the NAV growth chart and the returns table belong to later cards.
6. **`TermTip` dependency.** The "i" on the range title uses X4-20's `TermTip`; until X4-20 is merged this card cannot be built (header).


## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured from the S14 render at 1440 px (largest boxes below; the page-level boxes are the whole drawing). What you build: S14's third card ("Rolling 3 year returns"), the 52-week range line and bar of its first card, and the S14 table-row style for the ten-year tiles.

- Cards: background `--ui-elevated`, border `--ui-border`, radius `--radius-lg` (drawing 18 px), padding `--space-4`; between the three cards `--space-4`; the same frame as `FundFactsBand` (read-only reference).
- Tiles (S14 `m-tile`, 4 columns): radius `--radius-md` (drawing 14 px), border `--ui-divider`, background `--ui-card`, padding `--space-3`, label caption `--ui-text-muted`, value `--type-data-large-size` weight 600 in `--font-display`; sub-lines caption `--ui-text-muted`. Grid of four at 768 px and wider, two below; gap `--space-2`. The ten-year card uses three tiles of the same style.
- Window control (S14 `m-seg`): pill container `--ui-card`, padding `--space-1`; buttons caption size, weight `--type-body-medium-weight`, radius `999px`; pressed button `--ui-elevated` background with `--shadow-md` (the drawing's soft shadow, nearest token) and `--ui-text`; others `--ui-text-muted`; visible focus ring `--ui-focus`. Right-aligned in the header row, wrapping under the heading on narrow widths.
- Range bar (S14 `m-rng`): height `--space-2`, radius `999px`, track `--ui-divider`, fill `--pos` (the drawing fills the whole track), marker 12 px in the drawing: use `--space-3` with a 2px `--pos` border and `--ui-elevated` fill, centred on its position; vertical rhythm `--space-2`.
- Text roles: titles `h2` as in `FundFactsBand` (`--type-body-size`, `--type-h2-weight`); the range text and today line in the body role (`--type-body-size`), the range text weight `--type-body-medium-weight`; dates, captions, notes and period in the caption role, `--ui-text-muted`.
- Nothing is coloured by sign (S14's difference row is plain text): figures use `--ui-text`.

Fonts could not load when the drawing was rendered; trust sizes, boxes and colours, not line breaks. Desktop only.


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

### S8 state 6: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 300 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h300 | 16 | 42 | 1408 | 300 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 33 | 59 | 1374 | 87 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 49 | 73 | 1342 | 17 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 348 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-warn | 1314 | 73 | 77 | 17 | 9.5px 700 | rgb(180, 83, 9) | rgb(254, 243, 226) | 99px |

## 9. Accessibility and keyboard

Every control is a real button or link with a visible label; focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. A section whose data is `unavailable` or failed renders its own sentence or the shared `SectionState`, never an empty box. Colour is never the only carrier of meaning: every signed or directional figure carries its sign or arrow in its text, and any element you give a `data-tone` attribute must contain one of `+ - − ▲ ▼ = ≠` in its text (the tests check it). A dash is real text (`—`), not an empty cell. A chart is a `figure` with exactly one `role="img"` element that has the accessible name named in section 5 and a `figcaption` with the caption copy. Specific to this card: the window group is a `role="group"` named by the card heading and each window is a button with `aria-pressed`; the range bar is the figure's single `role="img"` and the text lines carry the same numbers, so nothing depends on the picture; the "i" is X4-20's `TermTip` and is not built here.

## 10. Red tests and fixtures

Red tests (Codex, handoff H4-RT1, **merged on `batch/x4`**; read-only for you): `components/RollingStatsCard.test.tsx` (15 cases), `components/NavRangeChart.test.tsx` (5), and case M3 of `ExploreFundPage.x4rt1.mount.test.tsx`; the copy and fixture tests already pass. Fixture (read-only): `fixtures/rolling_stats.json`; variants are built inside the tests from the golden and checked with the schema.

Named proofs: the first call and the abort signal; the heading with the payload's window and five buttons in order with only the payload's window pressed; seven labelled tiles in order with formatted values and the dated period; the named benchmark; the three benchmark-unavailable reasons with a dash share; the category median dash and its sentence; a window change calls the api again with the number and presses the new button after the answer; short history keeps the buttons and shows its sentence; stale prices and the three other reasons show one sentence and no tile or range; the ten-year short sentence with its date; a ready ten-year with three formatted values and the signed difference; a missing ten-year benchmark gives exactly two dashes and the reason; the deferred growth chart and returns table are absent; loading and failure stay local (a sibling stays, no `figure`), Retry calls again, a new scheme id calls again with `undefined` as the window; no rank or score; every `data-tone` carries a sign or arrow; the range figure (one `role=img` named `rangeChartName`, caption, the formatted range and today line, the "nav" term tip opening `exploreTerms.nav`); both dates; at the high with no "below high"; the unavailable range with no `figure`; mount M3 (`ex-perf-rolling` and `ex-perf-nav-range` inside `#ex-fund-panel-performance`).

**In your branch only M3 of the mount file can pass** (M1 needs X4-16, M4 needs X4-22). The other X4 cards' red tests are on your branch too and fail because their components do not exist: ignore them, never fix them. `ExploreFundPage.test.tsx` must stay green after your mount edit.


## 11. Allowed and forbidden files

Allowed to create (under `frontend/src/features/explore/components/`): `RollingStatsCard.tsx`, `NavRangeChart.tsx`. Allowed to edit: `frontend/src/features/explore/ExploreFundPage.tsx` (the mount only, section 5: one import and one branch). Allowed: only the files named in this section. Forbidden: everything else, in particular **every red-test file and every `*.props.ts` contract** (`components/RollingStatsCard.test.tsx`, `NavRangeChart.test.tsx`, `RollingStatsCard.props.ts`, `NavRangeChart.props.ts`, `ExploreFundPage.x4rt1.mount.test.tsx`, `fixtures/**`, `exploreCopy.test.ts`), `exploreCopy.ts`, `types.ts`, `api.ts`, `exploreFormat.ts`, `exploreTerms.ts`, `fundTabs.ts` (the Performance tab's `ready` flag is not this card's), `components/SortableTable.tsx`, `components/TermTip.tsx` (import only; it belongs to X4-20), `components/MonthPicker.tsx`, `components/OverviewTab.tsx`, `frontend/src/shell/**`, `frontend/src/features/individual-fund/**` (import `SectionState`, `formatNav`, and read `useFundSection`; never edit), every other card's component, `backend/**`, and any existing screen. A string, type, helper or file you need and cannot find is reported, not added; a file you need outside the list is reported, not edited.

## 12. Commands

Only these, in the lane `ag-explore-x4-perf`: `wave-fe-check.sh ag-explore-x4-perf test src/features/explore/components/RollingStatsCard.test.tsx src/features/explore/components/NavRangeChart.test.tsx src/features/explore/ExploreFundPage.x4rt1.mount.test.tsx src/features/explore/ExploreFundPage.test.tsx` (first run it before you write code to show the red tests; expected at the end: green except mount cases M1 and M4); `wave-fe-check.sh ag-explore-x4-perf types` (the only errors allowed are TS2307 "cannot find module" in test files of **other** cards; none in your files); `wave-fe-check.sh ag-explore-x4-perf lint src/features/explore/components/RollingStatsCard.tsx src/features/explore/components/NavRangeChart.tsx src/features/explore/ExploreFundPage.tsx`; and `wave-fe-check.sh ag-explore-x4-perf build` at the end. Do not run the whole `src/features/explore` folder: your branch holds the other cards' red tests. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X4-19
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x4-perf (branch ag/x4-perf, cut from batch/x4 with X4-20's TermTip merged; if components/TermTip.tsx is missing, stop and report). Read this packet top to bottom, then the red tests listed in section 10 (they are already on your branch; never edit them or any *.props.ts file). Two regions are COMPOSED from named S14 regions (section 3): build exactly that composition, nothing more. Show the tests failing, build only the allowed files until they pass (RollingStatsCard.tsx, NavRangeChart.tsx, and in ExploreFundPage.tsx only the one import and one branch in section 5; never touch fundTabs.ts), run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. Build only the regions named in section 3; the mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only (map every value through token-map.md). Every visible string comes from explorePerformanceCopy (and exploreCopy.tabs.performance) by key: never type a string literal into a component; a string with no key is left out and reported. Keep each filled string as one text node in its own element, show a dash (never 0) for a missing figure, keep the window buttons mounted while a new window loads, and put no extra dash in the ten-year card.
```

## Appendix A. Reference markup (verbatim, light)

### S14 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; Flexi Cap &rsaquo; <b>Meridian Flexi Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">ME</i><div><h1 style="font-size:16px">Meridian Flexi Cap Fund</h1><div class="m-tags"><span class="m-pill">Direct</span><span class="m-pill">Growth</span><span class="m-pill">Flexi Cap</span><span class="m-pill">Meridian Mutual Fund</span></div></div></div><div style="display:flex;gap:6px"><span class="m-btn ol">&#9734; Add to watchlist</span><span class="m-btn ol">+ Add to compare</span></div></div><div class="m-tabs"><div class="m-tl"><span class="m-tp">Overview</span><span class="m-tp">Portfolio</span><span class="m-tp on">Performance</span><span class="m-tp">Risk</span><span class="m-tp">AUM &amp; Flows</span><span class="m-tp">Fund Manager</span><span class="m-tp">Expenses</span><span class="m-tp">News</span><span class="m-tp">Scheme Details</span></div><span class="m-seg"><span class="on">Simple</span><span>Detailed</span></span></div><div class="m-card" ><div class="m-ch"><h3>Growth of &#8377;10,000</h3><span class="m-sub">NAV analysis</span></div><div style="display:flex;justify-content:space-between;align-items:center"><span class="m-seg"><span>1M</span><span>3M</span><span>6M</span><span class="on">1Y</span><span>3Y</span><span>5Y</span><span>10Y</span><span>Max</span></span><div class="m-lgd"><span><i style="background:#0D9488"></i>Fund</span><span><i style="background:#2563EB"></i>Benchmark</span><span><i style="background:#9B9B9B"></i>Category avg</span></div></div><svg class="m-chart" viewBox="0 0 320 110" role="img" aria-label="Illustrative chart"><g stroke="var(--a-div)" stroke-width="0.6"><line x1="10" y1="20" x2="316" y2="20"/><line x1="10" y1="55" x2="316" y2="55"/><line x1="10" y1="90" x2="316" y2="90"/></g><polyline fill="none" stroke="#0D9488" stroke-width="1.5" points="10,95 60,88 110,80 160,70 210,58 260,44 310,32"/><polyline fill="none" stroke="#2563EB" stroke-width="1.5" points="10,95 60,90 110,84 160,77 210,66 260,55 310,46"/><polyline fill="none" stroke="#9B9B9B" stroke-width="1.5" stroke-dasharray="4 3" points="10,95 60,92 110,88 160,82 210,74 260,66 310,58"/></svg><div style="font-size:9.5px">52-week range <b>&#8377;71.40 &ndash; &#8377;88.90</b> &middot; today &#8377;84.21 (5.3% below high)</div><div class="m-rng"><i style="left:0;right:0"></i><u style="left:74%"></u></div><p class="m-note">NAV alone does not show whether a fund is cheap or expensive.</p></div><i class="mn">1</i><div class="m-card" ><div class="m-ch"><h3>Returns</h3><span class="m-sub">Direct plan, to 20 Nov 2026</span></div><div class="m-tw"><table class="m-t"><tr><th></th><th class="r">1M</th><th class="r">6M</th><th class="r">1Y</th><th class="r">3Y</th><th class="r">5Y</th><th class="r">10Y</th><th class="r">Since launch</th></tr><tr><td>This fund</td><td class="r">1.8%</td><td class="r">7.9%</td><td class="r">16.2%</td><td class="r">18.4%</td><td class="r">21.0%</td><td class="r">15.6%</td><td class="r">17.1%</td></tr><tr><td>Benchmark</td><td class="r">1.5%</td><td class="r">6.4%</td><td class="r">13.9%</td><td class="r">15.3%</td><td class="r">18.2%</td><td class="r">13.4%</td><td class="r">14.0%</td></tr><tr><td>Category avg</td><td class="r">1.2%</td><td class="r">6.1%</td><td class="r">11.9%</td><td class="r">15.3%</td><td class="r">17.6%</td><td class="r">13.0%</td><td class="r">&mdash;</td></tr><tr><td>Difference</td><td class="r">+0.3</td><td class="r">+1.5</td><td class="r">+2.3</td><td class="r">+3.1</td><td class="r">+2.8</td><td class="r">+2.2</td><td class="r">+3.1</td></tr></table></div></div><i class="mn">2</i><div class="m-card" ><div class="m-ch"><h3>Rolling 3 year returns</h3><span class="m-sub">7 and 10 year views need more history</span></div><div class="m-tiles4"><div class="m-tile"><small>Average</small><b class="">16.8%</b><small></small></div><div class="m-tile"><small>Best</small><b class="">29.4%</b><small></small></div><div class="m-tile"><small>Worst</small><b class="">6.2%</b><small></small></div><div class="m-tile"><small>Positive</small><b class="">100%</b><small></small></div></div><div class="m-tiles4" style="margin-top:6px"><div class="m-tile"><small>Median</small><b class="">16.1%</b><small></small></div><div class="m-tile"><small>Beat benchmark</small><b class="">78%</b><small>of periods</small></div><div class="m-tile"><small>Windows</small><b class="">1Y 3Y 5Y 7Y 10Y</b><small></small></div><div class="m-tile"><small>Category median</small><b class="">15.0%</b><small></small></div></div></div><i class="mn">3</i></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo (existing SchemeLogo) instead of these initials; the logos cannot be used in this document. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p><ol><li>Interactive chart and 52 week range. The existing performance chart, with the 10Y range added. The note on NAV is from the brief.</li><li>Returns table. Existing, plus 10 year and the difference row. Up to a year is absolute, longer is annualised (Q16).</li><li>Rolling returns. Today the app offers 1, 3 and 5 year windows as a chart only. Average, best, worst, median, share positive, share beating the benchmark and the 7 and 10 year windows are new.</li></ol>
```

### S8 state 6

```html
<div class="m-wrap"><div class="m-app h300"><div class="m-card"><div class="m-ch"><h3>Olive Flexi Cap Fund</h3><span class="m-warn">Under 3 years</span></div><p style="font-size:10.5px">Too new to show a 3 or 5 year return. Showing 1 year.</p><p class="m-note" style="margin-top:6px">Funds under one year show no return figure.</p></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p></div></div>
  </div>
  <div id="mockups3" data-app="light" data-hl="off">
```
