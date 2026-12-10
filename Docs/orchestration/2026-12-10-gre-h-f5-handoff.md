# Handoff: gre-h-f5 (H-F5: net-worth aggregator skeleton)
**Status:** OPEN (round 3). **Plan:** `Docs/superpowers/plans/2026-12-10-gold-real-estate-backend-plan.md`, "Task H-F5"; rules `2026-12-10-gre-common-rules.md`; spec `Docs/gold-real-estate/specs/2026-11-23-gold-real-estate-data-model-and-engines.md` (section 12 wins).
**Work in:** `C:\Users\Dell\lanes\unifolio-gre-f1`, branch `batch/gre-h-f5` (cut from `batch/gre` after H-F3b is merged). Worker: Codex. No shell, no git.
**Read first:** `ui-common-rules-codex.md`, `wave-common-rules.md`, the common rules, the plan section, and the merged `backend/app/services/assets/` (H-F3 and H-F3b: use its valuation, liability and ownership-share readers; do not duplicate them).
## Task queue
That one task, tests first as listed.
## What the plan leaves to you
Decide and report: class keys (`gold`, `real_estate`; leave room for H-X1's MF/other classes), `footnotes` wording keys (codes, not copy; copy comes later). Use `Decimal` only. Donut shares use gross values; the net-worth tile uses value minus loan share. A loan is netted into its property and never listed again as a liability. Co-owner shares outside the selected members are excluded. Report line: CODEX REPORT: H-F5.
