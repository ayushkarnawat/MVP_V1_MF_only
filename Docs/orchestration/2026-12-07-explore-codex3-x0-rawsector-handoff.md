# Handoff: explore-codex3-x0-rawsector (Codex-3: raw disclosure files kept, then the sector map)
**Status:** OPEN (7 Dec 2026, wave 1 round 1). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x0-data-fixes-plan.md`; program rules `Docs/orchestration/2026-12-07-explore-common-rules.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x0-rawsector` (worktree, branch `batch/x0-rawsector`, cut from `batch/explore-candidate`, which is the tag `debt-rc` plus the Explore docs). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator).
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-07-explore-common-rules.md`, `Docs/superpowers/plans/2026-12-07-explore-master-plan.md` (Global Constraints and "Names verified in `debt-rc`"), then your plan, then the spec page `Docs/orchestration/2026-12-07-explore-feature-decisions-v4.html` only where the plan points.

## Your task queue (Claude says which one to start)
Task X0-4, then Task X0-6 (bundle H0-3; one report, a section per task).

## What the plan leaves to you (decisions made here)
- X0-4: find the code that already uploads **failed** disclosure files (it reads `PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET`; see `portfolio_disclosure_retention.py` line 47 and its callers) and reuse that storage client. `save_raw_disclosure` never raises; a missing bucket setting skips quietly. Document the env var in `backend/.env.example`.
- X0-6: the Admin Reference tab follows the pattern in `backend/app/services/admin/reference.py` (`rows(db, actor, tab, status)`; see `register_tax_class_admin`). Do not edit Admin screens in the front end; list the tab you added in the report so Claude plans its screen.
- The seed for `sector_map` is a one-off script that reads distinct sectors from `scheme_holdings`; **write it and the proposed mapping to a CSV, do not apply it**: the owner reviews the mapping first.

## Report
End with the CODEX REPORT block from `wave-common-rules.md`: files changed, tests written and run (or BLOCKED with the one-line error), Postgres-only tests to add to the ledger list, open questions, drift found.
