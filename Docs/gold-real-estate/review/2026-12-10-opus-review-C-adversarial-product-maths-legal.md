# Opus review C: product, finance maths, data integrity, privacy, legal/licensing (10 Dec 2026)

Reviewer: independent adversarial review (Opus). Review only; nothing else edited. Numbers below were re-derived in Python (Decimal where money) from `research/data/` and the stakeholder PDFs. **Not legal advice**: the licensing section is a risk read for the lawyer review.

## Verdict: READY AFTER FIXES

The engines are sound and the golden numbers reproduce. But the spec leaves several conventions for engineers to guess, and five of them would put wrong or jumping figures on screen in the first month. One is a Blocker: how family totals treat holdings with no cost. All of them are document fixes (about 1 to 2 days of spec work), not redesigns. Licensing does not block the build. It blocks the launch of the NHB index estimate, and the plan's fallback for NHB does not actually reduce the licence risk.

## Findings

### Blocker

**B1. Family P/L, return % and XIRR are undefined when unknown-cost, rough, gift or estimated-cost holdings are mixed in.** Where: spec §5, PRD-07 GR-17/18/26, PRD-08 RR-29. Spec §5 hides returns *per holding* only. The family tiles (Total invested, P/L, 215.7%, family XIRR) say nothing about these holdings. If a family adds a rough "about 200 g" entry (worth about ₹26 L at 22K) or an inherited ₹50 L flat with an unknown cost, two things go wrong. Its value enters "Total value" but nothing enters "Invested", so the family P/L jumps by that amount. And the family XIRR gets a terminal inflow with no outflow, so the solver diverges or returns hundreds of percent. Gift "Value when received" is written as a `purchase` flow, so it also inflates "Invested". **Fix:** one rule in spec §5. The family P/L, return % and XIRR use only holdings whose cost basis is `purchase` or `estimated_from_rate`, on both sides. Rough and unknown holdings count in Total value (N1) but not in performance, with the footnote "Returns exclude 2 holdings without a cost". Gift holdings are either excluded or shown "since received" separately. Show the excluded value on the tile. Same rule for RE appreciation % and the family yield.

### High

**H1. Typed demat gold ETF holdings break on unit splits.** Where: GR-5, spec §4.4. The spike found four splits in 2026 and ten in 2015 to 2022 (Groww 10:1, LIC 100:1, Invesco 100:1, DSP 10:1). The rate engine handles them. A user's *typed* units are never adjusted, so their holding drops 90 to 99% in value overnight. CAS-sourced holdings are fixed by the next import, but manual ones are not. Grams per unit also cannot come "from the disclosure" as written, because the research notes that disclosures do not give units outstanding. **Fix:** add a `scheme_corporate_actions` (split) table, fed by the same 3x NAV-break detector plus a person confirming it. Rescale manual units with a visible "Units adjusted for 10:1 split on 6 Feb" row. Define `grams_per_unit = gold_share × NAV ÷ price_per_g` (from the ratio) explicitly.

**H2. The value jumps when a property crosses 12 months.** Where: spec §6.3, RR-12. A typed value is used flat for 12 months, then switches to `value × I(latest) ÷ I(value date)`. All the index growth since then lands on one day. From the data: Bengaluru Jun 2025 to Jun 2026 is +21.5%, so a ₹2 Cr flat jumps by about ₹43 L overnight with no user action. **Fix:** in `follow_index` mode, apply the index from the anchor date continuously (the nudge stays at 12 months). Or, at minimum, announce the change in the card ("From today we move your value with the index: +₹43 L").

**H3. Rough quick-capture entries get double counted.** Where: GR-11, RR-7, N1. "Refining replaces it" only works if the user enters through *refine*. A family that saves "about 200 g" and later adds pieces through the normal add flow or the locker list counts the gold twice. Same for a rough property added again properly. This is the most likely first-month error. **Fix:** while a rough entry exists for that member and class, every add or bulk-add asks "Is this part of your rough entry of about 200 g?". Yes reduces the rough entry by the fine grams added (gold) or replaces it (property). Add a test.

