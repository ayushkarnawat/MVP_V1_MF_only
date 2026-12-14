# Antigravity packet X4-22: Expenses tab: Direct and Regular expense ratio, category median, 12 month change, history chart, cost over 15 years (S17)

**READY** (8 Dec 2026). The red tests are merged on `batch/x4` (H4-RT1: `ExpenseHistory.test.tsx`, `LongRunEffect.test.tsx`, mount case M4 of `ExploreFundPage.x4rt1.mount.test.tsx`), the copy object `exploreExpensesCopy` exists, and the owner approved every NEW string on 8 Dec. S17 is a real drawing of this tab, so nothing here is composed; **one addition is forced by a red test and is not in the drawing: the single `role="img"` strip inside the cost illustration (Open point 2).** The Expenses tab stays hidden (`ready: false` in `fundTabs.ts`) until Claude flips it at integration; **this card mounts its block in the Expenses panel and does not touch `fundTabs.ts`.** Read the Open points at the end of section 6 before you start.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x4-expenses`. Branch: `ag/x4-expenses`. New folder and project. Cut from `batch/x4` once H4-RT1 (merged) and the X4-20 card (it ships `components/TermTip.tsx`, which this card imports) are merged there; if `components/TermTip.tsx` is missing from your branch when you start, stop and report, do not write it.

## 1. Status and parent
Plan card X4-22 (`Docs/superpowers/plans/2026-12-07-explore-x4-research-depth-plan.md`), test id prefix `ex-exp-`. Red-test handoff `Docs/orchestration/2026-12-08-explore-h4-rt1-overview-performance-expenses-tests-handoff.md`. Backend merged on `batch/x4`: X4-9 `GET /explore/funds/{id}/expense-history` (service `backend/app/services/explore/expenses.py`, golden `expenses.json`). Foundation (read-only): api `getExpenseHistory(schemeId, signal?)`, types `ExpenseHistory`, `ExpenseUnavailable`, `PlanHistory`, `TerPoint`, `CategoryExpense`, `ExpenseChange`, `LongRun`, `LongRunLine`, schema `expenseHistorySchema`, fixture `fixtures/expenses.json`, `exploreTerms` (`expense_ratio`), `formatPercent`, `formatCompactRupees` (`@/lib/format`), `monthLabel` (`components/MonthPicker.tsx`), `exploreCopy.variant.direct` and `.regular` (the plan words "Direct" and "Regular").

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S17 | 1 | `Docs/orchestration/explore-mockups/S17/01-expenses-tab.html` | `Docs/orchestration/explore-mockups/S17/01-expenses-tab.png` | `Docs/orchestration/explore-mockups/S17/01-expenses-tab.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: the Expenses panel (`#ex-fund-panel-expenses`) of `/explore/funds/:schemeId` (no route of its own; mounted in `ExploreFundPage.tsx`). Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY what S17 state 1 draws below the fund header and tab bar. The shell, the fund header, the tab bar and the Simple/Detailed switch are the foundation and are **not built**.

| Block | Component | Taken from | How |
|---|---|---|---|
| Four tiles | inside `ExpenseHistory` | S17: `div.m-tiles4` of four `div.m-tile` (small label, bold value): "Direct plan 0.63%", "Regular plan 1.54%", "Category avg (Direct) 0.78%", "Change in 12 months ▼ 0.09%" (the change value is `b.m-pos`, green) | four tiles in this order: Direct, Regular, Category median, Change in 12 months |
| Expense ratio history | inside `ExpenseHistory` | S17 note 1, left card: `div.m-card` > `div.m-ch` (`h3` "Expense ratio history", `span.m-sub` "monthly, from AMFI") > `svg.m-chart`: three grey gridlines and two lines, the Direct one solid teal and the Regular one dashed blue | a `figure` card with the title (with the "i" tip), the sub-line, the line chart, a legend, the "History from" line and the caption |
| Cost over 15 years | `LongRunEffect` (rendered by `ExpenseHistory`) | S17 note 2, right card: `div.m-card` > `div.m-ch` (`h3` "Cost over 15 years", `span.m-sub` "₹10 L at an assumed 12% gross return") > `table.m-t` ("Ends at" column; rows "This fund (Direct) ₹52.7 L", "Category avg ₹51.6 L", "Regular plan ₹45.8 L") > `p.m-note` "An illustration with an assumed return, not a forecast." | a `figure` card with the title, the stated assumption, the three rows with their end values, the strip (see below), the caption and the note |

