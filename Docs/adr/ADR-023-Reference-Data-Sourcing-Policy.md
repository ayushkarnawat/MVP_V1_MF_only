# ADR-023: Reference data is built in-house from free, public sources; no access-control workarounds; hand-import for walled sources

**Status:** Accepted. A standing policy, applied to NAV, TER, AAUM, benchmarks, portfolio disclosures, fund managers, stock fundamentals, gold and property reference data, news and debt data.
**Date decided:** 6 Oct 2026 ("no paid vendor"), 10 Oct 2026 (hand import, no workarounds), 12 to 13 Oct 2026 (sub-project 2), 23 Nov 2026 (Gold and Real Estate), 10 Dec 2026.
**Deciders:** Owner, Claude.
**Last verified against code:** 2026-12-18 (`36a7d8f1`, Alembic 0099).

## Context
The product needs data that commercial vendors sell (NAV and holdings feeds, IBJA gold prices, property data). The owner's direction is a free-core product.

## Decision
1. **Free and legal first.** A free API is fine; a paid vendor is never a dependency; licences are optional upgrades behind a provider interface (ADR-008 item 4). Exceptions (AMFI terms of use say "personal and non-commercial use only"): proceed, caveat recorded, consistent with AMFI data already used for TER and AAUM (6 Oct 2026).
2. **No access-control workarounds.** A source that needs a key, login or token not handed to an anonymous visitor is treated like a bot wall (A04 Run 7 ruling, 10 Oct). Captchas and state lookup forms are never scraped (1 Dec). No headless browser in the **disclosure engine** (12 Oct): 13 of 16 candidate AMCs needed only a one-time trace to find a plain JSON/AJAX endpoint; one genuinely needing a browser (HSBC) joined the manual list.
3. **Hand import for walled sources.** Fund houses that block scripts (Axis, ICICI Prudential, ITI, Trust, WhiteOak, Bandhan, Invesco, JM Financial, HDFC, Kotak) are imported monthly by hand from the owner's browser (CLI today); an upload screen in Admin ("Intake") was planned. Houses with no current factsheet (Bajaj Finserv, AlphaGrep, IL&FS, Lakshya, Monarch) are off and show "not available yet". Counts have moved since (Batch L audit, Nov 2026): treat `Docs/orchestration/subproject1-execution/a04-factsheet-access-gaps.html` and `DEFERRED_FEATURES.md` as live.
4. **Portfolio disclosure engine:** five stages (Locate, Fetch, Parse, Normalize, Write) with a per-AMC registry (`STATIC_REGEX`, `JSON_API`, `DETERMINISTIC_TEMPLATE`, manual intake); retention of six months per scheme plus each scheme's newest written batch (BD13 raised it from three); failed raw files archived 12 months; day-10 and day-20 lateness alerts.
5. **Stock fundamentals are a second, independent daily pipeline** (not a stage of the disclosure engine): NSE for P/E and the symbol-ISIN master; P/B from Yahoo Finance `quoteSummary` with screener.in as a per-ISIN fallback; since 3 Nov book value per share from NSE Integrated Filing XBRL where available (`stock_master`, migration 0052).
6. **Source layer and watch** (migrations 0056, 0059; `backend/app/services/source_watch/`, `check-sources-daily`): each source's reachability and drift is checked and alerts are emailed.
7. **Gold and Real Estate data is in-house** (ADR-008): gold rate derived from public AMFI gold-ETF NAVs calibrated on RBI SGB prices; NHB RESIDEX property index (launch gate: NHB written permission, not recorded as received); India Post PIN directory (GODL); Ready Reckoner tables hand-keyed (Delhi), Maharashtra by link plus typed rate. IBJA is never named in product copy.
8. **News:** GDELT raw files in one job and a `news_items` table, per-user scoring at request time, credit on the About/legal page, kill switch `NEWS_ENABLED`; live from day one on staging by owner decision (BD8, BD10, BD15).
9. **Reference data is shared, not per-user** (for example `nav_history` has no user id). A privacy note: statement-printed prices of unlisted funds expose transaction dates (accepted 6 Oct 2026).

## Consequences
Recurring manual work (monthly hand imports); fragility to site changes (mitigated by alerts); legal exposure on terms of use is accepted and documented, not eliminated. Commercial launch needs counsel and, for NHB data, written permission.

## Amendment, 22 Dec 2026: limited server browser, off by default

The owner permits unchanged Chromium, launched like PDF export, to use the public page's own controls for HDFC's two factsheets, Mahindra Manulife's monthly holdings file, and Bandhan's debt workbook only. These registry entries remain MANUAL. `SERVER_BROWSER_ENABLED` defaults to false; `SERVER_BROWSER_BLOCKED_HOUSES` is a comma-separated list of houses that must not be visited. No user agent override, site key extraction, login, captcha solving or alternate request after a refusal is permitted.

An enabled visit must first read robots.txt and stop at a disallow, HTTP 401/403/406/429, a human check, a sign-in page, or changed Mahindra declaration wording. Only the exact declaration `I AM NOT A US PERSON/RESIDENT OF CANADA` is approved (confirmed true for the company on 22 Dec). Visits use a fresh browser, close it on every exit, run one house at a time, last at most two minutes and accept files of at most 60 MB whose names match the target month. Older listed files are never selected.

Visits are limited to one per house per India day, before 07:00, and stop after refusals on three distinct days for the target month. The visit is recorded in `degraded_parts` before it starts (no record, no visit); these rows are excluded from failure email and Admin Today.

**Correction, 23 Dec 2026.** Mahindra Manulife's robots.txt disallows `/downloads`; the 22 Dec check missed it because Python's reader takes the first matching line, not the longest (RFC 9309). No job visits that page; its file is loaded by hand until the fund house agrees in writing. HDFC's files are on a separate host that answers 403 for a robots.txt it does not have: any 4xx there means "no rules", as RFC 9309 says, while a 401, 403, 406 or 429 for the file itself still stops the visit.

## Evidence
`decisions.md` 6 Oct, 8 Oct, 10 Oct, 12 Oct, 13 Oct, 23 Oct, 3 Nov, 23 Nov, 1 Dec, 10 Dec 2026; `Docs/analytics/investigations/`; `Docs/gold-real-estate/PROGRAM-SCOPE.md`; `backend/app/services/analytics/portfolio_disclosure_*.py`, `backend/app/services/source_watch/`; `backend/scripts/jobs/`.
