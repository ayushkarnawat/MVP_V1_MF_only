# PRD-18: Home and Net Worth

**Status:** Current (as built)
**Last verified against code:** 2026-12-18 (`36a7d8f1`, tag `qa-fixes-rc2`, Alembic 0099)
**Owner of this document:** documentation refresh lane L6c
**Related documents:** [PRD-00 Product Overview](PRD-00-Product-Overview.md), [PRD-03 Main dashboard](PRD-03-Main-Dashboard.md), [PRD-04 MF analytics](PRD-04-MF-Analytics-Dashboard.md), [PRD-11 Fund Scorer V2](PRD-11-Fund-Scorer-V2.md), [PRD-17 Reminders, notifications, folio health, contacts](PRD-17-Reminders-Notifications-Folio-Health-Contacts.md), [PRD-19 Navigation shell](PRD-19-Navigation-Shell.md), Gold and Real Estate PRDs in `Docs/gold-real-estate/prds/`, [API reference](../API-Reference.md)

---

## 1. Purpose

Home (`/home`) is the first screen after sign-in. It answers, in under ten seconds: **How is my family's money doing today? How much is it worth? What is it made of? What moved it? Is anything worth a look? What is in the news about what I own?**

Net worth is the one shared definition of "how much is it worth" used by Home, the allocation donut and the Gold and Real Estate screens. It adds a family's mutual funds, gold and property into one number, with loans taken off property, and says honestly which asset types are not tracked yet.

## 2. Users

| User | Need |
|---|---|
| Head of Family | A family-level view; the ability to look at one person at a time. |
| Family member (viewed through the head) | A personal view with that person's greeting and numbers. |
| Investor with no statements yet | A clear empty state that leads to "Add data". |

## 3. Scope (built)

### 3.1 The page

`frontend/src/features/home/HomePage.tsx`, route `home.route.tsx` (`/home`; `/` redirects here). Sections, top to bottom (`frontend/src/features/home/sections/`):

| Section | What it shows |
|---|---|
| Greeting | "Good morning/afternoon/evening, {first name}", scope label ("Your family portfolio" or "{Name}'s portfolio"), how far the portfolio moved since the last price day ("up", "down", "little changed"), top contributor fund (links to the fund page), and, in family scope, "Data from N of M family members". Also hosts the page search (see PRD-19). |
| Wealth card | Net wealth series chart with period picker **1D, 1W, 1M, 1Y, Custom** (custom range via calendar), change amount and percent, and up to **three benchmark lines** chosen from five indices. A "hide values" toggle masks amounts. |
| Share of wealth | Tiles per asset class (mutual funds, gold, real estate net) and the three untracked classes (direct stocks, FDs and bonds, US stocks) shown as "coming soon". |
| At a glance | Counts and short facts from the summary. |
| Allocation | Donut of Equity, Debt, Gold, Real Estate (property and REITs), Others; click a class for its funds. Family scope also shows each member's share. |
| Movers | What moved the portfolio on the latest price day, in three views: by **sector**, **category** or **fund**; top gains and losses plus "others"; "see all" list; day's-change dialog. |
| Worth a look | Up to three evidence cards (weak fund, band drop, underperforming, high expense, concentration). |
| News | Up to three headlines about what the user holds, each with a plain reason why it was picked. |

State handling: every section loads on its own (`useHomeSection`) and keeps the previous data on screen while reloading (`useStaleWhileLoading`). Each response carries a common envelope (scope, member id, `nav_as_of`, `partial`, `missing_funds`, `not_counted`, `computed_at`) so the UI can say "prices as of {date}" and list funds that could not be valued.

### 3.2 API (`backend/app/api/home.py`, `home_news.py`)

Every endpoint exists twice: family `/household/aggregate/home/...` and one person `/household-members/{member_id}/home/...`. All need a signed-in data user; a member id that is not in the caller's household returns 404.

| Suffix | Purpose |
|---|---|
| `summary` | Greeting data, total value, members list, the `wealth` object, `has_holdings`. |
| `wealth-series?period=&from=&to=&benchmark=&benchmarks=` | Value series, change, benchmark lines. |
| `allocation` | Class rows, member shares, approximation flag, footnotes. |
| `movers?by=sector\|category\|fund&all=` | Bars for the chosen view; `all=true` returns every row. |
| `worth-a-look` | Cards or an empty state. |
| `benchmarks` | The five options and the recommended one with a reason. |
| `news` | Items, texts, freshness state. |

