# PRD-09: Explore (market discovery and fund research)

Status: Current
Last verified against code: 2026-12-18 (36a7d8f1, Alembic 0099)
Owner of this document: product / engineering. Related: `Docs/PRDs/PRD-11-Fund-Scorer-V2.md` (the score itself),
`Docs/PRDs/PRD-10-Debt-Explorer.md` (debt fund pages), `Docs/PRDs/PRD-06-Mutual-Funds-Page-Redesign.md` (the held-fund page that Explore reuses),
`Docs/PRDs/Database-Schema-Unifolio.md`, `Docs/API-Reference.md`, `Docs/Background-Jobs-Reference.md`.

---

## 1. Purpose

Explore lets a signed-in user research the whole Indian mutual fund market, not only the funds they own.
It answers: "What is out there, how has it done, what does it cost, who runs it, and how does it fit what I already hold?"

It is a reference-data module. Nearly every number comes from tables that Unifolio fills for the whole market
(prices, TER, AUM, portfolio disclosures, benchmarks, managers). Only four things read the user's own data:
the "held" badges, the portfolio-fit card, the Explore home portfolio strip, and the watchlist.

Explore shows facts, not advice. It never says "buy", "sell" or "best".
Scores and ranks exist in code but are switched off by default (see 7.4).

## 2. Users

| User | What they do in Explore |
|---|---|
| Any signed-in, onboarded user (with or without a statement) | Search funds, browse categories and fund houses, open a fund page for any fund, compare up to 3 funds, screen funds by filters, keep a watchlist, run the SIP and lumpsum calculator |
| A user with an imported statement | Also sees "held" badges, "held by other members" tags, the portfolio-fit card (after consent) and the Explore home portfolio strip |
| A user with no statement | Sees a prompt to add one where portfolio-based cards would be (`StatementPrompt`) |
| Admin / owner (Admin console, separate app) | Flips the Explore switches (score and rank visibility), publishes the fit-consent text, edits category explainers |

All Explore routes require login and a completed onboarding (the shell renders only for signed-in, onboarded users). Every API route uses the `get_data_user` dependency.
There is no public or logged-out Explore.

## 3. Scope (built)

Everything below is in the code at tag `qa-fixes-rc2` (`36a7d8f1`).

**Pages (frontend routes, `frontend/src/shell/routes/explore*.route.tsx`)**

| Route | Page | Status |
|---|---|---|
| `/explore` | Explore home: search, market counters, group tabs and category cards with top 5 funds, portfolio strip, watchlist strip | Live (main sidebar item "Explore", order 3, scope "family or member") |
| `/explore/categories/:categoryKey` | Category page: explainer, ranked fund table, variants | Live |
| `/explore/amcs/:amcKey` | Fund house page: header and fund table | Live |
| `/explore/funds/:schemeId` (`?tab=`) | Fund page with nine tabs | Live |
| `/explore/screener` | Screener (filters + sortable table) | Live |
| `/explore/compare?ids=a,b,c` | Compare 2 to 3 funds | Live |
| `/explore/stocks/:isin` | "Funds that hold this stock" | Live |
| `/explore/watchlist` | Watchlist | Live |
| `/explore/methodology` | Score methodology text | Live route, but the API returns "unavailable" while the score switch is off |
| `/explore/search` | Search results page | **Placeholder only** (shows a placeholder; the dropdown on every Explore page is the real search) |

**Fund page tabs** (`frontend/src/features/explore/fundTabs.ts`; all nine are ready): Overview, Portfolio, Performance, Risk, AUM and Flows,
Fund Manager, Expenses, News, Scheme Details. The `?tab=` query opens a tab; an unknown value falls back to Overview.

**Backend:** 34 HTTP routes under `/explore` (list in section 8), 25 router files `backend/app/api/explore*.py`, about 60 service modules in
`backend/app/services/explore/`, five scheduled jobs, one weekly extraction job, three manual scripts.

**Data foundations built for Explore** (migrations 0072 to 0084, 0097): yearly partitions for 2027 and 2028, a holdings history table,
a sector map, scheme facts, scheme search columns, fit consent enum values, the nightly metrics table, the Scorer V2 score table,
the user watchlist, three monthly P/E tables, fund news items, and (0097) removal of the old V1 score table.

## 4. Out of scope and deferred

Not built, or built but switched off. Check before promising any of these to anyone.

