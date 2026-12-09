# Gold and Real Estate: integration plan, data-automation research, timeline

Date: 2026-11-21. Status: PLANNING ONLY. Nothing built, no code or schema touched.
Inputs: `Unifolio_Gold_Analytics_Requirements.pdf` (v1.0, Oct 2026), `Unifolio_Real_Estate_Analytics_Requirements.pdf` (v1.0, Sep 2026), a read of the backend, database, frontend, jobs and docs of this repo, and web research done on 2026-11-21.

Evidence tags used below: **[V]** read at the source or quoted by a source in search results; **[S]** secondary or vendor page; **[I]** inference or prior knowledge, not checked today; **[CODE]** read in this repo. Anything we could not confirm is marked "could not verify" and listed in section 9. Nothing here is legal advice; every licence point needs a written answer from the data owner.

---

## 1. Bottom line

1. **Gold can be mostly automatic. Real estate cannot.** Three of the four gold types already have a price feed in our stack (gold funds and gold ETFs through AMFI NAV; SGBs and physical gold need a gold rate). Real estate has no legal, free, automated per-property price anywhere in India. Manual entry stays the core, with smart pre-fill around it.
2. **The one gold feed we do not have is the IBJA rate**, which the PDF wants for SGB, physical gold and the 10-year history. IBJA's own site shows about 30 days, and IBJA sells a paid API with unpublished price and terms. A written enquiry to IBJA is the single most important action, and it costs nothing to send this week.
3. **A safe fallback exists for every gold feed** (section 4.9), so the build does not wait on IBJA or NSE answers.
4. **The "net worth" the two PDFs feed does not exist in the app yet.** Home and Portfolio are mutual-fund-only today [CODE]. The PDFs' 12.05 Cr example (equity, MF, gold, property, fixed income) needs a small new net-worth service. This is the largest hidden piece of work.
5. **Three conflicts between the PDFs and the codebase need an owner decision before building** (section 6). CLAUDE.md says stop and flag these, so they are flagged here.
6. **Rough size:** about 12 to 15 weeks for both modules through the PDFs' Phase 2, with Gold and Real Estate partly in parallel (section 8). External licence lead times run alongside from week 0.

---

## 2. What the two PDFs ask for (condensed)

**Gold** (4 types: SGB, Gold ETF, Gold Fund, Physical): add a holding in under a minute; dated buy/sell transactions; everything rolls to grams of fine 24K gold; current value, P/L, return %, XIRR (hidden under 1 year); SGB series master, interest schedule, maturity and early-exit reminders; physical gold by purity (24K 1.000, 22K 0.916, 18K 0.750, 14K 0.585) valued at IBJA rate with no making charges; family dashboard, type allocation, share of net worth (net of gold loans), 1/3/5/10-year gold return benchmark; every price shows source and date; stale after 3 business days. Phases: 1 core record, 2 SGB and physical depth plus gold loans, 3 analytics (history card, "same money in gold", statement imports). Tables listed in the PDF: gold_holding, gold_txn, sgb_series, sgb_interest, gold_rate, instrument_price, etf_gram_factor, gold_loan.

**Real Estate** (balance-sheet module): add a property in 2 to 3 minutes with 8 mandatory fields; total invested cost (price, stamp duty, registration, brokerage, renovation); valuation history, never overwritten, each with a source badge; appreciation and CAGR on actual days over 365; rent, gross and net yield (family yield is weighted); expenses; linked loans with EMI-based outstanding estimate and LTV; ownership shares and net worth contribution; Ready Reckoner reference (manual in v1); family dashboard with filters and growth-over-time; net or gross allocation toggle. Phases: 1 core record, 2 income and debt, 3 reference data. Tables: property, property_owner, property_cost, property_valuation, property_rent, property_expense, loan + loan_balance, rr_reference.

Both PDFs include worked test data sets (the X family). We should use them as golden fixtures; every total in them reconciles (checked: gold 40.00 L, 258.07 g fine, 3.3 percent; real estate 8.50 Cr, 6.40 Cr net, 53.1 percent).

---

## 3. What the codebase already has, and what is missing

