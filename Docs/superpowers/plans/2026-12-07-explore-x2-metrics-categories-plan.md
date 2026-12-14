# Explore X2: The Metrics Table, Home, Categories, Fund Houses, Watchlist (release 2)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax. Read `2026-12-07-explore-master-plan.md`, then `2026-12-07-explore-antigravity-packet-standard.md`. X1 must be on the release candidate (search columns, `option_kind`, settings, J1 running, gap repair done).

**Goal:** Browse by category and fund house with lists that load in under 300 ms, an Explore home with the brief's seven groups and "Top 5 by 3-year return", a watchlist with alerts, and the score and rank columns built and switched off.

**Architecture:** One narrow table `explore_fund_metrics` (one row per scheme, rewritten nightly by J2) turns every list into a read. J2 computes returns, risk, cost, size and ranks in a read-only pass per category-and-plan pool, using one shared peer-rule helper; the score columns copy the latest PUBLISHED row of an empty `fund_score_v2` table and J2 computes no score. J4 alarms when J2 or prices are stale. The watchlist is the only user-owned table in Explore.

**Tech Stack:** as the master plan.

**Spec:** Explore plan v4: 0F (top funds, watchlist, the 37 explainers), 0G (release 2), 7 (E1, E3, E4), 8 (the table and indexes), 9 (J2 and J4, run order), 10, 11, 11A, 12.3; "Built in Explore for Scorer V2" in 13; Scorer V2 decisions file for the peer rule and the benchmark map. Mockups: S26, S3, S9 b and c, S27, S23 (star and tray strip), S10 (list row), S8.

## Global Constraints

Master plan "Global Constraints" apply. Specific to X2: J2 never computes or shows a score and never writes `fund_scores` or `fund_score_v2` or any user table; scores and ranks are hidden unless their Admin flags are on and a test proves hidden-by-default; one return convention (Q16: the fund page's method, so a fund's 3Y return is one number across the app); one pool row per fund and plan (legacy Institutional and Retail plans out, then latest NAV, then longer history); side pockets tagged and hidden from lists; ETFs unranked in their own pools; IDCW and bonus not ranked; Direct Growth by default (V1 to V5).

## Review Focus

Master plan item 3 is owned here (X2-2). Added: **a pool under 6 funds** (Contra and Dividend Yield today) shows returns and risk but no rank and no score; **J2 starts before the price gap repair** and must refuse; **J2 fails late in the run**, earlier pools stay valid and the job exits non-zero; **a list older than 36 hours** says so; **a fund whose three-year return differs between a list and its fund page** fails the spot-check.

## Tasks

| # | Task | Worker | Size |
|---|---|---|---|
| X2-1 | Migration and model: `explore_fund_metrics` | Codex-BE | M |
| X2-2 | The one peer-rule helper and pool row picking | Codex-BE | M |
| X2-3 | Migration and model: empty `fund_score_v2` | Codex-BE | S |
| X2-4 | Category benchmark map and the TER gap | Codex-BE | S |
| X2-5 | Read-only pool loader | Codex-BE | M |
| X2-6 | J2: the metrics job | Codex-BE, **Opus review** | L |
| X2-7 | J4: freshness check | Codex-BE | S |
| X2-8 | Category, fund-house and categories endpoints | Codex-BE | L |
| X2-9 | Seven category groups and "Top 5" | Codex-BE | M |
| X2-10 | Search moves onto the stored key | Codex-BE | S |
| X2-11 | Fund page score read from the metrics row | Codex-BE | S |
| X2-12 | Watchlist: table, endpoints, export and deletion, alerts | Codex-BE | L |
| X2-13 | The 37 category explainers (content) | Claude drafts, Codex wires | M |
| X2-14 | Shared table, pagination, filter chips, shell routes | Codex-FE (shell: both reviewers) | L |
| X2-15 | Category page (S3, S9 b and c) | Antigravity | L |
| X2-16 | Fund-house page | Antigravity | M |
| X2-17 | Explore home v3 (S26) | Antigravity | L |
| X2-18 | Watchlist page and the star (S27, S23 strip) | Antigravity | M |
| X2-19 | Score chip and score and rank columns, off by default | Antigravity | M |
| X2-20 | List-row variants (S10) | Antigravity | S |
| X2-21 | Stale and limited-data states in lists (S8) | Antigravity | S |
| X2-22 | Integration gate (Opus review of J2) and carry-over list | Claude | S |

