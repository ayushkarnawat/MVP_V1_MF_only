# Handoff: explore-h4-rt3-risk-manager-facts-tests (H4-RT3: red tests for the risk, fund manager and scheme details cards X4-20, X4-23 and X4-25)
**Status:** READY (8 Dec 2026). `batch/x4` has X4-15 and X4-15b and the four formatters `formatRatio`, `formatPoints`, `formatCroreFromRupees`, `formatCompactCount` in `exploreFormat.ts` (this handoff uses `formatRatio`); the owner accepted every recommendation on 8 Dec (`decisions.md`, "8 Dec 2026 (owner: recommendations accepted for all)"), written into "Decisions already made" below. **Parent:** the plan `Docs/superpowers/plans/2026-12-07-explore-x4-research-depth-plan.md` ("Antigravity packet cards" table, its acceptance line, "Global Constraints": every term has an "i" with one plain line; fund managers have no photo, LinkedIn or bio (Q19); tax text from the CA's dated rule table), the owner's 8 Dec decisions (`decisions.md`, "8 Dec 2026: Explore owner decisions" and "8 Dec 2026 (owner: recommendations accepted for all)"), program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it). **No X4 card packet exists yet:** the per-card tables here are the specification; Claude writes the packets X4-20, X4-23, X4-25 from this file after your tests merge, and a packet may not contradict a test. Other cards: H4-RT1 (16, 19, 22), H4-RT2 (17, 18, 21), H4-RT4 (24, 26). **`TermTip` is built by X4-20 and used by cards in RT1 and RT2;** its exact contract is pinned here (those handoffs only require "the button's name includes the label").
**Work in:** lane `C:\Users\Dell\lanes\unifolio-explore-x4-rt3`, branch `batch/x4-rt3`, **New**, cut from `batch/x4` (which has X4-15, X4-15b and the four formatters). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude. **Later builders:** Antigravity (X4-20 in `C:\Users\Dell\ag-explore-x4-risk`, X4-23 in `...\ag-explore-x4-mgr`, X4-25 in `...\ag-explore-x4-facts`), who get your tests and must make them pass without editing them.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, `Docs/orchestration/explore-mockups/token-map.md`, the plan above, the X4-15 handoff `Docs/orchestration/2026-12-08-explore-h4-15-fe-foundation-handoff.md`, **H4-RT1** `Docs/orchestration/2026-12-08-explore-h4-rt1-overview-performance-expenses-tests-handoff.md` (its "Rules for every test" apply here unchanged; read them there), then your base: `frontend/src/features/explore/` (`types.ts`, block `// X4 research depth (H4-15)`: `RiskSection`, `RiskUnavailable`, `Window`, `Peers`, `Metric`, `Placement`, `Valuation`, `FundValuation`, `FundValuationValue`, `CategoryValuation`, `BenchmarkValuation`, `AgainstPeer`, `ManagerSection`, `Manager`, `TrackRecord`, `ManagerUnavailable`, `SchemeDetails`, `Identity`, `FactsReady`, `FactsUnavailable`, `Fact`, `ExitLoadValue`, `ExitLoadSlab`, `LatestSource`, `TaxReady`, `TaxUnavailable`; schemas `riskSchema`, `managerSchema`, `schemeDetailsSchema`), `api.ts` (`getFundRisk`, `getFundManager`, `getSchemeDetails`), `fixtures/risk.json`, `manager.json`, `scheme_details.json`, `fixtures/researchFixtures.test.ts`, `exploreCopy.ts` and its test, `exploreTerms.ts` and its test, `exploreFormat.ts`, `components/MonthPicker.tsx` (`monthLabel`), `fundTabs.render.test.tsx`, `ExploreFundPage.tsx`), `frontend/src/components/info/InfoPopover.tsx` (and its tests, for how a popover is opened in jsdom), `frontend/src/shell/testing.tsx`, `frontend/src/lib/format.ts` (`formatPercent`, `formatRupees`, `formatDate`), `frontend/src/features/individual-fund/fundFormat.ts` (`initialsOf`), `frontend/src/features/individual-fund/components/SectionState.tsx`. Backend contracts (read-only): `backend/app/services/explore/risk_section.py`, `manager.py` (the `TrackRecord.reason` values it sets: `since_unknown`, `tenure_not_started`, `no_price_history`, `tenure_under_1_year`, `no_category_benchmark`, `benchmark_history_short`, `benchmark_stale`), `scheme_details.py`. Mockup text: `python3 Docs/orchestration/explore-mockups/packet_ref.py S15 1`, `S18 1`, `S20 1`, `S8 5` (limited data).

