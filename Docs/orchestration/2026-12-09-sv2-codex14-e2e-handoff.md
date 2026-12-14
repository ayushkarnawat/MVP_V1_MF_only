# Handoff: sv2-codex14-e2e (Codex-14: one end-to-end backend test across the whole Scorer V2 chain)
**Status:** OPEN (9 Dec 2026). **Parent plan:** `Docs/superpowers/plans/2026-12-09-scorer-v2-backend-plan.md` (the whole plan; this is an added check, not a plan task); rules `Docs/orchestration/2026-12-09-sv2-common-rules.md` (read "Decide and report").
**Work in:** `C:\Users\Dell\lanes\unifolio-sv2-e2e` (worktree, branch `batch/sv2-e2e`, cut from `batch/sv2`). Never in the main checkout. **Worker:** Codex. **Reviewer and committer:** Claude. You never commit, push, merge or switch branches.
**Read first:** `Docs/orchestration/ui-common-rules-codex.md`, `wave-common-rules.md`, `2026-12-07-explore-common-rules.md`, `2026-12-09-sv2-common-rules.md`.

## Why
Every piece is tested alone: universe, inputs, pipeline, persist and the QA hold, the monthly job, the score API, Home, Insights, Admin held list. Nothing proves they agree with each other on one month of data. Past mismatches we already hit: the plan stored as `DIRECT`/`REGULAR` while readers compared `Direct`; a reader that saw no published month. This lane is the test that would have caught those.

## Task: `backend/tests/services/analytics/scorer_v2/test_end_to_end.py` (SQLite fixtures; no Postgres)
Build one fixture database with: two categories (one with 8 funds, one with 4 so it is not scored), Direct and Regular plans, one IDCW fund with a Growth twin, 85 month-ends of NAV, benchmark and T-bill rows (reuse the builders the existing scorer_v2 tests use; read `tests/services/analytics/scorer_v2/` first and import, never copy), one household that holds two of the scored funds and one not-scored fund. Then run in order, calling the real functions (no mocks except the clock and the setting):
1. `scorer_v2_monthly` main logic for as_of = a month-end (the job module's callable, not the subprocess).
2. Assert in the table: rows exist per plan and category; the 4-fund category has the not-scored reason; the 8-fund category has the LOW_CONFIDENCE flag; every stored `plan_type` is upper case.
3. Make one fund's previous published score differ by more than 15 points (insert a published row for the prior month), re-run, assert that fund is HELD and its old score is still what readers return.
4. Through `scorer_v2_admin` publish that held row; assert the readers now return the new score and the audit row exists.
5. Read the same month through: `GET /analytics/fund-scores` (scope combined and a member), `home/worth` (weak-fund or band-drop card for the held fund that moved down), the fund-page Insights engine, and the Explore score card reader (`score_card`). Assert for each fund that the score, band and published month are identical everywhere, that not-scored funds show the same reason key, and that with `explore.score_visible` off every reader returns nothing (the Switch-leak case).
6. Assert the PDF export payload field `fund_scores` shape is accepted by the export endpoint's validation (use the existing export test's payload builder; add a `fund_scores` list built from step 5's API response).
API reads use the TestClient; Codex cannot run it in its sandbox, so write them anyway and mark them under `For Claude to run`. Everything else must run: run it yourself and paste the result.

## Rules
- If a step fails because of a real bug in product code, do NOT fix product code: write a failing test named `test_e2e_<what>_BUG`, keep the rest of the test green by splitting steps into separate tests that share a fixture, and put the bug in the report under `Bugs found` with file and line. Fixes are Claude's decision.
- Allowed to create: the one test file and a fixture helper module next to it. Allowed to edit: nothing else. No product code, no goldens, no migrations, no dependencies.

## Report
CODEX REPORT block per `wave-common-rules.md`: tests written, what ran and passed, what is for Claude to run, `Bugs found`, `Decisions`.