**Layout of the two cards:** the drawing's `div.m-two` grid is two columns (`1.62fr 1fr`: history left, cost right). In the rendered picture the two cards look stacked only because the numbered note markers (`<i class="mn">`) take the grid's second-column cells; **build two columns** (history left, cost right) at 1024 px and wider, one column below.

**What the red tests add to the drawing:** the history chart's legend and "History from" line, both charts' plain-words captions, and a `role="img"` element in the cost card (S17 draws a table only; the strip is Open point 2).

**Not built:** anything outside S17's blocks above (no per-fund-house comparison, no TER by plan table, no "Show all").


### S17 state 1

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
Direct plan
0.63%
Regular plan
1.54%
Category avg (Direct)
0.78%
Change in 12 months
▼ 0.09%
Expense ratio history
monthly, from AMFI
1
Cost over 15 years
₹10 L at an assumed 12% gross return
Ends at
This fund (Direct)
₹52.7 L
Category avg
₹51.6 L
Regular plan
₹45.8 L
An illustration with an assumed return, not a forecast.
2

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
span.m-tp |
span.m-tp |
span.m-tp.on |
span.m-tp |
span.m-tp |
span.m-seg |
span.on |
span |
div.m-tiles4 | margin-bottom:10px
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
b.m-pos |
div.m-two | grid-template-columns:1.2fr 1fr
div.m-card |
div.m-ch |
h3 |
span.m-sub |
svg.m-chart |
i.mn |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div.m-tw |
table.m-t |
tr |
th.r |
tr |
td |
td.r |
tr |
td |
td.r |
tr |
td |
td.r |
p.m-note |
i.mn |

