# Handoff: explore-h1-7-overview (H1-7: Explore settings, fund overview facts, calculator series (Tasks X1-9, X1-10, X1-11))
**Status:** OPEN (7 Dec 2026, round 3). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x1-search-fund-page-plan.md` (Tasks X1-9, X1-10 and X1-11); program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide").
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x1-overview` (new worktree, branch `batch/x1-overview`, cut from `batch/x1`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, then the plan's Tasks X1-9, X1-10 and X1-11 and the master plan's "Names verified in `debt-rc`".

## Your task queue
Task X1-9, then X1-10, then X1-11, one report with a section per task. Each task is its own file; stop on a task only for a missing file or a contradictory contract.

## Already in your base (use, do not rebuild)
- `app/services/explore/normalise.py`, `held.py` (`held_scheme_ids(db, user_id)`, `held_by(db, user_id, scheme_ids)`); the not-held fund page (`app/services/fund_page/summary.py`: `_latest_cached_on_or_before`, `_latest_ter_for_scheme`, `_household_holds_scheme`); the Explore router skeleton `app/api/explore.py`; the mockup tool `Docs/orchestration/explore-mockups/packet_ref.py`.
- NOT in your base yet (another lane is building it): `app/services/explore/schemas.py` and `search.py`. **Keep your response models inside your own service module** (or a file named for your task); do not create `schemas.py`.

## Decisions already made (so you do not stop to ask)
- X1-9: copy the pattern of `peer_median.py` (guard `if key not in SETTING_SPECS`). The `explore.rank_visible.*` keys: home, category, screener, compare, fund_page. One line registering the module at import in `app/main.py`.
- X1-10 and X1-11 each get their **own sub-router** (`app/api/explore_overview.py`, `app/api/explore_calc.py`) with one include line each in `app/api/explore.py` (Claude resolves any merge overlap); routes `GET /explore/funds/{scheme_id}/overview` and `GET /explore/funds/{scheme_id}/calc-series`. Own response models inside `overview.py` and `calc_series.py`. Unknown scheme 404, anonymous 401, `as_of` and `computed_at` in the payload.
- Overview facts reuse the not-held fund page helpers (NAV from stored prices only; expense ratio from the latest cost row, null if none). Size (AUM): the latest quarterly AAUM row if the table has one for the scheme, else null with no reason code. 52-week range from stored prices over 365 days. "Launched about" = the first stored price date. 3-year return only when the first price is at least 3 years old, else null.
- `report_card` and `what_changed` are exactly `{"status": "unavailable", "reason": "not_computed_yet"}` (owner decision OD-2: hidden until X4-8).
- Calc series: month-end prices of the fund since launch (last stored price on or before each month end), the benchmark's (use the existing scheme-to-benchmark mapping in the benchmark registry) aligned to the same dates, and the category average if a stored series exists; if there is none return `category_average: null` with `category_average_reason: "not_available"`, never compute it here. A fund younger than a preset reports `longest_period_months`. Decimal strings, ISO dates, no float anywhere (a test checks the JSON).
- Goldens: `backend/tests/golden/explore/overview.json` and `calc_series.json` from invented data.

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED; "For Claude to run:"; "Decisions"; Postgres-only tests for the ledger; drift found).