**H4. The Home "Gold" formula is ambiguous and can double count.** Where: plan §6 ("Gold = MF look-through gold + Gold module"), GR-33/35/36, spec §7. Look-through gold already contains Gold Funds and folio ETFs. GR-33 also shows them inside the Gold module. Read literally, Home Gold counts them twice. There are also two kinds of mismatch. (a) Look-through includes the gold sleeve of multi-asset funds, but the Gold page does not, so the Home Gold and the Gold page totals differ with no explanation. (b) "Real Estate = REITs/InvITs inside funds + properties" puts InvITs (infrastructure) into Real Estate. **Fix:** write the formula as Home Gold = look-through gold (which includes MF-sourced gold) + module holdings where `source ∉ {mf_link}`. The "By source" dialog must reconcile to the Gold page with a "gold inside other funds" line. Move InvITs out of Real Estate. Add an aggregator test asserting Σ classes = tracked wealth.

**H5. Old holdings have no price or index coverage, and the gap is silent.** Where: spec §4.2 step 6, §6.1, RR-4. (a) The gold rate history starts in 2007 (first gold ETF), but much family jewellery predates it. "Estimate it for me" has no rate for 1995. (b) Index estimates are "not offered" before Jun 2013, and the RBI all-India fallback (base 2022-23) only exists from 2022-23. So most long-held family homes fall back to *purchase price* (RR-4), and a 2005 price flows into net worth with only a staleness chip. **Fix:** (a) use RBI's annual domestic gold price table (Handbook, from 1984-85, RBI attribution) for pre-2007 estimates, labelled annual average. (b) When no index covers the anchor date, or the purchase is more than 5 years old, the add flow asks one optional field, "Worth about today?". Exclude purchase-price-only properties older than X years from "appreciation".

**H6. The NHB fallback does not reduce the licence risk.** Where: PRD-08 §10, spec §6.1, PROGRAM-SCOPE §2. "Fall back to a hand-typed quarterly file if NHB declines the portal endpoints" changes only *how* the data is fetched. If NHB refuses reuse (its Disclaimer requires prior written permission to reproduce), a hand-typed copy is still NHB data. **Fix:** the real fallbacks are the RBI all-India HPI (reproducible with acknowledgement; a derived estimate is arguably a "modification", so ask) or no index estimate (`value_mode = fixed` plus reminders). Make the launch gate explicit: no NHB-based estimate in production without NHB's written yes.

**H7. The gold rate accuracy claim is worded more strongly than the evidence.** Where: spec §4.2a.7, plan line 325. "Within about 0.45% at worst" comes from 27 tests. The same report's full 172-anchor table shows a **max of 0.88% even at 1 to 14 days since calibration** and 1.0 to 1.3% at longer gaps. Errors were measured against RBI 3-day averages, not daily IBJA closes (only 4 live days). Also, consumers compare against jeweller counters (with 3% GST and a premium) or buy-back quotes (lower), and will report the rate as "wrong". **Fix:** consumer copy says "Unifolio's estimate of the 24K (999) gold price, before GST and making charges. Usually within 0.5% of the market benchmark. Jewellers' buy and sell prices differ." Never name IBJA in product copy, and not in the accuracy claim either. Keep "0.2% median" for internal reports.

### Medium

