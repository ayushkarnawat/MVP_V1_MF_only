# Handoff: explore-h1-3-not-held-branch (H1-3: fund page, the not-held branch (Task X1-4))
**Status:** DRAFT (written 7 Dec 2026 during round 1; becomes OPEN when Claude has merged round 1 and cut this worktree). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x1-search-fund-page-plan.md`; program rules `Docs/orchestration/2026-12-07-explore-common-rules.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x1-notheld` (new worktree, branch `batch/x1-notheld`, cut from `batch/explore-candidate` **after round 1 is merged**). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator).
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-07-explore-common-rules.md` (read its last bullet: no skills, no sandbox git), `Docs/superpowers/plans/2026-12-07-explore-x1-search-fund-page-plan.md` (your task, and "Names verified in `debt-rc`" in the master plan).

## Your task queue
Task X1-4 only.

## What the plan leaves to you (decisions made here)
- Read `backend/app/services/fund_page/summary.py` around line 103 (the 404 for a fund nobody holds) and `score.py` first. The change is a new branch, not a rewrite: the held path and its 35 golden tests stay byte-for-byte unchanged; run the fund-page golden tests that your sandbox can run and report the counts.
- The one test that asserts the 404 is rewritten (the plan names it); change no other test.
- The new golden `backend/tests/golden/fund_page/summary_not_held.json`: write it from the real payload your code produces for an invented fund, and say in the report that Claude regenerates and checks it with TestClient.
- Scope widened 7 Dec after your report: you may edit `backend/app/api/fund_page.py` (the `score` route only) and `build_score`'s return annotation; do not edit `schemas.py` (use the existing `Unavailable`, `SummaryResponse.held`, nullable tiles and nullable `expense_ratio`). Drop the "too new" test from this task. Not-held summary: `held: false`, `held_by_other_members: []`, all personal tiles/details null, folios `[]`, `expense_ratio` null when no cost row.
- Price from the stored table only; the live price fetcher is patched in the test and must not be called. Expense ratio from the latest cost row; if none, the field is null and the payload carries a reason code, never zero.
- `score` for a not-held fund returns exactly `{"status": "unavailable", "reason": "score_off"}` and the test proves no commit happened (a spy on the session's commit).

## Report
End with the CODEX REPORT block from `wave-common-rules.md`: files changed (from your own edits; git may be unavailable), tests written and run (or BLOCKED with the one-line error), Postgres-only tests for the ledger, open questions, drift found.