| Item | State |
|---|---|
| Score and rank shown to users | Built, **off by default** (`explore.score_visible` and per-page `explore.rank_visible.*` are all `false`). The owner switches them on in Admin when the commercial launch review is done. Methodology page only answers while the score switch is on |
| Watchlist "what changed" lines | Field exists in the API but is always an empty list. Removed after the Opus review (a line built from journal events would reveal that another household holds a fund). To be rebuilt from reference data |
| Watchlist alerts (notification when a manager changes) | The "alerts" flag is stored and shown as a toggle, but nothing sends a notification: `emit_watchlist_alerts` is deliberately not registered in `services/events/registry.py` |
| Search groups for fund managers and stocks | Switched off in code (`INCLUDE_MANAGER_AND_STOCK_GROUPS = False` in `services/explore/search.py`): the API returns empty `managers` and `stocks` groups. Fund house rows return but are inert (no link; needs an AMC route key from search) |
| `/explore/search` results page | Placeholder |
| Calculator "Copy link", "Save to Journal", "Try in What-If" buttons | Components exist; the fund page does not pass the handlers, so the buttons never show. The What-If `?buy=` seed is not read by What-If yet |
| Glance card as drawn in mockup S25 (NAV and day change as headline, plain-words inside the card) | Not built; recorded as a named difference (owner decision 8 Dec) |
| Category average line on the growth chart and calculator | Not available (`category_average_reason: "not_available"`) |
| Manager total experience and (often) qualifications | Not in factsheets (`not_in_factsheets`); qualifications only when scheme facts extraction found them |
| Holdings coverage | Only funds with disclosed holdings have Portfolio, sector, fit, similar-funds and stock-fund data. Coverage is partial and depends on the AMC data pipelines (see `DEFERRED_FEATURES.md`) |
| Ask-AI strip, plain-words summaries generated by a model, extras from the stakeholder brief | Not built |
| Fund Scorer V2 computation | Not part of Explore. Explore only reads the latest published row. See PRD-11 |
| Debt-specific fund page content | Debt funds reuse the Explore fund page; the debt peer statistics and classifier are PRD-10 |

## 5. User flows

1. **Discover.** Open Explore. The home shows counters (fund houses, categories, latest price date), a search box,
   seven category groups (Equity, Hybrid, Debt, Index and ETFs, International, Gold and Silver, Fund of Funds) with a top-5 list per category
   (growth option only, ranked by the chosen measure: 3Y return by default, or 1Y, 5Y, risk-adjusted), a portfolio strip and a watchlist strip.
2. **Search.** Type at least 2 letters in the search box (debounced 250 ms). Fund rows appear first, collapsed to one row per fund family, with the user's held variant preferred.
   Choosing a row opens `/explore/funds/:schemeId`. A short misspelling still matches (bounded typo tolerance on short queries).
3. **Category and fund house lists.** From a category card or a fund house, open a paged table (25 or 50 per page, sortable, Direct or Regular toggle).
   A category page shows a plain-language explainer. Rows carry data-flag chips, held badges and plan/option variants.
4. **Fund page.** Open any fund, held or not. Header with star (watchlist), compare toggle and variant switch (move between Direct/Regular and Growth/IDCW siblings).
   Tabs load their own data when opened.
5. **Portfolio fit.** On a fund's Overview, the fit card asks for consent once (text published in Admin). After consent it shows overlap with the user's stock look-through and the shared stocks.
6. **Compare.** Click the compare toggle on up to 3 funds (the tray is stored in the browser session). Open Compare to see side-by-side numbers and pairwise holdings overlap.
7. **Screen.** Set filters (category, fund house, plan, max cost, min size, min 3Y return, risk band, min history) and sort.
8. **Watch.** Star a fund (up to 100 per account). The Watchlist page shows price, 1Y and 3Y return, cost and stale-price flags.
9. **Calculate.** Performance tab: SIP or lumpsum calculator replays the fund's real month-end prices in the browser, in exact decimal arithmetic.
10. **Stock to funds.** From a holding in the Portfolio tab, open a stock page that lists funds holding it, by weight.

## 6. Functional requirements

### 6.1 Home (`GET /explore/home`, `/explore/categories`, `/explore/home/portfolio`, `/explore/watchlist`)
- Counters: distinct fund houses and distinct categories among active, non-institutional schemes; latest price date. Stored data only.
- Categories: grouped into seven groups by an explicit mapping with alias handling for AMFI spelling (`services/explore/category_groups.py`).
  A category that maps nowhere is reported in `unknown_categories`, never shown as a group.