## Your task queue
Write the **red tests, type-only prop files and copy additions** for three cards, in this order. You write **no component implementation**. Front end only; list the exact commands under "For Claude to run:" and finish as DONE.

1. **Copy first.** Append four NEW exported objects at the end of `exploreCopy.ts`, exactly as under "Copy" below: `exploreTermTipCopy`, `exploreRiskCopy`, `exploreManagerCopy`, `exploreSchemeFactsCopy`; one appended `it` each at the end of `exploreCopy.test.ts` pinning the whole object with `toEqual`.
2. **X4-20 risk:** prop files and tests for `TermTip`, `RiskTable`, `ValuationCard`.
3. **X4-23 fund manager:** prop files and tests for `ManagerCard` and `TrackRecord`.
4. **X4-25 scheme details:** prop files and tests for `SchemeFacts`, `ExitLoadSlabs`, `TaxText`.
5. **Mount points:** `ExploreFundPage.x4rt3.mount.test.tsx`.

## Files you may create or edit (nothing else)
Under `frontend/src/features/explore/`: `components/TermTip.props.ts` and `.test.tsx`, `RiskTable.props.ts` and `.test.tsx`, `ValuationCard.props.ts` and `.test.tsx`, `ManagerCard.props.ts` and `.test.tsx`, `TrackRecord.props.ts` and `.test.tsx`, `SchemeFacts.props.ts` and `.test.tsx`, `ExitLoadSlabs.props.ts` and `.test.tsx`, `TaxText.props.ts` and `.test.tsx`; `ExploreFundPage.x4rt3.mount.test.tsx`; `exploreCopy.ts` and `exploreCopy.test.ts` (**append only**). **No new fixture files:** the three goldens are the fixtures; every variant is built inside the test from `structuredClone` of a golden and passed through `checked(schema, value)` (H4-RT1's helper) with the X4-15 schema. Never edit another lane's test, `types.ts`, `api.ts`, `exploreTerms.ts`, `exploreFormat.ts` or a golden.

## Props (one `.props.ts` each; named exports of `components/<Name>.tsx`)
- `TermTipProps = { term: TermKey; label: string }` (wraps `InfoPopover`; `TermKey` from `../exploreTerms`).
- `RiskTableProps = { schemeId: string; planLabel: string | null }` (the risk section: fetches `getFundRisk`, renders the metric tiles, `ValuationCard` and the peers table; `planLabel` comes from the page summary).
- `ValuationCardProps = { valuation: Valuation }`.
- `ManagerCardProps = { schemeId: string; amcName: string | null }` (the section: fetches `getFundManager`, one block per manager, each with `TrackRecord`).
- `TrackRecordProps = { records: readonly TrackRecord[] }` (import the data type as `import type { TrackRecord as TrackRecordData }`).
- `SchemeFactsProps = { schemeId: string }` (the section: fetches `getSchemeDetails`, renders the facts, `ExitLoadSlabs` and `TaxText`).
- `ExitLoadSlabsProps = { exitLoad: Fact<ExitLoadValue> }`.
- `TaxTextProps = { tax: TaxReady | TaxUnavailable }`.

## Rules for every test
Exactly H4-RT1's "Rules for every test" (strings by import and `fill`, real formatters and `monthLabel`, never `exact: true` (use `name: (n: string) => n === X`), test ids as listed, loading/failure/sibling per fetching section with `expect.any(AbortSignal)`, reason sentences inside `ex-<prefix>-unavailable`, `—` never `0`, API order, colour never alone, charts as `<figure>` + `role="img"` + `<figcaption>`, no score or rank text and no `ex-score-` element, api spies, `checked` variants, no today's date). Prefixes: X4-20 `ex-risk-`, X4-23 `ex-mgr-`, X4-25 `ex-facts-`. **Here the term tips are exact:** a term tip is the button named exactly `fill(exploreTermTipCopy.open, { label })`; pressing it shows a dialog or popover whose text includes `exploreTerms[term]` exactly once.

