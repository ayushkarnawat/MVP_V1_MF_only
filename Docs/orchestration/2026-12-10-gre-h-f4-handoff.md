# Handoff: gre-h-f4 (H-F4: goldens and the independent verifier)
**Status:** OPEN (10 Dec 2026, round 2). **Parent plan:** `Docs/superpowers/plans/2026-12-10-gold-real-estate-backend-plan.md`, section "Task H-F4: Goldens and the independent verifier"; rules `Docs/orchestration/2026-12-10-gre-common-rules.md` (read its bullets on model registration, shell, decide-and-report); lane board `Docs/orchestration/2026-12-10-gre-lane-board.md` (carry-forward items); spec `Docs/gold-real-estate/specs/2026-11-23-gold-real-estate-data-model-and-engines.md` (section 12 wins).
**Work in:** `C:\Users\Dell\lanes\unifolio-gre-f2` (reuse; already on branch `batch/gre-h-f4`, cut from the current `batch/gre` which now contains round 1). **Worker:** Codex. Claude reviews, numbers migrations and commits. No shell commands, no git; read files with file tools.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the common rules above, the plan section named above.

## Your task queue
That one task, all steps and tests as written.

## What the plan leaves to you
- Source numbers: the two requirement PDFs in `Docs/gold-real-estate/source-pdfs/` and spec 12 (family XIRR 20.72%, loan balance 4,500,648 with unrounded EMI 44,692.90, Ready Reckoner 1,07,02,341 and 26.14%). Every cash flow in the fixtures carries a date; where the PDF omits one, derive it as the plan says and record the derivation in the fixture `notes`.
- The tests that call engines not built yet (loans from H-R5, Ready Reckoner from H-R6, stamp duty only partly) must be written but marked `@pytest.mark.skip(reason='engine in H-R5')` (or the right task) with the real assertions in place; Claude un-skips them when the engine merges. The independent script `scripts/verify_gre_goldens.py` must stand alone (own XIRR, own loan maths, no imports from `app`), exit 0, and print each number it checks.
