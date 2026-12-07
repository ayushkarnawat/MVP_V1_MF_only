# Handoff: explore-h1-5-fit (H1-5: portfolio fit (Task X1-6))
**Status:** OPEN (7 Dec 2026, round 3). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x1-search-fund-page-plan.md` (Task X1-6); program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide").
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x1-fit` (new worktree, branch `batch/x1-fit`, cut from `batch/x1`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, then the plan's Task X1-6 and the master plan's "Names verified in `debt-rc`".

## Your task queue
Task X1-6 only.

## Already in your base (use, do not rebuild)
- `app/services/explore/normalise.py`, `held.py` (`held_scheme_ids(db, user_id)`, `held_by(db, user_id, scheme_ids)`); the not-held fund page (`app/services/fund_page/summary.py`: `_latest_cached_on_or_before`, `_latest_ter_for_scheme`, `_household_holds_scheme`); the Explore router skeleton `app/api/explore.py`; the mockup tool `Docs/orchestration/explore-mockups/packet_ref.py`.
- NOT in your base yet (another lane is building it): `app/services/explore/schemas.py` and `search.py`. **Keep your response models inside your own service module** (or a file named for your task); do not create `schemas.py`.

## Decisions already made (so you do not stop to ask)
- Overlap = sum over stocks of min(weight in the candidate fund, weight in the household's portfolio), matched by ISIN, as the plan says. Read the portfolio side from the household's **stored look-through section** (find it: grep for `look_through` / `lookthrough` under `app/services/analytics` and the stored-results tables). Never recompute it. If the stored shape has names but no ISIN for a stock, join to `stock_master` by name to get the ISIN and say so under Decisions; do not stop.
- Candidate side: the fund's latest written holdings batch in `scheme_holdings` (stocks with ISIN, weight as Decimal). No batch: `Unavailable(reason="no_disclosure")`.
- Reason precedence when several apply: `consent_required`, then `no_portfolio`, then `no_lookthrough`, then `no_disclosure`.
- Consent: purpose key `explore_portfolio_fit`, following the append-only consent records of migrations 0021/0022 (read them first). If purposes are rows in a table, add one **unnumbered** migration `x1_fit_consent.py` (`down_revision = "0076"`, comment `# NUMBERED AT MERGE`) and say so in the report; if they live in code, code only. The wording is already approved: `Docs/orchestration/2026-12-07-explore-od4-od6-drafts-for-owner.md` (OD-6). The wording is published through Admin, not hard-coded in the route; register the exact strings the same way 0069 does.
- Caveat codes travel in the payload: `disclosure_may_be_weeks_old` and `overlap_not_good_or_bad` (the approved sentences stay in the front end).
- Own models in `app/services/explore/fit.py`; router `app/api/explore_fit.py` as a sub-router, **one** include line added to `app/api/explore.py`. Route: `GET /explore/funds/{scheme_id}/portfolio-fit`; unknown scheme 404; anonymous 401; the response carries `as_of` and `computed_at`.
- Fixtures: `backend/tests/fixtures/explore/synthetic_households.py`, ten invented households with hand-computed overlaps written as literals in the test (an oracle, not computed by the code under test). Include one with a fund held by two members, one with no look-through, one with Decimal weights that sum to 99.8.
- Member scope: `scope` is "family" or a member id; exposure changes with it (a red test names this).
- Decimal everywhere; weights returned as strings with 2 decimals.

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED; "For Claude to run:"; "Decisions"; Postgres-only tests for the ledger; drift found).
