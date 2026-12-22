# Handoff c2-run3: Factsheets get 18 tries, only the month just ended

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-amc-c2`. **Branch:** `batch/amc-r2-c2` (reused). **Base:** c2-run2, checked and committed by Claude.
**Rules, in this order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-12-22-amc-common-rules-codex.md` (wins over both).
**Task text:** `Docs/superpowers/plans/2026-12-22-amc-pipelines-backend-plan.md`, only `### Task R2-2`. Do not read the rest of the plan or the artifact. Skip the commit step.

**Decided by Claude, so you need not ask**
- `refresh_fund_managers(db, today=None)`: `required_month` is the last day of the month before `today`; the stored `reference_period` stays the first day of `today`'s month, which is `factsheet_reference_period(required_month)`. The function does not check the day of the month: the crontab does.
- `_resolve_and_read` gets `required_month` as an optional keyword and passes it on. With `required_month`, the 45-day rule is replaced by the month rule; without it nothing changes.
- **Waiting:** only the reason `stale_month` counts as waiting, in the new field `FundManagerRefreshResult.amcs_waiting: int = 0`, not in `amcs_failed`. No `_alert` line before day 25. The job's log line gets `amcs_waiting=%d`.
- **On day 25 or later:** every house still without its factsheet, for any reason, is reported once with `degraded.record_degraded("AMC factsheets", "no_file_found", amc_name, <reason>)`. Import the module, not the function, so tests can replace it.
- **Other failures** (`no_factsheet_link`, `fetch_failed`, `not_a_factsheet`, `no_landing_url`, an exception) still count in `amcs_failed`. Their `FUND_MANAGER_ALERT` line e-mails the team, and 18 runs would send 18 e-mails, so `_alert` is called for them only when `today.day` is 8 or below, or 25 and above; on the days between, `logger.info` with the same words but without the token `FUND_MANAGER_ALERT`. `directory_failed` and `matching_collapsed` keep alerting every time.
- `house_has_factsheet`: true when any scheme of the house has a `SchemeFundManager` row for that `reference_period`. Such a house is skipped before any request and counts in none of the numbers.
- The job name `fund-managers-monthly` does not change: history and the time limit hang on it.

**Existing tests that state the old rule, and what may change**
- `test_amfi_factsheet_client.py`: tests that call `refresh_fund_managers(db_session)` run on today's real date or a replaced one. Pass a fixed `today` on day 8 (for example `date(2026, 10, 8)`), so their one `FUND_MANAGER_ALERT` line stays. In `test_rejected_amc_preserves_last_month` the case `stale_month` now gives `amcs_failed == 0`, `amcs_waiting == 1` and no alert line; the other three stay as they are.
- `tests/services/admin/test_today.py` line 102: the next run becomes `2026-12-08T00:30:00+00:00` (`NOW` there is 2 December).
- `tests/services/admin/test_cron.py` and `test_watcher.py` use `0 6 10 * *` only as an example string: leave them.
- `tests/services/explore/test_scheme_facts_extract.py` checks that the crontab columns line up: keep `$RUN` and the script path in the same columns.
- `frontend/**` has sample data with "10th, 06:00": not yours, leave it.

**Neighbouring tests to run:** `tests/services/analytics/test_amfi_factsheet_client.py`, `test_factsheet_retention.py`, `test_fund_manager_run8_sources.py`, `test_fund_valuation_layouts.py`, `tests/scripts/test_import_manual_fund_managers.py`, `tests/services/admin/test_job_catalog.py`, `test_today.py`, `test_cron.py`, `tests/services/explore/test_scheme_facts_extract.py`, `tests/test_deployment_config.py`.
**Most important to get right:** a November factsheet is never saved as January's, and a house already done is never downloaded again.
