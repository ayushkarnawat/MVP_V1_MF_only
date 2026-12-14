# Handoff: explore-h2-8-watchlist (H2-8: watchlist (Task X2-12))
**Status:** OPEN (7 Dec 2026, round 5). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x2-metrics-categories-plan.md` (Task X2-12); program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide").
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x2-watch` (new worktree, branch `batch/x2-watch`, cut from `batch/x2`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, then the plan's Task X2-12 and the master plan's "Names verified in `debt-rc`". The foundation documents moved to `Docs/PRDs/`.

## Your task queue
Task X2-12 only.

## Decisions already made (so you do not stop to ask)
- Migration: **unnumbered** `x2_user_watchlist.py`, `down_revision = "0079"` (the current head in your base), comment `# NUMBERED AT MERGE`; Claude numbers it 0080. Table `user_watchlist(user_id, scheme_id, added_at, alerts)`; unique `(user_id, scheme_id)`; foreign keys to users and schemes, `ON DELETE CASCADE` on the user; `alerts` Boolean with `server_default=sa.text("false")` in **both** the model and the migration (a past slip: `server_default="false"` as a plain string is truthy on SQLite).
- Model `UserWatchlist` goes in the file where the other user-owned models live (find it, beside the consent or household models). Service `app/services/explore/watchlist.py`; router `app/api/explore_watchlist.py` as a sub-router with **one** include line in `app/api/explore.py`. Routes as the plan says. All routes need login (anonymous 401); a user only sees and deletes their own rows; deleting a row that is not theirs returns 404, never 403.
- Data export and account deletion: find both (grep `data_export` and `delete_account` or `account_deletion` under `app/`); add the table to each, following how an existing user table (for example the consent or notification-settings table) is handled there; the cascade test deletes the account and asserts zero rows left.
- Alerts: use the existing notification system (grep `notification` under `app/services`). Add the five categories (manager change, cost change, exit-load change, big portfolio change, fund month published) as switchable categories in the notification settings the way existing categories are registered. The alert **producer** for "manager change" is in scope (a function `emit_watchlist_alerts(db, event)` that takes a `portfolio_events` row and notifies each user who watches that fund with alerts on); the other four producers are not in scope: leave a `# TODO(X2-12b)` and list them under Decisions. Test the two named in the plan.
- `GET /explore/watchlist` rows: today's price from stored prices only, 1Y and 3Y returns (null when the fund is too young), cost from the latest cost row, and "what changed this month" lines from `portfolio_events` for that fund in the current month (empty list when none). Decimal strings, no float.
- No front end in this task.

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED; "For Claude to run:"; "Decisions"; Postgres-only tests for the ledger; drift found). A missing document or a wrong path in this handoff is yours to work around and report, not a reason to stop.
