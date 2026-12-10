# PRD-07 — Gold Tracker (`/portfolio/gold`)

**Status (2026-11-23):** proposed, not built. Supersedes nothing; it turns the stakeholder's
`Unifolio_Gold_Analytics_Requirements.pdf` (v1.0, Oct 2026, "the Gold PDF" below) into Unifolio's
product requirements, applying the owner's direction of 23 Nov 2026: build in-house, use only free and
legal sources, and make adding gold feel effortless. The Gold PDF stays the authority for **formulas,
worked examples and screen content**. This PRD is the authority for **scope, data sources, add flows
and phasing**. Where they differ, the difference is stated here.

Companion documents:
- Reading of both PDFs: `Docs/gold-real-estate/study/2026-11-23-gold-real-estate-pdf-study.md`
- Data model, engines, APIs, jobs: `Docs/gold-real-estate/specs/2026-11-23-gold-real-estate-data-model-and-engines.md`
- Architecture decision: ADR-008 in `Docs/PRDs/ADR-Technical-Stack-Decisions.md`
- Planning workbook with mockups and decided questions: `Docs/gold-real-estate/plan/2026-11-21-gold-real-estate-plan.html`
- Research and outreach: `Docs/gold-real-estate/research/`, `Docs/gold-real-estate/outreach/2026-11-23-gold-real-estate-data-outreach.md`
- Sister module: `PRD-08-Real-Estate-Tracker.md`

---

## 1. Problem and goal

Indian families hold gold as bonds (SGB), demat units (ETF), fund units and jewellery. It is often
5 to 15 percent of family wealth and almost never tracked, because the forms differ, prices are
scattered and nobody has the bill for gold bought twenty years ago.

**Goal:** answer three questions for the whole family in ten seconds: *how much gold do we have, what is
it worth today, and how has it done?* And make adding gold so easy that a family's entire gold, locker
included, goes in within five minutes.

**Success measures (first 90 days after launch):**
- Median time to add one physical piece: under 30 seconds. One SGB: under 20 seconds.
- Share of users with a CAS import who also add gold: 30 percent or more.
- Share of gold holdings saved without a typed purchase price (estimated, gift, rough): tracked, not
  targeted. It shows whether the no-bill paths are doing their job.
- Zero support tickets of the type "my gold fund is counted twice".

## 2. Product principles (in this order)

1. **In-house first.** Every price is computed by us from free, legal inputs. Licences are upgrades.
2. **Type only what only the user knows.** For gold that is: what it is, whose it is, and how much.
   Everything else is filled, defaulted or estimated, and editable.
3. **Honest numbers.** Source and date on every price (Gold PDF golden rule 4). Estimated costs,
   rough entries and indicative prices are labelled as such, every time.
4. **One unit of truth: grams of fine gold** (Gold PDF golden rule 3).
5. **Indian formats everywhere** (₹1,00,000, ₹40.00 L, grams to 2 decimals).

## 3. Scope

**In scope:** SGB, Gold ETF (demat and MF folio), Gold Fund (fund of funds), physical gold (jewellery,
coins, bars); value, P/L, return %, XIRR, SGB interest and maturity, fine-gold roll-up, type and
member allocation, share of tracked wealth, gold's own 1Y/3Y/5Y/10Y returns, "same money in gold",
gold loans (pledged), past holdings, reminders. Family and per-member scope (existing scope switcher).

**Out of scope (as in the Gold PDF, p.17):** price forecasts and buy/sell suggestions, tax
calculations, jewellery photo recognition or weight estimation. **Later, cheap because the engine is
metal-agnostic:** silver, digital gold (app wallets), jeweller savings schemes. Desktop web only, as
in the other batches.

## 4. Where every number comes from

| Gold type | Holdings arrive by | Price | Typed by the user |
|---|---|---|---|
| Gold Fund | CAMS / KFintech statement (already built) | AMFI NAV (already ingested) | nothing |
| Gold ETF in an MF folio | CAMS / KFintech statement | AMFI NAV | nothing |
| Gold ETF in demat | **Manual** (demat import is out of the first program) | AMFI NAV of the ETF, labelled "NAV" | units (manual path) |
| SGB | **Manual** (2 typed fields) | **Unifolio gold rate (999)** | series and grams |
| Physical | manual (single or locker list) | **Unifolio gold rate × purity** | what, weight, purity |