- **M1. Loan rounding convention is missing.** The PRD golden figure (₹45,00,648 after 63 EMIs) needs the *unrounded* EMI (₹44,692.90). Banks round EMIs to the rupee, which gives ₹45,00,640.04, and the golden test then fails by ₹8. With a ₹44,693 EMI, the 240-month schedule overpays by ₹64.88, so the final EMI must be smaller. Solved tenure from a rounded EMI is 239.9985 months. **Fix:** state it. Display EMI rounded half-up to the rupee; the estimate uses the user's EMI as typed; tenure = ceiling of n with a smaller last EMI; k = number of EMI dates from the first EMI date up to today inclusive. Edge cases to specify: rate = 0 (EMI = L ÷ n; the annuity formula divides by zero); EMI ≤ L × i (no tenure exists: reject with a message); rate solve outside 0 to 30% (reject); floating-rate resets and prepayments (the estimate drifts, so add the "6-month nudge" wording "may be off if your rate changed").
- **M2. SGB auto-redemption can invent a cash flow.** GR-21 closes the holding at the RBI price even if the user sold it on the exchange or redeemed early and never told us. Also: interest must be on the **nominal** issue price for online and exchange buyers (spec says "issue price"; pin it to nominal); the final half-year interest is paid at maturity; and the add-6-months rule needs a month-end convention. Tranche 61 (issued 30 Aug 2022) has 28/29 Feb dates; tranches 1, 3, 5, 12 and 33 have 29th/30th issue days. **Fix:** auto-close only after a "Did you still hold it on 21 Feb?" confirmation (default yes after 30 days). Document the clamp-to-month-end rule. Round each payment to paise half-up.
- **M3. Index series rules are unstated.** (a) The data shows NHB **BY2018 values are all integers** (255/255), not only BY2013 as the spec says. At Pune 2013 (71) that is ±0.7% quantisation, which explains the 1.363 to 1.381 wobble in the link ratio. (b) The spec does not say which series wins in the 31-quarter overlap. Rule: BY2024 from Jun 2018 on; BY2018 before that, linked by a single ratio at Jun 2018 (or the overlap mean), stored in config. (c) The `_MARKET` series **end Sep 2024** in both base years, and BY2018/BY2024 market ≈ 1.00 (not rebased). Use assessment only and say so. (d) The PK `(index_code, geo_code, period_end)` cannot store first-published and revised values (spec §9 requires both). Add `vintage` and decide whether a revision silently changes shown estimates (recommend: yes, with an "index revised" note). (e) A quarter index is an average, so map it to mid-quarter, not quarter end, or document the choice. (f) Show the index quarter in the label: on 10 Dec the latest is **Jun 2026**.
- **M4. One-tap confirm (RR-13) is ambiguous and will nag.** In `follow_index` mode the "current value" *is* the estimate, so the 2% test needs a reference: the last typed value. Quarterly moves over 2% occur in 15/32 quarters (Bengaluru) and 16/32 (Hyderabad). Together with RR-13a (12 months, then every 6), RR-14, the RR-23 loan nudge and SGB reminders before each of six early-exit windows per bond, a three-property, four-SGB family gets roughly 10 to 15 prompts a year. **Fix:** one reminder budget per family (for example at most 1 prompt a week, a monthly digest), snooze per asset, early-exit reminders opt-in, and neutral wording ("Early redemption window opens 21 Feb", never "decide").
- **M5. Partial sale and exchange accounting.** No lot method is stated (FIFO vs average) for partial sale of physical or ETF holdings, or for a partial exchange. `exchange_out` "fine grams × rate, *or* the jeweller's credit" must be the **same amount** as the new piece's `exchange_in`. Otherwise family XIRR gets a phantom flow. **Fix:** FIFO by purchase lot (matches the MF module and tax practice); one credit amount written on both sides.
- **M6. Estimated cost depends on one arbitrary day.** At year precision (1 July) the result can be ±15% off within the year. **Fix:** use the annual average rate for year precision and the monthly average for month precision. Exclude estimated, gift, rough and unknown holdings from "Same money in gold" (for estimated holdings it compares the rate with itself).
- **M7. Ownership and loans.** Loans split by ownership share (RR-25) understate the family's debt when a family member is the sole borrower on a flat co-owned with an outside sibling. Add an optional "borrower share". With a negative net property value, the donut and "share of tracked wealth" break. Specify gross shares for the donut and show net in the tile only. Two members adding the same flat separately: warn on the same PIN + type + price ±10%.
- **M8. Stamp-duty rules need more keys.** The women's concession applies to residential property only and is lost if a male co-owner is on the deed (sources differ on 6.5% joint). Mumbai is 6% (no LBT). Spec has `area_kind` but no mapping from PIN to area. **Fix:** add `property_kind`, a PIN→area mapping or user pick, and the source notification URL, not a third-party guide.

### Low