- Top funds per category: growth option only, excludes ELSS rows and index funds, excludes funds younger than the window (1Y, 3Y or 5Y), sorted by the measure. Notes `young_fund` and `index_fund` explain exclusions.
- Home portfolio strip: reads the user's stored Analytics sections for the chosen scope (family or one member). Returns `no_portfolio` or `not_ready` states; it never computes or dispatches a job.

### 6.2 Search (`GET /explore/search`)
- `q` up to 200 chars, `limit` 1 to 50 (default 8). Matches on a normalised search key (token prefix), with Postgres trigram index and a short-query typo tie-break.
- Results are grouped by fund family. Among variants the representative is: held first, then Direct Growth, then Growth, then name.
- Institutional and retail-only variants are excluded. A closed fund appears only if no live sibling exists.
- Returns `funds`, `fund_houses` (max 5), and always empty `managers` and `stocks` (switched off).

### 6.3 Lists (`/explore/categories/{key}/funds`, `/explore/amcs`, `/explore/amcs/{key}/funds`)
- Read the stored table `explore_fund_metrics`. Visible rows must be live (`is_live`), of the chosen plan, and not segregated or side-pocket.
- Parameters: `plan` (direct or regular), `sort` (name, ret_1y, ret_3y, ret_5y, size, cost, risk_adjusted, volatility, rank, score), `dir`, `page` 1 to 10000, `size` 25 to 50, `scope` (family or member id), `group`, `q`.
- Sorting by `rank` or `score` returns 422 unless the matching switch is on.
- Each row carries `held`, `held_by_other_members`, `data_flags`, `risk_band`, `variants`, and (only for a fund with too little price history) `history_status`.
- Response envelope: `as_of`, `computed_at`, `stale` (true when stored metrics are older than 36 hours).

### 6.4 Screener (`GET /explore/funds`)
Same row shape as lists plus `applied_filters` and `hint` (`loosen_filters` or `no_funds` when nothing matches).
Filters and validation: `cost_max` 0 to 10 (percent), `size_min` 0 to 10,000,000 (crore; converted to the stored lakh), `ret3y_min` -100 to 500, `risk` low/moderate/high (volatility bands under 12, 12 to 18, over 18; equity funds only), `history_min` 1 to 30 (years), `category`, `amc`, `plan`.

### 6.5 Compare (`GET /explore/compare?ids=`)
- 1 to 3 distinct scheme ids; a fourth returns 422 `too_many` (`max: 3`). Unknown id gives 404 `scheme_not_found`.
- Per fund: list-row fields plus volatility, max drawdown, beta, history days, holdings month, top-10 weight, current manager and since-date, and the fund's overlap with the user's portfolio (needs fit consent, otherwise "unavailable").
- Pairwise equity holdings overlap with common stock count, or the reason it is unavailable (`no_disclosure`, `no_stock_holdings`).

### 6.6 Fund page data
The fund page header and frame call the existing fund-page route `GET /funds/{scheme_id}/summary` (`backend/app/api/fund_page.py`, `services/fund_page/summary.py`).
For a fund nobody in the household holds it returns a "not held" summary (price, cost, variants; no gain, no XIRR), not a 404.
Tabs then call these Explore routes:

| Tab | Routes | What it shows |
|---|---|---|
| Overview | `overview`, `calc-series`, `score`, `portfolio-fit`, `similar` | Facts (NAV, size, cost, 3Y return, 52-week range), at-a-glance (rank if switched on, riskometer, minimum SIP and lumpsum, benchmark comparison), report card tags, "what changed", numbers with context, fit card, calculator tile, score card, similar funds |
| Portfolio | `months`, `holdings-changes`, `sectors` | Holdings tracker (equity, month picker over up to 36 months) with new, exited, increased, decreased, renamed and demerger lines; allocation and sector rotation (12, 24 or 36 months, top 8 sectors versus category) |
| Performance | `growth`, `returns`, `scenarios`, `rolling-stats`, `calc-series` | Growth of a fixed principal versus the category benchmark (periods 1M to Max), returns table (1M, 6M, 1Y, 3Y, 5Y, 10Y, since launch) with same-plan peer means, historical market scenarios, rolling return statistics (windows 1, 3, 5, 7, 10 years), calculator |
| Risk | `risk` | Volatility, Sharpe, Sortino, beta, max drawdown, up and down capture, alpha, information ratio, R-squared, with placement among category peers. Needs 24 months (marked provisional under 36) |
| AUM and Flows | `aum-flows` | AUM history (AMFI quarterly, or monthly from disclosures) and estimated flows (change minus market return). Always labelled an estimate |
| Fund Manager | `manager` | Current managers, tenure, track record from factsheet data. Stale after 95 days |
| Expenses | `expense-history` | TER history versus category median, and a long-run effect illustration (principal 10 lakh, 15 years, 12 percent gross, stated as an illustration, not a forecast) |
| News | `updates` | News items matched to the fund family plus fixed-template facts (manager added or left, TER up or down, month published, portfolio move). Last 365 days, max 50, filter by kind |
| Scheme Details | `scheme-details` | Objective, launch date, minimum amounts, exit load slabs, riskometer, benchmark name, source links, and the dated tax rule |

