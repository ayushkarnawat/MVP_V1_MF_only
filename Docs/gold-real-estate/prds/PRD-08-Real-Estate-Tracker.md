# PRD-08 — Real Estate Tracker (`/portfolio/real-estate`)

**Status (2026-11-23):** proposed, not built. Turns the stakeholder's
`Unifolio_Real_Estate_Analytics_Requirements.pdf` (v1.0, Sep 2026, "the RE PDF" below) into
Unifolio's product requirements, applying the owner's direction of 23 Nov 2026: build in-house, free
and legal sources only (a free API is fine, a paid vendor is not a dependency), and make adding a
property take less than the PDF's 2 to 3 minutes. The RE PDF stays the authority for **formulas,
worked examples and screen content**; this PRD for **scope, data sources, add flows and phasing**.

Companion documents: as listed in `PRD-07-Gold-Tracker.md` (same study, spec, ADR-008, workbook,
research and outreach files).

---

## 1. Problem and goal

Property is usually more than half of an Indian family's wealth and the asset it tracks least. It has
no daily price, values go stale, loans and co-owners make "what do we own" hard to answer.

**Goal:** answer the RE PDF's five questions at a glance (p.3): what does the family own, what is it
worth today, how much has each property grown, how much income does each generate, and what does real
estate add to family wealth after loans. Add a property in **under a minute**, and keep its value
alive **without** the user having to remember to update it.

**Success measures (first 90 days):** median add time under 60 seconds; share of properties with a
value updated or confirmed in the last 12 months above 80 percent (the index estimate and the
one-tap confirm do the work); zero cases of a linked loan counted twice.

## 2. Product principles

1. **In-house first.** Index estimates, Ready Reckoner arithmetic, stamp-duty estimates and locality
   lookup are ours, from free official data (RBI, NHB, India Post, LGD, state-published rate PDFs).
2. **Type only what only the user knows**: what kind of property, where (PIN), what it cost, when.
3. **A client estimate must never look like an official valuation** (RE PDF golden rule 3). Every
   value shows source and date; index estimates say so in words.
4. **Manual entry always works and wins when newer** (RE PDF golden rule 4).
5. **Count each loan once** (RE PDF golden rule 5).
6. **Indian formats; sq ft by default** with sq m, sq yd, acre, guntha, bigha (state-specific), cent,
   ground, kanal and marla.

## 3. Scope

**In scope:** residential, commercial and land properties; ownership shares incl. outside co-owners;
purchase cost with dated capital items; valuation history; index estimate; appreciation and CAGR;
total return with rent; rent, expenses, yields; loans with the EMI estimator and solver; LTV; net
value by family share; Ready Reckoner reference value; family dashboard; property card and detail;
feed to net worth; past (sold) properties; reminders.

**Out of scope (as RE PDF p.18):** price forecasting and AI valuation, tenant and rent collection,
lease and maintenance ticketing, market heat maps, tax calculations, document storage (notes only in
v1; Legacy Vault later). Scraping of property portals or captcha-protected state forms: never.

## 4. Where every number comes from

| Number | Source | Typed by the user |
|---|---|---|
| City, district, state, localities | Our PIN directory (India Post, GODL-India) | the PIN, then pick the locality |
| Total invested cost | Purchase price + capital items; stamp duty and registration **pre-filled** from our state rule table | price (and any extra items) |
| Current value | Latest typed or accepted valuation; **index estimate** in between (section 5.3) | optional: their own value, or a rate per sq ft |
| Index estimate | **NHB RESIDEX** (50 cities, quarterly, loaded by script) → RBI all-India (typed each quarter) → none. The RBI 18-city series is a manual cross-check only (spike 0b) | nothing |
| Ready Reckoner value | Our `rr_rates` for **Delhi only** (hand-keyed from a 5-page scan; spike 0d); everywhere else, including Maharashtra, the user taps a deep link to the state portal, finds the rate and types it | the rate (or the zone for Delhi) |
| Rent, expenses | User, with escalation and renewal checks | monthly rent once |
| Loan outstanding | EMI estimator (RE PDF §07) or a typed balance | any three of amount, EMI, rate, tenure |

