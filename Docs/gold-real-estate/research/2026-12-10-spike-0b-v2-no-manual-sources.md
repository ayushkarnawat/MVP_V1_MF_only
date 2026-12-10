# Spike 0b v2: how much of the "by hand" list can a script do? (10 Dec 2026)

Method: `python -I`, urllib only, 1.2 to 3 s delays, about 350 polite fetches. Scripts and raw files are in the session scratchpad (`spike0b2/`). No login, captcha or certificate error was met or bypassed. Outputs: `data/2026-12-10-sgb-series-draft.csv`, `data/2026-12-10-nhb-residex-5-cities.csv`.

**Short answer for the intern:** most of it can be scripted. The RBI spreadsheet is a bot wall (skip it), the SGB master is a one-off (no new SGB since Feb 2024), and RBI's 18-city series stays behind DBIE.

## 1. SGB series master

- **RBI xlsx:** one GET returned HTTP 200 with a 49 KB bot-check HTML page, not a spreadsheet. Stopped. **Blocker, not bypassed.**
- **RBI HTML press releases work.** The index `BS_SwarnaBharat.aspx` lists 360 SGB releases. Announcement, calendar and "Issue Price" releases give subscription dates, issue date, nominal and online price, rate.
- **67 of 67 tranches** are in the CSV (RBI's own tranche numbers 1 to 67), with maturity (issue + 8 years) and earliest premature date (issue + 5 years) computed.
- **Cross-check:** 250 redemption releases state the "Issue date" for 54 tranches. **All 54 match**, none differ. Tranche 3 was read by hand, so 55 are confirmed. Unconfirmed: tranches 1 and 2 (matured) and 58 to 67 (not yet redeemable).

| Uncertain item | Detail |
|---|---|
| Tranches 1, 5 | RBI moved the issue dates (to 30 Nov 2015 and 30 Sep 2016). I used the later dates. |
| Tranche 35 | Its issue-price release is **missing from RBI's index** (found by search, prid 49122). The index is incomplete. |
| Tranche 25 | RBI says 1 Jan 2019, NSE's name says Dec 2026. Check the maturity. |
| Rate, tranches 50 to 55 | The calendar release has no rate. I took 2.50% from NSE. Other rates are RBI's. |
| Online price | Blank for tranches 1 to 5 (no discount then). |
| Maturity, premature dates | Computed, not read from RBI. |

## 2. SGB ISINs

- **Works:** NSE's public security master, `https://nsearchives.nseindia.com/content/cm/NSE_CM_security_<ddmmyyyy>.csv.gz` (plain GET, no login). The 9 Dec 2026 file has 67 rows in series `GB`. All **67 match my tranches 1:1**, on maturity year, month and series. All are distinct and pass the ISIN check digit. Tranche 25 needed a month tolerance.
- **Not scripted:** NSDL and CDSL ISIN searches are form-based. I found no SEBI list.
- **Terms (paraphrased, not legal advice):** NSE Data's terms require prior written consent to sell, redistribute or automatically harvest its data, and commercial market data is priced. I found **no explicit carve-out for the reference file**. Our own use of 67 public identifiers carries less risk than showing live prices, but ask NSE Data to confirm. Nothing was sent.

## 3. RBI House Price Index

**(a) Headline: yes.** A 40-line parser reads the "Highlights" paragraph. Q2 2026-27 **came out on 30 Nov 2026** (prid 64079).

| Quarter | Released | Level | QoQ % | YoY % |
|---|---|---|---|---|
| Q1 2025-26 | 9 Oct 2025 | not stated | 2.0 | 3.6 |
| Q2 2025-26 | 27 Nov 2025 | 112.7 | -0.6 | 2.2 |
| Q3 2025-26 | 25 Feb 2026 | 115.6 | 1.2 | 3.6 |
| Q4 2025-26 | 29 May 2026 | 115.9 | 0.2 | 4.2 |
| Q1 2026-27 | 24 Aug 2026 | 117.5 | 1.1 | 3.6 |
| Q2 2026-27 | 30 Nov 2026 | 120.50 | 1.9 | 5.5 |

**The index is revised every quarter.** Q2 2025-26 was published as 112.7 but the Q3 release calls it 114.2. Q2 2026-27's +1.9% implies a prior quarter near 118.3, against 117.5 published. A parser captures first-published values only. Wording changes each quarter, so a human should glance at each new release. To find new releases, poll RBI's RSS (`pressreleases_rss.xml`, newest 10 only) often.

**(b) City series without DBIE: nothing found.** Tried: all six releases (no city table, each points to DBIE); the "Q1 2022-23 to Q1 2025-26" release (text only, its PDF link returned HTML); the new RBI website page (no Excel links); searches for Handbook of Statistics, Bulletin and "Quarterly House Price Index" tables (none); data.gov.in (a JavaScript app, so nothing confirmed). DBIE was not attempted.

**(c) Do we need RBI city data?** No, if NHB RESIDEX is primary. RBI would add only a cross-check from registration (transaction) data.

## 4. NHB RESIDEX, re-tested today

Still works. `GET /ApplicationUtilities/GetAllCity` returns 50 cities; `POST /DashboardBY{2013|2018|2024}/Get_NHBResiCersai_PriceTrend` returns JSON. CSV: **980 rows**.

**New finding:** the portal's scripts send `chkbefore1718`. With `=1` the series are much longer (spike 0b sent it blank).

| Series (each of 5 cities) | Quarters | Range |
|---|---|---|
| BY2013 | 20 | Jun 2013 to Mar 2018 |
| BY2018, flag blank | 31 | Jun 2018 to Dec 2025 |
| **BY2018, flag=1** | **51** | Jun 2013 to Dec 2025 |
| BY2024, flag blank | 5 | Jun 2025 to Jun 2026 |
| **BY2024, flag=1** | **33** | Jun 2018 to Jun 2026 |

- **Latest: Jun 2026** (Pune 104.9, Mumbai 106.93, Delhi 97.55, Bengaluru 121.32, Hyderabad 105.11). No Sep 2026 yet.
- **BY2018 / BY2024 ratio, Jun / Sep / Dec 2025:** Pune 1.374 / 1.376 / 1.373; Mumbai 1.212 / 1.219 / 1.212; Delhi 1.046 / 1.047 / 1.045; Bengaluru 1.622 / 1.622 / 1.623; Hyderabad 1.952 / 1.954 / 1.957. With flag=1 they overlap for 31 quarters and the ratio varies by about 1%.
- **BY2013 / BY2018 gap:** with the flag blank, BY2013 ends Mar 2018 and BY2018 starts Jun 2018, with no shared quarter. With flag=1, BY2018 covers 2013 to 2018 itself, so the splice uses the portal's own back-cast (method unverified).
- **What the job sends:** a form-encoded POST with `reporttype=CITY, lookup=BOTH_INDEX, cityid, pincode=0, wardid=0, pricemtdid=2, locid=0, chkbefore1718=1`. **No cookie was needed today.** The test sent no cookie, the default Python user agent, and no `X-Requested-With` or `Referer`, and got 200. I would still send a browser-like user agent and the home-page cookie.
- **Would break it:** a renamed endpoint or field; a new base year (new URL); an added anti-forgery token or bot wall. One request timed out once and worked on retry. Alert when the quarter count stops growing.

## 5. Reuse terms

| Source | Phrase | Reading |
|---|---|---|
| RBI Disclaimer page | "subject to appropriate acknowledgement of the RBI as the source" | Reproduction is allowed if accurate and unmodified. A derived estimate is a modification, so confirm. |
| NHB Disclaimer page | "without the prior written permission of the publisher" | Restricts reproduction. No commercial-reuse grant found. |

NHB's "terms" link is still in the portal's own script (`/Home/TermsAndConditions`). It and three nearby paths return **404**, so the page is broken or removed, not moved. The Disclaimer page is the only terms text.

## 6. Summary

| Item | Script today? | Proof | Human still needed | Recommendation |
|---|---|---|---|---|
| RBI SGB xlsx | No (bot page) | 1 fetch, HTML | n/a | Drop the dependency |
| SGB master from RBI HTML | Yes | 67 of 67 rows; 55 dates confirmed, 0 mismatches | One-off review of the flagged cells, about 1 hour | Automate once, then freeze |
| SGB ISINs | Yes (NSE file) | 67 of 67 matched | NSE Data reply on reuse, once | Automate, pending the reply |
| RBI HPI all-India | Yes, with a glance | 6 quarters parsed | About 5 minutes a quarter (revisions, wording) | Automate with an alert |
| RBI HPI 18 cities | No path found | 6 releases, 1 back-series release, searches | DBIE download, about 20 minutes a quarter, if wanted | Keep as manual cross-check, or drop |
| NHB RESIDEX | Yes | 980 rows; 51 and 33 quarters | NHB reuse permission (not code) | Automate (primary) |
| NSDL / CDSL files | Not tried | n/a | n/a | Not needed |

Side finding: the 226 premature-redemption releases state RBI's official redemption price per unit, readable by script.
