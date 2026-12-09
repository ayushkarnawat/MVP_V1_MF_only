# Scorer V2: Backend Implementation Plan (Codex lane)

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans, with the `model-orchestration` skill (per-task handoff doc, adversarial review gate). Read `2026-12-09-scorer-v2-master-plan.md` first (Global Constraints, Review Focus, gates, budget rules). Steps use checkbox syntax.

**Goal:** Fill `fund_score_v2` monthly from the built library, hold big moves for the owner, expose a fund-level score API, re-point Home, Insights and the PDF payload, and delete V1.

**Architecture:** A new package `backend/app/services/analytics/scorer_v2/` holds only universe, inputs, pipeline and persistence. It imports the metric library (`app/services/metrics/library.py`), the weights and bands (`app/services/explore/score_config.py`), the peer rule (`explore/peer_rule.py`) and the benchmark map (`explore/benchmarks.py`) from where Explore built them. **No second copy of any formula.** Everything is read from `batch/x4` (then `leapswitch-redesign` after G1).

**Tech Stack:** Python 3, SQLAlchemy, Alembic, pytest, Decimal arithmetic throughout (no float in any score path).

**Spec:** decisions file sections 1, 2, 5, 9, 12, 14; HTML page sections "Architecture", "Where the score shows", "Scorers to retire"; PDF §5 to §8, §9.4 (the fixture is already in `backend/tests/services/metrics/spec_9_4_fixture.py`).

## Global Constraints and Review Focus

As in the master plan (they apply to every task here).

## Working rules for every task

- **Cycle:** write the failing tests (Step 1), run them to see them fail for the right reason, implement (Step 2), run to green, commit (Step 3). A task's "Tests" list is the full set of names and the assertions that matter; the body is the worker's.
- Tests live under `backend/tests/services/analytics/scorer_v2/` unless named. Run targeted: `cd backend; python -m pytest -p no:cacheprovider -q <path>`. Codex cannot run `TestClient` API tests; Claude runs those (marked **[Claude runs]**).
- Before coding, read the one built file a task names, with `git show batch/x4:<path>`. Do not rewrite what exists; if a needed library function is missing, add it to `services/metrics/library.py` with its own test and say so in the report.
- Commit message ends with the attribution line the orchestrator gives; one commit per task.

---

### Task SB-1: Migration, `held_reason` and `published_at`

*Runs inside SB-7's Codex run, first, as its own commit (same handoff, lane and review).*

**Files:** Create `backend/alembic/versions/<ledger-number>_sv2_score_hold_columns.py`; Modify `backend/app/models/reference.py` (`FundScoreV2`); Test `backend/tests/models/test_fund_score_v2.py`.

**Produces:** `FundScoreV2.held_reason: str | None`, `FundScoreV2.published_at: datetime | None`; status values stay DRAFT / PUBLISHED / HELD.

- [ ] **Step 1: Tests:** `test_new_columns_nullable_and_default_none`; `test_status_check_constraint_still_rejects_other_values`; `test_downgrade_drops_only_the_two_columns` (run the existing migration test pattern in that file).
- [ ] **Step 2: Implement** the additive migration (table is empty) and the two mapped columns.
- [ ] **Step 3:** run the file green; commit `feat(sv2): hold columns on fund_score_v2`.

### Task SB-2: Universe and gates

**Files:** Create `scorer_v2/__init__.py`, `scorer_v2/universe.py`; Test `test_universe.py`.

**Consumes:** `explore.benchmarks.CATEGORY_BENCHMARK`, `explore.peer_rule.peer_flag`, `explore.peer_rule.pick_pool_rows`, `PoolRow`, `explore.normalise.option_kind`.
**Produces:**
```python
@dataclass(frozen=True)
class SchemeRef: scheme_id: UUID; amfi_code: str | None; plan_type: str; history_months: int
@dataclass
class PeerGroup:
    category_key: str; plan_type: str            # plan_type "DIRECT" | "REGULAR"
    full: list[SchemeRef]; provisional: list[SchemeRef]
    flag: PeerFlag                               # from peer_flag(len(full))
    not_scored: dict[UUID, str]                  # scheme_id -> existing NOT_SCORED text key
def build_universe(db: Session, as_of: date) -> list[PeerGroup]
```
Rules: only the 11 in-scope categories and Growth option; one row per (fund, plan) via `pick_pool_rows` (legacy class out, latest NAV, then longer history); `history_months` from the first stored NAV to `as_of`; full ≥ 84 returns, provisional 36 to 83, under 36 not scored; NULL or unclassified plan goes to `not_scored` with the plan-unknown key and is never pooled; a group with `peer_flag == "not_ranked"` scores nobody, **provisional funds included**.

