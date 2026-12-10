# Handoff: gre-h-fe1a (H-FE1a: front-end foundation, part 1)
**Status:** OPEN (10 Dec 2026, round 2). **Parent plan:** `Docs/superpowers/plans/2026-12-10-gold-real-estate-frontend-packets-plan.md`, section "Task H-FE1a: Front-end foundation, part 1 (Codex)"; rules `Docs/orchestration/2026-12-10-gre-common-rules.md` (read its bullets on model registration, shell, decide-and-report); lane board `Docs/orchestration/2026-12-10-gre-lane-board.md` (carry-forward items); spec `Docs/gold-real-estate/specs/2026-11-23-gold-real-estate-data-model-and-engines.md` (section 12 wins).
**Work in:** `C:\Users\Dell\lanes\unifolio-gre-r1` (reuse; already on branch `batch/gre-h-fe1a`, cut from the current `batch/gre` which now contains round 1). **Worker:** Codex. Claude reviews, numbers migrations and commits. No shell commands, no git; read files with file tools.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the common rules above, the plan section named above.

## Your task queue
That one task, all steps and tests as written.

## What the plan leaves to you
- Frontend sources: `frontend/src/lib/format.ts` (`formatRupees`, `formatCompactRupees`), `frontend/src/lib/dataDates.ts`, `frontend/src/lib/featureFlags.ts`. Do not touch the plan page; the mockup rendering is H-M1 (a later task). You cannot run the front-end checks (no WSL for you): write the tests and list `wave-fe-check.sh gre-r1 test` under `For Claude to run:`. New on-screen wording goes in a copy file per the plan and is listed in your report.
