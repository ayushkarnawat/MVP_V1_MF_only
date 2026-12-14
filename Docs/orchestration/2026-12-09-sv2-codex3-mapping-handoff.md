# Handoff: sv2-codex3-mapping (Codex-3: SB-14, CAS and MF Central scheme mapping checks)
**Status:** OPEN (9 Dec 2026, wave 0). **Parent plan:** `Docs/superpowers/plans/2026-12-09-scorer-v2-backend-plan.md`, Task SB-14; program rules `Docs/orchestration/2026-12-09-sv2-common-rules.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-sv2-mapping` (worktree, branch `batch/sv2-mapping`, cut from `batch/sv2`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator).
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-07-explore-common-rules.md`, `Docs/orchestration/2026-12-09-sv2-common-rules.md`, then the master plan's "Global Constraints" and the backend plan's Task SB-14.

## Your task queue
Task SB-14: tests first in `backend/tests/services/analytics/scorer_v2/test_holding_mapping.py` (the four tests in the plan); change code only where a test fails, with the smallest change.

## What the plan leaves to you (decisions made here)
- Find the two mapping paths yourself: the CAS import path (holding to scheme row by ISIN, plan and option) and the MF Central path (ISIN only, no AMFI code; empty-ISIN rows fall back to name plus AMC). Start from `git grep -n "scheme_id" backend/app/services` filtered to import and ledger code. Report both file paths in your report.
- The expected outcomes are fixed: the same holding resolves to the same `scheme_id` in both paths; Direct and Regular stay separate; an unclassified plan yields the state key for "Not scored: plan type unknown"; an IDCW option resolves to the Growth twin of the same fund and plan with `idcw_growth_twin` true (use `explore/normalise.option_kind` and the card service's twin logic in `explore/score_card.py::_basis`; do not duplicate it).
- MF Central's `planMode` and `schemeOption` fields are unverified and belong to the on-hold MF Central plan: build nothing for them; list as an open question.
- Invented fund and holding data only.

## Report
End with the CODEX REPORT block from `wave-common-rules.md`: files changed, tests written and run, Postgres-only tests for the ledger, open questions, drift found.
