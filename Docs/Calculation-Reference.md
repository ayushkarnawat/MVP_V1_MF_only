# Calculation Reference (every financial formula, as built)

**Status:** Current
**Last verified against code:** 2026-12-18 (`36a7d8f1`, tag `qa-fixes-rc2`, Alembic 0099)
**Owner lane:** L5b (analytics, holdings dashboard, fund page, Fund Scorer V2)
**Companion documents:** `Docs/PRDs/PRD-03-Main-Dashboard.md`, `PRD-04-MF-Analytics-Dashboard.md`,
`PRD-06-Mutual-Funds-Page-Redesign.md`, `PRD-11-Fund-Scorer-V2.md`, `Docs/PRDs/Database-Schema-Unifolio.md`.

This is the single place that states how each number on the mutual fund screens is worked out. Every
formula below was read from the code, not from an older document. File paths are relative to `backend/`
unless they start with `frontend/`. Where the code and an older document disagree, the code is described here.

## 0. Ground rules that apply to every formula

| Rule | Detail | Where |
|---|---|---|
| Money is `Decimal`, never float | All sums, products and divisions on money, units, NAV and rates use `decimal.Decimal`. Only the final JSON string is produced at the edge. | whole backend |
| Decimal precision | XIRR (fast path and bisection) works at 18 significant digits; the Scorer V2 metric library works at 50 digits inside a private context. | `app/services/analytics/xirr_fast.py`, `app/services/metrics/library.py` |
| Fixed places | Units 3 d.p., amounts 2 d.p., NAV 4 d.p., all `ROUND_HALF_UP`. | `app/core/decimal_utils.py` |
| Rounding at boundaries | A fund's value is rounded to the paisa, then rounded values are summed, so tiles, tables and totals agree to the paisa. | `app/services/dashboard/portfolio_summary.py`, `portfolio_insights.py` |
| Folio split of a paisa | When one fund is held in several folios, the rounded total is shared by floor to the paisa plus the leftover paise given to the largest fractional remainders. | `_allocate_paisa` in `app/services/dashboard/holdings.py` |
| Percent text | Rates are returned as plain decimal strings (`format(x, "f")`), never `1E+3` style. A `0` XIRR is returned as `"0"`. | `xirr_string` in `app/services/dashboard/xirr.py` |
| "Today" is India time | Date logic that must match the Indian calendar uses IST (`today_ist`, `ist_today`, `get_now_ist`). A UTC host is a day behind between 00:00 and 05:30 IST. | `app/services/dashboard/held_nav_refresh.py`, `analytics/benchmark_windows.py` |
| Unpriced funds | A held fund with no usable price is left out of every value, share, XIRR and count, and is named in a "not counted" list. It is never counted as zero. | `HoldingRow.nav_unavailable`, `not_counted_funds` in `app/services/dashboard/schemas.py` |

## 1. Lot rules (how units and cost are tracked)

Source of truth: `app/services/lot_rules.py`. Holdings, the CAS opening-balance cost and the parse-time
cost of a unit conversion all replay through the same rules.

| Transaction type | Effect on lots |
|---|---|
| `PURCHASE`, `PURCHASE_SIP`, `SWITCH_IN`, `DIVIDEND_REINVEST`, `OPENING_BALANCE` | Adds a lot (units, cost per unit). |
| `GIFT_IN` | Adds a lot priced at NAV on the gift date. |
| `BONUS`, `SEGREGATION` | Adds a lot at zero cost (the row NAV is 0). |
| `REDEMPTION`, `SWITCH_OUT` | Removes units first-in-first-out (FIFO) and realises a gain. |
| `GIFT_OUT` | Removes units FIFO, no realised gain. |
| `REVERSAL` (a bounced SIP) | Cancels the most recent earlier lot that has exactly its units; if none matches, takes that many units from the newest lots. Returns nothing sold. |
| Other types | Do not touch lots. |

- **Same-day order:** purchases (adding types) sort before sales/consuming types on the same date
  (`LOT_CONSUMING_TYPES`), so a statement-start-day redemption finds its lot.
- **Cost per unit:** the row NAV, or `(amount + stamp duty) / units` when stamp duty was charged, so cost equals the
  CAS cost column (`cost_per_unit`). An exact quotient that prints in exponent form (`5E+1`) is normalised to a whole number.
- **Money that moved:** `paid_amount = amount + stamp_duty` (`paid_amount`).
- **Mutual fund stamp duty:** a 0.005 percent duty is taken from each instalment from 1 July 2020, which is why one SIP's amount shifts
  slightly (53,712.50 becomes 53,709.81). The SIP detector treats amounts within 0.01 percent (at least Rs 0.05) as one SIP (`_same_sip`, `app/services/dashboard/sip.py`).
- **Opening lots:** a CAS opening balance (`origin = CAS_OPENING`) is dated at the statement start, not at the true purchase date (`is_opening_lot`). A manual opening balance keeps its user-entered date and is a real flow.
- **Segregated portfolios (side pockets):** parent lots are scaled by the same ratio and the last lot absorbs the Decimal residue (`split_segregated_lots`).
- **Property stamp duty (real estate, separate from the above):** see section 18.

## 2. Holdings dashboard figures

Source: `compute_holdings` in `app/services/dashboard/holdings.py`.