### 6.7 Short-history rule (owner decision 15 Dec 2026)
A fund with fewer stored prices than `explore.backfill_min_depth` (default 60) gets an honest notice instead of returns, risk numbers, benchmark comparison, report card or rank.
The count is stored NAV rows, not calendar span. The fund page shows one note (`ShortHistoryNote`) and hides Risk content. Lists mark such funds with `eligibility = insufficient_history` and a `history_status` object.

### 6.8 Watchlist (`GET/PUT/DELETE /explore/watchlist`)
- `PUT /explore/watchlist/{scheme_id}` with body `{ "alerts": bool | null }`. `null` means "do not change the alerts flag on a repeat star". Idempotent upsert; 404 for unknown scheme; 422 "Watchlist is full." at 100 entries.
- `DELETE` returns 204. `GET` returns rows with latest price, 1Y and 3Y return, cost (TER), `held`, `data_flags` (`missing_price`, `stale_price`), empty `what_changed`.
- Account-level: one watchlist per user, shared by all members; `scope` only changes the `held` flag.

### 6.9 Portfolio fit and consent
- `GET /explore/funds/{id}/portfolio-fit?scope=` returns overlap percentage, shared stocks (fund weight, portfolio weight, shared weight, which held funds contribute) and caveats, or `unavailable` with reason `consent_required`, `no_portfolio`, `no_lookthrough` or `no_disclosure`.
- It reads the stored `stock_holdings` Analytics section. It never recomputes the look-through. For large portfolios the stored section keeps only the first 100 equity rows and sets `truncated`; the card then shows `partial` and a caveat.
- Consent: `GET /explore/portfolio-fit/consent` returns the published text, its version and whether the user has accepted that exact version (hash-checked). `POST` with `{"action": "give" | "withdraw"}` writes an append-only consent record (purpose `explore_portfolio_fit`). If Admin has not published the text, both fit and consent return `consent_required` (403 on the consent route).
- The approved draft text is seeded into Admin Content on start-up (`seed_fit_consent`); Admin owns publication.

### 6.10 Calculator
Computed in the browser from `GET /explore/funds/{id}/calc-series` (aligned month-end prices, flagged `stale` if old). SIP amounts 500 to 1,00,000 (chips 1,000 to 25,000; day 1 to 28; optional step-up) and lumpsum 10,000 to 20,00,000. Uses BigInt fixed-point (24 decimal places); XIRR for SIP, CAGR for lumpsum. A golden replay file guards the arithmetic.

## 7. Business rules

### 7.1 Money and number format
Money, NAV, returns and ratios are `Decimal` in Python and decimal strings on the wire. No floats. Returns, TER and volatility are percent points, never fractions.
AMFI average AUM is stored in rupees lakh (`scheme_aaum.aaum_value`, `explore_fund_metrics.aum`); the AUM and Flows service converts to rupees explicitly (`lakh x 100000`); disclosure `market_value` is already rupees. The screener's size filter takes crore (1 crore = 100 lakh).

### 7.2 One shared peer rule (`services/explore/peer_rule.py`)
- A pool is a (category, plan) pair; Direct and Regular are never mixed and categories are never merged.
- One representative per (fund, plan), preferring Growth; legacy-class funds are skipped.
- Minimum peers is the setting `debt.peer_min_funds` (default 6; shared with the debt module). Under the minimum the fund is `not_ranked`; from the minimum up to 9 it is `small_peer_group`; 10 or more is normal.

### 7.3 Eligibility values written by the nightly job
`ok`, `side_pocket`, `plan_unknown`, `insufficient_history`. Only `ok`, live, growth, non-index funds in a pool with enough peers get a rank or score. Segregated and side-pocket funds never appear in lists.

