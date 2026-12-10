# Handoff: gre-h-r5 (H-R5: pure engines for loans, rent, yields)
**Status:** OPEN (10 Dec 2026, round 2). **Parent plan:** `Docs/superpowers/plans/2026-12-10-gold-real-estate-backend-plan.md`, section "Task H-R5: Pure engines: loans, rent, yields"; rules `Docs/orchestration/2026-12-10-gre-common-rules.md` (read its bullets on model registration, shell, decide-and-report); lane board `Docs/orchestration/2026-12-10-gre-lane-board.md` (carry-forward items); spec `Docs/gold-real-estate/specs/2026-11-23-gold-real-estate-data-model-and-engines.md` (section 12 wins).
**Work in:** `C:\Users\Dell\lanes\unifolio-gre-r2` (reuse; already on branch `batch/gre-h-r5`, cut from the current `batch/gre` which now contains round 1). **Worker:** Codex. Claude reviews, numbers migrations and commits. No shell commands, no git; read files with file tools.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the common rules above, the plan section named above.

## Your task queue
That one task, all steps and tests as written.

## What the plan leaves to you
- Pure functions, no database, `Decimal` only. The unrounded EMI is used for the balance golden (4,500,648) and the displayed EMI is rounded half-up to the rupee; the rounded-EMI variant (4,500,640.04) is recorded in the test as the explained difference. Newton with bisection fallback for the solved rate; the rate must land in 0 to 30 percent. `returns.total_return_with_rent` uses `analytics/xirr.py::xirr`. Spec sections 6.4 to 6.6 and 12.C.1.