**Differences from the RE PDF:**
- RE PDF §03 makes the current value a manual entry, defaulting to the purchase price. **Here:** the
  index estimate fills the gap, clearly labelled, and the user confirms or overrides it.
- RE PDF §09 makes the Ready Reckoner manual in v1 and a licensed API later. **Here:** our own ingested
  tables where states publish them, and a guided manual field elsewhere.
- RE PDF §01 asks for 8 mandatory fields. **Here:** 4 typed (type, PIN, purchase price, purchase month);
  the rest default.
- RE PDF p.17 suggests a paid provider behind `getReferenceValue()`. **Here:** the same interface, with
  our own index and RR engines behind it; a vendor can be added only as an option.

## 5. Requirements

### 5.1 Adding a property

| ID | Requirement |
|---|---|
| RR-1 | One "Add property" entry on the Real Estate page, the Investments page row and "+ Add data". |
| RR-2 | **Step 1 (what and where):** type as tiles in three groups (Residential: Flat, House, Plot; Commercial: Office, Shop, Other; Land: Agricultural, Non-agricultural, Other; RE PDF §01). PIN field: on six digits we show the localities (post offices) of that PIN, with district and state filled. |
| RR-3 | **Step 2 (what it cost):** purchase price and purchase month (day optional). Stamp duty and registration appear pre-filled as an estimate ("Estimated for Maharashtra: ₹5,00,000 · edit") from `stamp_duty_rules`; other capital items via "+ Add a cost" (brokerage, renovation, other), each with an optional date (RE PDF §02). "Inherited or gifted" replaces the price with the year received and an optional value then. |
| RR-4 | **Defaults, all editable:** name = type + locality ("Flat · Baner"); owner = member in scope at 100%; occupancy = self-occupied; area optional; current value = index estimate if available, else purchase price (RE PDF §03). |
| RR-5 | **Optional step 3 (skippable, "finish later"):** owners and shares (shares total 100; outside co-owner by label; RE PDF §08), size with the right area field for the type (RE PDF §02), occupancy with rent if rented, loan. |
| RR-6 | Review shows value with its source and date, appreciation, CAGR or why hidden, net value. |
| RR-7 | **Quick capture** (after a CAS import and on the empty state): "Does your family own property?" One row per property: type, city or PIN, "worth about" (₹ L or Cr). Saved as rough entries, flagged until refined. |
| RR-8 | Under construction: "Payments so far" as dated builder payments; value = amount paid; growth and yield hidden until possession (RE PDF p.18). |

### 5.2 Value and history

| ID | Requirement |
|---|---|
| RR-9 | Valuation history append-only; value, date and source always saved together (RE PDF §03). Sources: Self-estimated, Broker, Valuation report, Ready Reckoner, Rate per sq ft, Index estimate (accepted), Purchase. |
| RR-10 | **Update value sheet** with three ways: "I know the value", "I know the rate per sq ft in my area" (value = rate × area), "Use the index estimate (₹1.38 Cr)". |
| RR-11 | **Index estimate** per spec §6.1, shown on the card as a dotted line on the chart and as "Index estimate ₹1.38 Cr · RBI HPI Pune · Q1 2026-27" beside the current value. Never forecasts beyond the latest published quarter. Residential flats and houses only; commercial and non-agricultural plots with "residential index used as a guide"; none for agricultural land. |
| RR-12 | **Value that feeds net worth** per spec §6.3: the typed value while under 12 months old; after that, for properties set to "follow the index" (default for residential in covered cities), the typed value rolled forward by the index, labelled. The user can set "keep my value fixed". (Owner decision N2.) |
| RR-13 | **One-tap confirm**: when a new index quarter lands and the estimate moves more than 2 percent from the current value, the card asks "Still about ₹1.35 Cr?" with Keep, Use ₹1.38 Cr, Enter a new value. |
| RR-14 | Staleness nudge at 12 months (configurable) and the dashboard "Oldest valuation" tile (RE PDF §03, §10). |
| RR-15 | Value per sq ft in the detail view, naming the area used (RE PDF §02). |

