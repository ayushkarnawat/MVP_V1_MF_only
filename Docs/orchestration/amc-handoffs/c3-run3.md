# Handoff c3-run3: The gold rate fills its own gaps

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-amc-c3`. **Branch:** `batch/amc-r2-c3` (reused). **Base:** c3-run2, checked and committed by Claude.
**Rules, in this order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-12-22-amc-common-rules-codex.md` (wins over both).
**Task text:** `Docs/superpowers/plans/2026-12-22-amc-pipelines-backend-plan.md`, only `### Task R2-6`, Steps 2 and 3. Do not read the rest of the plan or the artifact. Skip Step 1 (Claude's) and the commit.

**Decided by Claude, so you need not ask**
- **A gap** is a weekday from `end - days + 1` to `end` where at least one scheme of `eligible_etf_scheme_ids(db)` has a `nav_history` row with `nav > 0`, and `metal_rates` has no gold `24k` `etf_nav_derived` row. A holiday has no such price, so it is never a gap. `missing_rate_dates` returns them oldest first.
- **Order in `main()`:** weekend exit as today; then the look-back up to the day before the target, one `backfill(db, start=d, end=d)` per gap, committed on its own; then the target as today. A failed target never undoes a filled gap, and a failed look-back is logged and never stops the target.
- **A gap still empty after its `backfill`:** `record_degraded("Gold rate", "gap_not_filled", d.isoformat())` from `app/services/admin/degraded.py`, and go on. It reaches the daily digest once; it does not change the exit code.
- **The look-back is skipped** with `--on`, `--file` or `--backfill-from`: those stay exactly as they are.
- **Second run:** a new job `gold-rate-daily-retry`, `30 10 * * *`, same script, no flag, in the crontab (directly under the 07:00 line) and in the catalogue, like `nav-daily-retry-1`.
- **No double e-mail on a holiday:** the 07:00 line gets the new flag `--early`. With it, "no gold ETF NAV dated the requested date" is logged as `gold-rate-daily waiting date=...` and exits 0, because the 10:30 run asks again. Without the flag it exits 1, as today. Give that one case its own exception class (a subclass of `RateUnavailable`, in this script). Every other error exits 1 in both runs.
- **A good day's second run:** when no `--on`, `--file` or `--backfill-from` is given and all four purities already have a rate for the target, do the look-back, then log and exit 0 without downloading or writing.
- No change to `app/services/metals/**` unless a test proves it is needed.

**Existing tests:** `test_alert_email_on_low_confidence_day` counts all rate rows; if the look-back adds rows from the sample prices, count the target day only. `test_job_refuses_when_no_etf_nav_dated_today` stays as it is (no flag, exit 1).
**Neighbouring tests to run:** `tests/scripts/test_refresh_metal_rates_daily.py`, `tests/services/metals/test_engine.py`, `test_history.py`, `test_nav_gap_calibration.py`, `tests/services/admin/test_job_catalog.py`, `test_cron.py`, `test_today.py`, `tests/test_deployment_config.py`. For Claude to run: `tests/services/metals/test_postgres.py`.
**Most important to get right:** a date that already has a rate is never rewritten by the look-back.