- [ ] **Step 1: Tests:** `test_counts_5_6_9_10_full_funds` (5 gives `not_ranked`; 6 and 9 give `small_peer_group`; 10 gives `none`); `test_contra_style_group_scores_nobody_even_with_provisional_funds`; `test_null_plan_is_not_pooled_and_reason_is_plan_unknown`; `test_regular_and_direct_are_separate_groups`; `test_duplicate_growth_rows_pick_latest_nav_then_longer_history`; `test_out_of_scope_category_never_appears`; `test_history_under_36_months_not_scored`.
- [ ] **Step 2: Implement** `build_universe` with one query for schemes and one for first-NAV dates (no per-fund queries).
- [ ] **Step 3:** green, commit.

### Task SB-3: Inputs loader

**Files:** Create `scorer_v2/inputs.py`; Test `test_inputs.py`.

**Consumes:** `PeerGroup`, `analytics/risk_free.py` (new `risk_free_month_end_mean(db, month_ends) -> Decimal | None`, added in this task because `risk_free_for_period` averages daily values and falls back to 6.5%; see the SB-3 handoff resolution), tables `nav_history`, `benchmark_index_history` (TRI), `stock_*`/`fund_pe_monthly`/index P/E (migration 0081), `scheme_ter`.
**Produces:**
```python
@dataclass
class SeriesBundle:
    month_ends: list[date]                          # 85 month-ends ending at as_of (60-month-capable)
    nav: dict[UUID, list[Decimal | None]]           # aligned to month_ends; None = hole
    bench: list[Decimal | None]                     # TRI, never the price index
    rf_annual: Decimal | None                       # mean of month-end 91-day T-bill yields over the window, effective annual
    pe_fund_3m: dict[UUID, Decimal | None]          # mean of the last 3 month-ends' computed fund P/E
    pe_bench_3m: Decimal | None
    ter: dict[UUID, Decimal | None]                 # total TER for month t, not "latest"
def load_inputs(db: Session, group: PeerGroup, as_of: date) -> SeriesBundle
```
Decision D-SB1 (Claude, report to owner): a month-end NAV is the last NAV on or before the month's last calendar day and no more than 7 days older, else `None` (a hole). If an existing month-end helper in `services/analytics` already defines this, it wins.

- [ ] **Step 1: Tests:** `test_nav_hole_is_none_not_forward_filled_beyond_7_days`; `test_bench_uses_tri_series`; `test_rf_is_mean_of_month_end_tbill_yields`; `test_rf_none_when_series_empty` (no 6.5% fallback: assert the value is `None`); `test_pe_3m_mean_needs_all_three_months_else_none`; `test_ter_is_month_t`; `test_bulk_loads_use_constant_query_count` (assert query count does not grow with funds).
- [ ] **Step 2: Implement** with bulk queries per group.
- [ ] **Step 3:** green, commit.

### Task SB-4: Pipeline core (full run)

**Files:** Create `scorer_v2/pipeline.py`; Test `test_pipeline_full.py`, `test_pipeline_example.py`.

