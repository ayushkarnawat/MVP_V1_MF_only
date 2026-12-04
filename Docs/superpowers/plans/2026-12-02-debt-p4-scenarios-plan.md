# Debt P4: Scenarios for Debt Funds (W7) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax. Read `2026-12-02-debt-funds-master-plan.md` first, then `Docs/orchestration/wave-common-rules.md`. Packets follow `2026-12-01-mf-antigravity-packet-standard.md` with the debt reference.

**Goal:** Replace the guessed debt percentages in the hypothetical market scenarios with a duration-based rate shock and a rating-based credit shock, per fund and in rupees, and make the historical crisis windows use each debt fund's own NAV where it existed (labelled stand-in otherwise). Scenarios live on the Planning page (`features/planning/`).

**Architecture:** Two small pure functions give a fund's estimated move from its modified duration (P1 data), the scenario's rate change and per-rating spread widening; the scenario engine uses them for debt funds and keeps today's bucket assumption (labelled) for a fund with no duration. The rate and spread assumptions are dated settings with an approval step. The hypotheticals flag moves to the Admin feature flags.

**Tech Stack:** FastAPI, SQLAlchemy, pytest; React, TypeScript, Vitest.

**Spec:** `Docs/orchestration/2026-11-28-debt-funds-plan.html` v3: sections 3.1 to 3.3 of the 19 Nov list, 6 W7, 9 mockup `SC`, decisions Q15, Q16, Q17, Q29, Q40.

## Global Constraints

