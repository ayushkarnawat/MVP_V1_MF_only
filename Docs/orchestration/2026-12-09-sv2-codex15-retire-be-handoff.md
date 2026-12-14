# Handoff: sv2-codex15-retire-be (Codex-15: SB-16, retire the V1 scorer on the backend, PREPARED BUT NOT MERGED)
**Status:** OPEN (9 Dec 2026). **Parent plan:** `Docs/superpowers/plans/2026-12-09-scorer-v2-backend-plan.md`, Task SB-16 (read it and the "Scorers to retire" section it points to); rules `Docs/orchestration/2026-12-09-sv2-common-rules.md` (read "Decide and report").
**Work in:** `C:\Users\Dell\lanes\unifolio-sv2-retire` (worktree, branch `batch/sv2-retire`, cut from `batch/sv2`). Never in the main checkout. **Worker:** Codex. **Reviewer and committer:** Claude. You never commit, push, merge or switch branches.
**Read first:** `Docs/orchestration/ui-common-rules-codex.md`, `wave-common-rules.md`, `2026-12-07-explore-common-rules.md`, `2026-12-09-sv2-common-rules.md`, and `decisions.md` (the entry "Scorer V2 Postgres tests and V1 retirement timing").

## Owner decision that shapes this lane
The old V1 scorer stays in the product until staging passes. This branch is **prepared now and merged only after the manager reports a staging pass**, as its own follow-up deploy. So: it must work when applied on top of the finished `batch/sv2`; it must not touch anything that V2 uses; and the front end is NOT part of this lane (SF-6 follows later).

## Task
Do SB-16 for the backend only:
- Delete `backend/app/services/analytics/scorer.py` and `backend/app/services/fund_page/score.py`; remove the V1 schemas (`FundScoreRow`, `PortfolioScoreSummary`, `AggregatePortfolioScoreResponse`, `ScoreResponse`) from `analytics/schemas.py`; remove both old `/score` routes in `api/analytics.py`; remove the V1 scoring step from the analytics worker/recompute chain and every V1-only helper, setting and job entry the plan lists. Before deleting a file or function, `grep` all callers: if anything outside V1 still uses it, keep it and list it under `Kept, with reason`.
- Do **not** delete the legacy PDF chain (`POST /analytics/export/pdf`, `analytics/pdf_export.py`) unless the grep shows only V1 used it; the PDF export is separate from the scorer and the app still uses it. If unsure, keep it and report.
- Stays untouched: `category_ranking.py` (V1 imports its helpers; keep them), Performance Ranking, `risk_metrics.py` if anything else calls it, news ranking, search relevance, credit ratings, and everything under `scorer_v2/`, the V2 routes and `visibility.py`.
- New migration dropping the `fund_scores` table and deleting `section='ranking'` rows with composite payloads. Name the file `retire_v1_drop_fund_scores.py` and give it the next free revision id after the head on `batch/sv2` (read `alembic heads`); Claude renumbers it from `Docs/orchestration/mf-migration-ledger.md` at merge. Keep migrations 0034 and 0048 and their guard tests. Write the migration to be reversible only as far as recreating an empty table (say so in a comment).
- Test first: `backend/tests/test_no_legacy_scorer.py::test_forbidden_symbols_absent` greps **`backend/app` only** for `compute_fund_score`, `FundScoreRow`, `PortfolioScoreSummary`, `FundRanking` and the table name `fund_scores` outside `alembic/versions`. (The front-end half of this guard belongs to SF-6; do not grep `frontend/src` here.) Run it red, delete, run it green.
- Remove or rewrite every existing test that tested only V1; list them under `Tests removed`. Tests of anything that stays must keep passing unchanged.
- Then run the full backend suite **once**, in the background, and fix import fallout. Failures that exist on `batch/sv2` before your change (the `test_tbill_series_async` temp-folder failure) are not yours; say so.

## Report
CODEX REPORT block per `wave-common-rules.md`: files deleted (count and list), `Kept, with reason`, `Tests removed`, the migration name, the full-suite result (counts and any failure with its first line), `For Claude to run` (API tests need the TestClient), `Decisions`.