### 7.4 Score and rank switches
- `explore.score_visible` (bool, default false) gates every score reader. It is effective only if at least one `PUBLISHED` Scorer V2 row exists (`services/analytics/scorer_v2/visibility.py`).
- `explore.rank_visible.home`, `.category`, `.screener`, `.compare`, `.fund_page` (bool, default false) gate rank per surface.
- While score is off, scorer-written flags (`provisional`, `pe_data_check`, `low_confidence`, `data_incomplete:*`) are stripped from list rows.
- J2 never calculates a score. It copies the latest published `fund_score_v2` row (score, band, component percentiles, flags, rank). Bands, weights (median 20, hit 15, capture 25, IR 10, Sortino 15, P/E 10, TER 5) and the 25 percent missing-weight cap live in `score_config.py`; see PRD-11.
- Score card states: `ready`, `held`, `provisional`, `data_incomplete`, `small_peer_group`, `not_scored`. Not-scored reasons include `plan_unknown`, `small_group`, `history_under_3_years`, and out-of-scope groups (liquid, arbitrage, index, sectoral and thematic, solution oriented, fund of funds, hybrid, debt).

### 7.5 Benchmarks
Scorer and Explore category metrics use a fixed category-to-index map (`services/explore/benchmarks.py`; Multi Cap uses the Nifty 500 Multicap 50:25:25 blend). A category whose raw spellings map to two different benchmarks aborts that pool with `EXPLORE_METRICS_ALERT`. Beta on the fund page uses the fund page's chosen benchmark. A stale benchmark feed yields `benchmark_stale` rather than a wrong number.

### 7.6 Freshness and staleness
- Lists are `stale` when stored metrics are over 36 hours old. Watchlist and list flags use `STALE_FEED_DAYS`. Flag and staleness dates use the IST calendar day, not UTC.
- The nightly metrics job refuses to run if `explore.gap_repair_done` is false or the newest price is more than 4 days old; each refusal is logged as `EXPLORE_METRICS_ALERT` and recorded as a failed night.

### 7.7 Privacy
Explore responses for reference data are identical for all users and are cached briefly (reference rows only). Anything user-specific (held, fit, watchlist, home portfolio) is added after the cache. The watchlist never exposes other households' holdings. The API cache on the front end is cleared on logout.

### 7.8 News and updates
News is matched to a fund family by `services/news/fund_match.py` and stored in `fund_news_items`. Items from `sebi.gov.in`, `amfiindia.com`, `nseindia.com`, `bseindia.com` are flagged official. Kind is assigned by keyword (manager change, strategy, portfolio, regulatory, flows, other). Unifolio-origin updates link to the fund's Portfolio tab.

## 8. Data

### 8.1 Tables (all reference data except `user_watchlist`)

| Table | Migration | Purpose |
|---|---|---|
| `nav_history`, `transactions` (2027 and 2028 yearly partitions) | 0072 | Postgres only; takes an exclusive lock and fails cleanly if the default partition already holds 2027 or 2028 rows |
| `scheme_holdings_history` | 0073 | Monthly holdings copied before the 6-month deletion (`RETAIN_MONTHS = 6`); key by scheme and month; `run_id` for undo |
| `sector_map` | 0074 | Raw disclosure sector to canonical sector, status `mapped` or `unmapped` |
| `scheme_facts` | 0075 | Launch date, objective, minimums, lock-in, exit load (JSON), riskometer, benchmark name, manager qualifications, source URL, `extraction_status` |
| `schemes` (new columns `option_kind`, `family_key`, `search_key`) | 0076 | Search and variants; check constraint on option kind; trigram index on Postgres |
| enum values `explore_portfolio_fit` | 0077 | Consent purpose and document type (Postgres enums; not droppable) |
| `explore_fund_metrics` | 0078 | One row per scheme, written nightly: returns (1D to 5Y, since launch), risk (volatility, drawdown, Sharpe, beta, downside deviation), TER and gap in bps, AUM, score and percentiles, ranks, peer flag, manager fields, composition (stock count, top-10 weight, cap split), P/E and P/B, similar-fund ids, formula version |
| `fund_score_v2` | 0079, 0084 | Scorer V2 output (read by Explore; written by the Scorer job); `held_reason`, `published_at` added in 0084 |
| `user_watchlist` | 0080, 0083 | (user, scheme) key, `added_at`, `alerts`; index on scheme |
| `stock_valuation_monthly`, `fund_pe_monthly`, `index_pe_monthly` | 0081 | Monthly P/E per stock ISIN, per fund (with coverage percent) and per index |
| `fund_news_items` | 0082 | News per fund family: url, title, source, published and ingested time, how it was matched |
| `fund_scores` (V1) | dropped in 0097 | Old scorer removed |

Model classes: `backend/app/models/reference.py` (most), `backend/app/models/user.py` (`UserWatchlist`), `backend/app/models/news.py` (`FundNewsItem`, `JobRun`).