### 3.1 Backend and database [CODE]
- FastAPI monolith, Alembic head **0054**, next free number **0055**. Money is always `Decimal` (`Numeric`), with `quantize_amount/units/nav` helpers. IDs are `Uuid`. Enums persist as lowercase strings; newer code prefers Text plus CHECK constraints over Postgres enums.
- Household model: `users` > `household_members` (one head per user). Data is scoped by member ids; every domain exposes paired routes `/household/aggregate/<x>` and `/household-members/{member_id}/<x>`, guarded by `get_data_user` and `require_member`. A new module copies this exactly.
- **Reusable as-is:** `xirr()` (pure Decimal Newton, bisection fallback, in `services/analytics/xirr.py`), `portfolio_xirr_display` (switches to "since purchase" under 365 days, which matches both PDFs' "hide under 1 year"), `modified_dietz`, `require_member`, the `FileStorage` protocol (local and S3-compatible), the job-script template, the cron and EventBridge patterns.
- **Not reusable as-is:** the `transactions` table (NOT NULL foreign keys to `folios`, `schemes` via folio, and `imports`; partitioned by year). Gold and property need their own tables. `calculate_dashboard_xirr` is MF-specific.
- **Reference vs user data** is a hard split in this repo. Gold rate history, SGB master, ETF gram factors, circle-rate and index tables belong in `models/reference.py` style (no user FK); holdings, transactions, valuations, loans belong to the member side.
- **Consent:** purposes are fixed (`portfolio_tracking_analytics` etc.). Storing property addresses, loans and deeds likely needs a consent-text review (section 7).

### 3.2 Net worth and allocation [CODE]
- There is **no net-worth service**. "Total value" on Home equals the mutual-fund total. The wealth graph is built from MF value series.
- Home allocation (`services/home/allocation.py`) already has live `gold` and `real_estate` rows, but these are **look-through exposure inside mutual funds** (gold ETF funds; REITs and InvITs, labelled "Real Estate (REITs and InvITs)"). They are not owned gold or property.
- Portfolio page (`instrument_allocation.py` and the frontend `features/portfolio`) already lists Gold and Real Estate as `coming_soon` buckets with colours and links to `/portfolio/gold` and `/portfolio/real-estate`. This is the natural place to flip them live.
- Existing docs: Home PRD and the Portfolio design doc explicitly say gold and real estate are **out of scope** and "no data model" exists. `decisions.md` (2 Nov 2026) records that gold and silver funds show printed returns only, no computed benchmark return.

### 3.3 Frontend [CODE]
- Routes are file-based (`shell/routes/*.route.tsx`). `portfolio-gold` and `portfolio-real-estate` exist as `status: "placeholder"`; flipping to `live` and pointing `page` at a feature folder enables the sidebar link. Tests that use `/portfolio/gold` as their placeholder example (`PlaceholderPage.test.tsx`) will need another placeholder.
- Conventions: per-feature `api.ts` with `authFetch`, hand-written data hooks returning `{status, data, error, retry}`, decimal strings for money, golden JSON fixtures from the backend, `scopeKey` dependency, `PageLayout` with scope picker. No react-query, zod or form library; forms are controlled `useState`.
- Helpers ready to use: lakh and crore formatting (`lib/format.ts`), decimal string maths, charts (`components/ui/charts`), dialogs, tables, `StepProgress`-style segments, `PartialDataBadge` for stale data.
- Other "coming soon" mentions to update when each module ships: the sign-up "connect accounts" list (`finishCopy.ts`, `ConnectAccounts.tsx`) and the profile planned-accounts list (`ComingSoonPage.tsx`).
- Design brief constraints that bite here: tabular figures, stale numbers must look visibly different, no false precision, no gamification, one flow for retail and HNI, light and dark parity.

### 3.4 Imports and feeds [CODE]
- CAMS/KFintech CAS: gold funds and gold ETF units held in a CAMS folio import like any fund.
- **NSDL/CDSL demat statements are rejected** (`ParseError("demat_cas")`). SGBs and exchange-held gold ETFs in demat therefore never arrive. A Phase 2 demat import was designed (Aug 2026 specs) but never built, and its design says a depository statement is holdings-only, with no cost basis or XIRR.
- AMFI `NAVAll.txt` is already ingested daily. Its categories include "Exchange Traded Funds (ETFs) - Gold ETF" and "Other Scheme - Gold ETF" (known split, alias fix deferred), so **gold ETF NAV and gold fund NAV history are already in `nav_history`.**
- Benchmark registry (79 NSE indices) can host a gold series without a new table, but needs: a new `source` value and CHECK-constraint migration, a non-NSE loader, a `family`, and a change to `benchmark_selection.py`, which currently states "no gold, silver... ever".
- Jobs: scripts in `backend/scripts/jobs/`, cron on the LeapSwitch VM (`deploy/leapswitch/crontab.leapswitch`), failure emails through `run-job.sh`, optional EventBridge entry for AWS. A new price job is one script, one crontab line, one Terraform map entry.
- Known constraints: AMC site blocking (Priority 1 in DEFERRED_FEATURES), "no access-control workarounds" rule, MF Central and Account Aggregator parked until an AMFI ARN partnership exists.

---

## 4. Gold: data sources, automation, cost

| # | Data item | Best source | Access | Cost | Licence risk | Verdict |
|---|---|---|---|---|---|---|
| 4.1 | Gold fund NAV | AMFI NAVAll (already ingested) | file, in stack | free | none beyond what we already carry | **Automatic now.** Needs only a gold flag on schemes (category plus name rule, since some gold FoFs sit under generic FoF headings). |
| 4.2 | Gold ETF price | AMFI NAV of the ETF (already ingested); alternative NSE/BSE closing price | file / licensed | NAV: free. NSE end-of-day data licence: INR 1,00,000 a year [V]; BSE could not verify | NSE: redistribution of licensed EOD data needs written consent [V]; scraping public pages: unresolved [V] | **Use NAV by default, label it "NAV".** ETF market price differs from NAV by a small premium or discount [I]. Ask NSE Data in writing before showing exchange prices. |
| 4.3 | IBJA daily rate (999/995/916/750) | IBJA website or IBJA's official paid API | website HTML twice daily; 30-day PDF; paid API | API price unpublished; enquiries to IBJA [V] | Site is "All Rights Reserved"; IBJA steers users to the paid API; no explicit scraping statement; robots.txt returns 404 [V] | **Email IBJA now** for price, history depth, redistribution terms. Do not scrape for production until answered. |
| 4.4 | Gold price history (1/3/5/10-year) | IBJA API (depth unknown); gold ETF NAV history (in stack) | in stack | free | low | **Use the longest-running gold ETF's NAV history as a labelled proxy.** This matches the owner decision R3.9. A reconstructed LBMA series is not viable: the free CSV source moved behind a licence in Nov 2025 [CODE doc]. |
| 4.5 | SGB series master (issue price, dates, rate, redemption price) | RBI press releases and calendars | PDF/HTML, no API | free | low (government notice, reuse terms not read) | **Seed by hand** (finite list of existing tranches, roughly 67 by our inference; scheme closed to new issues) and add a small checker for new RBI redemption notices. The PDF already says "admin maintained". |
| 4.6 | Gold ETF grams per unit | AMC factsheet / SID | PDF | free | low | **Curated table.** Gold BeES is about 0.01 g per unit [V, "approximately"]; the exact value drifts with expense deductions. |
| 4.7 | Physical gold value | IBJA rate times weight times purity | see 4.3 | see 4.3 | see 4.3 | Needs 4.3 or the proxy below. Label "indicative melt value". |
| 4.8 | Holdings import (SGB, ETF) | CDSL/NSDL statement; Account Aggregator; RBI Retail Direct; broker APIs | see below | see below | see below | **Later phase.** |
| 4.9 | Fallback if IBJA is slow or too costly | Derive 24K per-gram from a gold ETF's NAV divided by its grams factor | in stack | free | low | **Our inference, not verified:** it follows the domestic gold price but excludes GST and duty differences and depends on the factor staying current. Label "derived from gold ETF NAV", never "IBJA". Gives physical and SGB valuation on day one, swappable behind the PDF's `getPrice(instrument, date)` interface. |

### 4.8 Import routes for gold holdings
| Route | Status | Cost | Verdict |
|---|---|---|---|
| CAMS/KFintech CAS (gold funds, ETFs in a folio) | works today | free | Tag gold schemes so they move from the MF total to Gold (see conflict C1). |
| NSDL/CDSL demat CAS | rejected today; design exists, holdings-only, no cost basis | free | Build only if the equities Phase 2 is approved; it would also deliver SGB and ETF holdings. |
| Account Aggregator (Setu, Finvu, etc.) | RBI requires an NBFC-AA entity with INR 2 crore net owned fund [V]; a data user needs to be, or partner with, a regulated entity [I, could not verify FIU text]; CDSL exposes equity, MF, ETF [V], SGB coverage not confirmed; per-fetch pricing unpublished | quote needed | Long lead time. Not for the first release. |
| RBI Retail Direct | no holdings API found | free | Manual entry. |
| Broker APIs (Kite, Upstox, Groww, Dhan) | per-user login; cost INR 0 to about 500 a month per user depending on the broker [S, conflicting] | per user | Optional connector later. Not a core path. |
| Digital gold (SafeGold, Augmont, MMTC-PAMP), MF Central, DigiLocker, CDSL easi | not researched | n/a | Out of v1 scope in the PDF anyway; manual entry. |

### Cost summary for gold
- **Day one: INR 0** (AMFI NAV plus proxy history plus hand-seeded SGB master).
- **If we want exchange prices:** NSE EOD licence INR 1,00,000 a year [V] (BSE unknown).
- **If we want IBJA officially:** unknown, pending IBJA's reply.
- **Metals APIs** (spot gold, not IBJA): MetalpriceAPI free tier 100 requests a month, paid from USD 0.99 a month [V]; metals-api.com from USD 4.99 a month [V]; GoldAPI.io free tier reported at 1,000 requests a month [S, unverified]. These give global spot, which is not the Indian benchmark the PDF specifies, so they are a last resort for a rough check only.
- **Not recommended:** yfinance. Its README says "personal use only" and its data terms are Yahoo's [V]. The NSE scraping libraries (jugaad-data, nsepython) are unlicensed access and break often.

### Competitor behaviour for gold [V/S]
MProfit tracks SGB as a traded bond with manual or imported transactions and daily prices. INDmoney's marketing page claims it tracks physical gold, digital gold and SGBs but does not say whether this is automatic. Groww lists gold ETFs, funds, SGBs. Kuvera, ET Money, Dhan and Stable Money: could not verify. Reading: nobody automates physical gold; SGB is transaction-based everywhere.

---

## 5. Real estate: data sources, automation, cost

| # | Data item | What exists | Cost | Licence | Verdict |
|---|---|---|---|---|---|
| 5.1 | Per-property market value (AVM) | Consumer tools (Magicbricks PropWorth, Housing.com, Square Yards, 99acres) have no public API; B2B data from PropEquity, Propstack/Zapkey, Liases Foras, CRE Matrix, ANAROCK | quotes only; none published | enterprise contracts; portal terms not read, scraping treated as off-limits | **No automatic value in v1.** Ask Propstack/Zapkey and PropEquity for a quote only when the business wants an AVM. |
| 5.2 | Indicative value from a price index | RBI House Price Index (quarterly, transaction-based, about one quarter lag) [V]; NHB RESIDEX (39 to 50 cities, Sep 2025 release) [V] | free | official and public; reuse terms and exact city list not confirmed | **Best legal automation.** Offer "your cost grown at the city index" as a labelled *indicative* suggestion the user confirms, source "Index-based estimate". Never present as a valuation. |
| 5.3 | Ready Reckoner / circle rate / guideline value | State portals (Maharashtra eASR, Kaveri, Delhi, others): lookup only, many PDFs; no official API found; data.gov.in has only one patchy entry [V]. One vendor claims a land-records and rates API at 40 paise per call [S, unverified] | free (portals); 40 paise per call (unverified vendor) | portal terms for automation not verified | **Manual field in v1, exactly as the PDF says.** Later: a curated table for 6 to 8 big cities refreshed yearly (Maharashtra revises on 1 April [S]). Treat as a stamp-duty floor, never as market value. |
| 5.4 | Rent benchmarks | none free and official | n/a | listing portals prohibit scraping | **Compute yield from the user's own rent.** Optional static note on typical yields, clearly generic. |
| 5.5 | Transaction data (registered deeds) | Maharashtra IGR Index II (free search and paid e-search, no API or bulk feed found [V]); Zapkey (via Propstack); Telangana/Karnataka not verified | Zapkey/Propstack not published | scraping IGR likely breaches terms [I] | **Not for v1.** Possible licensed feed in a later phase. |
| 5.6 | Address, locality, PIN fill | Google Places/Geocoding: global 10,000 free a month then USD 5 per 1,000 [V]; India pricing 70,000 free then USD 1.50 per 1,000 [V]. Ola Maps: first 100,000 a month free, then INR 0.099 per request [V, page fetch failed, confirm]. Mappls: could not verify. OpenStreetMap Nominatim: 1 request per second app-wide, no typeahead, must cache and credit (ODbL) [V] | see left | Google/Ola have storage and caching rules [I] | **Own PIN-to-city/state table (download the India Post pincode directory once) plus Ola Maps or Google for address search.** Nominatim only for occasional backfill. |
| 5.7 | Loan balance and EMI | Account Aggregator can carry loan data in principle [I]; availability depends on each lender; Setu's published policy lists deposit products only [V, old page]; Finvu pricing not shown | quote needed | need regulated role | **Manual in v1** (the PDF already says so). Use the EMI formula in the PDF for the estimate. |
| 5.8 | Sale-deed and document extraction | Google Document AI OCR USD 1.50 per 1,000 pages (Form Parser USD 30) [V]; AWS Textract USD 0.0015 per page text, USD 0.05 forms [V/S]; open-source OCR weak on stamps and Indic scripts [I] | cents per document | DPDP obligations on stored deeds | **PDF puts OCR out of scope for v1.** Later: optional upload, OCR, user confirms. The existing `FileStorage` already handles encrypted uploads. |
| 5.9 | Land records (Bhulekh, 7/12, DILRMP, etc.) | state-specific, CAPTCHA-gated, fragmented | n/a | not verified | Manual. |

### Competitor behaviour for property
Could not verify any named competitor's property handling today. Our recollection [I] is manual-only or absent in MF-centred apps. Treat this row as unconfirmed until we check each app directly.

### Cost summary for real estate
- **Day one: about INR 0** (own tables, own PIN table, manual values, index-based suggestion).
- **Address search at scale:** free tiers cover early volume (70,000 Google India calls a month free [V]); beyond that, cents per user.
- **A true AVM or registered-deal feed:** enterprise licence, price on request. Budget as a separate decision.

### What if nothing automates? (the "easiest possible manual" design)
Real estate is mostly manual, so the user's effort is the product. Concrete proposals, all consistent with the PDF's golden rules:
1. **8 mandatory fields only**, 3 steps, rest optional (PDF). Pre-fill type and name from city plus type.
2. **Locality and PIN from one search box** (own PIN table plus Ola or Google). Typing a PIN fills city and state.
3. **Value starts at purchase price** (PDF), then one quarterly or yearly **"Update value" card** with a one-tap "Use index-based estimate (+8.2% since last update)" beside "Enter my own". Source is always saved with the value.
4. **Staleness nudge at 12 months** (PDF) with a single-field "Is it still about 1.35 Cr?" confirm, which stores a new dated record.
5. **Loan:** provider, amount, rate, tenure, start date; outstanding is estimated from EMI maths and the PDF's "use estimated 45.0L?" prompt appears after 6 months.
6. **Rent:** monthly rent and start date only; history kept automatically when the rent changes.
7. **Bulk help for advisors:** a CSV or spreadsheet template for adding many properties (our proposal, not in the PDF).
8. **Gold, similarly:** type, name search, quantity, date, price. SGB series pick auto-fills issue price, maturity and interest schedule; ETFs and funds pick from scheme search (already built for MF); physical gold needs only weight, purity and bill amount.

---

## 6. Conflicts and decisions the owner must make (flagged per CLAUDE.md)

| # | Conflict | Detail | Our recommendation |
|---|---|---|---|
| C0 | **Scope.** AGENTS.md says MF-only MVP and "don't build what isn't scoped". Home PRD and Portfolio design explicitly mark gold and real estate out of scope. | This work reverses that. | Owner confirms in `decisions.md` that Gold and Real Estate are now in scope, and where it sits against M3 (Batches K, F, E). |
| C1 | **Gold Fund double counting.** The Gold PRD says the Mutual Fund total must exclude Gold Funds and count them only in Gold. Today a gold fund is an ordinary MF scheme, inside the MF total and inside the Home "Gold" class via look-through. | Two decisions: (a) CAS-imported gold funds and ETFs move to Gold, or stay in MF and are *also shown* in Gold? (b) What do the existing Home gold and real estate (REIT) rows mean once owned assets exist? | Recommended: add an `asset_class` tag to schemes (gold flag by category plus name rule, since the current `bucket_class` misses gold FoFs under generic headings). Move CAS-imported gold funds and gold ETFs into Gold exactly once, as the PDF says. Rename the existing Home rows to "Gold exposure in funds" and "REITs and InvITs" so look-through and ownership are never confused. |
| C2 | **Net worth.** Both PDFs feed a family net worth with equity, MF, fixed income that does not exist. | Home total equals the MF total. | Build a small `net_worth` service that sums MF, Gold, Real Estate (and later other classes) with a per-class "included" flag. Home's wealth graph stays MF-based until gold and property get value-over-time series. Decide whether Home shows net worth or still MF value. |
| C3 | **Gold price sourcing.** The PDF specifies IBJA and exchange closing prices. We cannot confirm the licence for either, and the existing decision says gold history is printed-returns-only. | | Approve the fallback approach in 4.9 for launch, with IBJA swapped in if the reply is acceptable. Reverse the "printed returns only" decision only for the family's own gold benchmark card. |
| C4 | Real Estate "Phase 3 reference data" and "Document OCR" are out of v1 in the PDF. | Matches our research. | No conflict; confirm. |
| C5 | PDF numbers vs hard-coded examples. The Real Estate PDF already corrects the brief's CAGR (9.62 percent, not 10.3 percent). | | Use the PDF's corrected figures as test fixtures. |

---

## 7. Compliance and legal checklist
- **Written asks (send now, in parallel):** IBJA (API price, history depth, redistribution rights, contacts on its site); NSE Data and Analytics (EOD data for per-user valuation display; marketdata@nse.co.in); AMFI (confirm redistribution of NAV already ingested); Propstack/Zapkey and PropEquity (quote, only if the business wants an AVM).
- **No scraping** of 99acres, Magicbricks or other portals, no IGR bulk scraping, no CAPTCHA bypass. This matches the standing rule in DEFERRED_FEATURES: no access-control workarounds.
- **DPDP Act 2023** [I]: property addresses, loan data and deeds identify people. Add them to the consent text, keep purpose limitation, support deletion (the existing `delete_expired_accounts_daily` job and consent records are the hooks; new tables must be added to the deletion path). Treat a consent-text review as a task in Phase 1.
- **Account Aggregator** is a separate regulatory project (RBI NBFC-AA directions, INR 2 crore net owned fund for the AA itself [V]; whether Unifolio can act as a data user without a regulated partner is "could not verify"). Do not design around it for v1.
- **Not advice:** both PDFs' disclaimers go on every screen. Keep "indicative" labels on index-based values and "melt value" on physical gold.
- **SGB:** scheme closed to new issues; RBI continues redemption calendars [V]. Tax rules changed from 1 April 2026 for secondary buyers [V, secondary source]. The PDFs put tax out of scope; keep it out.

---

## 8. Integration architecture

### 8.1 Backend
**New tables (Alembic 0055 onward, one revision per module phase, up/down/up tested, SQLite and Postgres).**

*Reference (no user FK):* `gold_rate_history` (date, purity, price_per_g, source), `sgb_series` (isin, series, issue_date, issue_price, rate, maturity, redemption_price), `etf_gram_factor` (scheme or isin, grams_per_unit, as_of, source), `property_index_history` (index, city, period, value, source), `rr_reference` (can be user-side in v1; manual), `pincode_directory`.

*User side (hang off `household_members`):* `gold_holding`, `gold_txn`, `gold_loan`; `property`, `property_owner` (shares sum to 100 percent, validated), `property_cost`, `property_valuation` (append-only), `property_rent`, `property_expense`, `loan`, `loan_balance`.

Choices: Text plus CHECK constraints for type and source columns (not Postgres enums); `Numeric` with the repo's widths (add grams at 3 or 4 decimals); full precision stored, rounded only on display; every price and valuation row carries `source` and `as_of`. SGB interest schedule is *generated* from the series master, not stored per holding (PDF: "never typed in").

**Alternative considered:** one generic `manual_assets` table with a JSON payload, for speed. Rejected: both PDFs define specific analytics, ownership shares and append-only histories that a generic table would fight, and the repo's "Decimal everywhere, schema is exact" rule favours explicit columns. **Second alternative:** reuse `transactions`. Rejected for the NOT NULL foreign key reasons above.

**New code layout (mirrors existing domains):** `services/gold/` (units to fine grams, valuation, returns, XIRR via the existing `xirr()`, SGB schedule, price provider interface), `services/real_estate/` (cost, CAGR, yield, EMI estimate, LTV, ownership split, weighted family yield), `services/net_worth/` (sums classes, handles loans-netted-once and double-count rules), `api/gold.py`, `api/real_estate.py` (paired household and member routes, `get_data_user`, `require_member`), registered in `main.py`.

**Provider interfaces (as both PDFs require):** `getPrice(instrument, date)` for gold and `getReferenceValue(location, type, area)` for property, each returning value, source and as-of. Implementations: AMFI NAV, derived-from-ETF-NAV, IBJA (when licensed), manual; index estimate, manual RR, vendor (later).

**Jobs:** `refresh_gold_rate_daily.py` (06:10 IST, after NAV), `refresh_property_index_quarterly.py`, `check_sgb_notices_weekly.py`; each is one script, one crontab line, one `locals.jobs` entry in the scheduler Terraform. Use the existing `job_runs` table for health and `run-job.sh` failure emails. Staleness rule from the PDF: more than 3 business days old shows "price delayed".

**Net worth wiring:** flip Gold and Real Estate to live in `instrument_allocation.py`, add them to Home allocation as owned classes (distinct from look-through, see C1), include them in a new net-worth total, and invalidate the same caches the holdings code already invalidates on writes.

### 8.2 Frontend
- `features/gold/` and `features/real-estate/`, each with `api.ts`, `types.ts`, `fixtures/` (golden JSON from the backend, seeded with the PDFs' X-family data), `sections/`, `components/`, hook-per-section, tests beside every file.
- Flip `portfolio-gold` and `portfolio-real-estate` routes to `live`; add child routes (`holdings/:id`, `add`) as the MF pages do; extend `paths.ts` and its tests; update the placeholder test and the "connect accounts" and profile coming-soon lists.
- Add-holding and add-property as 3-step dialogs built from `components/ui/dialog.tsx` and `StepProgress`-style segments, with a small `useReducer` state machine (like `useImportFlow`).
- Dashboards: headline tiles, type or group allocation donut (reuse `AllocationDonut` patterns), holdings or property cards with status chips, filters (member, type, held in or use), growth-over-time chart, source badges and stale badges (reuse `PartialDataBadge` ideas).
- Indian formatting is already in `lib/format.ts`; add grams and area-unit helpers.

### 8.3 Imports
- Phase 1: manual only, plus CAS tagging so existing gold funds and ETFs flow into Gold (C1).
- Later: demat statement parser (reuse the existing Phase 2 design), Account Aggregator when a regulated partner exists, broker connector as optional.

### 8.4 Testing and process (per repo rules)
Test-driven. The PDFs' worked examples become golden fixtures: gold 258.07 g, 40,00,020 total value, XIRR rows; real estate 8.50 Cr, 6.40 Cr net, Baner flat CAGR 9.62 percent, EMI 44,693, outstanding 45,00,648. Model-orchestration skill applies: handoff doc per Codex task, adversarial review gate before done, whole-batch review at the end. Lane and worktree conventions follow the M3 plan.

---

## 9. Timeline and feasibility

Assumptions: one orchestrating Claude session plus Codex workers on separate lanes, one reviewer (the owner), no new hires. Weeks are working weeks and include review gates; they are estimates, not commitments.

| Week | Track | Work |
|---|---|---|
| 0 | Decisions and licences | Owner answers C0 to C3. Send the four written enquiries. Nothing built. |
| 1 to 2 | Foundation | Net-worth service design, asset-class tagging (C1), reference tables and migrations 0055 to 0056, provider interfaces, PIN directory load. |
| 2 to 6 | **Gold Phase 1** | Holding and transaction model, add flow for 4 types, valuation, P/L, return, XIRR, dashboard, allocation, net-worth feed, price job (proxy or IBJA), hand-seeded SGB master. Golden fixtures from the PDF. Feasibility: **high**, almost every data feed already exists. |
| 3 to 7 | **Real Estate Phase 1** (parallel, separate lane) | Add property, cost, valuation history, growth and CAGR, ownership shares, net value, feed to net worth, 3-step flow, address search. Feasibility: **high**, no external dependency. |
| 7 to 9 | Gold Phase 2 | SGB interest schedule, reminders, purity and making charges, gold loans. |
| 7 to 10 | Real Estate Phase 2 | Rent, expenses, yields, loans with EMI estimate, family dashboard and filters, growth-over-time chart. |
| 10 to 11 | Index-based suggestion | RBI HPI / NHB RESIDEX ingest and the "use estimate" card. Feasibility: **medium**, because the exact city coverage and reuse terms need confirming. |
| 11 to 13 | Gold Phase 3 | Benchmark card (1/3/5/10-year on proxy or IBJA), "same money in gold", optional demat import if approved. |
| 13 to 15 | Hardening | Consent text and deletion path, whole-batch review, staging deploy, manual QA, stakeholder demo. |

**Totals:** Gold alone about 8 to 10 weeks; Real Estate alone about 8 to 10 weeks; both with parallel lanes about 12 to 15 weeks. **Slip risks:** IBJA or NSE reply (mitigated by the proxy fallback), the net-worth service scope (C2) growing, Codex-lane reviews, and the owner's availability for C-decisions.

**Feasibility by item:** Gold core automatic valuation, high. SGB master by hand, high. Physical gold on IBJA, medium (licence) with a high-feasibility fallback. 10-year gold history, medium (proxy only unless IBJA grants it). Real estate manual core, high. Real estate automatic valuation, **not feasible legally or free in v1**. Account Aggregator loans, low for v1 (regulatory). Demat import for SGB, medium and tied to the equities Phase 2.

---

## 10. Research coverage and honest gaps
Researched: IBJA, NSE data licensing, AMFI (internal), RBI SGB notices, Gold BeES factor, metals APIs, Kite and other broker APIs, Account Aggregator rules and pricing, MProfit/INDmoney/Groww gold, real estate portals and vendors, RBI HPI, NHB RESIDEX, state Ready Reckoner portals, IGR, Zapkey/Propstack, geocoding providers, OCR pricing, scraping tools and legality, DPDP.

**Could not verify (check before relying):** IBJA API price and history depth; BSE redistribution policy; AMFI redistribution terms; Yahoo's own data terms; GoldAPI.io and Metals.dev INR pricing; Setu and Finvu pricing and FIU eligibility text; SGB coverage on Account Aggregator; MF Central, DigiLocker, Digio, CDSL easi, NSDL APIs; digital gold APIs; Kuvera, ET Money, Dhan, Stable Money gold features; all competitor property features; Ola Maps and Mappls current terms; PropTiger, NoBroker, Kyub, Knight Frank, JLL data products; individual state portal terms; RBI HPI city list and reuse terms; the "40 paise per call" land-record vendor; exact SGB tranche count.

Some search tools returned thin results, and several vendor pages failed to load. Every figure marked [S] or [I] should be re-confirmed first.

---

## 11. Immediate next steps (no code)
1. Owner decides C0 to C3.
2. Send the written enquiries (IBJA, NSE Data, AMFI, optional Propstack/Zapkey).
3. Re-verify the "could not verify" items that gate the build: IBJA, NSE/BSE, RBI HPI coverage and reuse, Ola Maps terms.
4. Write the design doc (`Docs/superpowers/specs/`), run the builder check, then the implementation plan per the brainstorming and writing-plans flow.
5. Add the decisions to `decisions.md` and a pointer in `DEFERRED_FEATURES.md`.