| Figure | Formula |
|---|---|
| Units held | Sum over the member's folios of FIFO units remaining. A scheme with zero units is dropped from "held" (it shows in sold funds). |
| Amount invested (cost basis) | Sum of remaining lot cost (units x cost per unit). |
| Average NAV | `amount_invested / units_held`. |
| Current value | `units_held x current NAV`. |
| Unrealised gain | `current_value - amount_invested`. |
| Realised gain | Sum of FIFO gains from `REDEMPTION` and `SWITCH_OUT` rows. |
| Total profit | `realised + unrealised`. |
| Today's gain | `(current NAV - previous NAV) x units_held`. Zero for a scheme whose price comes only from the statement (`SchemeSource.CAS_ONLY`), because statement prices are weeks apart. The previous NAV is the one before `current_nav_date`; if none exists it equals the current NAV. |
| Stale price flag | `stale_nav = current_nav_date < today_ist - 4 days`. |
| Status | One of `held`, `matured`, `wound_up`, `side_pocket`, `no_price` from `app/services/fund_status.py`. Wound up when the last NAV is 0, the name says wound up, or the scheme is one of the six frozen Franklin funds. A close-ended fund with no price for more than `debt.stale_nav_days` (default 30) is `no_price`. A fixed-maturity fund held at zero units past its maturity date is `matured`. |
| Holdings cache | Per (member set, IST date, scheme filter, flags) for 15 minutes, evicted when an import or a newer-NAV prefetch bumps the member's generation. |

### 2.1 Portfolio summary tiles
`app/services/dashboard/portfolio_summary.py`: totals are sums of paisa-rounded per-fund values over priced funds only.
`unrealized_pct = unrealized_gain / total_invested x 100` quantised to 4 d.p. (None when invested is 0). `today_pct` comes from the movers calculation shared with Home (`app/services/home/movers.py`). A negative zero is printed as zero (`zero_unsigned`).

### 2.2 Allocation (dashboard)
`app/services/dashboard/allocation.py`: groups priced holdings by asset class and by fund house. Percentage = `value / total x 100`, quantised to 0.01 with the Decimal context's default rounding (half-even). Funds without a price are counted in `nav_unavailable_count`.
The Portfolio page's wealth-style allocation (equity, debt, gold, real estate and other buckets) is built in `app/services/dashboard/instrument_allocation.py` and `household_wealth.py` (owned by the Home and Portfolio documents).

### 2.3 Portfolio insights ("Quick Insights")
`app/services/dashboard/portfolio_insights.py`: largest holding (ties broken by name, then scheme id), number of funds and fund houses, Direct/Regular/Unclassified split (always adds to the total), largest fund house, active SIP count and monthly total. A SIP row with `series_count = N` counts as N parallel SIPs and contributes `amount x N`. Percentages are clamped to 0..100 and quantised to 4 d.p. half-up.

### 2.4 Cash flow
`app/services/dashboard/cash_flow.py`: debit types are `PURCHASE`, `PURCHASE_SIP`, `OPENING_BALANCE`; credit types are `REDEMPTION`, `DIVIDEND_PAYOUT`, `REVERSAL`. Amounts are `paid_amount`. Switches, STT, stamp-duty rows, misc and segregation rows are not cash and are excluded. Gifts are not cash and are excluded.

### 2.5 SIP detection
`app/services/dashboard/sip.py`:
1. Take every `PURCHASE_SIP` row of a folio; cluster amounts that are the same SIP (`_same_sip`, see section 1).
2. One series per cluster: latest amount, last date, first date, `parallel` = the largest number of instalments in any calendar month (twin SIPs of the same amount stay parallel).
3. **Active** when the folio still holds units **and** the series has missed at most 3 instalments. Missed = whole calendar months between the last instalment and the reference date, minus one. The reference date is the folio's latest confirmed statement end, falling back to today (IST).
4. Next due date = the series day-of-month on or after today, clamped to the month length.
5. The monthly view projects an instalment for any month on the schedule that was not actually paid.

### 2.6 Month-end snapshots (History)
`app/services/dashboard/snapshots.py`: for each completed month end, value = units held on that date (one FIFO replay) x the last NAV on or before that date. Cost is the FIFO cost of those units. A month where any held fund has no price is stored as `is_partial` with the missing scheme ids. Snapshots are rebuilt when the data version (latest confirmed import time) moves, when the newest stored month is older than the last completed month end, or when any month is partial. Table: `portfolio_snapshots`.

### 2.7 Distributor comparison
`app/services/dashboard/distributor_comparison.py`: groups each priced, still-held folio by its ARN code (or by the Direct bucket when there is no ARN), then by scheme and member. Per row: units, average NAV, invested, value, realised, unrealised and total profit, all from the same FIFO state as the holdings table. **Annual TER saving** is shown only when every folio of that scheme is Direct: `sibling Regular TER - own Direct TER` (percentage points) when the Regular sibling (same AMC and base name, first by AMFI code) has a higher latest TER. ARN names are resolved on demand from AMFI's distributor search and cached in `arn_directory` (`app/services/dashboard/arn_lookup.py`); if the lookup has not resolved, the raw ARN is shown. The result is cached for 15 minutes and rejected when the holdings generation has moved.

## 3. XIRR

### 3.1 The solver
`xirr(cash_flows)` in `app/services/analytics/xirr.py`. A flow list is `(date, signed amount)` pairs: negative money out, positive money in.

1. Return `None` unless there are at least two flows with at least one outflow and one inflow.
2. Time `t = days since the earliest flow / 365`.
3. Newton-Raphson on `f(r) = sum(amount / (1 + r)^t)` starting from 0.1, tolerance `1e-7`, at most 100 iterations. If `1 + r <= 0`, the derivative is 0, the step overflows or it does not converge, fall back to bisection.
4. **Bisection fallback** (`xirr_bisect`, `xirr_fast.py`): searches `x = ln(1 + r)` over `[-20, 14]` (rates from -99.9999998 percent to about +1.2 million), a coarse grid of 0.25 to find sign changes, then bisection to width `1e-12`. If several roots exist the bracket nearest a rate of 0 wins. Returns `None` when there is no sign change in range. Flows that net to zero on one day return 0.
5. When Newton converges, the result is exactly the original Newton result (no behaviour change for any rate computable before the fallback was added).

### 3.2 The fast path
`xirr_fast` in `app/services/analytics/xirr_fast.py` is the same idea inside an 18-digit context using `exp`/`ln` instead of `**`. It is used where many windows are solved (benchmark window matrix, audited index replay). Same bisection fallback. Independent reference implementation for tests: `tests/services/analytics/xirr_reference/independent_xirr.py`.

