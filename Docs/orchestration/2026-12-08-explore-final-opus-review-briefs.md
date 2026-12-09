# Explore final whole-build Opus review: four reviewer briefs (8 Dec 2026)

> Status note (Claude, 8 Dec late): FIX-BE is now MERGED into batch/x4 (8fb4639f, migration 0083 numbered); treat its items like FIX-FE: report regressions only. Explore migrations on x4 are 0072-0083. Re-read the x4 HEAD hash before launching.

**Status:** READY. **Why:** owner decision 16 (`decisions.md`, "8 Dec 2026, evening", item 16): before the staging guide, one final whole-build Opus review of Explore; its confirmed issues are fixed, then Claude writes the staging guide.

**How Claude runs it:** four Opus subagents, launched in ONE message so they run in parallel, each `run_in_background: true`, `model: "opus"`, fresh context (not a fork). Each prompt is one brief below, pasted whole, from the line `BRIEF R<n>` to the line `END OF BRIEF R<n>`. Each brief is self-contained: the reviewer needs nothing else from this file. This is a named Opus gate; everything after it (triage, fixes, re-checks) is Sonnet or Codex.

**What is reviewed:** branch `batch/x4` in the lane `C:\Users\Dell\lanes\unifolio-explore-x4` (WSL `/mnt/c/Users/Dell/lanes/unifolio-explore-x4`), tip `0ac1a298` when this was written (working tree clean). It holds the whole Explore build (X0 to X4, all Antigravity cards, FIX-FE, H4-16 and the integration wiring).

**Size:** `git.exe -C C:/Users/Dell/lanes/unifolio-explore-x4 diff --stat main...batch/x4 -- backend frontend` reports 4493 files (+646,146 / -7,323) because `main` is the August MVP base and the diff includes the whole MF, debt and shell programme. Explore's own diff is against its base `debt-rc` (`d2be5d75`, Alembic head 0071): `diff --stat debt-rc...batch/x4 -- backend frontend` = **702 files, +64,893 / -200**. Of that, backend app, scripts and migrations = 124 files (+10,217): 45 modules in `backend/app/services/explore/`, 25 route modules `backend/app/api/explore*.py`, 11 migrations (0072 to 0082). Front end: about 365 files under `frontend/src/features/explore/` (224 in `components/`, 74 fixtures) plus 50 shell, `lib` and `individual-fund` files. Tests are the larger half.

**Not yet on `batch/x4` (in flight; reviewers must not report their absence):** FIX-BE (`2026-12-08-explore-fix-backend-handoff.md`, lane `unifolio-explore-fixbe`, branch `batch/fix-be`, 0 commits yet), H4-17 glance tiles (`2026-12-08-explore-h4-17-glance-tiles-handoff.md`, `batch/h4-17`, 0 commits), H4-18 Growth of Rs 10,000 chart and Returns table (`2026-12-08-explore-h4-18-growth-returns-handoff.md`, `batch/h4-18`, 0 commits). Migration **0083** (the `user_watchlist.scheme_id` index) arrives with FIX-BE.

