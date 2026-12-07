# Handoff: explore-h0-5-backfill (H0-5: month read helper and the 36-month backfill runner)
**Status:** DRAFT (written 7 Dec 2026 during round 1; becomes OPEN when Claude has merged round 1 and cut this worktree). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x0-data-fixes-plan.md`; program rules `Docs/orchestration/2026-12-07-explore-common-rules.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x0-backfill` (new worktree, branch `batch/x0-backfill`, cut from `batch/explore-candidate` **after round 1 is merged**). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator).
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-07-explore-common-rules.md` (read its last bullet: no skills, no sandbox git), `Docs/superpowers/plans/2026-12-07-explore-x0-data-fixes-plan.md` (your task, and "Names verified in `debt-rc`" in the master plan).

## Your task queue
Task X0-3 (the read helper), then Task X0-5 (the backfill runner), one report with a section per task. Both read the `scheme_holdings_history` table that X0-2 added in round 1 (already in your base).

## What the plan leaves to you (decisions made here)
- Use the model `SchemeHoldingHistory` and `prune_old_batches` as merged from X0-2; do not change them. If the merged shape differs from the plan, stop and report.
- `holdings_for_month` and `months_available` must give the same rows for a month that is in both tables (the archive copies a month before the main tables lose it): main wins, never duplicate.
- X0-5: the AMC data-pipelines intake is probably not built. Find it first (`Docs/orchestration/` AMC pipelines plan, and any `intake` code under `backend/app/services/`); if absent, build the three CLI modes (`--dry-run`, `--commit`, `--undo <run_id>`) against a small reader interface with a fake reader in the tests, and say so; the Admin wiring is a ledger follow-up, not yours. `--commit` is idempotent and rows carry `run_id`; `--undo` deletes only that run's rows; `--dry-run` writes nothing (assert row counts unchanged).
- Decimal for weights, shares and values; no float anywhere.

## Report
End with the CODEX REPORT block from `wave-common-rules.md`: files changed (from your own edits; git may be unavailable), tests written and run (or BLOCKED with the one-line error), Postgres-only tests for the ledger, open questions, drift found.