- RR-11 example label still says "RBI HPI Pune" (index is NHB). Spec §3 says NHB is loaded "from its press-release PDF", §9 says JSON. §4.2 says at least 5 ETFs, §4.2a says 3. The label example says "14 gold ETF NAVs", the test used 22. Outreach table row 2 says "instead of parsing PDFs".
- `property_details.lat/lng/address`: data minimisation. Store nothing finer than PIN unless a feature needs it.
- "500 g+" quick-capture chip has no midpoint. Define it (for example 600 g) or require a typed number.
- PROGRAM-SCOPE says the NSE ISIN email is "drafted". **It is not in `outreach/`** (2.8 is an EOD price quote only).

## Privacy, consent, safety of estimates

- **DPDP Act 2023 and Rules 2025** (to my knowledge, phased obligations reach full effect around mid-2027; verify the dates with counsel). Plan for: a plain-language notice that itemises the new data (holdings, locker contents, property location, loans, rent); withdrawal as easy as consent; erasure across all new tables and backups; breach notice. Two specific gaps:
  - **Minors:** gold in children's names is common, and each child's data needs verifiable parental consent.
  - **Outside co-owners and tenants** are third-party data principals. Change `external_label` guidance to a relation ("Sibling"), not a full name, and do not prompt for tenant names.
