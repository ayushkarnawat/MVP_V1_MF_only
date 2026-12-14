# Spike 0b: RBI HPI and NHB RESIDEX loadability (1 Dec 2026)

Method: real fetches with curl/urllib and WebFetch. Scripts and raw files are in the session scratchpad (`residex_probe.py`, `residex_tidy.csv`, `dl/`), not the repo.

## Verdicts

| Source | Verdict | Pune history | Blocker |
|---|---|---|---|
| RBI HPI (18 cities, base 2022-23) | **LOADABLE BY HAND EACH QUARTER** (script not proven) | Unverified (see below) | City values are not in press releases. Only on DBIE, an Angular app whose API uses RSA/AES-encrypted payloads and an OAuth token. No public CSV/API found. |
| RBI older 10-city series (base 2010-11) | **NOT LOADABLE** for Pune | None: Pune is not one of the 10 cities | Series superseded |
| NHB RESIDEX (50 cities) | **LOADABLE BY SCRIPT** (via the portal's own JSON endpoint) | 20 quarters (Jun 2013 to Mar 2018, base 2013) + 31 quarters (Jun 2018 to Dec 2025, base 2017-18) + 5 quarters (Jun 2025 to Jun 2026, new base) = Jun 2013 to Jun 2026 | Undocumented endpoint; may change; terms give no reuse permission (below) |

## 1. RBI HPI

- The Q1 2026-27 release (24 Aug 2026, prid=63436) has headline text only: all-India index 117.5, +1.1% QoQ, +3.6% YoY. It has **no city-wise table** (HTML has only layout tables; one chart is an image). A footnote sends readers to DBIE (Statistics > Real Sector > Prices & Wages) for the city time series. The other releases I read (Q2 2025-26, Q4 2025-26, Q1 2020-21) are the same.
- Cities (18): Mumbai, Delhi, Chennai, Kolkata, Bangalore, Lucknow, Ahmedabad, Jaipur, Kanpur, Kochi, Hyderabad, Thiruvananthapuram, Pune, Ghaziabad, Thane, Gautam Buddha Nagar, Chandigarh, Nagpur. Pune is in the new series only.
- A Q2 2026-27 release: I found none in search (the latest seen is the 24 Aug 2026 one). Not verified directly on the RBI press-release list.
- DBIE (data.rbi.org.in): page loads without login, but it is a single-page app. Its bundle shows requests built through an RSA/AES `encryptPayload` step and an OAuth client-credentials token baked into the bundle. Captcha appears only on the feedback form. I did **not** reverse-engineer this or drive the UI, so whether an Excel download button exists without a captcha is **unverified**. Reproducing the encryption from a cron job is fragile and I would not rely on it.
- Handbook of Statistics / RBI Bulletin / data.gov.in: searches found no HPI city series there. Unverified beyond search.
- History depth of the 2022-23-base city series and the chain-link to the 2010-11 series: **could not verify** (data is behind DBIE). The old series has 10 cities (no Pune), so chain-linking matters only for the other nine; the release text does not state an overlap period.
- No RBI table was parsed, so no RBI rows for Pune, Mumbai, Delhi, Bengaluru, Hyderabad are shown.

## 2. NHB RESIDEX

- The press-release PDFs (Dec 2025 and Apr-Jun 2026, both downloaded) are **one page of narrative with no 50-city table**. The text layer (`pdftotext -layout`) is clean but contains only headline numbers plus YoY for seven cities (for example Pune +3.5% YoY in Q3 FY26). There is nothing to parse into a 50-city table, so parse quality is moot.
- The portal (https://residex.nhbonline.org.in/) is an ASP.NET site with dashboards per base year (`/DashboardBY2013`, `/DashboardBY2018`, `/DashboardBY2024`). The page's own JavaScript calls, with no login, captcha or token (a plain cookie session from the home page was enough):
  - `GET /ApplicationUtilities/GetAllCity` returns 50 cities as JSON (Pune=2, Mumbai=1, Delhi=113, Bengaluru=23, Hyderabad=18).
  - `POST /Dashboard<BY>/Get_NHBResiCersai_PriceTrend` with `reporttype=CITY, lookup=BOTH_INDEX, cityid, pincode=0, wardid=0, pricemtdid=2, locid=0, chkbefore1718` returns the quarterly index series as JSON (`HFC_INDEX` = assessment price, `UC_INDEX` = market price for under-construction, 0 when absent).
  - The page also has `GetFileDataToDownload` (an Excel download), not tested.
- Depth per base-year endpoint, same 5 cities each (Pune, Mumbai, Delhi, Bengaluru, Hyderabad):

| Endpoint | Quarters | Range | Notes |
|---|---|---|---|
| BY2013 | 20 | Jun 2013 to Mar 2018 | integer values only |
| BY2018 | 31 | Jun 2018 to Dec 2025 | integers to Mar 2022, then 2 decimals |
| BY2024 | 5 | Jun 2025 to Jun 2026 | newest base; latest quarter Jun 2026 |

- Chain-linking: BY2018 and BY2024 overlap on Jun, Sep, Dec 2025 (Pune: 138.75/138.53/139.84 vs 101.13/101.02/101.95), so link on the ratio at Dec 2025 (or average of the three). BY2013 ends Mar 2018 and BY2018 starts Jun 2018: no shared quarter, so a splice needs an assumption. For Pune, QoQ-growth chaining is the simpler choice. Both facts are from what I fetched.
- Marginal caution: the series are valuation-based ("assessment prices"), not transaction prices.

## 3. Proof

`residex_probe.py` (stdlib only) fetches the three endpoints for five cities and writes `residex_tidy.csv` with columns index_code, city, period_end, value, for example:

```
index_code,city,period_end,value
NHB_BY2013_ASSESS,Pune,Jun 2013,104.0
NHB_BY2013_MARKET,Pune,Jun 2013,105.0
NHB_BY2013_ASSESS,Pune,Sep 2013,107.0
```

Pune cells: ASSESS 20 + 31 + 5 = 56 city-quarter cells across the three index codes (51 distinct quarters, with 3 duplicated on overlap); MARKET cells exist for the older series only. The period is a month label ("Jun 2025"), so it needs converting to a quarter end date. RBI: none.

## 4. Licence

- RBI copyright policy: content may be reproduced if accurate, unmodified and with RBI acknowledged as the source ("subject to appropriate acknowledgement"); no caching or framing without permission; no endorsement implied. A derived index estimate is a modification, so get written confirmation.
- NHB RESIDEX disclaimer: provided "AS-IS", NHB accepts no liability, content is for information and education. I found no explicit reuse or scraping permission and the linked Terms page returned 404. Treat reuse rights as **unclear**; ask NHB.

## 5. Recommendation for the quarterly job

1. Use NHB RESIDEX as the automated source: a job once a quarter (about 60 days after quarter end; Jun 2026 is already out) calls the JSON endpoint for the 50 cities and upserts (index_code, city, quarter_end, value) rows. Keep raw JSON for audit. Alert on HTTP failure, schema change or a missing new quarter.
2. Store each base year as its own index_code and keep the chain-link ratio as data, not hard-coded.
3. RBI HPI: manual entry or a manual Excel download from DBIE each quarter, as a cross-check and for Pune's transaction-based view, until someone confirms a download route. Do not build the encrypted DBIE client.
4. Email NHB and RBI to confirm reuse for a commercial app before launch.
