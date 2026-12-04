# Handoff: debt-codex8-p4-be (Codex-8: P4 scenario formulas and assumption settings)
**Status:** OPEN (4 Dec 2026, wave 2). **Parent plan:** `Docs/superpowers/plans/2026-12-02-debt-p4-scenarios-plan.md`; program rules `Docs/orchestration/2026-12-04-debt-common-rules.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-debt-p4-be` (worktree, branch `batch/debt-p4-be`, cut from tag `mf-rc2`; the P5 Task 1 fixtures are already cherry-picked in). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator).
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-04-debt-common-rules.md`, `Docs/superpowers/plans/2026-12-02-debt-funds-master-plan.md` (Global Constraints and Baseline), then your plan, then the spec page `Docs/orchestration/2026-11-28-debt-funds-plan.html` only where the plan points.

## Your task queue (do them in this order, one CODEX REPORT after each)
Task 1 (formulas, `debt_scenario.py`), then Task 2 (assumption settings and seeds, `scenario_assumptions.py`). Both are new files with no dependency on P0. Seed the draft numbers from `Docs/orchestration/debt-p4-assumptions-for-signoff.md` as UNAPPROVED rows only (an unapproved row reads as None). Tasks 3 to 6 wait for the P0 merge and the owner's sign-off. `RatingBucket` is P1's: if it is not in your lane, define the six bucket keys in a local constant and say so.

## Lane rules
- Edit only the files your tasks name. P0 (classifier) is NOT merged into this lane: do not call `classify_fund`; use the base code. Anything that needs P0 waits for Claude.
- Run what runs in your sandbox; TestClient-based tests stall there, so mark those "Claude runs" in your report. Claude runs the full gate.
- UTF-8 only; run the mojibake grep on your diff (common rules).

## Report
End every task with the CODEX REPORT block from `wave-common-rules.md`: files changed, tests written and run (or BLOCKED with the one-line error), open questions, drift found.