Other: `GET /metals/rates` (reference gold rates, 24k, 22k, 18k, 14k; at most 400 days per call; behind the Gold flag) in `backend/app/api/metals.py`. `backend/app/api/networth.py` is an **empty router skeleton**: net worth has no endpoint of its own; it is computed in services and returned inside Home responses.

### 3.3 The wealth object (Contract B)

Defined in `backend/app/schemas/qa_fixes.py` (`ContractBWealth`) and built in `backend/app/services/dashboard/household_wealth.py`. It is returned inside `summary`:

- `total_rupees`: **whole rupees as an integer** (the one place money is not a decimal string; each class is rounded half-up to the rupee and the total is the sum of the rounded parts).
- `classes`: `mutual_funds`, `gold`, `real_estate_net`, each with `value_rupees`, `share_pct` (one decimal, largest-remainder rounding so shares add to 100.0) and `tracked`.
- `untracked`: `direct_stocks`, `fds_bonds`, `us_stocks` (always listed; not built).
- `market_change`: `amount_rupees`, `pct`, basis `market_priced_assets` (mutual funds only move with a daily price).
- Rules (`wealth_amounts`): gold excludes gold that sits inside other funds (fund-of-fund and multi-asset exposure counts under mutual funds); real estate excludes REIT funds from the property line and uses the **net** value (after loans); `mutual_funds` is the remaining total.
- A class is `tracked` if it is mutual funds, has a non-zero value, or the account has its flag on.

### 3.4 Net worth computation (`backend/app/services/networth/aggregator.py`)

`compute_networth(member_ids, on, user_id)` builds, for the chosen members and date:

- **Mutual funds:** from stored holdings (`compute_holdings` with `stored_only`), split into equity, debt, gold, real estate (REITs), others by the stored asset-allocation section when fresh, otherwise by bucketing each fund's SEBI category and name (`bucket_class`).
- **Gold and property assets** (tables `assets`, `asset_owners`, `gold_details`, `property_details`, `asset_liabilities`): active assets acquired on or before the date, owned by a selected member, for classes whose account flag is on (`enabled_classes`: `gold`, `real_estate`). Gold linked from MF folios (`source = mf_link`) and holdings already covered by MF data are not counted twice. Gold uses the gold valuation service; property uses the value feed (user value or city price index) times the member's ownership share.
- **Loans:** each open loan's balance on the date, times the selected members' borrower share, is subtracted from that property (net value). Class totals carry `gross_value`, `liability_value`, `net_value`. **The donut uses gross values; the tracked-wealth number uses net.**
- Per-member values are spread in whole cents so members add up to the class total (`spread_cents`).
- Footnotes: `missing_valuations`, `missing_loan_balance`, `rough_entries` (count of entries the user gave approximately).
- Performance basis: only exact-entry assets with a purchase or rate-estimated cost, and not under-construction property, count toward `performance_value`; the rest are `performance_excluded_value`.
- If the account has no assets (or flags are off), the result is the mutual-fund-only allocation, unchanged.

### 3.5 Movers (`services/home/movers.py`)

- The **price day** is the latest recent day on which funds holding at least 50% of the portfolio's value have a price (looks back 15 days). This stops a weekend month-end price from one fund house from making every other fund look stale.
- A fund priced only from a statement has no daily price: its change is zero by rule; it still counts in the value the percentage is measured against. A fund whose newest price is more than 10 days old is "stale".
- Bars are built per fund, per category or per sector (sector uses the latest disclosed portfolio weights; if sector data is missing the view falls back to fund, flagged `fell_back`). Money is split in cents so bars add up exactly to the net change (`distribute_cents`). `estimated` and `coverage_pct` tell the UI when the sector split is approximate.

### 3.6 Wealth series and benchmarks (`wealth.py`, `series.py`, `benchmarks.py`)

