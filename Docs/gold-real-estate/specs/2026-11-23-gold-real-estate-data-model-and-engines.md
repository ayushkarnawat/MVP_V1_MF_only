# Gold and Real Estate: data model, in-house engines, APIs and jobs

*Spec, 23 Nov 2026. Status: proposed, not built. Companion to `Docs/gold-real-estate/prds/PRD-07-Gold-Tracker.md` and
`Docs/gold-real-estate/prds/PRD-08-Real-Estate-Tracker.md`. Replaces the "Data model" pages of both requirement PDFs,
which were written without the codebase. Builds on the intern's workbook
(`Docs/gold-real-estate/plan/2026-11-21-gold-real-estate-plan.html`, Data & backend tab); where this spec
differs, this spec wins and the difference is called out. Architecture decision: ADR-008 in
`Docs/PRDs/ADR-Technical-Stack-Decisions.md`.*

> **Read section 12 first.** It records the rules fixed by the 10 Dec Opus review (family totals, splits, loans, index rules, reminders, consent, codebase integration) and overrides earlier sections where they differ. Table and migration numbers are **not** fixed here: see 12.F.1.

## 0. The principle this spec is built on

**In-house first. Free and legal inputs only. Every licence is an upgrade, never a dependency.**

Concretely:

1. Every number the user sees is computed by our own code from inputs we are allowed to use for free
   (public AMFI NAVs, RBI press releases and statistics, NHB publications, state-published rate PDFs,
   India Post and LGD open data under GODL-India) or from what the user typed.
2. Each external input sits behind one provider interface, so a licensed source (IBJA, a property data
   vendor) can be switched in later without touching screens or calculations.
3. Every derived number carries its method and inputs in the database, so we can always say where it
   came from ("Unifolio gold rate, derived from 14 gold ETF NAVs, 30 Sep 2026").
4. Manual entry always works and always wins when it is newer.

## 1. What exists today that this builds on

| Area | Today | Used how |
|---|---|---|
| Accounts and scope | `users` → `household_members` (`models/user.py`). Routes authorise through `get_household_member_for_user` (`services/dashboard/household_members.py`). Member routes plus `/household/aggregate/*` routes over one `compute_*(db, member_ids)` | Same pattern for every new route |
| Money | `Decimal` only; `core/decimal_utils.py` has units 3 dp, amount 2 dp, NAV 4 dp; strings on the wire | Add `GRAMS_PLACES = 0.0001` and `AREA_PLACES = 0.0001` helpers; round only on screen |
| XIRR | `services/analytics/xirr.py`: Σ CF ÷ (1 + r)^((d − d₀)/365) = 0, Newton from 0.1, bisection fallback (`xirr_fast.xirr_bisect`), pure Decimal | The only XIRR used. It is exactly the Gold PDF's section 05 formula |
| NAV | `schemes`, `nav_history` (daily AMFI, back to 2006 via backfill) | Gold ETF and Gold Fund prices; input to the derived gold rate |
| Fund holdings | `disclosure_batches`, `scheme_holdings` (monthly; `asset_type = gold_silver`, `quantity`, `market_value`) from `refresh_portfolio_disclosures_daily.py` | Each gold ETF's own month-end gold quantity and value: the calibration input for the derived gold rate |
| Jobs | `backend/scripts/jobs/*`, cron on the VM via `run-job.sh` with failure email | New jobs follow the same shape |
| Allocation | `services/home/allocation.py` (classes incl. gold and real_estate from MF look-through), `services/dashboard/instrument_allocation.py` (Gold, Real Estate "coming soon") | Fed by the new net-worth aggregator (section 7) |
| Lifecycle | `auth/account_deletion.py`, `dashboard/member_merge.py`, Head of Family transfer (ADR-007), consent gate | Every new user table joins all four |
| Migrations | Real heads differ by line: `leapswitch-redesign` 0054 (docs only), `mf-rc` 0069, `debt-rc3` 0071, `explore-rc` 0083. One linear chain is enforced by `tests/test_migrations.py` | **No number is written in any plan**; lanes draft `XXXX_gre_<name>.py`, the orchestrator assigns numbers at merge (section 12.F.1). Tested on SQLite and Postgres |

## 2. User-data tables: the shared asset spine

Same as the intern's Option B, with five changes marked **(v2)**. All money `NUMERIC`, never float.
All rows reach a user through `assets.user_id`; owner rows reach members through `asset_owners`.

### 2.1 `assets`

| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| user_id | FK users, not null, indexed | the account; deletion and Head of Family find rows by it |
| asset_class | enum: `gold`, `real_estate` (extensible: `fd`, `bond`, `stock`, `other`) | |
| subtype | string | gold: `sgb`, `etf`, `gold_fund`, `physical`; real estate: the two-level type, e.g. `residential.flat` |
| name | string | defaulted by the add flow, editable |
| status | enum: `active`, `past` | fully sold or redeemed moves to `past` |
| acquired_on | date, nullable | first acquisition; null only for rough entries |
| acquired_on_precision | enum: `day`, `month`, `year` **(v2)** | "bought around 2012" is allowed; the date is stored as the 15th of the month or 1 July of the year and labelled approximate |
| cost_basis_kind | enum: `purchase`, `estimated_from_rate`, `gift_or_inheritance`, `unknown` **(v2)** | drives labels and whether return and XIRR are shown (section 5.4) |
| entry_precision | enum: `exact`, `rough` **(v2)** | `rough` = quick capture ("about 200 g"); shown with a "Rough" chip until refined |
| source | enum: `manual`, `import`, `mf_link`, `quick_capture` | |
| created_at, updated_at | timestamptz | |

### 2.2 `asset_owners`

`asset_id`, `household_member_id` (nullable), `external_label` (nullable), `share_pct NUMERIC(7,4)` (thirds; one row may take the remainder).
Rows sum to 100 per asset (**service rule tested on both dialects**; the precedents once cited here, migrations 0002 and 0050, contain no deferred constraint: see 12.F.7). `UNIQUE(asset_id, household_member_id)`; `household_member_id` is `ondelete=RESTRICT`. (Older text: service-only on
SQLite, as migrations 0002 and 0050 do). A null member with a label is an outside co-owner, excluded
from family totals. Gold uses one row at 100%.

### 2.3 `asset_cash_flows`

| Column | Notes |
|---|---|
| id, asset_id | |
| flow_date | date |
| kind | `purchase`, `sale`, `income` (SGB interest, rent), `capital_cost` (stamp duty, renovation), `charge`, `redemption` **(v2)**, `exchange_out` / `exchange_in` **(v2, old-gold exchange)** |
| item_label | e.g. "Stamp duty and registration", "SGB interest Oct 2020" |
| quantity NUMERIC(18,4) | grams or units; null for money-only rows |
| unit_price NUMERIC(18,4) | |
| amount NUMERIC(18,2) | signed by the XIRR adapter, stored positive |
| charges NUMERIC(18,2) | making, brokerage, GST |
| source | `manual`, `import`, `schedule` (SGB interest), `rbi_notice` **(v2, SGB redemption)**, `rent_ledger` **(v2)**, `estimate` **(v2, estimated cost or stamp duty)** |
| is_estimate bool **(v2)** | true for estimated cost and estimated stamp duty; the UI marks them |
| note | |

