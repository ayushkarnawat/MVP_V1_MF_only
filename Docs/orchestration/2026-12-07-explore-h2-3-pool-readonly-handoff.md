# Handoff: explore-h2-3-pool-readonly (H2-3: read-only pool loader (Task X2-5))
**Status:** OPEN (7 Dec 2026, round 5). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x2-metrics-categories-plan.md` (Task X2-5); program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide").
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x2-pool` (new worktree, branch `batch/x2-pool`, cut from `batch/x2`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, then the plan's Task X2-5 and the master plan's "Names verified in `debt-rc`". The foundation documents moved to `Docs/PRDs/`.

## Your task queue
Task X2-5 only.

## Decisions already made (so you do not stop to ask)
- `PoolRow` is already defined in `app/services/explore/peer_rule.py` (dataclass, fields `scheme_id`, `amfi_code`, `fund_key`, `plan_type`, `option_kind`, `nav_date`, `history_days`, `is_legacy_class`). Import it; do not redefine.
- Add `load_pool(db, category_key, plan_type) -> list[PoolRow]` to `app/services/analytics/scheme_universe.py` as a **pure read**: no insert, no `db.commit()`, no `db.flush()`, no new objects added to the session. Do not change the behaviour of the existing functions in that file (today one of them can insert schemes and commit; leave it, only add the new function beside it). `category_key` is the raw SEBI category string as stored (for example `Equity Scheme - Mid Cap Fund`).
- `history_days` = days between the first and last stored price for the scheme; `nav_date` = last stored price date; both from stored prices only (no network). `is_legacy_class` = true when the fund is in a legacy or closed class by the rule in the existing code (find it; if there is none, return False and say so under Decisions).
- Tests: `test_load_pool_does_not_write` (check `db.new`, `db.dirty` and a commit spy, or the `before_flush` event, whichever the existing tests use), `test_pool_rows_have_prices_and_ter_keys`, `test_existing_callers_still_green` (run the existing suites for the callers and list them in the report). Use synthetic rows in the SQLite test database; any Postgres-specific part goes under Decisions.

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED; "For Claude to run:"; "Decisions"; Postgres-only tests for the ledger; drift found). A missing document or a wrong path in this handoff is yours to work around and report, not a reason to stop.
