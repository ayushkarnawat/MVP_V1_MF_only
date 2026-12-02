# Debt P3: Yardsticks and Risk Numbers for Debt (W5, W6) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax. Read `2026-12-02-debt-funds-master-plan.md` first, then `Docs/orchestration/wave-common-rules.md`. Packets follow `2026-12-01-mf-antigravity-packet-standard.md` with the debt reference.

**Goal:** Give debt funds a fair yardstick (a peer-median line plus the printed benchmark returns), real risk numbers (a dated 91-day T-bill rate, debt risk bands, Sharpe and beta hidden where they mislead, modified duration in beta's place), and the Admin items that keep the classifier and these jobs watched (fixes N11 and the 1D Rate check).

**Architecture:** Two daily jobs (T-bill series, peer median) write into `benchmark_index_history`; `risk.py` and `performance.py` read them; a small table holds each category's band thresholds; a class log and dated overrides back the Admin "Classes changed" list (Q33, Q40). Admin screens use the MF Admin shell.

**Tech Stack:** Python 3.14, FastAPI, SQLAlchemy, Alembic, pytest; React, TypeScript, Vitest.

**Spec:** `Docs/orchestration/2026-11-28-debt-funds-plan.html` v3: N11, sections 6 W5 and W6 (detail tables), 9 mockups `FP:2, FP:3`, `DA`, 13 (Admin), decisions Q9, Q10, Q11, Q12, Q13, Q14, Q33, Q37, Q38, Q40.

## Global Constraints

Inherits the master plan's. Specific: the peer line is labelled "Peer median, not an index" with its fund count and is hidden below the minimum (setting `debt.peer_min_funds`, default 5, Q38); the printed benchmark returns table stays below the chart; the T-bill yield is stored as an index row `tbill_91d` in `benchmark_index_history` with `return_type=PRICE` and the yield percent as `value` (Q12); the old 6.5% setting stays as the fallback when the series is empty; Sharpe and beta are hidden for overnight, liquid and money-market funds with one fixed sentence (Q13); bands are thirds of the category's own spread (Q14); two jobs are registered in the Admin job registry with alert lines; all new numbers are Decimal.

## Review Focus

1. **A silent stale rate:** the T-bill series stops and every Sharpe quietly uses an old value. [Tasks 2, 3]
2. **A tiny peer group dressed as a yardstick:** 3 funds shown as a median. [Task 6]
3. **Sharpe for a liquid fund:** a tiny excess return over a tiny volatility swings wildly. [Task 4]
4. **Equity risk unchanged:** equity bands and Sharpe produce the same numbers as before. [Task 4 parity test]
5. **Missing days in a series:** a gap must not become a zero return. [Tasks 3, 6]

**Waits for:** P0 merged; the MF Admin job registry and settings readers merged (MF P1-0a, P1-ad-1); the T-bill source spike (Task 1). Admin screens wait for MF P1-ad-2. **Branches:** `batch/debt-p3`, `-be`, `-rt`, clone `ag/debt-p3`.

## File Structure

| File | Responsibility |
|---|---|
| `backend/app/services/analytics/tbill_series.py` (create) | `TbillClient`, `load_tbill_series` |
| `backend/scripts/jobs/refresh_tbill_series_daily.py`, `refresh_peer_median_daily.py`, `classify_funds_daily.py` (create) | The three jobs, same shape as `refresh_benchmark_daily.py` |
| `backend/app/services/fund_page/risk_free.py` (create) | `risk_free_for_period` |
| `backend/app/services/fund_page/risk.py:165, 191, 202` and `risk_bands.py:6` (modify) | Series-based rate, debt bands, hidden reasons, duration |
| `backend/app/services/analytics/peer_median.py` (create) | Median series and the band thresholds |
| `backend/app/services/fund_page/performance.py:106` (modify) | `peer_median` in the performance response |
| `backend/app/models/reference.py` (modify) and an unnumbered migration (create) | Tables `debt_peer_stats`, `fund_class_log` |
| `backend/app/services/classifier_overrides.py` (create) | `overrides_for` (dated settings) |
| `backend/app/services/analytics/benchmark_registry.py` (modify, one line) | Nifty 1D Rate `active` only after the check |
| Admin back-end routes and front end per MF plan P1-ad-2's file structure (modify; read that plan) | "Classes changed", overrides, Today lines |
| `frontend/src/features/individual-fund/overview/RiskMetrics.tsx`, `PerformanceChart.tsx` (modify), `types.ts`, `fundCopy.ts` | Debt risk card and peer line |
| Tests under `backend/tests/services/fund_page/`, `analytics/`, `scripts/` | See tasks |

## Task list

| Task | What | Builder | Size |
|---|---|---|---|
| 0 | Lane setup | Claude | S |
| 1 | T-bill source spike (owner task 37) | Claude + owner | S |
| 2 | T-bill client, job, source-registry entry | Codex-BE | M |
| 3 | Risk-free rate from the series | Codex-BE | S |
| 4 | Hidden metrics, duration, debt bands | Codex-BE | M |
| 5 | Migration: peer stats and class log | Codex-BE | S |
| 6 | Peer median series, job, thresholds | Codex-BE | L |
| 7 | Performance response and the printed returns | Codex-BE | S |
| 8 | 1D Rate check | Claude | S |
| 9 | Classifier overrides and the daily class log | Codex-BE | M |
| 10 | Admin back end routes | Codex-BE | S |
| 11 | Front end foundation and red tests | Codex-RT | M |
| 12 | Risk card and chart legend (packet) | Antigravity | M |
| 13 | Admin screens (packet) | Antigravity | M |
| 14 | Gates and merge | Claude | S |

### Task 1: T-bill source spike (Claude with the owner)

- [ ] **Step 1:** find a published daily 91-day T-bill yield (the spec names FBIL and RBI); fetch one sample with the repo's own HTTP helpers; record in `Docs/orchestration/debt-p3-tbill-source.md`: address, format, publishing time, history length, terms of use, whether a robot can fetch it. Q37 decided: spike first.
- [ ] **Step 2:** if no source can be read automatically or the terms forbid it, stop and ask the owner (Q37's other options were not chosen; do not pick one silently). Otherwise commit the note; Task 2 uses its address and format.

### Task 2: T-bill client, job and registry entry (Codex-BE)

**Produces:** `class TbillClient: async def fetch(self, since: date) -> list[tuple[date, Decimal]]` (percent yields, one per published day) and `def load_tbill_series(db: Session, rows: list[tuple[date, Decimal]]) -> int` (upsert into `benchmark_index_history` as `index_name="tbill_91d"`, `return_type=PRICE`; returns rows written); job `refresh_tbill_series_daily.py` logging `TBILL_SERIES_STALE days=<n>` when the newest stored date is more than `debt.tbill_max_stale_days` old (setting, default 5); one `SourceEntry` in the MF source registry (P1-0a's `REGISTRY`) for the address.

- [ ] **Step 1: Write failing tests** (`backend/tests/services/analytics/test_tbill_series.py`): `test_parse_published_sample` (the Task 1 sample file as a fixture gives the known dates and yields), `test_load_is_idempotent`, `test_missing_days_not_filled`, `test_job_logs_stale_alert_after_limit`, `test_job_quiet_when_fresh`, `test_registry_lists_tbill_address` (the MF registry test).
- [ ] **Step 2:** run (FAIL, not defined; Claude runs the async-free tests, the job tests use `asyncio.run`). **Step 3:** implement. **Step 4:** run (PASS). **Step 5:** commit; add the cron line and the `job_registry` row to the deploy guide inputs.

### Task 3: Risk-free rate from the series (Codex-BE)

**Produces** in `risk_free.py`: `@dataclass(frozen=True) class RiskFree: rate: Decimal; source: Literal["tbill_series","fallback"]; label: str` and `def risk_free_for_period(db: Session, start: date, end: date) -> RiskFree` (the arithmetic mean of the series over the period as a fraction; fallback to `settings.risk_free_rate` with `source="fallback"` when fewer than 5 days exist; `label` like `91-day T-bill, 5.62% average over the period`). `compute_risk` uses it (line 191 and the response at 202 gain `risk_free_source` and `risk_free_label`).

- [ ] **Step 1: Write failing tests:** `test_average_over_period_known_answer`, `test_fallback_when_series_empty_keeps_old_numbers` (an equity fixture's Sharpe equals the stored golden value), `test_label_text`, `test_gap_days_ignored_not_zeroed`.
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 4: Hidden metrics, duration, debt bands (Codex-BE)

**Modify** `risk.py` and `risk_bands.py`: `band_for(metric, value, fund_class, debt_type=None, thresholds=None)` (equity branch unchanged; for debt funds `thresholds` is `(p33, p67)` from `debt_peer_stats`: below p33 Low, up to p67 Typical, above High, drawdown with the sign flipped); `RiskMetricOut` gains `hidden_reason: str | None` (`"not_meaningful_for_type"`, sentence `Not meaningful for a liquid fund` from the copy file) for Sharpe and beta of `OVERNIGHT_LIQUID` and `MONEY_MARKET`; beta is replaced by `modified_duration` (value in years, from P2's `build_debt_profile`) for every debt fund.

- [ ] **Step 1: Write failing tests:** `test_equity_bands_unchanged` (parametrised over the existing thresholds), `test_debt_band_low_typical_high_from_thresholds`, `test_liquid_fund_sharpe_and_beta_hidden_with_reason`, `test_medium_fund_shows_sharpe_and_duration_not_beta`, `test_no_thresholds_means_no_band_not_a_guess`.
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 5: Migration (Codex-BE)

**Produces:** tables `debt_peer_stats(debt_type text, plan_type text, metric text, p33 numeric(14,6), p67 numeric(14,6), funds int, as_of date, primary key (debt_type, plan_type, metric))` and `fund_class_log(id uuid pk, scheme_id uuid fk, asset_class text, debt_type text null, tax_class text, source text, seen_on date)` with index `(scheme_id, seen_on)`; models; unnumbered migration (numbered at merge, a second migration of this program: flagged below).

- [ ] **Step 1: Write failing tests** in `test_migrations.py`: `test_debt_p3_tables_created_and_old_rows_untouched`, `test_class_log_requires_scheme`.
- [ ] **Step 2 to 5:** run, implement in the 0047 style, run, commit.

### Task 6: Peer median series, job and thresholds (Codex-BE)

**Produces** in `peer_median.py`: `def peer_median_levels(db: Session, category: str, plan_type: SchemePlanType, start: date, end: date) -> tuple[list[tuple[date, Decimal]], int]` (the median of the funds' daily NAV returns on each date, compounded to a level starting at 100; second value is the fund count; funds with no NAV that day are skipped for that day); `def store_peer_median(db: Session, category: str, plan_type: SchemePlanType, levels) -> int` (index rows named `peer_median:<canonical category>:<plan>`); `def compute_debt_thresholds(db: Session, debt_type: DebtType, plan_type: SchemePlanType, as_of: date) -> dict[str, tuple[Decimal, Decimal]]` (p33 and p67 of volatility and max drawdown over the category's funds, written to `debt_peer_stats`); job `refresh_peer_median_daily.py` after the nightly NAV runs, grouped by `canonical_category` so the 2026 aliases from P0 give one group.

- [ ] **Step 1: Write failing tests** (`test_peer_median.py`): `test_median_known_answer_five_funds`, `test_plan_types_never_mixed`, `test_fund_with_short_history_joins_when_it_starts`, `test_below_minimum_returns_empty_with_count` (reads `debt.peer_min_funds`), `test_thresholds_are_thirds_of_the_spread`, `test_job_is_idempotent`, `test_no_outside_calls` (the job reads only stored NAVs).
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 7: Performance response and printed returns (Codex-BE)

**Modify** `performance.py` (`period_series`, line 106): `PerformanceResponse` gains `peer_median: PeerMedianOut | None` with `label: str`, `fund_count: int`, `points: list[PerformancePoint]`, `hidden_reason: str | None`; for debt funds only. The printed benchmark returns stay as today.

- [ ] **Step 1: Write failing tests:** `test_debt_fund_response_has_peer_median_with_label_and_count`, `test_equity_fund_response_unchanged`, `test_hidden_reason_below_minimum`.
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 8: 1D Rate check (Claude)

- [ ] **Step 1:** run `backend/scripts/benchmark_series_check.py` with the Nifty 1D Rate series against three liquid funds' printed returns (as done for arbitrage, within 0.01 points). **Step 2:** if within tolerance, set `active=True` in `benchmark_registry.py` with a test `test_nifty_1d_rate_active_after_check`; otherwise record the gap in `Docs/orchestration/debt-p3-1d-rate-check.md` and leave it off. Commit.

### Task 9: Classifier overrides and the class log (Codex-BE)

**Produces:** `overrides_for(db: Session) -> dict[uuid.UUID, FundClass]` in `classifier_overrides.py` reading dated `app_settings` rows with key `classifier.override.<scheme_id>` (JSON `{asset_class, debt_type, tax_class, reason}`; the newest `effective_from <= today` wins; only approved rows count, `approved_by` not null); `classify_fund` callers pass the override (P0's `override` parameter); job `classify_funds_daily.py` classifies every scheme, compares with the newest `fund_class_log` row and appends a row when anything differs, logging `CLASS_UNKNOWN_HEADING heading=<h>` for headings the table does not know.

- [ ] **Step 1: Write failing tests:** `test_override_wins_and_sets_source_override`, `test_unapproved_override_ignored`, `test_expired_override_ignored`, `test_log_row_written_only_on_change`, `test_unknown_heading_alert_line_once_per_heading`.
- [ ] **Step 2 to 5:** run, implement, run, commit. The Reviewer role approves overrides through the MF settings writer (maker and checker); this task does not build that.

### Task 10: Admin back end (Codex-BE)

**Produces** routes under the MF admin router (path prefix and dependency per P1-ad-2's plan): `GET .../reference/classes-changed?since=` (rows `scheme_id, scheme_name, heading, before, now, seen_on`), `GET .../reference/class-overrides`, and a Today provider registered through P1-ad-1's `register_today_provider` returning the three debt lines (rating-column alerts are P1's alert lines; stale T-bill series; classes changed in the last run).

- [ ] **Step 1: Write failing tests:** `test_classes_changed_lists_only_changed_since`, `test_today_provider_lines`, `test_routes_require_admin_permission`.
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 11: Front end foundation (Codex-RT)

**Files:** types for the new response fields; copy keys; fixtures; red tests. **Strings (verbatim from `FP:3` and `FP:2`):** risk title `Risk metrics` with subtitle `3Y · bands vs Medium & long funds` and `3Y · bands vs Overnight & liquid funds`; row labels `Volatility`, `Max drawdown`, `Sharpe ratio`, `Mod. duration`; band words `Low`, `Typical`; hidden text `Not meaningful for a liquid fund`; band note `Typical for Medium & long`; rate line `Risk-free rate: 91-day T-bill, 5.62% average over the period`; chart legend `Peer median · Corporate Bond, Direct, 21 funds` with chip `not an index`; the benchmark note `The fund's official benchmark (CRISIL Corporate Debt A-II) is not available to us as a daily series. Its returns as printed by the fund house are below.`; table rows `This fund`, `Peer median`, and the printed row with `as printed, 31 Oct 2026`. Admin: `Funds whose class changed since the last run`, tabs `Overrides`, `Classes changed`, `Unknown headings`, the note `An override is recorded with a reason and the approver; the CA reviews tax-class overrides.` (the CA is the Reviewer role, Q29).

- [ ] **Step 1: Write failing tests:** `RiskMetrics` `hides Sharpe with the reason for a liquid fund` (`debt-risk-hidden-reason`), `shows duration in beta's place`, `shows band chips for a debt fund`, `shows the T-bill rate line`; `PerformanceChart` `draws the peer line and legend with count and 'not an index' chip` (`debt-peer-legend`, `debt-peer-line`), `shows the printed returns table with three rows` (`debt-printed-returns`), `hides the peer line below the minimum with no empty legend`; Admin `ClassesChangedTable` `lists funds with before and now` (`debt-admin-classes-row`), `TodayDebtLines` `shows three lines` (`debt-admin-today-line`).
- [ ] **Step 2:** run `wave-fe-check.sh debt-p3-rt test src/features/individual-fund src/admin`; expect FAIL. **Step 3:** commit.

### Task 12: Risk card and chart legend (Antigravity packet card)

**Reference:** `FP/02-proposed-top-of-page` (chart with the dashed peer line in the second chart colour, legend, the info banner and the three-row table) and `FP/03-proposed-lower-half` plus `FP/04-proposed-liquid-fund` (the risk card: rows with value and a band chip; the liquid variant shows the hidden-reason text where Sharpe would be). **Allowed files:** `RiskMetrics.tsx`, `PerformanceChart.tsx` (an extra series and legend slot only), their CSS and fixtures. **Test ids:** from Task 11. **Gate:** master Task M3.

- [ ] **Step 1 to 3:** tests failing first, build with `wave-fe-check.sh ag-debt-p3 test|types|lint`, Claude's fidelity gate, commit.

### Task 13: Admin screens (Antigravity packet card)

**Reference:** `DA/01-today` (three lines with a chip and an Open button), `DA/03-reference-data-classes-changed` (segmented tabs, table of fund, AMFI heading, before, now, action). `DA/02` (Debt files) is **not built**: it belongs to the AMC pipelines screens, deferred on 2 Dec (AD2-4). **Allowed files:** the Admin module folders named in P1-ad-2's plan for Today and Reference data, plus CSS. **Gate:** master Task M3.

- [ ] **Step 1 to 3:** as Task 12.

### Task 14: Gates and merge (Claude)

- [ ] **Step 1:** numbered migration at merge from `Docs/orchestration/mf-migration-ledger.md`; full affected sets; `tsc -b`, `oxlint`, `build`, guards; G1 on Tasks 2 to 10; G2 and fidelity on Tasks 12 and 13; merge into `batch/debt-candidate`. **Step 2:** add the two cron lines and registry rows (T-bill daily, peer median daily, class log daily) to the deploy guide inputs.

## QA rows

1. A debt fund's chart shows the peer line with its fund count and the "not an index" chip; the printed returns table sits below; a category with fewer than the minimum shows no line.
2. A liquid fund shows no Sharpe, with the reason; a medium fund shows Sharpe and modified duration; equity funds look as before.
3. The risk card's rate line names the T-bill and its average; stopping the T-bill job for six days sends an ATTENTION email.
4. Admin "Classes changed" lists a fund after an AMFI rename; an approved override changes its class everywhere the next day.

## Conflicts to resolve with the owner

1. **A second migration.** Spec section 8 says one migration; the class log (Q40) and the band thresholds (Q14) need two small tables. Confirm.
2. **The T-bill source is unknown until the spike (Task 1).** If it cannot be read automatically, Q37's fallback options were not chosen; the owner picks again.
3. **Admin "Debt files" (DA:2) is not built** because the pipelines screens were deferred on 2 Dec; the rating-column alert still emails (P1).
4. **The Reviewer role.** Q29 and Q40 together: the product owner signs off decisions, the CA approves overrides and the spread table as a role in the Admin panel; the screens say "the CA reviews tax-class overrides" as drawn.

## Self-review

Spec coverage: W5 is Tasks 6 to 8; W6 is Tasks 2 to 4; the Admin items of section 13 are Tasks 9, 10, 13; Q9 to Q14, Q33, Q37, Q38, Q40 are applied. Names defined here (`RiskFree`, `PeerMedianOut`, `overrides_for`) are consumed only by P4 and P5 as noted there.