### 5.3 Growth

| ID | Requirement |
|---|---|
| RR-16 | Appreciation, appreciation %, CAGR exactly as RE PDF §04 (actual days ÷ 365; CAGR hidden under 1 year; "–" with "Add today's value to see growth" when no value is newer than purchase). |
| RR-17 | **Total return with rent**: XIRR (`services/analytics/xirr.py`) over dated capital items, net rent received and current value. Shown under CAGR as a second line. |

### 5.4 Income and expenses

| ID | Requirement |
|---|---|
| RR-18 | Rent: monthly rent, start date, deposit (information only), escalation % (default 5, editable), renewal every 11 months (editable) (RE PDF §05). Annual rent calculated. |
| RR-19 | **Rent check** at each renewal: "Is the rent still ₹45,000?" Yes / Changed / Vacant now. Rent history kept (RE PDF p.17). |
| RR-20 | Gross yield on value, yield on cost, family yields weighted, rented-only headline (RE PDF §05). Vacancy months (optional) reduce expected rent. |
| RR-21 | Expenses (maintenance monthly or annual, property tax, insurance, repairs), net rental income and net yield (RE PDF §06). The EMI is never subtracted from rent; optional "Rent after loan interest" line. |

### 5.5 Loans

| ID | Requirement |
|---|---|
| RR-22 | Many loans per property (RE PDF §07). The user enters any three of amount, EMI, rate, tenure; the fourth is solved. Start date required. |
| RR-23 | Outstanding: typed balance with "as on" date wins; otherwise "Estimated from EMI schedule" (RE PDF §07 formula). Nudge at 6 months with "Use estimated ₹45.0 L?". Balance history kept. |
| RR-24 | LTV, end date, remaining tenure (RE PDF §07). |

### 5.6 Net worth, ownership, Ready Reckoner

| ID | Requirement |
|---|---|
| RR-25 | Net property value, member share, family net real estate (RE PDF §08). Loans split by ownership share in v1. Negative net value shown in red, never floored. |
| RR-26 | Linked loans excluded from Liabilities or shown greyed "already netted in Real Estate" (RE PDF §08). |
| RR-27 | Ready Reckoner card (RE PDF §09): if our table has the state, pick the zone (pre-narrowed by PIN and district) and see the RR value and the difference; otherwise a field for the rate, unit, area basis and year, with a "Where do I find this?" link to the state portal. Never replaces the current value unless the user chooses it. |
| RR-28 | Real estate share of tracked wealth, net and gross toggle, net by default (RE PDF §12). |

### 5.7 Dashboard and views

| ID | Requirement |
|---|---|
| RR-29 | Headline tiles (RE PDF §10): total value, loans, net real estate wealth, annual rental income, total invested, appreciation, share, oldest valuation. |
| RR-30 | Allocation by group and by use; property cards sorted by value with sort options (value, growth, yield, net value). |
| RR-31 | Growth over time: gross value, net value after loans, invested cost as a step line (RE PDF §10), filled from valuations plus index estimates (dotted where estimated). |
| RR-32 | Filters: member (by share), group, use, value basis (RE PDF §10). |
| RR-33 | Property card and detail with the ten metrics (RE PDF §11), tabs Valuation, Rent, Loan, Notes. |
| RR-34 | Past properties tab: sold properties with realised gain. |
| RR-35 | Disclaimer of RE PDF p.18 on every screen, plus "Index estimates follow the published city index and are not a valuation of your property". |
| RR-36 | Data attribution page lists RBI, NHB, India Post (GODL-India) and each state's rate source. |

## 6. States

Loading, empty (add a property, quick capture), partial ("–" with what to add), stale value chip,
estimated value chip, rough chip, under construction chip, error with retry. Never 0 for unknown.

## 7. Phasing