## X4-20 risk (S15, "with plain tooltips")
Test ids: `ex-risk-card` (root), `ex-risk-provisional`, `ex-risk-small-group`, `ex-risk-twin`, `ex-risk-metric` (`data-key`), `ex-risk-metric-value`, `ex-risk-metric-hint`, `ex-risk-metric-placement`, `ex-risk-metric-reason`, `ex-risk-peers` (table), `ex-risk-peer-row` (`data-self="true"` on the first), `ex-risk-unavailable`, `ex-risk-loading`, `ex-risk-error`; `ex-risk-valuation` (root of `ValuationCard`), `ex-risk-valuation-row` (`data-key` `pe`, `pb`), `ex-risk-valuation-note`; `ex-risk-term` (`data-term`, the `TermTip` root).

| # | TermTip / RiskTable / ValuationCard state | Input | Expected |
|---|---|---|---|
| K1 | term tip | `<TermTip term="sortino" label="Sortino ratio" />` | `ex-risk-term` with `data-term="sortino"`; a button named exactly `open` filled with `Sortino ratio`; not expanded; press: `exploreTerms.sortino` shown; Escape closes it and focus returns to the button |
| K2 | every term | loop over every `TermKey` | the shown text equals `exploreTerms[key]` |
| R1 | call | golden `risk.json`, `planLabel="Direct"` | `getFundRisk(ID, AbortSignal)` |
| R2 | ready tiles | golden | ten `ex-risk-metric` in API order; labels `metricLabels[key]`, hints `metricHints[key]`; each label followed by its term tip (`term` = the metric key, `label` = `metricLabels[key]`): every mockup "ⓘ" text equals `exploreTerms` |
| R3 | values | golden | percent metrics `formatPercent(value, { digits: 1 })` except `up_capture` and `down_capture` with `{ digits: 0 }` (S15 prints `84%`, `104%`); ratio metrics `formatRatio(value)` (`r_squared` `1.00`); `max_drawdown_3y` keeps its `-` |
| R4 | placement | golden | metrics with `better` `higher` or `lower`: `ex-risk-metric-placement` = `placementBetter` with `formatPercent(pct, { digits: 0 })` (volatility: `80`); `better: "none"` (beta, r_squared): `placementMedian` with `formatRatio(category_median)` and no "Better than" |
| R5 | placement missing | variants `placement: null` with `window_shorter_than_peers`, `pool_under_minimum` | `placementReasons[reason]` |
| R6 | figure missing | variants `value: null` with each `reason` literal | value `—`, `ex-risk-metric-reason` = `metricReasons[reason]`; no placement |
| R7 | small peer group | golden (`flag: "small_peer_group"`, ranked 6) | `ex-risk-small-group` = `smallPeerGroup` with 6; `flag: "none"` gives none; `not_ranked` gives `notRanked` |
| R8 | provisional (too new) | variant `window: { ..., months_used: 30, state: "provisional" }` | `ex-risk-provisional` = `provisional` with 30 and 36; absent on the golden (`ready`) |
| R9 | too new (whole section) | `{ status: "unavailable", reason: "history_under_24_months" }` | `ex-risk-unavailable` = `unavailable.history_under_24_months`; no tile, valuation or peers |
| R10 | unavailable | `metrics_not_ready` | `unavailable.metrics_not_ready` |
| R11 | growth twin | variant `idcw_growth_twin: true` | `ex-risk-twin` = `growthTwin`; absent on the golden |
| R12 | peers table | golden | title `peersTitle`, sub `peersSub` with `Direct` (`planLabel` null gives `peersSubNoPlan`); headers `peersColumns.*`; first row `thisFund` with the fund's `volatility_3y`, `sharpe_3y`, `max_drawdown_3y` (same formats as R3); then five peer rows in API order with `name`; F7's three nulls `—` |
| R13 | not built | golden | no text `Dividend yield` (S15 draws it; no payload carries it); no peer is a link; no rank number |
| R14 | loading, failure, sibling, no score or rank | | per the rules |
| V1 | valuation ready | golden `valuation` | `valuationTitle`, `valuationSub` with `formatDate("2026-10-31")`; headers `valuationColumns.*`; rows P/E then P/B with labels `valuationRows.*`, each followed by its term tip (`pe`, `pb`); values `formatRatio(v, 1)` (`24.6`, `23.8`, `22.8`; P/B `4.1`, `3.9`); the benchmark P/B cell `—` (the payload has no index P/B); `ex-risk-valuation-note` = `categoryFunds` with 6 |
| V2 | fund P/E not shown | variant `fund.pe.value: null` | that cell `—` and a note `fundPeMissing` |
| V3 | no index P/E | variant benchmark `pe: null`, `reason: "no_index_pe"` | benchmark P/E `—`, note `noIndexPe` |
| V4 | stale, no disclosure, month not held | — | not applicable (no test) |

