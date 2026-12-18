# Unifolio glossary

**Status:** Current. **Last verified against code:** 2026-12-18 (`36a7d8f1`, Alembic 0099).

Terms are grouped by area and listed alphabetically inside each group. "Code:" points at where the term lives.
Where a definition is the app's own rule rather than the general market meaning, it says so.

## 1. Indian mutual fund and market terms

| Term | Meaning |
|---|---|
| **AAUM** | Average Assets Under Management for a quarter, published by AMFI per fund house. Loaded quarterly (`aaum-quarterly` job; table `scheme_aaum`). |
| **AMC** | Asset Management Company: the fund house (for example HDFC, SBI). A "fund house" in the UI. |
| **AMFI** | Association of Mutual Funds in India. Source of the scheme master, daily NAV file, TER, AAUM and market-cap lists. |
| **ARN** | AMFI Registration Number of a distributor. A regular-plan fund shows the ARN of the distributor who sold it (`arn_directory`, `services/dashboard/arn_lookup.py`). |
| **AUM** | Assets Under Management: total money in a fund. |
| **Benchmark / TRI** | An index a fund is compared with. TRI is Total Return Index (dividends included). The app has a registry of 79 indices (`benchmark_index_master`); a fund can show up to three. |
| **CAMS, KFintech** | The two registrars (RTAs) that keep unit-holder records and issue CAS statements. |
| **CAS** | Consolidated Account Statement: one PDF listing a person's mutual fund folios and transactions. Types: CAMS-issued, KFintech-issued, and MF Central. The main input to Unifolio. Code: `backend/app/services/import_/`. |
| **Category** | The SEBI fund category (for example Large Cap, Liquid). Funds are compared inside a category. The app also keeps its own classification (`fund_classification.py`, `fund_class_log`). |
| **Dividend (IDCW)** | Income Distribution cum Capital Withdrawal. The payout option of a fund. Dividends can be paid out or reinvested (`dividend_payout`, `dividend_reinvest`). |
| **Direct / Regular plan** | The same fund with two cost levels. Direct has no distributor commission; Regular pays one. Stored as `PlanType` (`direct`, `regular`, `unclassified`). |
| **Exit load** | A fee charged when units are redeemed within a set period. Used in the what-if tax and redemption calculator. |
| **Expense ratio / TER** | Total Expense Ratio: the yearly cost of a fund as a percent of assets. Loaded daily from AMFI (`ter-daily`; table `scheme_ter`). Shown as missing, with a reason, when not available. |
| **Factsheet** | A fund house's monthly PDF with fund manager, holdings and valuation data. Some are fetched automatically, about ten houses need a monthly hand import (see `DEFERRED_FEATURES.md`). |
| **Folio** | An account number with one fund house (or registrar) under which a person's units are held. One folio can hold several schemes. Table `folios`. |
| **Fund manager** | The person who runs a fund. Pulled monthly from factsheets (`scheme_fund_managers`). The "main manager" rule picks one per fund. |
| **Grandfathering** | The rule that, for equity assets bought before 1 February 2018, the cost for long-term gains is the higher of the real cost and the 31 January 2018 value (capped by sale value). Code: `backend/app/services/tax/grandfather.py`. |
| **ISIN** | The 12-character code that identifies a security or a fund scheme option. |
| **LTCG / STCG** | Long-term and short-term capital gains. For equity funds the holding period is 12 months; other fund types follow the tax rule set loaded in Admin (`tax_rules`). |
| **MF Central** | The industry platform that also issues CAS. Unifolio has a quota-controlled, flag-gated integration (`services/mfc_quota.py`); the live fetch is not enabled. |
| **mfapi.in** | A public site giving NAV history and scheme names. Used to enrich imports. |
| **NAV** | Net Asset Value: the price of one unit of a fund on a date. `nav_history` is partitioned and holds about 22 million rows. |
| **PAN** | Permanent Account Number (tax ID). Stored encrypted per household member for matching a statement to a person (ADR-004). Never logged and never in Vault metadata. |
| **Plan / option** | See Direct / Regular and IDCW. A *scheme* is one fund-plan-option combination with one ISIN. |
| **RBI notice (SGB)** | The RBI notices that give Sovereign Gold Bond series details and redemption prices (`sgb_series`; job `sgb-notices-weekly`). |
| **Registrar (RTA)** | CAMS or KFintech. The Vault can ask a registrar for statements (`statement_requests`). |
| **Scheme** | One mutual fund product, identified by ISIN and an AMFI scheme code. Table `schemes`. |
| **Scheme master** | The full AMFI list of schemes, refreshed daily (`scheme-master-daily`). |
| **SEBI** | The market regulator. SEBI publishes the register of intermediaries copied weekly into `intermediary_register` for the contacts directory. |
| **SGB** | Sovereign Gold Bond: a government gold bond. Gold module asset type. |
| **SIP** | Systematic Investment Plan: a recurring purchase (`purchase_sip`). Active-SIP views infer cadence from transactions. |
| **Stamp duty** | A charge on purchase of units (a transaction type `stamp_duty`) and, separately, on property registration (`stamp_duty_rules`). |
| **STT / TDS** | Securities Transaction Tax and Tax Deducted at Source, both shown as separate transaction rows in a CAS. |
| **Segregated portfolio (side pocket)** | Units of a troubled-debt portfolio split from the main fund. Matching and cost splitting: `services/segregation.py`. |
| **Switch** | Moving units from one scheme to another (`switch_out`, `switch_in`). |
| **XIRR** | Extended IRR: the annualised return of irregular cash flows. Unifolio's lead return measure (a decision of 24 Nov 2026: XIRR first, absolute "Returns" on the flip side). Code: `services/analytics/xirr.py`, `xirr_fast.py`. |
| **Absolute return** | Gain divided by invested money, not annualised. Shown as "Returns". |
| **Rolling returns** | Returns over every window of a fixed length (for example every 3-year window). Used by consistency and explore stats. |
| **Sharpe, Sortino, downside deviation** | Risk-adjusted return measures. Risk-free rate is a dated 91-day T-bill series (`tbill_series`). Code: `services/analytics/risk_metrics.py`, `risk_free.py`. |
| **Market-cap bucket** | Large, Mid, Small (`MarketCapBucket`), from AMFI's half-yearly list. |