| Phase | Contents |
|---|---|
| 0 Spikes | 0b RBI HPI and NHB RESIDEX loading; 0d Ready Reckoner PDF parsing |
| R1 Core | PIN directory, add flow (RR-1 to RR-6, RR-8), stamp-duty estimate, valuation history and update sheet (RR-9, RR-10, RR-14, RR-15), growth (RR-16), ownership and net value (RR-25, RR-26), feed to net worth (RR-28), cards (RR-33), index estimate (RR-11) if spike 0b passes |
| R2 Income and debt | Rent, rent check, expenses, yields (RR-18 to RR-21), loans (RR-22 to RR-24), total return with rent (RR-17), dashboard, filters, growth chart (RR-29 to RR-32), net worth follows index and one-tap confirm (RR-12, RR-13), quick capture (RR-7), past properties (RR-34) |
| R3 Reference data | Ready Reckoner tables state by state (RR-27), loan certificate parsing, more states as they publish |

## 8. Acceptance (golden tests)

The RE PDF's X family (five properties) is the fixture set: total value ₹8.50 Cr, loans ₹2.10 Cr, net
₹6.40 Cr, invested ₹5.20 Cr, appreciation 63.5%, LTV 24.7%, rent ₹18.60 L, rented yield 4.83%,
all-property yield 2.19%. Baner flat: invested ₹83,00,000, appreciation ₹52,00,000 (62.65%), CAGR
9.62% over 1,933 days, gross yield 4.00%, yield on cost 6.51%, net yield 3.41%, EMI ₹44,693, estimated
outstanding ₹45,00,648 after 63 EMIs, LTV 33.3%, net value ₹90,00,000, 50/50 shares ₹45,00,000 each,
outside-sibling case ₹45,00,000 family. RR worked example: ₹1,07,00,000 and +26.2% (illustrative
rate). Plus edge cases: held under a year, no value newer than purchase, negative net value,
under construction, outside co-owner, loan solver round trips, index estimate held flat after the
last quarter, rent escalation across two renewals.

## 9. Owner decisions (answered 1 Dec 2026)

- **N1 Rough entries in net worth: yes**, flagged (see PRD-07 section 9).
- **N2 Stale values: net worth follows the index** for flats and houses in covered cities, labelled "Estimated", with a "keep my value fixed" switch, **plus reminders** (RR-13a below): the user's own value is always preferred, so we keep asking.
- **N3 Outreach emails:** the owner sends them this week. NHB and RBI matter most for this module: both spikes found reuse terms unclear.
- **N5 Area rates from users' own values:** later, with explicit consent, at least 10 properties per PIN, after a privacy review. Not in R1 to R3.

**RR-13a (added from N2): update reminders.** While net worth is using an index estimate instead of a typed value, the property card and the Real Estate page show "We are estimating this value from the NHB city index. Update it for a more accurate net worth." The reminder appears at 12 months after the last typed value, again every 6 months, and clears the moment the user enters a value or taps "Keep this value". Reminders also go through the existing notification path once that exists; until then they are in-app only.

## 10. Phase 0 results that affect this PRD

- **0b:** NHB RESIDEX loads by script (50 cities; about 51 quarters for Pune from Jun 2013, three base years to link). RBI city series is manual. R1's index estimate therefore ships on NHB; reuse needs NHB's written reply. Ask NHB before launch; fall back to a hand-typed quarterly file if they decline the portal endpoints.
- **0d:** every state rate file tried is a scan. Delhi can be hand-keyed; Haryana and UP need Hindi OCR; Karnataka untested; **Maharashtra, the sample family's state, is lookup-only**, so RR-27 ships in R1 as "find it on the state portal and type it" with a deep link. Detail: plan, "Maharashtra Ready Reckoner" chapter.
- **Stamp duty rule for the Pune example** (RR-3), per a June 2026 third-party guide, to confirm with IGR: 5% duty + 1% metro cess + 1% local body tax = 7% for a male or joint buyer (6% for a woman buying alone), plus 1% registration capped at ₹30,000. On ₹75 L that is ₹5,55,000, charged on the higher of price and Ready Reckoner value.
