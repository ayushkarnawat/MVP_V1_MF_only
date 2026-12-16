# Handoff c1-run2b: C1-7 unblocked (both questions answered)

**Worker:** Codex (backend only). **Folder:** `C:\Users\Dell\lanes\unifolio-q-c1`. **Branch:** `batch/q-c1-scorer-be` (reuse). Rules as in `c1-run2.md`; do that handoff's task C1-7 in full with these two answers:

1. **Table name:** the handoff's `fund_scores_v2` was a typo. Use the existing model `FundScoreV2` (table `fund_score_v2`, `backend/app/models/reference.py`). "Published months" = the count of distinct `as_of` month values among its PUBLISHED rows (use the same published filter the Explore score card uses).
2. **Daily job:** yes, call `run_due_reminders` from the existing daily admin job `backend/scripts/jobs/verify_admin_audit.py` (registered as `admin-audit-verify-daily`), at the end, inside its own try/except so a reminder failure never fails or hides the audit result; log the failure. Add one test that the audit job still succeeds when the reminder step raises.

Everything else (migration 0098 `admin_reminders` after head 0097, two seed rows, once-only send, 25 January fallback) is as in `c1-run2.md`. Report: CODEX REPORT block; list the migration round-trip and Postgres checks under "For Claude to run".