## Backend tasks (Codex)

### Task X2-1: `explore_fund_metrics`
**Files:** Create `<unnumbered>_x2_explore_fund_metrics.py`; Modify `backend/app/models/reference.py` (`ExploreFundMetrics`, no user key); Test `backend/tests/models/test_explore_fund_metrics.py`, migration round trip; Postgres trigram test to the ledger.
**Interfaces:** Columns by group exactly as plan section 8: identity (`scheme_id` PK, `name, base_name, amc_name, category_key, category_raw, plan_type, option_kind, idcw_frequency, isin, isin_reinvest, amfi_code`), search and eligibility (`search_key, family_key, is_live, is_index_fund, eligibility`), price, returns (`ret_1m ... ret_since_inception` as `Numeric` fractions), risk 3Y daily, cost and size (`ter, ter_period, ter_gap_bps, aum, aum_period`), score (copied; all nullable), rank (`cat_rank, cat_size, rank_1y, rank_3y, rank_5y, peer_flag`), manager, holdings, quality and meta (`missing_inputs, benchmark_key, similar_ids, computed_at, source_nav_date, formula_version`). Indexes: primary key; `(category_key, plan_type)` partial on live and eligible rows; `(amc_name, plan_type)`; Postgres only a trigram and a prefix index on `search_key`.
- [ ] **Step 1: red tests.** `test_round_trip_sqlite`; `test_columns_present_by_group`; `test_decimal_columns_are_numeric_not_float`; `test_partial_index_defined`. **Steps 2 to 5:** run, implement, pass, commit.

### Task X2-2: The peer-rule helper and pool row picking
**Files:** Create `backend/app/services/explore/peer_rule.py`; Test `backend/tests/services/explore/test_peer_rule.py`. After it lands, `services/analytics/peer_median.py` and the category-ranking card call it (a separate small commit with the debt tests unchanged).
**Interfaces:** Produces `peer_flag(n_funds: int) -> PeerFlag` (`"not_ranked"` under 6, `"small_peer_group"` for 6 to 9, `"none"` from 10); `pick_pool_rows(rows: Sequence[PoolRow]) -> list[PoolRow]` (one row per fund and plan: drop legacy Institutional and Retail plans; then the row with the latest NAV; then the longer history); the minimum 6 reads `debt.peer_min_funds` so debt and Explore agree.
- [ ] **Step 1: red tests.** `test_under_six_not_ranked`; `test_six_to_nine_small_peer_group`; `test_ten_or_more_none`; `test_duplicate_growth_rows_one_wins_latest_nav` (HSBC Multi Cap Regular and Sundaram Small Cap Direct style: two AMFI codes); `test_legacy_institutional_plan_dropped` (Nippon India Multi Cap Regular style); `test_tie_on_nav_uses_longer_history`; `test_categories_never_merged`.
- [ ] **Steps 2 to 5:** run, implement, pass, commit.

### Task X2-3: Empty `fund_score_v2`
**Files:** Create `<unnumbered>_x2_fund_score_v2.py`; model `FundScoreV2`; Test round trip.
**Interfaces:** One row per scheme and month: the field list is Pratik's section 8 record (spec PDF in `Docs/Scorer-V2/`; Claude pastes the exact field list into the handoff), plus `status` in `DRAFT, PUBLISHED, HELD`. No writer in Explore. **Step 1:** `test_table_exists_and_is_empty`; `test_status_values_constrained`. Steps 2 to 5 as usual.

### Task X2-4: Benchmark map and TER gap
**Files:** Create `backend/app/services/explore/benchmarks.py`; Test `.../test_benchmarks.py`.
**Interfaces:** `CATEGORY_BENCHMARK: Mapping[str, BenchmarkRef]` for the 11 diversified-equity categories (Large Cap on Nifty 100 TRI; Multi Cap on the Nifty 500 Multicap 50:25:25 series, marked `verified`; the rest from the Scorer V2 decisions file); `benchmark_for(category_key: str) -> BenchmarkRef | None`; `ter_gap_bps(ter: Decimal, same_plan_category_median: Decimal) -> Decimal` in basis points.
- [ ] **Step 1: red tests.** `test_all_eleven_categories_mapped`; `test_multi_cap_series_is_the_blend`; `test_other_category_returns_none`; `test_ter_gap_in_bps`. Steps 2 to 5 as usual.