## X4-23 fund manager (S18)
Test ids: `ex-mgr-card` (root), `ex-mgr-person` (one per manager), `ex-mgr-name`, `ex-mgr-initials`, `ex-mgr-role`, `ex-mgr-source`, `ex-mgr-fact` (`data-key` `since`, `others`, `experience`, `education`), `ex-mgr-fact-value`, `ex-mgr-fact-note`, `ex-mgr-unavailable`, `ex-mgr-loading`, `ex-mgr-error`; `ex-mgr-track` (figure, the `TrackRecord` root), `ex-mgr-track-row` (`data-scheme-id`, `data-this-fund`, `data-years`), `ex-mgr-track-value`, `ex-mgr-track-reason`, `ex-mgr-track-clipped`.

| # | ManagerCard / TrackRecord state | Input | Expected |
|---|---|---|---|
| G1 | call | golden `manager.json`, `amcName="Meridian Mutual Fund"` | `getFundManager(ID, AbortSignal)` |
| G2 | ready | golden | two `ex-mgr-person` in API order; first: name `Asha Rao` (a heading), `ex-mgr-initials` = `initialsOf("Asha Rao")`, `ex-mgr-source` = `source` with `monthLabel("2026-10-31")`, `ex-mgr-role` = `roleLine` with `Fund Manager` and the AMC (`amcName` null gives the role alone) |
| G3 | facts | golden first manager | four facts in order with labels `facts.*`: since = `sinceValue` with `monthLabel("2025-12-08")` and `1.0`; others = `4`; experience = `dataUnavailable` (always: `total_experience` is null); education = `MBA (Finance); CFA` with note `qualificationsAsOf` and `formatDate("2026-10-31")` |
| G4 | missing education | golden second manager (`not_in_factsheet`) and a variant with `no_source` | `dataUnavailable`, no note |
| G5 | since unknown | variant `managing_since: null`, `tenure_years: null` | since `—` |
| G6 | no photo or links (Q19) | golden | no `img` in the card, no link at all, no text matching `/linkedin|photo|bio/i` (the S18 note about photos is not shown: Q1) |
| G7 | unavailable | `{ status: "unavailable", reason: "no_manager_data" }` | `ex-mgr-unavailable` = `exploreCopy.states.managerMissing` (S8 e) |
| G8 | loading, failure, sibling, no score or rank | | per the rules |
| H1 | track record | golden first manager's records | figure `ex-mgr-track`: `trackTitle`, `trackSub`; five rows in API order, label `category_label`, the first with `data-this-fund="true"` and `thisFund`; values `formatPercent(excess_pts, { digits: 1, signed: true })` (`+4.0%`, `+3.0%`); `data-years` = `tenure_years` (`null` gives no attribute); `role="img"` named `trackChartName`; figcaption `trackCaption` |
| H2 | too new and other reasons | golden rows (`no_category_benchmark`, `tenure_under_1_year`, `since_unknown`) and variants for `tenure_not_started`, `no_price_history`, `benchmark_history_short`, `benchmark_stale` | value `—`, `ex-mgr-track-reason` = `trackReasons[reason]`; an unknown reason string gives `—` only |
| H3 | clipped window | variant `window_clipped: true`, `window_start: "2023-01-02"` | `ex-mgr-track-clipped` = `clipped` with `formatDate("2023-01-02")` |
| H4 | colour never alone | golden | every non-dash value starts with `+` or `-` |
| H5 | stale, no disclosure, month not held | — | not applicable (no test) |

