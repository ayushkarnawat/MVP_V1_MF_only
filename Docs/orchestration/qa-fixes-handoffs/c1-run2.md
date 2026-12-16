# Handoff c1-run2: Scorer insight-line reminder email and the admin_reminders migration

**Worker:** Codex (backend only). **Folder:** `C:\Users\Dell\lanes\unifolio-q-c1`. **Branch:** `batch/q-c1-scorer-be`. **Base:** `gold-dispersion-rc7 (1680b5cf, plus the contracts commit)`. Alembic head on the base is `0097`.
**Rules:** `Docs/orchestration/ui-common-rules-codex.md`, then `Docs/orchestration/wave-common-rules.md` (wins where they differ), then `Docs/orchestration/2026-12-16-qf-common-rules-codex.md`.
**Contracts (frozen, do not rename a field):** `backend/app/schemas/qa_fixes.py`; fixtures in `Docs/orchestration/qa-fixes-fixtures/`.
**Spec:** the planning artifact `Docs/orchestration/2026-12-15-qa-ui-mockups.html` (item ids in each task header; it wins over the task text). Never touch `frontend/**`.
**Task queue (in this order, one commit-sized step at a time; Claude commits):** C1-7.
Line numbers below come from tag `gre-rc5`; the base is newer. `git grep -n` the symbol first and report if the code already changed.

---

### Task C1-7: Scorer insight-line reminder email (artifact 5.3)
**Files:** Create migration `backend/alembic/versions/0098_admin_reminders.py`, `backend/app/models/admin_reminders.py`, `backend/app/services/admin/reminders.py`; modify the daily admin job to call `run_due_reminders(db, today)`. Test: `test_admin_reminders.py`.
**Interfaces:** Table `admin_reminders(id, key unique, message, earliest_date date, condition_key text, recipient text, sent_at timestamptz null, created_at)`; seed rows `scorer-insight-line` (earliest 2027-01-16, condition `published_score_months>=2`) and `scorer-insight-line-late` (earliest 2027-01-25, condition `published_score_months<2`). `run_due_reminders(db: Session, today: date) -> list[str]` returns keys sent.
- [ ] Tests: `test_not_sent_before_date`, `test_not_sent_when_condition_false_before_second_month`, `test_sent_once_when_due_and_condition_true`, `test_second_run_sends_nothing`, `test_late_email_sent_on_25_jan_when_still_one_month`, `test_audit_entry_written`. Expect FAIL.
- [ ] Implement via the existing mail service; condition counts distinct published `as_of` months in `fund_scores_v2`. Run service tests; Claude runs the migration upgrade and downgrade. Commit. Email wording is the mockup 15 text (copy rule: that text is approved with the artifact).

---

---
**Report:** the CODEX REPORT block from the rules file: per task DONE, PARTIAL or BLOCKED; tests that were RED first; exact commands and counts; anything the code showed that disagrees with the task; a "For Claude to run" list (every API/TestClient or Postgres test, every migration upgrade and downgrade).