**The Unifolio gold rate** is our own daily 999 rate, derived from the NAVs of India's gold ETFs
(public, free, already in our database) and calibrated on every new RBI Sovereign Gold Bond price (an
official IBJA 3-day average, about every 7 weeks), cross-checked against what each ETF discloses it holds.
**Spike 0c (1 Dec 2026) passed: median error 0.14% against RBI's own prices, 0.44% at worst.**
Since 1 April 2026 SEBI requires ETFs to value their gold at the domestic exchange spot price, so these
NAVs track the Indian price. Method, quality gates (median across ETFs, drop ETFs with unit breaks, at least 3 clean ETFs) and history: spec sections 4.2 and 4.2a.

It is labelled **"Unifolio gold rate · 999 · derived from 14 gold ETF NAVs · 30 Sep 2026"**, never
"IBJA". If an IBJA licence is signed later, the label and source switch with no other change.

**Differences from the Gold PDF:**
- PDF p.6 and p.16 price SGB and physical gold from a licensed IBJA feed. **Here: Unifolio gold rate.**
- PDF p.6 prices ETFs at the exchange closing price. **Here: AMFI NAV** (exchange display needs an NSE
  EOD licence, ₹1,00,000 a year per medium). The PDF's SGB "last exchange price for information" is dropped.
- PDF p.17 puts the historical returns card in Phase 3 "because it depends on licensed price history".
  **Here: Phase 1**, from our own derived history back to 2007.

## 5. Requirements

IDs are stable for plans and tests. "PDF §n" points to the Gold PDF section with the formula and example.

### 5.1 Adding gold

| ID | Requirement |
|---|---|
| GR-1 | One "Add gold" entry on the Gold page, the Investments page Gold row and the "+ Add data" menu. |
| GR-2 | Step 1 asks the type (four cards) and the owner (member picker, default: the member in scope, or the head in family scope). Held-in is optional and defaulted by type (SGB → Demat, ETF → Demat, physical → Locker / home). |
| GR-3 | **Gold Fund** selected: no form. Show the gold funds already found in the user's statements, tagged "From your mutual fund statement", and a link to import a statement if none. |
| GR-4 | **SGB**: one search box takes a series name ("2020-21 Series I"), ISIN, or a month ("April 2020"). Picking a tranche fills issue date, issue price, online price, rate, maturity and early-exit window from `sgb_series` (all 67 tranches seeded from RBI press releases). The user types **grams**. Purchase defaults to "Bought at issue" (date = issue date, price = issue price, or online price if "Applied online" is on). "Bought later on the exchange" reveals date and price. |
| GR-5 | **Gold ETF (demat)**: search by name or ISIN over gold-category schemes. The user types **units**. Grams per unit is **derived** (`NAV(t) ÷ price_per_g(t)` from the calibrated ratio, spec 4.2a and 12.B.2); the AMC disclosure is a cross-check only (it does not give units outstanding, and HDFC, ICICI, Kotak and Axis are hand-import houses). **Unit splits:** typed units are rescaled when a split is detected and confirmed (GR-37). Purchase: see GR-7. |
| GR-6 | **Physical**: form chips (Jewellery, Coin, Bar). Jewellery shows item presets as chips (Necklace, Chain, Bangles, Ring, Earrings, Mangalsutra, Other) that also name the holding. Coins and bars show standard weights as chips (1, 2, 5, 8, 10, 20, 50, 100 g; bars also 1 kg) plus "Other". Purity defaults 22K for jewellery and 24K for coins and bars (PDF §07). The user types **weight** (jewellery: gold weight only, tooltip from PDF §07). HUID and making charges optional. |
| GR-7 | **Purchase details, three paths** (ETF and physical): **GR-7a (G1)** **"I know what I paid"**: date (day, month or year precision) plus any two of quantity, price, amount; the third is calculated (PDF §02). **GR-7b (G2)** **"Estimate it for me"**: month or year only; cost = fine grams × Unifolio gold rate then (monthly average for month precision, annual average for year precision, RBI annual price table before 2007: spec 12.B.3) × (1 + default making %: jewellery 12, coin 3, bar 1, configurable), saved as *Estimated cost* (spec §4.4). **GR-7c (G2)** **"It was a gift or inheritance"**: date received; value on that date becomes the starting point, labelled *Value when received*. |
| GR-8 | "+ Add another purchase" for several purchases in one holding (PDF §02). Each purchase is a dated transaction. |
| GR-9 | **Review** before saving shows value today with source and date, P/L, return % and XIRR (or why hidden). |
| GR-10 | **Locker list**: a table entry for many physical pieces at once: one row per piece (item preset, owner, weight, purity, purchase path), defaults copied down, saved together. |
| GR-11 | **Quick capture** (after a CAS import, and from the empty state): "About how much gold does your family have?" with chips (Under 50 g, 50 to 100 g, 100 to 250 g, 250 to 500 g, 500 g+ (midpoint 600 g), or type a number) and an optional owner. Saves one rough physical holding at the band's midpoint, 22K, flagged **Rough** until refined. Refining replaces it, and while a rough entry exists every add or locker-list save asks "Is this part of your rough entry of about 175 g?" (spec 12.A.2). |
| GR-12 | Every auto-filled field is visibly auto and editable. Save never blocks on optional fields. Under-a-minute target holds for every path; GR-4 and GR-6 need 2 and 3 typed values. |

