# Handoff: explore-h2-6-lists-groups (H2-6: category, fund house and categories endpoints, seven groups and Top 5 (Tasks X2-8, X2-9))
**Status:** OPEN (7 Dec 2026, round 5). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x2-metrics-categories-plan.md` (Tasks X2-8 and X2-9); program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide").
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x2-lists` (new worktree, branch `batch/x2-lists`, cut from `batch/x2`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, then the plan's Tasks X2-8 and X2-9 and the master plan's "Names verified in `debt-rc`". The foundation documents moved to `Docs/PRDs/`.

## Your task queue
Task X2-8, then X2-9, one report with a section per task.

## Decisions already made (so you do not stop to ask)
- The seven-group mapping is **approved** and is the final text: `Docs/orchestration/2026-12-07-explore-od4-od6-drafts-for-owner.md` (OD-4: Retirement and Children's in Hybrid; debt index funds and debt ETFs in Index & ETFs; foreign-index ETFs in International). Build `CATEGORY_GROUPS` exactly from it; a test checks that every SEBI category in `explore_fund_metrics` test data sits in exactly one group.
- The data source is `explore_fund_metrics` (empty until J2 runs; tests insert invented rows). Reading: sub-router `app/api/explore_lists.py` with **one** include line in `app/api/explore.py` (Claude resolves overlap with the other lanes' include lines); plain `def` routes; envelope fields as the plan says; the sort allow-list is an explicit dict of column names, never a string put into SQL.
- The held flag is added after the cached read from `held_by` / `held_scheme_ids` (`app/services/explore/held.py`), per member scope as the other Explore routes do. `rank` and `score` are null unless the matching `explore.rank_visible.<page>` or `explore.score_visible` flag is on (read through the settings module; a page key for category lists is `category`).
- Side pockets are hidden; IDCW and bonus options are listed but not ranked (use `option_kind` and `is_live` from the table); limited-data funds are listed with `data_flags` (Q8). The `stale` flag is true when `computed_at` is older than 36 hours.
- Goldens: `backend/tests/golden/explore/categories.json`, `category_funds.json`, `amcs.json`, `amc_funds.json` from invented data with hand-computed literals.
- X2-9 `top_funds`: Growth and Direct by default, index funds and funds younger than the period excluded with a note code `young_fund` or `index_fund`, heading criterion text carried in the payload as a code (`ret_3y` and so on), never composed prose; the strings stay in the front end.

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED; "For Claude to run:"; "Decisions"; Postgres-only tests for the ledger; drift found). A missing document or a wrong path in this handoff is yours to work around and report, not a reason to stop.
