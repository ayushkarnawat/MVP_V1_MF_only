# Handoff c1-run5: One named alert per house, part B (the holdings side)

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-amc-c1`. **Branch:** `batch/amc-r2-c1` (your R2-1 is committed; Claude has merged part A from lane 2 in).
**Rules, in this order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-12-22-amc-common-rules-codex.md` (wins over both).
**Task text:** `Docs/superpowers/plans/2026-12-22-amc-pipelines-backend-plan.md`, only `### Task R2-3`. Do not read the rest of the plan or the artifact. Skip the commit step. This handoff wins where the two differ.

**Part A exists; use it and do not rewrite it:** `app/services/analytics/house_alerts.py` (`alert_kind`, `house_detail`, `report_house`, `close_house`, `held_by_users`). See how `amfi_factsheet_client.refresh_fund_managers` calls it, also that a failing helper never stops the job. You may add a missing cause to `MAP`/`house_detail`; list each one.
**You change:** `portfolio_disclosure_client.py`, `scripts/jobs/refresh_portfolio_disclosures_daily.py`, their tests, `tests/scripts/test_refresh_jobs_summary.py`, and `house_alerts.py` only for causes. Import `house_alerts` inside the function if a module-level import is circular.

**Decided by Claude, so you need not ask**
1. **A failed house** is reported once per run, where its `failed` outcome is written, also in the `except` branch and for `name_not_in_scheme_master`: `report_house("holdings", amc_name, alert_kind(cause), house_detail(cause, users), today=effective_today)`. `cause` is the most common entry of `failure_causes` (ties by name), not the joined text of `_summarise_causes`. An empty list means `parse_or_code_error`.
2. **A by-hand house** with rows waiting for the target month is reported as `due_by_hand` (cause `manual_upload_pending`) from day 10 on every run, not only on the days of `_ALERT_DAYS`. One with nothing waiting calls `close_house`.
3. **A good house** (`written`, or `up_to_date` with the target month in the database, also when loaded by hand) calls `close_house` before its commit. `up_to_date` with only last month stored (`target_month_not_published`) does **not** close; from day 10 it is reported as `no_file_found`. `waiting` does nothing.
4. **The log lines stay exactly as they are** (`PORTFOLIO_DISCLOSURE_ALERT`, `PORTFOLIO_DISCLOSURE_OUTCOME`). `sheet_date_differs`, `parse_error` and `unmatched_scheme` stay log lines only.
5. **File storage switched off** (`_RAW_ARCHIVE_DISABLED` true at the end of the run): `degraded.record_degraded("AMC holdings", "storage_failed", "All fund houses", "The original files could not be kept")`, on any day. A run that ends with storage working clears that row. This replaces the empty third value in the plan's test.
6. **Result:** `success` is false when at least one automatic house was tried and none ended as processed or waiting. `PortfolioDisclosureRefreshResult` gets `by_hand: int = 0`, the by-hand houses still waiting.
7. **The job script** prints `emit_summary(done=, waiting=, failed=, by_hand=, schemes_saved=)`; `main()` returns 1 when `success` is false, otherwise 0, and the file ends with `sys.exit(main())`. An exception still ends the job as today. Pruning and the queue rows work as today.
8. **Speed:** `held_by_users` is called once per run.

**Tests:** the plan's `test_storage_switch_off_is_reported`, `test_no_house_processed_is_not_success`, the holdings half of `test_both_jobs_print_job_summary`, and one test for each of points 1, 2, 3 and 7. In tests replace `record_degraded`, or read `degraded_parts`; nothing may reach a real website.
**Neighbouring tests to run:** `test_portfolio_disclosure_client.py`, `test_portfolio_disclosure_manual.py`, `test_portfolio_disclosure_first_run_fixes.py`, `test_house_alerts.py` (all in `tests/services/analytics`), `tests/scripts/test_refresh_portfolio_disclosures_daily.py`, `test_refresh_jobs_summary.py`, `test_audit_disclosures.py`.
**Existing tests:** list every expectation you change, with old and new value.
**Most important to get right:** every house that is late on day 10 or after is named once with its real reason, and a house that has its month is never listed.