### 8.2 API: 34 routes under `/explore` (all GET unless stated; all need login)

| # | Route | File | Notes |
|---|---|---|---|
| 1 | `/explore/search` | `explore_search.py` | `q`, `limit` |
| 2 | `/explore/home` | `explore_home.py` | Counters |
| 3 | `/explore/home/portfolio` | `explore_home_portfolio.py` | `scope` |
| 4 | `/explore/categories` | `explore_lists.py` | `plan`, `measure`, `scope` |
| 5 | `/explore/categories/{key}/funds` | `explore_lists.py` | Paged list; `group`, `q` |
| 6 | `/explore/amcs` | `explore_lists.py` | Fund house directory |
| 7 | `/explore/amcs/{key}/funds` | `explore_lists.py` | Paged list |
| 8 | `/explore/funds` | `explore_screener.py` | Screener filters |
| 9 | `/explore/compare` | `explore_compare.py` | `ids` (max 3) |
| 10 | `/explore/stocks/{isin}/funds` | `explore_stock_funds.py` | Funds holding a stock, by weight |
| 11 | `/explore/watchlist` | `explore_watchlist.py` | GET |
| 12 | `PUT /explore/watchlist/{scheme_id}` | `explore_watchlist.py` | Add or set alerts |
| 13 | `DELETE /explore/watchlist/{scheme_id}` | `explore_watchlist.py` | 204 |
| 14 | `/explore/portfolio-fit/consent` | `explore_fit_consent.py` | GET state and text |
| 15 | `POST /explore/portfolio-fit/consent` | `explore_fit_consent.py` | give or withdraw; 204 |
| 16 | `/explore/score/methodology` | `explore_score.py` | Unavailable while score switch is off |
| 17 | `/explore/funds/{id}/overview` | `explore_overview.py` | |
| 18 | `/explore/funds/{id}/calc-series` | `explore_calc.py` | |
| 19 | `/explore/funds/{id}/portfolio-fit` | `explore_fit.py` | `scope` |
| 20 | `/explore/funds/{id}/score` | `explore_score.py` | |
| 21 | `/explore/funds/{id}/similar` | `explore_similar.py` | Up to 5 |
| 22 | `/explore/funds/{id}/scheme-details` | `explore_scheme_details.py` | |
| 23 | `/explore/funds/{id}/months` | `explore_holdings_changes.py` | Months available (picker up to 36) |
| 24 | `/explore/funds/{id}/holdings-changes` | `explore_holdings_changes.py` | `month` |
| 25 | `/explore/funds/{id}/sectors` | `explore_sector_history.py` | `months` 12, 24, 36 |
| 26 | `/explore/funds/{id}/growth` | `explore_growth.py` | `period` |
| 27 | `/explore/funds/{id}/returns` | `explore_growth.py` | |
| 28 | `/explore/funds/{id}/scenarios` | `explore_scenarios.py` | Stored scenario library |
| 29 | `/explore/funds/{id}/rolling-stats` | `explore_rolling_stats.py` | |
| 30 | `/explore/funds/{id}/risk` | `explore_risk.py` | |
| 31 | `/explore/funds/{id}/aum-flows` | `explore_aum_flows.py` | |
| 32 | `/explore/funds/{id}/manager` | `explore_manager.py` | |
| 33 | `/explore/funds/{id}/expense-history` | `explore_expenses.py` | |
| 34 | `/explore/funds/{id}/updates` | `explore_updates.py` | `kind` |

The router is assembled in `backend/app/api/explore.py` (one include per file) and mounted once in `backend/app/main.py`. Most section routes return either a `ready` body or `{ "status": "unavailable", "reason": ... }`; clients must handle both. The fund page frame also uses `GET /funds/{scheme_id}/summary` (not an Explore route).
Full request and response shapes: `Docs/API-Reference.md`.

### 8.3 Settings (Admin, registered in `services/explore/settings.py`)
`explore.score_visible`, `explore.rank_visible.home`, `.category`, `.screener`, `.compare`, `.fund_page`, `explore.gap_repair_done` (all bool, default false); `explore.backfill_min_depth` (int 1 to 1000, default 60). Reads also use `debt.peer_min_funds` (default 6) and `risk_free.*` (T-bill series from the debt module).

### 8.4 Jobs that feed Explore (times IST, from `deploy/leapswitch/crontab.leapswitch`)

