# Handoff: explore-h1-2-held-set (H1-2: the held set (Task X1-3))
**Status:** DRAFT (written 7 Dec 2026 during round 1; becomes OPEN when Claude has merged round 1 and cut this worktree). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x1-search-fund-page-plan.md`; program rules `Docs/orchestration/2026-12-07-explore-common-rules.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x1-held` (new worktree, branch `batch/x1-held`, cut from `batch/explore-candidate` **after round 1 is merged**). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator).
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-07-explore-common-rules.md` (read its last bullet: no skills, no sandbox git), `Docs/superpowers/plans/2026-12-07-explore-x1-search-fund-page-plan.md` (your task, and "Names verified in `debt-rc`" in the master plan).

## Your task queue
Task X1-3 only.

## What the plan leaves to you (decisions made here)
- Step 1 of the plan (timing on a staging copy) cannot be done by you: you have no staging access. Write the SQL set version and the `compute_holdings`-based version side by side in the test file as the oracle, and say in the report that Claude runs the timing. Do not fall back to the stored look-through variant on your own.
- `held_scheme_ids` is by net units greater than zero across the household's folios, not by the existence of a transaction. Find the real `compute_holdings` (and how it nets units, including switches and fully redeemed lots) before writing the SQL; reuse its netting rules, do not invent new ones.
- Test fixtures: ten synthetic households built in the test with invented names; one has a fully redeemed fund, one a switch-out, one no transactions.
- File: `backend/app/services/explore/held.py` is new; create `backend/app/services/explore/__init__.py` only if it does not exist yet (another lane may add it; if both exist at merge Claude resolves).

## Report
End with the CODEX REPORT block from `wave-common-rules.md`: files changed (from your own edits; git may be unavailable), tests written and run (or BLOCKED with the one-line error), Postgres-only tests for the ledger, open questions, drift found.