**Consumes:** `library.*`, `score_config` (find `combine` and `band_for` with `git grep -n "def combine\|def band_for" batch/x4`; do not reimplement), `SeriesBundle`, `PeerGroup`.
**Produces:**
```python
@dataclass
class FundResult:
    scheme_id: UUID; tier: Literal["FULL","PROVISIONAL"]
    raw: dict[str, Decimal | None]    # keys median, hit, capture, ir, sortino, relpe, ter
    comps: dict[str, Decimal | None]  # p_median, p_hit, p_capture, p_ir, p_sortino, s_pe, p_ter
    score: Decimal | None; band: str | None; rank: int | None; peer_count: int
    flags: list[str]; display_only: dict[str, str | None]; not_scored_reason: str | None
def score_group(group: PeerGroup, bundle: SeriesBundle, as_of: date) -> list[FundResult]
```
Method: per full fund, 84 monthly returns on a common window; Median/Hit from rolling returns at horizons {12, 36, 60} with recency weights; Capture, IR, Sortino with `bundle.rf_annual`; RelPE = `pe_fund_3m / pe_bench_3m` → `pe_score`; TER inverted before ranking; `percentile_average_rank` for the six percentile components within the group; a NULL raw value gives comp 50 + `DATA_INCOMPLETE:<metric>`; missing weight > 25% gives `not_scored_reason="too_much_data_missing"` (key from `NOT_SCORED_TEXT_KEYS`); rank 1 = best score, ties share the best rank; band from `band_for`.