| Job | Schedule | Script | Role |
|---|---|---|---|
| `explore-nav-topup` | daily 06:17 | `scripts/jobs/explore_nav_topup.py` | Takes the public AMFI latest-NAV file once and inserts one price per live series (insert, never overwrite) |
| `explore-metrics` (J2) | daily 06:45 | `scripts/jobs/explore_metrics.py` | Builds `explore_fund_metrics` one (category, plan) pool per transaction under an advisory lock. `--pool CATEGORY:PLAN` re-runs one pool. Failed pools keep their last good rows; a failed night is logged in `job_runs` as `explore-metrics-failed`; exit code is nonzero if more than 10 percent of pools fail |
| `explore-freshness` | daily 08:30 | `scripts/jobs/explore_freshness_check.py` | Alerts (reasons `no_metrics`, `stale_metrics`, `stale_live_metrics`, `no_prices`, `stale_prices`) |
| `valuation-monthly` | 21st, 07:15 | `scripts/jobs/valuation_monthly.py` | Stages NSE month-end P/E for stocks and indices, then computes fund P/E |
| `scorer-v2-monthly` | 22nd, 08:00 | `scripts/jobs/scorer_v2_monthly.py` | Writes `fund_score_v2` (PRD-11) |
| `scheme-facts-extract` | Sunday 03:00 | `scripts/jobs/scheme_facts_extract.py` | Conservative text extraction from retained SID, KIM and factsheet documents. Never discovers documents remotely |
| `news-refresh`, `news-refresh-catchup` | every 3 hours; 23:30 | `scripts/jobs/refresh_news.py` | Includes fund-level matching into `fund_news_items` |
| Inputs owned elsewhere | various | disclosures, TER, AAUM, fund managers, benchmark, T-bill jobs | See `Docs/Background-Jobs-Reference.md` |

Manual scripts: `backend/scripts/backfill_holdings_history.py` (bucket or public sources, `--dry-run`, undo by `run_id`), `backend/scripts/backfill_scheme_search_columns.py`, `backend/scripts/backfill_stock_pe.py`, `backend/scripts/compute_all_scenarios.py`.

## 9. Edge cases

- Fund with no holdings disclosure: Portfolio, sectors, fit, similar and stock pages show a reason (`no_holdings`, `no_disclosure`, `metrics_not_ready`), never an empty zero.
- Fund younger than 3 years: no 3Y return, rank or benchmark comparison (`history_under_3_years`); risk needs 24 months; rolling stats need a minimum window count; 10Y returns show `history_under_10_years`.
- IDCW, bonus and reinvest variants: searchable and viewable; the variant switch moves between siblings; lists show growth rows and attach variants; stock-fund lists exclude IDCW and bonus.
- Plan unknown: not ranked or scored (`plan_unknown`).
- Stale benchmark, T-bill or NAV: reason `benchmark_stale` or `price_data_invalid`; older NAV flagged `stale_price`.
- Fund that does not exist at a scenario's start: `fund_not_existing`; no stored figure: `no_data`; proxied results marked `estimated`.
- Unknown ISIN on the stock page: `unknown_isin`; known stock with no published holdings: `no_published_holdings`.
- Compare with a fund missing from `explore_fund_metrics`: row falls back to scheme basics with eligibility `no_metrics`.
- Member scope: lists, compare, screener, stock page and watchlist take `scope` (family or a member id owned by the user); another user's member id returns 404.
- J2 refused or one pool failed: list pages keep last snapshot and show a stale notice after 36 hours.
- Fit consent text not published: fit shows consent required and the card cannot be accepted.
- Page number above 10000, size outside 25 to 50, unknown sort, invalid filter: 422.

## 10. Non-functional notes

- **Read-only for reference data.** Explore services do not write reference tables on a GET, except `sectors.canonical_sector`, which inserts an `unmapped` row for an unseen sector label (known low-severity item).
- **Performance.** Lists read one stored table. Job J2 uses index-probe price loading and per-pool transactions; on Postgres it disables parallel workers per pool (container shared memory ran out on 15 Dec); the Postgres container runs with a 1 GB `shm_size`. Fund Overview and Risk still read months of daily NAV for the whole peer pool per view (open optimisation: store consistency and risk metrics in J2). Watchlist GET scans each watched fund's price history (open optimisation).
- **Accessibility.** Tabs are an ARIA tablist with arrow-key navigation; the AUM flows chart has a text alternative; search announces results in a live region; compare tray removal and "open calculator" manage focus. Known: growth-chart lines differ by colour only.
- **Caching.** Short-lived server cache of reference list reads; front end GET cache cleared on logout; compare calls bypass cache.
- **Copy.** All Explore wording is in `frontend/src/features/explore/exploreCopy.ts` and was approved by the owner; built wording does not change during design passes. A data-date scan test allow-lists this file for the "as of" phrases.
- **Legal.** Explore shows no advice words. Score and rank stay off until counsel review before commercial launch (owner decision, Q4).
- **Security.** All routes behind login; fit uses consent with document hash; watchlist and alerts never reveal other households.