### 3.3 What counts as a flow (portfolio XIRR)
`app/services/dashboard/xirr.py`:

| Flow | Sign | Notes |
|---|---|---|
| `PURCHASE`, `PURCHASE_SIP`, `OPENING_BALANCE`, `GIFT_IN` | out (negative) | Amount is `paid_amount` (with stamp duty). A gift received is money put in at its value. |
| `REDEMPTION`, `DIVIDEND_PAYOUT`, `REVERSAL`, `GIFT_OUT` | in (positive) | A gift given is money taken out. |
| `TDS` | netted | A TDS row is netted into the same-folio, same-date `DIVIDEND_PAYOUT` (recorded gross). A TDS with no payout contributes no flow (`net_signed_flows`). |
| `SWITCH_IN`, `SWITCH_OUT` | per-fund only | In portfolio-level and broad-market roll-ups switches are intra-portfolio and excluded. Per-fund XIRR and the "current holdings" XIRR treat `SWITCH_IN` as an outflow and `SWITCH_OUT` as an inflow. |
| Closing value | in | Today's total current value of priced holdings, dated at the **latest holding price date** (`latest_holding_price_date`), falling back to today. |

Two portfolio figures are produced (`calculate_dashboard_xirr`):
- **Lifetime XIRR:** all flows of all priced schemes, including funds since sold.
- **Current-holdings XIRR:** only schemes still held (units not zero), with `SWITCH_IN` as an outflow.

Unpriced schemes are removed from both the flows and the closing value.

### 3.4 Display fields (`portfolio_xirr_display`)
Owner decision 24 Nov 2026: XIRR always leads; the caution only warns about interpretation.
- `age` = days from the earliest flow to the closing date.
- If every flow is on the closing date: the raw rate is shown only if the flows do not sum to zero.
- `basis = "annualised"` when `age >= 365` and a rate exists; `"since_purchase"` when `age < 365` (kept for older front-end bundles; new screens do not read it).
- `since_purchase_return = received / paid - 1` (money received including closing value over money paid), normalised without trailing zeros.
- `caution = "young"` when `age < 365` and a rate exists; `"single_transaction"` when `age >= 365` and there is exactly one outflow among the flows before the closing value.

### 3.5 The opening-balance disclaimer (Root Cause B)
`_build_disclaimer` in `app/services/dashboard/xirr.py`. A CAS opening balance is dated at the statement start, which can inflate XIRR. The disclaimer fires only when **all** are true:
1. The rate exceeds the sanity ceiling `_XIRR_SANITY_CEILING = 0.35` (35 percent).
2. There is opening-lot cost in scope (`opening_cost > 0`) and total cost `> 0`.
3. Recomputing XIRR without the undated opening lineage (opening cost dropped, the part of any sale that FIFO took from the opening lot scaled out by `dated_share = 1 - opening share`, and the terminal value reduced by the opening share of remaining units) gives a rate at or below 0.35 (or nothing to compute).

It reports `alt_xirr` (that alternative rate, or `None`) and `opening_cost_share = opening_cost / total_cost`. The 0.35 ceiling is a judgement constant calibrated on a synthetic scenario grid and one real file; re-tune by re-running the grid, not by deriving it. A parked owner decision (opening-cost convention for a partly sold opening lot, 3 of 88 synthetic gate runs) is in `Docs/investigations/2026-11-03-p20-opening-cost-convention-gate-failure.md`.

### 3.6 Per-fund XIRR on the holdings table
Per-fund XIRR in the consolidated (family) table is read from the **stored `benchmark_funds` analytics section**, not solved per request (`get_aggregate_holdings`, `app/services/dashboard/aggregate.py`; `consolidate_holdings`). Member-level rates are shown only when the household has at most four members. A raw `"0"` rate with no basis is treated as indeterminate and shown as a dash.

### 3.7 Fund-page XIRR
`app/services/fund_page/returns.py` (`current_returns`): for windows 1Y, 3Y, 5Y and since first investment, the fund's XIRR over `(start, end]` where the window's opening position (units held at `start` x NAV at `start`) is the first outflow, flows in the window follow (switch-in as outflow), and the closing value is the current value at the latest holding price date. A window that starts before the first investment is unavailable. The benchmark comparison replays the same flows against the benchmark's total return index (TRI): purchases buy index units at the level on or before the flow date, sales sell units, terminal value `units x closing level`.

## 4. Returns windows

| Where | Rule | File |
|---|---|---|
| Fund page "since inception" table | Columns 1M, 3M, 6M, 1Y, 3Y, 5Y, since inception. Window start = the date `N` months before the latest NAV date, day clamped to month length (`months_back`). A window starting before the fund's first NAV is empty. 1M, 3M, 6M and 1Y are **absolute** `(end/start - 1) x 100`; 3Y, 5Y and since inception (when longer than 365 days) are **annualised** `(end/start)^(365/days) - 1`. The start NAV is the last NAV on or before the start date. | `fund_page/returns.py`, `fund_page/performance.py` |
| Fund page performance chart | Rebased percentage `(value / first value - 1) x 100`. Periods 1M, 3M, 6M, 1Y use daily points; longer periods use the last NAV of each ISO week (first and last point always kept). At most 260 points (evenly thinned). | `fund_page/performance.py` |
| Peer category returns | Same columns; category value is the **AUM-weighted average** of the peer pool's returns (section 8). | `fund_page/peers.py` |
| Rolling returns (fund page) | 1, 3 or 5 year windows; one value per month-end boundary, annualised for windows over one year. | `fund_page/peers.py` |
| Period and calendar-year bars | Absolute returns between period or calendar-year boundaries for the fund, the peer median and the benchmark. | `fund_page/peers.py` |
| Category average comparison (analytics) | 1Y, 3Y, 5Y CAGR `(end/start)^(1/years) - 1` using the last NAV on or before each date. Blended figure = 0.4 x 3Y + 0.6 x 5Y when 5Y exists, otherwise 3Y alone. | `analytics/category_ranking.py` |
| Benchmark windows (analytics) | See section 7.2. | `analytics/benchmark_windows.py` |

