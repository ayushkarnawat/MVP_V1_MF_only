# PRD-13 — Tax & Gains and Tax Information

**Status:** Current (as built)
**Last verified against code:** 2026-12-18 (`36a7d8f1`, tag `qa-fixes-rc2`, Alembic 0099)
**Owner area:** Customer web app → Mutual Funds → Tax & Gains tab; Profile → Tax information; admin Tax rules (PRD-15); PDF "Capital Gains & Tax Report" (PRD-16)
**Related:** [PRD-12 Vault](PRD-12-Vault.md) · [PRD-14 Journal](PRD-14-Journal.md) · [PRD-15 Admin console](PRD-15-Admin-Console.md) · [PRD-16 Export and reports](PRD-16-Export-and-Reports.md) · [PRD-21 Planning (what-if)](PRD-21-Planning.md) · [Database schema](Database-Schema-Unifolio.md) · [Background jobs](../Background-Jobs-Reference.md)

> Everything on these screens is an **estimate, not tax advice**. The product says so in the page footer
> ("Estimates are not guaranteed. Tax figures are indicative. Mutual fund investments are subject to market
> risks.") and in the report.

---

## 1. Purpose

Show a family, for each Indian tax year (April–March), the capital gains realised from mutual fund sales and the
unrealised gains still held, split short-term and long-term, with an indicative tax estimate, lot by lot. The rules
(rates, holding periods, exemption, grandfathering) are **dated reference data** managed by admins, never hard-coded
in the screens, so a Budget change is a data change with review, not a release.

## 2. Users

| User | What they do |
|---|---|
| Family member with data access | Reads the Tax & Gains tab for the family or one member; sets each member's tax inputs; creates the PDF report |
| Admin Reviewer / Owner / Ops (PRD-15) | Draft, approve, activate or (Owner) change tax rule versions; override a scheme's tax class |

## 3. Scope (built)

1. **Tax & Gains tab** (`/portfolio/mutual-funds/tax-and-gains`): year selector, four tiles (realised short-term,
   realised long-term, estimated tax, unrealised gain), "how the estimate is worked out" card, gains by fund house,
   lot tables (Realised / Unrealised), "Not included in these totals" card, banners, "Create report".
2. **Tax rules engine** with dated, versioned rules per tax class, seeded for **2026-27** (`v2026.1`).
3. **FIFO lot replay** from confirmed transactions, with grandfathering at 31 Jan 2018 for equity-oriented funds.
4. **Per-member tax inputs** (regime, slab rate, income band, residency) at Profile → Tax information
   (`/profile/tax`), used for the debt-fund slab estimate and the surcharge.
5. **IDCW payouts and TDS** shown as income lines (transaction type `tds` exists from migration 0066).
6. **Partial totals**: sales or holdings that cannot be worked out are listed under "Not included" instead of blanking the page.
7. **Nightly reminder** when lots are about to become long-term (job `tax-lot-reminders`).
8. **CA case suite**: an executable set of the CA's worked cases is run against any draft rule version before it can be approved.
9. **PDF report** (kind `tax`) saved to the Vault (PRD-16).
10. A **what-if** calculator (sell/buy comparison, exit load, break-even) shares this engine; its product behaviour is in PRD-21.

## 4. Out of scope / deferred

| Item | State |
|---|---|
| Filing support, ITR schedules, Form 26AS/AIS import | Not built |
| Equity shares, bonds, gold or property gains | Not built here (Gold and Real estate have their own PRDs; this engine is mutual funds only) |
| Surcharge for slab-taxed debt and the `surcharge_cap` applicability to it | Marked "CA placeholder" in the 2026-27 seed: values are estimates pending the CA's confirmation |
| STT/stamp duty inputs, ELSS lock-in, surcharge bands, slab choices | Seeded, but flagged "CA placeholders pending confirmation" (`approval_note` of seed v2026.1) |
| Rules for tax years other than 2026-27 | Only 2026-27 is seeded; earlier years return `422 no_rules_for_year` unless an admin adds them |
| Loss carry-forward across years, advance-tax schedule | Not built |
| Non-resident specifics beyond storing `residency` | `residency` is stored; no separate NRI computation exists in the engine |

## 5. User flows

### 5.1 Read the year
1. Open Tax & Gains. Default year = the current Indian tax year (IST). The year list is every year that has an
   active/retired rule set effective on or before today (`GET /tax-gains/years`).
2. Scope is the whole family (`GET /household/aggregate/tax-gains`) or one member
   (`GET /household-members/{id}/tax-gains`), `?tax_year=2026-27`.
3. Tiles, the estimate card, fund-house bars, lots and "Not included" render from one response.

### 5.2 Fix missing inputs
* "Set your tax slab" banner → Profile → Tax information → member row: regime (`new`/`old`), slab rate (must be
  one of the regime's slabs), income band (`up_to_50l … above_5cr`), residency. `PUT /household-members/{id}/tax-profile`.
* Missing slab → the debt-fund slab line shows "Set your tax slab" and is excluded from the total.
* "Needs date" / "Unknown" lots → upload an older statement that covers the purchase (opening balances carry no date or cost).

### 5.3 Create the report
"Create report" opens the report dialog (PRD-16): tax year, scope, sections, show folios, keep unknown lots apart.
The PDF is generated in the background and filed in Vault → Created.

### 5.4 Get reminded
Nightly, lots that become long-term within the next 60 days (setting `tax.turning_long_term_days`, 1–180) produce one
notification per member per month (`tax_lot_turning_long_term`). The same rule is registered as a Journal event generator (`tax_lot_turning_long_term` portfolio events); that kind is not in the Worth-noting card label list (`events/worth_noting.py`), so it is not shown as a card (see PRD-14).

## 6. Functional requirements

| ID | Requirement |
|---|---|
| T-1 | All money is `Decimal`; the API serialises money as strings with two decimals, rates as decimal strings. No float anywhere in the tax path. |
| T-2 | Rules are looked up by tax class, **sale date** and **purchase date** (`bought_from` ≤ purchase < `bought_before`); only `active` or `retired` versions are readable. |
| T-3 | A report for a year with no readable rules returns `422 no_rules_for_year`; a malformed year returns `422 invalid_tax_year`. |
| T-4 | Duplicated member ids are collapsed so exemptions cannot be pooled twice. |
| T-5 | Totals cover only what can be worked out; every sale or holding left out is listed under "Not included" with a reason (`tax_rule_missing`, `nav_2018_missing`, `price_missing`, `unknown_date`). A total is withheld (`null`) only when something is left out and nothing remains to add up. |
| T-6 | Prices for unrealised gains come from **stored** NAVs only (no live fetch while rendering). |
| T-7 | Tax profile edits are validated against the active rule version's slab and band lists; unknown values are refused (`422 slab_not_in_regime`, `invalid_income_band`, `invalid_tax_profile`). If no active "income" rule exists the profile API answers `503 tax_rules_unavailable`. |
| T-8 | The page and the report name the rule version used and say when the Owner changed rules after the CA's review (`rules_ca_reviewed=false`). |
| T-9 | The tax routes are read-only and are on the export "pass-safe" list so the print browser can read them (PRD-16). |

## 7. Business rules

### 7.1 Tax classes (`services/tax/classes.py`)
`equity_oriented, specified, other_debt, hybrid, fof, gold, international, other` (+ `income` for the profile rule row).
Class comes from the fund classifier (category heading, name, look-through equity/debt mix and admin overrides,
`classify_fund`), then:
* A scheme-level override (`schemes.tax_class_override`, set by admins) wins.
* A fund of funds with debt below 65% is `fof`; at or above 65% debt it is `specified`.
* Unrecognised headings fall back to a legacy keyword guess; index funds, ETFs, aggressive hybrid and arbitrage fall to `other`.
* Per lot: debt bought **on or after 1 Apr 2023** is `specified` (slab-taxed, no indexation); bought earlier is the display class `other_debt`
  and uses the `specified` rule row with the earlier purchase window.

### 7.2 Seed rules 2026-27 (migration 0067, version `v2026.1`, effective 1 Apr 2026, status active)
| Class (window) | Long-term after | STCG | LTCG | Notes |
|---|---|---|---|---|
| equity_oriented | 12 months | 20% | 12.5% | ₹1,25,000 LTCG exemption; grandfather date 31 Jan 2018; sections 196/198; ELSS lock-in 3 years; STT 0.001% |
| specified (bought ≥ 1 Apr 2023) | — (slab) | slab | slab | |
| specified (bought < 1 Apr 2023) | 24 months | slab | 12.5% | |
| hybrid, fof, international | 24 months | slab | 12.5% | |
| gold | 12 months | slab | 12.5% | |
| income | — | — | — | holds slab choices (`new`: 0, 5, 10, 15, 20, 25, 30%; `old`: 0, 5, 20, 30%) and surcharge bands (up to 50L 0%; 50L–1Cr 10%; 1–2Cr 15%; 2–5Cr 25%; above 5Cr 25% new / 37% old) |

Common: cess 4%, surcharge cap 15% (for capital-gain classes), stamp duty 0.005%. The seed `approval_note` records "approved by the CA, 1 Dec 2026" with the
placeholders listed in §4 still pending. (These numbers are seed data; the authoritative values are whatever the active database rows say.)

### 7.3 Holding period
Long-term from `purchase date + N months + 1 day` where N is the rule's `long_term_after_months`; no N means slab-taxed with no long-term benefit.

### 7.4 Replay and cost
* FIFO lots per member, from `Transaction` rows (purchase, SIP, switch-in, bonus, gift-in, dividend reinvest, opening balance…; consumption by redemption, switch-out, gift-out).
  Segregated portfolios split cost by the recorded events. Merger/unit-history ratios are applied for the 2018 value.
* **Grandfathering** (equity-oriented, bought on or before 31 Jan 2018): cost for tax = `max(cost, min(31 Jan 2018 value, sale value))`. The 2018 NAV is the latest NAV on or up to 7 days before that date; missing → `nav_2018_missing` (listed in "Not included").
* Opening-balance lots have no date or cost → `unknown`, excluded from totals and listed.

### 7.5 Estimate (`estimate.py`)
Buckets: `equity_st`, `equity_lt`, `slab`, `other_lt`. Step order: net short-term losses against long-term gains (floor at zero) → equity LT
exemption applied to equity LT only, up to the exemption amount → tax per bucket at each lot's dated rate → surcharge = tax × the lower of the member's band rate
and the rule's cap (slab gains use the band rate uncapped) → cess on tax + surcharge. If the member has no regime/band the estimate adds the notice "Surcharge is not included." Slab gains need the member's `slab_rate`.
The five lines returned are: LTCG above exemption, equity STCG, slab gains, surcharge, cess.

### 7.6 Income lines
`IDCW payout` and `TDS` transactions inside the year appear in the report's IDCW section; TDS is summed per member (`tds_total`).

### 7.7 Rule governance (admin; PRD-15)
Rule versions per tax year move `draft → approved → active → retired`. Drafter ≠ approver (`403 own_draft`); approval needs the
**Reviewer** role (`taxrules.approve`); approval is refused if the CA case suite fails (`422 case_suite_fails`); activation retires the prior active
version the day before the new one starts. The **Owner** may change values of the active version directly with a reason ("Tax D3"); such a version is
flagged on screen and in the PDF as "changed after the CA's review" until a CA-style review is done. Every step writes an audit row.

## 8. Data

### 8.1 Tables
| Table | Purpose |
|---|---|
| `tax_rules` (0066) | One row per class/purchase-window/version: rates, months, exemption, grandfather date, caps, sections, `surcharge_bands`/`slab_choices` JSON, status, drafter/approver/activator, notes. Rates are `Numeric(9,6)` |
| `member_tax_profiles` (0066) | Per household member: `regime`, `slab_rate`, `income_band`, `residency` (no PAN) |
| `schemes.tax_class`, `schemes.tax_class_override` (0066) | Stored class and admin override |
| `transactions.type = 'tds'` (0066) | TDS lines |
| `stamp_duty_rules` (0099) | **Not tax-report data**: real-estate stamp duty reference refresh (`needs_signoff`, `source_kind`); belongs to PRD-08 |

### 8.2 API
| Method and path | Purpose |
|---|---|
| `GET /household/aggregate/tax-gains` | Family report, `tax_year` optional |
| `GET /household-members/{member_id}/tax-gains` | One member |
| `GET /tax-gains/years` | Available years |
| `GET /tax-profiles` | Members with their inputs, the rule's slab/band choices, rules version |
| `PUT /household-members/{member_id}/tax-profile` | Save inputs (partial update) |
| `POST /what-if`, `GET /what-if/funds`, `POST /what-if/save`, `POST /what-if/report` | Calculator (PRD-21); save writes a Journal note, report writes a Vault PDF |
| Admin: `/admin/api/tax-rules/*` and `/admin/api/reference/tax-class/{scheme_id}` | Rule governance and class overrides (PRD-15) |

`TaxGainsOut` fields: `tax_year`, `year_label`, `available_years`, `rule_version`, `rule_reviewed`, `rules_ca_reviewed`, `parts[]` (per member: estimate, realised,
unrealised, unknown, income, TDS, warnings), `realised_st/lt`, `lt_exempt`, `lt_taxable`, `estimated_tax`, `unrealised(_lt/_st)`, `by_amc`, `slab_missing(_names)`,
`nav_date`, `tiles`, `has_sales`, `statements_to`, `unavailable_funds`, `warnings`, `partial`, `realised_partial`, `unrealised_partial`, `not_included[]`.

### 8.3 Setting and job
Setting `tax.turning_long_term_days` (default 60). Job `tax-lot-reminders` → `scripts/tax_nightly.py`, `15 3 * * *` IST: sends the notice, prints `TAX_NIGHTLY notified=N`.

## 9. Edge cases

* Nothing sold in the year → "No sales in FY …" card with unrealised gains still shown and a link to the previous year.
* A member with no sales but unknown lots shows "N sales can't be counted yet" with the fund and member named.
* A tax year in the future of the rules or before the first rules → no year offered.
* Statement coverage: the page shows `statements_to` (earliest of the members' last statement dates) so users see how current the lots are.
* A fund whose rule is missing for a lot's dates is listed as "We can't work out tax for this fund yet."
* A member removed or merged: lots follow the merge/removal handling of the portfolio (PRD-20).

## 10. Non-functional notes

* The report computation is synchronous and read-only; it must not call outside services (`stored_only` NAV reads, no 2018 NAV fetch at render time; historical NAV loading is an explicit script: `scripts/check_grandfather_navs.py`).
* Tax profile edits take the account row lock (serialised with member removal and head changes).
* Response sizes stay small enough for the print browser to fetch them within its 90 s ready window.

## 11. Code map

| Area | Path |
|---|---|
| Routes | `backend/app/api/tax_gains.py`, `backend/app/api/tax_profiles.py`, `backend/app/api/what_if.py` |
| Engine | `backend/app/services/tax/` (`classes, rules, replay, lots, grandfather, estimate, report, profiles, availability, schemas, reminders, case_suite, rules_admin`, `whatif*`) |
| Models | `backend/app/models/tax.py` |
| Migrations | `0066_tax_tables`, `0067_tax_rules_seed_2026_27` |
| Job | `backend/scripts/tax_nightly.py` |
| Report builder | `backend/app/services/reports/tax_doc.py` |
| Frontend (customer) | `frontend/src/features/mutual-funds/tax-gains/`; `frontend/src/features/profile-v2/tax/`; print: `frontend/src/print/groups/taxGainsPrint*` |
| Frontend (admin) | `frontend/src/admin/features/settings/TaxRulesPage.tsx` |

## 12. Test coverage pointers

`backend/tests/api/test_tax_gains_routes.py`, `test_tax_profiles_routes.py`, `test_tds_xirr_route.py`;
`backend/tests/services/tax/` (`test_tax_rules, test_classes, test_estimate, test_lots, test_report, test_partial_totals, test_profiles, test_reminders, test_case_suite, test_rules_admin, test_rules_owner_change, test_tax_class_debt, test_tds, test_whatif*`);
`backend/tests/services/reports/test_reports_documents.py`; frontend `tax-gains/*.test.tsx`, `profile-v2/tax/TaxInformationPage.test.tsx`.

## 13. Open questions

1. CA placeholders (STT, stamp duty, ELSS lock-in, surcharge bands, slab choices, surcharge cap for slab-taxed debt) remain unconfirmed in the seed note: who confirms and when, and does the 2026-27 version need re-activation afterwards?
2. Earlier tax years (2025-26 and before) are not seeded; should the report offer them?
3. NRI treatment: `residency` is collected but not used by the engine; decide whether to build NRI rules or remove the field from the UI.
4. The 7-day look-back for the 31 Jan 2018 NAV is a code constant; confirm the CA accepts it.
