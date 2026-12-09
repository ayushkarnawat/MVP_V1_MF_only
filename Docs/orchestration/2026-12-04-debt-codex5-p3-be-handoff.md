# Handoff: debt-codex5-p3-be (Codex-5: P3 migration, peer median, risk-free reader)
**Status:** OPEN (4 Dec 2026, wave 1). **Parent plan:** `Docs/superpowers/plans/2026-12-02-debt-p3-yardsticks-risk-plan.md`; program rules `Docs/orchestration/2026-12-04-debt-common-rules.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-debt-p3-be` (worktree, branch `batch/debt-p3-be`, cut from tag `mf-rc2`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator).
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-04-debt-common-rules.md`, `Docs/superpowers/plans/2026-12-02-debt-funds-master-plan.md` (Global Constraints and Baseline), then your plan, then the spec page `Docs/orchestration/2026-11-28-debt-funds-plan.html` only where the plan points.

## Your task queue (Claude says which one to start)
Task 5 (migration: `debt_peer_stats`, `fund_class_log`), then Task 6 (peer median), then Task 3 (`risk_free_for_period`). Tasks 1 and 2 (the T-bill source spike, client, job) wait for Claude and the owner.

## Report
End every task with the CODEX REPORT block from `wave-common-rules.md`: files changed, tests written and run (or BLOCKED with the one-line error), open questions, drift found.
