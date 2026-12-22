# Handoff c2-run1: Seven January reminders to three people

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-amc-c2`. **Branch:** `batch/amc-r1-c2` (new). **Base:** `leapswitch-redesign` at `fef5e1d7` plus this handoff. Alembic head `0100`.
**Rules, in this order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-12-22-amc-common-rules-codex.md` (wins over both).
**Task text:** `Docs/superpowers/plans/2026-12-22-amc-pipelines-backend-plan.md`, only the section(s) named below. Do not read the rest of the plan or the artifact.

**Do:** `### Task R1-5`, with the text in `## Appendix: reminder text for Task R1-5`. Skip the commit step.

**Checked by Claude, so you need not look it up**
- The e-mail sender already splits a comma-separated `to`, so one `send_email` call reaches all three people. Do not loop.
- `OPS_ALERT_EMAIL` is read from `os.environ` elsewhere (`app/services/admin/watcher.py:119`). Do the same in `recipients.py`. For the fallback use `owner_emails(db)` in `app/services/admin/degraded.py:126`; do not write a second owner query.
- `run_due_reminders` today picks a fixed subject for `scorer-insight-line` and the whole message for any other key. Keep both. Only keys starting with `amc-` get the new subject and body.
- The published-score query must not decide whether an `always` reminder is sent.
- The job runs at 02:20 India time, which is still the day before in UTC; `date.today()` in the container is therefore a day behind. Pass the India date to `run_due_reminders` only. The audit check stays as it is.
- Follow `alembic/versions/0098_admin_reminders.py` for the table shape. `earliest_date` is the date in the key.

**Neighbouring tests to run:** `tests/core/test_admin_reminders.py`, your own tests in `tests/test_migrations.py` (Claude runs the whole file), `tests/services/admin/test_degraded.py`, `tests/scripts` files that name `verify_admin_audit`.
**Most important to get right:** each reminder goes out once, on its India date, and a failed send never marks it as sent.
