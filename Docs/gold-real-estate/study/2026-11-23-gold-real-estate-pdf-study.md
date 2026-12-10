# Gold and Real Estate: a close reading of the two requirement PDFs

*23 Nov 2026. Read alongside `Unifolio_Gold_Analytics_Requirements.pdf` (17 pages, v1.0, Oct 2026),
`Unifolio_Real_Estate_Analytics_Requirements.pdf` (18 pages, v1.0, Sep 2026) and the intern's
workbook `2026-11-21-gold-real-estate-plan.html`. This note gives the verdict on each PDF, how to read
them, a section-by-section reaction, what they miss, and where our plan goes further. The decisions
that follow from it are in the updated workbook, `PRD-07-Gold-Tracker.md`, `PRD-08-Real-Estate-Tracker.md`
and the data-model spec `Docs/gold-real-estate/specs/2026-11-23-gold-real-estate-data-model-and-engines.md`.*

---

## 1. The short verdict

**Both PDFs are good, and both are worth reading in full.** They come from the same author as the MF
Analytics PDF and use the same four-part layout for every section: *what it means*, *how to calculate*,
*worked example*, *how to show it*. The maths is correct. The intern recomputed every worked example
and I spot-checked the gold quantity roll-up (50 + 52.80 + 60.31 + 94.96 = 258.07 g), the ETF gram
factor (₹136.40 ÷ 0.0088 g = ₹15,500 per g, which matches the 999 rate used everywhere else) and the
SGB interest count (12 payments from Oct 2020 to Apr 2026). Everything holds, so the sample "X family"
can be the golden test data for both modules.

**What the PDFs are:** a calculation and screen spec. They say *what number to show and how to
compute it*. They are strongest on honesty rules (source and date on every value, never show 0 for
unknown, never let an estimate look official, count each loan once).

**What the PDFs are not:** a data-sourcing plan, and a design for minimal typing. On both points they
take the easy road:

- **Gold** assumes a licensed IBJA price feed and an exchange price feed. Both cost money and come with
  display restrictions. The PDF itself says "verify before building".
- **Real Estate** assumes the user types the current value, and that the Ready Reckoner and any
  automatic value come "later, from a licensed API". It accepts that property is manual.

Your philosophy (build in-house, rely only on free and legal sources, make adding things feel
effortless) changes both of those. The PDFs' formulas and screens stay; the data comes from engines we
build, and the forms shrink.

## 2. Should you read them, and how

Yes. Each takes about 25 minutes. The fastest useful order:

1. **Page 3 of each** (Foundation and Golden rules). This is the product philosophy in half a page.
   Everything else follows from it.
2. **The grey "Clarification to the brief" and "Correction to the brief" boxes.** These are where the
   PDF author corrected the original stakeholder brief. They are the most valuable lines in the
   documents, and they are listed in section 5 below so you can jump to them.
3. **"What it means" on every section**, skipping the tables. This gives you the client story.
4. **The dashboard pages** (Gold section 08, Real Estate section 10). These define what "done" looks like.
5. **The worked examples only when reviewing tests.** They are test cases, not reading material.
6. **Skip the data-model page in both** (Gold p.16, Real Estate p.17). The author wrote them without the
   codebase. Our data model replaces them (shared asset spine, household members instead of
   `family_id`, no admin panel, typed reference tables).

Read Gold first: it is shorter, more of it can run itself, and it introduces the shared rules (XIRR,
staleness, missing data) that Real Estate reuses.

## 3. Gold PDF, section by section