Notes:
1. History uses the expense ratio table the app already fills monthly. Category average comes from the same month.
2. Cost illustration. Pure arithmetic from the two expense ratios and a stated assumed return. The assumption is printed beside it.
```

## 4. Every string, verbatim

All strings by key in `exploreCopy.ts` (read-only for you; **never type a string literal into a component**). Numbers, names and dates in the mockup are illustrative. A placeholder is a brace name filled with `.replace("{x}", value)`. The keys exist (H4-RT1 merged them, each pinned by an exact-match test).

**`exploreExpensesCopy` (import as `copy`):** `tileDirect`; `tileRegular`; `tileCategory` (`{plan}`); `tileCategoryNoPlan`; `tileChange`; `changeUp` (`{pct}`), `changeDown` (`{pct}`), `changeSame`; `changeShort`; `categoryReasons` (keys `metrics_not_ready`, `pool_under_minimum`); `historyTitle`; `historySub`; `historyFrom` (`{month}`); `historyChartName`; `historyCaption`; `unavailable`; `longRunTitle` (`{years}`); `longRunSub` (`{principal}`, `{rate}`); `endsAt`; `lineThisFund` (`{plan}`); `lineCategory` (`{plan}`); `lineOtherPlan` (`{plan}`); `illustration`; `longRunUnknown`; `longRunChartName`; `longRunCaption`.

**Existing keys elsewhere:** `exploreCopy.variant.direct` ("Direct") and `exploreCopy.variant.regular` ("Regular") for the plan words and the legend; `exploreCopy.tabs.expenses` ("Expenses"), used as the `label` of the shared `SectionState`; `exploreTerms.expense_ratio` (shown by `TermTip`, never typed).

**Mockup text versus the live copy (the copy wins; the tests pin it):** S17's "Category avg (Direct)" is "Category median (Direct)" (the payload is a median); S17's "₹10 L" is `formatCompactRupees`'s "₹10.00 L" (formatter digits win); S17's "▼ 0.09%" is the `changeDown` sentence with the sign moved into the arrow; S17's "Category avg" row is "Category median (Direct)"; S17's "Regular plan" row is `lineOtherPlan` ("Regular plan").

**NEW keys requested:** none. (Not built for lack of copy: the category gap in basis points, `category.gap_bps`, and the payload's `latest_month` and `history_months`.)


## 5. DOM, test ids, buttons, roles

Files (under `frontend/src/features/explore/`): new `components/ExpenseHistory.tsx` (named export `ExpenseHistory`, props exactly `ExpenseHistoryProps = { schemeId: string }` from the read-only `ExpenseHistory.props.ts`) and `components/LongRunEffect.tsx` (named export `LongRunEffect`, props exactly `LongRunEffectProps = { longRun: LongRun | null; reason: "plan_or_ter_unknown" | null; planLabel: string }`). Edit `ExploreFundPage.tsx` for the mount only (end of this section). Use the inline-style pattern of `components/FundFactsBand.tsx` and the hand-built SVG of `components/CalcResultChart.tsx` (read them; no chart library).

### ExpenseHistory
**Fetching.** `useFundSection<ExpenseHistoryData>(signal => getExpenseHistory(schemeId, signal), [schemeId])` from `@/features/individual-fund/useFundSection` (import `getExpenseHistory` by name from `../api`; the tests spy on the module). It aborts on a new `schemeId`, refetches, and its `retry` refetches. Import the data type as `import type { ExpenseHistory as ExpenseHistoryData }` (same name as the component).
- Loading: `<div data-testid="ex-exp-loading">` wrapping `<SectionState status="loading" label={exploreCopy.tabs.expenses}>` (from `@/features/individual-fund/components/SectionState`). No tile, no figure.
- Failure: `<div data-testid="ex-exp-error">` wrapping `<SectionState status="error" label=... onRetry={section.retry}>`; Retry refetches. The rest of the Expenses panel is unaffected.
- Unavailable (`no_ter_history`): one card with `<p data-testid="ex-exp-unavailable">` holding exactly `copy.unavailable` (the hook reports it as `status: "unavailable"`; render your own sentence, not `SectionState`'s generic one). No tile, no figure.

**Ready payload: `<div data-testid="ex-exp-card">` (the root, `display: grid`, gap `--space-4`) holding:**
1. **Four tiles** in a grid of four (two columns below 768 px), each `<div data-testid="ex-exp-tile" data-key>` in this order, with its label as its own element (exact text), a value `<b data-testid="ex-exp-tile-value">` and, where listed, a note `<span data-testid="ex-exp-tile-note">`:
   - `direct`: label `copy.tileDirect`; value `formatPercent(direct.latest, { digits: 2 })`, or `—` if `direct` is null.
   - `regular`: label `copy.tileRegular`; value `formatPercent(regular.latest, { digits: 2 })`, or `—` if `regular` is null.
   - `category`: label `copy.tileCategory` with `{plan}` = the plan word of `category.plan` (`exploreCopy.variant.direct` or `.regular`), or `copy.tileCategoryNoPlan` when `category.plan` is null (never guess a plan); value `formatPercent(category.median, { digits: 2 })` (the golden's `"0.6650"` gives `0.67%`); when `median` is null the value is `—` and the note is exactly `copy.categoryReasons[category.reason]`.
   - `change`: label `copy.tileChange`; value text exactly: `change_12m.value` null gives `—` and the note exactly `copy.changeShort`; negative gives `copy.changeDown` with `{pct}` = `formatPercent(abs value, { digits: 2 })` (the sign moves into the arrow: `"-0.09"` gives `▼ 0.09%`); positive gives `copy.changeUp` the same way; zero (`"0.00"`) gives `copy.changeSame`. On this value you may set `data-tone` (`pos` with `--pos-text` for down, `neg` with `--neg-text` for up, none for same): its text always carries an arrow or `=`.
2. **Two cards side by side** (`1.62fr 1fr` at 1024 px and wider, stacked below), in this order: the history figure, then `<LongRunEffect longRun={data.long_run} reason={data.long_run_reason} planLabel={...} />` where `planLabel` is the plan word of `data.plan` (`exploreCopy.variant.direct`, `.regular`, or `""` if the plan is null: then `long_run` is null too).

### The history figure (`<figure data-testid="ex-exp-history">`, a card)
- Title: an `h2` holding the visible text `copy.historyTitle` (once) followed by `<TermTip term="expense_ratio" label={copy.historyTitle} />` from `./TermTip` (X4-20; props `{ term: TermKey; label: string }`). **Amended 8 Dec after X4-20 was built: `TermTip` prints ONLY the "i" button, never a label, so the `h2` must print the title itself.** The title text must appear exactly once. Sub-line: `<span>` with exactly `copy.historySub`.
- Chart: one `<svg role="img" aria-label={copy.historyChartName}>` (**the only `role="img"` in the figure**): three horizontal gridlines (`--ui-divider`) and one series per plan that has data, **Direct first, then Regular**. A series is a `polyline` (a single dot if it has one point) carrying `data-testid="ex-exp-history-series" data-plan="direct|regular" data-points="{series length}"`, in the plan's colour: Direct solid `--c2` (the drawing's teal), Regular dashed `--c3` (the drawing's blue); stroke widths as the drawing, in `--space-*`-based values. The y range runs from the lowest to the highest plotted TER with a margin; the x positions are the months in order. A plan with `null` history draws no series. No text inside the svg (no `<title>`, no `<text>` that equals "Direct" or "Regular").
- Legend (HTML, outside the svg): one item per drawn series with a colour key (a short solid or dashed bar) and exactly `exploreCopy.variant.direct` / `exploreCopy.variant.regular` as its text, each in its own element. A missing Regular plan has no Regular legend item.
- `<span data-testid="ex-exp-history-from">` with exactly `copy.historyFrom` filled with `monthLabel(history_from)` (from `./MonthPicker`); omitted when `history_from` is null.
- `<figcaption>` with exactly `copy.historyCaption`.
- If both `direct` and `regular` are null there is no history figure.

### LongRunEffect (`<figure data-testid="ex-exp-long-run">`, a card)
- `longRun === null` and `reason === "plan_or_ter_unknown"`: **no `figure`**; the card frame with `<p data-testid="ex-exp-long-run-unavailable">` holding exactly `copy.longRunUnknown`. `longRun === null` and `reason === null`: return `null` (the container is empty).
- Ready: header `h2` with exactly `copy.longRunTitle` filled with `{years}` = `longRun.years`; sub-line `<span>` with exactly `copy.longRunSub` filled with `{principal}` = `formatCompactRupees(longRun.principal)` and `{rate}` = `formatPercent(longRun.gross_return_pct, { digits: 0 })`. A real `table` (`aria-label` = the title) with a header cell `copy.endsAt` (its own element) and one row per line **in payload order** (`<tr data-testid="ex-exp-long-run-line" data-key="{line.key}">`): the row label in its own element, exactly `copy.lineThisFund` with `{plan}` = `planLabel` (`this_fund`), `copy.lineCategory` with `{plan}` = `planLabel` (`category_median`), `copy.lineOtherPlan` with `{plan}` = the plan word of **that line's** own `plan` (`other_plan`); and the end value in its own element, exactly `formatCompactRupees(line.end_value)`.
- The strip (forced by test L1; Open point 2): one element `<div role="img" aria-label={copy.longRunChartName}>` (the **only** `role="img"` in the figure) holding three horizontal bars, one per line in the same order, each as long as `end_value / largest end_value` of the card's width (display arithmetic only, scale from zero, not a stretched axis), colours `--c2` (this fund), `--c3` (category median), `--c4` (other plan). It carries no text; the rows above give the same numbers, so colour is never the only carrier. Keep it a thin strip under the table.
- `<figcaption>` with exactly `copy.longRunCaption`; then `<p>` with exactly `copy.illustration` (S17's `p.m-note`). Both inside the figure.
- No forecast language: nothing on the card says will, guarantee or expected.

### Mount (this card edits `ExploreFundPage.tsx`, nothing else outside the two new files)
In the panel loop, add one import (`ExpenseHistory`) and one branch: `{tab.key === "expenses" && <ExpenseHistory schemeId={schemeId} />}` next to the existing `overview` branch. Nothing else changes: not `READY_TABS`, the tab bar, the `hidden` rule, the overview branch or `fundTabs.ts` (the Expenses tab stays `ready: false`; the mount test turns it on inside its own harness). Other cards edit this file too: keep it to one import and one branch.

**Test ids (all):** `ex-exp-card`, `ex-exp-tile`, `ex-exp-tile-value`, `ex-exp-tile-note`, `ex-exp-history`, `ex-exp-history-series`, `ex-exp-history-from`, `ex-exp-unavailable`, `ex-exp-loading`, `ex-exp-error`, `ex-exp-long-run`, `ex-exp-long-run-line`, `ex-exp-long-run-unavailable`.


## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| call | `fixtures/expenses.json` (golden) | one call `(id, AbortSignal)` | none |
| ready, tiles | the golden (Direct 0.63, Regular 1.54, median 0.6650, plan direct) | four tiles: "Direct plan 0.63%", "Regular plan 1.54%", "Category median (Direct) 0.67%", "Change in 12 months" | S17 tiles |
| too new for the 12 month change | the golden (`history_under_12_months`) | change value dash, note "Needs 12 months of history." | NEW wording |
| change shown | variants `-0.09`, `0.05`, `0.00` | "▼ 0.09%", "▲ 0.05%", "= no change" | S17 tile 4 |
| history chart | the golden (four months, both plans) | figure with title and "i", "monthly, from AMFI", two series of four points, legend "Direct" "Regular", caption | S17 note 1 |
| history start | the golden | "History from Aug 2026" | NEW wording |
| one plan only | variant `regular: null` | Regular tile dash; one series; legend Direct only | S17 |
| median missing | variants `metrics_not_ready`, `pool_under_minimum` | tile dash and the reason sentence | NEW wording |
| category plan unknown | variant `category.plan: null` | label "Category median" | NEW wording |
| unavailable | `{ status: "unavailable", reason: "no_ter_history" }` | one sentence; no tile, no chart | NEW wording |
| cost illustration | `long_run` of the golden, plan label "Direct" | "Cost over 15 years", "₹10.00 L at an assumed 12% gross return", rows "This fund (Direct) ₹50.29 L", "Category median (Direct) ₹50.06 L", "Regular plan ₹44.47 L", strip, caption, note | S17 note 2 |
| plan or cost unknown | `longRun: null`, reason `plan_or_ter_unknown` | one sentence, no figure | NEW wording |
| no illustration | `longRun: null`, reason null | nothing rendered | none |
| loading | pending call | skeleton (`ex-exp-loading`); a sibling stays | none |
| failed | rejected call | `ex-exp-error` with Retry; Retry calls again; a new scheme id calls again | none |
| stale, no disclosure, month not held | not applicable (history months are the data; the overview-style signals do not exist here) | none | none |

**Open points for the owner (the mockup and the payload or the tests disagree, or a region has no data; each is built the safe way and listed here):**
1. **Median, not average.** S17 says "Category avg (Direct) 0.78%"; the payload is a median, so the tile and the row say "Category median" (decided 8 Dec). The drawing's 0.78% is illustrative only.
2. **The strip in the cost card.** S17 draws the cost illustration as a table; the red test L1 requires one `role="img"` named `longRunChartName` with a caption in that figure. It is built as a thin three-bar strip under the table, scaled from zero. If the owner prefers no graphic, the test and the strip go together.
3. **Two-column layout.** The drawing's picture shows the two cards stacked because of its note markers; its grid declaration is two columns, which is what is built (section 3).
4. **Direction colours.** S17 paints "▼ 0.09%" green; a fall in the expense ratio is green with its arrow and a rise is red with its arrow, as the drawing's pattern; "= no change" is uncoloured.
5. **Hidden, no copy:** the gap to the category median in basis points (`gap_bps`), the latest month of each plan and the number of history months. None is shown.
6. **`TermTip` dependency.** The "i" on the history title uses X4-20's `TermTip`; until X4-20 is merged this card cannot be built (header).


## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured from the S17 render at 1440 px (largest boxes below; the page-level boxes are the whole drawing). In the drawing the four tiles span the full width (4 x 302 px, 48 px high), then the grid of two cards (history 667 px wide, 269 px high with the chart 218 px high; cost 157 px high, stacked only because of the note markers, see section 3). The live two columns take `1.62fr 1fr` of the tab width.

- Tiles (S17 `m-tile`): background `--ui-card`, border `--ui-divider`, radius `--radius-md` (drawing 14 px), padding `--space-3`, label caption `--ui-text-muted`, value `--type-data-large-size` weight 600 in `--font-display`; grid of four at 768 px and wider, two below; gap `--space-2`.
- Cards: background `--ui-elevated`, border `--ui-border`, radius `--radius-lg` (drawing 18 px), padding `--space-4`; gap between the tile row and the two cards and between the two cards `--space-4`.
- Chart: viewBox like `CalcResultChart.tsx`; gridlines 1px `--ui-divider`; Direct 2.5 wide solid `--c2`, Regular 1.5 wide dashed `--c3` (the drawing's 4-3 dash); a dot of `--space-1` radius at each month; no axis text. Legend and the "History from" line in the caption role, `--ui-text-muted`; the legend colour key about `--space-3` wide.
- Cost card: table rows with `--ui-divider` dividers, `--type-body-size`; the end values right-aligned and `--type-body-medium-weight`; the strip bars `--space-2` high, radius `999px`, gap `--space-1`, under the table; the caption and note in the caption role.
- Text roles: titles `h2` as in `FundFactsBand`; sub-lines, captions and notes in the caption role, `--ui-text-muted`.

Fonts could not load when the drawing was rendered; trust sizes, boxes and colours, not line breaks. Desktop only.


### S17 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-two | 175 | 301 | 1232 | 456 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 175 | 301 | 667 | 269 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-chart | 191 | 338 | 635 | 218 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 175 | 590 | 667 | 157 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-side | 33 | 59 | 132 | 698 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-t | 191 | 627 | 700 | 93 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tw | 191 | 627 | 635 | 93 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tiles4 | 175 | 244 | 1232 | 48 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-tabs | 175 | 194 | 1232 | 38 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 16px |
| m-disc | 18 | 838 | 518 | 56 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 346 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tl | 182 | 201 | 600 | 24 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tile | 175 | 244 | 302 | 48 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 485 | 244 | 302 | 48 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 795 | 244 | 302 | 48 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 1105 | 244 | 302 | 48 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-ch | 191 | 315 | 635 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 604 | 635 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tags | 221 | 160 | 300 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 69 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| r | 642 | 646 | 249 | 25 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 642 | 671 | 249 | 25 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 642 | 696 | 249 | 24 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |

## 9. Accessibility and keyboard

Every control is a real button or link with a visible label; focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. A section whose data is `unavailable` or failed renders its own sentence or the shared `SectionState`, never an empty box. Colour is never the only carrier of meaning: every signed or directional figure carries its sign or arrow in its text, and any element you give a `data-tone` attribute must contain one of `+ - − ▲ ▼ = ≠` in its text (the tests check it). A dash is real text (`—`), not an empty cell. A chart is a `figure` with exactly one `role="img"` element that has the accessible name named in section 5 and a `figcaption` with the caption copy. Specific to this card: the cost table is a real `table` with `th` cells; the strip and the history `svg` are the only `role="img"` elements in their figures and the text beside them carries the same numbers; the plan lines in the legend have a text label as well as a solid or dashed key, so colour and line style are never the only carriers; the "i" is X4-20's `TermTip` and is not built here.

## 10. Red tests and fixtures

Red tests (Codex, handoff H4-RT1, **merged on `batch/x4`**; read-only for you): `components/ExpenseHistory.test.tsx` (11 cases), `components/LongRunEffect.test.tsx` (5), and case M4 of `ExploreFundPage.x4rt1.mount.test.tsx`; the copy and fixture tests already pass. Fixture (read-only): `fixtures/expenses.json`; variants are built inside the tests from the golden and checked with the schema.

Named proofs: the call and the abort signal; four labelled tiles in order with formatted values; the twelve-month change as a dash with its reason, and as a down arrow, an up arrow and "= no change" with the sign moved into the arrow; the history figure (one `role=img` named `historyChartName`, caption, two series of four points in Direct then Regular order, legend, title with the expense-ratio tip opening `exploreTerms.expense_ratio`); the "History from" line; a missing Regular plan (dash, one series, no Regular legend); both category-median reasons; an unknown plan label; unavailable history with no tile or `figure`; loading and failure stay local (a sibling stays, no `figure`), Retry calls again, a new scheme id calls again; no rank or score; every `data-tone` carries a sign or arrow; the cost illustration (title with the years, the stated assumption, "Ends at", the note, one `role=img` named `longRunChartName`, the caption, three rows in payload order with their labels and end values); the unknown-plan sentence with no `figure`; nothing when there is no illustration and no reason; no forecast words; mount M4 (`ex-exp-card` and `ex-exp-long-run` inside `#ex-fund-panel-expenses`).