- **The locker list is theft-sensitive** (item, weight and "bank locker or home"). Keep it out of notifications, email digests and the M4 PDF export by default.
- **N5** (area rates from users' values) is a new purpose and needs fresh, separate consent. "10 properties per PIN" can still leak through differencing; use k-anonymity plus noise and a privacy review.
- **Estimates read as valuations:** the bigger risk is the **PDF export** (Batch I) and shared net-worth screens being shown to banks, family or tax preparers. Every exported estimate needs its label and the disclaimer "Not a valuation; not for tax, loan, legal or sale purposes". Index estimates should read "Your value moved with the NHB Pune city index; your home may differ". Show the index quarter. The Ready Reckoner card: "Reference rate for stamp duty, not market value".

## Legal/licensing table (risk read, not legal advice)

| Source | Use in plan | Read | Fallback |
|---|---|---|---|
| AMFI NAV and AMC portfolio disclosures | Valuation; input to the derived gold rate | OK WITH ATTRIBUTION (already relied on for MF) | Send the AMFI email. Its text should mention calibration on RBI prices, not only disclosures |
| RBI press releases (SGB prices, series, HPI headline) | Anchors, series master, fallback index | OK WITH ATTRIBUTION. RBI policy: "reproduced accurately and without modification", excluding third-party material. SGB prices are IBJA-derived, and a derived estimate is a modification, so ask RBI | Ask RBI (emails 3 and 4) |
| Calibrating to IBJA-based RBI prices | Effectively replicates IBJA 999 | RISKY-LOW. Not IBJA data, but marketing "within 0.2% of IBJA" invites a claim | Drop IBJA from copy. Keep ibjarates.com comparisons internal and occasional |
| NSE security master (67 ISINs) | SGB ISINs | NEEDS WRITTEN PERMISSION for automated harvesting. A one-off manual seed of 67 public identifiers is low risk | Seed by hand from NSDL ISIN search and freeze. **Write the missing NSE email** |
| NHB RESIDEX portal JSON | Primary index estimate | NEEDS WRITTEN PERMISSION BEFORE LAUNCH (Disclaimer; terms page 404). Undocumented endpoints add access risk | RBI all-India or no estimate (see H6) |
| India Post PIN directory (data.gov.in) | PIN lookup | OK WITH ATTRIBUTION (GODL-India allows commercial use with an attribution statement). Confirm the dataset page says GODL | Attribution text on the data-sources page |
| IGR Maharashtra | Deep link; user types the rate | OK (linking only). Never store user-typed rates into a shared table (that rebuilds their database) | As planned |
| Delhi circle rates (hand-keyed) | `rr_rates` | Likely OK if Gazette-published (Copyright Act s.52(1)(q)). Lawyer to confirm | Typed-rate card |
| IBJA | Not used | OK (not used). Site: "general information"; API FAQ bars redistribution | Optional licence |

**Outreach emails:** the tone is fine, short and honest. Nothing about users is disclosed. Fill "<number> users" in the IBJA email carefully; it is a commercial disclosure and can be left as a range. Corrections:
- The NHB email openly says we have read the endpoints. That is good, but it should ask explicitly for permission to *display derived estimates commercially*.
- The RBI DSIM email asks for city data we no longer need; reframe it around the headline series and derived-estimate permission.
- An NSE ISIN-reuse email must be added.

## Fact check

| Claim | Verdict | Evidence |
|---|---|---|
| SEBI circular 26 Feb 2026: MF gold valued at exchange-polled spot prices from 1 Apr 2026 | **Verified** | sebi.gov.in/legal/circulars/feb-2026/valuation-of-physical-gold-and-silver-held-by-mutual-fund-schemes_100001.html; Business Standard 26 Feb 2026 |
| GODL-India allows commercial use with attribution | **Verified (secondary)**; India Post dataset's own licence tag not seen | OSM wiki "Government Open Data License - India"; app.indiapost.gov.in/documents/media/OGD.pdf (listed) |
| Last SGB 2023-24 IV: issued 21 Feb 2024, ₹6,263 (online ₹6,213), matures 21 Feb 2032 | **Verified** | RBI prid 56906 / 57299; NSE circular CML60910 |
| Premature redemption after the 5th year, on interest dates | **Verified** (RBI notice wording) | RBI SGB press releases |
| ₹50/g online discount | **Verified** for recent tranches; CSV blank for tranches 1-5 consistent | RBI prid 57299 |
| Pune 7% male or joint, 6% woman alone; registration 1% capped at ₹30,000 | **Mostly verified** (lender guides). Joint with a woman disputed (6.5% vs 7%); concession is residential-only; not checked on IGR | bajajfinserv.in, cleartax.in Maharashtra pages |
| NHB RESIDEX still served | **Partly verified**: home page live with base years FY2024-25 / 2017-18 / 2012-13; JSON endpoints not called by me | residex.nhbonline.org.in |
| RBI reuse: accurate, unmodified, acknowledged | **Verified** | rbi.org.in/Scripts/Disclaimer.aspx |
| Spec: "BY2013 (integer values)" implies BY2018 is not | **Wrong**: BY2018 is 100% integer in the saved data | `research/data/2026-12-10-nhb-residex-5-cities.csv` |

Not verified: DPDP Rules commencement dates, NSE Data terms text, the Invesco split date.

## Python-derived numbers

| Item | Docs | Derived |
|---|---|---|
| SGB 2020-21 I XIRR with / without interest | 22.28% / 20.65% | 22.2785% / 20.6456% (match); online buyer at ₹4,589: 22.50% |
| SGB 2023-24 III XIRR, interest | 41.39%, ₹11,623 | 41.386%; ₹11,623.13 unrounded, ₹11,623.15 at paise per payment |
| EMI (₹51.5 L, 8.5%, 240) | ₹44,693 | ₹44,692.90 |
| Outstanding after 63 | ₹45,00,648 | ₹45,00,648.22 (unrounded EMI); **₹45,00,640.04 with ₹44,693**; schedule overpays ₹64.88 by month 240 |
| Baner CAGR | 9.62% | 9.6201% |
| Pune duty on ₹75 L | ₹5,55,000 | ₹5,55,000 (match) |
| BY2018/BY2024 link ratio | 1.37 Pune, 1.21, 1.05, 1.62, 1.95 | ranges 1.363-1.381, 1.212-1.227, 1.038-1.048, 1.603-1.623, 1.947-1.973 |
| MARKET series | "twins" | end Sep 2024; BY2018 ≈ BY2024 (ratio 0.996-1.004) |
| Quarterly index moves above 2% (BY2024) | n/a | Pune 6/32, Mumbai 8, Delhi 8 (13 negative quarters), Bengaluru 15, Hyderabad 16 |

## Five most likely first-month embarrassments (ranked)

1. "Your gold rate is wrong": users compare against jeweller counter rates that include GST (H7).
2. Family gold or property P/L and XIRR blown up by rough or unknown-cost entries (B1), or rough entries double counted (H3).
3. A demat gold ETF typed by hand shows a 90% loss after a split (H1).
4. An old family home valued at its 2005 price, or a Bengaluru flat jumping ₹40 L on its 12-month anniversary (H5, H2).
5. Home "Gold" and the Gold page show different totals, or a gold fund appears twice (H4).