### Task X2-5: Read-only pool loader
**Files:** Modify `backend/app/services/analytics/scheme_universe.py`; Test `backend/tests/services/analytics/test_scheme_universe_readonly.py`.
**Interfaces:** `load_pool(db: Session, category_key: str, plan_type: str) -> list[PoolRow]` that never inserts or commits (today a read can insert schemes and commit). Existing callers unchanged.
- [ ] **Step 1: red tests.** `test_load_pool_does_not_write` (assert no pending objects and no commit); `test_existing_callers_still_green` (run their suites); `test_pool_rows_have_prices_and_ter_keys`. Steps 2 to 5 as usual.

### Task X2-6: J2, the metrics job (Opus review)
**Files:** Create `backend/app/services/explore/metrics_job.py`, `backend/scripts/jobs/explore_metrics.py`; Modify `job_catalog.py` (job `explore-metrics`, 06:45 daily), `crontab.leapswitch`; Test `backend/tests/services/explore/test_metrics_job.py` (SQLite), `backend/tests/functional_postgres/test_metrics_job_pg.py`.
**Interfaces:** Produces `run_explore_metrics(db: Session, today: date) -> MetricsRunReport` (`pools_total, pools_failed, rows_written, exit_code`). Steps: single-run lock (advisory lock on Postgres, a row on SQLite); refuse unless `explore.gap_repair_done` is true and the newest stored price date is fresh (log why); load schemes once and take `option_kind`, `search_key`, `family_key` from the columns X1 wrote (J2 does not recompute them); per pool: `load_pool`, `pick_pool_rows`, bulk-read prices at the eight anchor dates and the 3-year daily series, compute returns by the fund page's method (Q16: reuse the fund page's return function, no new maths), risk, ranks by `peer_flag`, bulk-read cost, size, manager and holdings composition, copy score columns from the latest PUBLISHED `fund_score_v2` row (empty at first), upsert and **commit per pool**, free memory; afterwards mark rows of funds that left the live set and write `job_runs`. Exits non-zero when more than about 10% of pools fail; prints `EXPLORE_METRICS_ALERT` on partial failure; never writes a user table or any score table.
- [ ] **Step 1: red tests.** `test_refuses_when_gap_repair_not_done`; `test_refuses_on_stale_prices`; `test_second_run_is_blocked_by_the_lock`; `test_per_pool_commit_keeps_earlier_pools_on_failure`; `test_exit_nonzero_over_ten_percent_pools_failed`; `test_alert_line_on_partial_failure`; `test_under_six_pool_has_returns_no_rank`; `test_score_columns_empty_when_no_published_row`; `test_never_writes_user_tables` (table-write audit); `test_values_equal_fund_page_for_twenty_funds` (spot check fixture); `test_postgres_run_under_memory_budget` (VM).
- [ ] **Steps 2 to 5:** run, implement, pass, commit. Timings on the VM are the gate (X2-22).

### Task X2-7: J4, freshness check
**Files:** Create `backend/scripts/jobs/explore_freshness_check.py`; `job_catalog.py` (08:30 daily), crontab; Test.
**Interfaces:** `check_freshness(db: Session, now: datetime) -> list[str]` returns reasons when the metrics table's newest write is older than 36 hours or the newest price date older than 4 days; emails on a non-empty list (copy `check_manual_factsheets.py`).
- [ ] **Step 1: red tests.** `test_fresh_returns_empty`; `test_old_metrics_flagged`; `test_old_price_flagged`; `test_job_scheduled_after_j2`. Steps 2 to 5 as usual.