No partitioning (intern's Q13: volume is tiny). Index `(asset_id, flow_date)`.

### 2.4 `asset_valuations` (append-only)

`id, asset_id, as_of, value NUMERIC(18,2), source, note, entered_by, created_at`.
`source`: `purchase`, `self`, `broker`, `valuation_report`, `ready_reckoner`, `index_estimate_accepted`,
`rate_per_sqft` **(v2)**, `jeweller_quote`, `manual_override`. Latest row wins.

Index estimates and feed prices are **computed, not stored** here. Only values a person typed or
explicitly accepted are rows. This keeps "a client estimate must never look like an official
valuation" enforceable in one place.

### 2.5 `asset_liabilities` and `liability_balances` **(v2: balance history split out)**

`asset_liabilities`: `id, asset_id, lender, original_amount, start_date, rate_pct, tenure_months, emi,
kind (home_loan, top_up, lap, gold_loan), closed_on`.

`liability_balances` (append-only): `id, liability_id, as_on, outstanding, source (manual, estimate,
certificate, bank_feed)`. The PDF's `loan_balance`. History is needed for the "net value over time"
line on the growth chart; the intern's single `outstanding` column could not draw it.

### 2.6 Detail tables

**`gold_details`** (asset_id PK): `gold_type`, `scheme_id` FK schemes (ETF), `isin`, `sgb_series_id`
FK, `held_in` (`demat`, `rbi_retail_direct`, `bank`, `mf_folio`, `locker_home`, `bank_locker`), `form`
(`jewellery`, `coin`, `bar`, `mixed` for rough entries), `purity_code` (`24k`, `22k`, `18k`, `14k`),
`gross_weight_g`, `fine_weight_g` (derived, stored for speed), `making_charges`, `huid`,
`item_preset` **(v2: "mangalsutra", "bangles pair", "coin" ...)**, `bought_online_discount` bool **(v2, SGB ₹50/g)**,
`pledged` bool, `joint_note`.
Gold Funds and MF-folio gold ETFs are **not** stored here; they are read live from the MF tables
(section 7).

**`property_details`** (asset_id PK): `group`, `type`, `occupancy`, `pin`, `locality`, `city`,
`district`, `state_code`, `area_sqft NUMERIC(18,4)`, `area_basis`
(`carpet`, `built_up`, `super_built_up`, `plot`), `display_unit`, `possession_status`, `tenure`
(`freehold`, `leasehold`) **(v2)**, `rr_zone_ref` FK rr_rates nullable **(v2)**, `value_mode`
(`follow_index`, `fixed`) **(v2, section 6.3)**.

**`property_recurring_items`**: `id, asset_id, kind (rent, maintenance, property_tax, insurance,
repairs), amount, frequency (monthly, annual), from_date, to_date, deposit, escalation_pct` **(v2)**,
`renewal_months` **(v2, default 11)**, `vacancy_months_per_year` **(v2, default 0)**.

**`property_reference_values`**: the user's own Ready Reckoner inputs when our table has no rate for
their zone: `id, asset_id, rate, unit, area_basis, year, zone_label, source_label`.

## 3. Reference tables (platform-wide, no user FK)

| Table | Key columns | Loaded by | Licence of the input |
|---|---|---|---|
| `metal_rates` | `rate_date, metal (gold, silver), purity_code, price_per_g NUMERIC(12,4)`, `method` (`etf_nav_derived`, `ibja`, `admin_manual`), `inputs_count`, `spread_pct`, `computed_at`. PK `(rate_date, metal, purity_code, method)` | `refresh_metal_rates_daily.py` | Our computation over public AMFI NAVs |
| `metal_rate_anchors` | `anchor_date, window_start, window_end, window_partial, metal, price_per_g_999, kind (sgb_issue, sgb_premature_redemption, sgb_final_redemption, rbi_statistics, ibja_licensed), sgb_series_id, source_url` | `load_sgb_notices.py` (RBI press releases), `load_metal_anchors.py` | RBI press releases and statistics (public) |
| `gold_etf_backing` | `scheme_id, as_of_date, grams_held, gold_value, nav_on_date, ratio NUMERIC(20,8) (price per g ÷ NAV)`, `kind (rbi_anchor, disclosure_check)`, `disclosure_batch_id` (nullable, `ondelete=SET NULL`; grams, fineness and value are copied into this row)` | step 1 of the daily rate job, from `scheme_holdings` | AMC monthly disclosures (public, already ingested) |
| `sgb_series` | `id, name, tranche_code, isin, subscription_from/to, issue_date, issue_price, online_price, rate_pct, maturity_date, first_premature_date, interest_dates (derived), source_url, is_active` | `load_sgb_series.py`, once, then on each RBI notice | RBI press releases |
| `price_index_series` | `index_code (NHB_BY2013_ASSESS, NHB_BY2018_ASSESS, NHB_BY2024_ASSESS, RBI_HPI_ALL_INDIA; the _MARKET series ends Sep 2024 and is not used), geo_code, geo_name, geo_level (city, all_india), period_end, vintage, value, base_period, is_provisional, source_url, loaded_at`. PK `(index_code, geo_code, period_end, vintage)` so first-published and revised values both exist (12.C.3) | `load_price_index.py` (quarterly; NHB by the portal JSON, RBI all-India headline from press-release HTML; see section 9) | NHB (written permission needed before launch) and RBI (acknowledge the source) |
| `pin_directory` | `pin, office_name, office_type, district, state_code, lat, lng, lgd_district_code, lgd_subdistrict_code`, `index_geo_code` (nearest index city) | `refresh_pin_directory_monthly.py` | India Post via data.gov.in, GODL-India (attribution required) |
| `rr_rates` | `state_code, fy, district, zone_code, zone_label, property_kind, rate, unit, area_basis, adjustments_json, source_url` | `load_rr_<state>.py` per state, yearly | Delhi keyed by hand; other states only if a file proves usable (spike 0d) |
| `stamp_duty_rules` | `state_code, effective_from, area_kind (urban, rural, metro_cess), buyer_kind (male, female, joint), duty_pct, cess_pct, registration_pct, registration_cap, source_url` | hand-maintained seed file reviewed yearly | State notifications |
| ~~`app_config`~~ | **Dropped (12.F.3):** use `app_settings`, `KNOWN_SETTING_KEYS` and `feature_flags` (they exist, with maker-checker approval and the admin site). Add `metal_rate_calibrations` (drift coefficient and its fit inputs) and `scheme_corporate_actions` (12.B.1) | admin site / scripts | |

## 4. The in-house gold rate engine (`services/metals/`)

### 4.1 Why it works

A gold ETF is, by SEBI rule, almost entirely physical gold. Its NAV each day is (gold held × gold price
+ a little cash − expenses) ÷ units. Since April 2026 SEBI requires that gold to be valued at the
domestic spot price polled by the exchanges, so gold ETF NAVs now track the Indian rate closely. Each
AMC also discloses, every month, how much gold it holds and at what value. We already ingest both.
So we can recover the rupee price of one gram of 999 gold ourselves.

### 4.2 Method

> **Spike 0c (1 Dec 2026): PASS.** Calibrated on the previous RBI anchor and corrected for expense drift,
> the median-of-ETFs estimate predicted the next RBI SGB price with a **median absolute error of 0.14%**
> (max 0.44%, 27 tests; bar was 0.75%). Where steps 1 to 3 below differ from section 4.2a, **4.2a wins**.
> Report: `research/2026-12-01-spike-0c-gold-rate-accuracy.md`.


1. **Monthly calibration, per ETF k.** From the month-end disclosure: `price_per_g_k = gold market value
   ÷ grams held × (999 ÷ disclosed fineness)` (the AMC's own valuation, scaled to 999; most ETFs hold
   "GOLD 995" bars. Real example: HSBC Gold ETF, 31 Oct 2026, 485,000 at ₹67,817.55 lakh, which is
   ₹13,983 per gram at 995, ₹14,039 at 999; the quantity column has no unit, so spike 0c confirms grams), and `ratio_k = price_per_g_k ÷ NAV_k(month-end)`. Stored in
   `gold_etf_backing`.
2. **Daily estimate, per ETF k.** `P_k(t) = NAV_k(t) × ratio_k(last calibration)`. The drift between
   calibrations is the expense accrual (roughly 0.05% a month) plus cash movement, both small.
3. **Daily rate.** The median of `P_k(t)` across eligible ETFs (gold share of NAV ≥ 95%, NAV dated t,
   calibrated within 45 days). Store `inputs_count` and `spread_pct` (max − min ÷ median).
4. **Purities.** 22K, 18K and 14K = 999 rate × the PDF's purity factor (0.916, 0.750, 0.585), the same
   convention the PDF uses. Silver later uses silver ETFs the same way.
5. **Quality gates.** Fewer than 5 inputs, or spread above 0.75%, marks the day `low_confidence`; the
   value still shows, with "indicative" wording, and an alert email goes out. Every RBI SGB notice
   (an official IBJA 3-day average) is compared with our rate on the same days; the tracking error is
   logged and reported monthly. Error above 1.5% blocks the "Unifolio gold rate" label until reviewed.
6. **History back to 2007.** Our NAV history goes back to 2006 and gold ETFs began in 2007. For dates
   before our disclosures start, `ratio_k` is calibrated at each RBI anchor (SGB issue and redemption
   prices, about 67 issues from Nov 2015 to Feb 2024 plus redemptions to date) and interpolated
   between anchors. Before Nov 2015 the anchors are RBI's published domestic gold price statistics
   (spike 0c confirms the table). This gives the 1Y, 3Y, 5Y and 10Y benchmark without buying history.
7. **Timing.** AMFI publishes NAV for day t in the evening; `nav-daily` runs 06:00 IST on t+1;
   `refresh_metal_rates_daily` runs **at 07:00 or later** (after `explore-nav-topup` at 06:17; 12.F.4). The rate shown on any morning is yesterday's, labelled
   with its date. The PDF's 3-business-day staleness rule applies unchanged.

### 4.2a Calibrated method (validated by spike 0c)

1. **Calibrate on RBI anchors, not only on monthly disclosures.** Each RBI SGB redemption or issue price
   (the average of IBJA 999 closing over 3 business days; one about every 49 days on average) is an anchor.
   For each gold ETF k: `ratio_k = anchor price ÷ mean NAV_k over the same 3 dates`. Store in
   `gold_etf_backing` with `kind = rbi_anchor`. The monthly AMC disclosure stays as a cross-check on grams
   and fineness (spike 0c confirmed that the disclosure "Quantity" is **grams** and that value ÷ quantity
   × 999/995 matches our estimate within 0.05%), not as the primary calibration.
2. **Drift correction.** The price-to-NAV ratio rises about **1.08% a year** (median across ETFs, range 0.84
   to 1.34%) because the expense ratio shaves grams off each unit. Estimate it from all anchors, store it
   in `metal_rate_calibrations`, and apply `exp(drift × years since calibration)`. Without it a 6-anchor-old
   calibration fails the bar (0.92% median error); with it, 0.24%.
3. **Daily rate** = **median** across clean ETFs of `NAV_k(t) × ratio_k × drift`. Never the mean: four ETFs
   changed NAV units by 10x or 100x in 2026 (Groww, LIC, Invesco, DSP) and a plain mean was wrecked
   (6% error at 1 anchor back, 15% at 6).
4. **Quality gates.** Drop an ETF for the day if its NAV jumped by more than about 3x since the last NAV, or
   its implied price is more than 3% from the cross-ETF median. Require at least 3 clean ETFs (aim for 5);
   fewer, or a spread above 0.75%, marks the day `low_confidence` ("indicative"). Alert by email on every
   low-confidence day.
5. **Timing is strict.** NAV of day t reflects gold on day t. Shifting the NAV window by one trading day
   raises the median error from 0.14% to about 0.55%, so match NAV dates to the anchor window exactly.
6. **Anchor hygiene.** Convert a 5-day-window anchor to the 3-day basis; treat issue prices as nominal (the
   ₹50 online discount is not part of the 3-day average). If no anchor is newer than 120 days, keep the
   last calibration, apply drift, and flag `low_confidence`.
7. **How we state accuracy.** Internal reports: median 0.14% against RBI anchors. Product copy follows 12.B.8 (never name IBJA; "usually within 0.5%").

Caveats from the spike: anchor prices were read through a summarising fetch tool, not checked against the raw
RBI HTML (the build re-verifies them); raw IBJA daily prices were not seen; the four 2026 NAV unit breaks were
not checked against AMC notices. The error floor of 0.1 to 0.4% looks like IBJA-close versus NAV timing noise.

### 4.2b Changes after the 10 Dec re-verification (`research/2026-12-10-spike-0c-v2-verification.md`)

The 1 Dec test was re-run on anchors read from **raw RBI HTML** (a plain script gets the real pages; no bot
check). All 28 anchors matched on price and every window date; the headline numbers reproduce (median 0.14%,
max 0.44%). On all 172 three-day anchors the median error is 0.10% to 0.20%. These rules replace the
looser ones above:

1. **Anchors are plentiful.** RBI publishes about 200 price notices from Mar 2023 (187 distinct window
   dates; median gap 6 days, longest 35). Store each anchor with its **averaging window** (not just the due
   date: one due date can carry two prices, e.g. 12 May 2023, 17 Sep 2024, 17 Mar 2025). Many notices before
   Jul 2025 use weekly Mon-Fri windows; the parser must read the window from the notice and **fail loudly**
   when the wording changes (4 of 211 notices needed special handling).
2. **Freshness rules:** warn at **45 days** without a new anchor, `low_confidence` at **60 days**, hard stop
   (stop calling the rate "typical within 0.2%") at 120. Errors rise above 0.75% only when the calibration is
   over 100 days old.
3. **Unit breaks are real splits, not data errors** (four in 2026; ten more in 2015 to 2022), so they recur.
   The gate is "NAV changes by more than 3x **in either direction** in a day" (a split makes the NAV fall).
   After a break, drop the ETF until the next anchor recalibrates it; **a calibration window must not
   straddle a break.** A smaller split (2:1) is caught by the 3% median rule (99% of 773 simulated cases at a
   4% error, all at 5% or more).
4. **Anchor windows with no NAV day** (for example a Saturday window date): use the NAV of the preceding
   trading day and flag the anchor `window_partial`; do not drop the anchor.
5. **SEBI valuation change (1 Apr 2026).** Gold is valued at exchange-polled domestic spot prices. Since
   then the cross-ETF spread fell from 0.93% to 0.09% (median) and the error against RBI rose slightly (0.10%
   to 0.16%), still inside the bar. The 1.08% a year drift was fitted mostly under the old basis: **re-estimate
   it every quarter** and alert if it moves by more than 0.3 points. Tighten the spread alert from 0.75% to
   about 0.3%.
6. **Anchor supply ends.** The last SGB tranche (2023-24 Series IV, issued 21 Feb 2024) matures
   **21 Feb 2032**; premature-redemption notices keep arriving until then but gaps will widen (about 99 days
   once only the 2023-24 tranches remain). The in-house rate therefore needs a successor calibration source
   before about 2030 (IBJA licence, ETF-disclosure calibration, or a new RBI series). Put a calendar item on
   the roadmap.
7. **mfapi.in is a third-party mirror** with no publication timestamps. The build must verify its NAVs
   against AMFI's own NAVAll file (already used by `nav-daily`) and use AMFI as the source of truth.
8. **Live cross-check against IBJA's public site** (10 Dec, internal comparison only, not a data source):
   calibrating on the 1 Dec anchor with only 3 ETFs and no drift correction, the estimate was within
   -0.38% to +0.07% of IBJA's published closing rate on each of 4, 7, 8 and 9 Dec.

### 4.3 Provider interface

```python
# services/metals/provider.py (sketch, not built)
class MetalRateProvider(Protocol):
    def rate(self, metal: Metal, purity: Purity, on: date) -> RateQuote | None: ...

@dataclass(frozen=True)
class RateQuote:
    price_per_g: Decimal
    as_of: date
    method: str        # "etf_nav_derived" | "ibja" | "admin_manual"
    label: str         # "Unifolio gold rate · 999 · derived from gold ETF NAVs"
    low_confidence: bool
    stale_business_days: int
```

The chain is configured in `app_settings`: `["ibja", "etf_nav_derived", "admin_manual"]` once a
licence exists, `["etf_nav_derived", "admin_manual"]` today. Physical gold also accepts a per-holding
`jeweller_quote` override (PDF section 03).

### 4.4 Gold calculations (`services/gold/`)

All PDF formulas unchanged (sections 02 to 11). Additions:

- **Fine grams**: SGB units = grams; ETF units × grams per unit (from `gold_etf_backing`, so the PDF's
  "gram factor from the AMC" is ours, not typed); Gold Fund value ÷ 999 rate (indicative); physical
  gross × purity.
- **Estimated cost** (`cost_basis_kind = estimated_from_rate`): fine grams × our 999 rate on the
  (approximate) date × (1 + default making % for the form: jewellery 12%, coin 3%, bar 1%, from
  `app_settings`). Written as a `purchase` flow with `is_estimate = true`.
- **Gift or inheritance**: no purchase outflow. One `purchase` flow at market value on the date
  received, `is_estimate = true`, labelled "Value when received". Return and XIRR are shown "since
  received".
- **SGB schedule**: interest flows generated half-yearly from issue date on grams × issue price × rate ÷ 2,
  only for dates on or after the purchase date; the user can override any row.
- **SGB redemption**: when a final-redemption anchor exists for the holding's series and the date has
  passed, a `redemption` flow (grams × RBI price, `source = rbi_notice`) is added and the holding moves
  to `past`. Premature redemption is the same, but only when the user marks it.
- **Old-gold exchange**: one action writes `exchange_out` on the old piece (fine grams × rate on the
  day, or the jeweller's credit if typed) and creates the new piece with an `exchange_in` purchase.
- **Benchmark**: 1Y and n-year CAGR from `metal_rates` (PDF section 11), plus "same money in gold":
  the family's own dated outflows re-priced in 999 grams, valued today, through `xirr()`.

## 5. Cost basis and return visibility rules

| cost_basis_kind | Invested shown as | Return %, XIRR |
|---|---|---|
| purchase | the amount | shown (XIRR hidden under 1 year) |
| estimated_from_rate | the amount with "Estimated" | shown with "based on estimated cost" |
| gift_or_inheritance | "Value when received" | shown as "since received" |
| unknown | "–" with "Add what you paid, or let us estimate it" | hidden |
| rough entry (any) | "–" | hidden; value shown with a "Rough" chip |

## 6. The in-house property value engine (`services/real_estate/`)

### 6.1 Index estimate

`estimate(t) = anchor_value × I(g, t) ÷ I(g, anchor_date)`, where the anchor is the latest
`asset_valuations` row (purchase price on day one), and `I` is linearly interpolated between quarter
ends and **held flat after the latest published quarter** (no forecasting).

Geography `g`, best first (**changed after spike 0b, 1 Dec 2026**): NHB RESIDEX assessment-price city index
(50 cities, quarterly, loadable by script from the RESIDEX portal's own data endpoints; Pune, Mumbai, Delhi,
Bengaluru and Hyderabad each have about 51 distinct quarters from Jun 2013) → RBI HPI all-India (hand-loaded
each quarter) → none. The RBI city series (18 cities) is on the RBI database portal only through an encrypted
client, so it is a **manual quarterly cross-check**, not the primary source. The PIN directory maps each PIN
to its index city. **NHB publishes three series per city** (re-tested 10 Dec): BY2013 (20 quarters, integer
values), **BY2018 (51 quarters, Jun 2013 to Dec 2025)** and **BY2024 (33 quarters, Jun 2018 to Jun 2026)**, when
the portal is called with `chkbefore1718=1` (without it the series are far shorter). BY2018 and BY2024 overlap on
31 quarters, so the chain-link ratio is measured, not assumed (about 1.37 Pune, 1.21 Mumbai, 1.05 Delhi, 1.62
Bengaluru, 1.95 Hyderabad, stable on Jun/Sep/Dec 2025). Store each base year as its own `index_code`
(`NHB_BY2013_ASSESS`, `NHB_BY2018_ASSESS`, `NHB_BY2024_ASSESS` and the `_MARKET` twins) and link them in the
read layer, never by overwriting. Estimates that rely on BY2013 only (before Jun 2013) are not offered. The
portal's own back-cast method is unverified. NHB reuse terms are unclear (its terms page returns 404; the
Disclaimer needs "prior written permission"): the build waits for NHB's written reply (outreach 2) and falls
back to a hand-loaded file if NHB declines the portal endpoints.

Applies to residential flats and houses. Commercial and non-agricultural plots get the estimate only
with the label "Residential index used as a guide". Agricultural land gets none.

### 6.2 Other in-house valuation helpers

- **Value by rate per sq ft**: the user types the rate they know for their area; value = rate × area.
  Stored as a `rate_per_sqft` valuation with the rate in the note.
- **Ready Reckoner value**: `rr_rates` where we have ingested the state (Delhi only after spike 0d);
  otherwise the user types the zone rate from the state portal (we deep-link it) into
  `property_reference_values`. Arithmetic is the PDF's section 09.
- **IGR Maharashtra (checked in a real browser, 10 Dec):** e-ASR is the official lookup, described as general
  information; no captcha on the landing pages (a full lookup was not walked); guideline PDFs (adjustment rules)
  are published but the 2026-27 file is a 34-page scan; the copyright policy requires permission for
  reproduction. Our servers cannot verify the site's certificate chain, so we never fetch it server-side. The
  card links out and the user types the rate. Contacts: complaint@, feedback@, idea@igrmaharashtra.gov.in.
- **Stamp duty estimate**: `stamp_duty_rules` × max(price, RR value if known) + registration (capped),
  written as an estimated `capital_cost` flow the user can edit.

### 6.3 Which value feeds net worth

- A typed or accepted value newer than 12 months: that value (PDF behaviour).
- Older than 12 months and `value_mode = follow_index`: the index estimate rolled forward from that
  value, labelled "Estimated: your Sep 2026 value moved with the NHB RESIDEX Pune index". The card still shows
  the 12-month nudge.
- `value_mode = fixed`: the user's value, however old, with the nudge.
- Default `follow_index` for residential flats and houses in covered cities, `fixed` otherwise.

### 6.4 Loans

- **Solver**: any three of loan amount, EMI, annual rate and tenure give the fourth (rate solved by
  Newton on the annuity formula, bisection fallback, Decimal).
- **Outstanding** after k EMIs: the PDF formula. Shown as "Estimated from EMI schedule" unless a newer
  manual or certificate balance exists.
- Interest and provisional certificates (later phase): one parser per lender layout, user uploads,
  the file is parsed and not kept (same stance as the CAS PDF retention rule).

### 6.5 Rent ledger

A rent row with `from_date`, `amount`, `escalation_pct` and `renewal_months` produces the expected
monthly rent for every month. At each renewal date the user gets one question: "Is the rent still
₹45,000?" with Yes / Changed / Vacant. Answers close and open rows; the history stays.

### 6.6 Property returns

CAGR and appreciation exactly as PDF section 04. Additionally "Total return with rent": `xirr()` over
dated capital flows (negative), net rent received (positive, monthly), and today's value (positive).

## 7. Net worth and double counting (`services/networth/`)

Unchanged from the intern's section 6: one aggregator; a Gold Fund or gold ETF in an MF folio counts
once, in Gold, inside net worth and allocation only; MF screens unchanged; property net of linked loans
by family share; loans already netted are not shown again as liabilities; the share tiles read "of
tracked wealth" until Equity and Fixed Income are live. Rough entries count, with a footnote
("includes 2 rough entries").

## 8. API surface

The intern's list stands (member route plus aggregate route over one function, money as strings,
behind `get_data_user`, the real consent gate: 12.E.1). Additions **(v2)**:

| Method and path | Purpose |
|---|---|
| `POST /gold/holdings/bulk` | Locker list: many physical pieces in one call |
| `POST /assets/quick-capture` | Rough gold and property entries from the post-import prompt |
| `POST /gold/holdings/{id}/exchange` | Old-gold exchange (closes old, opens new) |
| `GET /gold/estimate-cost?grams=&purity=&form=&date=&precision=` | Preview of the estimated cost before saving |
| `GET /metals/rates?metal=gold&purity=24k&from=&to=` | Rate line for the benchmark card and price history |
| `GET /places/pin/{pin}` | Offices (localities), district, state, index city from `pin_directory` |
| `GET /real-estate/estimate?pin=&type=&anchor_value=&anchor_date=` | Index estimate preview in the add flow |
| `GET /real-estate/stamp-duty?state=&price=&buyer=` | Stamp duty preview |
| `POST /loans/solve` | Pure calculation: three of four loan terms in, the fourth out |
| `POST /real-estate/properties/{id}/rent-check` | Renewal answer (same, changed, vacant) |

## 9. Jobs

| Job | When (IST) | Does |
|---|---|---|
| `refresh_metal_rates_daily.py` | 07:00 daily or later, after `explore-nav-topup` (06:17) | Calibrates new disclosures into `gold_etf_backing`, computes `metal_rates`, checks quality gates, emails on failure |
| `load_sgb_notices.py` | weekly, Monday 07:00 (proven: a plain script reads RBI's index and 211 notices; about 0.8 s a page, polite delays) | Reads RBI press releases for SGB redemption prices; writes anchors; closes matured holdings |
| `load_sgb_series.py` | once, then on each new tranche (none since Feb 2024) | Seeds all 67 tranches from the machine-extracted draft `research/data/2026-12-10-sgb-series-draft.csv` (built from RBI's HTML press releases; ISINs from NSE's public security list, 67 of 67 matched; 55 of 67 issue dates cross-confirmed, 12 flagged: tranches 1, 2 and 58 to 67, plus uncertain cells at tranches 1, 5, 25, 35, 50 to 55). A person reviews the flagged cells (about 1 hour) before load. The RBI "Outstanding SGBs" spreadsheet is **not used** (it returns a bot-check page). NSE's reuse terms for the ISIN list are unconfirmed: email drafted |
| `load_price_index.py` | quarterly, automatic for NHB (form-encoded POST: `reporttype=CITY, lookup=BOTH_INDEX, cityid, pincode=0, wardid=0, pricemtdid=2, locid=0, chkbefore1718=1`; no cookie was needed in the test, but send a browser-like user agent and the home-page cookie anyway); also the RBI all-India headline from press-release HTML (Q2 2026-27, 30 Nov: 120.50, +1.9% QoQ; revised every quarter, so store first-published and revised values) with a human glance of 5 minutes a quarter; RBI by hand as a cross-check (alert if the newest quarter is 120 days old) | NHB RESIDEX from the portal's JSON endpoints (`GetAllCity`, price-trend endpoints; session cookie only, no login or captcha; raw JSON kept for audit; alert on failed call, schema change or missing quarter). RBI HPI: all-India figure typed from the press release |
| `refresh_pin_directory_monthly.py` | 1st of month | India Post CSV from data.gov.in |
| `load_rr_<state>.py` | by hand each 1 April | **Delhi only for now**: its rate notification is a 5-page scan keyed by hand (8 locality categories). Haryana and UP are scanned Hindi PDFs needing OCR (deferred); Karnataka untested; Maharashtra is lookup-only (user-assisted deep link). See the plan's Ready Reckoner chapter |
| `asset_reminders_daily.py` | 08:00 daily | An event **generator that calls `notifications.notify()`** (new kinds, shared family budget, quiet hours: 12.D, 12.F.5); not its own email sender. Owner: phase F builds the kinds and the generator skeleton; G2 and R2 add their events |

All through `run-job.sh` (failure email), added to `deploy/leapswitch/crontab.leapswitch`.

## 10. Integration hazards (unchanged from the intern's section 9, plus two)

Account deletion cascade (a test per table), member merge (owner shares still total 100 after a
merge), Head of Family transfer, consent gate, dual-dialect migrations, price-job failure handling.
**(v2)** The derived gold rate must never be computed from a gold ETF whose NAV is stale (a missing
NAV day must drop that ETF, not reuse yesterday). **(v2)** GODL-India attribution for the PIN data
must appear in the app's data-sources page.

## 11. Spikes before build (Phase 0): results of 1 Dec 2026

| Spike | Question | Pass condition | Result |
|---|---|---|---|
| 0a | Do NSDL and CDSL statements parse and how are SGB and gold ETF lines labelled? | Lines found with ISIN and units on the owner's real files | **Not finished: needs one of the owner's statements.** casparser returns demat holdings only (no cost, no transactions). A gold ETF printed under Equities likely parses; the "Government Securities" section, where an SGB probably sits, is deliberately skipped. Public samples of an SGB line were not found. Report: `research/2026-12-01-spike-0a-demat-statements-gold-lines.md` |
| 0b | Can RBI HPI and NHB RESIDEX be loaded by script? | One quarter of each loaded | **NHB: yes** (portal JSON, 50 cities, about 51 quarters for Pune). **RBI city series: no, manual** (press releases have headline figures only; city data sits behind an encrypted portal). Reuse terms unclear for both. Report: `research/2026-12-01-spike-0b-rbi-hpi-and-nhb-residex.md` |
| 0c | Is the derived gold rate accurate? | Median abs error ≤ 0.75% vs RBI SGB anchors | **PASS: 0.14% median, 0.44% max (27 tests)**; disclosure quantity is grams. Report: `research/2026-12-01-spike-0c-gold-rate-accuracy.md` |
| 0d | Which states' Ready Reckoner PDFs parse cleanly? | Delhi plus one more state loaded | **FAIL as written:** every government PDF tried is a scan with no text layer. Delhi (5 pages) can be keyed by hand; Haryana and UP are Hindi scans needing OCR; Karnataka's mirror returned 403; Maharashtra's IGR site failed certificate checks from the test machine, so its page and terms were not read. Report: `research/2026-12-01-spike-0d-ready-reckoner-pdfs-and-maharashtra.md` |

### Re-run on 10 Dec 2026 (owner: "can't you do it without a human file?")

| Spike | Result 10 Dec | Reports |
|---|---|---|
| 0a demat | **Out of the program.** casparser 1.3.0 read in full and run on third-party fixtures and synthetic variants: gold ETF line parses as a fund-type row; SGB row read as an `Equity` (NSDL skip holds only when no column-header row follows the Government Securities heading; CDSL has no skip list). Real layout unknown: no public sample exists. Backlog test by a teammate | `research/2026-12-10-spike-0a-v2-demat-public-samples.md` |
| 0b index and masters | NHB re-tested and **longer than first found** (BY2018 51 quarters, BY2024 33). RBI headline scriptable; RBI city series not. **SGB master 67/67 and ISINs 67/67 built without the RBI spreadsheet** | `research/2026-12-10-spike-0b-v2-no-manual-sources.md`, `research/data/` |
| 0c gold rate | **PASS holds on raw RBI HTML**; all 28 anchors verified; rules tightened (section 4.2b) | `research/2026-12-10-spike-0c-v2-verification.md` |
| 0d Ready Reckoner | IGR checked in a real browser: see section 6.2 below | plan, "Maharashtra Ready Reckoner" chapter |

## 12. Rules and conventions fixed by the 10 Dec Opus review

*Three independent Opus reviews (consistency, codebase fit, maths/privacy/legal) were run on 10 Dec; reports in
`review/`. Everything below is a decision recorded in the spec, so engineers do not have to guess. Where this
section disagrees with an earlier section of this spec, **this section wins**. Items marked (owner) were decided
by the owner on 10 Dec.*

### 12.A Family totals, double counting and rough entries

1. **Family performance rule.** Family P/L, return %, XIRR, "Same money in gold", RE appreciation % and the family
   yield use **only holdings whose cost basis is `purchase` or `estimated_from_rate`**, on both the value side and
   the cost side. Rough, unknown-cost and gift holdings count in **Total value** (owner N1) but not in performance.
   The tile footnote names what is left out ("Returns exclude 2 holdings without a cost (₹26 L)"). Gift holdings show
   "since received" on their own row only. Without this rule a rough "about 200 g" entry makes the family P/L jump by
   its full value and the family XIRR fail to solve.
2. **Rough entry refinement.** A rough entry is replaced, never duplicated. While a rough entry exists for a member
   and class, every add, locker-list save or new property asks "Is this part of your rough entry of about 175 g?"
   Yes reduces the rough gold by the fine grams added (or replaces the rough property). Add a test for both.
   Quick-capture "500 g+" has midpoint **600 g**. A rough property is created with `value_mode = fixed`.
3. **Home "Gold" formula.** Home Gold = MF look-through gold (which already contains Gold Funds, folio gold ETFs and
   the gold sleeve of multi-asset funds) **plus Gold-module assets whose `source` is not `mf_link`**. The "By source"
   dialog reconciles to the Gold page with a line "gold inside other funds". Only the **instrument view**
   (`dashboard/instrument_allocation.py`) moves gold funds out of "Mutual Funds". Relabel Home's `real_estate`
   ("Real Estate (REITs and InvITs)") so InvITs are not counted as real estate. Merge module values at read time (Home
   reads stored sections) and add a `by_source` field instead of renaming stored keys. Aggregator test: sum of
   classes = tracked wealth; a CAS-held gold fund appears once.
4. **Gross vs net.** Allocation donuts use gross values; the net-worth tile uses net. A negative net property value
   never breaks the donut or the "share of tracked wealth".
5. **Duplicate property warning:** same PIN + type + price within ±10% across two members asks "Is this the same
   flat?".

### 12.B Gold conventions

1. **Unit splits.** New table `scheme_corporate_actions` (`scheme_id, action_date, kind=split, ratio_num, ratio_den,
   detected_by, confirmed_by, confirmed_at`). The 3x NAV-break detector proposes; a person confirms in the admin site.
   On confirmation, units on manually typed holdings are rescaled with a visible row "Units adjusted for 10:1 split on
   6 Feb". Four splits happened in 2026 and ten in 2015 to 2022, so this recurs. (GR-37.)
2. **Grams per unit** is derived: `grams_per_unit = NAV(t) ÷ price_per_g(t)` from the calibrated ratio. Disclosures
   are a cross-check only (they do not give units outstanding, and HDFC, ICICI, Kotak and Axis are hand-import
   houses). `gold_etf_backing.ratio` is `NUMERIC(20,8)`.
3. **Estimated cost.** Use the monthly average rate for month precision and the annual average for year precision
   (not one arbitrary day: a 1 July guess can be ±15% off). For dates before 2007 use RBI's annual domestic gold price
   table (Handbook of Statistics, from 1984-85, attribution to RBI), labelled "annual average". (GR-41.)
4. **SGB interest** is on the **nominal** issue price (online buyers too). Each payment is rounded half-up to paise.
   Half-year dates clamp to month end (issue days 29, 30, 31 and the 28/29 Feb cases: tranche 61 and tranches 1, 3, 5,
   12, 33). The final half-year interest is paid at maturity.
5. **Automatic redemption** asks once "Did you still hold this bond on <date>?" (default yes after 30 days) before
   closing the holding, so a bond sold on the exchange never gets a phantom redemption. Past holdings are kept even if
   the sale action is cut.
6. **Lots.** Partial sale or exchange uses **FIFO by purchase lot** (as the MF module). Old-gold exchange writes **one
   credit amount on both sides** (`exchange_out` and `exchange_in`) so family XIRR has no phantom flow.
7. **Same money in gold** excludes estimated, gift, rough and unknown-cost holdings (for estimated holdings it would
   compare the rate with itself).
8. **Product copy for the rate:** "Unifolio's estimate of the 24K (999) gold price, before GST and making charges.
   Usually within 0.5% of the market benchmark. Jewellers' buy and sell prices differ." **Never name IBJA in product
   copy** and do not claim "within 0.2% of IBJA". The 0.14% median stays in internal reports; the honest ranges are in
   `research/2026-12-10-spike-0c-v2-verification.md` (up to 0.88% when freshly calibrated, 1.0 to 1.3% after 100 days).
9. **Golden fixtures.** The PDF gives no purchase dates for the Gold Fund (₹2,71,200) or the coins ("bought in 2018").
   The dates implied by their own XIRRs (coins 10 Nov 2018, fund 17 Nov 2020) give a **family XIRR of 20.72%**, not
   20.74%. Fixtures are authored as a file with every dated cash flow for both X families (including purchase dates and
   loan terms for Kothrud, Andheri, FC Road and Lonavala, which the RE PDF gives only as totals); the 0.02-point
   deviation is a stated, recorded deviation. Assertions use tolerances: percentages ±0.01 point, money to the rupee.
   Loan golden figures: see 12.C.1.

### 12.C Real estate conventions

1. **Loans.** EMI is shown rounded half-up to the rupee; the balance estimate uses the EMI as typed. The PDF's golden
   ₹45,00,648 after 63 EMIs needs the **unrounded** EMI (₹44,692.90); with ₹44,693 it is ₹45,00,640.04, so the golden
   test passes the unrounded EMI and a second test records the rounded result. Tenure from a rounded EMI is
   ceiling(n) with a smaller last EMI. k = number of EMI dates from the first EMI date up to and including today.
   Edge cases: rate = 0 (EMI = L ÷ n); EMI ≤ L × i (no tenure exists: reject with a message); solved rate outside 0 to
   30% (reject). Add the wording "may be off if your rate changed or you prepaid" to the 6-month nudge.
2. **RR worked example:** exactly ₹1,07,02,341 and +26.14% (the PDF rounds to 1,07,00,000 and 26.2%).
3. **Index estimate.** (a) **Applied continuously from the typed value's date** (owner, 10 Dec), never as a one-day
   jump at 12 months: from the day a property is in `follow_index` mode, each new index quarter moves net worth.
   (b) A quarter's index is an average, so map it to **mid-quarter**, not quarter end. (c) Series: BY2024 from Jun 2018
   on; BY2018 before that, linked by one ratio at Jun 2018 (the overlap mean), stored in `app_settings`; all NHB
   values are integers in BY2013 and BY2018 (±0.7% quantisation at Pune 2013), so no estimate is offered before
   Jun 2013 and estimates reaching back more than 10 years carry a "lower confidence" chip. (d) Use the
   **assessment** series only: the `_MARKET` series ends Sep 2024. (e) Key `(index_code, geo_code, period_end,
   vintage)` so first-published and revised values both exist; a revision silently changes shown estimates with an
   "index revised" note. (f) The label shows the quarter ("NHB RESIDEX Pune · Jun 2026").
4. **Reminders reference value (RR-13).** In `follow_index` mode the one-tap test compares the new estimate with the
   **last typed value** (not the estimate).
5. **Old purchases.** When no index covers the anchor date or the purchase is over 5 years old, the add flow asks one
   optional field, "Worth about today?" (RR-37), and appreciation is hidden for purchase-price-only values older than 5
   years.
6. **Ownership and loans.** Loans default to ownership share; an optional **borrower share** handles a sole borrower on
   a flat co-owned with an outside sibling (RR-38). Outside co-owners are entered as a **relation** ("Sibling"), not a
   full name; tenant names are never asked. Share columns: `NUMERIC(7,4)` (thirds), with one row allowed to take the
   remainder.
7. **Stamp duty rules** are keyed by `state_code, property_kind (residential, commercial, land), area_kind,
   buyer_kind, effective_from, source_notification_url`. The women's concession applies to residential property only
   and is lost with a male co-owner on the deed (sources dispute joint-with-a-woman: 6.5% vs 7%). Mumbai is 6% (no
   local body tax). **Seeded states: Maharashtra and Delhi only**; elsewhere "not available: add the amount". The
   source is the state notification, not a lender guide. A fixture overrides the pre-fill (the RE PDF's ₹5,00,000
   versus the computed ₹5,55,000).
8. **Launch gate for the NHB estimate.** No NHB-based estimate in production without NHB's written yes. The
   fallbacks are the RBI all-India headline (reproducible with acknowledgement; ask RBI because a derived estimate is a
   "modification") or no estimate (`value_mode = fixed` plus reminders). A hand-typed copy of NHB data is still NHB
   data and is **not** a fallback.
9. **Data minimisation:** `property_details` stores PIN and locality; no street address, latitude or longitude unless a
   feature needs it.
10. **PDF fidelity items to map** (previously dropped without a reason; each becomes a requirement or a recorded
    difference): advisor target band for gold (GR-42, G2, optional); resale deduction % (GR-43, G2); the "new jewellery
    shows a loss" explanation line; tap-to-drill and slice filters; "Last professional valuation" tile; source badge
    colours; "Not rented: add rent"; rented-yield table; "Commercial Property" and Residential "Other" types;
    valuation source "Other". The RE loan "Current outstanding *" is estimated unless typed (recorded difference);
    gold "Amount paid *" is optional (estimate paths); Gold Fund manual entry is statement-only (recorded difference).

### 12.D Reminders (shared budget)

One reminder budget per family: at most one prompt a week and a monthly digest; snooze per asset; SGB early-exit
reminders are opt-in; wording is neutral ("Early redemption window opens 21 Feb", never "decide"). Property reminders
combine: the 12-month nudge (RR-14) and the index reminder (RR-13a) are **one** message ("We are estimating your flat
from the city index. Update it for a more accurate net worth.") sent at 12 months and every 6 months after. A typical
three-property, four-SGB family would otherwise receive 10 to 15 prompts a year. Reminders go through the existing
notification system (12.F.5).

### 12.E Privacy, consent and estimates

1. **Consent (owner, 10 Dec: both).** A **separate feature consent** (a new `ConsentPurpose` published from the admin
   site like the Vault; asked when the user first adds gold or property) **and** a Privacy Policy wording update at the
   next planned bump. Native Postgres enum values need an `ALTER TYPE ... ADD VALUE` migration (precedents 0068, 0077).
   Every new route uses `get_data_user` (the real consent gate), never `get_current_user`.
2. **DPDP Act 2023 and Rules 2025** (verify the commencement dates with counsel): notice that itemises the new data
   (holdings, locker contents, property location, loans, rent); withdrawal as easy as consent; erasure across all new
   tables; breach notice. **Minors:** gold in children's names needs verifiable parental consent; ask the owner's
   counsel how to model it before the minors flow. Outside co-owners and tenants are third-party data principals
   (relation only, see 12.C.6).
3. **Locker list sensitivity.** Locker items, weights and "bank locker or home" never appear in notifications, email
   digests or the PDF export by default.
4. **Estimates are never valuations.** Every exported estimate carries its label and "Not a valuation; not for tax,
   loan, legal or sale purposes". Index wording: "Your value moved with the NHB Pune city index; your home may
   differ." Show the index quarter. Ready Reckoner card: "Reference rate for stamp duty, not market value".
5. **N5** needs a fresh, separate consent and k-anonymity plus noise (not only "10 per PIN"); out of this program.

### 12.F Codebase integration (the code as of 10 Dec: base on the Explore line)

1. **Base branch and migrations.** Real heads: `leapswitch-redesign` 0054 (docs only), `mf-rc` 0069, `debt-rc3` and
   `batch/debt-fixes-2` 0071, `explore-rc` and `batch/x4` 0083. The lines have split. `tests/test_migrations.py` enforces
   one linear numbered chain, so **no migration number is ever written into a plan**: each lane drafts
   `XXXX_gre_<name>.py` and the orchestrator assigns the next free number at merge. Base on the Explore integration
   line after it merges `batch/debt-fixes-2`.
2. **Categorical columns** use `String` + `CheckConstraint` (as `tax.py`, `vault.py`, `journal.py`, `stored_objects.py`),
   **not `enum_column`** (native Postgres enums need a migration per new value). `Uuid` keys, `Numeric` money,
   `JSON().with_variant(JSONB)`.
3. **Settings and admin exist.** Use `app_settings` + `KNOWN_SETTING_KEYS` (staleness limits, making %, purity factors,
   reminder timing, the NHB link ratio) and `feature_flags` `gold` and `real_estate` for rollout (the route flip must be
   flag-aware: `ShellRoute` has no flag field). Reference tabs in the admin site (`refdata.edit`) for `sgb_series`,
   `stamp_duty_rules` and Delhi `rr_rates`, or at least read-only tabs plus a seed migration. **Drop `app_config` and
   re-decide Q14**: no new admin screen. The drift coefficient is not a human setting: store it in
   `metal_rate_calibrations` with its fit inputs.
4. **Jobs.** The daily NAV job refreshes held schemes and category peers only; all schemes are topped up by
   `explore-nav-topup` at 06:17 (30 minutes, Explore line only). Run `refresh_metal_rates_daily` **at 07:00 or later**,
   or read the gold ETFs from AMFI NAVAll itself; it refuses a NAV not dated t. Register every job in
   `job_catalog.CATALOG`. Every outside host (RBI pages, NHB RESIDEX, data.gov.in, NSE, IGR/e-ASR deep links) must be
   added to the `source_watch` registry or its coverage test fails; reuse `analytics/rbi_release_discovery.py` for SGB
   notices.
5. **Reminders go through notifications:** `notify()` with new kinds (`sgb_maturity`, `asset_value_stale`,
   `rent_renewal`, `loan_balance_stale`) seeded by migration and `KIND_SEED`, quiet hours and the weekly cap. Copy the
   pattern in `services/tax/reminders.py`. Reminder state lives in notifications, not in a new table.
6. **Lifecycle.** (a) Erasure and export: add an `assets.privacy` module (`delete_for_user`, `export_for_user`), register
   **every** new table in `admin/user_data.USER_DATA` (children first; add `asset_id` and `liability_id` to `_scope`),
   call it from `hard_delete_expired_accounts`, and add a Postgres cascade test (deletion is table by table, not FK
   cascade). (b) Member removal: owning any `asset_owners` row makes `removed_with_last_import` false; `_remove_member`
   calls `assets.privacy.on_member_removed`; `asset_owners.household_member_id` is `ondelete=RESTRICT` so a missed path
   fails loudly. (c) Member merge: owner shares are summed when both members own the asset (`on_member_merged` hook);
   `UNIQUE(asset_id, household_member_id)`. (d) Head of Family moves no data; respect the member lock and the consent
   gate.
7. **Share sums:** the cited precedents were wrong (migrations 0002 and 0050 contain no deferred constraint). Enforce
   "sums to 100" in the service and test it on both dialects; a Postgres constraint trigger would be a new pattern for
   review.
8. **Disclosure retention:** `analytics/portfolio_disclosure_retention.py` hard-deletes batches older than 6 months, so
   `gold_etf_backing.disclosure_batch_id` is nullable with `ondelete=SET NULL`, and grams, fineness and value are copied
   into `gold_etf_backing` (it is the audit row).
9. **Frontend.** `lib/format.ts` already has `formatRupees` and `formatCompactRupees`; add only grams and area helpers.
   `lib/dataDates.test.ts` fails on any hard-coded "as of" or "as on": add `DataDateKind`s (`goldRate`,
   `propertyValue`, `priceIndex`) to `lib/dataDates.ts`. No data-sources page exists: add one (GODL-India attribution,
   RBI, NHB); the Explore methodology route could host it. `/liabilities` stays a placeholder; keep the "greyed,
   already netted" rule for when it exists.
10. **Documents.** Vault stays the future home for property documents (`vault_documents` has `CHECK scope = 'mf'`; a
    `property` scope is room for later). For this program: notes only. Decide hard delete versus `deleted_at` for
    "remove a mistaken entry" (the Vault and stored-object pattern: soft delete).
11. **Docs to update in phase F:** ADR-008 (updated 10 Dec; accept before build) and
    `Docs/PRDs/Database-Schema-Unifolio.md` (it has no vault, tax or notifications tables either).
12. **Day-one verification:** see PROGRAM-SCOPE section 6.
