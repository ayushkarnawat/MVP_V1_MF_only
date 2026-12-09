# Real Estate: free data sources (web research, 23 Nov 2026)

*Gathered by a research subagent on 23 Nov 2026 from public web pages. "Not verified" means the point
was not confirmed on an official page. Several government portals (DBIE, igrmaharashtra.gov.in,
zapkey.com) refused automated fetches, so some answers rest on search snippets or secondary guides.
Nothing was sent or submitted. Licence wording is not legal advice; it goes into the pre-launch lawyer review.*

## 1. RBI House Price Index (HPI)

| Source | What it gives | Free | Format | Confidence |
|---|---|---|---|---|
| RBI HPI, base 2022-23 | Quarterly all-India and city indices built from registered transactions. 18 cities: the 10 older ones plus Hyderabad, Thiruvananthapuram, Pune, Ghaziabad, Thane, Gautam Buddha Nagar, Chandigarh and Nagpur | Yes | DBIE: Statistics > Real Sector > Prices & Wages. An Excel or CSV export is likely, but DBIE could not be opened. No public API found | High |
| Latest release | Q1 2026-27, released 24 Aug 2026 (117.5, +1.1% on the quarter, +3.6% on the year, provisional) | | | High |
| RAPMS (Residential Asset Price Monitoring Survey) | Housing-loan valuations from banks and HFCs in 13 cities, used for the older index | Yes | PDF / Bulletin | Medium |

Source: https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=63436

## 2. NHB RESIDEX

| What it gives | Free | Format | Confidence |
|---|---|---|---|
| 50 cities, quarterly. Two series: index at assessment price (bank and HFC valuations) and index at market price (developer quotes for under-construction units). City level only, no locality data found. Base year FY2017-18 in press releases; the portal mentions FY2024-25 (conflict, not verified) | Yes | Quarterly PDF press releases (latest found: Dec 2025 quarter, released Mar 2026) and an interactive map portal. No CSV or Excel download found | High for cities and series, low for download |

Sources: https://www.nhb.org.in/wp-content/uploads/2026/03/National-Press-Release-RESIDEX-Dec25-DV002.pdf ; https://residex.nhbonline.org.in/

## 3. Ready Reckoner, circle rates, guidance values

| State | What is published | Bulk file | Confidence |
|---|---|---|---|
| Maharashtra | e-ASR by zone or ward (urban) and village (rural), notified each 1 April; FY27 left unchanged | Lookup form only; no statewide PDF or Excel found | Medium |
| Karnataka | Guidance values by survey number or locality on Kaveri 2.0 | Lookup; per-office PDFs (Bengaluru 2023) mirrored on OpenCity | Medium |
| Tamil Nadu | TNREGINET guideline value by survey number | Web lookup; downloads not verified | Low |
| Telangana | Market value search by district, mandal, village | Lookup only; last revision found Feb 2022 | Medium |
| Delhi | Circle rates notified as a PDF by colony category A to H | Yes, small PDF table | High |
| Uttar Pradesh | IGRSUP rate list per district and office, as PDFs behind a captcha; some districts post PDFs openly | PDFs (do not automate the captcha) | Medium |
| Gujarat | Jantri on GARVI by district, taluka, village | Lookup; district PDFs not verified | Medium |
| Haryana | Collector rates by district, tehsil, village; district sites host PDFs | PDFs per district | Medium |

No data.gov.in circle-rate dataset with real files was found. None of the portals publish a reuse
licence that could be found. Scraping lookup forms is legally grey and some sit behind captchas; PDFs
that states publish themselves are the realistic sources to ingest.

## 4. Registered sale transactions

A user can look up a comparable sale only document by document (IGR Maharashtra free eSearch of
Index-II; Telangana EC view). No portal offers a search by locality, and none grants bulk use.

## 5. PIN codes, places, geocoding

| Source | What it gives | Free | Terms | Confidence |
|---|---|---|---|---|
| All India Pincode Directory (India Post on data.gov.in) | Office, PIN, district, state; 2019 file had latitude and longitude; updated monthly | Yes, CSV | GODL-India (reuse allowed with attribution) | Medium |
| PIN boundary GeoJSON (data.gov.in) | Polygon for each PIN | Yes | GODL | Medium |
| LGD (Local Government Directory) | State, district, sub-district, village codes; PIN to village and PIN to urban body mappings | Yes, downloads | Government directory | High |
| Nominatim public server | OSM geocoding | Free | Usage policy bans autocomplete on the public server; self-hosting is fine (ODbL, attribution) | High |
| Photon | OSM search-as-you-type, open source | Free, self-hostable | ODbL | High |
| Bhuvan (NRSC) | Village geocoding | Reportedly free with a token | Older limited licence; current terms not verified | Low |

## 6. Home loans

- Interest and provisional certificates list borrower, loan account, sanctioned or disbursed amount,
  start and end dates, rate, principal and interest for the year, and outstanding balance. There is no
  standard layout, so a parser needs one template per lender.
- Repo rate history is free from RBI (5.25% as of 28 Aug 2026). Each bank publishes its own external
  benchmark rate; there is no central dataset.
- Account Aggregator: Sahamati's lists (May 2026) show no loan data type live.

## 7. Rent

No official city-level rent index found. The CPI house-rent index is national and urban only.

## 8. Property tax lookups (helpers the user opens, never automated)

BBMP (by PID), GHMC (by PTIN), PMC and BMC (by account number) offer lookups; returned fields mostly not verified.

## 9. Outreach list (from this research)

| Organisation | Ask | Email | Verified | Where seen |
|---|---|---|---|---|
| RBI DSIM (DBIE) | Bulk HPI export, reuse terms, API | dsimnewdelhi@rbi.org.in (regional office; no DBIE mailbox found) | no | RBI New Delhi department list |
| NHB | RESIDEX city series as CSV, reuse terms, rental index | ho@nhb.org.in | yes | https://nhb.org.in/en/contact-us/ |
| NHB RESIDEX staff | same | prosenjit.sanyal@nhb.org.in (from a 2024 tender, may be stale) | no | NHB RFP, Dec 2024 |
| IGR Maharashtra | ASR rates in bulk (Excel), Index-II terms | feedback@igrmaharashtra.gov.in ; dig.it@igrmaharashtra.gov.in | partial | igrmaharashtra.gov.in contact page |
| data.gov.in (NDSAP) | API keys for PIN and LGD datasets | ndsap@gov.in | partial | data.gov.in circular, Sep 2025 |
| Propstack (owns Zapkey) | Startup or API tier for transactions | sales@propstack.com | yes | propstack.com |
| PropEquity | Startup data tier | info@propequity.in | yes | propequity.in/contact-us |
| Liases Foras | PIN-level index and desktop valuation access | phone only, +91 98333 44500 | phone only | liasesforas.com |
| Square Yards Data Intelligence | Registration-based transaction data | connect@squareyards.com | partial | Square Yards 2025 report |