## 2. Unifolio product terms

| Term | Meaning |
|---|---|
| **Account** | A sign-in identity that owns a household (`users`). |
| **Add Data overlay** | The menu opened from "Add data": upload a CAS, add gold, add a property, and so on. Code: `frontend/src/shell/AddDataMenu.tsx`. |
| **Allocation** | How wealth splits by category, AMC, market cap or asset class. Donuts use gross values; tracked wealth uses net of liabilities. |
| **Analytics section** | One stored block of results for a scope, for example "allocation" for one member. Table `analytics_sections`. See Recompute. |
| **Asset spine** | The shared tables that hold non-fund assets: `assets`, `asset_owners`, `asset_valuations`, `asset_cash_flows`, `asset_liabilities`, `asset_reminder_state`, plus `gold_details` and `property_details` (ADR-008). |
| **Asset tracking consent** | The consent a user gives before gold or real estate data is stored (`ConsentDocumentType.ASSET_TRACKING`). |
| **Band** | The word label for a fund score range (the owner-approved Scorer V2 band words). |
| **Break-glass** | A 30-minute, audited grant that lets a lower admin role do one elevated thing (`services/admin/breakglass.py`). |
| **Coverage (member coverage)** | The date range of statements imported for a member (`member_coverage`); gaps are reported as coverage gaps. |
| **Consent record** | An append-only row recording that a user gave or withdrew consent to one document version (hash of the exact text). Table `consent_records`. |
| **Contacts directory** | Registered intermediaries (SEBI register copy) and escalation entries for each fund house. |
| **Data freshness** | A read model that says how old each data feed is (`services/freshness.py`, route `/freshness`). |
| **Explore** | The research area for all funds, not only held ones. |
| **Feature flag** | A per-environment, optionally per-account switch stored in `feature_flags` and edited through Admin. Current keys read by code: `gold`, `real_estate`, `mfcentral`, `vault_forwarding`, `scenario_hypotheticals`. |
| **Fit (Portfolio fit)** | An Explore feature that shows how a fund would sit with what the user already holds; needs `explore_portfolio_fit` consent. |
| **Folio health** | Checks on each folio from statement facts: nominee missing, KYC action, contact differs, missing from statement, units differ. Code: `services/folio_health/`. |
| **Fund Signal** | The product's per-holding arc visual (brand device; see `PRODUCT.md`). |
| **GRE** | The Gold and Real Estate program (December 2026) that built those two modules over a shared asset spine. |
| **Head of Family** | The one household member who controls the household. Changing the head is a guarded flow with undo, cooling-off and re-consent (ADR-007). |
| **Household** | The group of members under one account. Views are either household-aggregate or per member. |
| **Import (CAS import)** | The flow that turns an uploaded statement into folios and transactions: parse, preview, resolve issues, confirm. Status values in `ImportStatus`. |
| **Journal** | The notes feature: notes, types, collections, links, attachments, versions and portfolio events. |
| **Look-through** | Showing the stocks, sectors and cap sizes inside the funds a user holds, using fund portfolio disclosures. Code: `services/analytics/lookthrough.py`. |
| **Lot** | A purchase of units with its date, units and cost. Sales consume lots first-in-first-out. Replay rules live in one place: `backend/app/services/lot_rules.py`. |
| **Member** | A person in a household. Origins: onboarding, manual, CAS-detected. Relationship values: self, spouse, parent, child, sibling, other. |
| **Opening balance** | Units and cost at the start of a statement period, used when a statement does not cover the full history (`opening_balance`, `cas_opening`). |
| **Overlap** | How much two funds hold the same stocks; also the by-category tab. Equity funds only. |
| **Peer group / pool** | The set of funds of the same category and plan used for ranking and averages. Minimum 6 funds; 6 to 9 is flagged as thin; pools are never merged. |
| **Portfolio event** | A generated Journal entry such as an import or a score band change. Code: `services/events/`. |
| **QA hold** | A Scorer V2 rule that withholds a changed monthly score from publication until an admin reviews it (`scorer_v2/qa_hold.py`). |
| **Recompute** | The job that rebuilds stored analytics sections. Staging runs it in a separate worker container (`worker_server.py`). |
| **Scope** | Which members a screen shows: family combined or one member. |
| **Scorer (V2)** | The monthly fund-quality score with a locked, disclosed methodology; V1 is retired. |
| **Self** | The member whose relationship is `self`: the account holder. |
| **Source check / source watch** | A daily check that an outside source still looks as expected (`source_checks`, `services/source_watch/`). |
| **Stored object** | An encrypted file record with per-file keys, used by the Vault and CAS files (`stored_objects`, `services/stored_objects/`). |
| **Tax profile** | A member's tax inputs (for example slab) used in estimates (`member_tax_profiles`). |
| **Today (Admin)** | The Admin landing page of what needs attention. |
| **Vault** | The encrypted document store: statements, forms, reports, with per-folio view, statement requests and email forwarding. |
| **What-if** | A calculator that shows tax and exit-load effect of redeeming specific lots (`api/what_if.py`). |
| **Worth noting / Worth a look** | Auto-generated Journal events and Home cards that point at changes worth attention. |
| **X-ray** | The view of a fund's or portfolio's underlying holdings and what changed in the top positions. Code: `services/analytics/fund_xray.py`. |