| # | Section | What I think | What we do differently |
|---|---|---|---|
| 00 | Four gold types | Right. SGB, ETF, Fund, Physical. GoldBeES correctly folded into ETF. "Everything rolls up to grams of fine gold" is the best idea in the document. | Keep. Make the price engine metal-agnostic so silver (and digital gold, if you ever want it) costs almost nothing later. |
| 01 | Adding a holding | Good adaptive form. "Four fields to say what it is, three to record the purchase" is still seven fields. | SGB in **2 typed fields** (series, grams), ETF and Fund in **0** (they come from statements), physical in **3** (what, weight, purity preset). Purchase details become optional with smart defaults (section 7 below). |
| 02 | Quantity, price, amount | "Ask two, calculate the third" is right. "Store every purchase as a dated transaction" is right and is what XIRR needs. | Add "I don't remember what I paid": we estimate the cost from our own historical gold rate for the year. Add "received as a gift or inheritance" (no purchase at all). |
| 03 | Current price and value | Right formulas. The 3-business-day staleness rule and "manual override only for physical gold" are good. | Price comes from our **in-house Unifolio gold rate** (derived from free AMFI NAVs of gold ETFs and their monthly gold disclosures), not a licensed IBJA feed. IBJA becomes an optional upgrade behind the same interface. |
| 04 | P/L and return % | Right. SGB interest shown separately, also right. | Keep as is. |
| 05 | XIRR | Right, and the formula matches ours exactly (see section 6). Family XIRR as one calculation, hidden under 1 year. | Keep as is. Our `analytics/xirr.py` already does this. |
| 06 | SGB | Very good. Interest on issue price, maturity at 8 years, early exit from year 5, reminders. | Seed **all SGB tranches** once from RBI press releases. Add the redemption leg: when RBI announces a redemption price we close the holding automatically with that price. |
| 07 | Physical gold and purity | Excellent honesty rule: value on gold content, making charges never added back, expect a "loss" on new jewellery and explain it. | Add standard coin and bar weights as one-tap chips, jewellery presets, a "locker list" to add many pieces at once, and old-gold exchange (trade-in). |
| 08 | Dashboard | Good eight tiles. | Keep. Add a "what changed this month" line and a benchmark comparison ("same money in gold") from day one, because our own price history makes it free. |
| 09 | Type allocation | Good. "63% paper, 37% physical" insight is a nice touch. | Keep. Add "liquid / earns interest / locker" as a second lens using the same numbers. |
| 10 | % of net worth | Right, and the double-counting warning about Gold Funds in MF statements is important. | Keep "of tracked wealth" wording until Equity and Fixed Income exist (intern's Q7). |
| 11 | Historical gold return | The PDF puts this in Phase 3 because it "depends on licensed price history". | **Moves to Phase 1.** Our derived gold rate can be back-calculated from gold ETF NAV history we already hold (gold ETFs in India date from 2007), which covers 1, 3, 5 and 10 years. |
| 12 | Holding card | Good. Twelve attributes, status chip. | Keep. |
| — | Data model | Written without the codebase (`family_id`, eight tables, admin panel). | Replaced by the shared asset spine. |
| — | Phasing | Sensible but too slow on analytics because of licensing. | Re-phased because the price problem is solved in-house. |

## 4. Real Estate PDF, section by section

| # | Section | What I think | What we do differently |
|---|---|---|---|
| 00 | Balance-sheet module | The five questions are exactly right. "This is not a property-management app" is a strong, correct scope line. | Keep. |
| 01 | Adding a property | Two-level type list with "Other" is good. Eight mandatory fields in 2 to 3 minutes. | **Four typed fields** (type, PIN, purchase price, purchase month). Name, owner, city, locality, state, occupancy and current value all default. Target under a minute. |
| 02 | Purchase cost and size | "Measure against total invested cost, not price" is correct. Dated cost items, good. | Pre-fill stamp duty and registration from our own state rule table (calculate, don't ask). Add the land units the PDF misses (bigha, cent, ground, kanal, marla; bigha differs by state). |
| 03 | Current value and history | The append-only valuation history and "value, date and source saved together" are excellent. | Add an **in-house index estimate** (RBI House Price Index and NHB RESIDEX, both free and official) that keeps the value moving between the user's updates, plus "value by rate per sq ft", which people know better than a total. |
| 04 | Appreciation and CAGR | Correct, including the correction (9.62%, not the brief's 10.3%). | Keep CAGR. Add "total return with rent" as an XIRR on dated cost, rent and current value, using the same XIRR engine. |
| 05 | Rent and yield | Weighted family yield is correct (the brief's simple average was wrong). | Rent escalation and an 11-month renewal check: the rent ledger fills itself and asks one yes/no question a year. |
| 06 | Expenses and net rent | "Do not subtract the EMI from rent" is a correct, important rule. | Keep. |
| 07 | Loan / EMI | The estimator formula is right. | Ask for whatever the user knows: any three of loan amount, EMI, rate and tenure give the fourth. |
| 08 | Net worth and ownership | Ownership shares and outside co-owners are correct and often forgotten. | Keep (intern's Q11). |
| 09 | Ready Reckoner | Correct to keep it beside, never in place of, the user's value. Manual in v1. | Delhi keyed by hand; elsewhere a deep link and a typed rate (every state rate PDF tried is a scan; Maharashtra is lookup-only) (the sample family is in Pune and Mumbai). |
| 10 | Dashboard | Good tiles. "Oldest valuation" tile is clever. Growth chart with invested cost as a step line is right. | Keep. The index estimate means the growth chart is filled back to the purchase date even if the user never typed a valuation. |
| 11 | Property card | Good. | Keep. |
| 12 | Asset allocation | Net vs gross toggle is right. | Keep. |
| — | Data model and APIs | Assumes a paid provider later. | Replaced by the shared spine plus in-house reference tables (PIN directory, index series, Ready Reckoner rates, stamp-duty rules). |

## 5. The corrections and clarifications the PDFs already make

These are the boxes worth reading first. Each one is a place where a naive build would go wrong.

**Gold**
1. GoldBeES is an ETF, not a fifth type (p.3).
2. "Total gold quantity" cannot add grams and units; show grams of fine gold and mark the Gold Fund part as indicative (p.5).
3. The brief had one investment date per holding; store every purchase as a dated transaction instead (p.5).
4. Return % ignores time; always show XIRR next to it (p.7).
5. Interest is always on the issue price, even for exchange purchases (p.9).
6. Expect and explain the "loss" on new jewellery (p.10).
7. The MF module must not also count the Gold Fund (p.13).

**Real Estate**
1. CAGR of 10.3% in the brief is wrong; use actual days ÷ 365 (9.62%) (p.7).
2. "Average rental yield" must be weighted, not a simple average (p.8).
3. Do not subtract the EMI from rent (p.9).
4. A linked loan is not shown again as a liability (p.11).
5. The brief's rounded allocation figures are right; the table just shows one decimal (p.16).

## 6. XIRR: the PDF formula is the one we use

The Gold PDF (section 05) defines XIRR as the rate *r* such that

    Σ  CashFlow_i ÷ (1 + r) ^ ((date_i − first date) ÷ 365)  =  0

with purchases negative, interest, sales and today's value positive (dated today), solved by
Newton-Raphson with a bisection fallback. `backend/app/services/analytics/xirr.py` implements exactly
this: actual days ÷ 365 from the earliest flow, Newton from a 0.1 guess, bracketed bisection
(`xirr_fast.xirr_bisect`) when Newton fails, pure `Decimal`, no floats. Both modules call that
function and nothing else. The PDF's extra rules are applied around it, not inside it:

- Family XIRR is one call over every cash flow of every holding, never an average of holding XIRRs.
- Hidden when the first cash flow is under 365 days old (show return % instead).
- SGB: every half-yearly interest payment is a positive flow on its date; the PDF's "without interest"
  figure (20.65% for Series I) is a second call with those flows left out.
- Property (our addition): the PDF's CAGR stays the headline; "total return with rent" is the same
  XIRR call over dated cost items, net rent and current value.

The golden figures the tests must hit: SGB 2020-21 Series I 22.28% (20.65% without interest),
SGB 2023-24 Series III 41.39%, Gold BeES 31.16%, SBI Gold Fund 23.46%, necklace 15.72%, coins 21.42%,
family 20.74%; Baner flat CAGR 9.62%.

## 7. What both PDFs miss

**Gold**
- **Gold with no purchase record.** Most Indian family gold was bought decades ago, received at a
  wedding or inherited. Nobody has the bill. The PDF requires a purchase price. We offer three
  honest paths: "I know what I paid", "estimate it from the gold rate in that year" (labelled
  *Estimated cost*), and "it was a gift or inheritance" (cost = value on the day received; return is
  measured from then).
- **Old-gold exchange.** Trading old jewellery for new at a jeweller is the most common gold "sale"
  in India. It is a sale of fine grams plus a new purchase, and should be one action.
- **SGB redemption.** The PDF reminds the user before maturity but never closes the holding. RBI
  publishes every redemption price; we can close it automatically.
- **SGB online discount.** Online subscribers paid ₹50 per gram less than the issue price. One toggle.
- **Jeweller savings schemes** (11-month instalment plans, common in the south) and **digital gold**
  (app wallets). Both are out of scope in the PDF for good reasons. Our engine can support them
  later because they are just grams of 24K gold.
- **Demat holdings.** The PDF mentions "demat feeds" only in passing. The NSDL and CDSL consolidated
  statements are free and list ETFs and SGBs held in demat.

**Real Estate**
- **Property with no purchase price** (inherited, ancestral land). Growth then starts from the
  value on the day received, or is hidden with a clear note.
- **Sold properties.** No "past properties" view, no realised gain.
- **Regional land units.** Bigha, cent, ground, kanal, marla, and bigha differs by state.
- **Under-construction payment schedules.** The PDF says value = amount paid, but has nowhere to record
  the builder's milestone payments; these are dated cash flows.
- **Vacancy.** Gross yield assumes 12 months of rent.
- **Keeping values alive.** The 12-month staleness nudge is the only mechanism. Without an automatic
  estimate, most values will be years old within two years of launch.

**Both**
- **A quick first pass.** After the CAS import, the user should be able to say "we have about 200 g of
  jewellery and a flat in Pune worth about 1.3 Cr" in 30 seconds and see a complete net worth at once,
  clearly marked "rough", then refine later. The PDFs assume full entries from the start.
- **Who keeps the reference data alive.** Both PDFs say "admin panel". (The admin site, `app_settings` and feature flags now exist: use them.) Every reference
  table needs a job, a source URL, a staleness alarm and a manual load path.

## 8. Where the intern's plan stands after this reading

The intern's workbook is careful and honest, and most of it stays: the shared asset spine, the
net-worth aggregator and its double-counting rules, the integration hazards (deletion, member merge,
consent gate), the route and component plan, the tests built from the X family. What changes:

1. **Gold price**: from "needs an IBJA licence" to "in-house derived rate now, IBJA as an upgrade".
2. **Historical gold returns**: from Phase 3 to Phase 1, for the same reason.
3. **Property value**: from "manual plus a hint" to "an index estimate that keeps every property's
   value moving, which the user confirms or overrides".
4. **Ready Reckoner**: from "manual field and links" to "Delhi hand-keyed; elsewhere a deep link and a typed rate (every state rate PDF is a scan)".
5. **Locality**: from "city list and free-text locality" to "our own PIN directory".
6. **Add flows**: fewer typed fields, smart defaults, and the gift/inheritance and "don't remember"
   paths.
7. **New quick-capture path** for rough first entries.
8. **PRD numbering**: the workbook says the PDFs become PRD-05 and PRD-06, but those numbers are
   already used (Auth Flow Redesign, Mutual Funds Page Redesign). They are PRD-07 (Gold) and
   PRD-08 (Real Estate).
