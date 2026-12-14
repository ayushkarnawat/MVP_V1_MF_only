# Explore X4: Research Depth (release 4)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax. Read `2026-12-07-explore-master-plan.md` and `2026-12-07-explore-antigravity-packet-standard.md`. X0's history and facts, X1's fund page and X2's metrics table must be on the release candidate. Backend merges first; each tab's packet starts after its endpoint's golden payload exists.

**Goal:** Turn the fund page into the brief's nine tabs: Overview with report card and "what changed", Portfolio (holdings tracker with a month picker, sectors and rotation over 12, 24 and 36 months, allocation), Performance (rolling returns, 10-year, NAV range), Risk (Sortino, alpha, capture, valuation with plain tooltips), AUM and Flows, Expenses, Fund Manager, News, Scheme Details; plus the score card and methodology page, built and switched off.

**Architecture:** One shared metric library `services/metrics/` written test-first on Pratik's section 5 (Scorer V2 reuses it unchanged). Three monthly valuation tables. Each tab has its own endpoint reading existing tables, X0's history and facts tables, and the metrics table. A tab appears when its data is ready (`fundTabs.ts`, X1-13); a section that cannot compute shows its stated reason.

**Spec:** Explore plan v4: 0F (history, scheme facts, manager, news, AUM and flows, historical data selection, layered pages), 0G (release 4), 7 (the Phase 4 and 5 endpoints), 12.3; "Built in Explore for Scorer V2" in 13; the Scorer V2 decisions file and `Docs/Scorer-V2/` spec PDF (sections 5, 8, 9.4; tests T1 to T6). Mockups: S11 (superseded by S25; the rest of S25), S12, S13, S14, S15, S16, S17, S18, S19, S20, S23 (month picker), S8.

## Global Constraints

Master plan constraints apply. Specific to X4: no AI-written text (Q22: rules, not AI); report-card tags are neutral fixed words from percentile bands within the category, with "how tags are set"; every term has an "i" (`InfoPopover`) with one plain line; colour always with a sign or arrow; flows are always labelled "estimate"; tax text comes from the CA's dated rule table; the metric library uses the 91-day T-bill series (debt W6) and computed P/E only; the score card renders only when `explore.score_visible` is on and never shows v1; the PDF report and "Ask" are out; fund managers: no photo, LinkedIn or bio (Q19).

## Review Focus

