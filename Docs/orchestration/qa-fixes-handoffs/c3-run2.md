# Handoff c3-run2: PASS 2: tax report failure and news links (need the manager's server checks)

**Worker:** Codex (backend only). **Folder:** `C:\Users\Dell\lanes\unifolio-q-c3`. **Branch:** `batch/q-c3-mf-explore-be`. **Base:** `gold-dispersion-rc7 (1680b5cf, plus the contracts commit)`. Alembic head on the base is `0097`.
**Rules:** `Docs/orchestration/ui-common-rules-codex.md`, then `Docs/orchestration/wave-common-rules.md` (wins where they differ), then `Docs/orchestration/2026-12-16-qf-common-rules-codex.md`.
**Contracts (frozen, do not rename a field):** `backend/app/schemas/qa_fixes.py`; fixtures in `Docs/orchestration/qa-fixes-fixtures/`.
**Spec:** the planning artifact `Docs/orchestration/2026-12-15-qa-ui-mockups.html` (item ids in each task header; it wins over the task text). Never touch `frontend/**`.
**Task queue (in this order, one commit-sized step at a time; Claude commits):** C3-5, C3-8.
Line numbers below come from tag `gre-rc5`; the base is newer. `git grep -n` the symbol first and report if the code already changed.

---

### Task C3-5: Tax report failure (MF-8) (pass 2)
- [ ] Step 1 is manager check 1 (the job's `error_code` and the log). Write `test_report_create_conflict_codes` (409 and 429 return distinct codes the dialog can show) now; implement the real cause fix only after the diagnosis names it, with a test that reproduces it.

### Task C3-8: News links (EX-4) (pass 2)
**Files:** Modify `services/explore/fund_updates.py` (lines 34 to 35 and 114). Test: `test_fund_updates_url.py`.
- [ ] Tests: `test_templated_item_links_to_holdings_tab`, `test_item_without_source_has_url_null`. Implement; running the news job is the manager's check 6. Commit.

---
**Report:** the CODEX REPORT block from the rules file: per task DONE, PARTIAL or BLOCKED; tests that were RED first; exact commands and counts; anything the code showed that disagrees with the task; a "For Claude to run" list (every API/TestClient or Postgres test, every migration upgrade and downgrade).
