# Handoff: explore-h1-11-home-facts (H1-11: Explore home counters, Task X1-16a)
**Status:** OPEN (7 Dec 2026, round 5). **Parent plan:** a new task added by owner decision on 7 Dec (`decisions.md`, "five open items closed"); it sits beside Task X1-16 (Home) in `Docs/superpowers/plans/2026-12-07-explore-x1-search-fund-page-plan.md`. Program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide").
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x1-home` (new worktree, branch `batch/x1-home`, cut from `batch/x1`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, then the mockup text of Explore home via `python Docs/orchestration/explore-mockups/packet_ref.py S1 1` (the three counters under the search box), and `backend/app/api/explore_overview.py` plus `backend/app/services/explore/overview.py` as the pattern to copy.

## Your task queue
Task X1-16a only: `GET /explore/home`, a small facts endpoint for the three counters on the Explore home page.

## Decisions already made (so you do not stop to ask)
- Route `GET /explore/home` in a new sub-router `app/api/explore_home.py` with **one** include line added to `app/api/explore.py`. Plain `def` route (not `async def`), anonymous 401, same auth dependency as `explore_overview.py`.
- Service `app/services/explore/home.py`, own response model inside it. Payload: `fund_houses` (int), `categories` (int), `latest_price_date` (ISO date or null), `as_of`, `computed_at`.
  - `fund_houses` = number of distinct fund houses among live schemes (the same "live" rule the search service uses; find it in `app/services/explore/search.py` and reuse its helper or filter, do not write a second definition).
  - `categories` = number of distinct SEBI categories among live schemes (raw category string, non-empty).
  - `latest_price_date` = the latest stored price date across the schemes table's price history (`max` over stored prices; a cheap indexed read, no scan of the 22M-row table: use the same trick the NAV freshness check uses, find it, or take the max date for one very active scheme as a documented fallback and say so under Decisions). Never call the network.
- Read-only: no insert, no commit. Cache nothing in a table; a 60-second in-process cache is allowed if the existing explore services do the same, otherwise none.
- Golden: `backend/tests/golden/explore/home.json` from invented data with hand-computed literals (an oracle, not computed by the code under test). Tests: counts correct for a fixture with two fund houses, one non-live scheme (excluded) and three categories; null date when no prices; anonymous 401; no float and no write (assert no pending session objects).
- Do not touch `frontend/` (the front end uses it later through `api.ts`).

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED; "For Claude to run:"; "Decisions"; Postgres-only tests for the ledger; drift found). A missing document or a wrong path in this handoff is yours to work around and report, not a reason to stop.
