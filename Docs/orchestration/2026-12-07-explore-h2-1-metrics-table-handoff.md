# Handoff: explore-h2-1-metrics-table (H2-1: explore_fund_metrics table (Task X2-1))
**Status:** OPEN (7 Dec 2026, round 4). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x2-metrics-categories-plan.md` (Task X2-1); program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide").
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x2-metrics` (new worktree, branch `batch/x2-metrics`, cut from `batch/x2 (= batch/x1 at 7 Dec)`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, then the plan's Task X2-1 and the master plan's "Names verified in `debt-rc`". The foundation documents moved to `Docs/PRDs/`.

## Your task queue
Task X2-1 only.

## Decisions already made (so you do not stop to ask)
- Columns are listed by group in the plan's Task X2-1 interface; where the plan says "price" or "manager" or "holdings" without names, choose them from what the pages need: price (`nav`, `nav_date`, `ret_1d`), manager (`manager_names` JSON list, `manager_since`), holdings (`top10_weight`, `stock_count`, `holdings_as_of`). List every column you chose under Decisions.
- Types: fractions and ratios `Numeric(12, 6)`; money (aum, ter in percent) `Numeric(20, 4)`; basis points `Numeric(10, 2)`; JSON columns for `missing_inputs` and `similar_ids`; dates as `Date`; `computed_at` timezone-aware. No float anywhere (a test checks the column types).
- Migration: **unnumbered** `x2_explore_fund_metrics.py`, `down_revision = "0076"`, comment `# NUMBERED AT MERGE`. Model goes in `backend/app/models/reference.py` (no user key; reference table). The `(category_key, plan_type)` index is partial on live and eligible rows (`postgresql_where` and `sqlite_where`); the trigram and prefix indexes on `search_key` are Postgres only, behind a dialect guard; the `pg_trgm` extension already exists since migration 0076, so use `CREATE INDEX IF NOT EXISTS`.
- No writer in this task (J2 is a later handoff): the table is empty after upgrade. Downgrade drops the table.

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED; "For Claude to run:"; "Decisions"; Postgres-only tests for the ledger; drift found). A missing document or a wrong path in this handoff is yours to work around and report, not a reason to stop.