## X4-25 scheme details (S20)
Test ids: `ex-facts-card` (root), `ex-facts-source`, `ex-facts-asof`, `ex-facts-row` (`data-key` `launch`, `benchmark`, `minimum`, `lock_in`, `redemption`, `objective`), `ex-facts-value`, `ex-facts-unavailable`, `ex-facts-loading`, `ex-facts-error`; `ex-facts-exit` (root of `ExitLoadSlabs`), `ex-facts-exit-row`, `ex-facts-exit-effective`, `ex-facts-exit-unknown`; `ex-facts-tax` (root of `TaxText`), `ex-facts-tax-row`, `ex-facts-tax-disclaimer`, `ex-facts-tax-unavailable`.

| # | SchemeFacts / ExitLoadSlabs / TaxText state | Input | Expected |
|---|---|---|---|
| D1 | call | golden `scheme_details.json` | `getSchemeDetails(ID, AbortSignal)` |
| D2 | ready | golden | title `title`; `ex-facts-source` = `sourceKinds.sid`; `ex-facts-asof` = `asOf` with `formatDate("2026-11-30")`; six rows in order, labels `rows.*` |
| D3 | values | golden | launch `formatDate("2013-01-02")`; benchmark `Example Large Cap TRI`; minimum `minimumValue` with `formatRupees("5000.00")` and `formatRupees("500.00")`; lock-in `—` (unknown); redemption `redemptionDays` with 3; objective as sent |
| D4 | lock-in | variants known 0 and known 36 | `lockInNone`; `lockInMonths` with 36 |
| D5 | unknown facts | variant with every fact `{ state: "unknown", value: null }` | every row `—`; no `0` |
| D6 | other sources | variants `latest_source.kind` `kim`, `factsheet`, and `latest_source: null` | `sourceKinds.kim`, `.factsheet`; no `ex-facts-source` |
| D7 | not built | golden | no text `Documents` or `SID · KIM · Factsheet` (no document links in the payload); no riskometer row (the facts band shows it) |
| D8 | no disclosure (facts unavailable) | `facts: { status: "unavailable", reason: "no_source" }` and `nothing_extracted` | `ex-facts-unavailable` = `factsReasons[reason]`; no `ex-facts-exit`; `ex-facts-tax` still shown |
| D9 | loading, failure, sibling, no score or rank | | per the rules |
| X1 | exit load | golden `exit_load` | `exitTitle`; headers `exitColumns.*`; two rows: `withinYear` with `formatPercent("1.00", { digits: 2 })`, then `afterYear` with `exitNil`; `ex-facts-exit-effective` = `effective` with `formatDate("2026-04-01")` |
| X2 | slab wording | variants: days 730 then null; days 90 then null; one slab `{ days_max: null, pct: "0.00" }` | `withinYears` with 2 / `afterYears` with 2; `withinDays` with 90 / `afterDays` with 90; `anyTime` with `exitNil` |
| X3 | unknown | `{ state: "unknown", value: null }` | `ex-facts-exit-unknown` = `exitUnknown`; no row |
| T1 | tax ready (equity) | golden `tax` | `taxTitle`, `taxSub`; headers `taxColumns.*`; rows `heldUpTo` with 12 / `shortTerm`, `heldOver` with 12 / `longTerm`; `ex-facts-tax-disclaimer` = `taxDisclaimer` with `formatDate("2026-04-01")` |
| T2 | no rates shown (Q3) | golden | the tax block's text has no match for `/\d+(\.\d+)?\s?%/` and no section number |
| T3 | slab-based | variant `slab_based: true`, `long_term_after_months: null` | one row `slabBased`; disclaimer still shown |
| T4 | unavailable | `{ status: "unavailable", reason: "no_tax_rule" }` | `ex-facts-tax-unavailable` = `taxUnavailable` |
| T5 | no advice words | golden | the card's text matches none of `/\b(should|save tax|best|recommend\w*)\b/i` |
| T6 | stale, month not held | — | not applicable (no test) |

