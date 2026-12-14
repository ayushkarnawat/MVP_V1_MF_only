# Handoff: explore-codex5-x1-searchcols (Codex-5: name normaliser, then the search columns on schemes)
**Status:** OPEN (7 Dec 2026, wave 1 round 1). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x1-search-fund-page-plan.md`; program rules `Docs/orchestration/2026-12-07-explore-common-rules.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x1-searchcols` (worktree, branch `batch/x1-searchcols`, cut from `batch/explore-candidate`, which is the tag `debt-rc` plus the Explore docs). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator).
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-07-explore-common-rules.md`, `Docs/superpowers/plans/2026-12-07-explore-master-plan.md` (Global Constraints and "Names verified in `debt-rc`"), then your plan, then the spec page `Docs/orchestration/2026-12-07-explore-feature-decisions-v4.html` only where the plan points.

## Your task queue (Claude says which one to start)
Task X1-2, then Task X1-1 (bundle H1-1; one report, a section per task). The migration's backfill calls the normaliser.

## What the plan leaves to you (decisions made here)
- First read the family search behind `GET /household/search-index` (`backend/app/services/search/index.py`) and the other name-cleaning helpers in the repo; **extend the existing normaliser if it fits and say what you found**; do not add another variation. The existing family-search tests must stay green.
- The 30+ real scheme-name spellings for the fixture: take them from the scheme names in the test fixtures and seed files already in the repo, plus invented IDCW, bonus, Direct, Regular spellings; no real data export is available to you.
- `search_key` includes the fund house brand. `family_key` is `amc_key` plus `base_name`.
- The scheme-master daily job fills the three columns for new and changed rows; the one-off backfill script is idempotent.
- Postgres only: a `pg_trgm` index on `search_key` behind a dialect guard; list that test for the ledger and do not run it.

## Report
End with the CODEX REPORT block from `wave-common-rules.md`: files changed, tests written and run (or BLOCKED with the one-line error), Postgres-only tests to add to the ledger list, open questions, drift found.