A fund with 4 months of holdings asked for 36 ("History from Oct 2026", months greyed with the reason); a month we do not hold in the picker; a fund house that renamed a sector (the normaliser); a fund with under 36 months of prices in a risk window (provisional or unavailable, never a number from too few points); a fund with no manager rows; P/E coverage under 60% (no fund P/E, stated); IDCW and bonus funds on the score card (Growth twin's score, labelled).

## Tasks

| # | Task | Worker | Size |
|---|---|---|---|
| X4-1 | Shared metric library, test-first (**Opus review**) | Codex-BE | L |
| X4-2 | Valuation tables: migration and models | Codex-BE | S |
| X4-3 | Monthly P/E: stock backfill, fund (computed only), index and the Multi Cap blend | Codex-BE | L |
| X4-4 | Holdings changes and the month list | Codex-BE | M |
| X4-5 | Sectors, rotation and allocation | Codex-BE | M |
| X4-6 | Rolling stats, 10-year and NAV range | Codex-BE | M |
| X4-7 | Risk section | Codex-BE | M |
| X4-8 | Report card, numbers with context, what changed | Codex-BE | M |
| X4-9 | Expenses | Codex-BE | S |
| X4-10 | AUM and flows | Codex-BE | M |
| X4-11 | Manager | Codex-BE | M |
| X4-12 | News and updates | Codex-BE | M |
| X4-13 | Scheme details; exit-load readers switch to `scheme_facts` | Codex-BE | M |
| X4-14 | Score card data and methodology page text | Codex-BE and Claude | M |
| X4-15 | Front-end foundation: tabs on, month picker, terms, api, fixtures | Codex-FE | L |
| X4-16 to X4-26 | Antigravity cards (table below) | Antigravity | 11 cards |
| X4-27 | Integration gate and carry-over list | Claude | S |

## Backend tasks (Codex)

### Task X4-1: Shared metric library (Opus review)
**Files:** Create `backend/app/services/metrics/__init__.py`, `library.py`; Test `backend/tests/services/metrics/test_library.py` with the fixtures of Pratik's tests T1 to T6 and the section 9.4 example. Claude pastes the section 5 formulas and T1 to T6 into the handoff (the formulas are not restated here; the spec PDF wins).
**Interfaces (all `Decimal`, `None` when data is insufficient, never `float`):** `rolling_returns(prices: Sequence[tuple[date, Decimal]], h_months: int) -> list[Decimal]`; `weighted_median(values: Sequence[Decimal], weights: Sequence[Decimal]) -> Decimal`; `hit_rate(fund: Sequence[Decimal], bench: Sequence[Decimal]) -> Decimal`; `capture(fund, bench, direction: Literal["up", "down"]) -> Decimal | None` (monthly geometric means as in section 5.3); `information_ratio(fund, bench) -> Decimal | None`; `sortino(returns: Sequence[Decimal], rf: Sequence[Decimal]) -> Decimal | None`; `alpha(fund, bench, rf) -> Decimal | None`; `beta(fund, bench) -> Decimal | None`; `r_squared(fund, bench) -> Decimal | None`; `max_drawdown(prices) -> Decimal`; `percentile_average_rank(values: Sequence[Decimal], x: Decimal) -> Decimal` (average-rank ties).
- [ ] **Step 1: red tests.** One test per function and per T1 to T6 case with the spec's exact expected values; `test_example_9_4_reproduces_nippon_77_7_and_dsp_84_2` once the score weights exist in X4-14 (marked there); `test_insufficient_data_returns_none`; `test_no_float_anywhere` (the no-float guard extended to `services/metrics/`). **Steps 2 to 5:** run, implement, pass, commit. Opus reviews this module once, against the spec.

### Task X4-2: Valuation tables
**Files:** Create `<unnumbered>_x4_valuation_tables.py`; models in `models/reference.py`; Test round trip.
**Interfaces:** `stock_valuation_monthly(isin, month, pe, source)`, `fund_pe_monthly(scheme_id, month, pe, coverage_pct, basis)` (computed only), `index_pe_monthly(index_key, month, pe, source)`; unique keys `(isin, month)`, `(scheme_id, month)`, `(index_key, month)`. **Step 1:** `test_round_trip`; `test_unique_keys`. Steps 2 to 5 as usual.

### Task X4-3: Monthly P/E
**Files:** Create `backend/app/services/explore/valuation.py`, `backend/scripts/backfill_stock_pe.py`, `backend/scripts/jobs/valuation_monthly.py`; `job_catalog.py` (job `valuation-monthly`, monthly), `crontab.leapswitch`; Test `backend/tests/services/explore/test_valuation.py`.
**Interfaces:** `fund_pe(holdings: Sequence[HoldingRow], stock_pe: Mapping[str, Decimal]) -> tuple[Decimal | None, Decimal]` (P/E and coverage percent; coverage under 60% returns `None`; loss-making companies excluded); `multicap_blend_pe(nifty100: Decimal, midcap150: Decimal, smallcap250: Decimal) -> Decimal` (50:25:25 blend of its three parts, since NSE publishes none); the backfill reads NSE's daily P/E archive from month-ends; index P/E for the five published indices plus the blend.
- [ ] **Step 1: red tests.** `test_fund_pe_weighted_and_excludes_loss_makers`; `test_coverage_under_60_returns_none`; `test_multicap_blend_equals_hand_calc`; `test_backfill_dry_run_writes_nothing`; `test_never_uses_factsheet_pe`. Steps 2 to 5 as usual.

### Tasks X4-4 to X4-13: Endpoints
Each: `Files:` `backend/app/services/explore/<name>.py`, router extension, test file `backend/tests/services/explore/test_<name>.py` and `backend/tests/api/test_explore_<name>.py`, golden `backend/tests/golden/explore/<name>.json`. Every endpoint has a mount test (401 not 404), `status: unavailable` with a reason, no float, and a golden. Read months through `holdings_for_month` (X0-3).

| Task | Endpoint and function | Red tests (names) |
|---|---|---|
| X4-4 | `GET /explore/funds/{id}/holdings-changes?month=`; `holdings_changes(db, scheme_id: UUID, month: date) -> ChangesResult` (calls `disclosure_diff.py`: New, Exited, Increased, Decreased at 0.25%, highlights at 1%, thresholds from Admin Settings); `GET /explore/funds/{id}/months -> list[MonthRef]` | `test_diff_equals_xray_function`; `test_month_from_history_table`; `test_missing_month_reason`; `test_history_from_label` |
| X4-5 | `GET /explore/funds/{id}/sectors?months=12\|24\|36`; `sector_history(db, scheme_id, months: int) -> SectorHistory` using `canonical_sector`; asset mix and market-cap split; rotation vs category | `test_sectors_canonical_names`; `test_months_limited_to_what_we_hold`; `test_rotation_vs_category`; `test_renamed_sector_unbroken` |
| X4-6 | `GET /explore/funds/{id}/rolling-stats?window=`; `rolling_stats(db, scheme_id, window_months: int) -> RollingStats` (average, best, worst, median, share positive, share beating the benchmark) using the library; 10-year return; NAV range | `test_rolling_stats_use_library`; `test_window_longer_than_history_unavailable`; `test_ten_year_return_only_with_ten_years`; `test_benchmark_from_category_map` |
| X4-7 | `GET /explore/funds/{id}/risk`; `risk_section(db, scheme_id) -> RiskSection` (Sortino, alpha, beta, R², capture, information ratio, max drawdown; each placed against the category by `percentile_average_rank`; valuation P/E and P/B figures with basis, display only) | `test_each_number_has_category_placement`; `test_under_36_months_marks_provisional_or_unavailable`; `test_uses_tbill_series_not_typed_rate`; `test_peer_flag_respected` |
| X4-8 | extends `overview` (X1-10): `report_card(db, scheme_id) -> ReportCard` (tags for Returns, Consistency, Risk, Cost, Fund size, Manager from percentile bands in the category, neutral fixed words); `numbers_with_context` ("Sharpe 1.12 · better than 75% of similar funds"); `what_changed(db, scheme_id, month) -> list[ChangeLine]` from the diff engine plus our facts (manager, cost, exit load) | `test_tags_from_percentile_bands`; `test_words_are_from_fixed_list`; `test_no_card_when_pool_under_six`; `test_what_changed_lists_manager_change` |
| X4-9 | `GET /explore/funds/{id}/expense-history`; `expense_history(db, scheme_id) -> ExpenseHistory` (Direct and Regular, history, category median, long-run effect on Rs 10,000) | `test_direct_and_regular_series`; `test_category_median_present`; `test_long_run_effect_decimal`; `test_history_starts_aug_2026_label` |
| X4-10 | `GET /explore/funds/{id}/aum-flows`; `aum_flows(db, scheme_id) -> AumFlows` (monthly AUM from the monthly disclosure where it states net assets, else AMFI quarterly; flow = AUM change minus last month's AUM times the fund's return; every flow `estimate: true`) | `test_flow_formula`; `test_flows_always_labelled_estimate`; `test_quarterly_fallback_labelled`; `test_no_aum_unavailable` |
| X4-11 | `GET /explore/funds/{id}/manager`; `manager_section(db, scheme_id) -> ManagerSection` (name, role, since, tenure vs total experience, other funds managed with return vs benchmark during each tenure, qualifications from `scheme_facts`) | `test_tenure_computed`; `test_other_funds_return_vs_benchmark`; `test_no_manager_rows_reason`; `test_no_photo_or_social_fields` |
| X4-12 | `GET /explore/funds/{id}/updates?kind=`; `fund_updates(db, scheme_id, kind: str \| None) -> list[UpdateItem]` (news from GDELT matched to the fund name or its house plus manager, kept 12 months for fund-tagged items instead of 14 days; our updates (manager, exit-load or cost change, big portfolio move, new month published); official notices, source-linked) | `test_fund_matcher_by_name`; `test_fund_tagged_retention_12_months`; `test_kind_filter`; `test_official_items_marked` |
| X4-13 | `GET /explore/funds/{id}/scheme-details`; `scheme_details(db, scheme_id) -> SchemeDetails` from `scheme_facts` plus tax text from the CA's dated rule table (`services/tax/classes.py`); then What-If and Tax read exit load from `scheme_facts` instead of the by-hand list | `test_facts_with_source_and_date`; `test_tax_text_from_rule_table`; `test_whatif_reads_scheme_facts_exit_load`; `test_missing_facts_reason` |

### Task X4-14: Score card data and methodology text
**Files:** Create `backend/app/services/explore/score_card.py`; extend router (`GET /explore/funds/{id}/score`); Test + golden built from Pratik's section 9.4 example as fixture data; the methodology page draft by Claude at `backend/app/content/explore_score_methodology.md` (owner approves any new sentence).
**Interfaces:** `score_card(db, scheme_id: UUID) -> ScoreCard | Unavailable` reading the latest PUBLISHED `fund_score_v2` row; payload carries the score, band (Excellent, Good, Average, Below Average, Weak), the seven component bars, flags and `state` one of `ready, provisional, small_peer_group, data_incomplete, held, not_scored` (with a reason code: out of scope, fewer than 6 funds in this group, plan type unknown) and `idcw_growth_twin: true` for IDCW. Returns `{"status": "unavailable", "reason": "score_off"}` while `explore.score_visible` is false.
- [ ] **Step 1: red tests.** `test_off_by_default`; `test_every_state_payload` (one per state, from the fixture); `test_example_9_4_nippon_77_7_good_rank_2_and_dsp_84_2_excellent` (pins the library test left open in X4-1); `test_idcw_reads_growth_twin`; `test_not_scored_reason_text_keys`. Steps 2 to 5 as usual.

## Front-end foundation (Codex)

### Task X4-15: Tabs on, month picker, terms, api and fixtures
**Files:** `features/explore/fundTabs.ts` (flip `ready` per tab as each endpoint lands), `components/MonthPicker.tsx`, `exploreTerms.ts` (one plain line per term for every `InfoPopover`), `api.ts` methods and types for the ten endpoints, fixtures copied from the goldens with the schema guard, tests.
**Interfaces:** `MonthPicker({ months: MonthRef[], value, onChange })` greys months we do not hold with the reason; `exploreTerms: Record<TermKey, string>` (Sortino, alpha, beta, R², capture, information ratio, max drawdown, P/E, P/B, expense ratio, AUM, flows, NAV, tracking).
- [ ] **Step 1: red tests.** `MonthPicker.test.tsx` (greyed months, keyboard, aria); `exploreTerms.test.ts` (every term present, one sentence each, no banned words); `fundTabs.test.ts` (a tab with `ready: false` is not rendered); schema guard; `check_wire.py` clean. Steps 2 to 5 as usual.

## Antigravity packet cards

Common as X1 (folder `C:\Users\Dell\ag-explore-x4-<lane>`, branch `ag/x4-<lane>`). Each tab is rendered only when `fundTabs` marks it ready; each section loads and fails on its own; every number shows its category placement where the mockup does.

| Card | Mockups | Builds (under `features/explore/components/`) | Test id prefix |
|---|---|---|---|
| X4-16 Overview extras | S25 (report card, numbers with context, what changed, in simple words), S11 where S25 is silent | `ReportCard.tsx`, `ContextNumber.tsx`, `WhatChangedStrip.tsx`, `InSimpleWords.tsx` | `ex-ov-` |
| X4-17 Holdings tracker | S12, S23 (month picker), S8 | `HoldingsTracker.tsx`, `ChangeBadge.tsx` | `ex-track-` |
| X4-18 Allocation and sectors | S13 | `AllocationCard.tsx`, `SectorRotation.tsx` | `ex-sector-` |
| X4-19 Performance remainder | S14 (rolling returns, NAV range, 10-year; the calculator is X1-18) | `RollingStatsCard.tsx`, `NavRangeChart.tsx` | `ex-perf-` |
| X4-20 Risk | S15 | `RiskTable.tsx`, `ValuationCard.tsx`, `TermTip.tsx` | `ex-risk-` |
| X4-21 AUM and flows | S16 | `AumChart.tsx`, `FlowsChart.tsx` | `ex-aum-` |
| X4-22 Expenses | S17 | `ExpenseHistory.tsx`, `LongRunEffect.tsx` | `ex-exp-` |
| X4-23 Fund manager | S18 | `ManagerCard.tsx`, `TrackRecord.tsx` | `ex-mgr-` |
| X4-24 News | S19 | `UpdatesList.tsx`, `UpdateFilters.tsx` | `ex-news-` |
| X4-25 Scheme details | S20 | `SchemeFacts.tsx`, `ExitLoadSlabs.tsx`, `TaxText.tsx` | `ex-facts-` |
| X4-26 Score card and methodology | mockup source: the Scorer V2 build plan page screens (`Docs/Scorer-V2/2026-12-01-scorer-v2-reconciliation-and-build-plan.html`); Task M2 extends `extract.py` to that page, or the owner approves a composition from S25's report-card style before the packet is written | `ScoreCard.tsx` (seven bars and every state), `MethodologyPage.tsx` (route `/explore/methodology`), `BandChip` reuse from X2-19; render nothing while the flag is off | `ex-score-` |

Acceptance beyond the standard: every mockup tooltip text equals `exploreTerms`; every chart gets a plain-words caption; colour never alone; states from fixtures for: ready, too new, no disclosure, unavailable, stale, month not held.

### Task X4-27: Integration gate and carry-over list (Claude; nothing is deployed per wave)
- [ ] **Step 1: integration gate on the developer machine, before this wave merges into `batch/explore-candidate`:** T1 to T6 and the section 9.4 example pass; every tab shows data or a stated reason from fixtures for a held and a never-held fund; the month picker greys months we do not hold; the fidelity gate on every card; the owner approves the screenshots and any new string; the whole-release Sonnet review. The score stays off: turning it on is Scorer V2's release and the owner's sign-off, with counsel before the commercial launch.
- [ ] **Step 2: merge.** `--no-ff` into `batch/explore-candidate`; number this wave's migrations from `mf-migration-ledger.md` and check each is additive; run the affected back-end and front-end sets, `npx tsc -b`, `npx oxlint`, `npm run build` and the guards; Sonnet whole-branch review; record in `decisions.md`, `session.md` and the ledger.
- [ ] **Step 3: carried to the one combined staging guide (master plan Task M4, written only when the owner asks; the manager's Claude runs it on the LeapSwitch VM behind `ls-redesign` after everything is built):** migrations before code; crontab for `valuation-monthly` (diff, then yes); the stock P/E backfill dry run, then commit; start the 36-month holdings backfill per house (dry run, commit, undo available); P/E coverage counts; the Postgres-only tests.

## Self-review record

| Check | Result |
|---|---|
| Spec coverage (0G release 4, sections 5 to 8 of the brief via 0C, library, P/E, score card) | each has a task; the PDF report and Ask are out by decision |
| Type consistency (`HoldingRow`, `MonthRef`, `SchemeFacts` from X0; `PeerFlag`, `BenchmarkRef` from X2) | consistent |
| Review Focus tests present | X4-3, X4-4, X4-5, X4-7, X4-11, X4-14 |
| Proportion | signatures and test names; one table for the ten endpoints |
