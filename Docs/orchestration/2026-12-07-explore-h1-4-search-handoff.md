# Handoff: explore-h1-4-search (H1-4: GET /explore/search, Task X1-5)
**Status:** OPEN (7 Dec 2026, round 3). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x1-search-fund-page-plan.md` (Task X1-5); program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide").
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x1-search` (new worktree, branch `batch/x1-search`, cut from `batch/x1`, which already contains X1-1 columns, X1-2 normaliser and X1-3 held set). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude.
**Read first, in order:** `ui-common-rules-codex.md`, `wave-common-rules.md`, the Explore common rules, then the plan's Task X1-5 and the master plan's "Names verified in `debt-rc`".

## Your task queue
Task X1-5 only.

## What is already in your base (use, do not rebuild)
- `app/services/explore/normalise.py`: `normalise_name`, `base_name`, `option_kind`, `family_key`, `search_key`. Schemes now have nullable `option_kind`, `family_key`, `search_key` (filled by the daily job and a backfill; tests fill them by calling the helpers).
- `app/services/explore/held.py`: `held_scheme_ids(db, user_id)`, `held_by(db, user_id, scheme_ids)`.
- `app/api/explore.py`: an empty router (`prefix="/explore"`), already mounted in `app/main.py`.
- Schema files live next to services, not in `app/schemas/` (that folder does not exist): create `app/services/explore/schemas.py`.

## Decisions made here (so you do not stop to ask)
- **Files:** Create `app/services/explore/search.py`, `app/services/explore/schemas.py`, `app/api/explore_search.py` (a sub-router `router = APIRouter()`; add exactly one `include_router` line to `app/api/explore.py`). Auth: copy how `app/api/fund_page.py` gets the user (`get_data_user`), so no login gives 401.
- **One row per family** (`family_key`). The row shown is: the variant the user holds if they hold one of the family (`held_scheme_ids`); otherwise the Direct plan Growth variant (`plan_type` direct and `option_kind == "growth"`); otherwise any Growth variant; otherwise the live variant with the lowest name. Legacy plans (names containing Institutional or Retail plan) are never shown; inactive (not live) schemes are shown only when nothing live exists in the family.
- **Matching:** the normalised query is split into tokens; each token must prefix-match a token of `search_key` (SQL on SQLite and Postgres alike: `search_key LIKE 'tok%' OR search_key LIKE '% tok%'`). Order: exact name, prefix of the whole key, token match, then (Postgres only, behind a dialect check) trigram similarity. A query of one letter returns an empty result with the hint `type_more` (test `test_one_letter_query_returns_empty_with_hint`).
- **ISIN and code:** `INF[0-9A-Z]{9}` exact on the two ISIN columns; all digits exact on the AMFI code.
- **Managers and stocks groups:** implement both (managers from `scheme_fund_managers`, normalised name; stocks from the latest holdings batch by ISIN, `StockMaster`). Put them behind a module constant `INCLUDE_MANAGER_AND_STOCK_GROUPS = True` so Claude can switch them off after timing them on the staging copy (you cannot time anything).
- **Numbers:** `nav` and `nav_date` come from the stored latest NAV (no live fetch); Decimal strings via the helpers the fund page uses (`plain`).
- **Test data:** build about 30 invented schemes inside the test (no CSV needed unless you prefer one at `backend/tests/fixtures/search_samples.csv`) with spellings that exercise IDCW, Direct, Regular and a typo; expected scheme in the first five for each.
- **Golden:** `backend/tests/golden/explore/search.json` generated synchronously by calling your service on invented data; Claude regenerates it through TestClient.
- **Cannot run here:** TestClient and async tests. Write them, run the synchronous ones, and list the rest under `For Claude to run:`. That is not a block.

## Report
End with the CODEX REPORT block (status words: DONE, PARTIAL or BLOCKED as defined in the common rules): files changed, tests written and run, `For Claude to run:`, Postgres-only tests for the ledger, `Decisions`, drift found.
