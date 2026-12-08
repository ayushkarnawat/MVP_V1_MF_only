# Antigravity packet X4-20: Risk tab: ten risk figures with plain-word tips, valuation, against peers; also builds TermTip (S15)

**READY** (8 Dec 2026). Cut from `batch/x4` at `d649db50` or later. The red tests are merged there (H4-RT3: commit `a6bc0acc`, merge `04952c41`), the copy objects `exploreTermTipCopy` and `exploreRiskCopy` exist with exact-match tests, and the owner approved every NEW string on 8 Dec (`decisions.md`, "8 Dec 2026 (owner: recommendations accepted for all)"; Q1 to Q4 of the H4-RT3 handoff are decided and copied below). Backend merged: X4-7 `GET /explore/funds/{id}/risk`. S15 is a real drawing of this tab, so nothing here is composed. **BUILD ORDER: this card must merge into `batch/x4` before X4-19, X4-21 and X4-22 are cut, because it builds `components/TermTip.tsx`, which those three cards import.** The Risk tab stays hidden (`ready: false` in `fundTabs.ts`) until Claude flips it at integration; **this card mounts its block in the Risk panel and does not touch `fundTabs.ts`.** Read "Open points" at the end of section 6 before you start.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x4-risk`. Branch: `ag/x4-risk`. New folder and project. Cut from `batch/x4`.

## 1. Status and parent
Plan card X4-20 (`Docs/superpowers/plans/2026-12-07-explore-x4-research-depth-plan.md`, "Antigravity packet cards"), test id prefix `ex-risk-`. Red-test handoff `Docs/orchestration/2026-12-08-explore-h4-rt3-risk-manager-facts-tests-handoff.md` (cases K1, K2, R1 to R14, V1 to V3, mount M1 and M4); if this packet and a test disagree, the test wins and you report it. Backend merged on `batch/x4`: X4-7 `GET /explore/funds/{id}/risk` (service `backend/app/services/explore/risk_section.py`; golden `risk.json`; each of the ten figures placed against the category by percentile, a valuation block and five peers). Foundation (merged, read-only): api `getFundRisk(schemeId, signal?)`, types `RiskSection`, `RiskUnavailable`, `Window`, `Peers`, `Metric`, `Placement`, `Valuation`, `FundValuation`, `CategoryValuation`, `BenchmarkValuation`, `AgainstPeer`, schema `riskSchema`, fixture `fixtures/risk.json` (byte copy of the backend golden), `exploreTerms.ts` (`TermKey`, `exploreTerms`: one plain sentence per term, owner-approved), the formatter `formatRatio` in `exploreFormat.ts`, `formatPercent` and `formatDate` in `@/lib/format`, and the shared pop-over `frontend/src/components/info/InfoPopover.tsx`. **Out of this card:** the S15 numbered notes (design commentary), the Dividend yield tile and row (no payload carries it), the tab bar, the Simple/Detailed switch, making the Risk tab visible, and any score or rank. **This card ships `TermTip` for X4-19, X4-21 and X4-22** (they import it read-only).

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S15 | 1 | `Docs/orchestration/explore-mockups/S15/01-risk-tab-risk-and-valuation-with-plain-toolt.html` | `Docs/orchestration/explore-mockups/S15/01-risk-tab-risk-and-valuation-with-plain-toolt.png` | `Docs/orchestration/explore-mockups/S15/01-risk-tab-risk-and-valuation-with-plain-toolt.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: no route of its own: the content of the Risk tab (panel `#ex-fund-panel-risk`) of `/explore/funds/:schemeId`, `ExploreFundPage.tsx`. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY these regions of S15 state 1, everything under the tab bar:

| Part | Taken from | How |
|---|---|---|
| Term tip | S15: the "ⓘ" after each tile label and after P/E and P/B | `TermTip`: one shared "i" button that opens the plain-words definition of one term (below). It prints only the button, never the label |
| Risk tile grid | S15: `div.m-tiles4` (inline `grid-template-columns: repeat(3, minmax(0, 1fr))`) holding `div.m-tile` | `RiskTable`: **ten** tiles in the API's order (the drawing's nine, minus Dividend yield, plus Information ratio and R-squared, which the payload carries), three columns |
| Tile | S15: each `div.m-tile`: a `small` label with its "ⓘ", a `b` value (16px), a `small` hint, a `small` placement line (the drawing paints some `.m-pos` green) | label, tip, value, hint, placement line, in that order. The placement line is neutral text, not green (Open point 3) |
| Valuation card | S15: the first `div.m-card` of `div.m-two` (`h3` "Valuation", `span.m-sub` "portfolio, as of 31 Oct 2026", `table.m-t`) | `ValuationCard`: P/E then P/B, columns This fund, Category, Benchmark, each row label followed by its tip |
| Against peers card | S15: the second `div.m-card` of `div.m-two` (`h3` "Against peers", `span.m-sub` "3Y, Direct", `table.m-t`) | built inside `RiskTable`: this fund first, then the five peers in the API's order |
| Notes (no drawing) | none | up to three short caption lines above the tiles, each only when its condition holds: Growth twin, provisional window, small or unranked peer group |