### Task X2-8: Category, fund-house and categories endpoints
**Files:** Create `backend/app/services/explore/lists.py`; Create `backend/app/api/explore_lists.py` (sub-router, one include line in `api/explore.py`); Test `backend/tests/api/test_explore_lists.py`; goldens `categories.json`, `category_funds.json`, `amcs.json`, `amc_funds.json`.
**Interfaces:** `GET /explore/categories`, `GET /explore/categories/{key}/funds?plan=&sort=&dir=&page=&size=`, `GET /explore/amcs`, `GET /explore/amcs/{key}/funds`. Envelope (E1): `as_of`, `computed_at`, `category`, `plan`, per-row `data_flags`, `stale: bool` when older than 36 hours; sort on an allow-list of columns with a stable tiebreak on `scheme_id`; page size 25 to 50; the held flag is added after the cached read (E4); `rank` and `score` are `null` unless the matching `explore.rank_visible.<page>` or `explore.score_visible` flag is on.
- [ ] **Step 1: red tests.** `test_sort_allow_list_rejects_free_text`; `test_stable_tiebreak`; `test_held_flag_added_after_cache`; `test_rank_null_when_flag_off`; `test_score_null_when_flag_off`; `test_stale_flag_over_36_hours`; `test_limited_data_funds_listed_with_flag` (Q8); `test_side_pockets_hidden`; `test_idcw_and_bonus_not_ranked`; `test_mount_requires_login`.
- [ ] **Steps 2 to 5:** run, implement, pass, commit.