- Value is the day-by-day units times price for each fund held; the **change** is `price_only` when no units moved in the period, otherwise **Modified Dietz** (return adjusted for contributions and withdrawals). Net contributions and start and end values are returned.
- Periods: 1D (previous price day to today), 1W, 1M, 1Y, custom. Custom ranges are clamped: no later than today, no earlier than ten years back (`MAX_CUSTOM_YEARS`); `clamped` tells the UI.
- Benchmarks: the five Home options are Nifty 50, Nifty 500, Nifty LargeMidcap 250, Nifty Midcap 150, Nifty Smallcap 250. Up to three distinct indices can be sent; more returns 422. Each line is the index's percent move over the same window and reports `available`, `clipped` and `effective_start`. A legacy single `benchmark` parameter is kept and its reply shape is protected by a golden test.
- **Recommended benchmark** (from the stored cap-allocation section; falls back to Nifty 500 when absent):

| Rule (checked in order) | Benchmark | Reason |
|---|---|---|
| Small cap at least 35% | Nifty Smallcap 250 | `small_heavy` |
| Mid cap at least 50% | Nifty Midcap 150 | `mid_heavy` |
| Large cap at least 65% | Nifty 50 | `large_cap_heavy` |
| Large plus mid at least 85%, each at least 20% | Nifty LargeMidcap 250 | `large_and_mid` |
| Otherwise | Nifty 500 | `broad_mixed` |
| No usable data | Nifty 500 | `unavailable` |

### 3.7 Stored home results

Home never recomputes heavy analytics on request. It reads **stored sections** written by the analytics recompute (`analytics_sections`; `backend/app/services/home/stored.py`): `asset_allocation`, `category_ranking`, `stock_holdings`, `cap_allocation` (and `score` for the worth cards). A stored section is used only if it did not fail and was computed **at or after the latest confirmed import** for the scope (`scope_key` is `combined` for the family or the member id). If stale or missing, Home falls back to values computed from holdings (for example the allocation bucket fallback above), or reports the section as unavailable. Recompute is triggered after imports and by the daily job `analytics-recompute-all` (06:30). See PRD-04.

### 3.8 Worth a look (`services/home/worth.py`, `worth_config.py`)

Thresholds (`WorthThresholds`, frozen defaults; not admin-editable): at most **3** cards.

| Card (priority) | Rule |
|---|---|
| `weak_fund` (1) | Fund is in the lowest Scorer V2 band and is at least **2%** of the portfolio. |
| `band_drop` (2) | Fund fell at least one band since the previous month (and is not already in the lowest band). |
| `underperforming` (3) | One-year return is at least **3 percentage points** below its category average and the fund is at least 3% of the portfolio. |
| `concentration` (4) | Top five stocks (look-through across funds) are at least **20%** of equity and disclosed holdings cover at least **50%** of the portfolio. Marked approximate; compares with an earlier month. |
| `high_expense` (5) | Fund's expense ratio is more than **0.5 points** above its category mean and the fund is at least 3% of the portfolio. |

Cards are ranked by priority, then size. Evidence is returned as strings (percent values as text). The page state is `cards`, `nothing_flagged` or `unavailable` (no holdings or all stored sections missing). Scores come from the published Scorer V2 table; see PRD-11.

### 3.9 News (`services/news/`, `api/home_news.py`)

**Ingestion** (job `news-refresh` at 07:15, 10:15, 13:15, 16:15, 19:15, 22:15 plus `news-refresh-catchup` at 23:30; `backend/scripts/jobs/refresh_news.py`):

- Source: GDELT 2.1 GKG 15-minute files (`data.gdeltproject.org`), only English rows from an allow-list: Moneycontrol, Mint, Business Standard, The Hindu BusinessLine, The Economic Times (only `/markets` and `/mf` paths), plus Reuters, Bloomberg, CNBC and MarketWatch for global items. Titles are cleaned and tagged (`normalise.py`) against dictionaries of held stocks, fund houses, SEBI categories, sectors, gold and silver, and rates and macro; tier 1 (stock) to 7 (general).
- Stored in `news_items` (migration 0044; unique URL, tier 1 to 7, entity tags as JSON). Rows older than **14 days** are purged. A second store, `fund_news_items` (migration 0082), keeps one year of family-level fund matches for the Explore fund page (not Home).
- The job writes its last-success time to `job_runs` (`refresh_news`); an optional healthcheck URL is pinged. Environment: `NEWS_ENABLED` (kill switch, **off by default**), `NEWS_DISABLED_SOURCES` (comma-separated domains, applied at ingest and at request time).

