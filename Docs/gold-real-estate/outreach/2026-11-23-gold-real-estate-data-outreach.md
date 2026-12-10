# Gold and Real Estate: data outreach list and draft emails

*23 Nov 2026. Drafts only. Nothing has been sent. The owner sends from a company address after
reading (owner decision N3 in the workbook). Addresses come from the research files in
`Docs/gold-real-estate/research/`; "verified" means the address was seen on the
organisation's own page or document. None of these is a dependency: the build uses in-house sources
(ADR-008). These emails buy upgrades, cross-checks and permissions.*

## 1. Who to write to, in priority order

| # | Organisation | Why | To | Cc | Verified | Expected outcome |
|---|---|---|---|---|---|---|
| 1 | IBJA (rates API) | Price, display rights for a consumer app, minimum term, history depth (20 years) | nagaraj.iyer@ibja.in | ankitawadke@ibja.in | yes | A quote; the option to switch the gold rate label to "IBJA 999" |
| 2 | NHB (RESIDEX) | City series as CSV, reuse terms in a consumer app, rental index plans | ho@nhb.org.in | prosenjit.sanyal@nhb.org.in | yes / no | Machine-readable series instead of parsing PDFs |
| 3 | RBI (DSIM, for DBIE) | HPI bulk export or API, reuse terms | dsimnewdelhi@rbi.org.in | — | no (regional office) | Confirmation of reuse; a stable download path |
| 4 | RBI (SGB) | Machine-readable list of all SGB tranches and redemption prices, reuse terms | sgb@rbi.org.in | cgmidmd@rbi.org.in | no | Cleaner seed for `sgb_series` |
| 5 | AMFI | Confirm that displaying values derived from published NAVs and portfolio disclosures is fine | contact@amfiindia.com | — | yes | Comfort on the derived gold rate |
| 6 | IGR Maharashtra | Annual Ready Reckoner (ASR) rates as Excel or CSV, permission to reuse (their copyright policy requires it), terms | feedback@igrmaharashtra.gov.in | idea@igrmaharashtra.gov.in | **yes, both on IGR's own contact page (10 Dec)**; dig.it@ was not on the page | Maharashtra ingested like Delhi |
| 7 | data.gov.in (NDSAP) | API keys for the PIN directory and LGD datasets | ndsap@gov.in | — | partial | Monthly refresh by API instead of CSV |
| 8 | NSE Data & Analytics | Quote for an end-of-day licence (website and app) for SGB and gold ETF closing prices | marketdata@nse.co.in | — | yes | Tariff known: ₹1,00,000 a year per medium; only if we later want exchange prices |
| 8b | NSE Data & Analytics | Permission to use the public SGB security list (67 ISINs) as reference data (one-off seed, then when a tranche is added) | marketdata@nse.co.in | — | yes (snippets) | Confirms the ISIN seed |
| 9 | BSE data products | Same, for BSE EOD | datafeed.sales@bseindia.com | — | yes | Comparison quote |
| 10 | Property data firms (Propstack, PropEquity, Square Yards) | Startup or research tier for locality-level values, as a future option only | sales@propstack.com, info@propequity.in, connect@squareyards.com | — | yes / yes / partial | Prices on file; no commitment |

Also possible later: MCX (customersupport@mcxindia.com, ask to be routed to data licensing), IIBX
(membership@iibx.co.in, same), Surepass for an HUID lookup quote (contact@surepass.io).

## 2. Draft emails

Placeholders in angle brackets. Keep each email short; send one at a time, not as a mass mailing.

### 2.1 IBJA

> **Subject:** Data licence enquiry: IBJA rates in a family wealth-tracking app
>
> Dear Mr Iyer,
>
> We run Unifolio, a wealth-tracking web app for Indian families (mutual funds today; gold and real
> estate next). We would like to show our users the value of their Sovereign Gold Bonds and physical
> gold using IBJA's 999, 995, 916 and 750 rates.
>
> Could you share: (1) the annual price of the API and any minimum term; (2) whether the licence
> allows showing the rate and per-holding values to our logged-in users inside the app, with
> attribution to IBJA; (3) the depth of historical data available (we would like 20 years, daily
> closing); (4) any limits on storing the rates.
>
> We expect <number> users in the first year. Happy to fill in the application form or take a call.
>
> Regards, <name>, <role>, Unifolio, <phone>

### 2.2 NHB (RESIDEX)