## Mount points (`ExploreFundPage.x4rt3.mount.test.tsx`)
Copy the mock and mount of `fundTabs.render.test.tsx` with **every tab `ready: true`** (tab visibility is Claude's flip at integration). Stub `fetch` by path: `/risk` `risk.json`, `/manager` `manager.json`, `/scheme-details` `scheme_details.json`, the rest as that file does. Proofs: (M1) press the tab named `exploreCopy.tabs.risk`: `#ex-fund-panel-risk` contains `ex-risk-card` and `ex-risk-valuation`; (M2) `exploreCopy.tabs.fundManager`: `#ex-fund-panel-fund-manager` contains `ex-mgr-card`; (M3) `exploreCopy.tabs.schemeDetails`: `#ex-fund-panel-scheme-details` contains `ex-facts-card`, `ex-facts-exit`, `ex-facts-tax`; (M4) the risk sub-line names the summary's plan and the manager role line names the summary's fund house (read both from the summary fixture the file uses; if the summary has no fund house field, assert the role alone and say so under drift).

## Copy (append exactly; every NEW string is owner-approved, 8 Dec)
```ts
// X4-20 term tips. NEW, drafted by Claude 8 Dec, owner-approved 8 Dec (S15 shows only the "ⓘ" mark).
export const exploreTermTipCopy = {
  open: "About {label}",
} as const;

// X4-20 risk. Mockup S15 except where marked NEW.
// NEW keys drafted by Claude 8 Dec, owner-approved 8 Dec: metricLabels/metricHints for information_ratio and r_squared, placementMedian, placementReasons, metricReasons, smallPeerGroup, notRanked, provisional, growthTwin, unavailable, peersSub pattern, peersSubNoPlan, fundPeMissing, noIndexPe, categoryFunds.
export const exploreRiskCopy = {
  metricLabels: {
    volatility_3y: "Standard deviation", sharpe_3y: "Sharpe ratio", sortino: "Sortino ratio", beta: "Beta",
    max_drawdown_3y: "Max drawdown", down_capture: "Downside capture", alpha: "Alpha", up_capture: "Upside capture",
    information_ratio: "Information ratio", r_squared: "R-squared",
  },
  metricHints: {
    volatility_3y: "Lower is steadier", sharpe_3y: "Higher is better", sortino: "Higher is better", beta: "1 = moves with market",
    max_drawdown_3y: "Smaller fall is better", down_capture: "Below 100 is better", alpha: "vs benchmark", up_capture: "Above 100 is higher",
    information_ratio: "Higher is better", r_squared: "1 = follows the benchmark closely",
  },
  placementBetter: "Better than {pct} of similar funds",
  placementMedian: "Category median {median}",
  placementReasons: {
    window_shorter_than_peers: "Not compared: this fund has a shorter record than its peers.",
    pool_under_minimum: "Too few similar funds to compare.",
  },
  metricReasons: {
    not_computable: "Could not be worked out from the prices we hold.",
    no_category_benchmark: "No benchmark for this category.",
    benchmark_history_short: "The benchmark's history is too short.",
    risk_free_series_missing: "The risk-free rate series is missing.",
  },
  smallPeerGroup: "Compared with a small group of {n} funds.",
  notRanked: "Too few similar funds to compare.",
  provisional: "Provisional: based on {used} of {months} months of prices.",
  growthTwin: "Figures are for the Growth option of this fund.",
  unavailable: {
    metrics_not_ready: "Risk figures are not ready yet.",
    history_under_24_months: "Needs at least 2 years of prices.",
  },
  peersTitle: "Against peers",
  peersSub: "3Y, {plan}",
  peersSubNoPlan: "3Y",
  peersColumns: { fund: "Fund", sd: "SD", sharpe: "Sharpe", maxDd: "Max DD" },
  thisFund: "This fund",
  valuationTitle: "Valuation",
  valuationSub: "portfolio, as of {date}",
  valuationColumns: { fund: "This fund", category: "Category", benchmark: "Benchmark" },
  valuationRows: { pe: "P/E", pb: "P/B" },
  fundPeMissing: "Not shown when we have prices for under 60% of the fund's stocks.",
  noIndexPe: "The benchmark's P/E is not available.",
  categoryFunds: "Category: average of {n} funds.",
} as const;

// X4-23 fund manager. Mockup S18 except where marked NEW.
// NEW keys drafted by Claude 8 Dec, owner-approved 8 Dec: source pattern with month, qualificationsAsOf, thisFund, trackChartName, trackReasons, clipped.
export const exploreManagerCopy = {
  source: "from factsheets, {month}",
  roleLine: "{role}, {amc}",
  facts: { since: "Managing this fund since", others: "Other funds managed", experience: "Total experience", education: "Education, past firms" },
  sinceValue: "{month} ({years} yrs)",
  dataUnavailable: "Data unavailable",
  qualificationsAsOf: "as of {date}",
  trackTitle: "Track record during tenure",
  trackSub: "vs benchmark, annualised",
  thisFund: "This fund",
  trackChartName: "Return above or below the benchmark on each fund this manager runs",
  trackCaption: "Bar = years managed on each fund.",
  trackReasons: {
    since_unknown: "Start date not known.",
    tenure_not_started: "Not started yet.",
    no_price_history: "No price history for this period.",
    tenure_under_1_year: "Under a year: no return shown.",
    no_category_benchmark: "No benchmark for this category.",
    benchmark_history_short: "The benchmark's history is too short.",
    benchmark_stale: "The benchmark's prices are out of date.",
  },
  clipped: "Measured from {date}, when our price history starts.",
} as const;

// X4-25 scheme details. Mockup S20 except where marked NEW.
// NEW keys drafted by Claude 8 Dec, owner-approved 8 Dec: asOf, sourceKinds.kim/factsheet, lockInMonths, factsReasons, withinYears, withinDays, afterYears, afterDays, anyTime, effective, exitUnknown, slabBased, taxUnavailable.
export const exploreSchemeFactsCopy = {
  title: "Scheme details",
  sourceKinds: { sid: "source: scheme information document", kim: "source: key information memorandum", factsheet: "source: factsheet" },
  asOf: "as of {date}",
  rows: { launch: "Launch date", benchmark: "Benchmark", minimum: "Min. lumpsum / SIP", lock_in: "Lock-in", redemption: "Redemption paid in", objective: "Objective" },
  minimumValue: "{lumpsum} / {sip}",
  lockInNone: "None",
  lockInMonths: "{n} months",
  redemptionDays: "{n} working days",
  factsReasons: {
    no_source: "We do not hold this fund's scheme documents yet.",
    nothing_extracted: "We could not read the facts from this fund's documents.",
  },
  exitTitle: "Exit load",
  exitColumns: { redeemed: "Redeemed", load: "Load" },
  withinYear: "Within 1 year",
  withinYears: "Within {n} years",
  withinDays: "Within {n} days",
  afterYear: "After 1 year",
  afterYears: "After {n} years",
  afterDays: "After {n} days",
  anyTime: "Any time",
  exitNil: "Nil",
  effective: "Effective from {date}",
  exitUnknown: "Exit load not in the documents we hold.",
  taxTitle: "Taxation",
  taxSub: "general; rates by holding period",
  taxColumns: { held: "Held", treatment: "Treatment" },
  heldUpTo: "Up to {n} months",
  heldOver: "Over {n} months",
  shortTerm: "Short term, as per current rules",
  longTerm: "Long term, as per current rules",
  slabBased: "Taxed at your income-tax slab rate, whatever the holding period.",
  taxDisclaimer: "Tax depends on your situation. Consult a tax adviser. Rules as of {date}.",
  taxUnavailable: "Tax rules for this kind of fund are not in our table yet.",
} as const;
```
In the report, list mockup and NEW strings separately.

## Decisions already made (so you do not stop to ask)
- **Copy lives in new exports;** existing keys (`exploreCopy.states.managerMissing`, `exploreCopy.tabs.*`) are imported, never copied. `exploreTerms` texts are owner-approved (8 Dec) and are only read.
- **Slab wording:** a `days_max` that is a whole multiple of 365 is written in years (`365` one year, `730` two), any other number in days; the last slab (`days_max: null`) mirrors the previous row's wording with "After"; a single open slab is "Any time". Load `0` is `Nil`; other loads `formatPercent(pct, { digits: 2 })` (S20 prints `1%`; formatter digits win so that `0.50` is not shown as `1%`).
- **Deviations from S15:** one placement wording for every metric with a direction (S15 mixes "Lower than category", "Fell less than category", "Slightly less volatile"; the payload gives a percentile, and one sentence keeps the words neutral and testable); beta and R-squared, which have no better direction, show the category median; Information ratio and R-squared are added (the payload carries them); "Dividend yield" is dropped (no payload).
- **"Rules as of"** is the rule table's `effective_from` (the CA's dated table), not today's date.
- **Formatters:** import `formatRatio` from `../exploreFormat` (it is on `batch/x4`); any name that differs from this file goes under drift.
- Tokens only; no literal colour. No test may use today's date.
- **Q1 decided (owner 8 Dec), S18's photo and LinkedIn note:** dropped (Q19: no photo, LinkedIn or bio; the note promises a feature we do not build). G6 asserts it is absent.
- **Q2 decided (owner 8 Dec):** one placement sentence for every risk metric with a direction, as written (R4).
- **Q3 decided (owner 8 Dec), tax rates:** none shown, as S20 ("as per current rules"); T2 stands.
- **Q4 decided (owner 8 Dec):** every NEW string in this file is approved as written, including the term-tip button name "About {label}".

