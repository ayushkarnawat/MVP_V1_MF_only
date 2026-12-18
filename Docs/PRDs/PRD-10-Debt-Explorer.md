# PRD-10: Debt Explorer (debt-fund accuracy, as built)

Status: Current
Last verified against code: 2026-12-18 (36a7d8f1, Alembic 0099)
Code truth: branch `release/qa-fixes-2`, tag `qa-fixes-rc2`.
Related: PRD-04 (analytics), PRD-06 (Mutual Funds page), PRD-09 (Explore), PRD-11 (Fund Scorer V2), PRD-13 (Tax). Product map: `Docs/PRDs/PRD-00-Product-Overview.md`.

## 1. Purpose

"Debt Explorer" is the program name for making debt and debt-like mutual funds as accurate as equity funds. It is not one screen. It is a set of changes that run from the monthly portfolio file down to the fund page, the family allocation page, the Planning page and the Admin console.

Before this program, three pieces of code decided "is this fund debt?" and disagreed. The monthly portfolio files already carried each bond's rating, yield and maturity, and the app threw those columns away. A debt fund page showed three empty cards and an equity-style score. The program fixed this in five parts:

1. One classifier for asset class, debt type and tax class (`backend/app/services/fund_classification.py`).
2. Read and store the debt columns (rating, yield, maturity, instrument kind) and the fund-level debt numbers (YTM, duration, average maturity, risk-class cell, riskometer).
3. A debt fund page: debt profile band, credit quality, maturity ladder, bond holdings, peer-median line, debt risk bands.
4. A family-level "Your debt" card, and debt scenarios by duration and rating.
5. Special cases: side pockets, matured fixed-maturity plans, wound-up schemes, TDS, funds with no price.

Intent documents (history, not authority): `Docs/orchestration/2026-11-28-debt-funds-plan.html`, `2026-11-19-debt-funds-open-items-for-ca.md`, `2026-12-04-debt-common-rules.md`, `2026-12-05-debt-classification-report.md`, `2026-12-09-debt-tax-class-explained.md`, `debt-p4-assumptions-for-signoff.md`, `debt-p5-finance-signoff.md`. Where they differ from this file, this file (checked against code) wins.

## 2. Users

| User | What they get |
|---|---|
| Investor with debt, liquid, arbitrage or hybrid funds | Correct class and debt type on every screen; a debt fund page with real bond data; family debt summary; rate and credit estimates |
| Family head (household view) | The same numbers summed across members, with a coverage line ("N of M debt funds looked through") |
| Admin (Owner, Reviewer, Operator roles) | Debt health on the Today page, "Classes changed" list, class overrides, jobs, settings |
| Chartered accountant (reviewer, outside the app) | Reviews tax-class rules and overrides; approves scenario assumptions with the owner |

## 3. Scope (built)

### 3.1 One classifier
`classify_fund(sebi_category, scheme_name, mix=None, override=None)` returns a `FundClass`: asset class, debt type, tax class, source (category, name, look_through, override, unknown_heading) and a low-confidence flag.

