# Explore X1: Search, Open Any Fund, Fit With Your Portfolio (release 1)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax. Read `2026-12-07-explore-master-plan.md` (task cycle, constraints, Review Focus, open items), then `2026-12-07-explore-antigravity-packet-standard.md` before writing any packet. Backend merges first so Antigravity builds against real payloads.

**Goal:** A signed-in user opens "Explore" in the sidebar, searches every live fund (funds, fund houses, managers, stocks), opens any fund on the Explore fund page (Overview, Portfolio, Performance and Risk first), plays with the SIP and lumpsum calculator, sees "You already hold this fund" or how the fund fits their portfolio.

**Architecture:** Schemes gain a normalised `option_kind`, `family_key` and `search_key` (one writer: the scheme-master job). `services/explore/` holds search, the held set, the fit formula and the overview facts. The existing fund page serves the not-held fund through a "not held" branch in `summary.py` and a frame mode in `FundPageFrame.tsx`. J1 keeps today's price for every live fund so unheld funds are not stale. Explore settings and flags register through the Admin hooks.

**Tech Stack:** as the master plan.

**Spec:** Explore plan v4: 0F (calculator, fund page layering), 0G (release 1), 7 (E1 to E7, E9), 10, 11A (variants), 12.1 to 12.6. Mockups: S1 (regions only: search banner, portfolio section, learn links; replaced by S26 in X2), S1b, S2, S22, S9 a, e, f (d is the compare page, X3), S4, S4b, S25, S24, S10 (switch), S8.

## Global Constraints

Master plan "Global Constraints" apply. Specific to X1: tabs appear when their data is ready (Q17 A; open item OD-1 in the master plan), so X1 shows Overview, Portfolio, Performance and Risk only and the tab strip is driven by one descriptor (`fundTabs.ts`) with a `ready` flag per tab, which makes OD-1 a one-line change; Overview's report card and "what changed" are hidden until X2 and X4 (OD-2); scores and ranks are not shown; the top-bar search stays the read-only "Ask Mira" box (its test locks it; wiring is a later decision); no change to any held-fund number.

## Review Focus

Master plan items 1, 2, 4 and 5 are owned here: X1-14 and X1-17 (held versus not held versus held by another member), X1-5 and X1-15 (search inputs), X1-6 and X1-19 (no portfolio, no look-through), X1-4 and X1-17 (under 3 years of prices). Added: **two funds with one family** (a Direct Growth and a Regular IDCW of the same scheme) collapse to one row showing the variant of the user's chosen plan (X1-2, X1-5).

## Tasks

| # | Task | Worker | Size |
|---|---|---|---|
| X1-1 | Migration: `option_kind`, `family_key`, `search_key` on schemes, with backfill | Codex-BE | S |
| X1-2 | One name normaliser, option kind and family key | Codex-BE | M |
| X1-3 | The held set (household), measured first | Codex-BE | M |
| X1-4 | Fund page: the not-held branch in `summary.py` | Codex-BE | M |
| X1-5 | `GET /explore/search` with fund house, manager and stock groups | Codex-BE | L |
| X1-6 | `GET /explore/funds/{id}/portfolio-fit` (E7) | Codex-BE | M |
| X1-7 | J1 price top-up and depth-based freshness | Codex-BE | M |
| X1-8 | One-off price gap repair (script and run) | Codex-BE, Claude runs | S |
| X1-9 | Register Explore settings and flags | Codex-BE | S |
| X1-10 | `GET /explore/funds/{id}/overview` (facts only) | Codex-BE | S |
| X1-11 | `GET /explore/funds/{id}/calc-series` | Codex-BE | S |
| X1-12 | Shell: Explore row, routes, paths, registry test | Codex-FE (both reviewers) | M |
| X1-13 | Front-end foundation: api, types, copy, format, hooks, combobox, empty state, replay engine | Codex-FE | L |
| X1-14 | Fund page frame mode and the two `selectedMember` fixes | Codex-FE | M |
| X1-15 | Search box and dropdown (S2, S22, S9 a d e f) | Antigravity | L |
| X1-16 | Explore home, with and without portfolio (S1 regions, S1b) | Antigravity | M |
| X1-17 | Fund page header, tab strip, Overview (S4, S25) | Antigravity | L |
| X1-18 | Performance tab and the calculator (S24) | Antigravity | L |
| X1-19 | Fit card, locked state, permanent portfolio section (S4b) | Antigravity | M |
| X1-20 | Plan and option switch (S10, the switch) | Antigravity | S |
| X1-21 | Shared states as used in X1 (S8) | Antigravity | S |
| X1-22 | Integration gate and carry-over list | Claude | S |