### 5.2 Valuing and returns

| ID | Requirement |
|---|---|
| GR-13 | Current value per type exactly as PDF §03; physical = fine grams × Unifolio gold rate; making charges never added back. |
| GR-14 | Stale price: more than 3 business days old shows "Price as on 25 Sep · feed delayed" (PDF §03). A low-confidence derived rate shows "indicative" and never blocks values. |
| GR-15 | Physical only: the user may enter a jeweller's buy-back quote; source shows "Jeweller quote" (PDF §03, "Manual"). |
| GR-16 | P/L, return %, SGB total return including interest: PDF §04. |
| GR-17 | XIRR: PDF §05, through `services/analytics/xirr.py` and nothing else. Family XIRR is one calculation over all flows. Hidden when the first flow is under 365 days old. SGB XIRR shown with and without interest. **Family totals use only holdings with a purchase or estimated cost (GR-18a).** |
| GR-18 | Visibility by cost basis: estimated cost shows returns "based on estimated cost"; gift shows returns "since received"; unknown and rough hide return and XIRR (spec section 5). |
| GR-18a | **Family performance rule:** family P/L, return %, XIRR and "Same money in gold" use only holdings whose cost basis is `purchase` or `estimated_from_rate`, on both the value and the cost side. Rough, unknown and gift holdings count in Total value (N1) but not in performance; the tile footnote reads "Returns exclude 2 holdings without a cost (₹26 L)". (Opus review B1; spec 12.A.1.) |

### 5.3 SGB

| ID | Requirement |
|---|---|
| GR-19 | Interest schedule generated from the tranche on the issue price (PDF §06), only for dates on or after the user's purchase; any payment can be overridden with the amount credited. |
| GR-20 | Maturity = issue + 8 years; early exit from year 5 on interest dates (PDF §06). |
| GR-21 | **Automatic redemption**: when RBI publishes the final redemption price for the holding's series and the date has passed, the holding closes with that price (source "RBI redemption notice") and moves to Past holdings. Premature redemption closes the same way only when the user marks "I redeemed early". **Before closing, ask once "Did you still hold this bond on <date>?" (default yes after 30 days)** so a bond sold on the exchange gets no phantom redemption (spec 12.B.5). The Past holdings list exists even if the sale action (GR-23) is cut. |
| GR-22 | Reminders 60 days before maturity and before each early-redemption window (PDF §06), with the last RBI price shown in the reminder. |

### 5.4 Selling, exchanging, pledging