Each ten-tile and two-card region needs the `RiskTable` section to have loaded; while it loads or fails the whole card shows its own loading or error state (section 5) and the rest of the page is unaffected.

**Not built, render nothing for:** the Dividend yield tile and its valuation row, the Simple/Detailed switch and the tab bar, the shell, the numbered note markers, any score or rank, a peer link, the peers' fund house, the stored-3Y-or-monthly `basis` of a metric, the benchmark key, the risk-free series name, the window dates (only the provisional sentence uses the month counts).

### S15 state 1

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
Standard deviation ⓘ
13.2%
Lower is steadier
Lower than category
Sharpe ratio ⓘ
1.12
Higher is better
Better than 75% of similar funds
Sortino ratio ⓘ
1.64
Higher is better
Better than category
Beta ⓘ
0.91
1 = moves with market
Slightly less volatile
Max drawdown ⓘ
−24.8%
Smaller fall is better
Fell less than category
Downside capture ⓘ
84%
Below 100 is better
Falls less in down months
Alpha ⓘ
2.4%
vs benchmark
Above category
Upside capture ⓘ
104%
Above 100 is higher
Rises more in up months
Dividend yield ⓘ
0.9%
of portfolio
Equal to category
1
Valuation
portfolio, as of 31 Oct 2026
This fund
Category
Benchmark
P/E
24.6
23.1
22.8
P/B
4.1
3.8
3.6
Dividend yield
0.9%
1.0%
1.2%
2
Against peers
3Y, Direct
Fund
SD
Sharpe
Max DD
This fund
13.2%
1.12
−24.8%
Peer fund 1
14.1%
1.20
−26.0%
Peer fund 2
15.0%
0.94
−28.3%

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
span.m-tp.on |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-seg |
span.on |
span |
div.m-tiles4 | grid-template-columns:repeat(3,minmax(0,1fr))
div.m-tile |
small |
b | font-size:16px
small |
small.m-pos |
div.m-tile |
small |
b | font-size:16px
small |
small.m-pos |
div.m-tile |
small |
b | font-size:16px
small |
small.m-pos |
div.m-tile |
small |
b | font-size:16px
small |
small |
div.m-tile |
small |
b | font-size:16px
small |
small.m-pos |
div.m-tile |
small |
b | font-size:16px
small |
small.m-pos |
div.m-tile |
small |
b | font-size:16px
small |
small |
div.m-tile |
small |
b | font-size:16px
small |
small.m-pos |
div.m-tile |
small |
b | font-size:16px
small |
small |
i.mn |
div.m-two | grid-template-columns:1fr 1fr; margin-top:10px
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
1. Risk tiles. Standard deviation, Sharpe, beta and max drawdown exist today. Sortino, alpha, upside and downside capture and dividend yield are new calculations (formulas: the Scorer V2 spec §5, one shared library, O2).
2. Valuation. P/E and P/B exist for funds with enough equity coverage; dividend yield is new. Where coverage is short the tile says “Data unavailable”. Anything that feeds the score uses our computed P/E only, never the factsheet P/E.
```

## 4. Every string, verbatim

All strings by key in `exploreCopy.ts` (read-only for you). **Two exported objects at the end of the file: `exploreTermTipCopy` and `exploreRiskCopy` (not namespaces of `exploreCopy`), each merged by H4-RT3 with an exact-match test; read the file for the exact text. Never type a string literal into a component.** The only literal allowed is the dash `—` where a rule below says so (a symbol, not copy). A placeholder is a brace name filled with `.replace("{x}", value)`.

**`exploreTermTipCopy` (import as `tipCopy`):** `open` "About {label}" (the "i" button's accessible name and the dialog's name; NEW, owner-approved 8 Dec, mockup shows only the "ⓘ" mark).

**`exploreRiskCopy` (import as `copy`), mockup strings:** `metricLabels.*` (S15 tile labels: "Standard deviation", "Sharpe ratio", "Sortino ratio", "Beta", "Max drawdown", "Downside capture", "Alpha", "Upside capture"); `metricHints.*` (S15's small lines: "Lower is steadier", "Higher is better", "1 = moves with market", "Smaller fall is better", "Below 100 is better", "vs benchmark", "Above 100 is higher"); `peersTitle` "Against peers"; `peersSub` "3Y, {plan}" (S15 "3Y, Direct"); `peersColumns.fund|sd|sharpe|maxDd` ("Fund", "SD", "Sharpe", "Max DD"); `thisFund` "This fund"; `valuationTitle` "Valuation"; `valuationSub` "portfolio, as of {date}" (`{date}` is `formatDate(valuation.as_of)`); `valuationColumns.fund|category|benchmark` ("This fund", "Category", "Benchmark"); `valuationRows.pe|pb` ("P/E", "P/B").

**NEW strings, owner-approved 8 Dec (no drawing contains them; all exist in `exploreRiskCopy`):** `metricLabels.information_ratio` "Information ratio" and `metricLabels.r_squared` "R-squared", their `metricHints`; `placementBetter` "Better than {pct} of similar funds" (`{pct}` is `formatPercent(placement.pct, { digits: 0 })`; one sentence for every metric with a direction, Q2 decided); `placementMedian` "Category median {median}" (`{median}` is `formatRatio(category_median)`; for beta and R-squared, which have no better direction); `placementReasons.window_shorter_than_peers|pool_under_minimum`; `metricReasons.not_computable|no_category_benchmark|benchmark_history_short|risk_free_series_missing`; `smallPeerGroup` "Compared with a small group of {n} funds."; `notRanked`; `provisional` "Provisional: based on {used} of {months} months of prices."; `growthTwin`; `unavailable.metrics_not_ready|history_under_24_months`; `peersSubNoPlan` "3Y"; `fundPeMissing`; `noIndexPe`; `categoryFunds` "Category: average of {n} funds."

**Existing keys elsewhere:** `exploreCopy.tabs.risk` ("Risk"), used only as the `label` of the shared `SectionState` ("Loading Risk", "Couldn't load Risk."); the term sentences come from `exploreTerms[term]` inside `TermTip` (you never type or import them in `RiskTable` or `ValuationCard`). The Retry button text comes from the shared `SectionState`.

**NEW key requests: none.** A string you need that has no key is left out and listed under "strings flagged NEW" in your report. S15's "Lower than category", "Better than category", "Fell less than category", "Slightly less volatile", "Falls less in down months", "Rises more in up months", "Above category", "Equal to category" and "Data unavailable" are **not built**: the one `placementBetter` sentence replaces all of them (Q2 decided).

Numbers: percent metrics `formatPercent(value, { digits: 1 })` except `up_capture` and `down_capture` with `{ digits: 0 }` (S15 prints `84%`, `104%`); ratio metrics `formatRatio(value)` (two digits; R-squared prints `1.00`); a negative keeps its `-`. Valuation cells `formatRatio(v, 1)`. Dates `formatDate` (`@/lib/format`). Names, peers and numbers come from the API, never from copy.

## 5. DOM, test ids, buttons, roles

Files (under `frontend/src/features/explore/`): `components/TermTip.tsx` (named export `TermTip`, props exactly `TermTipProps` from the read-only `TermTip.props.ts`: `{ term: TermKey; label: string }`), `components/RiskTable.tsx` (named export `RiskTable`, props exactly `RiskTableProps`: `{ schemeId: string; planLabel: string | null }`) and `components/ValuationCard.tsx` (named export `ValuationCard`, props exactly `ValuationCardProps`: `{ valuation: Valuation }`, the type from `../types`). Edit `ExploreFundPage.tsx` for the mount only (end of this section). Use the inline-style pattern of `components/FundFactsBand.tsx` (read it; titles `h2` as there).

### TermTip (built first; X4-19, X4-21 and X4-22 import it)
- Root: a `span`, `data-testid="ex-risk-term"`, `data-term={term}`, `display: inline-flex`, vertically centred with the text before it.
- Inside: `<InfoPopover label={tipCopy.open.replace("{label}", label)}>` with one child, a `<p>` holding `exploreTerms[term]`. **Use InfoPopover's default trigger** (the shared "i" glyph button; do not pass `trigger`, do not pass `title`). InfoPopover already gives the button its accessible name (`label`), `aria-expanded`, `aria-haspopup="dialog"`, the dialog (also named `label`), Escape to close and focus back on the button; do not rebuild any of it.
- **`TermTip` prints no visible label.** Its only visible content is the "i" button. The accessible name of the button is exactly `About {label}`. The definition appears **exactly once** in the dialog (tests K1 and K2 count it): do not repeat it in a title or an `aria-description`.
- Every `TermKey` works (K2 loops over all seventeen keys with `label` set to the key).

### RiskTable (the Risk tab's content)
**Fetching.** `useFundSection<RiskSection>(signal => getFundRisk(schemeId, signal), [schemeId])` from `@/features/individual-fund/useFundSection` (import `getFundRisk` by name from `../api`: the tests spy on the module and check the call is exactly `(schemeId, AbortSignal)`). It aborts on a new `schemeId`, refetches, and its `retry` refetches. Import the data type as `import type { RiskSection }`.

**Root.** `div` `data-testid="ex-risk-card"`, **always rendered**, `display: grid`, gap `--space-4`, holding exactly one of:
- Loading: `div` `ex-risk-loading` wrapping `<SectionState status="loading" label={exploreCopy.tabs.risk}>` (from `@/features/individual-fund/components/SectionState`). No tile, no figure.
- Failure: `div` `ex-risk-error` wrapping `<SectionState status="error" label=... onRetry={section.retry}>`; Retry refetches. The rest of the Risk panel is unaffected.
- Unavailable (the section's `status` is `unavailable`, reason `metrics_not_ready` or `history_under_24_months`): one `p` `ex-risk-unavailable` holding exactly `copy.unavailable[reason]` (your own sentence, not `SectionState`'s generic one). **No tile, no valuation card, no peers table.**
- Ready: the sequence below.

**Ready, in order:**
1. **Notes**, each a `p` in the caption role, `--ui-text-muted`, and only when its condition holds: `ex-risk-twin` exactly `copy.growthTwin` when `idcw_growth_twin` is true; `ex-risk-provisional` exactly `copy.provisional` with `{used}` = `window.months_used` and `{months}` = `window.months` when `window.state` is `"provisional"` (nothing for `ready`); `ex-risk-small-group` when `peers.flag` is `small_peer_group`: exactly `copy.smallPeerGroup` with `{n}` = `peers.ranked`; when it is `not_ranked`: exactly `copy.notRanked`; when it is `none`: no element.
2. **The tile grid** (a `div`, `display: grid`, three columns of equal width from 768 px, two below, gap `--space-2`): one tile per entry of `metrics`, **in the API's order, never sorted**. A tile is a `div` `data-testid="ex-risk-metric"` `data-key={metric.key}` (border `1px solid var(--ui-divider)`, radius `--radius-md`, padding `--space-3`, no fill) holding, top to bottom:
   - the label row (flex, gap `--space-1`): a `span` with exactly `copy.metricLabels[key]`, then `<TermTip term={metric.key} label={copy.metricLabels[key]} />` **after it** (tests R2: the tip follows the label in document order; the label is printed by you, once, as its own element);
   - the value: a `b` `ex-risk-metric-value`, `--type-data-large-size`, weight 600, `--font-display`, text exactly as in section 4 (`—` when `value` is null; never `0`);
   - the hint: a `span` `ex-risk-metric-hint` with exactly `copy.metricHints[key]` (caption, muted);
   - then **one** of these lines (caption, `--ui-text-muted`), chosen in this order:
     (a) `value` is null: a `span` `ex-risk-metric-reason` with exactly `copy.metricReasons[reason]` when `reason` has an entry; **no placement element at all**;
     (b) `better` is `"none"` (beta and R-squared) and `category_median` is not null: a `span` `ex-risk-metric-placement` with exactly `copy.placementMedian` with `{median}` = `formatRatio(category_median)`. The word "Better than" never appears on such a tile;
     (c) `placement` is not null: `ex-risk-metric-placement` with exactly `copy.placementBetter` with `{pct}` = `formatPercent(placement.pct, { digits: 0 })`;
     (d) `placement` is null and `placement_reason` is not null: `ex-risk-metric-placement` with exactly `copy.placementReasons[placement_reason]`;
     (e) otherwise nothing.
3. **Two cards** side by side (`1fr 1fr` from 1024 px, stacked below, gap `--space-3`), in this order: `<ValuationCard valuation={data.valuation} />`, then the peers card.

**Peers card** (a card; `section`): header with an `h2` of exactly `copy.peersTitle` and a sub-line `span` with exactly `copy.peersSub` with `{plan}` = `planLabel`, or exactly `copy.peersSubNoPlan` when `planLabel` is null (never guess a plan). Then one real `table` `data-testid="ex-risk-peers"` with a header row of **exactly four** `th scope="col"` ("Fund", "SD", "Sharpe", "Max DD" from `copy.peersColumns`) and six body rows `tr` `ex-risk-peer-row`: first this fund (`data-self="true"`, first cell exactly `copy.thisFund`, then its `volatility_3y`, `sharpe_3y` and `max_drawdown_3y` metrics from `metrics`, formatted exactly as in the tiles), then `against_peers` **in the API's order**: first cell the peer's `name` (plain text: **no link**, no fund house, no rank number), then `formatPercent(volatility_3y, { digits: 1 })`, `formatRatio(sharpe_3y)`, `formatPercent(max_drawdown_3y, { digits: 1 })`; a null is `—`. The first column is a `td` (the cells after it are the last three `td`s of the row); numbers are right-aligned.

### ValuationCard
`section` `data-testid="ex-risk-valuation"` (a card), always showing, from top to bottom:
- header: `h2` exactly `copy.valuationTitle`; a sub-line `span` exactly `copy.valuationSub` with `{date}` = `formatDate(valuation.as_of)` (omitted when `as_of` is null);
- one real `table`: a header row with **an empty `td` first** and then `th scope="col"` for `copy.valuationColumns.fund`, `.category`, `.benchmark` (Open point 5); two body rows `tr` `ex-risk-valuation-row` with `data-key` `pe` then `pb`. In each row the **first cell is a `th scope="row"`**: a `span` with exactly `copy.valuationRows[key]` and then `<TermTip term={key} label={copy.valuationRows[key]} />` after it; then three `td`, right-aligned: `formatRatio(fund[key].value, 1)`, `formatRatio(category[key], 1)`, and the benchmark: for `pe` `formatRatio(benchmark.pe, 1)`, for `pb` the dash `—` (the payload has no index P/B: the one place a literal dash is typed). Examples from the golden: P/E `24.6`, `23.8`, `22.8`; P/B `4.1`, `3.9`, `—`;
- a note `p` `ex-risk-valuation-note` (caption, muted) with exactly `copy.categoryFunds` with `{n}` = `category.funds`, **one element, always present**;
- then, only when the condition holds, a caption `p` (no test id) with exactly `copy.fundPeMissing` when `fund.pe.value` is null, and one with exactly `copy.noIndexPe` when `benchmark.reason` is `"no_index_pe"`. (A missing `fund.pb.value` is a dash only; Open point 7.)

### Mount (this card edits `ExploreFundPage.tsx`, nothing else outside the three new files)
In the panel loop (`READY_TABS.map((tab) => ...)`), add one import (`RiskTable`) and one branch next to the existing `overview` branch:
`{tab.key === "risk" && activeTab === "risk" && <RiskTable schemeId={schemeId} planLabel={ctx.summary.scheme.plan} />}`
Both values are in scope (`schemeId` from `useParams`, `ctx` from the frame callback; `summary.scheme.plan` is a string such as "Direct"). The card mounts only while its tab is active, as the News card does (Open point 6). Do not change `READY_TABS`, the tab bar, the `hidden` rule, the overview branch or `fundTabs.ts`. Other cards edit this file too: one import and one branch, nothing else.

**Test ids (all):** `ex-risk-card`, `ex-risk-term`, `ex-risk-metric`, `ex-risk-metric-value`, `ex-risk-metric-hint`, `ex-risk-metric-placement`, `ex-risk-metric-reason`, `ex-risk-provisional`, `ex-risk-small-group`, `ex-risk-twin`, `ex-risk-peers`, `ex-risk-peer-row`, `ex-risk-unavailable`, `ex-risk-loading`, `ex-risk-error`, `ex-risk-valuation`, `ex-risk-valuation-row`, `ex-risk-valuation-note`.

**Payload** (`RiskSection`, golden `backend/tests/golden/explore/risk.json`, byte copy in `fixtures/risk.json`): `status "ready"`, `scheme_id`, `basis_scheme_id`, `idcw_growth_twin`, `as_of`, `computed_at`, `window { start, end, months, months_used, state }`, `benchmark`, `risk_free`, `peers { pool_size, ranked, flag }`, `metrics[10]` (`key`, `value`, `unit`, `better`, `basis`, `reason`, `placement { pct, peers } | null`, `placement_reason`, `category_median`), `valuation { as_of, fund { pe, pb } (each { value, basis }), category { pe, pb, funds }, benchmark { key, pe, month, reason } }`, `against_peers[5]` (`scheme_id`, `name`, `amc_name`, three figures). The golden: ranked 6, flag `small_peer_group`, window ready 36 of 36, `idcw_growth_twin` false. A field this packet names that is missing from the payload: stop and report.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| call | `fixtures/risk.json` (golden), `planLabel` "Direct" | one call `getFundRisk(id, AbortSignal)` | none |
| ready tiles | the golden | ten tiles in API order, each: label, "i", value, hint, one line below | S15 tiles |
| values | the golden | percent metrics to one decimal, upside and downside capture to none, ratios to two; `max_drawdown_3y` keeps its `-`; R-squared `1.00` | S15 |
| placement, directional | the golden (volatility `80.0`) | "Better than 80% of similar funds" | NEW wording (replaces S15's mixed phrases) |
| placement, beta and R-squared | the golden | "Category median 0.98" style line, never "Better than" | NEW wording |
| placement missing | variants `window_shorter_than_peers`, `pool_under_minimum` | the reason sentence in the placement line | NEW wording |
| figure missing | variant `value: null` with each of four reasons | value `—`, the reason sentence, no placement line | NEW wording |
| small peer group | the golden (flag `small_peer_group`, ranked 6) | "Compared with a small group of 6 funds." above the tiles | NEW wording |
| not ranked | variant flag `not_ranked` | "Too few similar funds to compare."; flag `none` shows nothing | NEW wording |
| provisional | variant `window.state: "provisional"`, 30 of 36 | "Provisional: based on 30 of 36 months of prices."; none on `ready` | NEW wording |
| Growth twin | variant `idcw_growth_twin: true` | "Figures are for the Growth option of this fund."; none on the golden | NEW wording |
| too new | `{ status: "unavailable", reason: "history_under_24_months" }` | one sentence, no tile, no valuation card, no peers table | NEW wording |
| not ready | reason `metrics_not_ready` | one sentence, nothing else | NEW wording |
| peers | the golden | "Against peers", "3Y, Direct", this fund first, five peers in API order; the sixth fund's nulls are dashes | S15 |
| plan unknown | `planLabel` null | sub-line "3Y" | NEW wording |
| valuation | the golden | "Valuation", "portfolio, as of 31 Oct 2026", P/E `24.6 23.8 22.8`, P/B `4.1 3.9 —`, "Category: average of 6 funds." | S15 |
| fund P/E not shown | variant `fund.pe.value: null` | dash and "Not shown when we have prices for under 60% of the fund's stocks." | NEW wording |
| no index P/E | variant benchmark `pe: null`, `reason: "no_index_pe"` | dash and "The benchmark's P/E is not available." | NEW wording |
| term tip | press any "i" | a dialog with the owner-approved sentence for that term once; Escape closes it and focus returns to the button | S15 "ⓘ" |
| loading | pending call | skeleton inside the card (`ex-risk-loading`), a sibling stays, no tile | none |
| failed | rejected call | error with Retry inside the card (`ex-risk-error`); Retry calls again; a new scheme id calls again | none |
| no score or rank | any | the card text has neither word and no `ex-score-` element | none |
| stale, no disclosure, month not held | not applicable (a risk figure has no "as of" month state of its own; the valuation date is shown) | none | none |

**Open points (regions the mockup draws that have no data, and decisions of this packet; nothing here blocks the card):**
1. **`TermTip` prints no label.** The red tests R2 and V1 need the label as its own element *before* the tip, so the tip is the "i" only. Any card that uses it (X4-19, X4-21, X4-22) prints its own title or label next to it.
2. **Ten tiles in three columns.** The drawing has nine tiles in three columns (a full 3 x 3). The payload has ten (Dividend yield is dropped, Information ratio and R-squared are added), so the last row holds one tile. Named difference.
3. **The placement line is neutral.** S15 paints some placement lines green (`.m-pos`). "Better than 20% of similar funds" would be green and mean "weak", so every placement line is `--ui-text-muted`; the words carry the meaning (decided 8 Dec, Q2).
4. **Dividend yield** (a tile and a valuation row in the drawing) is not built: no payload carries it. Hidden, not a dash.
5. **Empty first header cell** in the valuation table: the drawing's first header is empty and there is no copy for it. It is an empty `td`, not a `th`, so no empty column header is announced.
6. **Lazy mount (for Claude).** The card mounts only while the Risk tab is active (as X4-24's News card), so the page does not call `/risk` on every fund view. The mount test passes either way. If Claude prefers every panel to mount at once, change one condition at integration.
7. **A missing fund P/B** is a dash only; the copy has a sentence for a missing P/E only (`fundPeMissing`).
8. **Hidden, no copy:** the valuation `basis` (trailing or forward) of the fund's P/E and P/B, the benchmark's month, each metric's `basis`, the benchmark key, the risk-free series, the peers' fund house, `as_of` and `computed_at` of the section. The valuation sub-line is dropped when `valuation.as_of` is null.

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (boxes below). The tile grid spans the full content column (1232 px): three tiles of 405 x 78 px with an 8 px gap (`--space-2`), radius 14 px (`--radius-md`), padding 8 px (`--space-3`), outlined by the 1 px divider and not filled. The two cards sit under the grid at `1fr 1fr` with a 10 px gap (`--space-3`); the drawing shows them stacked only because its numbered note markers sit between them, so what is built is the declared two columns at 1024 px and wider, stacked below. Cards: `--ui-elevated` background, `1px solid var(--ui-border)`, radius `--radius-lg` (drawing 18 px), padding `--space-4`; the card header is a title and a sub-line on one baseline with `--space-2` between them. Tables (`table.m-t`): caption size, rows divided by `--ui-divider`, numbers right-aligned; header cells bold, `--ui-text-muted`, as the drawing renders them (uppercase is a style only: the text in the DOM is the copy as written).

Type by role, never by size: tile label and hint, placement line, notes and sub-lines are the caption role in `--ui-text-muted`; the tile value is `--type-data-large-size` weight 600 in `--font-display` (the drawing's 16 px); card titles are `h2` as in `FundFactsBand`. The "i" glyph is the shared one (INFO_GLYPH_CLASS) inside `InfoPopover`: the drawing's "ⓘ" character is not typed. All sizes, colours, radii and spacing map through the token map (section 7); the pill radius `999px` is the one allowed literal and none is used here.

### S15 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 813 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 813 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-two | 175 | 520 | 1232 | 318 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tiles4 | 175 | 244 | 1232 | 251 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-side | 33 | 59 | 132 | 779 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 175 | 520 | 611 | 144 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card | 175 | 684 | 611 | 144 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-t | 191 | 557 | 700 | 93 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-t | 191 | 721 | 700 | 93 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-tw | 191 | 557 | 579 | 93 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tw | 191 | 721 | 579 | 93 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tabs | 175 | 194 | 1232 | 38 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 16px |
| m-tile | 1002 | 244 | 405 | 78 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 1002 | 330 | 405 | 78 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 1002 | 416 | 405 | 78 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 175 | 244 | 405 | 78 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 588 | 244 | 405 | 78 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 175 | 330 | 405 | 78 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 588 | 330 | 405 | 78 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 175 | 416 | 405 | 78 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 588 | 416 | 405 | 78 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-disc | 18 | 861 | 518 | 56 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 346 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tl | 182 | 201 | 600 | 24 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 534 | 579 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |

## 9. Accessibility and keyboard

Every control is a real button with an accessible name; the focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. The "i" button is named exactly `About {label}` (for example "About Sortino ratio"); it opens a dialog (`InfoPopover`'s own: Escape closes it and returns focus to the button, which `TermTip` must not break). The loading region is `role="status"` and the error region `role="alert"` (the shared `SectionState`). The tile grid and both tables are real elements: the two tables have `th scope="col"` headers (the valuation table's first header cell is an empty `td`, Open point 5), and the valuation row labels are `th scope="row"`. Colour is never the only carrier of meaning: every placement line is words, a negative number keeps its `-`, a missing figure is a real `—` with its reason in words. This card draws no chart, so it has no `figure` and no `role="img"`.

## 10. Red tests and fixtures

Red tests (Codex, handoff H4-RT3, **merged on `batch/x4`**, commit `a6bc0acc`, merge `04952c41`; read-only for you): `components/TermTip.test.tsx` (K1, K2), `components/RiskTable.test.tsx` (R1 to R14), `components/ValuationCard.test.tsx` (V1 to V3) and mount cases M1 and M4 of `ExploreFundPage.x4rt3.mount.test.tsx`; the `exploreTermTipCopy` and `exploreRiskCopy` copy tests already pass. Fixture (read-only): `fixtures/risk.json`; every variant (missing placement, missing figure, provisional window, unavailable answer, Growth twin, null P/E) is built inside the test from a `structuredClone` of the golden and checked with `riskSchema`.

Named proofs (read the tests for the exact assertions): the call is `(id, AbortSignal)`; a tip's button is named exactly `About {label}`, is not expanded, opens a dialog showing the term sentence exactly once, and Escape closes it with focus back on the button, for every one of the seventeen terms; ten metric tiles in API order, each label followed by its tip and the hint text exact; value formats; the placement sentence for directional metrics and the median sentence for beta and R-squared (no "Better than" there); each placement and figure reason sentence, a dash and no placement for a missing figure; the small-group, not-ranked, provisional and Growth-twin lines present only when their condition holds; the two unavailable sentences with no tile, valuation or peers; the peers table (title, plan sub-line or its no-plan form, four headers, six rows with this fund first, nulls as dashes, no link, no rank column or word, no Dividend yield text); the valuation card (title and dated sub-line, three headers, P/E then P/B with tips, `24.6 / 23.8 / 22.8` and `4.1 / 3.9 / —`, the category note, the two missing-value sentences); loading and failure stay inside the card and keep a sibling, Retry calls again, a new scheme id calls again; no "score" or "rank" word and no `ex-score-` element.

**In your branch only M1 of the mount file can pass** (M2 needs X4-23, M3 needs X4-25), and **M4 stays red** (it also needs the manager role line from X4-23): report both, never fake the siblings. The other cards' red tests are on your branch too and fail because their components do not exist: ignore them, never fix them. `ExploreFundPage.test.tsx` must stay green after your mount edit.

## 11. Allowed and forbidden files

Allowed to create (under `frontend/src/features/explore/components/`): `TermTip.tsx`, `RiskTable.tsx`, `ValuationCard.tsx`. Allowed to edit: `frontend/src/features/explore/ExploreFundPage.tsx` (the mount only, section 5: one import and one branch). Allowed to import, read-only: `@/features/individual-fund/components/SectionState`, `@/features/individual-fund/useFundSection`, `@/components/info/InfoPopover`, `../exploreTerms`, `../exploreFormat`, `../api`, `../types`, `../exploreCopy`, `@/lib/format`. Allowed: only the files named in this section. Forbidden: everything else, in particular **every red-test file and every `*.props.ts` contract**, `ExploreFundPage.x4rt3.mount.test.tsx`, `exploreCopy.test.ts`, `exploreCopy.ts` (the copy objects are there: import them, never edit them), `exploreTerms.ts`, `types.ts`, `api.ts`, `exploreFormat.ts`, `fundTabs.ts` (the tabs' `ready` flags are Claude's flip at integration; the mount test mocks them), `components/SortableTable.tsx` and the other shared table pieces, `components/MonthPicker.tsx` (import `monthLabel` only), `components/OverviewTab.tsx`, `useExploreSection.ts` and the other foundation files, the fixtures (`fixtures/**`), `frontend/src/shell/**`, `frontend/src/features/individual-fund/**` (import `SectionState` and `useFundSection` only; never edit), `frontend/src/components/info/**` (import `InfoPopover` only), `backend/**`, every other card's component and any existing screen. A string, type, helper or file you need and cannot find is reported, not added; a file you need outside the list is reported, not edited.

## 12. Commands

Only these, in the lane `ag-explore-x4-risk`: `wave-fe-check.sh ag-explore-x4-risk test src/features/explore/components/TermTip.test.tsx src/features/explore/components/RiskTable.test.tsx src/features/explore/components/ValuationCard.test.tsx src/features/explore/ExploreFundPage.x4rt3.mount.test.tsx src/features/explore/ExploreFundPage.test.tsx` (first run it before you write code to show the red tests; expected at the end: green except mount cases M2, M3 and M4); `wave-fe-check.sh ag-explore-x4-risk types` (the only errors allowed are TS2307 "cannot find module" in test files of **other** cards; none in your files); `wave-fe-check.sh ag-explore-x4-risk lint src/features/explore/components/TermTip.tsx src/features/explore/components/RiskTable.tsx src/features/explore/components/ValuationCard.tsx src/features/explore/ExploreFundPage.tsx`; and `wave-fe-check.sh ag-explore-x4-risk build` at the end. Do not run the whole `src/features/explore` folder: your branch holds the other cards' red tests. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X4-20
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x4-risk (branch ag/x4-risk, cut from batch/x4). Read this packet top to bottom, then the red tests listed in section 10 (they are already on your branch; never edit them or any *.props.ts file). Show the tests failing, build only the allowed files until they pass (TermTip.tsx first, then ValuationCard.tsx, then RiskTable.tsx, then in ExploreFundPage.tsx only the one import and one branch in section 5; never touch fundTabs.ts), run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. TermTip is imported by three later cards: it prints only the "i" button, never a visible label, and uses InfoPopover's default trigger. Build only the regions named in section 3; the mockup wins over every sentence in the packet, but a red test wins over the mockup (the packet names where); if the mockup and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only (map every value through token-map.md). Every visible string comes from exploreRiskCopy and exploreTermTipCopy (and exploreCopy.tabs.risk) by key: never type a string literal into a component; a string with no key is left out and reported. Keep each filled string as one text node in its own element, show a dash (never 0) for a missing figure, never sort or re-order the API's lists, and give no element a data-tone attribute unless its text carries a sign or arrow.
```

## Appendix A. Reference markup (verbatim, light)

### S15 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; Flexi Cap &rsaquo; <b>Meridian Flexi Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">ME</i><div><h1 style="font-size:16px">Meridian Flexi Cap Fund</h1><div class="m-tags"><span class="m-pill">Direct</span><span class="m-pill">Growth</span><span class="m-pill">Flexi Cap</span><span class="m-pill">Meridian Mutual Fund</span></div></div></div><div style="display:flex;gap:6px"><span class="m-btn ol">&#9734; Add to watchlist</span><span class="m-btn ol">+ Add to compare</span></div></div><div class="m-tabs"><div class="m-tl"><span class="m-tp">Overview</span><span class="m-tp">Portfolio</span><span class="m-tp">Performance</span><span class="m-tp on">Risk</span><span class="m-tp">AUM &amp; Flows</span><span class="m-tp">Fund Manager</span><span class="m-tp">Expenses</span><span class="m-tp">News</span><span class="m-tp">Scheme Details</span></div><span class="m-seg"><span class="on">Simple</span><span>Detailed</span></span></div><div class="m-tiles4" style="grid-template-columns:repeat(3,minmax(0,1fr))"><div class="m-tile"><small>Standard deviation &#9432;</small><b style="font-size:16px">13.2%</b><small>Lower is steadier</small><small class="m-pos">Lower than category</small></div><div class="m-tile"><small>Sharpe ratio &#9432;</small><b style="font-size:16px">1.12</b><small>Higher is better</small><small class="m-pos">Better than 75% of similar funds</small></div><div class="m-tile"><small>Sortino ratio &#9432;</small><b style="font-size:16px">1.64</b><small>Higher is better</small><small class="m-pos">Better than category</small></div><div class="m-tile"><small>Beta &#9432;</small><b style="font-size:16px">0.91</b><small>1 = moves with market</small><small class="">Slightly less volatile</small></div><div class="m-tile"><small>Max drawdown &#9432;</small><b style="font-size:16px">&minus;24.8%</b><small>Smaller fall is better</small><small class="m-pos">Fell less than category</small></div><div class="m-tile"><small>Downside capture &#9432;</small><b style="font-size:16px">84%</b><small>Below 100 is better</small><small class="m-pos">Falls less in down months</small></div><div class="m-tile"><small>Alpha &#9432;</small><b style="font-size:16px">2.4%</b><small>vs benchmark</small><small class="">Above category</small></div><div class="m-tile"><small>Upside capture &#9432;</small><b style="font-size:16px">104%</b><small>Above 100 is higher</small><small class="m-pos">Rises more in up months</small></div><div class="m-tile"><small>Dividend yield &#9432;</small><b style="font-size:16px">0.9%</b><small>of portfolio</small><small class="">Equal to category</small></div></div><i class="mn">1</i><div class="m-two" style="grid-template-columns:1fr 1fr;margin-top:10px"><div class="m-card" ><div class="m-ch"><h3>Valuation</h3><span class="m-sub">portfolio, as of 31 Oct 2026</span></div><div class="m-tw"><table class="m-t"><tr><th></th><th class="r">This fund</th><th class="r">Category</th><th class="r">Benchmark</th></tr><tr><td>P/E</td><td class="r">24.6</td><td class="r">23.1</td><td class="r">22.8</td></tr><tr><td>P/B</td><td class="r">4.1</td><td class="r">3.8</td><td class="r">3.6</td></tr><tr><td>Dividend yield</td><td class="r">0.9%</td><td class="r">1.0%</td><td class="r">1.2%</td></tr></table></div></div><i class="mn">2</i><div class="m-card" ><div class="m-ch"><h3>Against peers</h3><span class="m-sub">3Y, Direct</span></div><div class="m-tw"><table class="m-t"><tr><th>Fund</th><th class="r">SD</th><th class="r">Sharpe</th><th class="r">Max DD</th></tr><tr><td>This fund</td><td class="r">13.2%</td><td class="r">1.12</td><td class="r">&minus;24.8%</td></tr><tr><td>Peer fund 1</td><td class="r">14.1%</td><td class="r">1.20</td><td class="r">&minus;26.0%</td></tr><tr><td>Peer fund 2</td><td class="r">15.0%</td><td class="r">0.94</td><td class="r">&minus;28.3%</td></tr></table></div></div></div></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo (existing SchemeLogo) instead of these initials; the logos cannot be used in this document. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p><ol><li>Risk tiles. Standard deviation, Sharpe, beta and max drawdown exist today. Sortino, alpha, upside and downside capture and dividend yield are new calculations (formulas: the Scorer V2 spec &sect;5, one shared library, O2).</li><li>Valuation. P/E and P/B exist for funds with enough equity coverage; dividend yield is new. Where coverage is short the tile says &ldquo;Data unavailable&rdquo;. Anything that feeds the score uses our computed P/E only, never the factsheet P/E.</li></ol>
```
