# ADR-024: Explore, a market-wide fund browser built on a nightly precomputed metrics table, behind per-page flags

**Status:** Accepted; built to tag `explore-rc` (Alembic 0083), then extended by the Gold/Real Estate and QA-fix releases. **Staging deploy of Explore is not recorded in this repository** (the owner chose a single combined stage after the whole plan, 7 Dec 2026; the guide is written only on the owner's word). Scores and ranks are built but switched off.
**Date decided:** 7 Dec 2026 (OD-1 to OD-7), 8 Dec 2026 (owner accepted all recommendations, section order, copy), 8 Dec (final Opus review triage).
**Deciders:** Owner, Claude.
**Last verified against code:** 2026-12-18 (`36a7d8f1`, Alembic 0099).

## Context
The product covered only funds a household holds. The owner wanted every live fund explorable (search, categories, fund houses, screener, compare up to 3, nine-tab fund page, SIP and lumpsum calculator, watchlist) and a "fit with my portfolio" view, without changing existing screens.

## Decision
1. **One package and one router:** `backend/app/services/explore/` and `backend/app/api/explore*.py`. Every endpoint is a GET behind `get_data_user`, except the watchlist (GET, PUT, DELETE). A section that cannot compute returns HTTP 200 `{"status": "unavailable", "reason": <code>}`. Money and percentages are Decimal strings.
2. **A narrow reference table `explore_fund_metrics`** (migration 0078), rewritten nightly by the `explore-metrics` job (06:45 IST), so list pages are a read. Lists carry `as_of`, `computed_at` and per-row `data_flags`; older than 36 hours is flagged stale. Search uses trigram and prefix indexes on Postgres only, behind a dialect guard (`pg_trgm`).
3. **The held-fund page is reused** for not-held funds (`services/fund_page/`, `features/individual-fund/`).
4. **Visibility switches:** fund-page tabs appear when their data is ready, one flag per tab (OD-1); `explore.score_visible` and `explore.rank_visible.{fund_page,category,screener}` stay off until the owner signs off; Explore never shows the old V1 score (ADR-018). The report card and "what changed" were hidden until X4; the watchlist ships without "what changed" lines and without the manager-change alert (8 Dec).
5. **Peers and risk-free:** one peer helper (under 6 funds no score or rank; 6 to 9 "small peer group"; categories never merged); one risk-free series (the debt plan's T-bill series), never a typed 6.5%; computed P/E only for anything score-related.
6. **Seven category groups** mapping SEBI categories (Retirement and Children's in Hybrid; debt index funds and ETFs in Index & ETFs; foreign-index ETFs in International) approved 7 Dec.
7. **Portfolio fit** needs a separate consent purpose `explore_portfolio_fit` (migration 0077, ADR-013). It reads the stored household look-through section (first 100 equity rows, `truncated` flag) and never recomputes it; a truncated portfolio shows overlap as a floor with caveat `portfolio_list_truncated`.
8. **Wording rules:** plain words, no "pp", no emojis, no "best", "recommended", "invest now"; copy in `frontend/src/features/explore/exploreCopy.ts` with exact-string tests. Desktop only (1024 px and wider).
9. **Release shape (OD-7):** one combined staging deploy after the whole build, not early slices; a tripwire of about 24 Dec 2026 existed so the 2027 partitions (ADR-016) would be live before 2 Jan 2027 06:00 IST.
10. **Related reference tables:** `scheme_facts` (extracted weekly, `scheme-facts-extract`), `user_watchlist` (0080), holdings history (0073), sector map (0074), valuation tables (0081), fund news items (0082).

## Consequences
List pages depend on a nightly job; a failed run writes its own row (8 Dec). A one-off gap repair for stale NAVs in 128 of 655 in-scope rows was required before Scorer V2's first run (decisions.md, 3 Dec). Stock rows link to the stock page; fund-house rows stay inert until the backend sends a key; `/explore/search` is a placeholder page.

## Not built / named differences (8 Dec triage)
The glance differences against mockup S25, the calculator's copy-link, save-to-journal and Try-in-What-If actions, in-list search (X2-15), `AUM` and screener `size_min` unit fix recorded (lakh versus crore).

## Evidence
`Docs/superpowers/plans/2026-12-07-explore-master-plan.md` and X0 to X4 plans; `decisions.md` 3 Dec, 7 Dec, 8 Dec (three sections) 2026; `Docs/orchestration/2026-12-07-explore-lane-board.md`; `backend/app/api/explore*.py`; `backend/app/services/explore/`; `backend/app/models/reference.py` (`ExploreFundMetrics`), `user.py` (`UserWatchlist`); migrations 0072 to 0084.