**Matching** (`match.py`): per request, a **watch list** is built from what the user holds: top **5** per kind by exposure (stocks via look-through, fund houses, fund categories, gold and silver, debt as "rates", sectors), then a minimum size applies (stock 1%, fund house any, fund category 10%, gold and silver 5%, rates 20% debt, sector 10%). Thresholds were locked by the owner on 2026-10-27 and must not be tuned without a new instruction.

**Selection** (`score.py`): three slots. Specific stories (tagged with a watch-list entity, last **24 hours**) rank by tier, newest first, then exposure; general market stories (last 72 hours) fill remaining slots. One story per entity. If the portfolio is mostly gold or mostly debt, a story about that class is forced into the first slot (majority override).

**Response:** items with source name, headline, link, time, a neutral reason line ("Mentions {company}, which your funds invest in"), exposure text ("About 4% of your portfolio, from the holdings we can see"), funds involved and an icon key. All strings live in `services/news/copy.py`. States: `disabled`, `empty` (no successful run yet), `hidden` (feed older than **72 hours**), `items` (with `stale` when older than **36 hours**). Credit line: "News index: GDELT Project". A disclaimer states headlines are third-party information, not advice.

### 3.10 Scope and safety

Both scopes use `resolve_scope`: the head's family (all members) or one member. A duplicate member with zero value and the same PAN as another member is hidden from family lists. Money is `Decimal`; the wealth object is the single integer-rupee exception. Server time zone for "today" is Asia/Kolkata.

## 4. Out of scope / deferred

- Direct stocks, FDs and bonds, US stocks (shown as untracked); no endpoint of their own.
- Debt as its own asset class beyond mutual-fund debt exposure; Liabilities page is a placeholder (`/liabilities`).
- A standalone net worth endpoint (`api/networth.py` is an empty skeleton).
- Personalised insight text from "Mira" (the pill and dialog say "coming soon").
- Per-card admin tuning of Worth a look thresholds; news personalisation settings; user-chosen news sources.
- Push or email delivery of Home facts.

## 5. User flows

1. **Open Home.** Greeting and all sections load independently; the previous view stays while a section reloads.
2. **Switch person.** Family selector in the top bar (PRD-19) changes scope; Home refetches.
3. **Change period.** The wealth chart reloads with new change numbers; custom opens a calendar limited to the last ten years.
4. **Compare benchmarks.** The user ticks up to three indices; the recommended one is marked.
5. **Open a mover or card.** Goes to the fund page, or the allocation class dialog.
6. **Empty account.** No holdings: Home shows a prompt to add a statement or asset.
7. **News.** Headline opens the publisher link in a new tab; no tracking.

## 6. Functional requirements

| ID | Requirement |
|---|---|
| FR-18-01 | Family and member views use the same endpoints and rules with different member sets. |
| FR-18-02 | Class shares in the wealth object add to 100.0 (largest remainder). |
| FR-18-03 | A fund without a usable price is listed in `not_counted`, never valued at zero silently. |
| FR-18-04 | Mover bars add exactly to the net change. |
| FR-18-05 | Stored sections older than the latest import are never shown. |
| FR-18-06 | Custom periods never read beyond ten years back or after today. |
| FR-18-07 | At most three benchmarks; duplicates count once. |
| FR-18-08 | Net worth never counts the same gold or fund twice. |
| FR-18-09 | News copy contains no calls to action. |
| FR-18-10 | With news disabled or stale beyond 72 hours, the section hides, not errors. |
| FR-18-11 | Asset classes switched off for the account contribute nothing to Home. |

## 7. Business rules

- Day change is measured against the previous price day, not the previous calendar day.
- "Little changed" means absolute change under 0.05%.
- Real estate on Home is net of loans; the donut shows gross. Both are labelled.
- Rough entries are counted and footnoted, and excluded from performance figures.
- Gold shown on Home excludes gold held inside other mutual funds in the wealth object but includes it in the allocation donut's Gold class (from fund exposure); both rules are intentional and covered by `test_household_wealth.py`.

