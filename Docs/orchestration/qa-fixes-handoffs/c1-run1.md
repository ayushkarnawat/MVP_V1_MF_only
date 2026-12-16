# Handoff c1-run1: Scorer fixes: plan label, cost fallback, admin reasons, V1 gating, rank precision, not-scored reasons

**Worker:** Codex (backend only). **Folder:** `C:\Users\Dell\lanes\unifolio-q-c1`. **Branch:** `batch/q-c1-scorer-be`. **Base:** `gold-dispersion-rc7 (1680b5cf, plus the contracts commit)`. Alembic head on the base is `0097`.
**Rules:** `Docs/orchestration/ui-common-rules-codex.md`, then `Docs/orchestration/wave-common-rules.md` (wins where they differ), then `Docs/orchestration/2026-12-16-qf-common-rules-codex.md`.
**Contracts (frozen, do not rename a field):** `backend/app/schemas/qa_fixes.py`; fixtures in `Docs/orchestration/qa-fixes-fixtures/`.
**Spec:** the planning artifact `Docs/orchestration/2026-12-15-qa-ui-mockups.html` (item ids in each task header; it wins over the task text). Never touch `frontend/**`.
**Task queue (in this order, one commit-sized step at a time; Claude commits):** C1-1, C1-2, C1-3, C1-4, C1-5, C1-6.
Line numbers below come from tag `gre-rc5`; the base is newer. `git grep -n` the symbol first and report if the code already changed.

---

### Task C1-1: Plan label in one case (SC-1)
**Files:** Modify `backend/app/services/explore/score_card.py` (near line 184). Test: `test_score_card_plan_label.py`.
**Interfaces:** Produces `plan: Literal["direct","regular"]` in the score-card payload (Contract A).
- [ ] Write `test_plan_label_direct_when_stored_uppercase` (stores `"DIRECT"` as the real writer does; asserts payload `plan == "direct"`) and `test_plan_label_regular`. Run, expect FAIL.
- [ ] Return the lower-cased plan from the service. Run, expect PASS. Commit.

### Task C1-2: Cost part uses the latest non-null expense ratio (SC-2)
**Files:** Modify `backend/app/services/analytics/scorer_v2/inputs.py` (near line 83). Test: `test_inputs_ter_fallback.py` (convert the SCB probe from `qa-synthetic-2026-12-15/scorer/test_qa_scorer.py`).
**Interfaces:** Produces `ter_for(scheme_id, score_date) -> TerValue(value: float, month: date, stale: bool)` used by the cost part; `stale` is true when the month is older than the score month.
- [ ] Tests: `test_cost_uses_latest_non_null_before_score_date` (rows: Oct 0.70, Nov NULL, plus Nov 0.69 on a second fund; assert 0.70 with `stale=True` for the first, 0.69 `stale=False` for the second), `test_cost_missing_everywhere_is_neutral_50`. Expect FAIL.
- [ ] Implement the lookup with the same rule the stat band uses. Run, expect PASS. Commit. **Republish of November scores is a separate manual correction run (pass 2, owner decision D13), not part of this task.**

### Task C1-3: Admin Scorer review names the missing condition (SC-3)
**Files:** Modify the admin scorer review service. Test: `test_admin_scorer_incomplete_reasons.py`.
**Interfaces:** Produces `incomplete_reason: "pe_missing_month:<YYYY-MM>" | "equity_coverage_below_60" | "ter_missing" | null` per fund row.
- [ ] One test per reason, each asserting the string for a constructed fund. Expect FAIL, implement, expect PASS. Commit.

**NOTE for C1-4 (Claude checked the base):** the base already contains `sv2-retire` (migration 0097 drops the V1 table) and `git grep` finds no V1 score route in `analytics.py` or the fund-page API. Verify by calling `git grep -n "/score"` over `backend/app/api`; if no V1 score route is reachable, mark C1-4 DONE with the note "already retired" and write only `test_v1_score_routes_absent` (asserts the two paths return 404). Do not add a gate.

### Task C1-4: V1 score routes return 404 when the switch is off (SC-4)
**Files:** Modify `backend/app/api/analytics.py` (near line 42) and the fund-page score route. Test: `test_v1_score_routes_gated.py` (API test, Claude runs).
- [ ] `test_v1_score_routes_404_when_score_visible_off` (both routes), `test_v1_score_routes_unchanged_when_on`. Verify first against tag `sv2-retire-rc4` that this is not already fixed; if it is, close the task. Implement the check using the existing `explore.score_visible` setting. Commit.

### Task C1-5: Rank on full precision (SC-7)
**Files:** Modify `scorer_v2/persist.py` (ranking). Test: `test_rank_full_precision.py`.
- [ ] `test_ranks_73_04_73_01_72_94` asserts ranks 1, 2, 3 while displayed scores are 73.0, 73.0, 72.9; `test_equal_full_precision_share_rank` asserts two equal scores share rank 1 and the next is rank 3. Implement, commit.

### Task C1-6: Reason codes (SC-6, covers owner item 1)
**Files:** Modify `score_card.py` `_not_scored_reason` (lines 91 to 97). Test: `test_not_scored_reason_codes.py`.
**Interfaces:** Produces `not_scored_reason(category: str | None, *, plan_known: bool, history_months: int | None, group_size: int | None, data_complete: bool) -> NotScoredReason | None`.
- [ ] Parametrised test `test_reason_by_category`: category to code: liquid funds `liquid`; Arbitrage `arbitrage`; any debt category `debt`; "Other Scheme - Index Funds" and ETFs `index`; Sectoral/Thematic `sectoral_thematic`; Aggressive Hybrid, Balanced Advantage, Multi Asset, Equity Savings `hybrid`; Solution Oriented `solution_oriented`; International fund of funds `fund_of_funds`; and for the 11 scored equity categories `history_under_3_years`, `small_group`, `plan_unknown`, `data_missing` by their inputs, else `None`. Add `test_permanent_reasons_have_show_disclaimer_false_card` (permanent reasons produce no card payload). Expect FAIL, implement, expect PASS, commit.

---
**Report:** the CODEX REPORT block from the rules file: per task DONE, PARTIAL or BLOCKED; tests that were RED first; exact commands and counts; anything the code showed that disagrees with the task; a "For Claude to run" list (every API/TestClient or Postgres test, every migration upgrade and downgrade).