| ID | Requirement |
|---|---|
| GR-23 | A sale is a transaction; realised profit stays in history; a fully sold holding moves to Past holdings (PDF p.17). |
| GR-24 | **Old-gold exchange**: one action on a physical piece: "Exchanged at a jeweller". Records the fine grams given (or the credit the jeweller gave) and opens the new piece with its weight, purity and any amount paid on top. |
| GR-25 | Pledged toggle with lender and outstanding (PDF §10); net gold value = value − outstanding gold loans; not shown again in Liabilities. |

### 5.5 Dashboard and views

| ID | Requirement |
|---|---|
| GR-26 | Eight headline tiles (PDF §08), with "Share of tracked wealth" instead of "of net worth" until Equity and Fixed Income are live. |
| GR-27 | Type allocation donut with the paper/physical insight (PDF §09), plus a second lens: Liquid (ETF, fund), Earns interest (SGB), In the locker (physical). |
| GR-28 | **Gold itself** card: 1Y, 3Y, 5Y, 10Y from our rate history (PDF §11), with source and date. |
| GR-29 | **Same money in gold**: "If the same rupees had bought 24K gold on the same dates" as an XIRR on the family's own outflows, shown beside family XIRR (PDF §11, Phase 2 there and G2 here); excludes estimated, gift, rough and unknown-cost holdings. |
| GR-30 | **This month** line: "Your gold is up ₹62,400 this month (gold rate +1.6%)". |
| GR-31 | Holding list with filters (member, type, held in), sort by value (default), return, XIRR, maturity; status chips (PDF §12): Matures '28, Early exit open, Price delayed, Pledged, Estimated cost, Rough. |
| GR-32 | Holding detail: the twelve attributes (PDF §12), transactions, SGB interest schedule, price history line. |
| GR-33 | Gold Fund and MF-folio ETF rows are read-only here, tagged, and link to the fund's page. |
| GR-34 | Disclaimer text of PDF p.17 on every gold screen, with "Unifolio gold rate is derived from public gold ETF NAVs and is indicative" added. Product copy for the rate: "Unifolio's estimate of the 24K (999) gold price, before GST and making charges. Usually within 0.5% of the market benchmark. Jewellers' buy and sell prices differ." **Never name IBJA** (spec 12.B.8). |

### 5.6 Net worth and allocation

| ID | Requirement |
|---|---|
| GR-35 | Gold counts once in the net-worth aggregator; Gold Funds and MF-folio gold ETFs move from Mutual Funds to Gold in net worth and allocation only. MF screens are unchanged. |
| GR-36 | Home allocation "Gold" = MF look-through gold (which already contains Gold Funds and folio gold ETFs) **plus Gold-module assets whose `source` is not `mf_link`**; the "By source" dialog reconciles to the Gold page with a line "gold inside other funds". Investments page Gold row shows value, share, invested, gain, XIRR. Aggregator test: a CAS-held gold fund appears once (spec 12.A.3). |

## 6. States

Loading skeleton; empty (three ways in: from statements, add by hand, quick capture); partial
(price missing: "–" with a tooltip); stale price chip; low-confidence rate wording; rough entry chip;
error with retry. Never 0 for unknown (PDF p.17).

## 7. Phasing

| Phase | Contents |
|---|---|
| 0 Spikes | **Done:** 0c derived-rate accuracy (PASS on 1 Dec; the 10 Dec re-verification is in research/2026-12-10-spike-0c-v2-verification.md). **Parked, not blocking:** 0a demat statements (demat import is out of the first program) |
| G1 Core | Unifolio gold rate engine, history and daily job (spec 4.2, 4.2a, 4.2b); RBI anchor reader; SGB master seeded from `research/data/2026-12-10-sgb-series-draft.csv` after the 1-hour review; GR-1 to GR-6, **GR-7a**, GR-8, GR-9, GR-12 to GR-20 (incl. **GR-18a**), GR-26, **GR-27a** (type donut and insight), GR-28, GR-31 to GR-36, **GR-37** (splits), GR-38 (lifecycle hooks) |
| G2 Depth | **GR-7b, GR-7c**, GR-10, GR-11, GR-21 to GR-25 (Past holdings list always kept), **GR-27b** (second allocation lens), GR-29, GR-30, GR-39 (SGB reminders via notifications), GR-41 (pre-2007 estimates), GR-42 and GR-43 (optional: target band, resale deduction) |
| G3 Bulk | Demat statement import for **gold ETFs only, and only if the owner's real-statement test passes** (**out of the first program**: the real layout of a depository statement is unknown and no public sample exists). IBJA as an alternative source if licensed |