## Backend tasks (Codex)

### Task X1-1: Migration for `option_kind`, `family_key`, `search_key`
**Files:** Create `<unnumbered>_x1_scheme_search_columns.py`; Modify `backend/app/models/reference.py` (`Scheme`), `backend/scripts/jobs/refresh_scheme_master_daily.py` (fills the three columns for new and changed rows); Create `backend/scripts/backfill_scheme_search_columns.py`. Test `backend/tests/test_migrations.py`, `backend/tests/scripts/test_backfill_scheme_search_columns.py`.
**Interfaces:** Produces nullable columns `schemes.option_kind` (String, one of `growth, idcw_payout, idcw_reinvest, bonus, other`), `schemes.family_key`, `schemes.search_key`, each indexed (`family_key`, and a prefix-friendly index on `search_key`); Postgres only: `pg_trgm` index on `search_key` behind a dialect guard.
- [ ] **Step 1: red tests.** Migration round trip on SQLite; `test_backfill_fills_all_live_rows`; `test_backfill_is_idempotent`; `test_scheme_master_job_fills_columns_for_a_new_scheme`.
- [ ] **Steps 2 to 5:** run, implement, pass, commit. Postgres trigram test goes to the ledger's Postgres-only list.

### Task X1-2: One name normaliser, option kind, family key
**Files:** Create `backend/app/services/explore/__init__.py`, `normalise.py`; Test `backend/tests/services/explore/test_normalise.py`. First read the family search's normaliser behind `GET /household/search-index` (M3) and **extend that one if it exists**; do not add a ninth name-cleaning function. Record the finding in the task report.
**Interfaces:** Produces `normalise_name(raw: str) -> str` (lower case; "&" to "and"; punctuation and brackets removed; spaces collapsed; noise words fund, scheme, plan, option removed; synonyms dir to direct, reg to regular, idcw to dividend, cumulative to growth); `base_name(scheme_name: str) -> str` (plan and option words removed); `option_kind(scheme_name: str, option_text: str | None) -> OptionKind`; `family_key(amc_key: str, base: str) -> str`; `search_key(scheme_name: str, amc_name: str) -> str` (normalised name plus the fund house brand).
- [ ] **Step 1: red tests.** One parametrized test per helper with at least 30 real spellings from the staging scheme list (committed as `fixtures/scheme_names.csv`): `test_idcw_spellings` ("Dividend Payout", "IDCW Payout", "Income Distribution cum Capital Withdrawal" all give `idcw_payout`); `test_growth_and_cumulative`; `test_bonus`; `test_direct_regular_synonyms`; `test_family_groups_direct_and_regular_growth_and_idcw`; `test_search_key_has_brand`; `test_extended_function_keeps_family_search_results_unchanged` (if the M3 normaliser was extended).
- [ ] **Steps 2 to 5:** run, implement, pass, commit.

