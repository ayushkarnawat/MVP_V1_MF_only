# Questions for the chartered accountant (Pratik), consolidated 14 Dec 2026

One page for one meeting. Sources: `2026-12-09-debt-tax-class-explained.md` (his five "CA to confirm" points), `2026-12-14-tax-engine-review.md` (the Opus review, items D2 to D12). Until he answers, the app keeps the current behaviour. Bring a laptop with staging open and the debt explainer.

## A. From the debt tax-class explainer (9 Dec)
1. **Which test for sales in 2023-24 and 2024-25.** The app applies the newer "more than 65% debt" test to every sale. For those years the older test applied ("not more than 35% in Indian shares"). A Balanced Hybrid or Multi Asset fund could pass one test and fail the other. Should the app model the older test for those years?
2. **Boundary cases** of the 65% test (what counts as debt, what happens exactly at the line). See section "boundary cases" of the explainer.
3. **A Conservative Hybrid fund taxed on its SEBI category alone**, before any holdings file is in: is that right?
4. **Older debt units** (bought before 1 Apr 2023): the app uses 24 months and 12.5% with no indexation, the seeded rules for sales after 23 Jul 2024. Does that match his reading?
5. **A fund of funds that holds active equity funds** under the modern headings: tax it as "fund of funds" (not equity-oriented)?

## B. From the tax engine review (14 Dec)
6. **Rates before 1 Apr 2026** (D2): the app has only one rule set (FY 2026-27). Please confirm the rates, exemption and holding periods for sales from 23 Jul 2024 to 31 Mar 2026 and for sales before 23 Jul 2024 (15% short term, 10% long term over 1 lakh, debt at slab or 20% with indexation). Needed so earlier years (the ITR years) can be shown.
7. **Loss set-off order** (D5): today short-term losses are set against long-term gains first, equity first, which wastes the 1.25 lakh exemption and overstates tax. Please confirm the legal order (slab gains, then equity short-term, then other long-term, then equity long-term?).
8. **Holding periods for international ETFs and gold funds of funds** (D8): the app gives 24 and 12 months. Since FY 2025-26 listed units need 12 months and unlisted funds of funds 24. Please confirm.
9. **Equity-oriented status** (D9): Balanced Advantage and Dynamic Asset Allocation funds (assumed equity-oriented today); a domestic fund of funds of active equity funds; what should an unknown category fall back to?
10. **Section 87A rebate and basic exemption** (D10): should the estimate model the rebate for income under 12 lakh, or only note it? Slab tax today is gain times one marginal rate.
11. **Sign-off on seed values** (D12): STT 0.001%, stamp duty 0.005%, surcharge bands, slabs, ELSS lock-in 3 years, and the section numbering (196, 198 are the new Income-tax Act 2025 numbers).
12. **Smaller items** (owner choice, CA opinion welcome): brought-forward losses (D6, 8-year carry-forward), reinvested dividends and IDCW at slab rate with TDS above 10,000 a year (D7), gifts keep the donor's cost and holding period (D11).

## C. What he gets to look at
The seven-fund Excel (`2026-11-02-ca-excel-seven-funds.md`, runbook `2026-11-02-ca-excel-runbook.md`) and the debt explainer's worked examples. Record his answers in `decisions.md` and tell me which items change code.
