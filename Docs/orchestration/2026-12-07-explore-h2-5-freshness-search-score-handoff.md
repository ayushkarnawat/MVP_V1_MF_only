# Handoff: explore-h2-5-freshness-search-score (H2-5: freshness check, search from the metrics table, score reader (Tasks X2-7, X2-10, X2-11))
**Status:** OPEN (7 Dec 2026, round 5). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x2-metrics-categories-plan.md` (Tasks X2-7, X2-10 and X2-11); program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide").
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x2-fresh` (new worktree, branch `batch/x2-fresh`, cut from `batch/x2`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, then the plan's Tasks X2-7, X2-10 and X2-11 and the master plan's "Names verified in `debt-rc`". The foundation documents moved to `Docs/PRDs/`.

## Your task queue
Task X2-7, then X2-10, then X2-11, one report with a section per task.

## Decisions already made (so you do not stop to ask)
- X2-7: copy `backend/scripts/jobs/check_manual_factsheets.py` for the email path. `check_freshness(db, now) -> list[str]`; newest write = `max(computed_at)` over `explore_fund_metrics` (null table: one reason `no_metrics`); newest price date from `nav_history`. `job_catalog.py` line `explore-freshness`, 08:30 daily, expected within 60 minutes; crontab line as its neighbours; `test_job_scheduled_after_j2` compares to the `explore-metrics` catalogue line (06:45), which another lane is adding: read it through the catalogue if present and otherwise assert the literal "06:45" with a comment.
- X2-10: `services/explore/search.py` must read `explore_fund_metrics.search_key` only when the table has rows for the pool, and fall back to `schemes` when empty (J2 has not run yet on staging at first deploy). The 30-name sample test stays green in both modes; add the indexed-plan check as a Postgres-only test (`EXPLAIN` shows an index scan; list it for the ledger). Do not change the response shape (the golden `search.json` must not change).
- X2-11: `services/fund_page/score.py` returns `{"status": "unavailable", "reason": "score_off"}` while `explore.score_visible` is false or the metrics row has no score; with the flag on and a stored score returns the stored row. The held-fund branch of `score.py` is unchanged unless the plan says otherwise; say what you did under Decisions.

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED; "For Claude to run:"; "Decisions"; Postgres-only tests for the ledger; drift found). A missing document or a wrong path in this handoff is yours to work around and report, not a reason to stop.
