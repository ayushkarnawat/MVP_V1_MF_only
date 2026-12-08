# Antigravity packet X3-11: Scenarios block: how a fund did in past market events (composed)

**READY** (8 Dec 2026). **COMPOSED SCREEN (packet standard, OD-5): there is no mockup of the scenarios block.** Claude composed it from the S14 "Returns" card and the S8 f note, as described in section 3; the owner accepted the composition on 8 Dec. The red tests are merged on `batch/x3` (H3-RT2, merge `8fb495ef`), `exploreScenarioCopy` exists, and the owner approved every NEW string on 8 Dec (later). The block is the **first card of the Performance tab** and the figure column reads **"Change in NAV"**. **This card builds the block and its mount**: it adds `ScenarioTable` as the first child of the Performance panel in `ExploreFundPage.tsx` (the red tests prove the mount). The Performance tab's visibility is **not** this card's: the owner decided (8 Dec, later) that the Performance tab stays hidden (`ready: false`) until X4 fills it, so in the live app the block appears only when X4 opens the tab; the mount test switches the tab on inside its own harness (`vi.mock("../fundTabs")`). No other card is a send condition.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x3-scen`. Branch: `ag/x3-scen`. New folder and project. Cut from `batch/x3` (X3-5, X3-7 and the H3-RT2 red tests are merged there; it can be sent now, in parallel with X3-9 and X3-10).

## 1. Status and parent
Plan card X3-11 (`Docs/superpowers/plans/2026-12-07-explore-x3-screener-compare-plan.md`), test id prefix `ex-scen-`. Backend merged on `batch/x3`: X3-5 `GET /explore/funds/{scheme_id}/scenarios` (service `backend/app/services/explore/scenarios.py`, golden `scenarios.json`; it only reads the stored scenario results). Foundation: X3-7 / H3-5 (type `ScenarioResult`, `ScenarioRow`, `ScenarioStatus`, schema `scenariosSchema`, api `getFundScenarios(schemeId, signal)`, fixture `scenarios.json`, hook `useExploreSection`). The block is mounted by this card into the Performance panel of `ExploreFundPage.tsx` (section 5); the tab's `ready` flag in `fundTabs.ts` is not touched.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S14 | 1 | `Docs/orchestration/explore-mockups/S14/01-performance-tab-returns-rolling-returns-nav-.html` | `Docs/orchestration/explore-mockups/S14/01-performance-tab-returns-rolling-returns-nav-.png` | `Docs/orchestration/explore-mockups/S14/01-performance-tab-returns-rolling-returns-nav-.tree.json` |
| S8 | 6 | `Docs/orchestration/explore-mockups/S8/06-f-fund-too-new.html` | `Docs/orchestration/explore-mockups/S8/06-f-fund-too-new.png` | `Docs/orchestration/explore-mockups/S8/06-f-fund-too-new.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: a block inside the Performance tab of `/explore/funds/:schemeId` (no route of its own). **Composed screen: no mockup of its own; the owner approved the composition (OD-5) on 8 Dec; it is the first card of the Performance tab**. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

**Composition rule (OD-5).** One block, no drawing of its own. The two drawings below are the regions it borrows; read them as follows. Everything else in them (the NAV chart, rolling returns, the fund header and tabs, the shell) belongs to other cards and is not built.

| Part | Taken from | How |
|---|---|---|
| Card and heading row | S14 state 1, the second card: `div.m-card` > `div.m-ch` with `h3` "Returns" and `span.m-sub` "Direct plan, to 20 Nov 2026" | h3 "How this fund did in past market events"; sub-line "Stored results as of {date}" |
| Table | S14 state 1, `div.m-tw` > `table.m-t`: a left label column and right-aligned figure columns | two columns: "Market event" (name, with the period on a small second line) and "Change in NAV" (right-aligned figure) |
| Estimate chip | S3 state 1 (see X2-15), the caution chip `span.m-warn` / `m-fchip.w` ("Limited data"); S8 state 6 draws the same chip with the sentence "Too new to show a 3 or 5 year return." | chip "Estimate" beside the name of an estimated row, with one explanatory sentence under the period |
| Missing figure | S3 state 1 and S8 state 6: a dash, with the reason as a sentence | dash in the figure cell, the reason sentence on the second line |
| Closing note | S14 state 1, the `p.m-note` under the first card | one note under the table |

Row order is the API's (the headline events first, then newest first); **the block never sorts or filters and shows every row the API returns**, including the ones with no figure. Each row is one of three kinds, from `status`:

