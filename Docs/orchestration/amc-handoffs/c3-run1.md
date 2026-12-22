# Handoff c3-run1: Expense ratios load in full

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-amc-c3`. **Branch:** `batch/amc-r2-c3` (new). **Base:** `leapswitch-redesign` at `fef5e1d7` plus this handoff. Alembic head `0100`.
**Rules, in this order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-12-22-amc-common-rules-codex.md` (wins over both).
**Task text:** `Docs/superpowers/plans/2026-12-22-amc-pipelines-backend-plan.md`, only the section(s) named below. Do not read the rest of the plan or the artifact.

**Do:** `### Task R2-5`. Skip the commit step. This branch belongs to Release 2 and is not deployed with Release 1.

**Checked by Claude, so you need not look it up**
- Today five pages are asked for at once and one failed page throws every page away (`_TerPageError`). The retry comment above `_TER_FETCH_CONCURRENCY` becomes wrong; rewrite it.
- Storage: use `build_s3_client()` from `app/services/import_/file_storage.py` and the bucket in `PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET`, as `_save_archive` in `portfolio_disclosure_client.py` does. Do not import that module's `_RAW_ARCHIVE_DISABLED` switch: a storage error here is logged and the run goes on without stored pages.
- `TerPageStore.save` also stores the time and AMFI's page count, for the three-day and changed-count rules.
- Waiting uses one injectable sleep function, so no test really waits.
- A complete run behaves exactly as today, including `_mark_checked_no_match`. Only a partial run skips it.
- "Three incomplete days" is counted from the stored pages' dates or a small marker object in the same folder; no new table and no new column.
- The alert is `record_degraded("Expense ratios", "incomplete", "<MM-YYYY>", detail)` from `app/services/admin/degraded.py`. The job still exits 1 on an incomplete day, as today.
- `--month` keeps working and uses that month's own stored pages.
- If the endpoint sends no `meta`, keep today's page-by-page path.

**Neighbouring tests to run:** `tests/services/analytics/test_amfi_ter_client.py`, `tests/scripts/test_refresh_ter_daily_exit.py`, `tests/core/test_inputs_ter_fallback.py`, `tests/services/admin/test_job_catalog.py`, `tests/test_deployment_config.py`.
**Most important to get right:** a partial day never clears or blanks an expense ratio that was there before.