> **Subject:** RESIDEX data in machine-readable form for a consumer app
>
> Dear Sir or Madam,
>
> Unifolio helps Indian families track their wealth, including the homes they own. We would like to
> show each user an index-based estimate of how their home's value has moved, using NHB RESIDEX for
> the 50 cities it covers, always attributed to NHB and labelled as an index estimate, not a valuation.
>
> Could you tell us: (1) whether the city-level series (assessment price and market price) are
> available as CSV or Excel, including history; (2) **written permission** to display derived estimates to our
> users commercially (a city index applied to a family's own property value and labelled as an estimate, with
> attribution to NHB); (3) whether NHB plans to publish a rental index. We have noticed that
> the RESIDEX portal serves its quarterly city series through its own data endpoints; may we read them
> once a quarter for this purpose, or would you prefer to send us the files?
>
> Regards, <name>, Unifolio

### 2.3 RBI (DSIM, House Price Index)

> **Subject:** Using the RBI House Price Index headline in a consumer app
>
> Dear Sir or Madam,
>
> Unifolio helps families track the property they own. We would like to use the quarterly all-India RBI House
> Price Index headline (published in your press releases) as a fallback guide to how a home's value has moved, always
> attributed to RBI and labelled as an index-based estimate. Because RBI's reuse terms ask for accurate,
> unmodified reproduction, may we apply the published index to a family's own value (a derived estimate, labelled as
> such), and do you have any other requirement for this use?
>
> Regards, <name>, Unifolio

### 2.4 RBI (SGB)

> **Subject:** Machine-readable data on Sovereign Gold Bond tranches
>
> Dear Sir or Madam,
>
> Unifolio tracks Sovereign Gold Bonds for its users and computes interest schedules and maturity
> dates from each tranche's terms. Is there a machine-readable list of all tranches (ISIN, issue date,
> issue price, online price, interest rate) and of the premature and final redemption prices published
> so far? We currently read the press releases. We would also like to confirm that using these
> published figures in our app is acceptable.
>
> Regards, <name>, Unifolio

### 2.5 AMFI

> **Subject:** Displaying values derived from published NAVs and portfolio disclosures
>
> Dear Sir or Madam,
>
> Unifolio uses the NAVs AMFI publishes to value our users' mutual fund holdings. We also plan to derive
> an indicative daily price of gold from the published NAVs and monthly portfolio disclosures of gold
> ETFs, to value our users' physical gold, labelled as our own indicative figure. Could you confirm
> there is no objection to this use, and whether AMFI has terms we should follow?
>
> Regards, <name>, Unifolio

### 2.6 IGR Maharashtra

> **Subject:** Annual Ready Reckoner (ASR) rates as a downloadable file
>
> Dear Sir or Madam,
>
> Unifolio helps families keep track of the property they own. We would like to show each user the
> Ready Reckoner value of their property next to their own estimate, as a reference. Are the annual
> ASR rates available as a downloadable file (Excel or CSV) for all districts, and may we use them in
> our app with attribution to IGR Maharashtra? Until then we will only link users to the e-ASR page and
> let them type the rate they find.
>
> Regards, <name>, Unifolio

### 2.7 data.gov.in

> **Subject:** API access for the All India Pincode Directory and LGD datasets
>
> We would like API keys for the All India Pincode Directory and the LGD downloads, used under
> GODL-India with attribution, to fill city, district and state when a user enters a PIN code.
> Regards, <name>, Unifolio

### 2.8 NSE and BSE (quote only)

> **Subject:** End-of-day data licence: quote for website and app display
>
> We are considering showing end-of-day closing prices for Sovereign Gold Bonds and gold ETFs to our
> logged-in users on a website and a mobile app. Please share the current licence terms and fees for
> both media, and any attribution rules. Regards, <name>, Unifolio

### 2.9 Property data firms (quote only)

> **Subject:** Startup or research tier for locality-level residential values
>
> Unifolio is a family wealth-tracking app. We are building our own index-based property estimates and
> would like to know whether you offer a startup or research tier for locality-level residential rates
> or transaction data, the price, and whether display to end users is permitted. No commitment at
> this stage. Regards, <name>, Unifolio

## 3. After a reply

Record each reply (date, who, what they allow, price) in `decisions.md` and update the matching row in
the research files. A licence changes only the provider chain in `app_settings` (spec §4.3); no screen
or calculation changes.

### 2.10 NSE Data and Analytics (ISIN list)

> **Subject:** Use of the public SGB security list as reference data
>
> Dear Sir or Madam,
>
> Unifolio tracks Sovereign Gold Bonds for its users. We would like to seed our own table of the 67 SGB tranches
> with their ISINs, taken from the public NSE security list, once, and to add a row when a new tranche is listed. No
> prices are used. Please confirm that using these public identifiers as reference data inside our app is acceptable,
> and tell us if a different attribution is required.
>
> Regards, <name>, Unifolio