## Report
End with the CODEX REPORT block (DONE / PARTIAL / BLOCKED; "For Claude to run:" with the commands below and the expected failure ("every component and mount test fails because the component files do not exist; the copy tests pass"); "Decisions"; strings added (mockup and NEW separately); drift found). `git status: unavailable in sandbox, Claude runs it` if so; the encoding check `git diff | grep -n "Ã¢\|â‚¬\|â€"` (or a file search) prints nothing. A missing document or a wrong path is yours to work around and report.

For Claude to run (after the work):
- `export MSYS_NO_PATHCONV=1; wsl.exe -d Ubuntu -- bash "/mnt/c/Users/Dell/Desktop/MVP v1/wt/docs/Docs/orchestration/wave-fe-check.sh" ex-x4-rt3 test src/features/explore/exploreCopy.test.ts` (expected green), then the same with `src/features/explore/ExploreFundPage.x4rt3.mount.test.tsx src/features/explore/components/TermTip.test.tsx src/features/explore/components/RiskTable.test.tsx src/features/explore/components/ValuationCard.test.tsx src/features/explore/components/ManagerCard.test.tsx src/features/explore/components/TrackRecord.test.tsx src/features/explore/components/SchemeFacts.test.tsx src/features/explore/components/ExitLoadSlabs.test.tsx src/features/explore/components/TaxText.test.tsx` (expected: red only for the missing components), then `ex-x4-rt3 types` (expected: only missing-module errors).
- `git -C C:/Users/Dell/lanes/unifolio-explore-x4-rt3 status --short` shows only the files listed above.

**Before dispatch (Claude):** (a) cut the lane: `git -C C:/Users/Dell/lanes/unifolio-explore-x4 worktree add C:/Users/Dell/lanes/unifolio-explore-x4-rt3 -b batch/x4-rt3 batch/x4`; (b) the lane `ex-x4-rt3` in `wave-fe-check.sh` and the four formatters are already in place (8 Dec); (c) **build order for Antigravity:** X4-20 ships `TermTip` before X4-19, X4-21 and X4-22 integrate (their term-tip rows need it); (d) at merge keep every side of `exploreCopy.ts` and `exploreCopy.test.ts`; (e) propagate this file (commit in wt/docs, copy to the candidate, merge candidate into `batch/x4`) before cutting the lane.
