# Opus review brief: Task X0-1 (partitions 2027 and 2028 and the December guard)

**Status:** READY (written 7 Dec 2026, before Codex-1 reports). Use it once, after Claude has run the tests and G1 (Sonnet) is clean. This is one of the three Opus reviews in the program (X0-1, X2's J2 and pool rules, X4's metric library). Reviewer: Opus, fresh context, read-only. Claude fixes; Opus re-checks only the changed lines.

**Why it needs Opus:** the migration is the only change in Explore that can stop the whole app. After 1 Jan 2027 every price and transaction row dated 2027 has nowhere to go but the default partition (the old data), or the insert fails; the daily price job at 06:00 IST on 2 Jan 2027 is the deadline. It runs on a live Postgres with 22M price rows and cannot be rehearsed on the developer machine (SQLite is a no-op).

**Scope (read only these):** the branch diff of `batch/x0-partitions` against `batch/explore-candidate`: the unnumbered migration `x0_partitions.py`, `backend/app/services/ops/partition_guard.py`, `backend/scripts/jobs/partition_guard.py`, the one `job_catalog.py` line, the one `crontab.leapswitch` line, the two test files. Context: migration `0001_initial_schema.py` lines about 255 to 295 (the original partitions and `_default`), plan Task X0-1 in `Docs/superpowers/plans/2026-12-07-explore-x0-data-fixes-plan.md`.

## What to decide (answer each: OK, or the exact change)

1. **Rows that already sit in the default partition.** PostgreSQL refuses to attach a new partition whose range overlaps rows in the default partition. The migration must stop with a message naming the table and row count before creating anything, and must not move rows. Is the check run on **both** tables, for **both** years, and does it check the date range exactly (2027-01-01 up to but not including 2029-01-01), not by year of today? Is the stop a clean exception with nothing half-created (all in one transaction)?
2. **Locks and run time.** Creating a partition while a default partition exists scans the default partition for conflicting rows. How heavy is that on `nav_history_default` and `transactions_default` as they are today (the `_default` should be nearly empty), and what lock does it take on the parent while the daily NAV job may be inserting? State the lock levels and whether the migration can be run while the app is up, or must run in the deploy window. If it must wait, say so in one line for the staging guide.
3. **Indexes and constraints on the new partitions.** Do the parent's indexes, primary key and unique constraints (which must contain the partition key `date`) attach to the new partitions automatically, so lookups by scheme and date behave as in 2026? Check against what 0001 declares on the parent.
4. **`CREATE TABLE IF NOT EXISTS ... PARTITION OF`.** If a partition of that name exists with different bounds (someone created it by hand on staging), `IF NOT EXISTS` silently does nothing. Is that case detected, or at least covered by a test or a stated assumption?
5. **Dialect guard.** SQLite and any non-Postgres dialect: upgrade and downgrade are true no-ops (no error, no table). Confirm the check is on the migration's bind dialect, not on a settings flag.
6. **Downgrade.** It refuses if any of the four new partitions holds a row, with a message; with all empty it drops them. Confirm it never drops data and never touches `_default`.
7. **The guard.** `missing_partitions(db, today)` asks for `today.year + 1`; on 2027-12-01 it must name `nav_history_2028` and `transactions_2028` only when they are absent, read from `pg_inherits` by exact name, return `[]` on SQLite, and never raise (a guard that crashes is a silent failure). Is the alert path the same as `TBILL_SERIES_STALE`'s, with the word `PARTITIONS_MISSING`? Is the cron `30 7 * 12 *` valid, wrapped by the same `record-wrap.sh` as its neighbours (executable bit set in git: `git ls-files -s` shows mode `100755`), and its catalogue line expecting the run within 2 hours?
8. **Tests are honest.** The Postgres tests are written but not run by Codex; are they correct as written (use `tableoid::regclass::text`, a temporary 2027 row, rollback)? Does any test use today's date instead of an injected one?

## What not to review

Style, the other X0 tasks, and anything the plan marks as Claude's at numbering (the `HEAD_REVISION` literal, the revision number).

## Report back

A verdict line (`CLEAR`, or `FIX BEFORE MERGE` with the numbered items), then one line per point above. Findings only; no restating of the diff. Claude adds anything about lock timing or the deploy window to the carry-over list of the combined staging guide.