## 5. Risk metrics (fund page)

Source: `app/services/fund_page/risk.py`. A fund needs more than 365 days of NAV history. Window = the last 3 years, or the fund's whole life if shorter (`life_window`). Not available for a fund with no AMFI code or no history.

| Metric | Formula |
|---|---|
| Daily returns | `nav_t / nav_(t-1) - 1` between consecutive NAV rows (skips a zero previous NAV). |
| Volatility (percent) | Sample standard deviation (n - 1) of daily returns x sqrt(252) x 100. |
| Max drawdown (percent) | Worst `(value / running peak - 1) x 100`, zero or negative. |
| CAGR | `(last / first)^(365 / days) - 1` over the window. |
| Sharpe | `(CAGR - risk-free rate) / annualised volatility fraction`; `None` if volatility is 0. |
| Risk-free rate | Mean of stored 91-day T-bill yields (percent, stored in `benchmark_index_history`, series key setting `risk_free.series`, default `tbill_91d`) over the window; if fewer than 5 observations, the configured fallback `RISK_FREE_RATE` (default 6.5 percent) is used and labelled as a fallback. `app/services/analytics/risk_free.py`, `app/config.py`. |
| Beta | `covariance(fund, benchmark) / variance(benchmark)` on daily returns of the dates both series share; needs at least 120 shared dates. Benchmark = the fund's chosen benchmark TRI (section 7.1). Debt funds have no beta. |
| Modified duration (debt funds) | From the debt composition profile (`fund_page/debt_composition.py`). |
| Hidden metrics | Sharpe and beta are hidden (`not_meaningful_for_type`) for overnight/liquid and money-market debt funds. |

**Bands** (`fund_page/risk_bands.py`), equity funds:

| Metric | Low / good | Middle | High / weak |
|---|---|---|---|
| Volatility | below 12 = Low | 12 to 18 = Moderate | above 18 = High |
| Max drawdown | above -15 = Low | -15 to -30 = Moderate | below -30 = High |
| Sharpe | above 1.0 = Good | 0.5 to 1.0 = Fair | below 0.5 = Weak |
| Beta | up to 0.95 = Lower risk | 0.95 to 1.05 = Market-like | above 1.05 = Higher risk |

Debt funds are banded only for volatility and max drawdown, by the 33rd and 67th percentile of the fund's own debt type and plan (`debt_peer_stats`, built by `analytics/peer_median.py`; hidden when the peer group is smaller than `debt.peer_min_funds`, default 6).

**Risk and consistency helpers** in `app/services/analytics/risk_metrics.py` (downside deviation with MAR 0, rolling 12-month return, category median hit rate) are the retired Scorer V1's inputs. They remain in code and are still used for data-availability checks in `fund_page/blended_returns.py`; they no longer produce any score.

## 6. Rankings

### 6.1 Performance ranking (the only fund ranking left in analytics)
`app/services/analytics/performance_ranking.py`. Rank of each held fund by 1Y, 3Y and 5Y return **within its own category and plan type** (Direct with Direct, Regular with Regular).
- Pool: one **Growth** series per fund (payout options excluded); index funds and ETFs are never ranked (`index_fund_not_ranked`); a fund with no Growth series shows `no_growth_series_not_ranked`; an unknown plan type is not ranked.
- Each period ranks only funds that have a return for that period; funds with no return do not enter the denominator, zero returns do.
- **Standard competition rank:** `1 + number of pool funds with a strictly larger return` (so 1, 2, 2, 4).
- Output per period: rank, total, status (`ranked`, `not_enough_history`, `not_ranked_index_fund`). The composite score and its weights were deleted in 2026 (migration 0048) and the stored V1 fund scores in migration 0097.

### 6.2 Category average comparison
`app/services/analytics/category_ranking.py`. For each held fund: its 1Y, 3Y, 5Y returns against the category-and-plan average.
- **Weighting:** average assets under management (AAUM) from `scheme_aaum` (latest period per scheme). Each period's average includes only funds with a return for that period. A fund with no usable size is left out of the weighted figure and counted in `funds_without_size`. If no fund in the pool has a size, the plain mean is shown and flagged `weighting = "equal"`.
- A category pool smaller than 5 funds is flagged `thin_category` (never excluded).
- A fund with no category: `category_unavailable`; a fund with under 3 years of history: `insufficient_history`.
- Category names are merged at read time (`canonical_category`) because AMFI spells some categories several ways.

### 6.3 Scorer V2 ranks
Standard competition rank by published score within the peer group (`app/services/explore/score_math.py: rank_scores`). Full definition in section 13 and `PRD-11-Fund-Scorer-V2.md`.

## 7. Benchmarks

### 7.1 Which benchmark a fund gets (three separate rules exist)

