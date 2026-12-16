# Questions for the owner (acting as CA) and owner decisions (16 Dec 2026)

Answer any, in any order. I update the docs and the code settings from your answers. Each CA question has what the app does today (so "keep" is a valid answer).

## Part 1. CA questions (12)
1. **Debt test for sales in 2023-24 and 2024-25.** Today: after 1 Apr 2023 a fund counts as "debt" only if it keeps 65 percent or more in debt; older rule was "35 percent or less in Indian shares". Which rule applies to those two years' sales?
2. **Boundary of the 65 percent test.** At exactly 65 percent, and for funds that hover (64 to 66 percent over the year): which date's holdings decide, and is "at least" or "more than" 65 percent the line? App: month-end holdings, "at least".
3. **Conservative Hybrid with no holdings file yet.** Tax it on category alone (as debt-oriented) until a file exists? App: yes, with a note.
4. **Debt units bought before 1 Apr 2023.** App: long-term after 24 months, 12.5 percent, no indexation. Correct for our sales years?
5. **Fund of funds that hold active equity funds.** Tax as "fund of funds" (debt-like) or look through to equity? App: fund of funds.
6. **Rates and exemption before 1 Apr 2026** (23 Jul 2024 to 31 Mar 2026, and earlier years). Confirm the seed rows by period.
7. **Loss set-off order.** App: short-term losses against long-term gains first. Right, or the reverse?
8. **Holding periods** for international ETFs and gold funds of funds. App: 24 months for the first, 12 for the second. Right?
9. **Equity-oriented status** for Balanced Advantage, Dynamic Asset Allocation and unknown categories. App: only on the holdings test, otherwise not equity.
10. **Section 87A rebate and basic exemption.** Model them or only show a note?
11. **Sign-off on seed values:** STT, stamp duty, surcharge bands, slabs, ELSS lock-in, section numbers 196 and 198 (as printed in the seed table).
12. **Smaller items:** carried-forward losses, reinvested dividends (IDCW) and TDS above 10,000, gifts and cost/holding period. Model, note, or leave out?

## Part 2. Owner decisions (10 still open)
13. **Fund-manager factsheet gaps (Priority 1).** 10 houses (689 funds) need a monthly hand import, 5 houses (33 funds) have no factsheet. Long-term answer: ask the fund houses, license a vendor feed, or keep hand imports?
14. **Explore fit-card consent** (`explore_portfolio_fit`): publish the text now? And when does the Vault e-mail-forwarding consent text go live?
15. **Sector map:** review `2026-12-15-sector-map-proposal.csv` (400 rows) and say "apply".
16. **Explore methodology text, 30 real fund names for QA, wording sign-off** of the admin texts.
17. **Admin to-do items 4 to 7** (source changes, privacy requests, reference data, debt houses): your judgement.
18. **Gold production flag** needs a second owner to approve (production is a different row). Minors' gold stays out of the first release. Agree?
19. **Opening-cost convention** for a partly sold opening lot (parked since 4 Nov; 3 of 88 test runs fail).
20. **Tax fixes after the CA:** which of D2, D5, D8, D9, D10, D12 to fix, in which order.
21. **Production readiness:** admin IP allowlist, SMS vendor, pen test, backup encryption, go-live date.
22. **Stakeholder messages:** combined M2 message and M3-plus-M4 message; send when you choose.

## Answered on 15 and 16 Dec (closed)
- Retire Scorer V1: done 15 Dec. Old `/opt/unifolio` checkout deleted 16 Dec. Fund-house terms for bulk download: yes, with rate limits (done: pace 2 s, one house at a time). Everyone-on for Gold and Real Estate, asset consent text, Scorer visible.
- Still to ask LeapSwitch: a bigger disk (recommended 60 GB).
