# Tax engine review (14 Dec 2026)

Reviewed by an independent Opus pass on tag `debt-rc3` (what staging runs), compared with `mf-rc`. Note: `leapswitch-redesign` has no tax code at all (the tax engine lives only on the release lines).

## What is correct
Rates 20% / 12.5% with the 1.25 lakh exemption, 4% cess, "more than 12 or 24 months", the 31 Jan 2018 grandfathering formula, the 1 Apr 2023 debt split, the "more than 65% debt" specified-fund test, FIFO, switch-out as a sale, merger and face-value carry-over, bonus units at zero cost, exemption kept per member, new-regime slabs.

## Defects, worst first
| # | Severity | Problem | Fix | Owner/CA needed? |
|---|---|---|---|---|
| D1 | Critical, **already fixed in `debt-rc`** (on staging) | In `mf-rc`, every index fund, ETF, aggressive hybrid and arbitrage fund was classed "other", which blanked the member's whole tax estimate. One Nifty index fund wiped the page. | Deployed with `debt-rc` | No |
| D2 | High | Only one rule set exists (FY 2026-27, from 1 Apr 2026). Any sale before that date has no rule, so its gain is not worked out and earlier years (FY 2025-26, 2024-25, the ITR years) cannot be shown. Rates before 23 Jul 2024 were different (15% / 10%, 1 lakh exemption, debt at 20% with indexation). | Seed rows for 23 Jul 2024 to 31 Mar 2026 and for earlier; allow back-dated versions that do not overlap | **CA to confirm the rates** |
| D3 | High | The admin "Tax rules" page is disconnected and shows made-up text ("2 versions", names, "38 cases · all pass"). It shows only draft versions, so the real active rules look missing, and it has no draft/activate action. Editing there changes nothing. | Show active and retired versions; add draft and activate; fill the text from the API | Owner: confirm who approves rules |
| D4 | High | One warning blanks everything. "History incomplete", a missing 2018 NAV or a missing rule in **any one fund** blanks that member's estimate and the family totals. This is the most likely reason tax "feels wrong or empty". | Block only the affected fund, keep the other totals and label them partial | Owner: wording of the partial label |
| D5 | Medium-High | Loss set-off order costs the user money: short-term losses always go against long-term gains, equity first, wasting the 1.25 lakh exemption; slab losses never offset anything. Tax is overstated. | Apply losses to slab gains first, then equity short-term, then other long-term, then equity long-term | **CA to confirm** |
| D6 | Medium | No carry-forward of past losses and no brought-forward input (the law allows 8 years). | Per-member brought-forward loss input | Owner decision |
| D7 | Medium | Reinvested dividends are left out of income, and IDCW is never taxed in the estimate although the page says the slab is used for IDCW. | Add reinvested dividends; tax IDCW at slab or remove the sentence | Owner (wording) |
| D8 | Medium | International ETFs are given 24 months and gold funds-of-funds 12 months; since FY 2025-26 listed units need 12 months and unlisted funds-of-funds 24. | Split the ETF and fund-of-fund rows | **CA to confirm** |
| D9 | Medium | Defaults: Balanced Advantage assumed equity-oriented; a domestic fund-of-funds of active equity funds may be wrongly equity; unknown headings fall back to "other". | Use holdings data; map the fallback to a real class | **CA to confirm** |
| D10 | Low-Med | No section 87A rebate or basic-exemption shortfall; slab tax is gain times one marginal rate. Overstates tax under 12 lakh income. | A note, or model the rebate | **CA to confirm** |
| D11 | Low | Gifts treated as unknown cost and date; no bonus or dividend stripping; unmatched side-pocket units get zero cost; every slab gain is labelled "Debt fund gains" including hybrid, gold and international. | Donor's cost; fix the label | Owner (label is copy) |
| D12 | Low | Seed note says STT, stamp duty, surcharge bands, slabs and ELSS lock-in are "pending" the CA; sections 196 and 198 use the new Income-tax Act 2025 numbering. | CA sign-off, then drop the note | **CA** |

## Where it went wrong, in short
The engine itself is sound for the current year, but three things make it feel broken: the classifier gap on index funds (fixed on staging already), the "one problem blanks everything" rule (D4), and only one year of rules (D2). The admin tax-rules page (D3) being a mock means nobody can correct a rule without a developer.

## Tests that would have caught each
A portfolio with one Nifty index fund still shows an estimate (D1); a sale on 15 Mar 2026 and one on 10 Jun 2024 use the rates for their date (D2); an admin test that the active version is visible and a changed rate changes the report (D3); two funds, one with incomplete history, the other still totals (D4); a debt slab loss with equity long-term gains offsets (D5); a brought-forward loss reduces gains (D6); a reinvested dividend appears in income (D7); an international ETF held 13 months is long-term (D8); a golden table of tax class per SEBI category (D9); known-answer tests from a chartered accountant (D10).

## What to ask the chartered accountant (one meeting)
1. The tax rates and exemption for sales from 23 Jul 2024 to 31 Mar 2026 and before 23 Jul 2024 (D2).
2. The order in which short-term losses are set against gains (D5).
3. Holding periods for international ETFs and gold funds-of-funds (D8).
4. Equity-oriented status of Balanced Advantage funds and domestic funds-of-funds (D9).
5. Whether to model the section 87A rebate (D10).
6. Sign-off on STT, stamp duty, surcharge bands, slabs and ELSS lock-in (D12), and the section numbering.

## Proposed order (nothing built yet; owner to approve)
1. Now, no CA needed: D4 (partial totals) and D3 (make the admin page real). 2. After the CA meeting: D2, D5, D8, D9, D10, D12. 3. Later: D6, D7, D11.