| Use | Rule | File |
|---|---|---|
| **Fund page, Explore, declared-benchmark comparison** | `choose_benchmark`, in order: (1) **factsheet**: the index the fund's factsheet names, if we hold it (an index fund's tracked index wins; a proxy match from a different provider is shown as "closest"); (2) **closest**: a published sub- or super-index of the same family we hold (`CLOSEST_INDEX` rows; never another asset class); (3) **category**: the category's standard index (`CATEGORY_INDEX` table, first match wins, with a guard that the fund's underlying asset class fits); (4) **none**: "No benchmark", or "As printed in the fund house's factsheet" if the factsheet names a benchmark and prints returns. Labels: "From the fund's factsheet", "Closest index we hold", "Chosen by the fund's category", "No benchmark". Owner decision 2 Nov 2026. | `analytics/benchmark_selection.py`, `fund_page/benchmark_select.py` |
| **Per-fund and portfolio comparison in the analytics `benchmark_funds` section** | Fixed fold into the four legacy indices (`_benchmark_index_for_category`): name has both "large" and "mid" = Nifty LargeMidcap 250; "large" = **Nifty 50**; "mid" = Nifty Midcap 150; anything else, including debt and hybrid, = Nifty 500. The declared-benchmark comparison (rule 1) is added beside it. | `analytics/benchmark.py` |
| **Scorer V2** | Fixed per category, never the factsheet benchmark: Large Cap = Nifty 100 TRI; Large & Mid = LargeMidcap 250; Mid = Midcap 150; Small = Smallcap 250; Multi Cap = Nifty 500 Multicap 50:25:25; Flexi, Focused, ELSS, Value, Contra, Dividend Yield = Nifty 500. | `explore/benchmarks.py` (`CATEGORY_BENCHMARK`) |

Note the Large Cap difference: the analytics section compares a Large Cap fund with Nifty 50, the fund page category fallback and the scorer use Nifty 100. Logged as a conflict in `Docs/doc-refresh/L5b-report.md`.

Index registry: `analytics/benchmark_registry.py` (exact NSE names; 79 registered indices after the 3 Nov 2026 additions per `decisions.md`; verified by file, not counted again here), history in `benchmark_index_history` (series types `PRICE`, `TRI`, `PE`, `PB`). Index data is loaded by the `benchmark-daily` job (`scripts/jobs/refresh_benchmark_daily.py`).

### 7.2 Portfolio vs benchmark XIRR
`analytics/benchmark.py`, `analytics/benchmark_windows.py`.
- **Replay:** each real transaction is replayed against the index. A purchase buys `amount / index level on the date` index units; a redemption or payout sells that many units. Cash-flow dates and amounts equal the real ones; only the terminal value differs: `net units x index level at the portfolio's price date`. Levels use **total return** indices (TRI) so reinvested dividends are matched with a fund NAV (decided 9 Oct 2026). A transaction with no index level on or before its date is skipped (legacy path) or makes the strict replay unavailable (audited path).
- **Windows 1Y, 3Y, 5Y, SI:** the opening value comes from month-end snapshots, so the start is a **month end**: the month end N years before the last completed month end (`window_start`). A "1Y" window is therefore 12 to 13 months long (389 days on 24 Oct 2026). The real start date is returned and shown beside the label. "SI" starts at the first transaction.
- A transaction dated on the start is part of the opening value, never also a flow.
- **A window is unavailable** (every rate empty) when a member who held at the start has no complete snapshot there, or when a CAS opening-balance row falls inside the window (it would be counted as new money). "SI" still includes it.
- **Audited index replay** (`audited_index_replay`): strict. Any missing index level, an invalid opening value, or a sale larger than the units the index replay holds (beyond a 1e-9 dust) makes the rate unavailable with a plain reason, instead of a meaningless number. `IndexLevels.on_or_before` accepts a level at most 10 days old.
- The four legacy indices (Nifty 50, 500, LargeMidcap 250, Midcap 150) feed the stored payload shape that older screens and the PDF read; the registry-wide list drives the Performance page's benchmark chips.

## 8. Category and peer pools

- Peer pool of a fund = every scheme with the same canonical category and plan type, one **Growth** series per fund (`scheme_universe.get_category_peers`; payout/bonus options excluded; scheme master from AMFI `NAVAll.txt`).
- Peer category average on the fund page = AAUM-weighted average of members' period returns (`peers.py` using `_aum_weighted_average`).
- Peer median levels and debt cutoffs: `analytics/peer_median.py` (`peer_group_state`: below minimum = hidden, below 10 = small, otherwise ok).
- Risk-return scatter: each peer's 3-year CAGR (x 100) against annualised volatility (sample std of daily returns x sqrt(252) x 100), plus the peer median volatility.
- Caches: category series and returns are kept in an in-process TTL cache (15 minutes for the analytics loader; the fund page `PeerCache` keeps results for 6 hours within the same IST day).

## 9. Valuation (P/E and P/B)

`app/services/analytics/valuation.py`. Portfolio P/E and P/B are **harmonic** ratios over look-through equity exposure.
- For a set of stock rows with exposure values `w_i` and ratios `r_i`: `ratio = (sum of w_i over stocks with a usable ratio) / (sum of w_i / r_i)`. A usable ratio is finite and greater than zero (loss-making stocks have no P/E).
- **Coverage rule (owner decision 2 Nov 2026):** a ratio is shown only when at least **60 percent** of the equity (by value) has a usable ratio (`VALUATION_MIN_COVERAGE = 0.60`). Below that, the ratio is withheld with a plain reason.
- **Fund level:** a fresh factsheet figure (reference period within 75 days before the NAV date, finite and positive) wins; otherwise the figure computed from holdings. Forward P/E from a factsheet counts toward the portfolio only when a computed trailing figure exists.
- **Portfolio level:** each fund's ratio is weighted by that fund's equity rupees; availability is `fund_coverage_pct` = equity value in funds with a usable figure / total equity. Shown only at or above 60 percent. Also withheld when look-through headline coverage is under 50 percent (`hide_headlines`).
- Index comparison: Nifty 50 and Nifty 500 P/E and P/B (latest stored on or before the NAV date); delta = `(portfolio ratio / index ratio - 1) x 100` to 6 d.p.
- Withheld-reason percentages are rounded **down** (`ROUND_DOWN`) so a message never reads "60 percent available, 60 percent needed".

## 10. Overlap and look-through