- Asset classes (`AssetClass`): equity, debt, hybrid, arbitrage, gold, silver, overseas, other.
- Debt types (`DebtType`, eight): overnight_liquid, money_market, short_term, medium_long, government, credit_risk, target_maturity, fixed_maturity.
- Generic headings (index funds, ETFs, fund of funds, children's, retirement, life cycle, sectoral debt, "Income", "Balanced") are decided by name first when the name is clear, then by the newest holdings file (look-through), then by a vague name, then by the heading default.
- Unknown headings return `other` with source `unknown_heading` and log `CLASS_UNKNOWN_HEADING`. A heading that plainly names a debt type (for example "Money Market", "Gilt Fund with 10 year constant duration") is read as debt by `_classify_debt_heading`.
- The legacy `legacy_bucket()` (Equity, Debt, Hybrid, Other) and `scenario_bucket()` (Debt-short, Debt-long and so on) derive from the same result, so dashboard, Home, search and scenarios agree.

### 3.2 Debt data from portfolio files
- Parser (`backend/app/services/analytics/portfolio_disclosure_parsing.py`) keeps, per holding: `rating_raw`, `rating_bucket`, `ytm`, `maturity_date`, `instrument_kind`. A YTM column whose values are all below 1 is read as a fraction and multiplied by 100.
- Rating buckets (`debt_ratings.py`): sovereign, aaa_a1plus, aa, a_and_below, unrated. Agency prefixes and `(CE)`/`(SO)` suffixes are stripped.
- Instrument kinds (`debt_instruments.py`): tbill, sdl, gsec, cp, cd, ncd, ptc, treps, cash, bond, other_debt. Name first, then the disclosure section.
- Maturity date: the file's own date column if present, else a complete date inside the name ("24/11/2026", "12-Dec-2026"). A year alone is never turned into a date.
- Footer reader (`read_debt_footer`): portfolio YTM, modified duration, Macaulay duration, average maturity, risk-class (PRC) cell and riskometer, when the house prints them.
- Writer (`portfolio_disclosure_writer.py`): for debt and hybrid funds writes the footer values to `scheme_reported_valuation` with method `file_footer`, then a `computed` fallback (section 7.3).
- Factsheet fallback: `amfi_factsheet_client.py` reads debt numbers through `fund_debt_layouts.py` for seven verified layouts (abakkus, absl, axis, canara, capitalmind, dsp, groww) and stores them with method `factsheet`. Durations are stored in years.

### 3.3 Debt fund page (Individual Fund, Overview tab)
For a fund whose class is debt or arbitrage, `GET /fund-page/{scheme_id}/portfolio-composition` returns `kind: "debt"` plus a debt block, and the page swaps the equity cards for debt cards:

| Card | Source field | Frontend |
|---|---|---|
| Debt profile (YTM, modified duration, Macaulay duration, average maturity, risk class PRC, riskometer, debt type) | `debt_profile` | `overview/DebtProfileBand.tsx` |
| Credit quality bar | `allocation_rating` | `overview/CreditQualityBar.tsx` |
| Maturity ladder | `allocation_maturity` | `overview/MaturityLadder.tsx` |
| Fund allocation tabs Rating, Instrument, Maturity | `allocation_rating`, `allocation_instrument`, `allocation_maturity` | `overview/FundAllocation.tsx` |
| Top holdings as bonds (instrument, rating, type, yield, matures, % of fund) | `bond_top10` | `overview/TopHoldings.tsx` |
| State notes ("unknown, and why") | `state_notes` | `overview/DebtStateNotes.tsx` |
| Peer-median line and printed benchmark returns | `peer_median` on `/performance` | `overview/PerformanceChart.tsx`, `DebtPeerLegend.tsx`, `DebtPrintedReturnsTable.tsx` |
| Risk metrics with debt bands, duration in place of beta | `/risk` | `overview/RiskMetrics.tsx` |
| "Not scored yet" card | Scorer V2 out of scope | `overview/NotScoredCard.tsx` |

Equity fund responses are unchanged; the new fields are additive.

### 3.4 Family level (Mutual Funds, Allocation page)
`build_debt_lookthrough()` in `backend/app/services/analytics/asset_allocation_lookthrough.py` adds a `debt` block to the asset-allocation summary of `GET /analytics/{scope}` (`AssetAllocationSummary.debt`). The "Your debt" card (`features/mutual-funds/allocation/DebtCard.tsx`, drill in `DebtDrill.tsx`) shows three views (debt type, credit quality, maturity), four tiles (weighted YTM, weighted modified duration, share in AAA and sovereign, the "if rates rise 1%" estimate) and a coverage line. The card is hidden, not zero, when the member has no debt fund.

### 3.5 Debt scenarios (Planning page)
`GET /scenarios/{scenario_id}/results?rate_pp=` adds debt rows, a debt total and credit rows to hypothetical scenarios (section 6.6). The cards are `components/DebtScenarioCards.tsx`, used by `features/planning/sections/ScenarioDetail.tsx` and `features/scenarios/HypotheticalResultView.tsx`. Crisis (historical) scenarios use each debt fund's own NAV window where it existed, with a stand-in labelled when it did not (`scenario_engine._debt_stand_ins`).

### 3.6 Peer statistics and risk bands
Nightly job `peer-median-daily` builds (a) a peer-median NAV level series per debt category and plan type and (b) per-debt-type volatility and drawdown cutoffs in `debt_peer_stats`. Section 7.4.

### 3.7 Risk-free rate (91-day T-bill)
One dated series, `tbill_91d`, loaded from RBI weekly auction results by `tbill-series-daily`, replaces the flat configured rate. Fund-page Sharpe, Explore metrics and Scorer V2 all read it through `services/analytics/risk_free.py`. Section 7.5.

### 3.8 Special cases (Mutual Funds Overview)
| Case | Behaviour | Code |
|---|---|---|
| Side pocket (segregated portfolio) | Original cost is split between main fund and pocket by NAV ratio on the segregation date; holding period for both runs from the original purchase; a drawer explains the split | `backend/app/services/segregation.py` (`split_cost`), `dashboard/holdings.py`, `features/mutual-funds/overview/SidePocketDrawer.tsx` |
| Matured fixed-maturity plan | Maturity read from the name; with zero units and maturity passed the fund moves to "Closed holdings" with payout, gain, XIRR | `backend/app/services/fund_status.py`, `overview/ClosedHoldings.tsx` |
| Wound-up scheme | "Wound up" chip when last NAV is 0, the name says so, or the scheme is one of six named Franklin schemes | `fund_status.is_wound_up` |
| No price | Fund excluded from totals; banner "N funds are not counted in your totals" with the reason code `no_price` | `dashboard/schemas.py` (`not_counted_funds`), `overview/NotCountedBanner.tsx` |
| Stale close-ended fund | A close-ended fund (FMP, fixed maturity, interval) whose last NAV is older than `debt.stale_nav_days` (default 30) is treated as `no_price` | `fund_status.fund_status` |
| TDS on payouts | CAS `TDS_TAX` rows with an amount and no units become transaction type `tds` (migration 0066); tax lots list TDS as a credit; units and cost never change | `import_/parser.py`, `tax/lots.py` |
| Opening-balance cost | Existing "Includes an opening balance" note and badge; see Open questions | `overview/HoldingsTable.tsx` |

### 3.9 Admin
- Today page "debt" contribution (`services/admin/today_debt.py`, order 80): houses whose debt files carry no rating column; stale T-bill series; count of funds whose class changed.
- Reference page tabs: "Overrides", "Classes changed", "Unknown headings" (`admin/features/reference/ReferencePage.tsx`; API `GET /admin/api/reference/{tab}` with tab `class_overrides` or `classes_changed`; permission `refdata.taxclass` for the override tabs).
- Jobs registered in the catalog: `classify-funds-daily`, `peer-median-daily`, `tbill-series-daily` (section 8).

## 4. Out of scope / deferred (not built)

| Item | State |
|---|---|
| A debt fund score | Not built. Scorer V2 scores diversified equity only; a debt fund shows "Not scored yet" (`explore/score_card.py` reason `debt` or `out_of_scope`; copy in `exploreCopy.ts` and `fundCopy.ts`) |
| Issuer concentration across debt funds (debt version of Overlap) | Not built |
| Official debt benchmark index series (CRISIL, G-Sec total return) | Not built; the app shows a peer-median line and the fund house's printed benchmark returns. See `DEFERRED_FEATURES.md` |
| Nifty 1D Rate index | In the benchmark registry; not verified as an active series (unverified here) |
| Stored guessed maturity dates | Not stored; would need a `maturity_source` column (owner decision, deploy record 10 Dec) |
| Debt screener filters | Screener risk filter is equity-only by design (`explore/screener.py`) |
| Equity Savings hedged-portion treatment for the arbitrage toggle | Not built (`DEFERRED_FEATURES.md`) |
| Convexity, carry and interest earned in rate-shock estimates | Not modelled; estimates are labelled |
| Per-holding maturity and modified duration for houses that do not print them (Kotak, Nippon, DSP, ICICI, SBI, LIC, HDFC, PGIM, per the 9 Dec record) | Code cannot add them; those funds use factsheet or computed numbers |
| Portfolio files from fund houses that block the VM address (HTTP 403/406 per the 10 Dec record) | Needs the house to allow the address or a hand import. Tracked in `DEFERRED_FEATURES.md` Priority 1 |

## 5. User flows

1. Open a debt fund (Mutual Funds, then a holding, or Explore) and see the debt profile band, credit quality, maturity ladder, top bonds, performance with a peer-median line, and risk metrics with bands. Each card carries a basis chip (portfolio file, factsheet or computed) and a date. If the month's file is late, a note says so and gives the date the holdings are from.
2. Open Mutual Funds, then Allocation: the "Your debt" card appears under the asset-class card. Switch between Debt type, Credit quality and Maturity. Drill into the funds behind a row.
3. Open Planning, pick a hypothetical scenario, choose a rate change (0.5, 1, 2 or -1 percentage points). See per-fund rate moves, a credit-spread estimate by rating group and the debt total.
4. Holdings table: the column "Class · type" shows for example "Debt · Medium & long", with the source as hover text; side-pocket rows show a chip and a drawer; closed and matured funds sit in "Closed holdings".
5. Admin: an operator sees debt lines on Today, reviews "Classes changed" after the 06:20 job, and the owner approves any class override.

## 6. Functional requirements and business rules

### 6.1 Classification rules (tax class decided with the CA on 9 Dec 2026)
- Tax classes: `equity_oriented`, `specified`, `other_debt`, `hybrid`, `fof`, `gold`, `international`, `other`.
- Equity-oriented needs 65 percent or more in Indian equity shares (`EQUITY_ORIENTED_MIN_DOMESTIC_EQUITY_PCT = 65`); a fund heavy in foreign shares is `hybrid`.
- Specified fund: more than 65 percent debt and money-market instruments; for a fund of funds, 65 percent or more (`SPECIFIED_MIN_DEBT_PCT = 65`). Anything in between is `hybrid`.
- Every SEBI debt category maps to `specified`. Conservative Hybrid maps to `specified` by default and is re-tested against a holdings file.
- A holdings file may change a hybrid category's tax class only when at least 90 percent of NAV was read into a known asset class (`MIX_MIN_COVERAGE_PCT`), so a half-read file cannot flip a class.
- The purchase-date split (units bought before 1 Apr 2023 keep the older rules, on or after that date are slab-taxed) is applied per lot in `backend/app/services/tax/classes.py` (`lot_tax_class`), not in the classifier.
- A fund of funds is equity-oriented only if its name has an ETF or index in it; otherwise it stays `fof` (old bare heading "Fund of Funds").
- A clear name (index such as Nifty or Sensex, gilt, G-Sec, SDL, bond index, liquid, gold, silver) decides before a holdings file; a vague name ("Income Plan", "Hybrid") does not.
- Overseas by name (Nasdaq, S&P, Hang Seng, global and so on) carries scenario class `Overseas`; "MSCI India" and "S&P BSE" are Indian equity.
- An admin override beats every rule. Overrides are approved, dated settings named `classifier.override.<scheme_id>` holding JSON with `asset_class`, `debt_type`, `tax_class`, a required free-text `reason` and an optional `until` date (`services/classifier_overrides.py`). An invalid override is ignored and logged as `CLASS_OVERRIDE_INVALID` without the value. `schemes.tax_class_override` (set by `PUT /admin/api/reference/tax-class/{scheme_id}`) replaces only the tax class.

### 6.2 Rating, yield and maturity
- Rating text maps to the five buckets of section 3.2. Anything not recognised is `unrated`.
- Unrated is counted and shown ("Unrated: N% of the fund"), never silently zero. A debt file with no rating at all shows "These rows have no rating in the file" and `holdings_state: "no_ratings"`.
- Money-market paper (CP, CD, T-bill) has its own instrument kind and is no longer filed as cash. TREPS, repo, receivables and payables stay cash-like.

### 6.3 Source priority for fund-level debt numbers
For one scheme, month and metric the best source wins: `file_footer`, then `factsheet`, then `computed` (`upsert_debt_metric`, `metric_priority`). The page reads the newest month first, then source order, so a stray mid-month factsheet date cannot outrank that month's footer (`build_debt_profile`).

The metric names stored in `scheme_reported_valuation.metric` are: `portfolio_ytm`, `modified_duration`, `macaulay_duration`, `average_maturity`, `prc_rate_class` (1 to 3), `prc_credit_class` (1 to 3), `riskometer` (1 to 6). The PRC cell "B-II" becomes credit class 2, rate class 2 (`prc_cell_to_numbers`). Risk-class values describe the scheme's allowed limit, not what it holds today; the UI says so.

### 6.4 Computed fallback
`computed_debt_numbers()` (`analytics/debt_numbers.py`) computes value-weighted portfolio YTM and average maturity (years, maturity date minus the disclosure date, over 365) from the rows, only when rows with the field cover at least `debt.computed_min_coverage` of market value (default 0.6). Modified and Macaulay duration are never computed. Shown with the label "Computed". All arithmetic is `Decimal`.

### 6.5 Debt risk bands and Sharpe
- Debt volatility and max drawdown are banded Low, Typical or High against the fund's own debt type and plan type (Direct or Regular): below p33 is Low, up to and including p67 is Typical, above is High (`risk_bands.band_for`). No band without cutoffs.
- Cutoffs are hidden (`debt_thresholds` returns none) when the peer group has fewer than `debt.peer_min_funds` funds (default 6; 6 to 9 funds is a "small peer group").
- Sharpe and beta are hidden (`hidden_reason: "not_meaningful_for_type"`) for overnight, liquid and money-market funds. For other debt funds beta is replaced by modified duration; beta reason is `no_benchmark`.
- Sharpe uses the average 91-day T-bill yield over the window when at least 5 observations exist, else the configured fallback `risk_free_rate` (6.5 percent) labelled "Configured fallback".

### 6.6 Debt scenarios
- Rate shock: move percent = minus modified duration times the rate change in percentage points. Credit shock: minus duration times the spread widening for the rating bucket, weighted by the fund's rating mix (`analytics/debt_scenario.py`). Convexity is ignored; results are labelled estimates.
- Debt rows show only when the scenario has a rate change setting `scenario.<scenario_id>.rate_change_pp` and a spread setting `scenario.<scenario_id>.spread_pp.<bucket>` for all five buckets (approved, dated settings, family `scenario.`; role rules in `scenario_assumptions.py`; an Owner cannot seed unapproved drafts). The migrations do not seed these values; whether they are set on a given environment is unverified here.
- A debt fund with no modified duration is not guessed: it uses the scenario's bucket assumption and the row is marked `basis: "assumption_no_duration"`.
- Hypothetical scenarios are hidden (404 from `/scenarios/{id}/results`, absent from the list) unless the feature flag `scenario_hypotheticals` is on (default off, `config.py` `scenario_hypotheticals_enabled`).
- `rate_pp` accepts only 0.5, 1, 2 or -1 (HTTP 422 otherwise).
- Credit rows are grouped "AAA & sovereign", "AA", "A & below" (the last includes unrated) and are marked unavailable when any needed holdings file or duration is missing.

### 6.7 Family debt look-through
- Only funds classified as debt with a positive value count. Weighted YTM and duration weight by fund value and only over funds that have the number; coverage reports funds with the metric and the share of value they cover.
- "If rates rise 1%" = minus weighted duration divided by 100, times total debt value, in rupees (`rate_shock_1pct`).
- Maturity buckets in the family card use the medium-and-long ladder for every fund.

### 6.8 Debt file health alerts (`analytics/debt_file_alerts.py`)
- `DEBT_FILE_NO_RATING_COLUMN house=...`: a house that had ratings last month has none now. E-mailed by the job wrapper.
- Today page: lists every house whose newest debt batch has no ratings (works on a fund's first import).
- Footer gap: when more than half of a house's debt fund families have no footer, a per-house `DEBT_FOOTER_GAP` warning is logged (job record only, no e-mail). An e-mail line is raised only when a house that used to print footers stops (`DEBT_FOOTER_STOPPED`) or an unknown house shows the gap for the first time (`DEBT_FOOTER_FIRST_SEEN`), at most once per house per month. The registry flag `prints_debt_footer` (`portfolio_disclosure_resolvers.py`, seeded 9 Dec 2026 for 13 houses) wins over stored history when True.
- `TBILL_SERIES_STALE days=... series=...` (T-bill series older than `risk_free.max_age_days`).

### 6.9 Copy
Debt UI copy lives in `features/individual-fund/fundCopy.ts` (fund page), `features/mutual-funds/mfCopy.ts` (`DEBT_HOLDINGS_COPY`, `CLASSIFICATION_COPY`, `DEBT_TYPE_LABELS`, `YOUR_DEBT_COPY`), `lib/debtScenarioCopy.ts` and `admin/features/*/referenceCopy.ts`, `todayCopy.ts`. Backend sentences for state notes live in `fund_page/debt_copy.py`. Do not hard-code copy elsewhere.

## 7. Data

### 7.1 Tables and columns
| Table / column | Added by | Meaning |
|---|---|---|
| `scheme_holdings.rating_raw`, `rating_bucket`, `ytm` (Numeric 8,4), `maturity_date`, `instrument_kind` | 0070 | Per-bond facts; all nullable; equity rows leave them empty |
| `scheme_reported_valuation` check constraints | 0070 | `metric` now also allows portfolio_ytm, modified_duration, macaulay_duration, average_maturity, prc_rate_class, prc_credit_class, riskometer; `method` also allows file_footer, factsheet, computed. Downgrade refuses if such rows exist |
| `debt_peer_stats` (`debt_type`, `plan_type`, `metric` primary key; `p33`, `p67` Numeric 14,6; `funds`; `as_of`) | 0071 | Latest volatility and drawdown cutoffs per debt type and plan type |
| `fund_class_log` (`id`, `scheme_id`, `asset_class`, `debt_type`, `tax_class`, `source`, `seen_on`, `seen_at`; index on `scheme_id, seen_on`) | 0071 | Append-only class history; a row is added only when a fund's class changes |
| `transactiontype` enum value `tds`; `schemes.tax_class_override` | 0066 | TDS rows; per-scheme tax-class override |
| `benchmark_index_history` rows `tbill_91d` | no migration | 91-day T-bill yield in percent, return type PRICE, one row per auction |
| `benchmark_index_history` rows `peer_median:{category}:{plan}` | no migration | Peer-median level series, base 100, six decimals |
| `app_settings` keys `debt.peer_min_funds`, `debt.computed_min_coverage`, `debt.stale_nav_days`, `risk_free.series`, `risk_free.max_age_days`, family `classifier.override.`, family `scenario.` | no migration | Admin-editable, dated, approved settings (see `Docs/Configuration-Reference.md`) |

There is no stored asset class or debt type on `schemes`; classification is computed each time. Full schema: `Docs/PRDs/Database-Schema-Unifolio.md`.

### 7.2 API routes (all under the app's API prefix; see `Docs/API-Reference.md`)
| Route | Debt content |
|---|---|
| `GET /fund-page/{scheme_id}/portfolio-composition` | `kind`, `debt_profile` (values, `basis`, `as_of` per metric, `debt_type`), `allocation_rating`, `allocation_instrument`, `allocation_maturity`, `bond_top10`, `state_notes`, `holdings_state` |
| `GET /fund-page/{scheme_id}/performance` | `peer_median` (label, `fund_count`, `state` hidden, small or ok, `points`, `hidden_reason`) for debt funds |
| `GET /fund-page/{scheme_id}/risk` | debt bands, `modified_duration`, `debt_type`, `risk_free_*`, `hidden_reason` |
| `GET /fund-page/{scheme_id}/holdings` | holdings list (whether debt rows expose rating, yield and maturity here is unverified; the bond list is `bond_top10` on portfolio-composition) |
| `GET /analytics/{scope}` | `asset_allocation.debt` (`DebtLookThrough`: `by_type`, `by_rating`, `by_maturity`, `credit_funds`, weighted YTM and duration, coverage, `rate_shock_1pct`) |
| `GET /scenarios/{scenario_id}/results?rate_pp=&member_id=` | `debt_rows`, `debt_total`, `rate_change_pp`, `credit_rows` |
| `GET /admin/api/reference/{tab}` | tabs `classes_changed`, `class_overrides` |
| `PUT /admin/api/reference/tax-class/{scheme_id}` | tax-class override |
| `GET /admin/api/today` | debt contribution lines |

Holdings rows from the dashboard carry `debt_type`, `class_source`, `low_confidence` and lifecycle flags (`segregation`, `maturity_approximate`).

### 7.3 Computed numbers
Section 6.4. Footer and factsheet numbers keep their reported precision; computed numbers are quantised to four decimals.

### 7.4 Peer statistics
- `peer_median_levels()`: one Growth-option series per fund (IDCW and bonus series are left out), same category and plan type, only funds classified as debt. Each day's level moves by the median of the daily returns of funds that have prices on both consecutive days; a gap is neither zero nor a multi-day return.
- `compute_debt_thresholds()`: uses 3 years of NAVs per fund, needs at least 2 daily returns, volatility is sample standard deviation times the square root of 252, times 100; drawdown is the maximum drawdown as a positive number. The "p33" and "p67" columns hold the lower and upper third points of the min to max range of the group (`low + (high - low) / 3` and `2/3`). They are not statistical percentiles despite the column names.
- Peer group minimum: `debt.peer_min_funds` (default 6, range 1 to 1000). Fewer is hidden; 6 to 9 is "small". The same rule is shared with Explore and Scorer V2 (`services/explore/peer_rule.py`). Categories are never merged.

### 7.5 T-bill series
`services/analytics/tbill_series.py` reads RBI press releases of weekly 91-day auction results (`rbi_release_discovery.py` finds them; older price-only pages derive the yield from the weighted average price). History starts 2016. `tbill-series-daily` runs `scripts/tbill_backfill.py` from the previous month on every run. It needs Postgres. Settings: `risk_free.series` (default `tbill_91d`) and `risk_free.max_age_days` (default 10).

## 8. Background jobs (cron on the VM, India time; catalog in `backend/app/services/admin/job_catalog.py`)
| Job | Schedule | Script | What it does |
|---|---|---|---|
| `tbill-series-daily` | 06:10 daily | `scripts/jobs/tbill_series_daily.py` | Loads new RBI auctions; warns `TBILL_SERIES_STALE` |
| `classify-funds-daily` | 06:20 daily | `scripts/jobs/classify_funds_daily.py` | Appends to `fund_class_log` when a class changes; Postgres only |
| `peer-median-daily` | 06:25 daily | `scripts/jobs/peer_median_daily.py` | Rebuilds peer-median series and `debt_peer_stats`; Postgres only |
| `portfolio-disclosures-daily` | 05:45 on days 1 to 20 | `scripts/jobs/refresh_portfolio_disclosures_daily.py` | Reads fund-house monthly portfolio files, writes holdings, footer and computed numbers, raises debt file alerts |

Full list and alert handling: `Docs/Background-Jobs-Reference.md`.

## 9. Edge cases
- Fund with no holdings file (FMPs, ETFs, many fund-of-funds): the holdings card shows "We don't hold a portfolio file for this kind of fund yet."; the debt profile still shows factsheet numbers when present.
- Late month: file older than the previous month-end adds a `file_late` note naming the house and the file date.
- Sum of rows outside the accepted band or unreconciled to the declared total: batch is `FAILED`, consumers read `WRITTEN` batches only.
- A file with a Wayback copy or a house that moves its link: handled by the resolver registry; failures show as job attention, not wrong numbers.
- Maturity ladder: overnight, liquid and money-market funds use day buckets (under 30, 30 to 91, over 91); all other debt uses year buckets (under 1, 1 to 3, 3 to 5, 5 to 10, over 10); cash and TREPS and "Date not given" are separate rows.
- Hybrid and arbitrage funds with a debt sleeve get a debt look-through; arbitrage has its own class in the classifier and a user toggle moves it between slices; the toggle wording and default differ between `CLASSIFICATION_COPY` and `AssetAllocationSection.tsx` (see Open questions; the default direction is unverified).
- Funds with unknown plan type have no peer group and no band.
- A pocket whose NAV is missing on the segregation date keeps the older zero-cost rule and is marked approximate; if the pocket NAV is zero the whole cost stays with the main fund.
- Stale T-bill series: Sharpe falls back or uses the old average; `risk_free_month_end_mean` returns none when the newest point is older than the limit.
- Class overrides with an `until` date in the past are ignored.

## 10. Non-functional notes
- Money, yields, durations and weights are `Decimal`, never float. API sends them as strings.
- Classification is deterministic and has no network calls; the whole AMFI universe is classified in a nightly job.
- Peer and class jobs require Postgres and refuse to run on SQLite.
- Scenario hypotheticals are off by default for release safety.
- No PAN or personal data is read or stored by any debt data job; the inputs are public fund-house files, factsheets and RBI pages.
- Fund-house sites that firewall the VM address (known: Groww, Angel One, Bajaj Finserv, WhiteOak, Trust at the 10 Dec record) leave those funds without a current file.

## 11. Code map
| Area | Path |
|---|---|
| Classifier | `backend/app/services/fund_classification.py`, `backend/app/services/classifier_overrides.py` |
| Debt parsing and writing | `backend/app/services/analytics/portfolio_disclosure_parsing.py`, `portfolio_disclosure_writer.py`, `debt_instruments.py`, `debt_ratings.py`, `debt_numbers.py`, `fund_debt_layouts.py`, `amfi_factsheet_client.py` |
| Debt alerts | `backend/app/services/analytics/debt_file_alerts.py`, `backend/app/services/admin/today_debt.py` |
| Fund page | `backend/app/services/fund_page/debt_composition.py`, `debt_copy.py`, `composition.py`, `risk.py`, `risk_bands.py`, `performance.py`, `schemas.py`; routes `backend/app/api/fund_page.py` |
| Family look-through | `backend/app/services/analytics/asset_allocation_lookthrough.py`, `schemas.py` |
| Scenarios | `backend/app/services/analytics/debt_scenario.py`, `scenario_engine.py`, `scenario_assumptions.py`, `scenario_flags.py`; route `backend/app/api/scenarios.py` |
| Peer statistics | `backend/app/services/analytics/peer_median.py`, `backend/app/services/explore/peer_rule.py`, `backend/scripts/jobs/peer_median_daily.py` |
| T-bill | `backend/app/services/analytics/tbill_series.py`, `rbi_release_discovery.py`, `risk_free.py`, `backend/scripts/jobs/tbill_series_daily.py`, `backend/scripts/tbill_backfill.py` |
| Class history | `backend/app/models/reference.py` (`DebtPeerStats`, `FundClassLog`), `backend/scripts/jobs/classify_funds_daily.py` |
| Special cases | `backend/app/services/fund_status.py`, `segregation.py`, `lot_rules.py`, `dashboard/holdings.py`, `tax/lots.py`, `tax/classes.py`, `import_/parser.py` |
| Migrations | `backend/alembic/versions/0066_tax_tables.py`, `0070_debt_p1_columns.py`, `0071_debt_p3_peer_stats_class_log.py` |
| Frontend fund page | `frontend/src/features/individual-fund/overview/` (Debt*, CreditQualityBar, MaturityLadder, TopHoldings, FundAllocation, RiskMetrics, PerformanceChart, NotScoredCard), `OverviewPage.tsx`, `fundCopy.ts` |
| Frontend family | `frontend/src/features/mutual-funds/allocation/DebtCard.tsx`, `DebtDrill.tsx`; `overview/HoldingsTable.tsx`, `ClosedHoldings.tsx`, `SidePocketDrawer.tsx`, `NotCountedBanner.tsx`; `mfCopy.ts` |
| Frontend scenarios | `frontend/src/components/DebtScenarioCards.tsx`, `features/planning/`, `features/scenarios/`, `lib/debtScenarioCopy.ts` |
| Admin | `frontend/src/admin/features/reference/`, `frontend/src/admin/features/today/` |

## 12. Test coverage pointers
Backend (`backend/tests/`): `services/analytics/test_debt_instruments.py`, `test_debt_ratings.py`, `test_debt_numbers.py`, `test_debt_scenario.py`, `test_debt_lookthrough.py`, `test_debt_file_alerts.py`, `test_debt_g1_metrics.py`, `test_debt_threshold_reader.py`, `test_peer_median.py`, `test_fund_debt_layouts.py`; `services/fund_page/test_debt_composition.py`, `test_debt_risk.py`, `test_debt_g1_no_file.py`, `test_debt_g1_reasons.py`; `services/admin/test_today_debt.py`; `services/test_classifier_overrides.py`; `services/dashboard/test_debt_closed_holdings.py`; `core/test_debt_holdings_state.py`; `services/tax/test_tax_class_debt.py`; Postgres only: `functional_postgres/test_debt_p1_columns_pg.py`, `test_debt_p3_migration.py`; shared fixture `api/debt_fixture.py`.
Frontend: `features/individual-fund/overview/*debt*.test.tsx`, `OverviewPage.debt.test.tsx`, `api.debt.test.ts`; `features/mutual-funds/allocation/DebtCard.test.tsx`, `DebtDrill.test.tsx`; `overview/HoldingsTable.debt.test.tsx`; `features/planning/api.debt.test.ts`; admin `ReferencePage.debt-p3.test.tsx`, `TodayPage.debt-p3.test.tsx`.
Strategy and how to run: `Docs/Testing-Strategy.md`.

## 13. Open questions
1. Scenario assumptions: the rate change and five spread values per scenario are settings that need owner and CA approval; the migrations do not seed them. Confirm they are set and approved before the hypothetical scenarios are turned on.
2. "Approximate" label for opening-balance lots shows in three places only; the 4 Dec audit (`Docs/orchestration/debt-p5-approximate-audit.md`) listed further screens and a missing backend flag on realised rows. Whether all were closed is unverified here.
3. `debt_peer_stats.p33` and `p67` are thirds of the min to max range, not percentiles. Keep the names, rename, or change to true percentiles? (Plan Q14 wording was "thirds of the spread".)
4. Arbitrage toggle wording and direction differ between `CLASSIFICATION_COPY` (Holdings, "Show arbitrage as disclosed equity") and `AssetAllocationSection.tsx` ("Treat arbitrage funds as cash"). Confirm which screen owns which wording.
5. Which houses print a debt footer is known for 13 houses only; others are unknown until checked.
6. Long-term source for fund-house portfolio files blocked from the VM address (ask the houses, hand import, or licensed data) is undecided.
7. A debt score is parked until after Scorer V2; no date.