## 3. Gold and real estate terms

| Term | Meaning |
|---|---|
| **24K / 22K gold** | Purity grades. Fine grams = weight times purity. |
| **Estimated cost** | A cost the app computes from a rate (1 July rate of the year and a 12 percent making charge) when the user has no bill (`services/gold/estimate_cost.py`). |
| **Locker** | A grouping of physical gold by where it is kept. |
| **Making charge** | The jeweller's labour charge added to gold price. |
| **Pledge** | Gold held as loan security (`gold_loan` liability kind; `services/gold/pledge.py`). |
| **PIN directory** | India Post pin-code list (`pin_directory`, 164,890 offices), used to prefill city and state. |
| **Property index estimate** | A value estimate for a property from a price index and the owner's purchase (`services/real_estate/index_estimate.py`). |
| **Ready Reckoner (RR)** | A state's guideline property rate per area (`rr_rates`). Delhi has a loader; Maharashtra's table is not fully loaded. |
| **Same money in gold** | A comparison of what the same cash flows would have earned in gold. |

## 4. Engineering and operations terms

| Term | Meaning |
|---|---|
| **Alembic** | The migration tool. Head at the verified commit: 0099. |
| **Caddy** | The reverse proxy and TLS terminator on the staging VM. |
| **Cron / `run-job.sh`** | Scheduled jobs on the VM, wrapped so a failure emails the owner. Schedule: `deploy/leapswitch/crontab.leapswitch`. |
| **Decimal** | Python `Decimal`: the only number type for money, units and NAV. |
| **Export pass** | A short-lived signed token that lets the headless browser read one user's data to render a PDF (`services/export/pass_token.py`). |
| **LeapSwitch / CloudPe** | The VM host used for staging. |
| **Job registry** | Table `job_registry` and `job_executions`: every job's expected schedule and its run history. Admin shows drift from the crontab. |
| **Lane** | A parallel unit of work in the orchestrated build (history documents only). |
| **`-rc` tag** | A release-candidate git tag (for example `qa-fixes-rc2`). |
| **Staging** | The only deployed environment: `ls-redesign.unifolio.in`. |
| **Worker container** | A long-lived sibling container that runs heavy recompute jobs under one memory cap. |

## 5. Names that look similar

| Do not confuse | With | Difference |
|---|---|---|
| Scheme | Fund house | A scheme is one product; a fund house (AMC) runs many. |
| Folio | Account | A folio is with one fund house; an account is a Unifolio sign-in. |
| Member | User | A member is a person in a household; a user is a sign-in identity. |
| Returns | XIRR | Absolute gain percent versus annualised, date-weighted return. |
| Admin user | User | Staff sign-in in `admin_users`, separate from customer `users`. |