### Task X1-3: The held set
**Files:** Create `backend/app/services/explore/held.py`; Test `backend/tests/services/explore/test_held.py`.
**Interfaces:** Produces `held_scheme_ids(db: Session, user_id: UUID) -> frozenset[UUID]` (distinct schemes with a positive net unit balance across the household's folios); `held_by(db: Session, user_id: UUID, scheme_ids: Collection[UUID]) -> dict[UUID, list[str]]` (member display names holding each fund, for "Held by Asha").
- [ ] **Step 1: measure first (not a test).** On the staging copy (read-only), time `held_scheme_ids` against `compute_holdings` for one large household; record both numbers in the task report. Target: under 50 ms. If the SQL set is slower or wrong, fall back to reading the held ids from the stored look-through section (lags a fresh import) and say so.
- [ ] **Step 2: red tests.** `test_held_equals_compute_holdings_on_ten_synthetic_households`; `test_fully_redeemed_fund_is_not_held`; `test_held_by_lists_members`; `test_household_with_no_transactions_is_empty`.
- [ ] **Steps 3 to 5:** run, implement, pass, commit.

### Task X1-4: Fund page, the not-held branch
**Files:** Modify `backend/app/services/fund_page/summary.py` (line 103 area), `backend/app/services/fund_page/score.py`, `backend/app/api/fund_page.py` (the `score` route only: `response_model=ScoreResponse | Unavailable`, and `build_score`'s return annotation; added 7 Dec after Codex-1's report). **No change to `schemas.py`:** `SummaryResponse` already has `held: bool`, nullable tiles and nullable `expense_ratio`, and `Unavailable(status, reason)` already exists; Test `backend/tests/services/fund_page/test_summary_not_held.py`; golden `backend/tests/golden/fund_page/summary_not_held.json`; rewrite the existing test that asserts the 404.
**Interfaces:** `summary` for a fund nobody in the household holds returns the scheme header, `held: false`, empty personal tiles, expense ratio from the latest cost row, price from the stored table (no live price fetch); a fund held by another member keeps the existing member-scoped shape. `score` for a not-held fund returns `{"status": "unavailable", "reason": "score_off"}` and never writes (no commit on a GET).
- [ ] **Step 1: red tests.** `test_not_held_fund_returns_header_not_404`; `test_expense_ratio_present_for_not_held`; `test_no_live_price_fetch_for_not_held` (patch the fetcher, assert not called); `test_score_for_not_held_does_not_commit`; `test_held_by_other_member_shape_unchanged` (golden).
- [ ] **Steps 2 to 5:** run, implement, pass, commit. Claude runs the 35 existing fund-page golden tests; none may change. **Decided 7 Dec:** a not-held summary returns `held: false`, `held_by_other_members: []`, every personal tile and detail `null` (folios `[]`), and `expense_ratio` `null` when there is no cost row (null already means "not available"; no new field or reason code); the "too new for returns" state belongs to the returns sections (Task X1-10), not to the summary.

### Task X1-5: `GET /explore/search`
**Files:** Create `backend/app/services/explore/search.py`, `backend/app/api/explore_search.py` (a sub-router; add one `include_router` line to the existing skeleton `backend/app/api/explore.py`, which is already mounted in `app/main.py`), `backend/app/services/explore/schemas.py`; Test `backend/tests/api/test_explore_search.py`, `backend/tests/services/explore/test_search.py`; golden `backend/tests/golden/explore/search.json`.
**Interfaces:** Produces `search_funds(db: Session, user_id: UUID, q: str, limit: int = 8) -> SearchResult` with groups `your_funds`, `all_funds` (one row per family, the variant of the user's chosen plan, default Direct Growth), `fund_houses`, `managers`, `stocks`, and `total_matches`; each fund row carries `scheme_id, name, amc_name, category, plan, option, held, nav, nav_date` (Decimal strings). Rules (E2): `INF[0-9A-Z]{9}` looks up the two ISIN columns; digits look up the AMFI code; every typed token must prefix-match a token of `search_key`; order exact name, prefix, token, then trigram on Postgres; boost live funds and the Direct Growth representative; legacy plans (Institutional, Retail) never shown. Managers come from `scheme_fund_managers` (normalised name); stocks from the latest holdings batch by ISIN. If either group costs over 50 ms on the staging copy, the group is cut from X1 and moved to J2 in X2 (record the number).
- [ ] **Step 1: red tests.** `test_isin_exact`; `test_amfi_code_exact`; `test_typo_and_prefix_order` (30 sample names from `fixtures/search_samples.csv`, expected scheme in the first five); `test_one_row_per_family`; `test_your_funds_group_first_when_held`; `test_one_letter_query_returns_empty_with_hint`; `test_idcw_spelling_finds_growth_family`; `test_mount_requires_login` (401, not 404); `test_golden_shape`.
- [ ] **Steps 2 to 5:** run (API tests on Claude's machine), implement, pass, commit.

### Task X1-6: `GET /explore/funds/{id}/portfolio-fit`
**Files:** Create `backend/app/services/explore/fit.py`; Create `backend/app/api/explore_fit.py` (sub-router, one include line in `api/explore.py`); Test `backend/tests/services/explore/test_fit.py`, `backend/tests/api/test_explore_fit.py`; golden `.../portfolio_fit.json`; fixtures `backend/tests/fixtures/explore/synthetic_households.py` (ten households, hand-computed).
**Interfaces:** Produces `portfolio_fit(db: Session, user_id: UUID, scheme_id: UUID, scope: Scope) -> FitResult | Unavailable` where `overlap_pct = sum over stocks s of min(w_candidate(s), exposure_portfolio(s))` matched by ISIN, exposure read from the user's stored look-through section (no recompute); `Unavailable.reason` is one of `no_portfolio`, `no_lookthrough`, `no_disclosure`, `consent_required`; `FitResult` carries `overlap_pct`, `basis` ("look-through, as of <date>"), `shared_stocks` (`isin, name, weight_in_fund, weight_in_portfolio, shared, held_via`). `consent_required` follows the existing consent-record pattern (migrations 0021 and 0022, wording published in Admin as in 0069); the owner approves the wording (Task M1).
- [ ] **Step 1: red tests.** `test_overlap_equals_hand_check_on_ten_households`; `test_no_portfolio`; `test_no_lookthrough`; `test_candidate_without_disclosure`; `test_consent_required_before_consent`; `test_member_scope_changes_exposure`; `test_caveat_fields_present` (the two honest caveats travel in the payload as codes); `test_mount_requires_login`.
- [ ] **Steps 2 to 5:** run, implement, pass, commit.

### Task X1-7: J1 price top-up and depth-based freshness
**Files:** Create `backend/scripts/jobs/explore_nav_topup.py`, `backend/app/services/explore/nav_topup.py`; Modify `backend/app/services/dashboard/nav.py` (`warm_nav_history`), `backend/scripts/jobs/backfill_scheme_nav_history.py`, `job_catalog.py` (job `explore-nav-topup`, 06:17 daily), `crontab.leapswitch`; Test `backend/tests/services/explore/test_nav_topup.py`, `backend/tests/services/dashboard/test_warm_nav_history_depth.py`.
**Interfaces:** Produces `topup_prices(db: Session, amfi_rows: Iterable[AmfiRow], today: date) -> TopupReport` (`inserted: int, skipped: int, unknown_scheme: int`; idempotent; reads the AMFI file the 06:15 scheme-master job already parsed, never downloads again); `warm_nav_history` judges freshness by depth (setting `explore.backfill_min_depth`, default 60 price dates, a proposal the owner confirms) with a concurrency limit of 20 and one retry; the backfill script selects "needs backfill" by the same depth rule.
- [ ] **Step 1: red tests.** `test_topup_inserts_one_row_per_live_series`; `test_topup_is_idempotent`; `test_unknown_scheme_counted_not_raised`; `test_fund_with_one_row_is_still_needs_backfill`; `test_warm_nav_history_limits_concurrency_to_20`; `test_one_retry_on_failure`; `test_job_registered_and_scheduled_at_0617`.
- [ ] **Steps 2 to 5:** run, implement, pass, commit.

### Task X1-8: One-off price gap repair
**Files:** `backend/scripts/jobs/backfill_scheme_nav_history.py` (from X1-7), run is a step in the combined staging guide.
- [ ] **Step 1:** dry run lists the funds that need history (expected about 128 diversified-equity Growth rows with no price after 8 Oct to 23 Nov). **Step 2:** the manager runs it on the VM at the X1 deploy (X1-22). **Step 3:** set `explore.gap_repair_done` to true in Admin Settings; X2's J2 refuses to start while it is false.

### Task X1-9: Register Explore settings and flags
**Files:** Create `backend/app/services/explore/settings.py` (registered at import in `app/main.py` like `peer_median.py`); Test `backend/tests/services/explore/test_settings.py`.
**Interfaces:** `register_setting_spec` for `explore.score_visible` (bool, false), `explore.rank_visible.home`, `.category`, `.screener`, `.compare`, `.fund_page` (bool, false each), `explore.gap_repair_done` (bool, false), `explore.backfill_min_depth` (int 1 to 1000, default 60). **Step 1:** `test_defaults_are_off` and `test_second_registration_does_not_raise` (guard with `if key not in SETTING_SPECS`, as in `peer_median.py`). Steps 2 to 5 as usual.

### Task X1-10: `GET /explore/funds/{id}/overview` (facts only)
**Files:** Create `backend/app/services/explore/overview.py`; extend router; Test + golden `overview.json`.
**Interfaces:** `overview(db: Session, user_id: UUID, scheme_id: UUID) -> OverviewResult` with `facts` (NAV and date, size, cost, 3Y return, 52-week range, first price date as "launched about"), and `report_card` and `what_changed` each `{"status": "unavailable", "reason": "not_computed_yet"}` until X2 and X4.
- [ ] **Step 1: red tests.** `test_facts_for_not_held_fund`; `test_report_card_unavailable_reason`; `test_52_week_range_from_prices`; `test_too_new_fund_has_no_3y_return`. Steps 2 to 5 as usual.

### Task X1-11: `GET /explore/funds/{id}/calc-series`
**Files:** Create `backend/app/services/explore/calc_series.py`; extend router; Test + golden `calc_series.json`.
**Interfaces:** Returns the fund's month-end prices plus the benchmark's and the category average's month-end series since launch (Decimal strings, dates ISO), `first_price_date`, and `longest_period_months`. A fund younger than a preset reports the longest period it can.
- [ ] **Step 1: red tests.** `test_series_is_monthly_and_sorted`; `test_benchmark_series_aligned_to_same_dates`; `test_young_fund_reports_longest_period`; `test_no_float_in_payload`. Steps 2 to 5 as usual.

## Front-end foundation (Codex, then Antigravity builds on it)

### Task X1-12: Shell (both reviewers)
**Files:** Create `frontend/src/shell/routes/explore.route.tsx` (`/explore`, main section, family-or-member scope, `Compass` icon, between Portfolio and Liabilities), and hidden child routes `explore-search`, `explore-fund` (`/explore/funds/:schemeId`) (the other children are added by their release); Modify `frontend/src/shell/nav/paths.ts`, `frontend/src/shell/nav/paths.test.ts` (it asserts its hard-coded cases cover every navigable registry route, so add the Explore cases), `frontend/src/shell/registry/registry.test.ts`; contract note v1.9 (from Task M1).
- [ ] **Step 1: red tests.** `test_explore_row_between_portfolio_and_liabilities`; `test_explore_paths_resolve`; `test_unique_ids_and_lazy_pages`; `test_sidebar_stays_in_main_mode_under_explore`; update the registry test's exact URL map and the main labels. **Steps 2 to 5:** run via `wave-fe-check.sh`, implement, commit. Needs Ayush and Aditi both.

### Task X1-13: Foundation
**Files (under `frontend/src/features/explore/`):** `api.ts`, `types.ts`, `exploreCopy.ts`, `exploreFormat.ts`, `useDebouncedValue.ts`, `useExploreSection.ts`, `components/Combobox.tsx`, `components/EmptyState.tsx`, `fundTabs.ts`, `calc/replay.ts`, `fixtures/` (copied from the backend goldens plus a schema guard test), and tests beside each.
**Interfaces:** `useDebouncedValue<T>(value: T, ms: number): T`; `useExploreSection<T>(path: string)` wraps `useFundSection` (abort, retry, "unavailable"); `Combobox` props `{ items, onSelect, render, ariaLabel }` with arrow keys, Enter, Esc, focus ring; `fundTabs: FundTab[]` each `{ key, label, ready: boolean }` (X1: Overview, Portfolio, Performance, Risk ready; the other five `ready: false`); `replay(series: PricePoint[], input: CalcInput): CalcResult` where `CalcInput = { mode: "sip" | "lumpsum", amount: string, startMonth: string, dayOfMonth: number, frequency: "monthly" | "quarterly", stepUpPct?: string }` and `CalcResult` carries `invested, value, gain, xirrOrCagr, biggestFall, instalments, benchmarkValue, categoryValue, growthSeries`; XIRR uses the app's existing helper.
- [ ] **Step 1: red tests.** `useDebouncedValue.test.ts` (fake timers, 250 ms); `Combobox.test.tsx` (keyboard, aria); `exploreCopy.test.ts` (every string by exact match); `replay.test.ts` (**expected numbers come from the backend XIRR on the same inputs, committed as `calc/replay.golden.json`**, tolerance 1e-6; plus a young-fund preset and a step-up case); the fixtures schema guard; `check_wire.py` clean.
- [ ] **Steps 2 to 5:** run, implement, pass, commit.

### Task X1-14: Fund page frame mode and the two `selectedMember` fixes
**Files (under `frontend/src/`):** Modify `features/individual-fund/FundPageFrame.tsx` (props `mode: "portfolio" | "explore"`, `basePath`), `OverviewPage.tsx`, `overview/StatBand.tsx`, `overview/InvestmentDetails.tsx`, `overview/ReturnsModeToggle.tsx`, `overlap/OverlapTab.tsx`, `fundCopy.ts`, `api.ts`, `types.ts`; new golden `fixtures/summary_not_held.json`; Test beside each.
- [ ] **Step 1: red tests.** `FundPageFrame.test.tsx::explore_mode_breadcrumb_starts_at_explore`; `::not_held_renders_page_not_404`; `StatBand.test.tsx::family_combined_never_says_not_held_by_first_member`; `StatBand.test.tsx::member_scope_says_held_by_other_member`; `InvestmentDetails.test.tsx::hidden_in_explore_mode`; `ReturnsModeToggle.test.tsx::inception_only_in_explore_mode`; existing portfolio-mode tests untouched and green.
- [ ] **Steps 2 to 5:** run, implement (fix `StatBand.tsx` line 54 and `InvestmentDetails.tsx` line 528 to check the view mode), pass, commit. The portfolio route keeps its three tabs.

## Antigravity packet cards (one packet per card; follow the standard)

Common: worker Antigravity; folder `C:\Users\Dell\ag-explore-x1-<lane>`; branch `ag/x1-<lane>` cut from `batch/explore-candidate`; no commands; allowed files are named in the packet; red tests are Codex's X1-13 and X1-14 plus the per-card tests below, written first.

| Card | Mockups (set, state) | Route | Builds (new files under `features/explore/`) | Test id prefix |
|---|---|---|---|---|
| X1-15 Search | S2 1 to 3, S22 1, S9 a e f (S9 states 1, 5, 6) | dropdown on every Explore page | `components/FundSearchBox.tsx`, `FundResultRow.tsx`, `HeldBadge.tsx`, `SearchGroups.tsx` | `ex-search-` |
| X1-16 Home | S1 (search banner, portfolio section, learn links), S1b | `/explore` | `ExplorePage.tsx`, `components/PortfolioSection.tsx`, `StatementPrompt.tsx` | `ex-home-` |
| X1-17 Fund page | S4 1 and 2, S25 | `/explore/funds/:schemeId` | `ExploreFundPage.tsx`, `components/FundHeader.tsx`, `FundFactsBand.tsx`, `OverviewTab.tsx` (header controls: held badge and Note; star and compare count are props that render in X2 and X3) | `ex-fund-` |
| X1-18 Performance | S24, the Performance part of S14 (returns table and chart only; rolling and 10Y arrive in X4) | `.../funds/:id` Performance tab, plus the Overview tile | `components/CalculatorCard.tsx`, `CalcResultChart.tsx`, `CalcTile.tsx` | `ex-calc-` |
| X1-19 Fit | S4b, the "Fit with your portfolio" card of S4 | on the fund page | `components/PortfolioFitCard.tsx`, `OverlapChip.tsx` | `ex-fit-` |
| X1-20 Variants | S10 (the switch on the fund page; the list row is X2) | fund page header | `components/VariantSwitch.tsx` | `ex-variant-` |
| X1-21 States | S8 a to f as they apply (stale, cannot load, limited data, fund too new, no portfolio) | any | uses `SectionState` and `EmptyState`; adds only the missing copy | `ex-state-` |

Per-card acceptance beyond the standard: every state in the card's mockups reachable from a named fixture; the score, rank and report-card regions render nothing while their flags or `ready` are off (a test proves it); calculator sliders respond in under 50 ms with no network call after the first load (a test counts fetches).

### Task X1-22: Integration gate and carry-over list (Claude; nothing is deployed per wave)
**Carry-over from G1 of X1-4 (7 Dec):** (a) `has_history` differs between branches (held: `amfi_code is not None`; not-held: `price is not None`); align it or confirm the front end (X1-14) reads it as "has a stored price"; (b) the held path now does one extra FIFO replay per summary request (`_household_holds_scheme`): measure with the held-set timing at staging (target under 50 ms) and, if slow, reuse the `held_scheme_ids` set from X1-3; (c) `score.py` imports the private `_household_holds_scheme` from `summary.py`: make it public or move it to `explore/held.py` at the next touch; (d) the handoff says "reason code" for the expense ratio but the decision is null only, no code field.
- [ ] **Step 1: integration gate on the developer machine, before this wave merges into `batch/explore-candidate`:** ten synthetic households' overlap equals the hand check; the search sample test (30 names, expected fund in the first five) passes on the committed scheme-name fixture; J1 tests; the fidelity gate (master plan Task M3) on every card and the owner approves the screenshots; the two `selectedMember` regressions are green; the held-set measurement from Step 1 of X1-3 is recorded.
- [ ] **Step 2: merge.** `--no-ff` into `batch/explore-candidate`; number this wave's migrations from `mf-migration-ledger.md` and check each is additive; run the affected back-end and front-end sets, `npx tsc -b`, `npx oxlint`, `npm run build` and the guards; Sonnet whole-branch review; record in `decisions.md`, `session.md` and the ledger.
- [ ] **Step 3: carried to the one combined staging guide (master plan Task M4, written only when the owner asks; the manager's Claude runs it on the LeapSwitch VM behind `ls-redesign` after everything is built):** migration then code; run the search-column backfill; run the X1-8 gap repair, then set `explore.gap_repair_done` in Admin Settings; install the J1 crontab line; the 30-name sample on the real scheme list; J1 observed for five nights with newest price date equal to AMFI's; cold fund-page timings; the Postgres-only tests; the owner's private-window checks.

## Self-review record

| Check | Result |
|---|---|
| Spec coverage (0G release 1, E1 to E7, E9, 12.1 to 12.6) | each has a task; report card and what-changed deferred by OD-2; the nine-tab strip by OD-1 |
| Type consistency (`OptionKind`, `FitResult`, `CalcInput`, `FundTab`) | defined once, reused in X2 to X4 |
| Review Focus tests present | X1-2, X1-3, X1-4, X1-5, X1-6, X1-14, X1-17, X1-19 |
| Proportion | signatures and test names; no bodies |
