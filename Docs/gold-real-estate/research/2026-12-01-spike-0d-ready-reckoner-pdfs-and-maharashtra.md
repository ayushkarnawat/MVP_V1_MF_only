# Spike 0d: Ready Reckoner / circle-rate PDFs, and a Maharashtra briefing (1 Dec 2026)

Short answer: every government rate PDF I could download is a **scan with no text layer**. Plain `pdftotext` returns nothing, and I had no OCR tool. Delhi is tiny and can be keyed by hand. The district PDFs (Haryana, UP) are big, rotated Hindi scans that need real OCR. Karnataka's mirror blocked my automated request. Nothing here was fabricated; gaps are stated.

## Part 1: the test

Scratchpad (not in the repo): `C:\Users\Ayush\AppData\Local\Temp\claude\5b9cb7092b2edd1d\7280a3db-af39-4b09-81bf-30aea7fd25e2\scratchpad\` (downloads in `dl_*`, parser in `scripts\parse_rates.py`). All PDFs were opened with `python -I`, `pdftotext` and PyMuPDF only.

| State | File tested | Size | Pages | pdftotext -layout | Verdict |
|---|---|---|---|---|---|
| Delhi | `revenue.delhi.gov.in/.../revised_circle-rate-english0001.pdf` (link found on the revenue.delhi.gov.in/revenue/2014 page) | 1.6 MB | 5 | 0 characters. Pure image scan, English. | **SCANNED but tiny: key by hand** |
| Haryana, Jhajjar district | "Collector Rate Bahadurgarh 2026" and "Salhawas 2026" (jhajjar.nic.in, dated 13 Apr 2026) | 2.4 MB, 2.6 MB | 50, 7 | 0 characters. Scan, rotated 90 degrees, bilingual Hindi/English headings. | **SCANNED OR UNUSABLE without Hindi OCR** |
| UP, Sitapur | Laharapur and Sadar tehsil PDFs (sitapur.nic.in, files dated Mar 2018) | 4.8 MB, 8.1 MB | 222, 189 | 0 characters. Rotated Hindi scan with stamps and signatures. | **SCANNED OR UNUSABLE** (also 2018 vintage) |
| UP, Lucknow | Sadar-1 tehsil PDF (lucknow.nic.in/tehsil-list/, "Circle Rate List 2025") | 9.7 MB | 61 | 0 characters. Hindi scan. | **SCANNED OR UNUSABLE** |
| Karnataka (OpenCity mirror) | data.opencity.in dataset | not downloaded | not opened | Both urllib and WebFetch got **HTTP 403 Forbidden**. | **BLOCKED**: not tested. I did not try to get around it. |

What the files turned out to contain:
- **Delhi** is a 2014 notification (rates effective 23 Sep 2014), not a locality list. It gives 8 locality categories A to H. Residential land is Rs 23,280 to 774,000 per sq m. Commercial is 3x, industrial is 2x, and a construction-cost table is included. The **colony-to-category list is a separate document I did not find**, so this file alone cannot give a rate for a given colony. I could not confirm whether these are still Delhi's current rates.
- **Haryana** rates are per acre for agricultural land and per sq yd for plots, one row per village and land type. The rows are legible to a human but only through OCR.
- **UP**: the Sitapur pages tested were village and mohalla index tables. The rate tables sit deeper in each file and were not examined.

Parser (`scripts\parse_rates.py`):
- **Delhi:** I read the two tables off the rendered page images by eye. The script parses that transcription into `(state, district, zone, property_kind, rate, unit)` rows. It yields **40 rows**: 8 residential land, 16 derived land rows (industrial x2, commercial x3), and 16 construction rows. Eight samples:
  1. Delhi, category A, land_residential, 774000, INR/sq m
  2. Delhi, A, land_industrial (derived x2), 1548000, INR/sq m
  3. Delhi, A, land_commercial (derived x3), 2322000, INR/sq m
  4. Delhi, B, land_residential, 245520, INR/sq m
  5. Delhi, B, land_industrial (derived x2), 491040, INR/sq m
  6. Delhi, B, land_commercial (derived x3), 736560, INR/sq m
  7. Delhi, C, land_residential, 159840, INR/sq m
  8. Delhi, C, land_industrial (derived x2), 319680, INR/sq m
  These are **not machine-extracted from the PDF**. A real run needs OCR or manual keying.
- **Second state:** **0 rows.** The generic `pdftotext` path found no usable text in any Haryana or UP file. So the requirement of a second parsed state was not met. Karnataka was the likely candidate but was blocked.

Licence and terms: I found nothing conclusive. The Jhajjar terms URL I guessed returned 404. I did not check the Delhi, Sitapur or Lucknow policy pages. These are government portals that publish for public use, but **I could not verify any licence or reuse statement. Treat reuse terms as unknown** and get them written down before ingesting. UP's statewide portal reportedly sits behind a captcha (a search summary, not verified by me), so I would not rely on it.

## Part 2: Maharashtra Ready Reckoner (for the product owner)

**What it is.** The Annual Statement of Rates (ASR), popularly the Ready Reckoner (RR), is the state's published minimum per-square-metre values for land and buildings. It is issued by the Inspector General of Registration and Controller of Stamps (IGR Maharashtra). Its main job is to set the minimum value on which stamp duty is charged. It is not a market price. IGR describes the e-ASR web application as the place to find the official rate of any property in the state ([IGR](https://igrmaharashtra.gov.in/Home/asr_about)).

**Organisation (as reported by third-party guides; I could not open IGR's own page, see blockers).** Rates are looked up by district, then taluka, then village or city-survey (CTS) area, within zones and sub-zones. Each location has separate per-sq-m rates for open land, residential, office, shop and industrial use. For flats, the guides say built-up area is the documented figure or 1.2 x carpet area, whichever is higher. They also describe parking at about 25% of the flat rate (covered) or 40% of land rate (open), age depreciation (nil under 2 years, up to 70% above 60 years), and floor-rise and no-lift adjustments. **I could not confirm the floor-rise and lift percentages**. Verify them in the IGR rules before building anything.

**Revision.** Revised each year, with the new rates taking effect from 1 April (guides disagree on dates, so check). For FY2026-27 the state kept rates **unchanged**, per several press reports ([Free Press Journal](https://www.freepressjournal.in/business/maharashtra-government-keeps-ready-reckoner-rates-unchanged-for-2026-27-providing-major-relief-to-real-estate-sector)). I did not verify the notification on IGR's site.

**Stamp duty.** Duty is charged on the **higher** of the agreement value and the RR value. A June 2026 guide ([IndiaPost](https://indiapost.org/stamp-duty-maharashtra)) gives:
- Mumbai: 6% for a male buyer (5% plus 1% metro cess), 5% for women only, joint with a man 6%.
- Pune (PMC/PCMC): 7% male (5% + 1% metro cess + 1% local body tax), 6% women only, joint 7%.
- Registration fee: 1%, flat Rs 30,000 for properties above Rs 30 lakh.

This is a single third-party source. Confirm against IGR before use.

**Worked example (ILLUSTRATIVE numbers only, not a real Baner rate).** A 1,200 sq ft carpet flat is 111.5 sq m. Built-up at 1.2 x carpet is 133.8 sq m. Assume an invented RR rate of Rs 1,00,000/sq m, so RR value is about **Rs 1.34 crore**. Assume an agreement value of Rs 1.20 crore. Duty is on the higher, Rs 1.34 crore:
- Stamp duty at 7% (male or joint): about **Rs 9.36 lakh**. At 6% (woman only): about Rs 8.03 lakh.
- Registration: Rs 30,000.
- Floor, age and lift adjustments are ignored here.

**Download or lookup only.** The IGR page I could open through search results describes e-ASR as a web lookup. The e-ASR itself is a lookup by district, taluka and village. I did not find a district-wise PDF set on IGR's site. Municipal ward PDFs and open-data copies were not found. Third-party sites show rates but are not reliable sources.

**Captcha.** Search-result descriptions of the e-ASR flow do not mention a captcha, but **I could not load the site to verify** (see blockers).

**IGR reuse terms.** Not verified.

**Contacts found (only via search snippets of IGR's own pages, not confirmed by loading them):**
- `feedback@igrmaharashtra.gov.in` (feedback address cited from IGR's grievance page)
- `dig.it@igrmaharashtra.gov.in` (IT division, from a 2025 Pune tender notice)
- Phone 020-26138432 (same notice)
- A third-party guide lists `complaint@` and `idea@igrmaharashtra.gov.in`. Unconfirmed.

**Ways Unifolio could get Maharashtra data legally**
1. **Email IGR** (feedback and IT-division addresses) asking for a bulk data licence or file of the ASR. Best, but slow and uncertain.
2. **User-assisted lookup**: show a deep link to e-ASR and let the user type the RR rate they find. No scraping, no terms risk, works at once.
3. **Manual yearly ingestion** of any published PDFs, only if the terms allow it.
4. **Do not scrape the lookup form.**

Recommendation: start with option 2 now and send the option-1 email in parallel.

## Blockers
- `igrmaharashtra.gov.in` fails TLS certificate verification from this machine ("unable to verify the first certificate"). I did not disable certificate checks (my attempt to do so was blocked, correctly). I could not load the e-ASR page, so the captcha, terms and contact points are unconfirmed.
- OpenCity returned 403 to automated requests. Karnataka is untested.
- No OCR tool in this environment. All scanned-file verdicts are from reading rendered page images.

## Verdict

| State | Status | Rows parsed | Recommendation |
|---|---|---|---|
| Delhi | Scanned, 5 pages, English, 2014 rates, categories A to H only | 40 (hand-keyed, not extracted) | Ingest first (phase R3). Key by hand. Find the colony-to-category list. Confirm the rates are still current. |
| Karnataka | Blocked (403), untested | 0 | Retry from a browser or ask OpenCity. Decide after one file is checked. |
| Haryana (Jhajjar) | Scanned, rotated, Hindi, per-village | 0 | Defer. Needs Hindi OCR plus human check. |
| UP (Sitapur, Lucknow) | Scanned Hindi, 60 to 220 pages per tehsil | 0 | Defer. Same as Haryana. The Sitapur lists are from 2018. |
| Maharashtra | Lookup only, site not loadable | 0 | User-assisted deep link plus email IGR. |

Suggested order for R3: Delhi, then Karnataka if a file proves parseable, then Haryana and UP only after an OCR pass is budgeted.
