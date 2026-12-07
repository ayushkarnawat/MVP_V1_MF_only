# Handoff: explore-codex2-x0-history (Codex-2: holdings history table and archive-before-delete)
**Status:** OPEN (7 Dec 2026, wave 1 round 1). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x0-data-fixes-plan.md`; program rules `Docs/orchestration/2026-12-07-explore-common-rules.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x0-history` (worktree, branch `batch/x0-history`, cut from `batch/explore-candidate`, which is the tag `debt-rc` plus the Explore docs). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator).
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-07-explore-common-rules.md`, `Docs/superpowers/plans/2026-12-07-explore-master-plan.md` (Global Constraints and "Names verified in `debt-rc`"), then your plan, then the spec page `Docs/orchestration/2026-12-07-explore-feature-decisions-v4.html` only where the plan points.

## Your task queue (Claude says which one to start)
Task X0-2 (bundle H0-2). X0-3 (the read helper) and X0-5 (the backfill runner) come next in this lane and need your table.

## What the plan leaves to you (decisions made here)
- Read migration `0070_debt_p1_columns.py` and mirror **every nullable column it added to `scheme_holdings`** in the history table (same names and types).
- The copy is one set-based `INSERT ... SELECT` with `ON CONFLICT DO NOTHING` (SQLite: `INSERT OR IGNORE`) for exactly the batches `prune_old_batches` is about to delete, in the same transaction, before its `DELETE`; if the insert raises, nothing is deleted.
- `prune_old_batches(db, today)` keeps its signature and return value; the existing retention tests must stay green.
- Put the model in `backend/app/models/reference.py`, no user key. One index `(scheme_id, month)`; unique `(scheme_id, month, isin, name)`.

## Report
End with the CODEX REPORT block from `wave-common-rules.md`: files changed, tests written and run (or BLOCKED with the one-line error), Postgres-only tests to add to the ledger list, open questions, drift found.