**In your branch only M4 of the mount file can pass** (M1 needs X4-16, M3 needs X4-19). The other X4 cards' red tests are on your branch too and fail because their components do not exist: ignore them, never fix them. `ExploreFundPage.test.tsx` must stay green after your mount edit.


## 11. Allowed and forbidden files

Allowed to create (under `frontend/src/features/explore/components/`): `ExpenseHistory.tsx`, `LongRunEffect.tsx`. Allowed to edit: `frontend/src/features/explore/ExploreFundPage.tsx` (the mount only, section 5: one import and one branch). Allowed: only the files named in this section. Forbidden: everything else, in particular **every red-test file and every `*.props.ts` contract** (`components/ExpenseHistory.test.tsx`, `LongRunEffect.test.tsx`, `ExpenseHistory.props.ts`, `LongRunEffect.props.ts`, `ExploreFundPage.x4rt1.mount.test.tsx`, `fixtures/**`, `exploreCopy.test.ts`), `exploreCopy.ts`, `types.ts`, `api.ts`, `exploreFormat.ts`, `exploreTerms.ts`, `fundTabs.ts` (the Expenses tab's `ready` flag is not this card's), `components/SortableTable.tsx`, `components/TermTip.tsx` (import only; it belongs to X4-20), `components/MonthPicker.tsx` (import `monthLabel` only), `components/OverviewTab.tsx`, `frontend/src/shell/**`, `frontend/src/features/individual-fund/**` (import `SectionState` and `useFundSection` only; never edit), every other card's component, `backend/**`, and any existing screen. A string, type, helper or file you need and cannot find is reported, not added; a file you need outside the list is reported, not edited.