## 8. Data

**Tables read:** `holdings` source tables (`folios`, `transactions`, `imports`), `analytics_sections`, `schemes`, `nav_history`, `scheme_holdings`, `fund_score_v2`, `scheme_ter`, `benchmark_index_history`, `assets`, `asset_owners`, `gold_details`, `property_details`, `asset_liabilities`, `metal_rates`. **Tables written by this feature:** `news_items`, `fund_news_items`, `job_runs`. See [Database schema](Database-Schema-Unifolio.md).

**Settings and environment:** `NEWS_ENABLED`, `NEWS_DISABLED_SOURCES`, optional healthcheck URL for the news job; gold and real estate flags; reminders and valuation settings used by asset valuation (PRD-07, PRD-08).

## 9. Edge cases

- Only some members have statements: `partial` is true and the greeting says "Data from 1 of 3 family members".
- Price feed stalled: a fund older than ten days is marked stale and excluded from the change.
- Weekend month-end price from a single fund house: handled by the 50% coverage rule.
- Holdings added during the period: change uses Modified Dietz so a new purchase is not a gain.
- A sector split cannot be built: mover view falls back to funds.
- NaN or malformed stored sections are treated as unavailable.
- News job has never succeeded: state `empty`.
- A scope id belonging to another user returns 404, never data.

## 10. Non-functional notes

- Home requests are read-only and use stored results; measured against staging with `backend/scripts/measure_home_staging.py` (load-time reports are in the operations docs).
- `wealth-series` uses `response_model_exclude_defaults`; adding a new defaulted field to the reply would silently drop it from the legacy JSON. A golden test guards this.
- Accessibility: charts have text equivalents; the hide-values toggle is a button with a state label.

## 11. Code map

| Area | Paths |
|---|---|
| API | `backend/app/api/home.py`, `home_news.py`, `networth.py` (empty), `metals.py` |
| Home services | `backend/app/services/home/` (`context.py`, `summary.py`, `allocation.py`, `movers.py`, `wealth.py`, `series.py`, `benchmarks.py`, `worth.py`, `worth_config.py`, `stored.py`, `schemas.py`, `units.py`) |
| Net worth | `backend/app/services/networth/`, `backend/app/services/dashboard/household_wealth.py`, `backend/app/schemas/qa_fixes.py` |
| News | `backend/app/services/news/`, `backend/app/models/news.py`, `backend/scripts/jobs/refresh_news.py`, `backend/scripts/news_calibration.py`, `review_news_matches.py` |
| Front end | `frontend/src/features/home/` (`HomePage.tsx`, `sections/`, `components/`, `api.ts`, `copy` files) |
| Migrations | `0044_news_items_and_nse_symbol.py`, `0046_job_runs.py`, `0082_x4_fund_news_items.py` |
| Helper scripts | `backend/scripts/home_synthetic_gate.py`, `measure_home_staging.py`, `diagnose_home_benchmark_line.py` |

## 12. Test coverage pointers

`backend/tests/api/test_home_routes.py`, `test_home_review_fixes*.py`, `test_home_feed_gap.py`, `test_household_wealth.py`, `test_news_routes.py`, `test_home_news_job_seam.py`, `test_metals.py`; `backend/tests/services/home/`, `backend/tests/services/networth/`, `backend/tests/services/news/`; golden fixtures under `backend/tests/golden/`; frontend `frontend/src/features/home/**/*.test.tsx` and `api*.test.ts`.

## 13. Open questions

1. Should `api/networth.py` be removed or filled (a dedicated net worth endpoint was reserved by the Gold and Real Estate program)?
2. Gold appears with two meanings (allocation includes gold inside other funds; the wealth object excludes it). Confirm this is the wording the owner wants on screen.
3. When will direct stocks, FDs and US stocks be tracked (they are listed as untracked)?
4. `NEWS_ENABLED` defaults to off; confirm the staging and production setting. (The `news` flag in the admin flag screen is not read by code; see PRD-17 section 9.)