- `ok`: the fund's own result. Name, period, figure (signed, two decimals, for example -23.45%). No colour is added to the figure (neither red nor green: the block states facts and does not judge).
- `estimated`: a stand-in, not the fund's own history. The figure is shown with the "Estimate" chip and the sentence "Estimated from the average of {group} funds." where `{group}` comes from `proxy_basis` (`category_average:Flexi Cap` gives Flexi Cap, `asset_class_average:Equity` gives Equity; any other format gives the generic sentence).
- `unavailable`: dash in the figure cell. `reason` `fund_not_existing` shows "This fund did not exist then."; `no_data` shows "No data for this period." (`proxy_basis` is never shown for an unavailable row).

A period reads "{start} to {end}"; an ongoing event (`is_ongoing`) reads "From {start}, ongoing"; a missing start date shows no period line.

**Not built, render nothing for:** the scenario type (crash, rally), the rank number, hypothetical scenarios (the API never sends them), colours on the figures, a chart, a forecast, "what if" links.

If the API answers with no rows the block renders nothing (no empty card).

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

All strings by key in `exploreCopy.ts` (read-only for you). The numbers, names and dates in the mockups are illustrative: they come from props or the API, never from copy. A string with no key is reported under "strings flagged NEW" and left out of the code. H3-RT2 added the keys below, each with an exact-match test, in the exported object `exploreScenarioCopy` at the end of `exploreCopy.ts` (not a namespace of `exploreCopy`). **No drawing contains any of these strings: all of them are NEW wording, and the owner approved all of them on 8 Dec** (`colReturn` "Change in NAV" first, the rest with the X3 NEW strings later that day).

**`exploreScenarioCopy` (merged; read the file for the exact text):** `title` "How this fund did in past market events"; `storedOn` "Stored results as of {date}"; `colScenario` "Market event"; `colReturn` "Change in NAV"; `period` "{start} to {end}"; `ongoingFrom` "From {start}, ongoing"; `estimateChip` "Estimate"; `estimatedFrom` "Estimated from the average of {group} funds."; `estimatedGeneric` "Estimated from a comparable group of funds."; `notExisting` "This fund did not exist then."; `noData` "No data for this period."; `footnote` "Each figure is the change in the fund's NAV from the start to the end of the event, not a yearly rate. Past performance may not be indicative of future results."

The figure is `formatPercent(pct, { digits: 2, signed: true })` from `@/lib/format` (the API sends the stored two-decimal percent, for example `"-23.45"`); dates are `formatDate`.

**Left out on purpose:** the scenario type label, any "best" or "worst" wording, any word that predicts ("will", "expected", "forecast").

## 5. DOM, test ids, buttons, roles

Files and props (under `frontend/src/features/explore/`): `components/ScenarioTable.tsx` (named export `ScenarioTable`; props exactly `ScenarioTableProps` from the read-only `components/ScenarioTable.props.ts`: `{ schemeId: string }`). The block fetches by itself by calling `getFundScenarios(schemeId, signal)` from `api.ts` directly, with its own `AbortController` per `schemeId` (**not** through `useExploreSection`, which takes a path and is mocked to "loading" in the mount test while `api.getFundScenarios` must still be called with `(schemeId, AbortSignal)`); a new `schemeId` aborts the old call and refetches; retry refetches. It takes no data props. Renders a card (`ex-scen-block`) with an h3 (`ex-scen-title`, `exploreScenarioCopy.title`), the sub-line `ex-scen-sub` (`storedOn` with `{date}` replaced by `formatDate(computed_at)`, omitted when `computed_at` is null), a `table` (`ex-scen-table`) with the two columns, and the footnote (`ex-scen-footnote`). Loading is `SectionState` (skeleton, `ex-scen-loading`) inside the card; failure is `SectionState` error with retry (`ex-scen-error`) inside the card, so the rest of the tab is unaffected. A response with no rows renders nothing (no `ex-scen-block`).