## 12. Commands

Only these, in the lane `ag-explore-x4-expenses`: `wave-fe-check.sh ag-explore-x4-expenses test src/features/explore/components/ExpenseHistory.test.tsx src/features/explore/components/LongRunEffect.test.tsx src/features/explore/ExploreFundPage.x4rt1.mount.test.tsx src/features/explore/ExploreFundPage.test.tsx` (first run it before you write code to show the red tests; expected at the end: green except mount cases M1 and M3); `wave-fe-check.sh ag-explore-x4-expenses types` (the only errors allowed are TS2307 "cannot find module" in test files of **other** cards; none in your files); `wave-fe-check.sh ag-explore-x4-expenses lint src/features/explore/components/ExpenseHistory.tsx src/features/explore/components/LongRunEffect.tsx src/features/explore/ExploreFundPage.tsx`; and `wave-fe-check.sh ag-explore-x4-expenses build` at the end. Do not run the whole `src/features/explore` folder: your branch holds the other cards' red tests. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X4-22
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x4-expenses (branch ag/x4-expenses, cut from batch/x4 with X4-20's TermTip merged; if components/TermTip.tsx is missing, stop and report). Read this packet top to bottom, then the red tests listed in section 10 (they are already on your branch; never edit them or any *.props.ts file). Show the tests failing, build only the allowed files until they pass (ExpenseHistory.tsx, LongRunEffect.tsx, and in ExploreFundPage.tsx only the one import and one branch in section 5; never touch fundTabs.ts), run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. Build only the regions named in section 3; the mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only (map every value through token-map.md). Every visible string comes from exploreExpensesCopy (and exploreCopy.variant and exploreCopy.tabs.expenses) by key: never type a string literal into a component; a string with no key is left out and reported. Keep each filled string as one text node in its own element, show a dash (never 0) for a missing figure, keep "Direct" and "Regular" out of the svg text, and give each figure exactly one role=img.
```

## Appendix A. Reference markup (verbatim, light)

### S17 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; Flexi Cap &rsaquo; <b>Meridian Flexi Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">ME</i><div><h1 style="font-size:16px">Meridian Flexi Cap Fund</h1><div class="m-tags"><span class="m-pill">Direct</span><span class="m-pill">Growth</span><span class="m-pill">Flexi Cap</span><span class="m-pill">Meridian Mutual Fund</span></div></div></div><div style="display:flex;gap:6px"><span class="m-btn ol">&#9734; Add to watchlist</span><span class="m-btn ol">+ Add to compare</span></div></div><div class="m-tabs"><div class="m-tl"><span class="m-tp">Overview</span><span class="m-tp">Portfolio</span><span class="m-tp">Performance</span><span class="m-tp">Risk</span><span class="m-tp">AUM &amp; Flows</span><span class="m-tp">Fund Manager</span><span class="m-tp on">Expenses</span><span class="m-tp">News</span><span class="m-tp">Scheme Details</span></div><span class="m-seg"><span class="on">Simple</span><span>Detailed</span></span></div><div class="m-tiles4" style="margin-bottom:10px"><div class="m-tile"><small>Direct plan</small><b class="">0.63%</b><small></small></div><div class="m-tile"><small>Regular plan</small><b class="">1.54%</b><small></small></div><div class="m-tile"><small>Category avg (Direct)</small><b class="">0.78%</b><small></small></div><div class="m-tile"><small>Change in 12 months</small><b class="m-pos">&#9660; 0.09%</b><small></small></div></div><div class="m-two" style="grid-template-columns:1.2fr 1fr"><div class="m-card" ><div class="m-ch"><h3>Expense ratio history</h3><span class="m-sub">monthly, from AMFI</span></div><svg class="m-chart" viewBox="0 0 320 110" role="img" aria-label="Illustrative chart"><g stroke="var(--a-div)" stroke-width="0.6"><line x1="10" y1="20" x2="316" y2="20"/><line x1="10" y1="55" x2="316" y2="55"/><line x1="10" y1="90" x2="316" y2="90"/></g><polyline fill="none" stroke="#0D9488" stroke-width="1.5" points="10,70 60,66 110,60 160,56 210,50 260,48 310,46"/><polyline fill="none" stroke="#2563EB" stroke-width="1.5" stroke-dasharray="4 3" points="10,40 60,38 110,36 160,34 210,32 260,31 310,30"/></svg></div><i class="mn">1</i><div class="m-card" ><div class="m-ch"><h3>Cost over 15 years</h3><span class="m-sub">&#8377;10 L at an assumed 12% gross return</span></div><div class="m-tw"><table class="m-t"><tr><th></th><th class="r">Ends at</th></tr><tr><td>This fund (Direct)</td><td class="r">&#8377;52.7 L</td></tr><tr><td>Category avg</td><td class="r">&#8377;51.6 L</td></tr><tr><td>Regular plan</td><td class="r">&#8377;45.8 L</td></tr></table></div><p class="m-note">An illustration with an assumed return, not a forecast.</p></div><i class="mn">2</i></div></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo (existing SchemeLogo) instead of these initials; the logos cannot be used in this document. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p><ol><li>History uses the expense ratio table the app already fills monthly. Category average comes from the same month.</li><li>Cost illustration. Pure arithmetic from the two expense ratios and a stated assumed return. The assumption is printed beside it.</li></ol>
```
