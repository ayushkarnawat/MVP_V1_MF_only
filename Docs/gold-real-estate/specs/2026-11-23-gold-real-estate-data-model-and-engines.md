# Gold and Real Estate: data model, in-house engines, APIs and jobs

*Spec, 23 Nov 2026. Status: proposed, not built. Companion to `Docs/gold-real-estate/prds/PRD-07-Gold-Tracker.md` and
`Docs/gold-real-estate/prds/PRD-08-Real-Estate-Tracker.md`. Replaces the "Data model" pages of both requirement PDFs,
which were written without the codebase. Builds on the intern's workbook
(`Docs/gold-real-estate/plan/2026-11-21-gold-real-estate-plan.html`, Data & backend tab); where this spec
differs, this spec wins and the difference is called out. Architecture decision: ADR-008 in
`Docs/PRDs/ADR-Technical-Stack-Decisions.md`.*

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
| Migrations | Alembic head 0054 on `leapswitch-redesign` (M3 lanes may add more) | Take the next free numbers at build time; each migration tested on SQLite and Postgres |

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

`asset_id`, `household_member_id` (nullable), `external_label` (nullable), `share_pct NUMERIC(5,2)`.
Rows sum to 100 per asset (service rule; deferred constraint trigger on Postgres, service-only on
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
`district`, `state_code`, `address` (optional), `lat`, `lng`, `area_sqft NUMERIC(18,4)`, `area_basis`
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
| `metal_rate_anchors` | `anchor_date, metal, price_per_g_999, kind (sgb_issue, sgb_premature_redemption, sgb_final_redemption, rbi_statistics, ibja_licensed), sgb_series_id, source_url` | `load_sgb_notices.py` (RBI press releases), `load_metal_anchors.py` | RBI press releases and statistics (public) |
| `gold_etf_backing` | `scheme_id, as_of_date, grams_held, gold_value, nav_on_date, ratio (price per g ÷ NAV)`, `disclosure_batch_id` | step 1 of the daily rate job, from `scheme_holdings` | AMC monthly disclosures (public, already ingested) |
| `sgb_series` | `id, name, tranche_code, isin, subscription_from/to, issue_date, issue_price, online_price, rate_pct, maturity_date, first_premature_date, interest_dates (derived), source_url, is_active` | `load_sgb_series.py`, once, then on each RBI notice | RBI press releases |
| `price_index_series` | `index_code (rbi_hpi, nhb_residex_assessment, nhb_residex_market), geo_code, geo_name, geo_level (city, all_india), period_end, value, base_period, is_provisional, source_url, loaded_at`. PK `(index_code, geo_code, period_end)` | `load_price_index.py` (quarterly; RBI from DBIE export, NHB from its press-release PDF) | RBI and NHB public releases |
| `pin_directory` | `pin, office_name, office_type, district, state_code, lat, lng, lgd_district_code, lgd_subdistrict_code`, `index_geo_code` (nearest index city) | `refresh_pin_directory_monthly.py` | India Post via data.gov.in, GODL-India (attribution required) |
| `rr_rates` | `state_code, fy, district, zone_code, zone_label, property_kind, rate, unit, area_basis, adjustments_json, source_url` | `load_rr_<state>.py` per state, yearly | Delhi keyed by hand; other states only if a file proves usable (spike 0d) |
| `stamp_duty_rules` | `state_code, effective_from, area_kind (urban, rural, metro_cess), buyer_kind (male, female, joint), duty_pct, cess_pct, registration_pct, registration_cap, source_url` | hand-maintained seed file reviewed yearly | State notifications |
| `app_config` | `key, value_json, updated_at` | scripts | Staleness limits, purity factors, default making %, reminder timing (intern's Q14: no admin screen) |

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
   `refresh_metal_rates_daily` runs at 06:30. The rate shown on any morning is yesterday's, labelled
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
   in `app_config`, and apply `exp(drift × years since calibration)`. Without it a 6-anchor-old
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
7. **How we state accuracy.** The label is "Unifolio gold rate (indicative)", typically within about 0.2% of
   IBJA 999 and within about 0.45% at worst in the test. Never "IBJA".

Caveats from the spike: anchor prices were read through a summarising fetch tool, not checked against the raw
RBI HTML (the build re-verifies them); raw IBJA daily prices were not seen; the four 2026 NAV unit breaks were
not checked against AMC notices. The error floor of 0.1 to 0.4% looks like IBJA-close versus NAV timing noise.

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
    label: str         # "Unifolio gold rate · 999 · derived from 14 gold ETF NAVs"
    low_confidence: bool
    stale_business_days: int
```

The chain is configured in `app_config`: `["ibja", "etf_nav_derived", "admin_manual"]` once a
licence exists, `["etf_nav_derived", "admin_manual"]` today. Physical gold also accepts a per-holding
`jeweller_quote` override (PDF section 03).

### 4.4 Gold calculations (`services/gold/`)

All PDF formulas unchanged (sections 02 to 11). Additions:

- **Fine grams**: SGB units = grams; ETF units × grams per unit (from `gold_etf_backing`, so the PDF's
  "gram factor from the AMC" is ours, not typed); Gold Fund value ÷ 999 rate (indicative); physical
  gross × purity.
- **Estimated cost** (`cost_basis_kind = estimated_from_rate`): fine grams × our 999 rate on the
  (approximate) date × (1 + default making % for the form: jewellery 12%, coin 3%, bar 1%, from
  `app_config`). Written as a `purchase` flow with `is_estimate = true`.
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
to its index city. NHB publishes three series (base 2013, base 2018, base 2024); store each as its own
`index_code`, chain-link BY2018 to BY2024 on their overlapping quarters (Jun, Sep, Dec 2025); the BY2013 to
BY2018 splice has no shared quarter and needs an assumption, so estimates that reach back before Jun 2018 are
flagged lower confidence. NHB reuse terms are unclear: the build waits for NHB's written reply (outreach 2).

Applies to residential flats and houses. Commercial and non-agricultural plots get the estimate only
with the label "Residential index used as a guide". Agricultural land gets none.

### 6.2 Other in-house valuation helpers

- **Value by rate per sq ft**: the user types the rate they know for their area; value = rate × area.
  Stored as a `rate_per_sqft` valuation with the rate in the note.
- **Ready Reckoner value**: `rr_rates` where we have ingested the state (Delhi only after spike 0d);
  otherwise the user types the zone rate from the state portal (we deep-link it) into
  `property_reference_values`. Arithmetic is the PDF's section 09.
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
behind `get_current_user` and the consent gate). Additions **(v2)**:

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
| `refresh_metal_rates_daily.py` | 06:30 daily, after `nav-daily` | Calibrates new disclosures into `gold_etf_backing`, computes `metal_rates`, checks quality gates, emails on failure |
| `load_sgb_notices.py` | weekly, Monday 07:00 | Reads RBI press releases for SGB redemption prices; writes anchors; closes matured holdings |
| `load_sgb_series.py` | once, then by hand | Seeds every tranche from RBI press releases |
| `load_price_index.py` | quarterly, automatic for NHB; RBI by hand as a cross-check (alert if the newest quarter is 120 days old) | NHB RESIDEX from the portal's JSON endpoints (`GetAllCity`, price-trend endpoints; session cookie only, no login or captcha; raw JSON kept for audit; alert on failed call, schema change or missing quarter). RBI HPI: all-India figure typed from the press release |
| `refresh_pin_directory_monthly.py` | 1st of month | India Post CSV from data.gov.in |
| `load_rr_<state>.py` | by hand each 1 April | **Delhi only for now**: its rate notification is a 5-page scan keyed by hand (8 locality categories). Haryana and UP are scanned Hindi PDFs needing OCR (deferred); Karnataka untested; Maharashtra is lookup-only (user-assisted deep link). See the plan's Ready Reckoner chapter |
| `asset_reminders_daily.py` | 08:00 daily | SGB maturity and early-exit reminders, valuation and loan staleness, rent renewal checks |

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