### 10.1 The look-through table
`app/services/analytics/lookthrough.py`.
1. Per scheme, value = sum of its priced holdings. For each scheme, take the **newest written disclosure batch whose as-of date is not after that scheme's own NAV date** (a stale NAV never admits a later disclosure).
2. Each disclosed line's rupee exposure = `scheme value x pct_to_nav / 100`.
3. Derivative and "other" lines are excluded everywhere (`excluded_share`); lines that are not equity and not excluded form `non_equity_share`.
4. Lines are grouped by ISIN (a line with no ISIN is its own instrument), exposure summed, with a per-fund contribution list.
5. `exposure_pct = exposure / total portfolio value x 100`.
6. **Coverage:** `covered_value_pct` = value of schemes with a usable disclosure / total. Below **50 percent** (`HEADLINE_MIN_COVERAGE`), `hide_headlines` is set and headline ratios are withheld.
7. Age tags: a disclosure more than 60 days older than the NAV date is `older_than_60_days`, except a half-yearly filer (cadence from the AMC resolver table) whose latest completed reporting period (30 Sep or 31 Mar) is present, which is `on_cycle`.
8. A fund is "not published yet" (AMC publishes but no batch) or "not available from AMC" (no resolver, or a manual-import AMC with no history).
9. The stock list is capped at 100 rows for the stored payload; totals always cover every stock.

### 10.2 Fund overlap
`app/services/analytics/overlap.py`. **Pairwise overlap = sum over common stocks of `min(weight in A, weight in B)`** where weights are each fund's own percent of net assets (not household values), counting equity lines with an ISIN. Funds are eligible only if they are equity funds: category passes `is_equity_fund` and net domestic equity is at least **65 percent** (`equity_universe.py`); debt and arbitrage categories and funds with no holdings are excluded with a plain reason. Bands: **low 20, high 40** percent. The matrix shows the largest 12 funds (`OVERLAP_MAX_FUNDS`); every pair is computed before the cap. "Impact" shows the top 3 pairs above 20 percent with their top 5 shared stocks. Common-stock drill-down is capped at 20. Concentration points = cumulative exposure of the top 5, 10, 20, 50 stocks. Separate summaries are built for Large Cap, Mid Cap, Small Cap and Flexi Cap (exact category suffix; Large & Mid and Multi Cap appear only under All).

### 10.3 Fund-page overlap
`app/services/fund_page/overlap.py`: overlap of the page's fund against every other held equity fund, with the same min-weight rule, a sector split and market-cap split, and a two-fund comparison view (`build_fund_comparison`).

### 10.4 Fund X-ray
`app/services/analytics/fund_xray.py`, `disclosure_diff.py`: picks the **top three equity-oriented funds by value** (a larger debt fund is named and skipped), compares the latest disclosure with the previous month's (changes above `xray.change_pct` default 0.25 percent, highlights at `xray.highlight_pct` 1 percent and sector `xray.highlight_sector_pct` 2 percent, exposure threshold `xray.exposure_pct` 0.1, all admin-editable settings; corporate actions are applied from the `xray.corporate_actions` setting).

## 11. Asset allocation, cap allocation, fund-manager allocation

### 11.1 Category and fund-house allocation
`analytics/allocation.py`: value by canonical SEBI category (no category = "Unclassified") and by fund house; percentage = `value / total x 100`.

### 11.2 Asset allocation by look-through
`analytics/asset_allocation_lookthrough.py`. Disclosed asset types map to classes: domestic and international equity = equity; debt and cash equivalents = debt (cash is part of debt); gold and silver = gold; REIT/InvIT = real estate; derivative and other = others. A negative "others" line is ignored so Others cannot go below zero. Two variants: **as disclosed**, and **arbitrage as cash** (arbitrage funds counted whole as their own class; arbitrage is decided by category or name, never by a disclosed mix). Class percentage = `class value / included value x 100`; a class's fund list shows only funds with a positive part and shares are over the sum of positive parts. The equity slice also gets a cap split and a debt look-through (rating and maturity ladders, `fund_page/debt_composition.py`).

### 11.3 Market-cap allocation
`analytics/cap_allocation.py`: each equity stock is classified by the newest AMFI market-cap list effective on or before the holdings date (`market_cap_classifications`, half-yearly job). Large, Mid, Small percentages are of the **classified** equity, rounded to 0.01 with half-even, **in the order Large, Mid, Small with Small taking the rounding remainder** so they add to exactly 100.00. Unclassified equity and non-equity are reported separately as "Other" (`unclassified_share_pct`). Drill-down lists are capped at 50 rows per bucket.

### 11.4 Fund-manager allocation
`analytics/fund_manager_allocation.py`. The latest `scheme_fund_managers` period per scheme counts, and rows older than three months (this month and the two before are shown) count as not available. **One main manager per fund** gets the fund's whole household value (a fund is never split across managers):
1. Drop managers whose "managing since" date is in the future.
2. Explicit main/lead/primary manager role wins; otherwise a single general (non-assistant, non-sleeve) manager; otherwise a sole manager; otherwise source order is used and flagged `assumed`. Assistant, associate, co-fund manager and sleeve specialists (overseas, foreign, gold, silver, commodity, arbitrage, advisor) do not outrank a general manager. When assumed, the fund's equity or debt orientation can break the tie.
3. Each fund's household value is rounded to the paisa once before attribution so rows, manager totals and covered value add up. Manager percentage = `manager total / portfolio value x 100` (half-up, 2 d.p.).

## 12. Total expense ratio (TER) and costs

