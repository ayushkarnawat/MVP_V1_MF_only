# Handoff: explore-h1-6-jobs (H1-6: J1 price top-up and the gap repair (Tasks X1-7, X1-8))
**Status:** OPEN (7 Dec 2026, round 3). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x1-search-fund-page-plan.md` (Tasks X1-7 and X1-8); program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide").
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x1-jobs` (new worktree, branch `batch/x1-jobs`, cut from `batch/x1`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, then the plan's Tasks X1-7 and X1-8 and the master plan's "Names verified in `debt-rc`".

## Your task queue
Task X1-7, then Task X1-8 (the dry-run mode only), one report with a section per task.

## Already in your base (use, do not rebuild)
- `app/services/explore/normalise.py`, `held.py` (`held_scheme_ids(db, user_id)`, `held_by(db, user_id, scheme_ids)`); the not-held fund page (`app/services/fund_page/summary.py`: `_latest_cached_on_or_before`, `_latest_ter_for_scheme`, `_household_holds_scheme`); the Explore router skeleton `app/api/explore.py`; the mockup tool `Docs/orchestration/explore-mockups/packet_ref.py`.
- NOT in your base yet (another lane is building it): `app/services/explore/schemas.py` and `search.py`. **Keep your response models inside your own service module** (or a file named for your task); do not create `schemas.py`.

## Decisions already made (so you do not stop to ask)
- `explore.backfill_min_depth` is registered by another lane (Task X1-9). Read it through the existing settings service with a code default of 60 (a module constant `DEFAULT_BACKFILL_MIN_DEPTH = 60`), so your code works whether or not the spec is registered yet. Do not register it yourself.
- The AMFI file: the 06:15 scheme-master job (`scripts/jobs/refresh_scheme_master.py`) already parses it; find its parser and reuse it. If no reusable row type exists, define `AmfiRow` (dataclass: `amfi_code`, `nav: Decimal`, `nav_date: date`) in `nav_topup.py` and have the job script feed it. Find whether the downloaded file is kept; if it is, read that copy; if not, read the AMFI latest-NAV text once from the same URL constant the scheme-master job uses and say so under Decisions: that is allowed.
- Idempotent means a second run inserts 0 rows (unique on scheme, date). Unknown AMFI codes are counted, never raised. Prices are Decimal.
- `warm_nav_history`: depth rule = count of stored price dates >= min depth, concurrency limit 20 (an asyncio semaphore), one retry on failure. The held-fund refresh path stays behaviourally the same (existing tests green; run the synchronous ones and list the async ones under "For Claude to run:").
- Job registration: `job_catalog.py` line `explore-nav-topup`, schedule 06:17 daily, expected within 30 minutes, and the cron line in `crontab.leapswitch` wrapped by `record-wrap.sh` exactly like its neighbours (copy a neighbour; keep mode 100755 on any new script).
- X1-8 is only the `--dry-run` option on `backfill_scheme_nav_history.py` (list the funds that need history, write nothing, assert row counts unchanged); the run on the VM is the manager's step in the staging guide, not yours.

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED; "For Claude to run:"; "Decisions"; Postgres-only tests for the ledger; drift found).