**The mount (this card, `ExploreFundPage.tsx`).** In the panel loop, the panel whose `tab.key` is `"performance"` renders `<ScenarioTable schemeId={schemeId} />` as its **first child** (the test checks `#ex-fund-panel-performance`'s first element child is or contains `ex-scen-block`). Nothing else in the page changes: the Overview branch, the tab bar, `READY_TABS` and the panel's `hidden` rule stay as they are. Do not edit `fundTabs.ts`: whether the Performance panel exists in the live app is its `ready` flag, which stays as the X2 cards and X4 set it (hidden until X4). Keep the edit minimal (one import, one branch): other cards and Claude's integration step also touch this file.

**Row markup:** one `tr` per `ScenarioRow`, `data-testid="ex-scen-row"` and `data-status` equal to the row's `status` (`ok`, `estimated` or `unavailable`). First cell: the name (`ex-scen-name`), the period line (`ex-scen-period`, absent when `start_date` is null), then for an estimated row the chip `ex-scen-chip-estimate` and the sentence, and for an unavailable row the reason sentence (both sentences are `ex-scen-note`). Second cell (`ex-scen-value`, right-aligned): the signed figure, or the dash `—` when `pct` is null. An estimated row with a figure shows the figure; an unavailable row never shows a figure, whatever `proxy_basis` says.

**Group name from `proxy_basis`:** the text after the first colon of `category_average:<name>` or `asset_class_average:<name>`; any other value (`no_comparable_data`, a missing value, no colon) gives `estimatedGeneric` for an estimated row. The group name is shown as the API sends it.

**Test ids:** `ex-scen-block`, `ex-scen-title`, `ex-scen-sub`, `ex-scen-table`, `ex-scen-row`, `ex-scen-name`, `ex-scen-period`, `ex-scen-value`, `ex-scen-chip-estimate`, `ex-scen-note`, `ex-scen-footnote`, `ex-scen-loading`, `ex-scen-error`.

**Payload** (`ScenarioResult`, golden `backend/tests/golden/explore/scenarios.json`, byte copy in `fixtures/scenarios.json`): `{ scheme_id, rows, computed_at }`; each row `scenario_id, name, scenario_type, start_date (nullable), end_date (nullable), is_ongoing, display_rank (nullable), status ("ok" | "estimated" | "unavailable"), pct (nullable two-decimal percent string), is_proxied, proxy_basis (nullable), reason (nullable: "fund_not_existing" | "no_data")`. `estimated` is a third status the plan did not name; the golden has six rows: ok (-23.45), ok ongoing (12.30), unavailable no_data, estimated (40.00, asset_class_average:Equity), unavailable no_data (proxy_basis no_comparable_data), unavailable fund_not_existing (proxy_basis category_average:Flexi Cap). A field this packet names that is missing from the payload: stop and report.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| ready, default | `fixtures/scenarios.json` (golden, six rows) | card, sub-line "Stored results as of 07 Dec 2026" (`formatDate` keeps the two-digit day), six rows in API order, footnote | composed from S14 |
| own result | row `status: "ok"` (Example crash A) | name, period "20 Jan 2020 to 31 Mar 2020", figure -23.45% | S14 table |
| ongoing event | `is_ongoing: true`, `end_date: null` (Example gold rally G) | period "From 1 Jan 2024, ongoing", figure +12.30% | S14 table |
| estimated | `status: "estimated"` (Example rally C) | figure +40.00%, chip "Estimate", sentence "Estimated from the average of Equity funds." | S3 chip |
| no data | `reason: "no_data"` (rows D and H) | dash and "No data for this period."; no chip; `proxy_basis` not shown | S3 / S8 f dash |
| fund did not exist | `reason: "fund_not_existing"` (Example crash B, which also carries a stand-in `proxy_basis`) | dash and "This fund did not exist then."; no chip, no figure | S8 f |
| no stored date | `computed_at: null` | no sub-line | none |
| no rows | `rows: []` | nothing is rendered | none |
| loading | pending call | skeleton inside the card | none |
| failed | rejected call | `SectionState` error with retry inside the card only | none |

Owner decisions of 8 Dec (all of Claude's recommendations accepted), and what stays open:
1. **The composition (OD-5).** Decided 8 Dec: as composed in section 3 (a Returns-style card with two columns).
2. **Where it lives.** Decided 8 Dec: the **first card of the Performance tab** of the fund page. Settled 8 Dec (later): the Performance tab stays hidden until X4 fills it, so this card mounts the block in the Performance panel (`ExploreFundPage.tsx`) and leaves `fundTabs.ts` alone; the block shows in the live app when X4 opens the tab.
3. **The NEW wording.** Decided 8 Dec (later): every NEW string approved as written ("Change in NAV" was approved earlier, point 5). Former note: No drawing has the heading, "Stored results as of {date}", "Market event", "Estimate", "Estimated from the average of {group} funds.", "This fund did not exist then." (the plan's phrase), "No data for this period." or the footnote. **Recommendation:** keep each as written; Claude raises them with the H3-RT2 red tests. "Change in NAV" is decided (point 5).
4. **Show estimated rows?** Decided 8 Dec (recommendation accepted): shown with the "Estimate" chip and its sentence.
5. **What the figure is.** Decided 8 Dec: the column reads "Change in NAV" (the change in NAV from the start to the end of the event, not a yearly rate, not total return).
6. **No colour on the figures.** Decided 8 Dec (recommendation accepted): neutral text colour.
7. **Event type is not shown.** Decided 8 Dec (recommendation accepted): left out.
8. **Row count.** Decided 8 Dec (recommendation accepted): all rows the API sends, no "Show more".

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Composed block, so no measured box of its own: it uses the S14 card and table boxes unchanged (listed below): card padding and radius, heading row, row height and the right-aligned figure column. The period and reason sentences are in the caption role under the name (the `small` of `div.m-fund` in S3). Between this card and its neighbours use `--space-4`. Desktop only.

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

Every control is a real button or link with a visible label or `aria-label`; focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. A region whose data is `unavailable` or failed renders its state component, never an empty box. The table is a real `table` with `th scope="col"` and an `aria-label` equal to the heading; the figure cell is plain text (no colour is needed to read it); the chip is text, not an icon; the loading region is `role="status"` and the error region `role="alert"` (the shared `SectionState`). The dash is exposed as text, not as an empty cell.

## 10. Red tests and fixtures

Red tests (Codex, handoff H3-RT2 `Docs/orchestration/2026-12-07-explore-h3-rt2-stocks-scenarios-tests-handoff.md`; **merged on `batch/x3`**, commit `9e6ed5c9`, merge `8fb495ef`): `components/ScenarioTable.test.tsx` (it renders `ScenarioTable` alone, and once the whole `ExploreFundPage` with `FundPageFrame` and `fundTabs` mocked so the Performance panel exists), and the `exploreScenarioCopy` cases of `exploreCopy.test.ts`. Contract (read-only): `components/ScenarioTable.props.ts`. Fixture: only `fixtures/scenarios.json` (the golden copy from X3-7); variants (`rows: []`, `computed_at: null`, an unknown `proxy_basis`, a null `start_date`, a different scheme id) are built inside the test from the golden and checked with `scenariosSchema`. Named proofs: six rows in the golden's order; the signed figure with two decimals (`formatPercent(pct, { digits: 2, signed: true })`); the ongoing period wording; the estimate chip and sentence only on the estimated row; a dash and never `0` for the three rows without a figure; the stand-in value of the "fund did not exist" row is never shown; `proxy_basis` of an unavailable row is never shown; no colour class for sign and no "best", "worst", "recommended", "forecast" or "expected"; no period line without a start date; nothing rendered for `rows: []`; skeleton and error stay inside the card and retry refetches; the scheme id and an `AbortSignal` are passed and a new scheme id refetches; **the block is the first card of `#ex-fund-panel-performance` in `ExploreFundPage`**.

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/explore/components/ScenarioTable.tsx`. Allowed to edit: `frontend/src/features/explore/ExploreFundPage.tsx` (the mount only, section 5: one import and the Performance-panel branch). Allowed: only the files named in this section. Forbidden: everything else, in particular **every red-test file and every `*.props.ts` contract** (`components/ScenarioTable.test.tsx`, `exploreCopy.test.ts`, `components/ScenarioTable.props.ts`), `backend/**`, `frontend/src/shell/**`, `frontend/src/features/individual-fund/**` (including `FundPageFrame` and `SectionState`: import only), `fundTabs.ts` (the Performance tab's `ready` flag is not this card's) and `components/OverviewTab.tsx`, `exploreCopy.ts`, `exploreFormat.ts`, `types.ts`, `api.ts`, `useExploreSection.ts` and the other foundation files (read-only: a string, type or helper you need and cannot find is reported, not added), the fixtures, and any existing screen. A file you need outside the list is reported, not edited.

## 12. Commands

Only `wave-fe-check.sh ag-explore-x3-scen test src/features/explore`, `types`, `lint src/features/explore`, and `build` at the end. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X3-11
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x3-scen (branch ag/x3-scen, cut from batch/x3). Read this packet top to bottom, then the red tests listed in section 10 (they are already on your branch; never edit them or any *.props.ts file). This block is COMPOSED from named mockup regions (section 3): build exactly the composition the owner approved, nothing more. Show the tests failing, build only the allowed files until they pass (ScenarioTable.tsx, and in ExploreFundPage.tsx only the mount as the first child of the Performance panel; never touch fundTabs.ts), run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. Build only the regions named in section 3; the mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only. Every visible string comes from exploreScenarioCopy by key: never type a string literal into a component; a string with no key is left out and reported.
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