### Task X2-9: Seven category groups and "Top 5"
**Files:** Create `backend/app/services/explore/category_groups.py`; extend the categories endpoint; Test.
**Interfaces:** `CATEGORY_GROUPS: Sequence[CategoryGroup]` (seven groups, a written mapping from SEBI categories to the brief's names; "Short and Medium Duration" is two SEBI categories; Claude writes the mapping, the owner approves it before this task starts); `top_funds(db: Session, category_key: str, plan: str, measure: Literal["ret_3y", "ret_1y", "ret_5y", "risk_adjusted"] = "ret_3y", n: int = 5) -> list[Row]` (Growth, Direct by default; index funds and funds younger than the period excluded with a note code; the heading carries the criterion).
- [ ] **Step 1: red tests.** `test_every_sebi_category_in_exactly_one_group`; `test_top_five_default_is_3y`; `test_young_funds_excluded_with_note`; `test_measure_switch`. Steps 2 to 5 as usual.

### Task X2-10 and X2-11 (small)
- **X2-10** `services/explore/search.py` reads `explore_fund_metrics.search_key` instead of `schemes` (and, if X1-5 cut managers and stocks, serves those groups from J2 output). Red tests: the 30-name sample still passes; one query plan check (indexed). 
- **X2-11** `services/fund_page/score.py` reads the metrics row's score columns for any fund; returns `{"status": "unavailable", "reason": "score_off"}` while `explore.score_visible` is false or the row is empty. Red tests: `test_score_off_returns_unavailable`; `test_score_on_returns_stored_row` (flag on in the test only).

### Task X2-12: Watchlist
**Files:** Create `<unnumbered>_x2_user_watchlist.py`; model `UserWatchlist` in the user models; `backend/app/services/explore/watchlist.py`; extend router; Modify the data export and the account-deletion cascade; Test `backend/tests/services/explore/test_watchlist.py`, `backend/tests/api/test_explore_watchlist.py`.
**Interfaces:** Table `user_watchlist(user_id, scheme_id, added_at, alerts: bool)`, unique `(user_id, scheme_id)`; `GET /explore/watchlist` (rows with today's price, 1Y and 3Y, cost, "what changed this month" lines from `portfolio_events`), `PUT /explore/watchlist/{scheme_id}` (add; body `alerts`), `DELETE /explore/watchlist/{scheme_id}`; alerts (manager change, cost change, exit-load change, a big portfolio change, the fund's month published) through the notification system, in-app and optionally in the monthly email, each category switchable in Notification settings.
- [ ] **Step 1: red tests.** `test_add_is_idempotent`; `test_delete_only_own_rows`; `test_included_in_data_export`; `test_cascade_on_account_deletion`; `test_alert_fires_on_manager_change`; `test_no_alert_when_alerts_off`; `test_mount_requires_login`; `test_wrong_user_cannot_read_other_list`. Steps 2 to 5 as usual.

### Task X2-13: The 37 category explainers
- [ ] **Step 1 (Claude):** draft one short plain-language page per SEBI category that needs explaining (what it invests in, what moves its returns, typical risks, typical holding period, costs), checked against SEBI's categorisation circular; no advice words; saved as the seed file `backend/app/content/explore_category_explainers.json` (key, title, body, version, reviewed_on). **Step 2 (Codex):** seed them into the Admin Content module (versions and a yearly review reminder already exist) and add the explainer to the category endpoint. **Red tests:** `test_all_37_present_and_nonempty`; `test_no_banned_words` (best, recommended, invest now, guaranteed); `test_endpoint_includes_explainer`. The owner does not review line by line (Q7).

## Front-end foundation (Codex)

### Task X2-14: Shared table, pagination, filter chips, shell routes
**Files (under `frontend/src/features/explore/components/`):** `SortableTable.tsx`, `Pagination.tsx`, `FilterChips.tsx`; shell: `explore-category.route.tsx` (`/explore/categories/:categoryKey`), `explore-amc.route.tsx` (`/explore/amcs/:amcKey`), `explore-watchlist.route.tsx` (`/explore/watchlist`); `paths.ts`, `registry.test.ts`; `api.ts` methods; fixtures from goldens; tests.
**Interfaces:** `SortableTable<T>({ columns, rows, sort, onSort, rowKey })`; `Pagination({ page, pages, onPage })`; `FilterChips({ options, value, onChange, ariaLabel })`. Replace none of the three hand-rolled tables elsewhere in this task.
- [ ] **Step 1: red tests.** table sort asc and desc, keyboard header activation, empty state; pagination boundaries; chips `aria-pressed`; `registry.test.ts` for the three new routes; copy test additions. **Steps 2 to 5:** run via `wave-fe-check.sh`, implement, pass, commit.

## Antigravity packet cards

Common as X1 (folder `C:\Users\Dell\ag-explore-x2-<lane>`, branch `ag/x2-<lane>`).

| Card | Mockups | Route | Builds | Test id prefix |
|---|---|---|---|---|
| X2-15 Category page | S3, S9 b and c | `/explore/categories/:categoryKey` | `CategoryPage.tsx`, `components/RankedFundTable.tsx`, `CategoryExplainer.tsx`, `TopFundsStrip.tsx` | `ex-cat-` |
| X2-16 Fund-house page | composed from S3 (no mockup; owner approves the composition) | `/explore/amcs/:amcKey` | `AmcPage.tsx`, `components/AmcHeader.tsx` | `ex-amc-` |
| X2-17 Home v3 | S26 (replaces the X1 home; S1b stays) | `/explore` | `ExplorePage.tsx` (edit), `components/CategoryGroupTabs.tsx`, `CategoryCard.tsx`, `TopFiveList.tsx` | `ex-home-` |
| X2-18 Watchlist | S27, S23 (star and tray strip only; Report and Ask are out) | `/explore/watchlist`, star on fund page, rows, search results | `WatchlistPage.tsx`, `components/WatchStar.tsx`, `WatchlistRow.tsx` | `ex-watch-` |
| X2-19 Score chip and columns | S3 (Rank and score columns and the banner) | lists | `components/ScoreChip.tsx`, `RankCell.tsx`; render nothing unless the prop `visible` is true; the page passes the flag from the API's non-null value | `ex-score-` |
| X2-20 List rows | S10 (expanded variants under one list row) | lists | `components/VariantRows.tsx` | `ex-variant-` |
| X2-21 List states | S8 b, e (stale, limited data), a (empty filter) | lists | uses X1 states; adds missing copy | `ex-state-` |

Per-card acceptance beyond the standard: every row shows the `SchemeLogo`; a held fund shows the badge on every row; the criterion is printed in each "Top 5" heading; ranks and scores are absent in the default fixture and present only in the named flag-on fixture (test); page size 25.

### Task X2-22: Integration gate and carry-over list (Claude; nothing is deployed per wave)
**Carry-over from G1 of X2-5, X2-7, X2-10, X2-11, X2-12 (7 Dec):** (a) item (b) above is fixed (`10c9d5ca`); (b) the X2-11 reader returns `status: "ready"` with `score`/`band` for a not-held fund, while the existing `ScoreCard.tsx` reads `final_score` for anything not `unavailable`: **X2-19 must adapt the front end (or mount a new card) before `explore.score_visible` is turned on**; (c) `explore_freshness_check.py` reuses the factsheet `_alert` line (`FUND_MANAGER_ALERT amc=Explore`) and mails through `run-job.sh` on exit 1: optional own token `EXPLORE_FRESHNESS_ALERT`; its price check scans the `nav_history` primary key once a day (fine), `max(explore_fund_metrics.nav_date)` is the cheap alternative; (d) `search_funds` runs one catalog query (`has_table`) per request: cache per process once true if it shows in timings; (e) `GET /explore/home` finds the latest price date with one backwards index lookup per scheme (about 15,000 lookups per call, no cache): **measure at staging; add a 5 minute in-process cache if over 100 ms**; (f) watchlist: the lines on `GET /explore/watchlist` come from `portfolio_events` (only `manager_changed` and `month_published`, never `xray_big_change`, because it is generated from one household's holdings and would reveal that someone holds the fund); the proper source is a public reference table; the cost, exit-load, big-portfolio-change and fund-month alert producers are deferred (`TODO(X2-12b)`); the `0080` downgrade deletes the five kinds' notifications and the watchlist rows; (g) the Postgres-only tests for the staging guide: `test_explore_watchlist_pg.py`, `test_x2_search_metrics_pg.py`, `test_search.py::test_postgres_typos_in_first_five`, `test_x1_nav_topup_pg.py`.
**Carry-over from G1 of X2-1 to X2-4 (7 Dec):** (a) `CATEGORY_BENCHMARK` and `benchmark_for` are keyed by the **raw SEBI category string** (for example "Equity Scheme - Large Cap Fund"), while `explore_fund_metrics.category_key` may be a slug: J2 (Task X2-6) must pass the raw category to `benchmark_for`, and the J2 handoff says so; (b) `explore_fund_metrics` model uses `server_default="false"` (a string) for `is_live` and `is_index_fund`, the migration uses `text("false")`: align the model at the next touch; (c) the metrics migration relies on `pg_trgm` from 0076 and does not create the extension (fine in the one deploy, since 0076 runs first); (d) `peer_flag` with a configured `debt.peer_min_funds` above 10 never returns `small_peer_group` (acceptable, not covered by the plan); (e) numbering at merge: 0077 is the X1-6 consent migration, then 0078 `x2_explore_fund_metrics`, then 0079 `x2_fund_score_v2` (revision ids, file names and the tests that load `x2_*.py` change together); both X2 lanes insert a class after `Scheme` in `models/reference.py` (trivial conflict).
- [ ] **Step 1: integration gate on the developer machine, before this wave merges into `batch/explore-candidate`:** the Opus review of J2 and the pool rules is closed; the 20-fund spot check (table values equal fund-page values) on the fixture set; ranks and scores verified hidden by default; every list test green; the fidelity gate on every card; the owner approves the screenshots and the seven-group mapping.
- [ ] **Step 2: merge.** `--no-ff` into `batch/explore-candidate`; number this wave's migrations from `mf-migration-ledger.md` and check each is additive; run the affected back-end and front-end sets, `npx tsc -b`, `npx oxlint`, `npm run build` and the guards; Sonnet whole-branch review; record in `decisions.md`, `session.md` and the ledger.
- [ ] **Step 3: carried to the one combined staging guide (master plan Task M4, written only when the owner asks; the manager's Claude runs it on the LeapSwitch VM behind `ls-redesign` after everything is built):** migration then code; first J2 run by hand with timing and peak memory (target under 15 minutes and 1 GB), then five nights observed; a category page opens in under 300 ms on the VM; crontab diff for J2 and J4; the Postgres-only tests of J2 and the trigram index.

## Self-review record

| Check | Result |
|---|---|
| Spec coverage (0G release 2, table, J2, J4, explainers, watchlist, score groundwork) | each has a task |
| Type consistency (`PeerFlag`, `PoolRow`, `MetricsRunReport`, `BenchmarkRef`) | defined here, reused in X3 and X4 |
| Review Focus tests present | X2-2, X2-6, X2-7, X2-8 |
| Proportion | signatures and test names; no bodies |
