# Handoff: explore-codex1-x0-partitions (Codex-1: 2027 and 2028 partitions and the December guard)
**Status:** OPEN (7 Dec 2026, wave 1 round 1). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x0-data-fixes-plan.md`; program rules `Docs/orchestration/2026-12-07-explore-common-rules.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x0-partitions` (worktree, branch `batch/x0-partitions`, cut from `batch/explore-candidate`, which is the tag `debt-rc` plus the Explore docs). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator).
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-07-explore-common-rules.md`, `Docs/superpowers/plans/2026-12-07-explore-master-plan.md` (Global Constraints and "Names verified in `debt-rc`"), then your plan, then the spec page `Docs/orchestration/2026-12-07-explore-feature-decisions-v4.html` only where the plan points.

## Your task queue (Claude says which one to start)
Task X0-1 (bundle H0-1). Time-critical: the 2027 partition must be live before 2 Jan 2027, 06:00 IST, so this lane is first in line for Claude's review.

## What the plan leaves to you (decisions made here)
- Name the partitions exactly as migration `0001_initial_schema.py` does (`nav_history_<year>`, `transactions_<year>`, range on `date`); read lines 255 to 295 of it first.
- The upgrade must stop with a clear message naming the table and the row count if `nav_history_default` or `transactions_default` already holds rows dated 2027 or 2028 (do not move them; that is a manual decision).
- SQLite: the migration and `missing_partitions` are no-ops that return cleanly.
- Alert word `PARTITIONS_MISSING`: copy the wiring of `TBILL_SERIES_STALE` in the debt code (`tbill_series_daily.py`, `job_catalog.py`).
- Cron `30 7 * 12 *` (daily in December); read `deploy/leapswitch/crontab.leapswitch` for the line format and the wrapper (`record-wrap.sh`, executable bit).
- Leave the `HEAD_REVISION` literal in `backend/tests/test_migrations.py` alone: Claude sets it at numbering.

## Report
End with the CODEX REPORT block from `wave-common-rules.md`: files changed, tests written and run (or BLOCKED with the one-line error), Postgres-only tests to add to the ledger list, open questions, drift found.