Inherits the master plan's. Specific: rate shock is `-modified_duration × rate change` and ignores convexity, labelled an estimate, never a forecast (Q15, Q16); credit shock is the rating's spread widening times the same duration; a fund with no duration is listed, not guessed (it shows today's bucket assumption with the label "assumption, no duration"); equity and gold assumptions are untouched; the scenario hypotheticals stay switched off until the product owner has reviewed the numbers (Q29); the assumptions are dated settings approved by the Reviewer role, never numbers in code (Q40); crisis windows: the fund's own NAV where it existed, the category median only where it did not, labelled (Q17); all Decimal.

## Review Focus

1. **A guess presented as a number:** a fund with no duration getting a precise-looking move. [Tasks 3, 4]
2. **Unapproved assumptions in production:** a draft spread table used by a live scenario. [Task 2]
3. **Own NAV that did not exist:** a fund launched after the window showing 0% as if it had been flat. [Task 5]
4. **Equity scenarios unchanged:** every historical and equity hypothetical number is identical to today's. [Task 4 parity test]
5. **A wound-up fund (NAV 0)** in a window: not a return. [Task 5]

**Waits for:** P1 merged (duration and rating data); the product owner's sign-off of the numbers before the flag is switched on (a release gate, not a build gate). **Base:** tag `mf-rc2` (no migration planned; if one is needed it takes 0070 or later at merge). **Branches:** `batch/debt-p4`, `-be`, `-rt`, clone `ag/debt-p4`.

## File Structure

| File | Responsibility |
|---|---|
| `backend/app/services/analytics/debt_scenario.py` (create) | `rate_shock_move`, `credit_shock_move`, `assumption_for` |
| `backend/app/services/analytics/scenario_engine.py` (modify: hypothetical branch ~line 345, `compute_scenario_results` line 135, `_held_results` line 89) | Debt formulas; own-NAV windows with labels |
| `backend/app/services/analytics/schemas.py` (modify) | Additive result fields |
| `backend/app/api/scenarios.py:30, 58` (modify) | Flag read through `hypotheticals_enabled` |
| `backend/app/services/analytics/scenario_flags.py` (create) | `hypotheticals_enabled(db)` |
| `backend/app/services/analytics/scenario_assumptions.py` (create) | Reading and seeding the dated settings |
| `backend/tests/services/analytics/test_debt_scenario.py`, `test_scenario_engine.py` (extend), `backend/tests/api/test_scenarios*.py` (extend) | Tests |
| `frontend/src/features/scenarios/HypotheticalResultView.tsx`, `StandardResultView.tsx`, `ResultParts.tsx`, `features/planning/sections/ScenarioDetail.tsx` (modify), types, copy, fixtures | Screens |

## Task list

| Task | What | Builder | Size |
|---|---|---|---|
| 0 | Lane setup; sign-off packet for the owner | Claude | S |
| 1 | Formulas | Codex-BE | S |
| 2 | Assumption settings and seeds | Codex-BE | M |
| 3 | Hypothetical engine integration | Codex-BE | M |
| 4 | Parity and the `rate_pp` parameter | Codex-BE | S |
| 5 | Crisis windows, own NAV and labels | Codex-BE | M |
| 6 | Flag moves to Admin flags | Codex-BE | S |
| 7 | Front end foundation and red tests | Codex-RT | M |
| 8 | Rate and credit rows, crisis labels (packet) | Antigravity | M |
| 9 | Gates and merge | Claude | S |

### Task 0: Owner sign-off packet (Claude)

- [ ] **Step 1:** write `Docs/orchestration/debt-p4-assumptions-for-signoff.md`: for each of the 5 hypothetical scenarios in migration `0037_seed_scenario_library.py`, the proposed `rate_change_pp` and `spread_pp` per rating bucket with a one-line reason and what it implies for a 3-year-duration fund; this is a finance assumption the product owner signs off (Q29). The numbers are drafts, stored unapproved in Task 2.

### Task 1: Formulas (Codex-BE)

**Produces** in `debt_scenario.py`: `def rate_shock_move(modified_duration: Decimal, rate_change_pp: Decimal) -> Decimal` (percent move, `-modified_duration × rate_change_pp`); `def credit_shock_move(modified_duration: Decimal, spread_pp: Decimal) -> Decimal` (the same shape); `def fund_move(modified_duration: Decimal | None, rate_change_pp: Decimal, rating_mix: dict[str, Decimal], spread_pp: dict[str, Decimal]) -> Decimal | None` (rate move plus the mix-weighted credit move; `None` when the duration is `None`).

- [ ] **Step 1: Write failing tests:** `test_rate_shock_known_answer` (3.10 years and +1.00 pp gives -3.10), `test_rate_cut_is_positive`, `test_credit_shock_weighted_by_mix` (mix 63% AAA at +0.25, 9% AA at +1.0, 2% A at +3.0, durations 3.10), `test_unknown_duration_returns_none`, `test_zero_duration_is_zero_not_none`.
- [ ] **Step 2:** run `pytest backend/tests/services/analytics/test_debt_scenario.py -v`; expect FAIL (not defined). **Step 3:** implement. **Step 4:** run; expect PASS. **Step 5:** commit.

### Task 2: Assumption settings and seeds (Codex-BE)

**Produces** in `scenario_assumptions.py`: `def get_rate_change_pp(db: Session, scenario_id: uuid.UUID, on: date | None = None) -> Decimal | None` and `def get_spread_pp(db: Session, scenario_id: uuid.UUID, on: date | None = None) -> dict[str, Decimal]`, reading the newest approved dated `app_settings` rows with keys `scenario.<scenario_id>.rate_change_pp` and `scenario.<scenario_id>.spread_pp.<rating_bucket>` (rating buckets from P1's `RatingBucket`); `def seed_draft_assumptions(db: Session, rows: list[tuple[uuid.UUID, str, Decimal]]) -> int` writes **unapproved** rows (`approved_by` null) from the Task 0 packet; a read of an unapproved row returns `None`.

- [ ] **Step 1: Write failing tests:** `test_unapproved_rows_not_used`, `test_newest_effective_row_wins`, `test_missing_key_returns_none`, `test_seed_writes_draft_rows_only`.
- [ ] **Step 2 to 5:** run, implement with `get_setting(db, key, default, *, on)` from `services/settings.py` (it reads approved rows only) and register the keys with `register_setting_family("scenario.", SettingSpec("decimal", Decimal("-100"), Decimal("100")))` from `services/admin/settings_admin.py`, guarded against `setting_spec_exists`; draft rows go in through the Admin settings writer's own path, not raw inserts; run, commit.

### Task 3: Hypothetical engine integration (Codex-BE)

**Modify** the hypothetical branch of `_async_get_scenario_result_for_household` (~line 345): for each held fund whose `classify_fund(...).asset_class` is Debt or Hybrid's debt part, when its duration (from `build_debt_profile`, P2) and the scenario's rate change are known, the move is `fund_move(...)`; otherwise today's bucket assumption applies and the row is marked `basis="assumption_no_duration"`. Result rows gain `debt_rows: list[DebtScenarioRow]` with `scheme_id, name, debt_type, modified_duration, value, move_pct, move_rupees, basis`. Equity, gold and the other buckets use today's code unchanged.

- [ ] **Step 1: Write failing tests** in `test_scenario_engine.py`: `test_debt_fund_move_uses_duration_and_scenario_rate`, `test_fund_without_duration_uses_bucket_assumption_and_label`, `test_total_row_is_value_weighted`, `test_equity_and_gold_rows_unchanged`, `test_scenario_without_approved_rate_change_falls_back_to_old_assumptions`.
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 4: Parity and the `rate_pp` parameter (Codex-BE)

**Modify** the scenario result route to accept `rate_pp: Decimal | None` (`+0.5, +1, +2, -1` from the mockup's switch; when present it overrides the scenario's stored rate change for the debt rows only; allowed values are the four presets so the cache key stays small).

- [ ] **Step 1: Write failing tests:** `test_rate_pp_overrides_for_debt_rows_only`, `test_rate_pp_outside_presets_is_422`, `test_every_historical_scenario_result_identical_to_stored_golden` (a golden file of today's historical results per scenario for a fixture household), `test_equity_hypotheticals_identical_to_stored_golden`.
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 5: Crisis windows with own NAV (Codex-BE)

**Modify** `compute_scenario_results` (line 135) and `_held_results` (line 89): for a debt fund, the window return is its own NAV return when the fund has NAVs on or before the window start and on or after the end; otherwise the category median over `canonical_category` peers that existed, with `basis="category_median"` and a label `Fund launched <year> · <category> peer median stand-in`; a NAV of 0 (wound-up or segregated) is not a price and the fund is listed as frozen or unavailable, never as a return.

- [ ] **Step 1: Write failing tests:** `test_own_nav_used_when_fund_existed`, `test_stand_in_label_names_launch_year_and_category`, `test_zero_nav_is_not_a_return`, `test_equity_funds_unchanged`, `test_franklin_frozen_schemes_still_frozen` (the six named schemes keep "frozen, no % given").
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 6: Flag moves to Admin flags (Codex-BE)

**Produces** `def hypotheticals_enabled(db: Session) -> bool` in `scenario_flags.py`: the Admin flag `scenario_hypotheticals` when a row exists, otherwise `settings.scenario_hypotheticals_enabled`; `api/scenarios.py` lines 30 and 58 use it.

- [ ] **Step 1: Write failing tests:** `test_flag_row_wins_over_env`, `test_env_used_when_no_row`, `test_hidden_hypothetical_returns_404_when_off`.
- [ ] **Step 2 to 5:** run, implement over `flag_enabled`, run, commit.

### Task 7: Front end foundation and red tests (Codex-RT)

**Files:** types for `debt_rows`, `basis` and `rate_pp`; API (`rate_pp` query); copy; fixtures built from wire samples of the real route (master Task M5; `fixtures/debtScenario.ts` holds the mockup's seven funds); red tests. **Strings (verbatim from `SC:2`):** `If interest rates rise`, `Estimate per fund: modified duration × rate change. Ignores convexity and credit moves.`, switch `+0.5%`, `+1%`, `+2%`, `−1%`; headers `Fund`, `Debt type`, `Mod. duration`, `Your value`, `Estimated move`, `In rupees`; total row `Your debt, total`; `If credit spreads widen` with rows `AAA & sovereign`, `AA`, `A & below` and `spread +0.25%`-style text from data; crisis card title from the scenario name; row notes `This fund's own NAV` and `Fund launched 2023 · Gilt peer median stand-in` (the second from data). **Owner-flagged:** the mockup's note `Spread assumptions per rating need sign-off (Q15).` is planning text and must not ship; the shipped note needs the owner's words (proposal: `Spread assumptions are estimates.`), and the label `assumption, no duration` is new.

- [ ] **Step 1: Write failing tests:** `HypotheticalResultView` `shows the rate table with total and negative moves in the negative colour` (`debt-scenario-rate-table`, `debt-scenario-row`, `debt-scenario-total`), `rate switch refetches with rate_pp` (`debt-scenario-rate-switch`), `fund with no duration shows the assumption label`, `credit card shows three rating rows` (`debt-scenario-credit-row`); `StandardResultView` `shows own NAV and stand-in labels per fund` (`debt-scenario-basis-note`); `a scenario with no approved assumptions shows today's view`.
- [ ] **Step 2:** run `wave-fe-check.sh debt-p4-rt test src/features/scenarios src/features/planning`; expect FAIL. **Step 3:** commit.

### Task 8: Rate and credit rows, crisis labels (Antigravity packet card)

**Reference:** `SC/02-proposed` (a full-width card with header, subtitle and the four-option segmented control; a six-column table with debt-type chips and a bold total row; below it two cards side by side: credit spreads and the crisis window), in the Planning frame (page title Planning, "Planning › Explore market scenarios"). `SC/01-today` is for contrast only. **Allowed files:** `HypotheticalResultView.tsx`, `StandardResultView.tsx`, `ResultParts.tsx`, `planning/sections/ScenarioDetail.tsx` (slots only), CSS, fixtures. **Test ids:** from Task 7. **Gate:** master Task M3 (1440x810, 1280x600, 1536x730, light and dark).

- [ ] **Step 1 to 3:** tests failing first, build with `wave-fe-check.sh ag-debt-p4 test|types|lint`, Claude's fidelity gate, commit.

### Task 9: Gates and merge (Claude)

- [ ] **Step 1:** G1 on Tasks 1 to 6; G2 and fidelity on Task 8; full affected sets, `tsc -b`, `oxlint`, `build`, guards. **Step 2:** the flag stays off in the deploy guide until the product owner approves the Task 0 numbers (the rows are approved in the Admin settings screen, maker and checker). **Step 3:** merge into `batch/debt-candidate`. **Step 4: Wiring audit:** the scenario result route answers `rate_pp` on the candidate; `hypotheticals_enabled` is the only reader of the flag in `api/scenarios.py`; the `scenario.` settings appear in Admin; a Postgres run of the scenario tests; no test uses a fixed current date; `check_wire.py` is clean.

## QA rows

1. With approved assumptions and the flag on, a hypothetical rate scenario shows a per-fund table with moves and a total in rupees; with the flag off nothing about hypotheticals shows.
2. Switching `+1%` to `+2%` doubles the rate move of every fund with a duration.
3. A fund with no duration shows the assumption label, not a precise move.
4. The IL&FS window: funds that existed use their own NAV; a fund launched later shows the stand-in label; the six frozen schemes still show "frozen".
5. Equity-only households see exactly the numbers they saw before.

## Conflicts to resolve with the owner

1. **The five hypothetical scenarios have no rate-change or spread numbers today,** only per-bucket percentages; Task 0 proposes numbers for your sign-off. Nothing is switched on without it.
2. **The mockup's note "Spread assumptions per rating need sign-off (Q15)"** is planning text; the shipped wording is yours to choose (proposal in Task 7).
3. **The mockup's rate switch (`+0.5%` to `-1%`)** adds a request parameter the existing page does not have; confirm the four presets.

## Self-review

Spec coverage: W7's rate shock, credit shock, own-NAV crisis windows, labels and the flag are Tasks 1 to 6; Q15, Q16, Q17 are applied, Q29 and Q40 shape Tasks 0 and 2. Names defined here (`fund_move`, `DebtScenarioRow`, `hypotheticals_enabled`) are not consumed by other plans.