## 8. Acceptance (golden tests)

The Gold PDF's X family (six holdings, 30 Sep 2026, ₹15,500 per g illustrative) is the fixture set,
with the rate injected through the provider interface. Every figure must match: total ₹40,00,020,
invested ₹12,66,950, P/L ₹27,33,070, 215.7%, fine gold 258.07 g, SGB interest ₹25,540; XIRRs 22.28% /
20.65% (Series I with/without interest), 41.39%, 31.16%, 23.46%, 15.72%, 21.42%, family 20.74%;
allocation 19.4 / 20.5 / 23.4 / 36.8; share 3.32% of ₹12.05 Cr. Plus edge cases: held under a year,
price 4 business days old, low-confidence day, gift path, estimated-cost path, rough entry, SGB final
redemption, old-gold exchange, pledged holding, fully sold holding.

## 9. Owner decisions (answered 1 Dec 2026)

- **N1 Rough entries in net worth: yes**, with a "Rough" chip and a footnote ("includes 3 rough entries"); refining replaces the rough row.
- **N3 Outreach emails:** the owner sends them this week, one at a time, from a company address.
- **N4 Silver and digital gold:** after gold is live, as a small follow-up on the same price engine.
- N2 and N5 are Real Estate decisions: see PRD-08 section 9.

## 10. Phase 0 results that affect this PRD

- **0c gold rate accuracy: PASS** (0.14% median error). The benchmark card, estimated cost and same-money-in-gold all rely on it.
- **0a demat:** not finished; needs one of the owner's own NSDL or CDSL statements (command in the 0a report). Until then manual entry is the only promised path for SGB and gold ETF.
- Open: the four 2026 NAV unit breaks (Groww, LIC, Invesco, DSP) are handled by the quality gate; confirm them against AMC notices during the build.

## 11. Requirements added by the 10 Dec Opus review

Phase F owns migrations, `USER_DATA` registration, notification kinds, consent plumbing, `app_settings` keys and
feature flags for **all** new tables (spec 12.F). Phase X owns RR-35, RR-36 and the cross-screen copy.

| ID | Requirement | Phase |
|---|---|---|
| GR-37 | **Unit splits.** `scheme_corporate_actions`; the 3x NAV-break detector proposes, a person confirms in the admin site, typed units are rescaled with a visible "Units adjusted for 10:1 split on 6 Feb" row (spec 12.B.1) | G1 |
| GR-38 | **Lifecycle and privacy hooks:** `assets.privacy` (erasure, export), `USER_DATA` registration, member removal and merge hooks, locker list kept out of notifications, digests and PDF export (spec 12.F.6, 12.E.3) | F |
| GR-39 | **SGB and gold reminders** through `notifications.notify()` with the shared family budget (spec 12.D) | G2 |
| GR-40 | **Consent: both** a separate feature consent published from the admin site and a Privacy Policy wording update (spec 12.E.1); `get_data_user` on every route | F (plumbing), X (copy) |
| GR-41 | **Estimated cost before 2007** from RBI's annual domestic gold price table, labelled "annual average" (spec 12.B.3) | G2 |
| GR-42 | Optional advisor **target band** for gold share (PDF section 10): "3.3% below target" | G2 (optional) |
| GR-43 | Optional **resale deduction %** on physical gold value (PDF section 07) and the "new jewellery shows a loss" explanation line | G2 (optional) |

## 12. Golden tests: authoring rule

The PDF's X family cannot be asserted as written: the Gold Fund and the coins have no purchase dates, and with the
dates their own XIRRs imply the family XIRR is **20.72%**, not 20.74% (spec 12.B.9). Fixtures are authored as one file
with every dated cash flow; the 0.02-point deviation is recorded; tolerances are ±0.01 point for percentages and the
rupee for money.
