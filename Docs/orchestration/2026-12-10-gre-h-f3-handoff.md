# Handoff: gre-h-f3 (H-F3: asset services)
**Status:** OPEN (10 Dec 2026, round 2). **Parent plan:** `Docs/superpowers/plans/2026-12-10-gold-real-estate-backend-plan.md`, section "Task H-F3: Asset services"; rules `Docs/orchestration/2026-12-10-gre-common-rules.md` (read its bullets on model registration, shell, decide-and-report); lane board `Docs/orchestration/2026-12-10-gre-lane-board.md` (carry-forward items); spec `Docs/gold-real-estate/specs/2026-11-23-gold-real-estate-data-model-and-engines.md` (section 12 wins).
**Work in:** `C:\Users\Dell\lanes\unifolio-gre-f1` (reuse; already on branch `batch/gre-h-f3`, cut from the current `batch/gre` which now contains round 1). **Worker:** Codex. Claude reviews, numbers migrations and commits. No shell commands, no git; read files with file tools.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the common rules above, the plan section named above.

## Your task queue
That one task, all steps and tests as written.

## What the plan leaves to you
- Models are in `backend/app/models/assets.py` (merged). Cash-flow kinds are **eight** (spec 2.3), the plan's 'nine' is a typo. XIRR only through `backend/app/services/analytics/xirr.py::xirr`. Valuations are append-only (an update path must not exist). `family_xirr` uses only assets with `cost_basis_kind` of purchase or estimated, and returns None when the span is under one year for a purchase.
