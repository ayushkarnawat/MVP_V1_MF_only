# Handoff: debt-codex7-p5-be-b (Codex-7: P5 fund status, closed holdings and not-counted list)
**Status:** OPEN (4 Dec 2026, wave 2). **Parent plan:** `Docs/superpowers/plans/2026-12-02-debt-p5-special-cases-tax-class-plan.md`; program rules `Docs/orchestration/2026-12-04-debt-common-rules.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-debt-p5-be-b` (worktree, branch `batch/debt-p5-be-b`, cut from tag `mf-rc2`; the P5 Task 1 fixtures are already cherry-picked in). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator).
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-04-debt-common-rules.md`, `Docs/superpowers/plans/2026-12-02-debt-funds-master-plan.md` (Global Constraints and Baseline), then your plan, then the spec page `Docs/orchestration/2026-11-28-debt-funds-plan.html` only where the plan points.

## Your task queue (do them in this order, one CODEX REPORT after each)
Task 3 (`fund_status.py`: FMP maturity, wound-up, status), then Task 4 (`dashboard/holdings.py`, `schemas.py`, Home `context.py`, `worth.py`, `allocation.py`: status, closed holdings, `not_counted`). Fixtures: `d2_fmp_matured_1yr.pdf` and `d4_wound_up_1yr.pdf` under `Docs/CAS Files/synthetic/pdfs/debt/`. Task 4's side-pocket block (`segregation` on a row) calls `segregation_info` from Codex-6's Task 2: stub it behind the interface in the plan (return None) and say so; Claude wires it at merge. Do not touch `segregation.py`, `lot_rules.py`, `tax/lots.py` or `dashboard/xirr.py` (Codex-6 owns them).

## Lane rules
- Edit only the files your tasks name. P0 (classifier) is NOT merged into this lane: do not call `classify_fund`; use the base code. Anything that needs P0 waits for Claude.
- Run what runs in your sandbox; TestClient-based tests stall there, so mark those "Claude runs" in your report. Claude runs the full gate.
- UTF-8 only; run the mojibake grep on your diff (common rules).

## Report
End every task with the CODEX REPORT block from `wave-common-rules.md`: files changed, tests written and run (or BLOCKED with the one-line error), open questions, drift found.
