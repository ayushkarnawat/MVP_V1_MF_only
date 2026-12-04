# Handoff: debt-codex6-p5-be-a (Codex-6: P5 side-pocket split and TDS in returns)
**Status:** OPEN (4 Dec 2026, wave 2). **Parent plan:** `Docs/superpowers/plans/2026-12-02-debt-p5-special-cases-tax-class-plan.md`; program rules `Docs/orchestration/2026-12-04-debt-common-rules.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-debt-p5-be-a` (worktree, branch `batch/debt-p5-be-a`, cut from tag `mf-rc2`; the P5 Task 1 fixtures are already cherry-picked in). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator).
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-04-debt-common-rules.md`, `Docs/superpowers/plans/2026-12-02-debt-funds-master-plan.md` (Global Constraints and Baseline), then your plan, then the spec page `Docs/orchestration/2026-11-28-debt-funds-plan.html` only where the plan points.

## Your task queue (do them in this order, one CODEX REPORT after each)
Task 2 (side-pocket split, `segregation.py`, `lot_rules.py`, `tax/lots.py`), then Task 5 (TDS in returns, `dashboard/xirr.py`). Use the fixtures in `Docs/CAS Files/synthetic/pdfs/debt/` (`d1_side_pocket_1yr.pdf` and `d3_idcw_tds_1yr.pdf`, password MF@123; known answers in `truth.json` under each file's `expected`). The side-pocket and TDS methods are signed by the owner before these merge, but you build now. Do not touch `dashboard/holdings.py`, `fund_status.py` or the Home files (Codex-7 owns them).

## Lane rules
- Edit only the files your tasks name. P0 (classifier) is NOT merged into this lane: do not call `classify_fund`; use the base code. Anything that needs P0 waits for Claude.
- Run what runs in your sandbox; TestClient-based tests stall there, so mark those "Claude runs" in your report. Claude runs the full gate.
- UTF-8 only; run the mojibake grep on your diff (common rules).

## Report
End every task with the CODEX REPORT block from `wave-common-rules.md`: files changed, tests written and run (or BLOCKED with the one-line error), open questions, drift found.
