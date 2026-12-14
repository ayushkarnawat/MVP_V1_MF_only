# Opus review brief: Task X2-6 (J2, the metrics job) and the pool rules (X2-2, X2-5)

**Status:** READY (written 7 Dec 2026, before Codex reports). Use it once, after Claude has run the tests and G1 (Sonnet) is clean. One of the three Opus reviews in the program (X0-1 done, this one, X4's metric library). Reviewer: Opus, fresh context, read-only. Claude fixes; Opus re-checks only the changed lines.

**Why it needs Opus:** J2 computes every number on the category, fund house and compare pages for all live funds, nightly, on a small VM, and every later screen trusts its table. A wrong peer pool, a wrong period or a wrong benchmark is silent: nothing fails, the numbers are just wrong. The pool rule also decides which funds get a rank at all.

**Scope (read only these):** the branch diff of `batch/x2-j2` against `batch/x2`: `backend/app/services/explore/metrics_job.py`, `backend/scripts/jobs/explore_metrics.py`, the `job_catalog.py` and `crontab.leapswitch` lines, the tests. Context, unchanged but part of what J2 relies on: `peer_rule.py`, `benchmarks.py`, `load_pool` in `scheme_universe.py`, the `ExploreFundMetrics` and `FundScoreV2` models (migrations 0078, 0079), plan Tasks X2-2 to X2-6 in `Docs/superpowers/plans/2026-12-07-explore-x2-metrics-categories-plan.md`, and `Docs/Scorer-V2/2026-12-03-scorer-v2-decisions-and-resolutions.md` (peer pool rules, section on pools).

## What to decide (answer each: OK, or the exact change)

1. **Pool membership.** Does the pool for a fund contain exactly the funds the rules say (same SEBI category string, same plan type, Growth option, no IDCW or bonus, no side pockets, no legacy class, history long enough)? One fund counted twice (two options, or a family with two keys) changes every rank. Check the `fund_key` de-duplication and what happens when `family_key` is null.
2. **Rank rule.** Fewer than six funds: returns shown, no rank. Is the threshold read from `debt.peer_min_funds` with default 6, and is the count taken after de-duplication and after dropping funds without the needed history? Are ties ranked the same way the fund page ranks them?
3. **Periods.** Anchor dates are month and year offsets from the latest common price date. Is each period null when the fund is too young (never extrapolated), and is the same latest date used for every fund in a pool so returns are comparable? Is the fund page's return function really reused, not copied, and does a spot check agree to 6 decimals?
4. **Benchmark.** Is the raw SEBI category string passed to `benchmark_for` (not a normalised key)? What happens for a category with no mapping: null columns plus a data flag, never a wrong index?
5. **Per-pool commit and memory.** A failed pool must not roll back earlier pools or leave a half-written pool (the upsert and commit are per pool; a failure rolls back that pool only). Are objects released between pools? Is there any N+1 query inside the per-fund loop (one price query per fund would take hours on 22M rows)?
6. **Lock and refusals.** The advisory lock key is a constant and is released on every exit path including exceptions; a crashed run does not leave the lock held (session-level lock on a connection that closes). The refusals (gap repair not done, stale prices) write nothing and exit 0 with a log line.
7. **Writes.** Only `explore_fund_metrics` and `job_runs`. Rows for funds that left the live set are marked, not deleted. Score columns are copied only from a PUBLISHED `fund_score_v2` row, never DRAFT or HELD.
8. **Failure signalling.** `EXPLORE_METRICS_ALERT` on any failed pool; exit 1 over 10 percent; the catalogue line expects the run within 120 minutes of 06:45 and the freshness check (08:30) fires if J2 is late.
9. **Decimal.** No float anywhere between the price read and the stored value; rounding is explicit and half-up where the fund page rounds.

## What not to review

Style, the metric library (X4), the front end, and anything the plan marks as Claude's at numbering (migration numbers).

## Report back

A verdict line (`CLEAR`, or `FIX BEFORE MERGE` with numbered items), then one line per point above. Findings only; no restating of the diff. Claude adds anything about run time or memory to the carry-over list of the combined staging guide.