## 11. Code map

| Area | Path |
|---|---|
| API routers | `backend/app/api/explore.py` (assembler) and `backend/app/api/explore_*.py` |
| Services | `backend/app/services/explore/` (`lists.py`, `screener.py`, `compare.py`, `search.py`, `fit.py`, `watchlist.py`, `metrics_job.py`, `peer_rule.py`, `history_status.py`, `overview.py`, `glance.py`, `report_card.py`, `score_card.py`, `risk_section.py`, `rolling_stats.py`, `aum_flows.py`, `manager.py`, `holdings_changes.py`, `sector_history.py`, `fund_updates.py`, `scheme_details.py`, `scheme_facts_extract.py`, `valuation.py`, `valuation_archive.py`, `category_groups.py`, `category_explainers.py`, `nav_topup.py`, and more) |
| Content | `backend/app/content/explore_category_explainers.json` (42 entries: 37 SEBI categories plus 5 scheme types), `backend/app/content/explore_score_methodology.md` |
| Models | `backend/app/models/reference.py`, `user.py`, `news.py` |
| Migrations | `backend/alembic/versions/0072` to `0084`, `0097` |
| Jobs and scripts | `backend/scripts/jobs/explore_*.py`, `valuation_monthly.py`, `scheme_facts_extract.py`; cron `deploy/leapswitch/crontab.leapswitch`; job catalogue `backend/app/services/admin/job_catalog.py` |
| Front end feature | `frontend/src/features/explore/` (pages, `components/`, `calc/`, `api.ts`, `types.ts`, `exploreCopy.ts`, `useCompareTray.ts`, `useWatchlist.ts`, `fixtures/`) |
| Front end routes | `frontend/src/shell/routes/explore*.route.tsx` |
| Fund page frame (shared with held funds) | `frontend/src/features/individual-fund/FundPageFrame.tsx`, `backend/app/services/fund_page/summary.py` |

## 12. Test coverage pointers

- Backend API: `backend/tests/api/test_explore_*.py` (28 files, one per route group). Services: `backend/tests/services/explore/` (54 files). Core: `backend/tests/core/test_explore_*.py`. Model: `backend/tests/models/test_explore_fund_metrics.py`. Scripts: `backend/tests/scripts/test_explore_*.py`. Postgres-only: `backend/tests/functional_postgres/test_explore_*.py`. Fixtures: `backend/tests/fixtures/explore/`.
- Front end: about 140 test files under `frontend/src/features/explore/` (including mount tests per fund-page tab), JSON contract fixtures in `fixtures/` (79 files), calculator replay golden `calc/replay.golden.json`.
- Known: some Postgres-only tests fail on a stock test rig (open item in `session.md`); 30 hand-made fixtures have no golden.
- Synthetic QA suites: `Docs/orchestration/qa-synthetic-2026-12-15/explore-frontend/`.

## 13. Open questions

1. **Score and rank launch.** When does the owner switch `explore.score_visible` and the rank switches on, and has counsel review happened? (Default off; the methodology text needs the owner's read.)
2. **Fit consent text.** Seeded as an Admin draft; unverified whether it is published on staging or production. Until published, fit shows "consent required".
3. **Watchlist "what changed" and alerts.** Rebuild from reference data (fund-manager period changes) or drop the alerts toggle from the UI? Today the toggle stores a flag that does nothing.
4. **Search groups.** Turn on managers and stocks (and link fund houses), or remove the UI groups?
5. **`/explore/search` page.** Build the results page or remove the route.
6. **Glance card and calculator share/save buttons.** Build to mockup S25 or accept the differences permanently?
7. **Performance items to measure on production data:** Overview and Risk reading peer pool NAV per view, watchlist scan, hidden-tab fetches on fund page load, J2 run time.
8. **Holdings coverage** and hand-imported fund houses limit Portfolio, fit, similar and stock data; the data pipeline plan decides how far this improves.
9. **Known low items** (left as known, 8 Dec triage): subject always appended to its peer pool even if ineligible; category spelling (raw versus canonical) in J2 and score card; home category count counts raw headings; TER median and gap from different peer sets; tenure uses 365 days.