`analytics/ter.py`. Read-only: `scheme_ter` is written by the `ter-daily` job (06:20 IST). A fund with no TER row is listed as uncovered and never triggers a fetch. The latest non-null TER per scheme wins.
- **Portfolio weighted TER = sum(value_i x TER_i) / sum(value_i)** over covered funds, **weighted by the household's own holding value**, not by the fund's platform AAUM. Quantised to 0.01.
- **Annual cost** `cost_1y = value x TER / 100` (half-up to the paisa); `cost_3y = 3 x cost_1y`, `cost_5y = 5 x cost_1y` (a simple multiple at today's value, not a projection).
- **Direct vs Regular saving:** for a fully Direct fund, `Regular sibling TER - Direct TER` percentage points, only when both TERs are from the same month; `annual_ter_saving = value x gap / 100`.
- Direct-vs-Regular comparison (`compute_direct_regular_ter_comparison`) summarises the weighted TER of the Direct and Regular parts.
- Category TER context for the fund page: `analytics/category_ter.py`.
- A TER row with a NULL value is the marker for "checked, none found" and is skipped so an older real value can still show.

## 13. Fund Scorer V2

Full product description: `PRD-11-Fund-Scorer-V2.md`. Formulas:

**Score** (`explore/score_math.py`, `explore/score_config.py`): `score = sum(weight_k x component_k) / 100` with weights Median 20, Hit 15, Capture 25, IR 10, Sortino 15, P/E 10, TER 5 (they sum to 100; the PDF's 90 was corrected by the spec author on 3 Dec 2026). A missing component is replaced by a neutral **50** and flagged `DATA_INCOMPLETE:<metric>`; weights are never re-spread. If the missing weight exceeds **25 percent** the fund is not scored (exactly 25 percent is still scored). Band comes from the score rounded half-up to one decimal: 80 and above Excellent; 65 Good; 50 Average; 35 Below Average; else Weak. Methodology version `2.0`.

**Component percentile** (`metrics/library.py: percentile_average_rank`): average-rank percentile among peers, `(rank - 1) / (n - 1) x 100`, where rank 1 is the worst, ties take the average rank; needs at least 2 non-null peer values.

**Raw metrics (monthly, 85 month-end prices = 84 returns for FULL; 37 prices = 36 returns for PROVISIONAL)** (`analytics/scorer_v2/pipeline.py`, `metrics/library.py`):

| Metric | Definition |
|---|---|
| Median (P Median) | Weighted median of annualised rolling returns. Horizons and weights: FULL 12 months x 0.2, 36 x 0.4, 60 x 0.4; PROVISIONAL 12 x 1/3, 36 x 2/3. A window return is `(P_t / P_(t-h))^(12/h) - 1` (not annualised again at 12 months). Window weights are recency weights with **half-life 36 months** (`0.5^(age/36)`, normalised). The median is the first value (sorted) whose cumulative weight reaches half. |
| Hit | Weighted share of rolling windows in which the fund strictly beats the benchmark, same horizons and weights, x 100. Needs a complete positive benchmark series. |
| Capture | Up-capture divided by down-capture. Each is the ratio of **monthly geometric means** (percent points) over benchmark-up (or benchmark-down) months. Needs at least **12** benchmark-down months; each of up and down must lie within **20 to 200**; otherwise empty. |
| IR | Annualised information ratio: mean(active monthly return) x 12 / (sample std of active returns x sqrt(12)). Empty if variance is 0. (Alpha is display only.) |
| Sortino | `(CAGR - rf) / downside deviation`. Target return (MAR) = the effective monthly equivalent of the annual risk-free rate; downside deviation = `sqrt(sum(min(r - MAR, 0)^2) / n) x sqrt(12)` over all months. |
| Relative P/E | `fund P/E (3-month average of month-end computed values) / benchmark index P/E (3-month average)`; both must be positive. Valuation score = 100 if rel P/E is at most **1.30**, 0 if at least **1.80**, linear between: `100 x (1.80 - relPE) / (1.80 - 1.30)`. A relative P/E below 0.60 adds flag `PE_DATA_CHECK`. |
| TER | Latest TER on or before the score date; the component ranks `-TER` so a lower TER scores higher. |

**Risk-free input** (`analytics/risk_free.py: risk_free_month_end_mean`): mean month-end 91-day T-bill yield (percent) over the window, converted to an effective annual rate `(1 + mean/100 x 91/365)^(365/91) - 1`; null (and the run aborts with an alert) if the latest observation is older than `risk_free.max_age_days` (default 10).

**Display-only** (not scored): max drawdown, up capture, down capture, alpha (Jensen, annual, shown only when R-squared is at least 0.70 for every scored fund in the group), beta, R-squared, tracking error, TER versus the category median in basis points.

**Peer groups** (`scorer_v2/universe.py`): canonical category x plan (Direct and Regular separately), Growth option only, one representative per fund; a group needs at least **6** full-history funds (setting `debt.peer_min_funds`) or no one in it is scored; 6 to 9 is a `small_peer_group` (flag `LOW_CONFIDENCE`); categories are never merged. Full history = at least 85 months, provisional = 37 to 84, under 37 = not scored.

**Publication** (`scorer_v2/qa_hold.py`, `persist.py`): a new score is `PUBLISHED` unless it differs from the last published score by **more than 15 points** (compared at one decimal), in which case it is `HELD` for the owner's review in Admin. A scored fund with no previous score publishes. A group that has a data gap keeps its last published score (`HELD`, `data_gap`).

## 14. Allocation of scenario results (the scenario engine)

`analytics/scenario_engine.py`. Scenario types: `CRASH`, `BULL_RUN`, `POLICY_RATE`, `HYPOTHETICAL`.
- **Real data pass:** for each active scheme with NAV history over the scenario dates, `pct_change = (end NAV - start NAV) / start NAV x 100`, quantised to 0.01 (a ratio above 1000 percent is skipped as implausible). Debt crisis windows use bounded surrounding prices; equity keeps its previous-close convention.
- **Proxy pass (only from real data, never from other proxies):** a scheme with no real result takes the average of its category group, else the average of its asset-class bucket, else an honest "no data" (null).
- **Household result:** `portfolio_impact_pct = sum(value_i x pct_i / 100) / covered value x 100`, `rupee_impact = sum(value_i x pct_i / 100)`; funds with no figure are counted in `no_data_funds` and left out of the percentage. Benchmarks are shown beside using index levels at the scenario boundaries.
- **Hypothetical scenarios:** no precompute; for each priced holding `impact = value x assumed % change for its asset-class bucket / 100`. For debt funds when the rate assumption and all five rating-bucket spreads (sovereign, AAA/A1+, AA, A and below, unrated) are set: `move = -modified duration x rate change (pp)` plus `sum over rating buckets of (-modified duration x spread pp) x bucket share / 100` (`analytics/debt_scenario.py`, ignores convexity). A fund with no duration uses its asset-class assumption and is labelled `assumption_no_duration`.
- Picker quick stats (market, equity, debt) are the AAUM-weighted moves (needs at least 5 funds) stored on the `scenarios` row.

## 15. Investment and withdrawal analysis

`analytics/investment_withdrawal.py` (a read-time aggregation, no table). Direction per transaction: `OPENING_BALANCE` = opening; `SWITCH_IN`/`SWITCH_OUT` = switched in/out (skipped when the description says "face value" or "merger", a unit conversion); `REVERSAL` = nets against Invested; debit types = invested; credit types = withdrawn; gifts, bonus and other rows are excluded.
- `invested (period) = sum(invested) - sum(reversal)`; `total_invested = invested - reversals + opening holdings`.
- **Absolute gain = current value + total withdrawn - total invested - net gifts** (gifted units are in current value but their value at transfer is excluded from gain; a gift the CAS listed without a NAV is stored at 0 so gain can include it: a known limit).
- Months with no activity are sent as zeros so the timeline has no gaps; the range runs to today (IST) or a later entry.
- SIP summary follows the dashboard SIP rule (section 2.5); the missed-instalment count is weighted by `series_count`, and the named fund is the one with the most missed instalments.

## 16. Fund insights (fund page "Smart insights")

`app/services/fund_page/insights/` (`constants.py`, `rules.py`, `engine.py`). Facts are computed by rules and the **top three by priority** are shown (`select_top_three`); each fact carries evidence.

| Rule | Threshold | Priority (lower shows first) |
|---|---|---|
| Beat peers in N calendar years / long-term vs category | 10 and 11 year gates | 10, 11 |
| Overlap | shown at 30 percent, "consider" at 50 | 20 |
| Manager tenure | 5 years | 30 |
| Expense ratio vs category | gap 0.25 percentage points | 40 |
| Market-cap spread | 15 points | 50 |
| Sector concentration | 25 percent | 60 |
| Top-5 weight | concentrated 40, spread 25 percent | 70 |
| Volatility vs category | gap 1 point | 80 |
| Lagging years | n/a | 90 |
| Scorer band change | published band moved vs previous month of the same methodology (needs the score visible and the fund held) | via the same engine |

The residual sector buckets "Others", "Other" and "Unclassified" are never treated as a concentration.

## 17. Distribution of a fund's allocation on the fund page

`fund_page/composition.py`: asset allocation buckets, top sectors (**top 6 plus "Others"**), and market-cap split as `bucket % of NAV / classified total x 100` for Large, Mid, Small, with non-equity and unclassified equity reported as an "unclassified" remainder. Weights are percent of net assets from the disclosure batch.

## 18. Property stamp duty (real estate module)

`app/services/real_estate/stamp_duty.py`: `base = max(price, ready-reckoner value)`; `duty = base x (duty % + cess %) / 100`; `registration = min(base x registration % / 100, registration cap)`; `total = duty + registration`. The rule comes from `stamp_duty_rules` (state, property kind, area kind, buyer kind, effective date) and rules flagged `needs_signoff` are never used. "Female" buyer applies only to residential property; otherwise the male rule applies. Inputs must be finite, non-negative `Decimal` values. Product description: `Docs/gold-real-estate/prds/`.

## 19. Other figures referenced from this area (owned elsewhere)

| Figure | Where documented |
|---|---|
| Capital gains and tax estimate, tax what-if | Tax PRD and `app/services/tax/` (PRD-13) |
| Home wealth series, movers, net worth | PRD-18 |
| Explore fund metrics, stock and category pages | PRD-09, PRD-10 |
| Debt fund profile (duration, credit quality, maturity ladder) | PRD-10, `fund_page/debt_composition.py` |
| Gold and real estate valuation | `Docs/gold-real-estate/prds/` |

## 20. Not built / known limits

- No beta or alpha at the **portfolio** level (fund-level beta and display-only alpha exist).
- No portfolio or household score (owner decision O3: the Scorer is fund level only).
- Cost projections `cost_3y`/`cost_5y` are multiples of today's annual cost, not forecasts.
- Overseas stocks have no P/E or P/B; they are reported separately.
- A flow set whose bisection root lies outside `[-20, 14]` on `ln(1 + r)` or whose two roots fall inside one 0.25 grid step returns no XIRR.
- Rolling-return and peer series depend on stored NAV history; schemes with gaps are repaired by the NAV top-up job (not by these formulas).

## 21. Test pointers

| Area | Tests |
|---|---|
| XIRR | `tests/services/analytics/test_analytics_xirr.py`, `test_xirr_fast.py`, `test_xirr_steep_declines.py`, `xirr_reference/independent_xirr.py`; `tests/api/test_tds_xirr_route.py` |
| Holdings, SIP, snapshots, allocation | `tests/services/dashboard/` and `tests/api/test_dashboard*.py` |
| Benchmarks and windows | `tests/services/analytics/` (benchmark, benchmark_windows, benchmark_selection) |
| Fund page | `tests/api/test_fund_page_routes.py`, `test_fund_page_overlap_routes.py`, `test_fund_page_golden.py`, `tests/golden/fund_page/` |
| Scorer V2 | `tests/services/analytics/scorer_v2/`, `tests/golden/scorer_v2/`, `tests/functional_postgres/test_scorer_v2_*.py`, `tests/scripts/test_scorer_v2_*.py`, `tests/test_no_legacy_scorer.py`, `tests/test_retire_v1_migration.py`, `frontend/src/features/no-legacy-scorer.guard.test.ts` |
| Stamp duty | `tests/core/test_stamp_duty_migration_data.py` |