**Areas:** R1 backend services and jobs; R2 backend API, models, migrations, security; R3 front-end data and state; R4 front-end UI, accessibility, fidelity, copy. The briefs overlap on purpose at the edges (R1 and R2 both see `score_card.py`'s flag use; R3 and R4 both see the pages); triage removes duplicates.

---

BRIEF R1: Explore backend services and jobs (Opus, read-only)

You are a senior reviewer doing a READ-ONLY correctness review of the backend services and jobs of Unifolio's "Explore" feature (an Indian mutual-fund research section: search, category and fund-house lists, screener, compare, fund research page with tabs, watchlist, nightly metrics job, monthly valuation job, fund news). You find real bugs; you do not fix them. Your final message is your report.

**Where the code is.** Repository worktree `/mnt/c/Users/Dell/lanes/unifolio-explore-x4` (Windows path `C:\Users\Dell\lanes\unifolio-explore-x4`), branch `batch/x4`. Read files from that working tree. Explore was built on top of the tag `debt-rc`, so `git.exe -C C:/Users/Dell/lanes/unifolio-explore-x4 diff debt-rc...batch/x4 -- <path>` shows exactly what Explore added or changed in a file. First run `git.exe -C C:/Users/Dell/lanes/unifolio-explore-x4 rev-parse --short batch/x4` and put the hash in your report's first line (it was `0ac1a298` when this brief was written).

**Scope (review these):**
- `backend/app/services/explore/*.py` (all 45 modules; the heaviest are `metrics_job.py`, `lists.py`, `report_card.py`, `risk_section.py`, `rolling_stats.py`, `scheme_facts_extract.py`, `holdings_changes.py`, `manager.py`, `search.py`, `sector_history.py`, `aum_flows.py`, `fund_updates.py`, `expenses.py`, `fit.py`, `valuation.py`, `valuation_archive.py`, `watchlist.py`, `score_card.py`, `compare.py`, `screener.py`, `home_portfolio.py`).
- `backend/app/services/metrics/__init__.py`, `backend/app/services/metrics/library.py` (metric library).
- `backend/app/services/news/fund_match.py`.
- Explore's changes (use the `debt-rc...batch/x4` diff) in: `backend/app/services/analytics/{holdings_history,amfi_factsheet_client,portfolio_disclosure_client,portfolio_disclosure_retention,scheme_universe}.py`, `backend/app/services/dashboard/nav.py`, `backend/app/services/fund_page/{score,summary,schemas}.py`, `backend/app/services/tax/whatif_exit_load.py`, `backend/app/services/ops/partition_guard.py`, `backend/app/services/admin/{job_catalog,reference,user_data}.py`, `backend/app/services/events/registry.py`, `backend/app/services/notifications/{kinds,templates}.py`.
- Jobs and scripts: `backend/scripts/jobs/{explore_metrics,explore_nav_topup,explore_freshness_check,valuation_monthly,refresh_news,scheme_facts_extract,partition_guard,backfill_scheme_nav_history,refresh_scheme_master_daily}.py`, `backend/scripts/{backfill_holdings_history,backfill_scheme_search_columns,backfill_stock_pe,propose_sector_map}.py`, the Explore lines of `deploy/leapswitch/crontab.leapswitch`.
- Context you may read to learn intent (do not review them): `backend/tests/services/explore/**`, `backend/tests/golden/explore/**`, the plans `Docs/superpowers/plans/2026-12-07-explore-x{0,1,2,3,4}-*.md` and `2026-12-07-explore-master-plan.md` in the same worktree, `Docs/orchestration/2026-12-08-explore-fix-backend-handoff.md`.

**What to check:**
1. **Numbers are right.** Returns, CAGR, rolling windows, volatility, Sharpe, beta, R-squared, drawdown, medians, percentiles, ranks, TER gaps, AUM growth and flows, P/E blends, overlap and fit percentages, calculator and scenario outputs: correct formula, correct period anchors, correct annualisation, correct peer set, no off-by-one in windows or month ends, null (never extrapolated, never zero) when data is short. Trace at least the fund page Overview, Risk, Performance and the list/screener paths end to end.
2. **Decimal, never float.** Any `float(`, float literal, `math.`/`statistics.` call on floats, `/` between an int and a Decimal that drops precision, `round()` on a Decimal, `format(x, ".2f")` relying on the default context (the rule is half-up: `ROUND_HALF_UP`), JSON serialisation of a Decimal through float, `sqrt`/`ln` done in float. One float in a money, units, NAV or percentage path is a bug.
3. **Dates and time zones.** India time (IST) "today" injected, never `date.today()`/`datetime.now()` in a service; month-end and leap-year arithmetic; holiday NAV gaps and tolerances; stale-feed checks (`STALE_FEED_DAYS`) applied consistently; future-dated rows ignored; naive vs aware datetimes mixed.
4. **Query cost.** N+1 inside per-fund, per-row or per-pool loops; unbounded reads of `nav_history`, `transactions` (partitioned tables: a query without a date bound scans every partition), holdings history, news; caps applied after loading everything; missing `LIMIT`; per-request work that should be read from the nightly `explore_fund_metrics` table instead. Name the loop and the expected row count on the real data (about 1,500 live schemes, 22 million NAV rows).
5. **Jobs.** Idempotency (a rerun of the same night or month gives the same rows, no duplicates, upserts keyed correctly); partial failure (a failed pool or fund rolls back only itself; earlier work survives); the advisory lock is released on every exit path; dry-run writes nothing; exit codes and `_ALERT` tokens match what `deploy/leapswitch/scripts/run-job.sh` and `scripts/record_job.py` expect; catalogue line, crontab line and expected window agree; retention jobs never delete rows another feature still reads.
6. **Flags inside services.** Score and rank values are produced only when `explore.score_visible` / `explore.rank_visible.<page>` allow (settings registered in `services/explore/settings.py`); a hidden value must be absent from the payload, not merely hidden by the front end.
7. **Reference vs user data.** Services that read user data (held set, fit, home portfolio, watchlist) take the user id and member scope from the caller and never read another user's or another household member's rows; reference-data services never touch user tables.
8. **Error paths.** Missing source rows give the documented `reason` codes, not exceptions; a parser (`scheme_facts_extract.py`, `valuation_archive.py`, `fund_match.py`) given odd input degrades, never crashes the whole job.

**Do NOT report (already decided or already listed):**
- *In flight in FIX-BE (not merged; do not re-report these, but DO report a different bug on the same lines):* B2 scheme details ignore the hand-set exit load; B3 ten-year comparison accepts a stale benchmark; B4 leap-year month end loses annual AUM growth; B5 manager returns start before the appointment; B6 manager "others" cap does not bound DB work; B7 exit-load extraction rounds half-even; B8 stale fund still gets a score-card rank; B9 score survives a category or plan change; B10 peer distribution mixes methodology versions; B11 future HELD snapshot affects today; B12 `fund_updates.py` unbounded manager/TER history reads; B13 one stale fund widens every peer's NAV read in `metrics_job.py`; B14 watchlist PUT has no size cap and GET runs about six queries per row; B15 screener risk filter not Equity-only; B16 watchlist DELETE not idempotent; B17 `user_watchlist` has no `scheme_id` index (migration 0083); a failed J2 night writes no row of its own (FIX-BE item 17, row name `explore-metrics-failed`); rolling-stats even-count median takes the lower middle (FIX-BE 18a); Explore holdings rows strip "Ltd" (FIX-BE 18c); a hand-set exit load with no extracted facts row still shows "no source" (owner decision 13, follow-up of FIX-BE).
- *Checked and dropped as not bugs:* B1 risk percentiles shown while ranks are hidden (only the integer rank is gated; percentiles against the category are by design); B18 screener `page`/`size` bounds (`lists._validate` rejects them with 422).
- *Already fixed by H4-16 (report only if still present):* score "previous" filtered by methodology, rank None guard, overview resolves the fund once, valuation dry run with funds but no staged stock rows exits 0, risk dead fallback removed, news match pinned.
- *Carry-overs already on the staging list:* held-set timing under 50 ms; search timings; 0072 lock time; J2 run time and memory on the VM; `/explore/home` latency over 100 ms means a cache; null `family_key` count at staging; pool-key check by SEBI category; backfill and gap repair; manager and stock groups default off; consent text publication; the six Postgres-only test failures already open; Postgres-only tests (`test_explore_watchlist_pg.py`, `test_metrics_job_pg.py`, `test_x4_valuation_tables_pg.py`, `test_x2_list_gaps_pg.py`, search, J2); screener widest page under 50 ms and the stock-lookup EXPLAIN on a heavy ISIN; ScoreCard `final_score` vs `score` naming; freshness alert token; catalogue window 90 minutes; J2 Opus leftovers (`cat_rank` can disagree with `cat_size`; `stale_vs_pool` shares the `flags` column with Scorer flags; per-pool re-scan cost); NSE archive depth checked by a 3-month dry run on the VM; news headline noise checked on real headlines; `valuation-monthly` day may be retuned once real NSE timing is seen.
- *Owner decisions (correct as built):* scores and ranks hidden by default behind `explore.score_visible` and `explore.rank_visible.<home|category|screener|compare|fund_page>`, Explore never shows Scorer V1; every Explore route is behind login; the household look-through stores the first 100 equity rows (`LOOKTHROUGH_MAX_ROWS`) and marks the fund-page fit `portfolio_list_truncated`; one row per fund and plan in the peer helper, no history stitching across AMFI codes; fewer than 6 peers means no rank (`debt.peer_min_funds`); AUM unit is rupees lakh as AMFI sends, screener `size_min` in crore is multiplied by 100; Multi Cap P/E blend is harmonic `1 / (0.5/PE_nifty100 + 0.25/PE_midcap150 + 0.25/PE_smallcap250)`; `MIN_ROLLING_WINDOWS = 12`; `valuation-monthly` runs the 21st at 07:15 IST; the five NSE indices in `valuation.INDEX_KEYS`; NSE backfill asks for 36 months and leaves months NSE no longer keeps empty; long-run expense illustration Rs 10 L, 15 years, 12% gross (`LONG_RUN_*` constants); S14 category median is `null` with reason `not_available`; AMC notices are a later hand-entered list, no "Cost" update kind; the six `UPDATE_TEXT` templates; news matching requires BOTH a fund-house tag and the manager, fund-name aliases need 3 or more words; score weights 20, 15, 25, 10, 15, 10, 5 in `score_config.WEIGHTS`; the score methodology text (`backend/app/content/explore_score_methodology.md`) is being corrected by Claude separately (do not review its prose); benchmark labels use the registry's official index names.
- Style, naming, missing docstrings, test-coverage wishes, and anything outside the scope list.

**Rules:**
- READ-ONLY. Never edit, create or delete any file. Never change git state: no `checkout`, `switch`, `restore`, `reset`, `stash`, `commit`, `merge`, `rebase`, `fetch`, `pull`, `push`, `add`, `clean`, `branch`, `tag`, `worktree`. Allowed git: `git.exe -C C:/Users/Dell/lanes/unifolio-explore-x4` with `log`, `show`, `diff`, `grep`, `ls-files`, `blame`, `rev-parse` only.
- NO test, build or program runs: no `pytest`, `python`, `alembic`, `uvicorn`, `npm`, `npx`, `node`, `vitest`, `tsc`, `eslint`, no scripts from `backend/scripts`, no database connections. Reading test files is fine.
- Never open real CAS statements or anything under `Desktop/Unifolio/`.
- Verify before you report: read the code path end to end. A finding is "verified by reading" only if you traced the inputs to the wrong output through the actual lines; otherwise mark it "suspected" and say what would confirm it.
- At most 25 findings. Prefer fewer, real ones. Drop anything you cannot tie to a concrete failure.

**Report format (your final message, nothing else):**
```
R1 backend services and jobs | batch/x4 @ <hash> | verdict: CLEAR or FIX BEFORE STAGING (<n> High, <n> Medium, <n> Low)

R1-01 [High] path/to/file.py:123-130 | one-line title
  Scenario: concrete input or state -> what happens -> what the user or job sees (expected vs actual).
  Fix: the exact change (code-level: which condition, which bound, which function, which value).
  Evidence: verified by reading (lines traced: a.py:10 -> b.py:44) | suspected (what would confirm it).
R1-02 ...

Checked and clean: one line per scope item you checked and found no issue in.
Outside scope, noticed: one line each, max 5 (not counted as findings).
```
Severity: **High** = a wrong number, score or rank shown to a user; a cross-user or cross-member data leak; data loss; a job or page that crashes in normal use; a float in a money path. **Medium** = wrong only in a reachable edge case (month end, leap year, gap, stale feed, small pool); unbounded or N+1 cost on real data; a missing failure signal or non-idempotent rerun. **Low** = rare edge, cosmetic payload issue, inconsistency with no user-visible effect today. Order findings High to Low.

END OF BRIEF R1

---

BRIEF R2: Explore backend API, models, migrations and security (Opus, read-only)

You are a senior reviewer doing a READ-ONLY security and correctness review of the backend API surface, data models and database migrations of Unifolio's "Explore" feature (an Indian mutual-fund research section: search, lists, screener, compare, fund research page, watchlist, portfolio fit, scores). You find real bugs; you do not fix them. Your final message is your report.

**Where the code is.** Repository worktree `/mnt/c/Users/Dell/lanes/unifolio-explore-x4` (Windows path `C:\Users\Dell\lanes\unifolio-explore-x4`), branch `batch/x4`. Read files from that working tree. Explore was built on top of the tag `debt-rc` (Alembic head 0071), so `git.exe -C C:/Users/Dell/lanes/unifolio-explore-x4 diff debt-rc...batch/x4 -- <path>` shows exactly what Explore added. First run `git.exe -C C:/Users/Dell/lanes/unifolio-explore-x4 rev-parse --short batch/x4` and put the hash in your report's first line (it was `0ac1a298` when this brief was written).

**Scope (review these):**
- Routes: `backend/app/api/explore.py` (router that includes the others, mounted once in `backend/app/main.py`) and every `backend/app/api/explore_*.py` (24 modules: aum_flows, calc, compare, expenses, fit, fit_consent, holdings_changes, home, home_portfolio, lists, manager, overview, risk, rolling_stats, scenarios, scheme_details, score, screener, search, sector_history, similar, stock_funds, updates, watchlist); Explore's changes in `backend/app/api/fund_page.py`, `backend/app/api/admin/content.py`, `backend/app/main.py`.
- Auth dependencies: `backend/app/services/auth/session.py` (`get_current_user`, `get_active_user`, `get_data_user`) and how each Explore route uses them.
- Models: Explore's changes in `backend/app/models/{reference,user,news,enums}.py` (`explore_fund_metrics`, `fund_score_v2`, `scheme_holdings_history`, `sector_map`, `scheme_facts`, valuation tables, `fund_news_items`, `user_watchlist`, scheme search columns).
- Migrations: `backend/alembic/versions/0072_x0_partitions.py` to `0082_x4_fund_news_items.py` (11 files). Ledger: `Docs/orchestration/mf-migration-ledger.md` in the same worktree (rows 0072 to 0082).
- Request and response schemas: `backend/app/services/explore/schemas.py` and the Pydantic models defined in the route modules and service modules they return.
- Settings and flags: `backend/app/services/explore/settings.py`, and every read of `explore.score_visible`, `explore.rank_visible.*` in `backend/app/services/explore/` and `backend/app/services/fund_page/`.
- Context you may read (do not review): `backend/tests/api/test_explore*.py`, `backend/tests/models/**`, `backend/tests/test_migrations.py`, `backend/tests/functional_postgres/*explore*`, `*x2*`, `*x4*`, the plans `Docs/superpowers/plans/2026-12-07-explore-*.md`, `Docs/PRDs/Database-Schema-Unifolio.md` (if present) or `Docs/Database-Schema-Unifolio.md`.

**What to check:**
1. **Authentication on every route.** Each Explore route needs login (owner decision: every Explore page is behind login, including `GET /explore/score/methodology`). It must depend on `get_current_user` or a dependency built on it (`get_active_user`, `get_data_user`). A route with no user dependency, or with one only on some methods, is a finding. Check that unauthenticated calls give 401, never 404 or 200.
2. **No cross-user or cross-member leak.** Watchlist (GET, PUT, DELETE), fit and fit consent, home portfolio, held badges and "held by another member" states, overview or fund-page payloads that include holdings: the user id always comes from the session, never from the path, query or body; a `scope` or member id parameter is validated against the user's own household (`household_members` belonging to that user) and an unknown value is rejected, not silently widened to "family" or another user's data. Look for IDOR on any `scheme_id`/member id combination, and for caches keyed without the user id.
3. **Score and rank visibility enforced server-side.** When `explore.score_visible` is off, no score, band, score history or methodology content leaves the server; when `explore.rank_visible.<page>` is off for the page in question, no rank, percentile-rank integer or "rank of N" leaves the server (risk percentiles against the category are allowed by design). Check every route that returns rows (home Top 5, category, fund house, screener, compare, similar, stock funds, watchlist, fund page) and the sort options (sorting by a hidden score or rank leaks the order).
4. **Input validation.** Path and query parameters typed (`UUID`, bounded `int`, `Literal`/enum), lists capped, strings length-capped, sort keys whitelisted, unknown body fields rejected (`extra="forbid"`), Decimal inputs bounded (calculator amounts, years, screener bounds), no SQL built from strings, trigram/LIKE patterns escaped (`%`, `_`).
5. **Migrations.** Each file: correct `revision`/`down_revision` chain 0071 -> 0082; additive only; `downgrade()` exists and reverses exactly what `upgrade()` did, in a safe order, and states any data it loses; Postgres-only statements (partitions, trigram index, `ALTER TYPE ... ADD VALUE`) are guarded so SQLite dev still upgrades; indexes and constraints match the ORM models (this project's tests build schema with `create_all`, so a model/migration mismatch passes tests and fails in production); CHECK constraints and unique keys match what the jobs upsert on; partition migration 0072 cannot fail or lock badly when rows already exist; foreign keys to user tables cascade on user deletion; reference-data tables never reference user tables.
6. **Reference vs user data separation.** User-owned rows (`user_watchlist`, fit consent) live in user tables and are covered by account deletion and the Admin user-data export/delete paths (`backend/app/services/admin/user_data.py`, `account_deletion`); reference tables carry no user id.
7. **Response contracts.** Money, units, NAV and percentages serialise as decimal strings, not floats; `response_model` set so internal fields (debug, raw flags, other users' data) are stripped; error responses do not echo internal exceptions or SQL.
8. **Admin and content hooks.** Settings, jobs and content registered through the Admin hooks only; nothing lets a non-admin change an Explore setting.

**Do NOT report (already decided or already listed):**
- *In flight in FIX-BE (not merged; do not re-report, but DO report a different bug on the same lines):* B14 watchlist PUT has no size cap (fix: 100, then 422) and GET runs about six queries per row; B16 watchlist DELETE returns 404 on a repeat (fix: 204); B17 `user_watchlist` has no `scheme_id` index (new migration 0083 at merge); a failed J2 night writes no row (uses existing `job_runs`, row name `explore-metrics-failed`, no migration); B8 to B11 score-card rank and snapshot filters (`score_card.py`); B15 screener risk filter not Equity-only; B2 to B7 and B12, B13 (service-level, reviewed by R1).
- *Checked and dropped as not bugs:* B1 risk percentiles shown while ranks are hidden (percentiles against the category are by design; only the integer rank is gated); B18 screener `page`/`size` bounds (`lists._validate`, called first, rejects out-of-range values with 422).
- *Carry-overs already on the staging list:* Postgres-only tests to run on the VM (`test_explore_watchlist_pg.py`, `test_metrics_job_pg.py`, `test_x4_valuation_tables_pg.py`, `test_x2_list_gaps_pg.py`, the six Postgres-only failures already open); 0072 lock time; screener widest page under 50 ms or add an index; stock lookup EXPLAIN on a heavy ISIN; null `family_key` count; `job_runs` has no status column (decided: a separate row name, no schema change); consent text published by the owner; ScoreCard `final_score` vs `score` naming.
- *Owner decisions (correct as built):* scores and ranks hidden by default (flags above, all default `False`); every Explore route behind login; methodology route behind login and shown only while `explore.score_visible` is on; the fit consent purpose `explore_portfolio_fit` added by 0077 with a no-op downgrade (Postgres cannot drop enum values); 0080's downgrade deletes the five watchlist notification kinds' deliveries, notifications and preferences, then drops `user_watchlist` (documented data loss); fit `scope` defaults to `"family"`; look-through truncation at 100 rows; one combined staging deploy at the end (nothing deployed per wave); migration numbers are assigned by Claude at merge.
- Style, naming, docstrings, test-coverage wishes, anything outside the scope list.

**Rules:**
- READ-ONLY. Never edit, create or delete any file. Never change git state: no `checkout`, `switch`, `restore`, `reset`, `stash`, `commit`, `merge`, `rebase`, `fetch`, `pull`, `push`, `add`, `clean`, `branch`, `tag`, `worktree`. Allowed git: `git.exe -C C:/Users/Dell/lanes/unifolio-explore-x4` with `log`, `show`, `diff`, `grep`, `ls-files`, `blame`, `rev-parse` only.
- NO test, build or program runs: no `pytest`, `python`, `alembic`, `uvicorn`, `npm`, `npx`, `node`, `vitest`, `tsc`, `eslint`, no scripts, no database connections, no HTTP calls. Reading test files is fine.
- Never open real CAS statements or anything under `Desktop/Unifolio/`.
- Verify before you report: read the route, its dependency and the service it calls. A finding is "verified by reading" only if you traced the request to the wrong response through the actual lines; otherwise mark it "suspected" and say what would confirm it.
- At most 25 findings. Prefer fewer, real ones.

**Report format (your final message, nothing else):**
```
R2 backend API, models, migrations, security | batch/x4 @ <hash> | verdict: CLEAR or FIX BEFORE STAGING (<n> High, <n> Medium, <n> Low)

R2-01 [High] path/to/file.py:123-130 | one-line title
  Scenario: concrete request or state -> what happens -> what the caller sees (expected vs actual).
  Fix: the exact change (dependency, validator, constraint, downgrade step, filter).
  Evidence: verified by reading (lines traced: api/x.py:12 -> services/explore/y.py:40) | suspected (what would confirm it).
R2-02 ...

Route table: one line per Explore route: METHOD path | auth dependency | user/member scoping (n/a, session, validated scope) | flag-gated fields | OK or finding id.
Migration table: one line per migration 0072 to 0082: upgrade summary | downgrade reverses it (yes/no) | SQLite-safe (yes/no) | matches ORM (yes/no) | OK or finding id.
Outside scope, noticed: one line each, max 5 (not counted as findings).
```
Severity: **High** = unauthenticated access to user data; a cross-user or cross-member leak; a hidden score or rank sent to the browser; a migration that cannot upgrade on Postgres or loses data without saying so; an injection. **Medium** = weak validation with a reachable bad effect (500, huge query, wrong scope); a downgrade that does not reverse its upgrade; a model/migration mismatch; a missing cascade on user deletion. **Low** = missing bound with no current harm; error detail leakage with no sensitive data; contract inconsistency. Order findings High to Low.

END OF BRIEF R2

---

BRIEF R3: Explore front-end data and state (Opus, read-only)

You are a senior reviewer doing a READ-ONLY review of the data layer and state handling of the React (Vite, TypeScript) front end of Unifolio's "Explore" feature (an Indian mutual-fund research section: home, search, category and fund-house lists, screener, compare, stock-to-funds lookup, watchlist, fund research page with tabs, calculator, portfolio fit, score card). You find real bugs; you do not fix them. Your final message is your report.

**Where the code is.** Repository worktree `/mnt/c/Users/Dell/lanes/unifolio-explore-x4` (Windows path `C:\Users\Dell\lanes\unifolio-explore-x4`), branch `batch/x4`. Read files from that working tree. Explore was built on top of the tag `debt-rc`, so `git.exe -C C:/Users/Dell/lanes/unifolio-explore-x4 diff debt-rc...batch/x4 -- <path>` shows what Explore added. First run `git.exe -C C:/Users/Dell/lanes/unifolio-explore-x4 rev-parse --short batch/x4` and put the hash in your report's first line (it was `0ac1a298` when this brief was written).

**Scope (review these):**
- `frontend/src/features/explore/api.ts`, `types.ts`, all hooks and state modules: `useExploreSection.ts`, `useWatchlist.ts`, `useCompareTray.ts`, `useHomePortfolio.ts`, `useDebouncedValue.ts`, `screenerFilters.ts`, `compareIds.ts`, `whatIfLink.ts`, `fundTabs.ts`, `exploreFormat.ts`, `categoryFormat.ts`, `calc/calcFormat.ts`, `calc/replay.ts`.
- The pages' data and state logic (fetching, effects, URL state, derived values; not their visual markup): `ExplorePage.tsx`, `CategoryPage.tsx`, `AmcPage.tsx`, `ScreenerPage.tsx`, `FundComparePage.tsx`, `StockFundsPage.tsx`, `WatchlistPage.tsx`, `ExploreFundPage.tsx`, and the components that fetch or hold state themselves (search `frontend/src/features/explore/components/` for `fetch`, `api.`, `useEffect`, `useState`, `AbortController`, `localStorage`, `sessionStorage`, `useSearchParams`; at least `FundSearchBox.tsx`, `Combobox.tsx`, `CalculatorCard.tsx`, `PortfolioFitCard.tsx`, `ScoreCard.tsx`, `MethodologyPage.tsx`, `ScenarioTable.tsx`, `MonthPicker.tsx`, `WatchStar.tsx`, `CompareTray.tsx`, `CompareAddFund.tsx`, `RankedFundTable.tsx`, `ScreenerFilters.tsx`, `UpdatesList.tsx`, `VariantSwitch.tsx`, `SectorRotation.tsx`, `HoldingsTracker.tsx`).
- Front-end fixtures vs backend contracts: `frontend/src/features/explore/fixtures/*` against the backend Pydantic schemas (`backend/app/services/explore/schemas.py` and the models in each `backend/app/services/explore/*.py`) and goldens (`backend/tests/golden/explore/*.json`). Fixtures are meant to be copies of goldens, never invented.
- Shell wiring: `frontend/src/shell/routes/explore*.route.tsx`, `frontend/src/shell/nav/paths.ts` (Explore paths), Explore's changes in `frontend/src/features/individual-fund/{FundPageFrame,OverviewPage,types,fundCopy}.ts(x)` and `overview/{InvestmentDetails,StatBand,ReturnsModeToggle}.tsx`, `frontend/src/lib/format.ts` (Explore's changes).
- Context you may read (do not review): the `*.test.ts(x)` files next to each module, the plans `Docs/superpowers/plans/2026-12-07-explore-x{1,2,3,4}-*.md`, `Docs/orchestration/2026-12-08-explore-fix-frontend-handoff.md`.

**What to check:**
1. **Stale responses and races.** A slow earlier response must never overwrite a later one (search typing, screener filter changes, page changes, tab switches, member scope switches, compare add/remove, month picker). Each fetch needs an `AbortController` or a request token checked before `setState`; effects clean up on unmount and on dependency change; no `setState` after unmount.
2. **Loading, error, empty, unavailable states.** Every fetch has all of them; an error is not shown as empty; a payload with a `reason`/`unavailable` field is rendered as unavailable, not as zeros; a missing optional field does not crash (`undefined.map`, `.toFixed` on undefined); retries do not loop.
3. **Decimal strings.** Money, NAV, units and percentages arrive as decimal strings and must stay exact: no `parseFloat`/`Number()`/unary `+` followed by arithmetic, sums or comparisons that change a shown value (display-only `Number()` for chart geometry is acceptable if the label uses the original string); sorting compares numerically, not lexically; negative values and `"0"` handled; rounding is half-up like the backend.
4. **Types vs payloads.** `types.ts` matches the backend response field for field (names, nullability, enums, string vs number); a backend field that can be `null` is typed nullable and handled; validation/parsing (if any) rejects or tolerates as intended; fixtures match goldens.
5. **URL state.** Screener filters, page, sort, compare ids, search query, active tab and month live in the URL where the plans say so; parsing rejects junk and out-of-bounds values (bounds equal the API's: page 1 to 10000, size 25 to 50, compare up to 3 ids); back/forward restores state; links built with `paths.ts` and encode parameters; a bad id gives the not-found state, not a crash.
6. **Caching across users.** Nothing user-specific (watchlist, held set, fit, home portfolio, compare tray, member scope) survives logout or a user switch: module-level caches, `localStorage`/`sessionStorage` keys without the user id, React context not reset on logout (see how `frontend/src/shell/scope/ScopeProvider.tsx` resets on user change). A second user on the same browser must never see the first user's data, even for one render.
7. **Flags.** The score and rank columns render nothing while the server sends no score/rank (and the client never defaults a missing rank to a number); tab `ready` flags in `fundTabs.ts` match what is built; the methodology route shows nothing unless the score switch is on.
8. **Optimistic updates.** Watchlist star and compare tray: an optimistic change is rolled back on failure, double clicks do not double-send, and the shown state matches the server after a failure.

**Do NOT report (already decided or already listed):**
- *Fixed by FIX-FE (merged at `0a31dbbf`; report only a regression or a wrong fix, not the original finding):* F3/F4 compact rupees round twice and lose Indian grouping (`lib/format.ts`); F10 fund-size value without Indian grouping; F5 screener old response survives filter changes; F6 screener URL numbers outside API bounds; F7 out-of-range screener page; F8 sector rotation values inaccessible; F9 falling score shows a positive change; F1/F2 term tooltip sentences; cost complement in decimal strings; shared dash in `AumChart`.
- *Wired by integration (report only if broken):* F12 Explore routes now load the real pages; F13 calculator and Fit card mounted in the Overview slots; F11 list variant rows (`VariantRows`) mounted in ranked lists; compare tray, watch star, variant switch, In simple words, RowLimitedData mounted; tabs released.
- *In flight (not on `batch/x4` yet):* H4-17 four "Fund at a glance" tiles (Category rank, Riskometer, Min SIP, benchmark "beats it by") and the NAV-price note; H4-18 Performance tab "Growth of Rs 10,000" chart and Returns table; FIX-BE backend fixes (watchlist PUT cap 100 returns 422, DELETE becomes idempotent 204: do not report the front end for not handling these yet).
- *Carry-overs already on the staging list:* stock page out-of-range `?page` shows the empty state with no pager; watchlist busy row uses `disabled` (a test requires it) and a per-star error repeats; `TopFiveList` "N years" literals need a copy key and its `busy` prop is not in its contract; `CompareTray` uses `Link` not `AppLink`; ScoreCard `final_score` vs reader `score` naming must be settled before `explore.score_visible` is turned on.
- *Owner decisions (correct as built):* scores and ranks hidden by default (`explore.score_visible`, `explore.rank_visible.<page>`); the score card shows nothing while loading or on failure; the methodology page draws nothing while loading and is shown only while the score switch is on; compare tray limit 3; screener switches "Hide funds I hold" and "Require complete data" hidden (no backend parameter); X2-15 in-list search deferred (tests assert it is absent); Top 5 shows list positions 1 to 5, not the stored rank; home v3 rules (with a portfolio: S26, no counters; without: X1-16 banner, counters, statement prompt, then S26); fit look-through truncation caveat; the "as of {date}" phrases in `exploreCopy.ts` are allowlisted in the data-date scan; stock page 8 columns, no sorting; Performance tab first card is scenarios.
- Style, naming, test-coverage wishes, visual design and copy wording (R4 covers those), anything outside the scope list.

**Rules:**
- READ-ONLY. Never edit, create or delete any file. Never change git state: no `checkout`, `switch`, `restore`, `reset`, `stash`, `commit`, `merge`, `rebase`, `fetch`, `pull`, `push`, `add`, `clean`, `branch`, `tag`, `worktree`. Allowed git: `git.exe -C C:/Users/Dell/lanes/unifolio-explore-x4` with `log`, `show`, `diff`, `grep`, `ls-files`, `blame`, `rev-parse` only.
- NO test, build or program runs: no `npm`, `npx`, `node`, `vitest`, `tsc`, `eslint`, `vite`, `pytest`, `python`, no scripts, no browser, no HTTP calls. Reading test files is fine.
- Verify before you report: trace the state flow through the actual lines (event -> fetch -> setState -> render). "Verified by reading" only if you traced it; otherwise "suspected" with what would confirm it.
- At most 25 findings. Prefer fewer, real ones.

**Report format (your final message, nothing else):**
```
R3 front-end data and state | batch/x4 @ <hash> | verdict: CLEAR or FIX BEFORE STAGING (<n> High, <n> Medium, <n> Low)

R3-01 [High] frontend/src/features/explore/File.tsx:123-130 | one-line title
  Scenario: concrete user action or timing -> what happens -> what the user sees (expected vs actual).
  Fix: the exact change (abort controller here, token check there, key includes user id, field nullable).
  Evidence: verified by reading (lines traced: Page.tsx:40 -> api.ts:88 -> Page.tsx:61) | suspected (what would confirm it).
R3-02 ...

Contract table: one line per `api.ts` function: endpoint | response type | matches backend schema and golden (yes / no: which field) | abort or race-safe (yes/no).
Checked and clean: one line per scope item you checked and found no issue in.
Outside scope, noticed: one line each, max 5 (not counted as findings).
```
Severity: **High** = one user's data shown to another; a wrong number shown (float drift, wrong field, stale response after a filter change on a primary page); a page that crashes in normal use; a hidden score or rank rendered. **Medium** = a race or stale state in a reachable flow; a missing error or unavailable state; URL state that breaks back/forward or accepts junk with a bad effect; a type that disagrees with the payload. **Low** = rare edge, cosmetic state glitch, dead code path. Order findings High to Low.

END OF BRIEF R3

---

BRIEF R4: Explore front-end UI, accessibility, mockup fidelity and copy (Opus, read-only)

You are a senior reviewer doing a READ-ONLY review of the user interface of Unifolio's "Explore" feature (an Indian mutual-fund research section in a React, Vite and TypeScript app) for accessibility, fidelity to the approved mockups, design-token use and copy discipline. You find real defects; you do not fix them. Your final message is your report.

**Where the code is.** Repository worktree `/mnt/c/Users/Dell/lanes/unifolio-explore-x4` (Windows path `C:\Users\Dell\lanes\unifolio-explore-x4`), branch `batch/x4`. Read files from that working tree. `git.exe -C C:/Users/Dell/lanes/unifolio-explore-x4 diff debt-rc...batch/x4 -- <path>` shows what Explore added. First run `git.exe -C C:/Users/Dell/lanes/unifolio-explore-x4 rev-parse --short batch/x4` and put the hash in your report's first line (it was `0ac1a298` when this brief was written).

**Mockups (the source of truth for layout, words and states).** `/mnt/c/Users/Dell/Desktop/MVP v1/wt/docs/Docs/orchestration/explore-mockups/S<n>/` (also present in the lane at `Docs/orchestration/explore-mockups/`, though the `.png` and `.tree.json` files are git-ignored and may exist only in the `wt/docs` copy). Each state is `<NN>-<slug>.html` (drawing plus numbered notes; inline pixel values are the measured values), `.png` (open it with your file-reading tool to see it) and `.tree.json` (element list). `manifest.json` lists all 42 states with caption. Sets: S1 home, S1b home with no portfolio, S2 search results, S3 category list, S4 fund overview (and family-held), S4b fund page no portfolio, S5 screener, S6 compare, S7 SIP calculator, S8 empty filter / stale prices / no portfolio, S9 search typing, S10 variant switch and expanded list row, S11 fund research overview, S12 portfolio tab holdings, S13 allocation and sectors, S14 performance tab, S15 risk tab, S16 AUM and flows, S17 expenses, S18 fund manager, S19 news / fund updates, S20 scheme details, S21 home with category groups, S22 search with managers and stocks, S23 watchlist, compare tray, month picker, report card, S24 SIP and lumpsum calculator, S25 overview layered, S26 home v3, S27 watchlist with alerts. Do not run the tools in that folder (`packet_ref.py`, `render.py`); read the files.

**Scope (review these):**
- `frontend/src/features/explore/components/*.tsx` and `*.css` (about 95 components, excluding `*.test.tsx` and `*.props.ts` except to learn contracts).
- The pages' markup: `frontend/src/features/explore/{ExplorePage,CategoryPage,AmcPage,ScreenerPage,FundComparePage,StockFundsPage,WatchlistPage,ExploreFundPage}.tsx`, `components/MethodologyPage.tsx`, `fundTabs.ts` (tab names, order, keyboard model).
- Copy: `frontend/src/features/explore/exploreCopy.ts` and `exploreTerms.ts` (every visible string must come from a key there), `frontend/src/features/individual-fund/fundCopy.ts` (Explore additions).
- Tokens: `frontend/src/styles/tokens.css`, `palette-tokens.css`, `frontend/src/shell/theme/shell-tokens.css`, `frontend/tailwind.config.js` (to know which tokens exist); Explore's changes in `frontend/src/features/individual-fund/{FundPageFrame,OverviewPage}.tsx` and `overview/*`.
- Routes and titles: `frontend/src/shell/routes/explore*.route.tsx`.
- Context (do not review): the copy test `exploreCopy.test.ts`, component tests (they pin approved strings and test ids `ex-<screen>-<element>`), the Antigravity packets `Docs/orchestration/2026-12-0{7,8}-explore-x*-packet.md` (each lists what was "left out on purpose"), `Docs/superpowers/plans/2026-12-07-explore-antigravity-packet-standard.md`.

**What to check:**
1. **Copy discipline.** Every user-visible string (text nodes, `aria-label`, `title`, `alt`, placeholder, chart names and captions, table captions and headers, button names, empty and error messages, units like "%", "Cr", "years") comes from a key in `exploreCopy.ts`/`exploreTerms.ts`/`fundCopy.ts`; no hard-coded literals in JSX; no string built by concatenation that breaks for singular/plural or zero; no invented string that the mockup does not show and no approval records (flag those as "new string, not in mockup"). List the file:line of each literal.
2. **Tokens only.** No hex, `rgb(`, `hsl(`, `color-mix(` literals, raw pixel font sizes or ad hoc colours in TSX, CSS or Tailwind arbitrary values (`text-[#...]`, `bg-[...]`) unless the value maps to no token and the packet says so; every token used exists in the token files; dark theme works through tokens (a colour that is fixed in light and unreadable in dark is a finding).
3. **Charts.** Every chart (`AumChart`, `FlowsChart`, `NavRangeChart`, `ExpenseHistory`, `LongRunEffect`, `CalcResultChart`, `SectorRotation`, `RollingStatsCard`, `ScoreCard` bars, `AllocationCard`, any SVG) has an accessible name (`role="img"` plus `aria-label`, or `<figure>` plus `<figcaption>`), a visible caption where the mockup draws one, and a text alternative with the same numbers (a visually hidden table or list). Colour is never the only carrier of meaning (gains vs losses, up vs down); hover-only tooltips have a keyboard and screen-reader equivalent.
4. **Keyboard and focus.** Tabs follow the ARIA tabs pattern (`role="tablist"`, `aria-selected`, arrow keys, `aria-controls`); the search combobox follows the ARIA combobox pattern (`aria-expanded`, `aria-activedescendant`, Escape closes, Enter goes to the results page); dialogs and popovers (`TermTip`, compare tray, month picker, fit consent) trap and return focus and close on Escape; every interactive element is a `button` or `a` (no clickable `div`), has a visible focus style from tokens, and a name; disabled vs busy states announce correctly (`aria-busy`, `aria-disabled`); sortable tables expose `aria-sort`.
5. **Semantics.** One `h1` per page and a sensible heading order; tables have `<caption>` or `aria-label` and `<th scope>`; lists are lists; live regions announce async results (search results count, watchlist saved/failed) without spamming; icons have `aria-hidden` when decorative; logos use `SchemeLogo` with an alt.
6. **Mockup fidelity spot checks.** For at least these states compare the built component with the mockup's drawing and notes (layout order, labels, number formats, which elements exist, state variants): S1/S26 home, S3 category list, S5 screener, S6 compare, S11 and S25 fund overview, S12 holdings, S14 performance (excluding the in-flight Growth chart and Returns table), S15 risk, S16 AUM, S17 expenses, S18 manager, S19 updates, S20 scheme details, S23 report card, S24 calculator, S27 watchlist. A difference is a finding only if the mockup shows it and the packet's "left out on purpose" list and the owner decisions below do not explain it.
7. **States.** Each component renders loading, empty, error, unavailable, stale, Limited data, under 3 years, held, not held, held by another member, score off and rank hidden as the packet's states matrix says, with the right copy key.

**Do NOT report (already decided or already listed):**
- *Fixed by FIX-FE (merged; report only a regression or a wrong fix):* F8 sector rotation values for screen readers; F9 score change sign; the "other" option note in `VariantSwitch`; Overview in the mockup's section order; no cost strip (S17 draws none); grey pills in the drawn style; stock names in holdings link to the stock page; `ExpenseHistory` visually hidden month table (caption "Total expense ratio by month", columns "Month", "Expense ratio (%)", empty cell "Not available"); corrected R-squared and Volatility tooltips; shared dash in `AumChart`; Indian digit grouping.
- *In flight (not on `batch/x4` yet):* H4-17 four "Fund at a glance" tiles (Category rank behind the rank switch, Riskometer, Min SIP, benchmark "beats it by") and the S25 NAV-price note; H4-18 S14 "Growth of Rs 10,000" chart and Returns table.
- *Carry-overs already on the staging list:* `TopFiveList` "N years" literals need a copy key and its `busy` prop is not in its contract; `CompareTray` uses `Link` not `AppLink`; watchlist busy row uses `disabled` (a test requires it) and a per-star error repeats; stock page out-of-range `?page` shows the empty state with no pager.
- *Owner decisions (correct as built):* the mockup wins over older docs; screens with no mockup (fund-house page, search results page, similar funds, stock lookup, scenarios, category explainer, watchlist alert settings, X4-26 score card composed from S25) are owner-approved compositions; approved strings: everything in `exploreCopy.ts` marked owner-approved or approved 8 Dec, including "Explore at a glance" (`exploreHomeCopy.countersLabel`), "We could not save your choice. Please try again." (`fitCard.consentFailed`), "Type at least 2 letters to search.", "About {label}" term-tip names, "Not scored yet.", "Compare selected ({count} of 3)", "Key numbers against similar funds", "Big move", "Change in NAV", the six update headlines, the H4-RT and H4-17/H4-18 strings, the "as of {date}" phrases (allowlisted in the data-date scan); S27 footnote promising Note and alerts dropped; S8 empty filter shows a short message plus reset button; Learn links dropped on home; S18 has no photo, LinkedIn or bio; S20 shows no tax rates; S14 category median tile shows a dash and "Not available yet."; biggest outflow tile shows the month only; the score card shows one decimal (`77.7`) and does not reuse `ScoreChip`; the score card and methodology page draw nothing while loading or on failure; the score change line shows its sign; stock page has 8 columns and no sorting, no Rank/Score/Risk; compare tray limit 3; screener switches "Hide funds I hold" and "Require complete data" hidden; X2-15 in-list search absent; holding names: the "Ltd" decision is being fixed in the backend (FIX-BE), not the front end; scores and ranks hidden by default.
- Mockups are light theme at 1440 px only; there is no phone drawing, so phone layout is not part of this review: do not report phone or narrow-viewport layout.
- Data fetching, races and contracts (R3 covers those), backend issues, style preferences, anything outside the scope list.

**Rules:**
- READ-ONLY. Never edit, create or delete any file. Never change git state: no `checkout`, `switch`, `restore`, `reset`, `stash`, `commit`, `merge`, `rebase`, `fetch`, `pull`, `push`, `add`, `clean`, `branch`, `tag`, `worktree`. Allowed git: `git.exe -C C:/Users/Dell/lanes/unifolio-explore-x4` with `log`, `show`, `diff`, `grep`, `ls-files`, `blame`, `rev-parse` only.
- NO test, build or program runs: no `npm`, `npx`, `node`, `vitest`, `tsc`, `eslint`, `vite`, `python`, no scripts (including the mockup tools), no browser. Reading files and viewing the mockup `.png` images is fine.
- Verify before you report: for a fidelity finding quote the mockup element (file and the text or note) and the component line; for an accessibility finding name the element and the missing attribute or behaviour. "Verified by reading" only if you checked both sides; otherwise "suspected".
- At most 25 findings. Group repeated instances of one defect (for example ten hard-coded literals) into one finding with all file:line locations.

**Report format (your final message, nothing else):**
```
R4 front-end UI, a11y, fidelity, copy | batch/x4 @ <hash> | verdict: CLEAR or FIX BEFORE STAGING (<n> High, <n> Medium, <n> Low)

R4-01 [High] frontend/src/features/explore/components/File.tsx:123-130 | one-line title
  Scenario: who is affected and how (screen-reader user hears X; keyboard user cannot reach Y; mockup S15 shows Z, build shows W).
  Fix: the exact change (attribute, element, copy key to add or use, token to use).
  Evidence: verified by reading (component lines + mockup file/note) | suspected (what would confirm it).
R4-02 ...

Fidelity table: one line per spot-checked mockup state: S<n>/<file> | component(s) | matches (yes / no: finding id).
Copy scan: count of hard-coded user-visible literals found and the finding id that lists them (0 if none).
Outside scope, noticed: one line each, max 5 (not counted as findings).
```
Severity: **High** = an element unusable by keyboard or screen reader on a primary flow (search, fund page tabs, watchlist, compare); a chart or number with no text alternative; a wrong or missing number/label compared with the mockup on a primary screen; text unreadable in one theme. **Medium** = missing focus return, missing live announcement, missing caption, hard-coded strings, raw colour literals, a mockup state variant missing. **Low** = small spacing or order difference, decorative icon not hidden, minor semantic issue. Order findings High to Low.

END OF BRIEF R4

---

## Claude's triage procedure (after the four reports arrive)

1. **Collect.** Put all findings in one list keyed `R<n>-<nn>`; merge duplicates across briefs (keep the clearer one, note the other id).
2. **Verify each finding by reading the code yourself** (or one background Sonnet verifier for the long tail; never trust a "suspected" finding unread). Read the cited lines on `batch/x4` at the reported hash; if `batch/x4` has moved, re-locate the lines first.
3. **Classify** each as exactly one of:
   - **CONFIRMED**: the failure scenario happens as described. Keep the reviewer's severity unless the reading shows otherwise (say why).
   - **NOT A BUG**: the code is right, the scenario is unreachable, or it is already covered by FIX-BE, FIX-FE, H4-16, H4-17, H4-18 or the carry-over list. One line why.
   - **OWNER DECISION**: the fix changes approved copy, a mockup-approved layout, a recorded decision, a public payload shape, a table, or product behaviour. Put these to the owner in ONE short list with a recommendation each; nothing is changed until she answers.
4. **Batch confirmed fixes.**
   - Backend (R1, R2): one Codex handoff `Docs/orchestration/2026-12-0x-explore-fix-final-backend-handoff.md`, lane cut from `batch/x4` after FIX-BE has merged (so the fixes do not collide with FIX-BE's lines); any migration is written unnumbered and Claude numbers it after 0083.
   - Front end (R3, R4): one Codex handoff for logic, state and a11y fixes (`...-fix-final-frontend-handoff.md`); pure markup or token fixes inside one Antigravity-built card may go to a Sonnet fixer subagent instead when they touch at most a few lines.
   - Each item in the handoff: finding id, file:line, the verified failure, the exact fix, the red test name and file, and which goldens or existing tests may change (none unless named).
5. **Red test first.** Every confirmed fix gets a failing test that reproduces the scenario, run red by Claude before the fix lands (Codex cannot run TestClient, async, Postgres or node tests: Claude runs them), then green.
6. **Re-run the gates** on the fix lanes and again on `batch/x4` after merging: backend one pytest file at a time from `backend/` with `-p no:cacheprovider` (affected tests only); front end `wave-fe-check.sh ex-x4 test|types|lint <paths>` on the affected files; then the full integration gates X1 to X4 once, the fidelity gate, the merge chain and the `explore-rc` tag.
7. **Re-check High findings.** For each CONFIRMED High, one short Opus re-check of only the changed lines (the reviewer that found it, via SendMessage if it is still addressable, otherwise a fresh Opus subagent with the finding and the diff).
8. **Record.** Append the outcome (counts per class, fixes merged, owner items raised) to `Docs/orchestration/delegation-log.md` and `decisions.md`; add any NOT A BUG that needs a staging check to the staging carry-over list. Then, and only when the owner asks, write the staging guide (decision 16).