- [ ] **Step 1: Tests:** `test_example_9_4_group_gives_nippon_77_7_rank_2_and_dsp_84_2` (build the group from `spec_9_4_fixture`, assert `plain(score,1)`, `band`, `rank`); `test_missing_ir_scores_50_flags_data_incomplete_ir_and_never_respreads`; `test_exactly_25_percent_missing_is_scored`; `test_30_percent_missing_not_scored`; `test_missing_rf_makes_sortino_null_not_6_5_percent`; `test_capture_null_when_under_12_down_months`; `test_zero_tracking_error_gives_null_ir`; `test_ties_take_average_rank_in_percentile`; `test_ter_lower_is_higher_percentile`; `test_pe_score_bounds_1_30_1_80`; `test_relpe_under_0_60_keeps_score_adds_pe_data_check`; `test_nav_hole_inside_window_makes_fund_not_full_tier` (Review Focus 2: the other funds' ranks are unchanged); `test_idempotent_pure_function` (same input twice gives equal results).
- [ ] **Step 2: Implement** `score_group`, one pure function plus small helpers; no DB access in this file.
- [ ] **Step 3:** green, commit.

### Task SB-5: Provisional run, peer flags, ranks

**Files:** Modify `scorer_v2/pipeline.py`; Test `test_pipeline_provisional.py`.

Rule (spec §6, decisions section 1): provisional funds (36 to 83 months) are scored on the latest 36 months with horizons {12: 1/3, 36: 2/3}, ranked against **all** peers (full and provisional) recomputed on those same 36 months; tier PROVISIONAL, flag `PROVISIONAL`, **rank `None`**. Full funds keep their 84-month result untouched. `peer_count` is the full-history count for both tiers. A group with 6 to 9 full funds gets `LOW_CONFIDENCE` on every row.

- [ ] **Step 1: Tests:** `test_provisional_fund_has_no_rank_and_flag_provisional`; `test_provisional_percentiles_use_all_peers_on_36_months`; `test_full_funds_results_identical_with_and_without_provisional_peers`; `test_horizons_for_provisional_are_one_third_two_thirds`; `test_low_confidence_flag_for_6_to_9_funds_only`; `test_group_under_6_full_returns_no_rows_at_all`.
- [ ] **Step 2: Implement** a second pass inside `score_group` (extract a helper `_run(window_months, horizons, funds)`); reuse, do not copy, the full-run code.
- [ ] **Step 3:** green, commit.

### Task SB-6: `display_only` record and `PE_DATA_CHECK`

*Runs inside SB-5's Codex run, second commit.*

**Files:** Modify `scorer_v2/pipeline.py`; Test `test_pipeline_display_only.py`.

`display_only` (strings, 1 dp, as the score card reads them; check `score_card.py` for the exact keys it expects): max drawdown, up capture, down capture, alpha, beta, R², tracking error, `ter_vs_median_bps`. Alpha is stored only if R² ≥ 0.70 for the group, otherwise `None` (spec §5.4 option); the others come from the library.

- [ ] **Step 1: Tests:** `test_display_only_keys_match_score_card_expectations` (import the key tuple from the card service; no duplicate list); `test_alpha_none_when_any_scored_fund_r2_below_0_70`; `test_ter_vs_median_in_bps_same_plan`.
- [ ] **Step 2: Implement.** **Step 3:** green, commit.

### Task SB-7: Persistence and the QA hold

**Files:** Create `scorer_v2/persist.py`, `scorer_v2/qa_hold.py`; Test `test_persist.py`, `test_qa_hold.py`.

**Produces:**
```python
@dataclass
class WriteSummary:
    as_of: date; rows: int; published: int; held: int; not_scored: dict[str, int]
    held_funds: list[tuple[UUID, Decimal, Decimal]]   # scheme_id, previous, new
    gaps: list[UUID]
def decide_status(previous_published: Decimal | None, new: Decimal | None) -> tuple[str, str | None]
def write_month(db: Session, as_of: date, results: list[FundResult], *, dry_run: bool = False) -> WriteSummary
```
Rules: only scored funds get a row; key `(scheme_id, as_of)` and an upsert so a rerun gives identical rows (rerun never touches a row already PUBLISHED or owner-kept; DRAFT and HELD rows are rewritten); `decide_status`: no previous PUBLISHED → PUBLISHED (first month, no hold); `abs(new - previous) > 15` → HELD with `held_reason=f"moved {delta:+.1f} points"`; otherwise PUBLISHED with `published_at=now`. A fund that had a PUBLISHED score last month and has no score now (data gap) gets a HELD row with `score=None`, `held_reason="data_gap"`, so the card shows the last published score with "Being reviewed"; read `explore/score_card.py` first and **stop and report** if the card cannot render this shape (do not change the card). `methodology_version = score_config.METHODOLOGY_VERSION`. `dry_run=True` writes nothing.

- [ ] **Step 1: Tests:** `test_first_month_publishes_everything`; `test_move_of_exactly_15_points_publishes`; `test_move_of_15_1_points_is_held_with_reason`; `test_rerun_is_idempotent_row_for_row`; `test_rerun_never_flips_published_or_kept_row`; `test_rerun_rewrites_held_row_when_score_changes`; `test_data_gap_creates_held_row_with_null_score`; `test_dry_run_writes_nothing_but_returns_summary`; `test_not_scored_funds_are_counted_by_reason_not_stored`; `test_provisional_rows_stored_with_tier_provisional_and_null_rank`.
- [ ] **Step 2: Implement.** **Step 3:** green, commit.

**Gate R1 (Opus) after SB-7.** Claude sends the SB-4 to SB-7 diff with the checklist in the master plan. Fixes return to Codex.

### Task SB-8: The monthly job

**Files:** Create `backend/scripts/jobs/scorer_v2_monthly.py`; Modify `backend/app/services/admin/job_catalog.py` (one `_job(...)` entry, plus its test in the catalog test file); Test `backend/tests/scripts/test_scorer_v2_monthly.py`.

Behaviour: `scorer_v2_monthly.py [--as-of YYYY-MM-DD] [--dry-run]`; default `as_of` = last day of the previous month in IST; for each `PeerGroup` from `build_universe`: `load_inputs` → `score_group`; collect results; `write_month` once. Catalog name `scorer-v2-monthly`, schedule `0 8 12 * *` (the 12th, after disclosures land about the 10th), expected minutes 30. Prints one summary block and, if any HELD, the line `SCORER_V2_ALERT held=<n>` exactly as `scripts/jobs/tbill_series_daily.py` prints its alert line (read that file for the mechanism `run-job.sh` turns into "attention"). Exit non-zero on an exception in one group only after the other groups finished and their results were written (one bad category never blocks the rest); the failed group is named in the summary.

- [ ] **Step 1: Tests:** `test_default_as_of_is_previous_month_end_ist`; `test_one_failing_group_does_not_block_others_and_exit_code_nonzero`; `test_alert_line_printed_only_when_held`; `test_dry_run_prints_summary_writes_nothing`; `test_catalog_entry_registered_with_name_and_schedule`.
- [ ] **Step 2: Implement.** **Step 3:** green, commit.

### Task SB-9: Admin hooks, publish and keep-held

**Files:** Create `backend/app/services/admin/scorer_v2_admin.py`; Modify the Admin API router that exposes actions (find where `today_debt.py` is registered with `register_today_provider`; follow that pattern) ; Test `backend/tests/services/admin/test_scorer_v2_admin.py`.

**Produces:**
```python
def held_scores(db: Session, on: date) -> list[HeldRow]            # status HELD and held_reason != "owner_kept"
def publish_held(db: Session, as_of: date, scheme_ids: list[UUID] | None, actor: str) -> int   # HELD -> PUBLISHED, sets published_at
def keep_held(db: Session, as_of: date, scheme_ids: list[UUID] | None, actor: str) -> int      # sets held_reason="owner_kept"; the old score keeps showing
```
`register_today_provider` entry titled with the count ("N scores waiting for your review") feeding "Needs a person". Both actions write the same audit record other Admin actions write (find the helper in `settings_admin.py`) and are owner-role only. No new Admin code paths for settings: if SB-8 needs none, register none.

- [ ] **Step 1: Tests:** `test_held_scores_lists_only_unresolved`; `test_publish_held_flips_status_and_stamps_time`; `test_keep_held_removes_from_list_and_keeps_old_score_visible`; `test_actions_require_owner_role`; `test_actions_write_audit_record`; `test_today_provider_registered_and_counts`.
- [ ] **Step 2: Implement.** **Step 3:** green, commit.

### Task SB-10: Fund-level score API **[Claude runs the API tests]**

*Amended 9 Dec: no new fund-page route and V1 routes untouched; the fund page card reads the existing `GET /explore/funds/{scheme_id}/score`; only `score_visible` and `GET /analytics/fund-scores` are new. Details in the SB-10 handoff.*

**Files:** Create `backend/app/api/fund_scores.py`, `backend/app/services/analytics/scorer_v2/visibility.py`, `backend/app/services/analytics/scorer_v2/held_funds.py`; Modify `backend/app/api/fund_page.py` (the `/fund-page/{scheme_id}/score` route now returns the V2 card), `backend/app/main.py` (router); Test `backend/tests/api/test_fund_scores.py`, `backend/tests/services/analytics/scorer_v2/test_visibility.py`, `test_held_funds.py`.

**Produces:**
```python
def score_visible(db: Session, on: date) -> bool     # setting explore.score_visible is true AND at least one PUBLISHED fund_score_v2 row exists
def held_fund_scores(db: Session, user_scope: ScopeRef, on: date) -> FundScoresPayload
# FundScoresPayload: rows[{scheme_id, fund_name, member, band, score, rank, peer_count, change, flags, state, text_key}], counts{scored, total, not_scored}, ranked_note
```
`GET /fund-page/{scheme_id}/score` returns exactly the `explore.score_card.score_card(...)` payload (one schema, one card); `GET /analytics/fund-scores` returns `FundScoresPayload` for the signed-in household scope (the same member and family scoping the holdings views use; reuse the loader `recompute.py` used for V1's per-fund rows). Rows are sorted by score descending, unscored last. `change` = this month's score minus the previous PUBLISHED month, 1 dp, None if no previous. **No portfolio number anywhere.** IDCW holdings resolve to the Growth twin (`idcw_growth_twin: true`). When `score_visible` is false both routes return `{status: "unavailable", reason: "score_off"}` and no row data.

- [ ] **Step 1: Tests:** `test_hidden_until_flag_on_and_a_published_month_exists`; `test_flag_on_but_no_published_month_is_hidden`; `test_fund_page_route_returns_card_payload_for_each_state` (ready, held, provisional, data_incomplete, small_peer_group, not_scored; reuse `fixtures/score.json` shapes); `test_fund_scores_counts_line_7_of_9_with_2_hybrid_not_scored`; `test_fund_scores_sorted_by_score_desc_unscored_last`; `test_no_portfolio_level_number_in_payload` (assert the keys); `test_idcw_holding_uses_growth_twin_and_flag`; `test_unknown_plan_holding_state_plan_unknown`; `test_member_scoping_matches_holdings_view`.
- [ ] **Step 2: Implement.** **Step 3:** Claude runs the API tests green; commit.

### Task SB-11: Home chip, weak-fund card, band-drop card

**Files:** Modify `backend/app/services/home/worth.py`, `worth_config.py`, `stored.py`, `schemas.py`; Test `backend/tests/services/home/test_worth_scorer_v2.py` (update fixtures under `backend/tests/fixtures/home/`).

Rules: `weak_fund` fires when a held fund's latest PUBLISHED band is Weak (was V1 tier 1); its one reason line comes from the weakest component: Performance (median or hit) → "Weak: trailed the {benchmark name} in most rolling 3-year periods"; Risk (capture) / Risk-adjusted (IR or Sortino) / Valuation / Cost get one sentence each in the same shape. A new card kind `band_drop` fires when a held fund's band is lower than the previous PUBLISHED month's ("{Fund} moved from Good to Average"). `scoreChip` carries the band word. The card payloads carry `reason_line` (weak card) and `drop_line` (band-drop card, includes `previous_band` and `band`) as plain strings; the frontend renders them as given. All new sentences are **drafted here, listed in the report, and go to the owner before merge** (Global Constraints). Nothing fires while `score_visible` is false.

- [ ] **Step 1: Tests:** `test_weak_card_fires_on_band_weak_with_performance_reason`; `test_reason_uses_weakest_bucket_for_each_bucket`; `test_band_drop_card_fires_once_per_drop_and_names_both_bands`; `test_no_card_when_band_rises_or_same`; `test_nothing_when_score_hidden`; `test_chip_carries_band_word`; `test_card_order_and_cap_unchanged` (existing "Worth a look" ordering rules hold).
- [ ] **Step 2: Implement.** **Step 3:** green, commit.

### Task SB-12: Insights, band-change line; move `_category_ter_context`

**Files:** Create `backend/app/services/analytics/category_ter.py` (move `_category_ter_context` out of `scorer.py` unchanged, update its callers); Modify `backend/app/services/fund_page/insights/engine.py`; Test `backend/tests/services/fund_page/test_insight_score_change.py`.

One new insight when a fund's published band changes month on month: "Score fell from Good to Average this month: capture weakened" (approved shape, decisions section 12 and the page). The trailing clause names the component with the largest percentile fall; rises read "Score rose from Average to Good this month: {component} improved". Engine no longer imports `scorer.py`.

- [ ] **Step 1: Tests:** `test_move_keeps_behaviour_of_category_ter_context` (existing tests moved, same assertions); `test_insight_on_band_fall_names_weakest_mover`; `test_insight_on_band_rise`; `test_no_insight_when_band_unchanged_or_hidden`; `test_engine_has_no_import_of_scorer_module`.
- [ ] **Step 2: Implement.** **Step 3:** green, commit.

### Task SB-13: PDF export payload

*Corrected 9 Dec: the backend does not build the export payload (the page assembles it in `AnalyticsView.tsx` and the backend stores it as given). SB-13 is a small front-end change; see the Codex-12 handoff.*

*Runs inside SB-12's Codex run, second commit.*

**Files:** Modify the export payload builder used by the M4 export (find with `git grep -n "export" backend/app/services/export*`; the section list is where the fund-page images and tables are assembled); Test next to its existing tests.

Add `fund_scores: FundScoresPayload | None` at the end of the payload (the same payload as `held_fund_scores`); `None` when hidden. Existing sections stay byte-identical.

- [ ] **Step 1: Tests:** `test_payload_has_fund_scores_last`; `test_payload_none_when_hidden`; `test_existing_sections_unchanged` (golden compare before and after).
- [ ] **Step 2: Implement.** **Step 3:** green, commit.

### Task SB-14: CAS and MF Central mapping checks

**Files:** Test `backend/tests/services/analytics/scorer_v2/test_holding_mapping.py`; Modify only if a test exposes a gap (`holding → scheme_id` mapping code; find with `git grep -n "scheme_id" backend/app/services/*import*`).

Both routes must resolve a holding to the same `scheme_id` (ISIN + plan + option) so Direct and Regular keep their own scores.

- [ ] **Step 1: Tests:** `test_cas_and_mfcentral_resolve_same_scheme_id_for_direct_and_regular`; `test_unclassified_plan_gives_plan_unknown_state`; `test_idcw_option_resolves_growth_twin`; `test_empty_isin_falls_back_to_name_and_amc_and_never_guesses_plan`.
- [ ] **Step 2:** fix only what fails, smallest change. **Status 9 Dec:** the CAS-side tests are merged; no production MF Central resolver exists (that plan is on hold), so the cross-route and empty-ISIN tests move to the MF Central plan. MF Central's `planMode`/`schemeOption` spike belongs to the on-hold MF Central plan; note it in the report, do not build it.
- [ ] **Step 3:** green, commit.

### Task SB-15: Input check, dry run, sanity report (manager runs on staging)

**Files:** Create `backend/scripts/scorer_v2_input_check.py`; Modify `scorer_v2_monthly.py` (the `--dry-run` report); Test `backend/tests/scripts/test_scorer_v2_input_check.py`.

Input check (read-only): for the last 3 month-ends, per group, counts of funds with 85 month-end NAVs, TRI present, 91-day T-bill history present, fund P/E present (and `no holdings` count), index P/E present, TER present. Prints PASS/FAIL per input. Sanity report (dry run): band spread per category and plan, flags per component, RelPE distribution (min, median, max), peer counts per group vs the Phase 0 table (Large Cap 24/24, Large & Mid 23/23, Mid 19/19, Small 18/17, Multi 7/8, Flexi 23/23, Focused 16/16, ELSS 30/30, Value 12/13, Contra 3/3 not scored, Dividend Yield 4/4 not scored; a difference of more than 1 is listed, not failed), and the count of rows held. The Phase 3 exit is: report reviewed by Claude, T10 and T11 (77.7 and 84.2) green in the unit suite, no group unexpectedly empty.

- [ ] **Step 1: Tests:** `test_input_check_reports_each_input_pass_fail`; `test_report_lists_count_differences_over_1`; `test_report_is_read_only` (no writes, no commits).
- [ ] **Step 2: Implement.** **Step 3:** green, commit. Claude writes the manager's run block (two commands) into the deploy guide.

### Task SB-17: Red tests, types, fixtures for each frontend card (before its packet)

For each card in the frontend plan, Codex delivers on the card's branch: the `*.props.ts` contract, a fixture JSON from the real API payload (golden), the api function and TS types, and red tests that fail until the component is built. Specified per card in the frontend plan ("Red tests Codex writes"). One commit per card; Claude reviews the contract and fixtures against the mockup before the packet is sent.

### Task SB-16: Retire V1 and the A09 leftovers (backend) — last

**Precondition:** SF-1 to SF-5 merged and green; the Switch-leak tests pass. **Files** (from "Scorers to retire", re-checked against the tree when the branch is cut):
- Delete `backend/app/services/analytics/scorer.py` and `backend/app/services/fund_page/score.py`; remove `FundScoreRow`, `PortfolioScoreSummary`, `AggregatePortfolioScoreResponse`, `ScoreResponse` from `analytics/schemas.py`; remove both old `/score` routes in `api/analytics.py`; remove the score section in `analytics/recompute.py`; rewire `home/worth.py`, `home/stored.py`, `fund_page/sections.py`, `insights/engine.py` (already off V1 by SB-11/12); fix `measure_fund_page_staging.py` and both clean-db scripts; delete `backend/tests/services/analytics/test_scorer.py`, `backend/tests/api/test_analytics_scorer_route.py` and V1 fixtures `fixtures/fund/score_computed.json`, `score_stored.json` if unreferenced.
- Legacy chain only V1 used: `POST /analytics/export/pdf`, `analytics/pdf_export.py`.
- New migration (ledger number) dropping `fund_scores`; also delete old `section='ranking'` rows with composite payloads if any remain. Keep migrations 0034 and 0048 and their guard tests.
- **Stays:** Category Average Comparison (`category_ranking.py`; V1 imports its helpers, keep them), Performance Ranking, `otherLogic.ts` percentile tones, `risk_metrics.py` (check its other callers first), news ranking, search relevance, holdings' credit ratings.

- [ ] **Step 1: Test first:** `backend/tests/test_no_legacy_scorer.py::test_forbidden_symbols_absent` greps `backend/app` and `frontend/src` for `compute_fund_score`, `SHOW_FUND_QUALITY_SCORES`, `FundScoreRow`, `PortfolioScoreSummary`, `FundRanking`, `fund_scores` (table name outside migrations) and asserts zero hits outside the migration files; run it red.
- [ ] **Step 2: Delete** as listed; run the full backend suite **once** in the background; fix import fallout.
- [ ] **Step 3:** Sonnet list check (one pass, the diff stat and the grep output only); commit. Frontend half is SF-6.
