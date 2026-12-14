# Handoff: sv2-codex11-job (Codex-11: SB-8 the monthly job and SB-15 input check and dry-run report, one bundle)
**Status:** OPEN (9 Dec 2026, wave 2). **Parent plan:** `Docs/superpowers/plans/2026-12-09-scorer-v2-backend-plan.md`, Tasks SB-8 and SB-15 (read both); rules `Docs/orchestration/2026-12-09-sv2-common-rules.md` (read "Decide and report").
**Work in:** `C:\Users\Dell\lanes\unifolio-sv2-job` (worktree, branch `batch/sv2-job`, cut from `batch/sv2`). Never in the main checkout. **Worker:** Codex. **Reviewer and committer:** Claude.
**Read first:** `Docs/orchestration/ui-common-rules-codex.md`, `wave-common-rules.md`, `2026-12-07-explore-common-rules.md`, `2026-12-09-sv2-common-rules.md`.

## Facts checked in the code (9 Dec; the pipeline is merged and reviewed)
- Public entry points (all in `backend/app/services/analytics/scorer_v2/`): `universe.build_universe(db, as_of) -> list[PeerGroup]`, `inputs.load_inputs(db, group, as_of) -> SeriesBundle`, `pipeline.score_group(group, bundle, ...)`, `persist.write_month(db, results, as_of, ...) -> WriteSummary` (has `.gaps`, a held count and the not-scored `Counter`; read its fields and the exact signatures before you write the job; **do not guess them**). A missing risk-free input makes the run abort before any write (R1 fix 7): the job must exit non-zero and print one clear line `SCORER_V2_ALERT risk_free_missing` for it.
- Job registry: `backend/app/services/admin/job_catalog.py` (`_job(name, cron, script, *args, expected=, late=, display=)`; see line 87 `explore-metrics`). The alert mechanism: scripts print a line the cron wrapper emails; `scripts/jobs/tbill_series_daily.py` logs `BENCHMARK_ALERT ...` via `logger.warning`. Read that file and `scripts/jobs/explore_metrics.py` (the closest job: it has a summary block and exit codes) and copy their structure (argument parsing, session handling, IST date helper).

## Task 1: SB-8 (as the plan says, with these decisions)
- `backend/scripts/jobs/scorer_v2_monthly.py [--as-of YYYY-MM-DD] [--dry-run]`; default `as_of` = last day of the previous month in IST; for each group `load_inputs` then `score_group`; one bad group (exception) never blocks the rest: collect, write the others once, then exit non-zero naming the failed groups.
- Catalog entry in `job_catalog.py`: name `scorer-v2-monthly`, cron `0 8 12 * *`, `expected=30`, `display="Scorer V2 monthly"`; update the catalog test(s) that count or list jobs.
- Alert lines (one logger.warning line each, same style as the tbill job): `SCORER_V2_ALERT held=<n>` when any row was held; `SCORER_V2_ALERT gaps=<n>` when `WriteSummary.gaps` is non-empty (list up to 10 as `category:month` in the summary block, not in the alert line); `SCORER_V2_ALERT group_failed=<names>`; `SCORER_V2_ALERT risk_free_missing`.
- The summary block: as_of, groups total, scored, held, not scored by reason, flags by component, gaps, failed groups, seconds.
- `--dry-run`: runs everything, prints the summary **and the SB-15 report below**, writes nothing, commits nothing (assert in the test with a session that raises on `commit`).
- No new setting, no migration.

## Task 2: SB-15 (as the plan says)
- `backend/scripts/scorer_v2_input_check.py` (read-only; prints PASS/FAIL per input for the last 3 month-ends, per group) and the dry-run report inside the job module (band spread per category and plan, flags per component, RelPE distribution min/median/max, peer counts per group against the Phase 0 table in the plan, differences over 1 listed not failed, rows held count). Put the report builders in `scorer_v2/report.py` so both scripts and the tests call one implementation.

## Tests (names from the plan, plus)
SB-8: `test_default_as_of_is_previous_month_end_ist`, `test_one_failing_group_does_not_block_others_and_exit_code_nonzero`, `test_alert_line_printed_only_when_held`, `test_gaps_alert_line`, `test_risk_free_missing_alert_and_nonzero_exit`, `test_dry_run_prints_summary_writes_nothing`, `test_catalog_entry_registered_with_name_and_schedule`. SB-15: `test_input_check_reports_each_input_pass_fail`, `test_report_lists_count_differences_over_1`, `test_report_is_read_only`. Postgres-only or TestClient tests: write them, list under `For Claude to run:`.

## Report
CODEX REPORT block per `wave-common-rules.md`; Decisions; the exact two commands the manager will run on staging (the input check, then the dry run) under `Manager commands`.
