# Handoff: explore-j2-opus-fixes (X2-6 J2 metrics job: the seven fixes from the Opus review)
**Status:** OPEN (7 Dec 2026, round 5). **Parent:** Opus review of J2 and the pool rules, verdict FIX BEFORE MERGE (brief: `Docs/orchestration/2026-12-07-explore-opus-review-brief-j2.md`). Program rules: `Docs/orchestration/2026-12-07-explore-common-rules.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x2-j2` (existing worktree, branch `batch/x2-j2`, your J2 work is still uncommitted there; keep it). Reuse it.
**Worker:** Codex. **Reviewer and committer:** Claude (Opus re-checks only the changed lines afterwards).

## The seven fixes (all in J2 and its pool code; each gets a test)
1. **Ranks must not mix end dates.** Set `pool_latest = max(nav_date)` across the pool and require each fund's latest price date to equal it for rank eligibility. A fund that ends earlier is unranked and carries a data flag (`stale_vs_pool`). Stored per-fund returns stay as they are.
2. **No N+1 after commit.** Collect the live scheme ids into a plain list before the first `db.commit()` (objects expire on commit and reloading them one by one is an N+1).
3. **Units.** Keep percent everywhere. Store `downside_dev` as `plain(x * 100, 4)`. Fix the comment and any model docstring that says fractions.
4. **Pool by canonical category key.** Raw SEBI category spellings that share a canonical key (via the existing normaliser) are one pool: union them. The benchmark lookup still takes a raw string that has a mapping. If two spellings cannot be unioned, log and raise the `EXPLORE_METRICS_ALERT` token instead of splitting silently.
5. **Unmapped benchmark.** Append `"category_benchmark"` to `missing_inputs` when the benchmark is unmapped. Add a code comment that beta uses the fund page's benchmark, not the category one.
6. **Copied score rows.** Filter by `sebi_category` and `plan_type` as well as `PUBLISHED` when copying score columns.
7. **Rounding.** Explicit half-up through `plain(x, 4)` instead of `format(x, ".4f")`; quantize `downside_dev` and `longest_tenure_years` the same way.

## Carry-overs to handle if small, otherwise list under "Decisions"
- Catalogue expected window: set 90 minutes after 06:45 (the 08:30 freshness check must see J2 done).
- A failed-pool night writes no `job_runs` row; write one with status `failed` so the day is visible.
- `similar_ids` / `idcw_frequency` are overwritten with null each run: leave existing values when the run does not compute them.

## Report
End with the CODEX REPORT block (DONE / PARTIAL / BLOCKED; "For Claude to run:"; "Decisions"; Postgres-only tests; drift). You cannot run async or Postgres tests; list the exact pytest commands.
