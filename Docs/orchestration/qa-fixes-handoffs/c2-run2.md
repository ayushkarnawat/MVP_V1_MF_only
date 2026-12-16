# Handoff c2-run2: PASS 2: gold sentence and rate freshness, stamp duty (needs staging data answers)

**Worker:** Codex (backend only). **Folder:** `C:\Users\Dell\lanes\unifolio-q-c2`. **Branch:** `batch/q-c2-money-be`. **Base:** `gold-dispersion-rc7 (1680b5cf, plus the contracts commit)`. Alembic head on the base is `0097`.
**Rules:** `Docs/orchestration/ui-common-rules-codex.md`, then `Docs/orchestration/wave-common-rules.md` (wins where they differ), then `Docs/orchestration/2026-12-16-qf-common-rules-codex.md`.
**Contracts (frozen, do not rename a field):** `backend/app/schemas/qa_fixes.py`; fixtures in `Docs/orchestration/qa-fixes-fixtures/`.
**Spec:** the planning artifact `Docs/orchestration/2026-12-15-qa-ui-mockups.html` (item ids in each task header; it wins over the task text). Never touch `frontend/**`.
**Task queue (in this order, one commit-sized step at a time; Claude commits):** C2-3, C2-7.
Line numbers below come from tag `gre-rc5`; the base is newer. `git grep -n` the symbol first and report if the code already changed.

---

### Task C2-3: Gold sentence and rate freshness (GD-1) (pass 2)
**Files:** Modify `services/gold/same_money.py` (near line 57), `services/gold/benchmark.py` (`_rate`). Test: `test_gold_same_money_signs.py` (convert from `qa-synthetic-2026-12-15/gold-re`).
- [ ] Tests: `test_direction_down_when_value_falls`, `test_amount_is_absolute`, `test_rate_lookup_respects_freshness_window` (no row inside the window returns unavailable), `test_one_year_pct_null_under_365_days` (218-day history), `test_history_since_is_first_rate_date`. Starts after the manager checks the stored 24k rows. Implement, commit.

### Task C2-7: Stamp duty (GD-6) (pass 2)
**Files:** Create migration `0099_stamp_duty_rule_source.py` (adds `effective_from`, `source_url`); modify the stamp-duty service and `data/stamp_duty_rules.json`. Test: `test_stamp_duty_purchase_date.py`.
- [ ] Tests: `test_pune_80_lakh_male_urban` (5,60,000 duty plus 30,000), `test_pune_80_lakh_female_urban` (5,10,000), `test_rule_not_yet_effective_returns_needs_input`, `test_delhi_returns_no_rules_status`, `test_response_has_source`. The rate values and real effective dates come from a source the owner or the CA names (decisions D5, D6); do not guess them. Implement, commit.

---
**Owner decision (16 Dec):** C2-7 builds Maharashtra (Pune) only, and only from the official rate table with effective dates that the manager or CA supplies (`2026-12-16-qa-fixes-manager-checks.md`, item 10). Delhi stays `no_rules`. Never guess a rate. If the table is not supplied, finish C2-3 and report C2-7 as BLOCKED.

---
**Report:** the CODEX REPORT block from the rules file: per task DONE, PARTIAL or BLOCKED; tests that were RED first; exact commands and counts; anything the code showed that disagrees with the task; a "For Claude to run" list (every API/TestClient or Postgres test, every migration upgrade and downgrade).
