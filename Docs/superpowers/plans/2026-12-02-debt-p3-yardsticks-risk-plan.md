# Debt P3: Yardsticks and Risk Numbers (W5, W6) and the App-Wide Risk-Free Series Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax. Read `2026-12-02-debt-funds-master-plan.md` first (it has the 4 Dec baseline, the verified MF names and the lessons table), then `Docs/orchestration/wave-common-rules.md`. Packets follow `2026-12-01-mf-antigravity-packet-standard.md` with the debt reference. **Updated 4 Dec 2026** for the manager's 3 Dec changes (W6 owns the risk-free series for the whole app; peer minimum 6; no merged peer groups) and for the MF release, which is built and on staging (`mf-rc2`).

**Goal:** Give debt funds a fair yardstick (a peer-median line plus the printed benchmark returns) and real risk numbers (debt bands, Sharpe and beta hidden where they mislead, modified duration in beta's place), and **own the one risk-free series for the whole app** (91-day T-bill, backfilled from January 2016) that the fund page Sharpe, Scorer V2 and Explore all read. Also the Admin items that keep the classifier and these jobs watched (N11, the 1D Rate check).

**Architecture:** One job (`tbill-series-daily`) and one backfill write the T-bill yield into `benchmark_index_history`; `risk_free_for_period` (in `services/analytics/`, not the fund page) is the only reader; `risk.py` and `performance.py` use it; a peer-median job and a small table give debt peers; two Admin settings and the job are registered through the MF Admin extension points (no Admin logic changes).

**Tech Stack:** Python 3.14, FastAPI, SQLAlchemy, Alembic, pytest; React, TypeScript, Vitest.

**Spec:** `Docs/orchestration/2026-11-28-debt-funds-plan.html` (changed 3 Dec for Scorer V2): N11, W5, W6 (detail tables), conflict C6 (resolved), section 13, decisions Q9 to Q14, Q33, Q37, Q38, Q40; `Docs/Scorer-V2/2026-12-03-scorer-v2-decisions-and-resolutions.md` (O8, the shared series).

## Global Constraints

Inherits the master plan's (including the 4 Dec baseline and lessons). Specific:
- **One series for the whole app.** Index name from the setting `risk_free.series` (default `tbill_91d`); stored in `benchmark_index_history` with `return_type=PRICE`, `value` = the yield in percent. Never a typed rate. Settings registered with `register_setting_spec("risk_free.series", SettingSpec("str", default="tbill_91d"))` and `register_setting_spec("risk_free.max_age_days", SettingSpec("int", 1, 3650, 7))` (starts at 10 if the weekly fallback is used). The job is one `_job(...)` line in `services/admin/job_catalog.py` `CATALOG` plus its crontab line; nothing else in the Admin code changes.
- **Backfill from 1 Jan 2016** using the RBI weekly 91-day auction results, in this plan either way; weekly points are enough for month-end values and period averages; a gap is never filled or zeroed.
- **The fund page Sharpe moves to this series for every fund, equity included.** Numbers change where the series exists; the 6.5% setting stays only as the fallback when fewer than 5 points exist in the period (`source="fallback"`).
- **Peer median:** same canonical category and plan type, **never merged** across categories (no Gilt with 10-year Gilt, no duration merges, no minimum of 15); minimum funds setting `debt.peer_min_funds` default 6; 6 to 9 funds shows a "small peer group" flag; below 6 the line is hidden with its reason (Q38 as changed 3 Dec).
- Sharpe and beta hidden for overnight, liquid and money-market funds with one fixed sentence; bands are thirds of the category's own spread (Q13, Q14); all Decimal; no fixed "today" in any test (inject the clock).

## Review Focus

1. **A silent stale rate:** the series stops and every Sharpe quietly uses an old value. [Tasks 2, 3]
2. **A small peer group dressed as a yardstick:** 3 funds shown, or 7 funds shown without the flag. [Task 6]
3. **Sharpe for a liquid fund:** a tiny excess return over a tiny volatility. [Task 4]
4. **Equity risk numbers:** with no series they equal today's; with the series they change on purpose, and the before and after is reported. [Task 3]
5. **A gap in a weekly series:** never a zero return or a forward fill. [Tasks 3, 6]
6. **A job that never runs:** catalogue line without a crontab line, or a wrapper without the executable bit. [Task 2 and the wiring audit]

**Waits for:** P0 merged. MF Admin, settings and source registry already exist in `mf-rc2`. The source spike (Task 1) before Task 2. **Branches:** `batch/debt-p3` cut from `mf-rc2` (master plan), `-be`, `-rt`, clone `ag/debt-p3`.

## File Structure

| File | Responsibility |
|---|---|
| `backend/app/services/analytics/tbill_series.py` (create) | `TbillClient`, `RbiAuctionClient`, `load_series`, settings registration (guarded so a second import does not raise `setting_spec_exists`) |
| `backend/app/services/analytics/risk_free.py` (create) | `RiskFree`, `risk_free_for_period`, `risk_free_latest` (the only readers) |
| `backend/scripts/jobs/tbill_series_daily.py`, `backend/scripts/tbill_backfill.py` (create) | The job and the one-off backfill; run with `run --rm -T`, Postgres |
| `backend/app/services/admin/job_catalog.py` (modify, one `_job("tbill-series-daily", ...)` line), `deploy/leapswitch/crontab.leapswitch` (modify, one line), `deploy/leapswitch/tests/test-deploy.sh` (extend) | Registration and cron |
| `backend/app/services/source_watch/registry.py` (modify, two `SourceEntry`) | The T-bill and RBI addresses (a test there requires every outside address to be listed) |
| `backend/app/services/fund_page/risk.py:165, 191, 202`, `risk_bands.py:6` (modify) | Series-based rate, debt bands, hidden reasons, duration |
| `backend/app/services/analytics/peer_median.py`, `backend/scripts/jobs/peer_median_daily.py` (create) | Median series, thresholds, job |
| `backend/app/services/fund_page/performance.py:106` (modify) | `peer_median` in the response |
| `backend/app/models/reference.py` and an unnumbered migration (modify/create) | Tables `debt_peer_stats`, `fund_class_log` |
| `backend/app/services/classifier_overrides.py`, `backend/scripts/jobs/classify_funds_daily.py` (create) | Overrides, class log job |
| `backend/app/services/admin/today_debt.py` (create; imported where `today_modules.py` is imported), `admin/reference.py` (modify `rows`), admin router (modify) | Today provider, Reference data tabs |
| `frontend/src/admin/features/reference/ReferencePage.tsx`, `today/TodayPage.tsx` (modify), `features/individual-fund/overview/RiskMetrics.tsx`, `PerformanceChart.tsx` (modify), types, copy | Screens |
| Tests under `backend/tests/services/{analytics,fund_page}/`, `backend/tests/scripts/`, `backend/tests/api/`, `backend/tests/functional_postgres/` | See tasks |

## Task list

| Task | What | Builder | Size |
|---|---|---|---|
| 0 | Lane setup from `mf-rc2` | Claude | S |
| 1 | Source spike: daily yield and RBI auction results | Claude + owner | S |
| 2 | Client, job, backfill, settings, catalogue, crontab, registry | Codex-BE | L |
| 3 | `risk_free_for_period` and the Sharpe move | Codex-BE | M |
| 4 | Hidden metrics, duration, debt bands | Codex-BE | M |
| 5 | Migration: peer stats and class log | Codex-BE | S |
| 6 | Peer median, thresholds, job | Codex-BE | L |
| 7 | Performance response | Codex-BE | S |
| 8 | 1D Rate check | Claude | S |
| 9 | Overrides and the class log job | Codex-BE | M |
| 10 | Admin back end: Today provider, Reference tabs | Codex-BE | M |
| 11 | Front end foundation, wire samples, red tests | Codex-RT | M |
| 12 | Risk card and chart legend (packet) | Antigravity | M |
| 13 | Admin screens (packet) | Antigravity | M |
| 14 | Wiring audit, gates, merge | Claude | M |

### Task 1: Source spike (Claude with the owner)

- [ ] **Step 1:** find (a) a published daily 91-day T-bill yield and (b) RBI's weekly 91-day auction results back to January 2016; fetch one sample of each with the repo's HTTP helpers; record in `Docs/orchestration/debt-p3-tbill-source.md`: address, format, publishing time, history length, terms of use, robot-fetch allowed or not.
- [ ] **Step 2:** if no daily source passes access and terms, the same job loads RBI's weekly result each week and `risk_free.max_age_days` starts at 10 (decided 3 Dec); never a typed rate. Commit the note; Task 2 uses it. **Outcome (4 Dec): FBIL's terms require a paid direct subscription for any commercial use, so the weekly RBI auction path is the plan** (`Docs/orchestration/debt-p3-tbill-source.md`); Task 2 starts only after Claude has saved three sample RBI pages as fixtures.

### Task 2: Client, job, backfill, settings, registration (Codex-BE)

**Produces:** `class TbillClient: async def fetch(self, since: date) -> list[tuple[date, Decimal]]` and `class RbiAuctionClient: async def fetch(self, since: date) -> list[tuple[date, Decimal]]` (percent yields); `def load_series(db: Session, series: str, rows: list[tuple[date, Decimal]]) -> int` (upsert, idempotent, no gap fill); job `tbill_series_daily.main(argv: list[str]) -> int` (loads the daily source, or the weekly one when the spike chose it; logs `TBILL_SERIES_STALE days=<n>` when the newest stored date is older than `risk_free.max_age_days`); `backfill(db, since=date(2016, 1, 1)) -> int`; two settings registered (guarded); one `SourceEntry` per address; a `_job("tbill-series-daily", "<cron>", "scripts/jobs/tbill_series_daily.py", expected=5)` line; the crontab line.

- [ ] **Step 1: Write failing tests** (`test_tbill_series.py`): `test_parse_daily_sample`, `test_parse_rbi_auction_sample` (the Task 1 samples as fixtures give the known dates and yields), `test_load_is_idempotent`, `test_weekly_points_not_gap_filled`, `test_backfill_starts_2016_01_01`, `test_job_logs_stale_alert_after_limit_and_quiet_when_fresh` (clock injected), `test_settings_registered_once_even_if_module_imported_twice`, `test_registry_lists_both_addresses` (the MF registry test), `test_catalog_has_tbill_job_and_crontab_has_its_line`, `test_job_runs_under_run_rm_T_pattern_not_exec` (the deploy test checks the wrapper has the executable bit and no `compose exec`), and `functional_postgres/test_tbill_load_pg.py` (the job against Postgres, not SQLite).
- [ ] **Step 2:** run `pytest backend/tests/services/analytics/test_tbill_series.py -v` (Claude runs; Codex tries once); expect FAIL (not defined). **Step 3:** implement. **Step 4:** run; PASS. **Step 5:** commit with explicit paths.

### Task 3: `risk_free_for_period` and the Sharpe move (Codex-BE)

**Produces** in `risk_free.py`: `@dataclass(frozen=True) class RiskFree: rate: Decimal; source: Literal["series","fallback"]; label: str; points: int` and `def risk_free_for_period(db: Session, start: date, end: date) -> RiskFree` (mean of the series named by `risk_free.series` over the period as a fraction; fallback to `settings.risk_free_rate` when fewer than 5 points; `label` like `91-day T-bill, 5.62% average over the period`), `def risk_free_latest(db: Session, on: date) -> tuple[date, Decimal] | None`. `compute_risk` (lines 191 and 202) uses it for every fund; the response gains `risk_free_source` and `risk_free_label`.

- [ ] **Step 1: Write failing tests:** `test_average_over_period_known_answer`, `test_fallback_keeps_todays_sharpe_when_series_empty` (an equity fixture equals the stored golden Sharpe), `test_equity_sharpe_changes_when_series_present` (the intended change, asserted), `test_label_text`, `test_weekly_gaps_ignored_not_zeroed`, `test_scorer_and_explore_can_import_risk_free_from_analytics` (import path test).
- [ ] **Step 2 to 5:** run, implement, run, commit. Claude records a before and after Sharpe table for the owner (the numbers move for all funds).

### Task 4: Hidden metrics, duration, debt bands (Codex-BE)

**Modify** `risk.py` and `risk_bands.py`: `band_for(metric, value, fund_class, debt_type=None, thresholds=None)` (equity branch unchanged; debt funds use `(p33, p67)` from `debt_peer_stats`: below p33 Low, up to p67 Typical, above High, drawdown sign flipped); `RiskMetricOut.hidden_reason: str | None` (`"not_meaningful_for_type"`) for Sharpe and beta of `OVERNIGHT_LIQUID` and `MONEY_MARKET`; beta replaced by `modified_duration` for debt funds (P2's `build_debt_profile`).

- [ ] **Step 1: Write failing tests:** `test_equity_bands_unchanged`, `test_debt_band_low_typical_high_from_thresholds`, `test_liquid_fund_sharpe_and_beta_hidden_with_reason`, `test_medium_fund_shows_sharpe_and_duration_not_beta`, `test_no_thresholds_means_no_band_not_a_guess`.
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 5: Migration (Codex-BE)

**Produces:** tables `debt_peer_stats(debt_type text, plan_type text, metric text, p33 numeric(14,6), p67 numeric(14,6), funds int, as_of date, primary key (debt_type, plan_type, metric))` and `fund_class_log(id uuid pk, scheme_id uuid fk, asset_class text, debt_type text null, tax_class text, source text, seen_on date)` with index `(scheme_id, seen_on)`; models; an unnumbered migration (numbered at merge from 0070 by the ledger). Additive only.

- [ ] **Step 1: Write failing tests** in `test_migrations.py` (and update its head literal as the MF lanes did): `test_debt_p3_tables_created_and_old_rows_untouched`, `test_class_log_requires_scheme`, plus a Postgres test that seeds nothing the migration did not seed.
- [ ] **Step 2 to 5:** run, implement in the style of `0047_scheme_reported_valuation.py`, run, commit. Rehearsal up, down, up on a copy is a deploy-guide step (master Task M4).

### Task 6: Peer median, thresholds, job (Codex-BE)

**Needs P0 merged into the lane first** (the debt-only selection and the grouping use `classify_fund`); Codex-5 does Task 3 before it.

**Produces** in `peer_median.py`: `def peer_median_levels(db: Session, category: str, plan_type: SchemePlanType, start: date, end: date) -> tuple[list[tuple[date, Decimal]], int]` (median of daily NAV returns per date over funds in the exact `canonical_category` and plan type, compounded to a level from 100; second value the fund count; a fund with no NAV that day is skipped that day); `def peer_group_state(count: int, minimum: int) -> Literal["hidden","small","ok"]` (`hidden` below `minimum`, `small` from `minimum` to 9, `ok` above); `store_peer_median(...)` (index rows `peer_median:<canonical category>:<plan>`); `compute_debt_thresholds(db, debt_type, plan_type, as_of)` (p33 and p67 of volatility and max drawdown to `debt_peer_stats`); job `peer_median_daily.py`; setting `debt.peer_min_funds` (`SettingSpec("int", 1, 1000, 6)`).

- [ ] **Step 1: Write failing tests** (`test_peer_median.py`): `test_median_known_answer_six_funds`, `test_categories_are_never_merged` (Gilt and 10-year Gilt are two groups; Medium and Short Duration are two groups), `test_five_funds_hidden_six_small_ten_ok`, `test_plan_types_never_mixed`, `test_fund_with_short_history_joins_when_it_starts`, `test_thresholds_are_thirds_of_the_spread`, `test_job_idempotent`, `test_no_outside_calls`, `test_catalog_and_crontab_lines_exist`.
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 7: Performance response (Codex-BE)

**Modify** `performance.py` (`period_series`, line 106): `PerformanceResponse.peer_median: PeerMedianOut | None` with `label`, `fund_count`, `state` (`small` or `ok`), `points`, `hidden_reason`; debt funds only; printed benchmark returns as today.

- [ ] **Step 1: Write failing tests:** `test_debt_response_has_peer_median_with_label_count_and_state`, `test_small_group_flag_for_six_to_nine`, `test_equity_response_unchanged`, `test_hidden_reason_below_minimum`.
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 8: 1D Rate check (Claude)

- [ ] **Step 1:** run `backend/scripts/benchmark_series_check.py` for the Nifty 1D Rate series against three liquid funds' printed returns (as done for arbitrage, within 0.01 points). **Step 2:** if within tolerance set `active=True` in `benchmark_registry.py` with a test; otherwise record the gap in `Docs/orchestration/debt-p3-1d-rate-check.md` and leave it off.

### Task 9: Overrides and the class log (Codex-BE)

**Produces:** `overrides_for(db: Session) -> dict[uuid.UUID, FundClass]` reading approved dated `app_settings` rows of the family `classifier.override.` (registered with `register_setting_family("classifier.override.", SettingSpec("str"))`, the value a JSON text `{"asset_class":..,"debt_type":..,"tax_class":..,"reason":..}`; an invalid text is ignored and logged `CLASS_OVERRIDE_INVALID`); the existing `schemes.tax_class_override` (MF) still wins for the tax class alone; job `classify_funds_daily.py` appends a `fund_class_log` row when a scheme's class differs from its newest row and logs `CLASS_UNKNOWN_HEADING heading=<h>` once per heading.

- [ ] **Step 1: Write failing tests:** `test_override_wins_and_sets_source_override`, `test_unapproved_or_expired_override_ignored`, `test_invalid_override_text_ignored_with_alert`, `test_tax_class_override_column_still_wins_for_tax_class`, `test_log_row_written_only_on_change`, `test_unknown_heading_alert_once`, `test_job_in_catalog_and_crontab`.
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 10: Admin back end (Codex-BE)

**Uses the real MF extension points:** `register_today_provider(key: str, order: int, fn: Callable[[Session, datetime], TodayContribution])` (`services/admin/today.py`; lines built with `_line(kind, text, area, tone)` as in `today_modules.py`); `services/admin/reference.py` `rows(db, actor, tab, status)` gets two tabs, `classes_changed` and `class_overrides` (an agreed edit to that one function); the admin router gets no new route if `rows` serves the tabs. **Produces** `today_debt.py` registering `debt` with three lines: debt files without a rating column (from P1's alert state), the risk-free series older than `risk_free.max_age_days`, funds whose class changed in the last run.

- [ ] **Step 1: Write failing tests:** `test_today_provider_appears_in_today_page_response` (the provider is imported at startup, not just defined), `test_classes_changed_tab_lists_only_changed_since`, `test_class_overrides_tab_lists_approved_rows`, `test_reference_tabs_require_admin_permission`, `test_admin_reference_route_is_mounted` (unauthenticated request gives 401, never 404).
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 11: Front end foundation, wire samples and red tests (Codex-RT)

**Files:** types; copy keys; **wire samples** (master Task M5: JSON captured from the real routes for the fixture funds, committed under `fixtures/wire/`; fixtures import them, no invented shapes); API functions with their paths checked by `check_wire.py`; red tests. **Strings (verbatim from `FP:3`, `FP:2`, `DA`):** `Risk metrics`; `3Y · bands vs Medium & long funds`; `3Y · bands vs Overnight & liquid funds`; `Volatility`, `Max drawdown`, `Sharpe ratio`, `Mod. duration`; `Low`, `Typical`; `Not meaningful for a liquid fund`; `Typical for Medium & long`; `Risk-free rate: 91-day T-bill, 5.62% average over the period` (value and label from data); `Peer median · Corporate Bond, Direct, 21 funds` with chip `not an index`; **new, owner-flagged:** chip `Small peer group` for 6 to 9 funds; the benchmark note and table rows from the mockup; Admin: `Funds whose class changed since the last run`, tabs `Overrides`, `Classes changed`, `Unknown headings`.

- [ ] **Step 1: Write failing tests:** `RiskMetrics` `hides Sharpe with the reason for a liquid fund` (`debt-risk-hidden-reason`), `shows duration in beta's place`, `shows band chips`, `shows the rate line from the label`; `PerformanceChart` `draws the peer line and legend with count and 'not an index' chip` (`debt-peer-legend`), `shows the small-group chip for 6 to 9` (`debt-peer-small-chip`), `shows the printed returns table` (`debt-printed-returns`), `hides the line below the minimum`; Admin `ClassesChangedTable` (`debt-admin-classes-row`), `TodayDebtLines` (`debt-admin-today-line`); `test_fixture_keys_match_wire_sample` for each fixture.
- [ ] **Step 2:** run `wave-fe-check.sh debt-p3-rt test src/features/individual-fund src/admin`; expect FAIL. **Step 3:** commit.

### Task 12: Risk card and chart legend (Antigravity packet card)

**Reference:** `FP/02-proposed-top-of-page` (dashed peer line, legend, info banner, three-row table), `FP/03-proposed-lower-half`, `FP/04-proposed-liquid-fund` (risk card). **Allowed files:** `RiskMetrics.tsx`, `PerformanceChart.tsx` (extra series and legend slot only), CSS, fixtures. **Gate:** master Task M3.

- [ ] **Step 1 to 3:** tests failing first, build with `wave-fe-check.sh ag-debt-p3 test|types|lint`, fidelity gate, commit.

### Task 13: Admin screens (Antigravity packet card)

**Reference:** `DA/01-today`, `DA/03-reference-data-classes-changed`. `DA/02` (Debt files) is not built (pipelines screens deferred, AD2-4). **Allowed files:** `ReferencePage.tsx`, `TodayPage.tsx` and their subcomponents named in the packet, CSS. The Reference tab route is wired and tested (a placeholder is never left behind).

- [ ] **Step 1 to 3:** as Task 12.

### Task 14: Wiring audit, gates and merge (Claude)

- [ ] **Step 1: Wiring audit** (the MF release lesson: routers, jobs and screens that were written and never wired). List and prove on the candidate: the Today provider appears; both Reference tabs answer; the three catalogue jobs exist with a crontab line and an executable wrapper; each job has been run once by hand the way cron runs it (`run --rm -T`) and has an Admin record; `risk_free.series` and `risk_free.max_age_days` show in Admin settings; the two outside addresses are in the source registry.
- [ ] **Step 2:** `check_wire.py` clean; number the migration at merge; full affected sets, `tsc -b`, `oxlint`, `build`, guards; G1 on Tasks 2 to 10; G2 and fidelity on 12 and 13; merge into `batch/debt-candidate`; add the three cron lines and registry rows to the deploy guide inputs.

## QA rows

1. A debt fund's chart shows the peer line with its fund count and "not an index"; 6 to 9 funds show "Small peer group"; fewer than 6 shows no line.
2. A liquid fund shows no Sharpe, with the reason; a medium fund shows Sharpe and modified duration; every fund's Sharpe uses the T-bill series and the risk card names it.
3. Stop the T-bill job for longer than `risk_free.max_age_days`: an ATTENTION email names `TBILL_SERIES_STALE`, and Admin Today shows the line.
4. Admin Reference data lists "Classes changed" after an AMFI rename; an approved override changes the class the next day.

## Conflicts to resolve with the owner

1. **A second migration** (class log and band thresholds) although the spec says one; confirm.
2. **Every fund's Sharpe changes** (the manager's decision, accepted by the owner on 4 Dec with the rule that nothing may break). Claude reports before and after; the fallback keeps today's numbers when the series is empty; no MF test may break.
3. **The spike may force the weekly RBI fallback** (decided 3 Dec); then `risk_free.max_age_days` is 10 and "daily" in labels and QA reads "weekly".
4. **Class overrides use a text setting** (`register_setting_family`, kind `str`) because the Admin settings kinds are a fixed list; a proper kind would change Admin code. Confirm or ask for the kind.
5. **Admin "Debt files" (DA:2) not built** (pipelines screens deferred); the rating-column alert still emails.

## Self-review

Spec coverage: the manager's 3 Dec W6 and W5 changes are Tasks 1 to 3 and 6 to 7; C6 is resolved by Task 3 (one reader in `services/analytics/`); Q33, Q37, Q38, Q40 applied. Names used by other plans: `risk_free_for_period` and `risk_free_latest` (Scorer V2, Explore), `overrides_for` (P5), `peer_group_state` (P3 only).
