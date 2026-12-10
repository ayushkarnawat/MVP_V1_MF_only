# SGB flagged cells review (10 Dec 2026, owner + Claude)

Scope: the 12 tranches in `2026-12-10-sgb-series-draft.csv` with `issue_date_confirmed_by_redemption_pr = N` (1, 2, 58 to 67), plus tranche 5 (date shift) and 25 (NSE maturity month). Source: RBI press releases found by web search; the CSV was not edited.

| Tranche | Checked | Result |
|---|---|---|
| 1 (2015-16 Series I) | issue date, price | Confirmed: price 2,684; issue date moved from 26 to 30 Nov 2015 (RBI release 24 Nov 2015) |
| 58 (2021-22 IX) | nominal / online price | Confirmed: 4,786 / 4,736 (RBI 7 Jan 2022). Issue date 18 Jan 2022 not stated in the result |
| 66 (2023-24 III) | nominal / online price | Confirmed: 6,199 / 6,149 (RBI 15 Dec 2023). Issue date 28 Dec 2023 consistent with the 18 to 22 Dec window, not stated |
| 67 (2023-24 IV) | nominal / online price, issue date | Confirmed: 6,263 / 6,213; issue 21 Feb 2024 (RBI 9 Feb 2024) |
| 2, 59 to 65 | not yet checked | Open. The owner should open the RBI Sovereign Gold Bond page and confirm the issue price and the issue date for each, 3 minutes each |
| 5 | issue date 23 to 30 Sep 2016 | Not yet checked (same type of shift as tranche 1) |
| 25 | NSE maturity month one earlier than issue + 8 years | Not yet checked; keep the RBI date as the master and use NSE only to cross-check |

Rule until all 12 are confirmed: H-G3 loads only tranches with a confirmed issue date; the rest stay out of the master. Never edit a cell from memory.

## Update 10 Dec (second pass, web search plus page reads)

- **Prices confirmed from RBI issue-price releases:** tranche 59 (2021-22 X: 5,109 / 5,059, issued 8 Mar 2022 as stated by the search), 62 (2022-23 III: 5,409 / 5,359), 63 (2022-23 IV: 5,611 / 5,561), 64 (2023-24 I: 5,926 / 5,876), 65 (2023-24 II: 5,923 / 5,873). Subscription windows: 62 Dec 19-23 2022, 63 Mar 6-10 2023, 64 Jun 19-23 2023, 65 Sep 11-15 2023.
- **Issue dates are NOT stated in those price releases** (page read of all four). The CSV's dates for 62 to 65 (27 Dec 2022, 14 Mar 2023, 27 Jun 2023, 20 Sep 2023) fit a window end plus a few days but are unconfirmed. Search summaries that said "issued Dec 16 2022" etc. gave the **announcement** date; do not use them.
- **Still unconfirmed:** tranche 2 (2016 Series II; RBI releases dated 4 Mar 2016; the earlier 2016 tranche with price 2,600 was announced 15 Jan 2016, subscription 18-22 Jan; the CSV's 8 Feb 2016 issue date is unconfirmed, and the CSV row may be mislabelled: check which tranche carries 2,600), 60 and 61 (2022-23 Series I and II; release dates 17 Jun and 19 Aug 2022), 5, 25, and all issue dates for 58 and 62 to 65.
- **The RBI SGB listing page could not be read in full by the fetch tool** (97k characters, only 40k returned); it lists release titles, not issue dates. Issue dates need the GoI notifications or the RBI redemption press releases (the CSV flag `issue_date_confirmed_by_redemption_pr = N` means exactly that).
- **Rule for H-G3 stays:** a tranche loads only with a confirmed issue date. Practical route: the owner opens each tranche's GoI notification on the RBI site (or NSE's listing date) and confirms, or the owner agrees a different rule (e.g. load tranches with price confirmed and issue date derived from the subscription window per the GoI pattern, marked `issue_date_derived`).

## Owner decision (10 Dec): derive unconfirmed issue dates from the subscription window
Where an issue date is not confirmed, take the CSV date only if it falls 3 to 8 days after the window closes, load it with `issue_date_derived = true`, and replace it when a redemption press release or notification confirms it. Prices and windows must still be confirmed (done for 1, 58, 59, 62 to 67). Still to confirm: tranche 2 (and which tranche carries 2,600), 60, 61, 5, 25. Risk: a wrong derived date shifts the half-yearly interest dates by a few days.

## Confirmation addendum (10 Dec 2026, evening): tranches 2, 5, 25, 60, 61 now confirmed from RBI text
Checked against the RBI press-release pages themselves (tranches 5, 60 and 61 re-fetched directly by the orchestrator; the CSV rows already match):
| Tranche | Price (nominal / online) | Window | Issue date | RBI releases (prid) |
|---|---|---|---|---|
| 2 | 2,600 | 18-22 Jan 2016 | 8 Feb 2016 | 35997 (price, window), 35980 (issue date). RBI's title is "Sovereign Gold Bond Scheme 2016"; the CSV's series label is ours. |
| 5 | 3,150 | 1-9 Sep 2016 | 30 Sep 2016 (moved from 23 Sep) | 37918 (price, window), 38117 (the shift) |
| 25 | 3,119 / 3,069 | 24-28 Dec 2018 | 1 Jan 2019 | 45797 (price), 45177 (calendar). Maturity 1 Jan 2027 (the NSE symbol SGBDEC26 is only a label). |
| 60 | 5,091 / 5,041 | 20-24 Jun 2022 | 28 Jun 2022 | 53887 (price, window), 53873 (calendar) |
| 61 | 5,197 / 5,147 | 22-26 Aug 2022 | 30 Aug 2022 | 54237 (price, window), 53873 (calendar) |
Issue dates for 60, 61 and 25 come from the RBI issuance calendar, not a redemption release: confirmed, so `issue_date_derived` stays false. **All 67 tranches now have a confirmed price and subscription window; H-G3 is unblocked.** (Search-engine summaries were not used as sources.)
