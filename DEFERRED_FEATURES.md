# Deferred / Not-Yet-Built Features: Unifolio

**Status:** Current (restructured 2026-12-18). **Last verified against code:** 2026-12-18 (`36a7d8f1`, tag `qa-fixes-rc2`, Alembic 0099).

This file has three parts:

1. **Current deferred list, in priority order** (section A). This is the answer to "what is not built yet".
2. **Items that were deferred and have since been built** (section B), so nobody re-opens them.
3. **Archive** (section C): the original dated deferral notes as written between Sept and Dec 2026, kept because they hold the reasons and
   the options. Where an archive entry disagrees with sections A or B, **A and B win**. Entries are not edited in place.

Not covered here: bugs and tech debt on built features (tracked in `session.md` "Open items" and `decisions.md`).
When an item is built, move it from A to B; do not mark it done in place.

## A. Current deferred list, in priority order

### A1. Needs the owner or an outside party (blocks real users)

| # | Item | State (verified 2026-12-18) | Where the detail is |
|---|---|---|---|
| 1 | **Fund-manager factsheet access gaps (was "Priority 1").** 10 fund houses (689 live funds) need a monthly hand import; 5 houses (33 funds) publish no factsheet. HDFC and JM Financial were still blocked from the VM's address in Oct. | Open. 22 Dec: the November round was loaded by hand on 21 Dec and all ten houses are current; the way forward is `Docs/orchestration/2026-11-27-amc-data-pipelines-plan.html` (v15, all questions answered, implementation plans in `Docs/superpowers/plans/2026-12-22-amc-pipelines-*`: Collector in Chrome and in the Admin page; drag and drop and a server browser as fallbacks; November catch-up in 15A, January checks in 15B). The missed-month alert is built (`check_manual_factsheets.py`, job `manual-factsheets-check`, 15th of each month). The outcome of the 10 Nov and later monthly runs is not recorded in the repo: ask the owner. Long-term fix (ask fund houses, or license vendor data) undecided. An admin upload screen for the hand import is not built (item archived as "option B part 2"). | Section C "Priority 1"; `Docs/orchestration/subproject1-execution/a04-factsheet-access-gaps.html`; `Docs/orchestration/2026-11-19-by-hand-imports-runbook.md` |
| 2 | **SMS / phone-OTP provider.** `OTP_DELIVERY_MODE` stays `stub`; no real SMS can be sent, and the notice to a previous phone after a contact change is not built. Phone is the first sign-up step, so a real external sign-up by phone needs this. | Not built (`backend/app/services/auth/otp.py`, `config.py`) | Section C PRD-05 |
| 3 | **Final legal texts.** Terms, Privacy Policy and PAN disclaimer files are placeholders ("being finalised with our lawyers"); replacing them re-asks every user once. Consent retention job and a general "withdraw consent" control (outside Vault and Explore fit) await the lawyer. | Open (`backend/app/services/legal/documents/*.md`) | Section C "consent" |
| 4 | **Expert review of scenario hypotheticals and the scenario disclaimer.** The hypothetical scenario percentages (Hormuz, recession, AI bust, rupee, lost decade) and the SEBI-style disclaimer have not been reviewed by a markets or compliance expert. Behind the `scenario_hypotheticals` flag. | Release gate, no date | Section C PRD-04 |
| 5 | **Production environment** and its readiness list: IP allow-list, backup encryption, penetration test, go-live date, an SMS vendor. | Not started | `Docs/Operations-and-Deployment.md` |
| 6 | **Tax engine items waiting on the CA** and the CA/legal question lists. | Open | `Docs/orchestration/2026-12-14-ca-questions-consolidated.md`, `2026-12-14-legal-counsel-questions-consolidated.md`, `2026-12-16-questions-for-owner-and-ca.md` |

### A2. Data and pipeline work

| # | Item | State |
|---|---|---|
| 7 | **Expense-ratio (TER) pull blocked by AMFI 429** from the VM (628 of 632 pages, twice, 17-18 Dec). November and December ratios are not loaded, so the Scorer's cost part is incomplete for some funds and the rankings rebuild (D3) is waiting. Fix: fetch one page at a time with a pause and retry. | Open, next release |
| 8 | **Holdings-history backfill**: dry runs done for 52 fund houses, no committed run; 33 have rows to write, 14 "complete" with none, 5 no archive. See `Docs/orchestration/2026-12-16-holdings-backfill-dry-run-results.md`. | Open |
| 9 | **Fully read-only Analytics** (no live internet calls during a run) and **reliable peer NAV downloads** (limit concurrency, retry once). The held-fund half of the freshness problem was fixed on 16 Nov 2026 (`held_nav_refresh.py`). | Not built; later if needed (Section C 2026-10-07) |
| 10 | **Category alias bug:** `"Exchange Traded Funds (ETFs) - Gold ETF"` vs `"Other Scheme - Gold ETF"` and the Children's Fund spelling pair are still two pools each: not in `_CATEGORY_ALIASES` (`backend/app/services/analytics/scheme_universe.py`). The bigger "Other Scheme - Index Funds / Other ETFs" mixed-content catch-alls also remain unsolved. | Open, small fix ready |
| 11 | **Index-fund mega-category sub-bucketing** (1,150-scheme pool). | Reviewed and deferred; see `Docs/superpowers/specs/2026-08-20-index-fund-mega-category-split-deferred.md` |
| 12 | **Composite debt / liquid / hybrid benchmark indices** (CRISIL composites and similar; NSE has no total-return series for them). Such funds show "As printed in the fund house's factsheet" or "No benchmark". | Not built |
| 13 | **Pre-2006 scenarios have no fund data** (dot-com, 2003-07 bull run, 2004 election): need a decision (hide, show index only, or leave). | Open decision |
| 14 | **Opening-cost convention for a partly sold opening lot** (3 of 88 gate runs fail); a few rupees of drift on pre-July-2020 purchases without stamp duty. | Parked owner decisions |
| 15 | **AMFI market-cap list needs a code edit each half-year** (`amfi_market_cap_client.py`); REIT/InvIT counted as equity; Equity Savings hedged portion and debt-by-credit-rating in look-through; Nifty 500 strip for cap allocation. | Not built |
| 16 | **BSE filings as an official source for BSE-only stock ratios**; UTI and Groww since-inception returns; prettier labels for the 56 added indices. | Research / cosmetic |
| 17 | **Home sector view upgrade** from pro-rata to sector-index-informed (still pro-rata in `backend/app/services/home/movers.py`). | Deferred until users question it |
| 18 | **Estimated cost of chain gold entered before the qa-fixes release** differs from today's rule (stored 185,780.16 vs 173,240.53): leave or recompute once. | Owner decision (QA round 3, F3) |

### A3. Product features not built

| # | Item | State |
|---|---|---|
| 19 | **Usage analytics (Google Analytics 4)**, seven events, opt-in consent. No tracking code exists in `frontend/src`. | Not built; plan `Docs/orchestration/2026-10-23-home-tracking-ga4-plan.md` |
| 20 | **Profile > Connected Accounts** (`/profile/connected-accounts`): shows a "Coming soon" page only (`frontend/src/features/profile-v2/pages/ComingSoonPage.tsx`). | Deferred |
| 21 | **Profile > Financial Details beyond onboarding answers** (occupation, income range, net worth range, risk profile, experience): no columns exist. | Deferred |
| 22 | **Make-new-member-the-head inside Add Member.** Add Member itself is built (`frontend/src/components/members/AddMemberDialog.tsx`); the head-change option inside it is not. | Deferred |
| 23 | **Minors' folios** import under the guardian; no separate minor member type. "Ask for access" (option C) and a general member merge tool (only name-only merge exists). | Later |
| 24 | **MF Central / Account Aggregator live import.** A feature flag (`mfcentral`), a per-member request quota and budget (`mfc_quota.py`), an admin page and route selection exist, with MF Central mock fixtures in tests; whether a live MF Central client call is wired is unverified. AA is not built. | Partly built behind a flag; confirm before documenting as live |
| 25 | **Correlation X-Ray** (direct stock against the same stock inside held funds): not designed; the look-through engine it needs now exists, so the trigger in the archive has fired. | Not designed |
| 26 | **Gold and Real Estate gaps** (from the 11 Dec list, re-checked): snooze now has an endpoint (`backend/app/api/gold.py`) so that gap is closed; still not built: unit-split report control and its data source, rent-renewal reminder label, loan lender name and "I know the balance", Ready Reckoner difference amount and per-owner shares, SGB interest-card rows / ISIN / subscription window, rough-entry remainder text. Re-verify each in `PRD-07`/`PRD-08` before relying on this list. | Open |
| 27 | **Vault consent gaps:** "agree again" page state during a hold, head-change confirmation copy and "no reading before consent" on CAS import. What-If still blanks totals when a fund cannot be taxed. | Open (from `2026-12-15-everything-left.md`) |
| 28 | **Equity look-through is built; stock-level holdings of direct stocks, NSDL/CDSL demat parsing, bank-account cash flow, regulated advice and KYC** remain permanent or later non-goals. | Non-goals |
| 29 | **Signup drop-off tracking, GeoIP enrichment, abandoned `pending_identity_verifications` cleanup.** | Not built |
| 30 | **Mobile-specific code** (`frontend/src/mobile`) is the responsive web layer only. | n/a |
| 34 | **Sign-up step 5 still says "Coming soon" for Gold and Real estate** (`frontend/src/features/auth/redesign/finishCopy.ts`). QA round 4, M1. | Recorded 28 Dec 2026; owner: do not fix yet |
| 35 | **PDF "At a glance": "Top stocks" prints over "What's small", and the names in "Mix" are cut.** Fund house logos are not in the PDF either (never built). QA round 4, M2. | Recorded 28 Dec 2026; owner: do not fix yet |
| 36 | **Tax & Gains is slow with many funds; a doubled rupee sign on a loss; a quarterly SIP counts in full in "Monthly SIP total"; two small differences between pages.** QA round 4, F1 to F5. | Recorded; F3 needs an owner decision |

### A4. Process and platform

| # | Item | State |
|---|---|---|
| 31 | CI does not set `TEST_DATABASE_URL`, so Postgres-only tests skip in CI; there is no front-end CI job; five front-end "matches the backend" tests fail on a clean checkout. | Open (`Docs/Testing-Strategy.md`) |
| 32 | CSP header on Caddy (checked against real bundles first); admin smoke script not run on every deploy. | Open |
| 33 | Whole-release independent reviews were skipped for some releases (Individual Fund, OD2). | Recorded risk |

## B. Deferred earlier, now built (do not re-open)

| Item | Built in | Evidence |
|---|---|---|
| Scorer V2 (monthly, 7 metrics) and retirement of Scorer V1 (`fund_scores` dropped) | `sv2-rc` .. `sv2-rc5`, `sv2-retire-rc4` (0097) | `backend/app/services/analytics/scorer_v2/`; `tests/test_no_legacy_scorer.py` |
| Cap-wise composition, stock-level overlap, look-through, asset-allocation look-through, stock fundamentals (P/E, P/B) | Sub-project 2 (Oct 2026) | `lookthrough.py`, `cap_allocation.py`, `overlap.py`, `asset_allocation_lookthrough.py` |
| Scenario simulator and drawdown / stress tests | Sub-project 1 | `scenario_engine.py`, `api/scenarios.py` (hypotheticals flagged) |
| Capital gains (short/long term) report and Tax area, tax rules admin | `mf-rc` (Tax area), `tax-d3d4-rc7` | `api/tax_gains.py`, `services/tax/` |
| PDF export of Analytics and reports | `m4-rc` | `services/export/`, `api/export.py` (the "hidden export button" note in the archive is superseded) |
| Gold and Real Estate asset classes (PRD-07, PRD-08) | `gre-rc` .. `gre-rc5` (0085-0096) | `api/gold.py`, `api/real_estate.py`, `services/gold/`, `services/real_estate/` |
| Explore (fund discovery) and Debt Explorer | `explore-rc*`, `debt-rc*` | `api/explore_*.py` |
| Vault (documents), Journal, Reminders and notifications, Contacts, Folio health, Net worth, Planning (scenarios, what-if), Admin console | `mf-rc*` and later | `api/vault.py`, `journal.py`, `reminders.py`, `notifications.py`, `contacts.py`, `folio_health.py`, `networth.py`, `what_if.py`, `api/admin/` |
| Head of Family change with two-code confirmation and contact-change safeguard | change-requests release, `m1-rc`..`qa5-rc` | `services/auth/head_change.py` |
| Manual Add Member | UI rounds | `AddMemberDialog.tsx` |
| Real email OTP delivery (SES), Google sign-in, auth address guard | Sept 2026, `m1-rc` | `services/auth/` |
| Deploy hardening H1 to H4 (disk pre-check, skip unchanged rebuild, one image for backend and worker, build before going live), disk alert | Oct-Nov 2026 | `deploy/leapswitch/scripts/lib-deploy.sh`, `check-disk.sh`, `docker-compose.yml` |
| ADR-006 scheduled jobs (EventBridge to Fargate) | Replaced by VM cron | `crontab.leapswitch`; the AWS path is historical |
| Missed-month alert for hand-imported factsheets | Run 2 | `check_manual_factsheets.py` |
| Held-fund NAV refresh every run | 16 Nov 2026 | `dashboard/held_nav_refresh.py` |
| Wealth totals, Home and Investments shares adding to 100.0 | qa-fixes | QA round 3 report |
| PIN directory (India Post) | `qa-fixes-rc2` | `backend/data/pin_directory.csv.gz`, job `pin-directory-monthly` |
| AWS RDS migration plan ("launch gate") | Postgres has been the staging database since 9 Sept 2026 | `decisions.md` |

## C. Archive: original deferral notes (as written, newest code-truth copy)

Statuses inside this archive are as of the date of each entry. Read section A first.

---

## ⚠ PRIORITY 1 — Fund-manager factsheet access gaps (fix before the 10 Nov 2026 monthly job)

**Added 2026-10-10 at the user's request as the top open item.** Attribute 04 (fund-manager
allocation) reads each fund house's monthly factsheet PDF. The plan assumed the monthly job
(`fund-managers-monthly`, 06:00 IST on the 10th) could download almost all of them. It can't:
**10 fund houses (689 live funds) need a person to download the factsheet by hand every month,
and 5 (33 live funds) publish no usable factsheet at all.** The first automatic run after the
staging deploy is **10 November 2026, 06:00 IST**; everything below should be settled before then.

Full write-up (why each one fails, how the plan changed, six options with trade-offs):
`Docs/orchestration/subproject1-execution/a04-factsheet-access-gaps.html`
(published: https://claude.ai/artifact/STCA9eNZwWZ4ZYYGzmpkTL). Registry with the evidence per
fund house: `backend/app/services/analytics/fund_manager_resolvers.py` (`note` on each entry).
Monthly routine and commands: `Docs/orchestration/2026-10-10-staging-deploy-guide-subproject-1.md`,
Step 13 and Part 3.

### To do, in order

| # | What | Who | By |
|---|---|---|---|
| 1 | **Run the first staging import.** Deploy guide Steps 12d + 13. Record every `FUND_MANAGER_ALERT` line and the 10 hand-import `matched=` counts. | Manager (deploy) | Staging deploy day |
| 2 | **Fund houses blocked from AWS.** The 40 automatic ones were verified from a normal network only. Any that alert with `fetch_failed` from AWS on step 1 must be decided: move to the hand import (their readers already work on a downloaded file; set `ResolverKind.MANUAL` + a `note`) or accept "not available yet". | User decides, Claude/Codex changes the registry | Before 10 Nov |
| 3 | **Missed-month alert (option B, part 1).** Today nothing warns if a month's hand import is skipped; after 3 missed months those funds silently show "not available yet". Build a check that alerts ops-alerts when a MANUAL fund house's newest `scheme_fund_managers.reference_period` is older than ~40 days. | Claude/Codex | Before 10 Nov |
| 4 | **Easier hand import (option B, part 2).** Replace the laptop CLI + SSM tunnel with an admin upload screen, so the monthly routine is ~15 minutes and doesn't need AWS access. | Claude/Codex (decide scope first) | Nice before 10 Nov; required before production |
| 5 | **HDFC passive factsheet.** HDFC needs two files a month; only the active one has been tested (53/53). Get one real passive file and verify the reader on it. | User uploads, Claude verifies | Before 10 Nov |
| 6 | **Long-term fix decision (options C and D).** C: ask the largest blocked fund houses for official access (ICICI 158, Kotak 120, HDFC 112, Axis 89, Bandhan 89 — API key, IP allow-listing of the staging NAT address, or a monthly email). D: get a quote from an Indian MF data vendor for fund-manager data — the only option that also covers the 5 with no factsheet. | User / manager | Decision before 10 Nov |
| 7 | **Confirm the ops-alerts email subscriptions** (`PendingConfirmation` since 1 Oct), or no alert reaches anyone. Deploy guide Step 11. | Manager | Staging deploy day |
| 8 | **Each month, around the 10th–15th:** download the 11 newest factsheets and run the Step 13 commands; compare `matched=` with last month. | Ops (manager/user) | Monthly |

### What's affected

| Group | Fund houses | Why | Live funds |
|---|---|---|---|
| **Hand import monthly** (MANUAL) | ICICI Prudential (404 error pages to scripts), Kotak (no links; built in the browser), HDFC (403; 2 files), Axis (403), Bandhan (401 — needs an API key; using the one in their site code was ruled out as an access-control workaround), Invesco (CloudFront 403), WhiteOak (CloudFront 403), ITI (Cloudflare 403), JM Financial (AppTrana 406), Trust (bot protection) | Sites refuse scripted requests or hide links behind JavaScript | 689 |
| **Off — nothing to read** | Bajaj Finserv (latest file July 2026), AlphaGrep, IL&FS (IDF), Lakshya, Monarch (no factsheet published) | No current factsheet exists anywhere | 33 |

### How this deviated from the plan
- Manual fund houses: **2 → 10** (plan: HDFC and Kotak only). Monthly ops: 3 files → 11.
- 5 fund houses not onboarded, against "every AMC before staging".
- Onboarding took 9 Codex runs, not 7.
- New rules added to the A04 plan: no access-control workarounds (Run 7); encrypted-but-public lists allowed (Run 8, Mahindra); below 90% coverage allowed with a reason per miss (Run 7).

### Risks while it's open
- A skipped month is invisible until data ages out after 3 months (fixed by item 3).
- Some "automatic" fund houses may be blocked from AWS (found by item 1, handled by item 2).
- A site redesign breaks that fund house's download; the job alerts and the others keep working.

### Already fixed in the A04 close-out (10 Oct)
- PDF memory leak (unclosed PDFium handles): the monthly job peaked at 2.9 GB; now 0.94 GB.
- `fund-managers-monthly` gets 2 GB on Fargate (HSBC's factsheet alone holds ~600 MB); other jobs stay at 1 GB.
- The hand import was verified on all 10 fund houses' real files against Postgres.

## ⚠ PRIORITY 2 — Home usage / event tracking (Google Analytics 4), deferred 2026-10-23

**Deferred at the owner's request on 2026-10-23** while planning the redesigned Home screen
(Portfolio Snapshot). The Home release ships **without** any usage tracking. This is logged as a
priority so it is picked up right after Home, not left to drift.

**Why it matters:** the app records no usage events today, so there is no way to tell whether
Home works (do people use it, where do they go next, do they open news or the Mira popup).

**What is already decided (owner answers H20, N3, N4):** basic tracking; seven events (home viewed,
period selected, benchmark selected, mover opened, Worth a look clicked, news clicked, Mira popup
opened); an outside tool, specifically Google Analytics 4. Frontend only, no backend endpoint or
table; opt-in consent; no user id by default; fixed-label parameters, never amounts, fund names or
member names.

**Ready to build from:** `Docs/orchestration/2026-10-23-home-tracking-ga4-plan.md` (design, event
table, consent, Google console checklist, tests, risks, effort of about 3 to 4 developer-days plus
copy review, an estimate). Related: `2026-10-23-home-backend-decisions-proposal.md` (BD14).

**Still open when this is picked up (artifact questions P1 to P6 and P8):** how consent is asked and
recorded (a new `analytics` purpose in the existing consent system, which touches shared consent
code and needs a migration); user identification; separate staging and production properties;
Google settings (Signals, ad personalisation off, 14-month retention); page-view approach;
privacy-policy and consent wording review (counsel); who creates the Google properties.

**Risks to remember:** behaviour data from a financial app goes to Google outside India; opt-in and
ad blockers make counts understate use; Google's data cannot be joined to our database or deleted
per customer without an id. Fallback if counsel objects: the same `track.ts` can send to a
self-hosted or India-region tool.

**To do when picked up:** (1) answer P1 to P6 and P8; (2) owner creates the two Google properties
and sends the measurement IDs; (3) write the implementation plan; (4) build, QA on staging with
GA DebugView, then production after the privacy copy is approved.

## Added 2026-10-23 (Dashboard cold open re-downloads prices, known gap, not fixed)

Measured on staging 2026-10-23 (three real households): the Dashboard and anything that calls `compute_holdings` re-downloads every held fund's full price history live on every cold open, about 0.4 s per fund (4.5 s for 12 funds, 19 to 23 s for 42 to 46). Cause: `nav.py` trusts a stored price for "today" only if it is dated exactly today, but today's NAV is published in the evening (never on weekends and holidays), so the 06:00 `nav-daily` job's stored prices are ignored. Weekends and holidays are slower by the same logic (inferred, not measured). The Analytics code already avoids this with `allow_stale_today`.

**Decision (owner, P9, 2026-10-23):** Home avoids it (it uses the stored prices); the Dashboard is left as is for now. Fix candidates when picked up: make the freshness rule treat the latest trading day's stored price as fresh, or reuse `warm_nav_history`'s 3-day window (`_NAV_FRESHNESS_WINDOW_DAYS`); tests must cover weekends, holidays, late-published NAVs and a failed nightly job. Minor: `compute_holdings` looks each fund up by id inside its loop (tens of ms, not worth changing alone). Evidence and script: `backend/scripts/measure_home_staging.py`, `Docs/orchestration/2026-10-23-home-functionality-backend-spec.md` section 2.

## PRD-01 — CAS Parser v2

| Feature | Spec Source | Status | Deferred Reason | Priority |
|---|---|---|---|---|
| MFCentral OTP/API import | PRD-01 §Out of Scope / Future Considerations | Not built | Gated behind a live AMFI ARN partner relationship; timeline unconfirmed | Future — no committed date |
| Account Aggregator (AA) import | PRD-01 §Non-Goals / Out of Scope | Not built | Bundled with the MFCentral gating above — both routes need the same partner/regulatory path | Future — no committed date |
| Distributor/ARN performance analytics UI | PRD-01 §Out of Scope, §Future Considerations | Not built (data capture done) | Explicitly split into its own PRD; PRD-01 only captures the ARN field so this isn't blocked later | Future — separate PRD |
| NSDL/CDSL demat statement parsing (equity holdings) | PRD-01 §Out of Scope, §Future Considerations | Not built | Explicitly out of v1; CDSL Easi/Easiest flagged as a possible Phase 2 path in the competitive-analysis research note | Phase 2 |
| Multi-user auth (beyond single implicit portfolio) | PRD-01 §Out of Scope | Not built | Accepted as the prototype model for MVP, not a gap to close before launch | N/A for MVP |

## PRD-02 — Signup & Onboarding

| Feature | Spec Source | Status | Deferred Reason | Priority |
|---|---|---|---|---|
| Formal risk-profiling / regulated advice | PRD-02 §Non-Goals | Not built | Unifolio isn't SEBI RIA-registered — this is a permanent non-goal, not a timing deferral | N/A (permanent) |
| KYC/identity verification beyond CAS parsing needs | PRD-02 §Non-Goals, §Out of Scope | Not built | No regulatory requirement for a pure tracking product; PAN handling stays scoped to what CAS parsing itself needs | N/A (permanent) |
| Equity/broker account linking during onboarding | PRD-02 §Out of Scope | Not built | MF-only MVP — onboarding shouldn't ask about assets the product can't yet import | Future, tied to the equity look-through gap below |
| Onboarding-answer-driven dashboard personalization | PRD-02 §Out of Scope | Not built | PRD-02 captures the data only; using it to change dashboard content is a Main Dashboard PRD concern | Future |
| Lighter-weight HNI/family-office onboarding surface | PRD-02 §Future Considerations | Not built (single flow ships for all segments) | Deliberately deferred rather than rejected — revisit once real usage data exists rather than designing two flows speculatively | Post-launch |
| Advisor/CA-assisted onboarding (bulk client setup) | PRD-02 §Future Considerations | Not built | Deferred until the target-customer question (Product Context doc §7) is resolved | TBD |
| PIN/biometric return-login (FR-2a) + full Auth/Security policy (rate-limiting, lockout, device management) | PRD-02 Open Questions; Database Schema `otp_requests`/`sessions` notes | Foundational schema only — login functions at MVP without it | Explicitly deferred to a dedicated Auth/Security PRD; the schema hooks (`attempt_count`, `device_info`) exist so this can be layered on later without a migration | TBD |

## CAS Member Detection (2026-09-29)

| Feature | Spec Source | Status | Deferred Reason | Priority |
|---|---|---|---|---|
| Minors' folios (folios held on behalf of a minor, typically under a guardian's PAN) | `Docs/orchestration/cas-member-detection-map.html` M5 / decision I6; detection rule and test file in `Docs/investigations/2026-10-06-cas-import-deferred-items.md` §5 (CAS import fix plan #25) | Not built | Explicitly decided "Later"; detection treats every PAN group as an adult person, so a "(MINOR)" folio shows under the guardian. Re-confirmed as documented-only on 2026-10-06; the product question (separate member vs under guardian) is still open | Later |
| "Ask for access" to another account's member (option C — request access when a detected person already lives on a different Unifolio account) | Same spec, decision I7 | Not built | Option B shipped instead (their funds from this statement count in the family total; their own dashboard stays locked to their account) | Later |
| General member merge tool (merging arbitrary members). Only name-only detected members can be merged today | Same spec, M11 | Partly built (name-only merge only) | Scoped to the duplicate-person case that detection itself creates; a general tool needs its own design | Later |

## PRD-03 — Main Dashboard

| Feature | Spec Source | Status | Deferred Reason | Priority |
|---|---|---|---|---|
| Equity-holdings-via-MF look-through (which stocks a fund actually holds) | PRD-03 §Non-Goals, §Out of Scope, §Future Considerations | Not built | No constituent-holdings data source identified yet; needs its own research pass (AMFI/AMC factsheets or a third-party API) | Future, post-core-dashboard |
| Real bank-account cash flow integration | PRD-03 §Non-Goals, §Out of Scope | Not built | Cash flow shown is investment-only, derived from parsed CAS transactions — not a bank feed | N/A for MVP / Future |

## PRD-04 — MF Analytics Dashboard

Everything else PRD-03 deferred (sector/AMC allocation, category ranking, scorer,
benchmark comparison, weighted TER) — **PRD-04 backend and frontend are now both fully
built**, so those are not listed here. What PRD-04 itself still defers:

| Feature | Spec Source | Status | Deferred Reason | Priority |
|---|---|---|---|---|
| Cap-wise composition (true large/mid/small-cap breakdown within a fund) | PRD-04 §Out of Scope/Data-Gated, standing reminder | Not built | Requires each fund's underlying portfolio holdings — SEBI mandates monthly AMC disclosure but there's no single aggregated public feed (40+ AMCs, mostly PDF/Excel); a real data-engineering project, not a build-inside-this-PRD task | Fast-follow, Post-MVP |
| Stock-level fund overlap detection | PRD-04 §Out of Scope/Data-Gated, standing reminder | Not built | Same underlying data gap as cap-wise composition above; explicitly meant to be solved together with PRD-03's equity look-through as one combined effort, not twice | Fast-follow, Post-MVP |
| "Correlation X-Ray" (cross-reference a directly-held stock against the same stock's exposure inside a held fund — e.g. the Adani-Hindenburg stress scenario, where funds and direct stocks both held the group) | Raised 2026-10-08 during attribute 11's (drawdown/stress-test) Scenario Simulator expansion, `Docs/analytics/2026-10-07-sub-project-1-planning.md` | Not built — not even designed; referenced by name only, no spec exists | Same underlying data gap as the two rows above (needs a fund's underlying holdings, i.e. the look-through engine) | Revisit once Sub-project 2's look-through engine is built and queryable — explicit trigger, not "someday"; design it then as a cross-reference view on top of the Adani-Hindenburg scenario |
| **Release gate — attribute 11's hypothetical scenario % values (Strait of Hormuz, US recession/Fed pivot, AI/tech bust, rupee depreciation, "lost decade") must stay behind a feature flag until someone with real markets expertise reviews them** | `Docs/analytics/2026-10-07-sub-project-1-planning.md` attribute 11 section; tracked as a decision in `decisions.md` 2026-10-08 | Values authored (orchestrator-authored 2026-10-08, anchored to real historical precedent, arithmetically self-consistent as of the second verification pass) but **not reviewed by anyone with markets expertise** | These are judgment calls presented to users as numbers, not facts — shipping them live without a markets-literate sign-off risks a wrong number being read as house advice | Release gate — build and ship behind a flag now; flip the flag only after review. No committed date for the review itself |
| **Release gate — the SEBI-prescribed disclosure disclaimer for attribute 11's scenario simulator must be reviewed by a SEBI/compliance consultant before going live** | Noted only inside the attribute-11 frontend spec before 2026-10-08; now also tracked in `decisions.md` | Disclaimer drafted, not consultant-reviewed | Same release-gate logic as the row above — a compliance-sensitive disclaimer shouldn't go live on a draft that's never had expert eyes on it | Release gate — tracked blocker, no committed date |
| Deep multi-year rolling-return analysis (e.g. full rolling-return heatmaps) | PRD-04 §Out of Scope/Data-Gated | Not built | Beyond what the scorer and category comparison need; possible future enrichment once the core scorer shipped (it now has) | Future |
| Equity-specific analytics (stock-level metrics) | PRD-04 §Non-Goals | Not built | MF-only per overall MVP scope | N/A (permanent) |
| Scorer v2 — **updated 2026-12-03:** Pratik's v2.0 spec (7 metrics, 5 buckets, diversified-equity only, Direct/Regular scored separately, monthly) with his 3 Dec weight correction (Sortino 15%, P/E 10%; the PDF summed to 90%) | `Docs/Scorer-V2/2026-12-03-scorer-v2-decisions-and-resolutions.md` (everything settled) + `Docs/Scorer-V2/2026-12-01-scorer-v2-reconciliation-and-build-plan.html` (build plan, surfaces, retirement list) + the v2.0 PDF | Not built. Spec locked: all 10 owner decisions made plus the 3 Dec second pass (PDF section, extras, copy); all 16 of Pratik's questions closed (nothing waits on him; FYI not sent). Phase 0 staging counts done 3 Dec (decisions file section 13: Contra and Dividend Yield under 6 full-history funds, not scored; 128 schemes need a price gap repair before Explore's J2; execution gates listed with a rule for each outcome). Planning closed. Explore builds the scorer's foundations and score display, switched off until V2's first month. Data designs done: one dated 91-day T-bill series (shared with the debt plan), monthly stock/fund/index P/E with NSE archive backfill, Multi Cap 50:25:25 (series checked, P/E from parts) | Build order is MF new features program, then Explore, then Scorer V2. Owner chose to replace V1 everywhere as soon as V2's first month is computed and delete all older scorer code (V1, A09 remnants) in the same release | Build after the debt plan and Explore |
| Index-fund mega-category sub-bucketing (split AMFI's 1,150-scheme "Other Scheme - Index Funds" into smaller peer-groups for category-ranking/Scorer performance + comparison quality) | `Docs/superpowers/specs/2026-08-20-index-fund-mega-category-split-deferred.md` | Reviewed and deferred, not started | Investigated with a concrete bucket list (both a fine-grained per-benchmark option and a coarser AMFI-precedented asset-class option); reviewed with Ayush and finance-domain peers, who judged the only design that actually shrinks the category (bespoke per-benchmark regex buckets) as an unrecognized-by-AMFI taxonomy not worth the mis-bucketing/maintenance risk, while the AMFI-native alternative doesn't solve the size problem | Revisit only if index-fund category-ranking/Scorer load time becomes a demonstrated user-facing problem (currently mitigated by the existing BUG-001 15-min per-category cache) |

## PRD-05 — Auth Flow Redesign

| Feature | Spec Source | Status | Deferred Reason | Priority |
|---|---|---|---|---|
| Signup drop-off / marketing re-engagement tracking (a persistent record of people who verify their phone but never finish signup, for outreach) | PRD-05 §Out of Scope, §Explicit Deviations; `Docs/superpowers/specs/2026-09-28-auth-flow-redesign-database-schema-changes.md` §3 (design analysis, since removed from that doc — see its git history) | Not built | User decision (2026-09-28) to set the marketing angle aside for this pass, before any implementation started; the phone-first flow itself proceeds without it | TBD — revisit if/when there's an actual consumer (marketing tooling, a dashboard) for this data |
| Production SMS/OTP provider (real phone-OTP delivery — SNS/Twilio/MSG91/etc.) | PRD-05 §Technical Considerations; `backend/app/services/auth/otp.py`'s `otp_delivery_mode` setting (already mirrors the email stub→SES pattern, just never wired to a real backend) | Not built — stays in `"stub"` mode | User decision (2026-09-28): keep stub mode for this pass, matching current practice, rather than choosing/wiring a provider as part of the auth-flow redesign. Since phone is now the mandatory first step of the entire signup flow (not one of three optional entry methods), this means no external user can complete a real signup on staging with an actual phone until a provider is wired in — accepted as a known limitation, not a blocker for this redesign's own scope | Revisit once staging needs to support real outside signups, not just internal/dev testing |
| GeoIP enrichment of `ip_address` (country/region/city/ISP via MaxMind GeoLite2) | PRD-05 §Non-Goals; `Docs/superpowers/specs/2026-09-28-auth-flow-redesign-database-schema-changes.md` §1 | Not built — `ip_address` stored raw only | User decision (2026-09-28) to hold off on the lookup/enrichment step for this pass. Not a one-way door: the raw IP is retained, so parsing and backfill can be added later without losing data | Revisit once a real consumer wants a geographic breakdown, not just device/platform |
| Cleanup for abandoned `pending_identity_verifications` rows (phone verified, email never finished — token expires but the row is never purged) | PRD-05 §Explicit Deviations; schema doc §2 | Not built | `otp_requests`'s equivalent gap was closed 2026-09-28 via FR-9 (upsert-on-resend, delete-on-success, 30-day sweep — all application-logic, no infra). The `pending_identity_verifications` case wasn't: unlike `otp_requests`, there's no ordinary-traffic request path to piggyback a sweep on (a request against an already-expired token is the rejection case, not a cleanup opportunity), so an equivalent zero-infra fix isn't as natural. Also lower priority — one row per abandoned attempt (not per retry), holding a hashed token rather than repeated PII | Revisit if this becomes worth a small scheduled job (reusing ADR-006's EventBridge Scheduler → ECS Fargate pattern) or if abandoned-row volume turns out to matter in practice |

## Infrastructure & Deployment

| Feature | Spec Source | Status | Deferred Reason | Priority |
|---|---|---|---|---|
| ADR-006 recurring NAV-refresh job (EventBridge Scheduler → ECS Fargate `RunTask`) — the real fix behind dashboard load-time ("Fix C") | ADR-Technical-Stack-Decisions (ADR-006, Accepted); `session.md`'s "Fix C" section | Architecture decided, not implemented | Deployment-phase work per the Migration Plan's Readiness Checklist; Fix A/B/D (background prefetch, parallelized fetch, process-local cache) are explicit local-dev-first stand-ins layered on top, not replacements | High once deployment starts — current mitigations are load-bearing until then |
| AWS RDS PostgreSQL migration + full AWS deployment (ECS Express Mode, scoped S3, EventBridge Scheduler) | Migration-Plan-SQLite-to-Postgres.md §Readiness Checklist | Not started | Checklist requires this to happen before any real user data exists — a launch gate, not a soft target; local SQLite + Docker Postgres remains the dev/functional-test setup until then | Launch-blocking prerequisite, intentionally sequenced last |

## Appendix — related but not scope deferrals

**Superseded note:** this entry previously said the CAS import lifecycle redesign was
"built, not yet independently reviewed" and cited a "no-PAN-persistence, no-raw-CAS-storage"
invariant to review it against. Both are stale as of 2026-09-26: PAN and the raw CAS file
are now persisted (encrypted) per ADR-004's 2026-09-18 reopening (see `decisions.md`), and
the lifecycle redesign has been through many review rounds since (compliance audit
2026-09-02, PAN/CAS attribution rework 2026-09-18/19, upload-time PAN claims 2026-09-24 —
see `log.md`). No open review gap remains here.

**Known implementation gaps on already-shipped features** (see `CLAUDE.md`'s "Still
open" list): a held scheme with no obtainable NAV silently disappearing from
holdings/allocation instead of showing an "unavailable" state; `confirm_import`'s
plan-type override having no server-side 409 backstop; no DB uniqueness constraint on
the "self" `household_members` row (frontend-mitigated only); a dead
`row.return_percentage_1y` field reference in `HoldingsTable.tsx`; `@bklit/bar-chart`
never actually installed despite an early frontend brief calling for it (hand-rolled
SVG/Tailwind used instead — installing it properly is a deliberately deferred, separate
task since it would overwrite `src/lib/utils.ts`); `scheme_universe.py`'s
`get_category_universe` doing an exact-string match on `sebi_category`, meaning schemes
tagged under AMFI's legacy `"Index Funds - Equity/Debt/Hybrid Funds"` headers are
invisible to comparison against schemes tagged `"Other Scheme - Index Funds"` even when
they track the same index (surfaced while investigating the mega-category split above,
not confirmed high-impact, not investigated further); the `compute_holdings` cache's
accepted lack of single-flight coordination (harmless, documented, superseded once
ADR-006's job above ships); and the SIP Upcoming/This Month tab switcher's incomplete
ARIA `aria-controls` IDREF pairing (inactive tab points at a not-yet-rendered
`tabpanel` id) — a Low finding accepted per the model-orchestration skill's stopping
heuristic rather than restructuring to always-mounted dual panels.


## Added 2026-09-30 (staging QA fixes)

- ~~**Migration 0024 — drop `users.primary_goal`** (renumbered from "0021" on 2026-10-01 because 0021/0022 shipped the member contact fields and consent table, then from "0023" because 0023 shipped member profile completion, 2026-10-01). Ship one release after 0019 is live on every ECS task. First re-backfill `primary_goals` from `primary_goal` where `primary_goals IS NULL` (old tasks write only the old column during the rollout), then drop the column and `DROP TYPE IF EXISTS primarygoal` on Postgres, and remove the dual write in `auth.py update_me`. Downgrade keeps one goal per user. If this hasn't shipped before the CAS import fix plan’s migrations, it is renumbered after `0029` (the plan’s 0025 revises 0023).~~ **Done by migration 0053 on 2026-11-03 (UI round 2, the six life goals): saved goals were cleared instead of re-backfilled, because no old goal maps to a new one.**


## Added 2026-10-01 (consent, onboarding and profile changes)

- **Consent retention job (awaiting lawyer, Q6).** `consent_records` rows are kept forever, including after account hard-delete, and the append-only triggers block deletion. A purge job needs the retention period plus a trigger bypass design.
- **Withdraw-consent control (awaiting lawyer, Q11).** No UI to withdraw consent. The only `withdrawn` rows are the automatic ones written when account deletion is scheduled.
- **Replace placeholder legal texts (awaiting lawyer).** `backend/app/services/legal/documents/*.md` are placeholders (versions `*-placeholder-2026-10-01`). Replacing them with final T&C, Privacy and PAN disclaimer text bumps the version and re-asks every user once.


## Added 2026-10-06 (CAS import fix plan — documented, not built in this pass)

Full detail for every row: `Docs/investigations/2026-10-06-cas-import-deferred-items.md`.
Parent plan: `Docs/investigations/2026-10-05-cas-import-fix-plan-final.html` (#n = issue number there). Minors (#25) is the existing row under "CAS Member Detection" above.

| Feature | Spec Source | Status | Deferred Reason | Priority |
|---|---|---|---|---|
| Approximate purchase date for opening-balance lots ("Bought ~ Mar 2014"), plus `transactions.est_acquired_on` | Deferred-items doc §1 (part of #1) | Not built. #1's opening balance and hybrid cost are in this pass; the fund screen shows only "units from before [start date]" | User decision 2026-10-06: nice-to-have on top of the value fix | After the fix-plan pass |
| CAS parse off the event loop (`asyncio.to_thread`), plus a staging timing run uploading the synthetic files one by one | Deferred-items doc §2 (#19) | Not built. Parse blocks the single uvicorn worker ~11 s for a 20-year file | User decision 2026-10-06: only one person tests staging today | Before real multi-user traffic |
| Short-term / long-term capital gains report | Deferred-items doc §3 (#20) | Not built. casparser's `CapitalGainsReport` works only on full-history files (`IncompleteCASError` otherwise) | User decision 2026-10-05: new feature; depends on #1–#3 | After the fix-plan pass |
| Analytics data fixes: category-label split, debt-fund benchmark rule, TER matched by AMFI code (43% coverage today; **TER part superseded 2026-10-08:** TER is now linked by SEBI scheme code, see `decisions.md`) | Deferred-items doc §4 (#24) | Not built | User decision 2026-10-06; #8's AMFI master (in this pass) makes it small | After the fix-plan pass |

| ₹ total of per-fund TER savings ("Your Regular funds would cost ₹X less a year as Direct") | `decisions.md` 2026-10-06 "three Phase 6/7 calls" | Not built. The misleading "Save ~x% per year" line was dropped; per-fund savings show in Distributor Comparison | User decision 2026-10-06: later improvement | After staging |
| Price a CAS-only fund between statement prices (e.g. from merger/conversion legs) so those history months aren't partial | Baseline doc "Phase 7 gate — FINAL" | Not built. Months with no printed price are flagged partial, never gapped | Data limit, low impact (p20: 24 of 247 months) | Later |
| Merge a member's pre-existing CAS-only folio and AMFI folio of the same fund | 6 Oct re-review finding 3 | Not built. Can't occur in data written by this code; only for data from a build that was never deployed | Not needed while staging is wiped | Only if kept data needs it |
| Real KFintech statement in the gate | Phase 7 plan Task 1 Step 2 | Not done locally (both real files supplied are CAMS); KFintech covered by synthetic `kfin_*` files | Needs a real file | On staging |


## Added 2026-10-07 (Analytics speed fix — documented, not built in this pass)

Change map: https://claude.ai/artifact/VjuDFpFp9EELeT7fcDuA7s ("Inputs check" section). Plan for what *is* built: `Docs/superpowers/plans/2026-10-07-analytics-speed-and-stamp-duty.md`.

| Feature | Spec Source | Status | Deferred Reason | Priority |
|---|---|---|---|---|
| Fully read-only Analytics (“question 3”): no internet calls during a run | Change map “Inputs check”; full write-up below | Not built, except the NSE freshness fix (built in this pass) | User decision 2026-10-07/08: the remaining calls work and cost under a second (AMFI list) or are the same lookup the dashboard does (held funds’ NAV) | Later, if needed (~3 h) |
| Compute cheap Analytics sections first, and a one-person household once instead of twice (fix E) | Speed fix page, fix E | Not built | User decision 2026-10-07: computing every section together was a deliberate earlier change | Not planned |
| "Still calculating your analytics" message on the Analytics page | Speed fix page, other issue 2 | Not built | User decision 2026-10-07: not needed once runs take seconds | Not planned |
| Manual TER-link script: link a scheme to its SEBI scheme code (`schemes.ter_scheme_code`, `ter_link_source = "manual"`) when its name in AMFI’s TER feed differs by more than case, spaces or punctuation. May suggest candidates (same fund house and category) but never applies one automatically | `decisions.md` 2026-10-07/08; plan Task 2 | Not built. Such schemes get no TER and appear under "TER Exclusions" | Decided 8 Oct: wait to see how many schemes stay unlinked once every fund house has filed for the month (on 8 Oct most unlinked schemes were HDFC, Kotak and Nippon, which hadn’t filed yet) | Later (~2 h) |
| Store each category's 3- and 5-year returns once a day in a table | Speed fix page, fix plan "possible later" | Not built | Only needed if fix D isn't fast enough | Later, if needed |
| Stamp duty for transactions saved before migration 0032: (1) a merger or face-value conversion saved before 0032 has an amount without stamp duty, so re-uploading an overlapping statement no longer matches it and inserts the conversion again (units doubled); (2) re-uploading the identical statement is rejected as already imported, so its stamp duty is never filled in; (3) a member merge keeps the target's twin row and can drop the source twin's stamp duty | Run 2 review, 2026-10-08 (handoff Round log row 5) | Not built | User decision 2026-10-08: the database is wiped for staging testing, again after testing, and before production, so no row saved before 0032 ever exists under the new code. **If a database with pre-0032 data is ever kept, (1) is a real data bug: fix it first** (match conversions on date, units, type and balance, ignoring amount) | Only if pre-0032 data is kept |
| Reliable peer NAV downloads: limit concurrent mfapi.in downloads in `dashboard/nav.py` `warm_nav_history` (e.g. 20 at a time instead of all at once) and retry a dropped download once; optionally stop re-downloading peers whose last published NAV is more than 3 days old (`_NAV_FRESHNESS_WINDOW_DAYS`) on every run | Run 3 investigation, 2026-10-08 (handoff Round log row 6) | Not built | User decision 2026-10-08: skip for now, come back later. Measured on `p20_20yr.pdf` (largest synthetic, ~1,500 peers): the 06:00 NAV job fires ~1,500 downloads at once and mfapi drops about a third (545 of 1,513 failed: RemoteProtocolError/ReadError; avg 148 s per call), and failures aren't retried, so the next Analytics run downloads them again (593 downloads). ~50 peers whose NAV stops more than 3 days back are never counted as fresh and are re-downloaded every run. Analytics without the fix: 50 s (Windows), 155–197 s (WSL); staging estimated 1–4 min (not measured). Before this plan: 6–10 min locally, 30–60+ min on staging. Nothing breaks: well inside the 15-minute stuck-run ceiling. | Next (~1 h incl. tests; gets the Task 8 30 s gate passing) |
| Opening-cost plausibility check for re-coded (merged) funds: `opening_balance.price_opening_lot` rejects a statement's opening cost below the lowest NAV in mfapi's history before the statement start, and prices the lot at the NAV on the start date instead. A fund re-coded after a merger (e.g. L&T India Value → HSBC Value, mfapi history from Nov 2022, lowest NAV ₹64.16) has no older NAVs, so a real investor's genuine pre-merger cost (e.g. ~₹30–40) on a statement that starts mid-history would be rejected and Total Invested would be wrong for that fund | Run 3 gate, 2026-10-08 (found via synthetic `px_FY`; not seen on a real statement) | Not built | Found while finishing the analytics/stamp-duty plan; existing behaviour (Artifact #1 guard), not part of that change. Possible fix: only reject a cost below the history when the history reaches back to the purchase period, or compare against the predecessor scheme's NAVs | Later; check how many real users hold a re-coded fund |

### Question 3 in full: fully read-only Analytics (deferred 2026-10-07, revised 2026-10-08)

**What it is.** Analytics would read only data the morning jobs have already saved, and make no internet calls during a run. Today, after the speed fix, it still makes three:
1. **NSE benchmark index top-up** (`analytics/benchmark.py` → `nse_indices_client.ensure_index_history_fresh`): downloads index history whenever the saved history doesn't cover the range asked for.
2. **AMFI fund-list download** (`scheme_universe.get_category_universe`): downloads AMFI’s 1.5 MB NAVAll file once per run to list each category’s peer funds.
3. **Held funds’ NAV** (`dashboard/holdings.compute_holdings` → `nav.get_navs_on_or_before`): every section re-reads each held fund’s NAV history from mfapi.in, because today’s NAV is never saved yet in the morning.

**Why it came up, and where the idea came from.** While mapping every file the speed fix touches (7 Oct), two of these calls turned up in addition to the TER refresh and the peer downloads the speed page had found. The morning jobs already save the same data (`benchmark-daily` at 06:00, `scheme-master-daily` at 06:15), so reading the saved copy looked like a free extension of fix D. It also seemed needed for fix F’s first version, “Analytics makes no network calls at all”. The third call (held funds’ NAV) was found on 7 Oct while checking whether the jobs actually save everything Analytics reads. That check was done because the TER problem was exactly this kind of mismatch: Analytics asked for more than the job saved.

**What the check found** (code-level, 7 Oct). Done naively, it would have repeated the TER mistake:
- `benchmark-daily` saves only the **last 10 years**, but Analytics asks from the household’s **first transaction** (p20 starts 2006, “CAS 10 Yr” Jan 2016). Read-only Analytics would silently leave older purchases out of the benchmark XIRR: a wrong number, with no error.
- `nav-daily` skips any fund with a NAV in the last 3 days, so saved NAVs can be up to 3 days old. **Held-fund part FIXED 16 Nov 2026** (`dashboard/held_nav_refresh.py`: held funds are compared with AMFI's own per-scheme date and filled every run; retries at 10:30 and 14:00 IST; peers deliberately keep the 3-day rule). Found because Home and Portfolio became stored-only and held funds sat 1-3 days behind.
- A category nobody held by 06:00 (a new user, or a first fund in a new category) has no peer NAVs saved until the next morning.

Doing it properly takes four changes together (~3 h): `benchmark-daily` saves full history from each index’s earliest NSE date; `nav-daily` refreshes held funds every day; Analytics values holdings at the saved NAV (the dashboard stays live); a one-time download for a never-seen category. Fix F’s test would then become “no network at all”.

**What happens now that it’s deferred.** Analytics keeps the AMFI list download and the held-fund NAV lookup exactly as before; both work. Measured 8 Oct on p20_20yr: the AMFI download is 1.5 MB in 0.2 s plus 0.1 s to parse, once per run. Fix F tests “no TER refresh” plus a timing limit instead of “no network”. Analytics still needs mfapi.in and AMFI to be reachable during a run, as it always has.

**What would have happened if we had done it now.** On the AMFI list, under a second saved per run. On held-fund NAVs, a few seconds at most (the Allocation section, which does this lookup, took 0.0 s on 7 Oct). On NSE, the big saving, which the small fix below gets anyway. Done naively (without the four changes), it would have broken the benchmark XIRR for portfolios older than 10 years and left new categories unranked until the next morning.

**The small NSE freshness fix, built in this pass instead** (plan Task 5B, decided 2026-10-08). Measured 8 Oct: one Analytics run made **32 NSE downloads taking 127 s** (on 7 Oct the whole benchmark took about 7 s, so NSE’s speed varies a lot). The cause was the freshness check, not the job: Analytics asks for history up to *today*, and in the morning today’s close isn’t published, so the saved history never counts as complete and every call (4 indices × every view and fund comparison) downloads again. The fix: saved history counts as up to date if it reaches within 4 days of today (a weekend plus a holiday), and a start date already downloaded once in a process isn’t asked for again (an index can’t have history from before NSE started it). The first run that needs older history still downloads it once and saves it, so the 10-year limit of the morning job doesn’t matter. About 10 lines in `analytics/nse_indices_client.py` plus tests. Expected: those 127 s drop to near zero on most runs, and a slow NSE day no longer slows every Analytics run.


## Added 2026-10-10 (sub-project 1 close-out — open decisions, not built)

| Item | What | Options | Status |
|---|---|---|---|
| **Pre-2006 scenarios have no data** (A11) | Dot-com bust, 2003–07 India bull run and 2004 election result compute `real=0 proxied=0` for every fund: mfapi.in's NAV history starts in 2006. Users open them and see "not enough historical data" for every fund. | (a) hide scenarios whose window has no fund data; (b) show only the index (Nifty TRI goes back to 1990) with a "funds didn't report NAVs then" note; (c) leave as is. | Needs a user decision before production |
| **Invested drifts a few rupees on pre-July-2020 purchases** (import) | A purchase without stamp duty is costed units × NAV (units rounded to 3 dp), not the amount paid, so a high-NAV fund's Total Invested can differ from the CAS cost (R3 synthetic: HDFC Flexi Cap ₹3.88 over 74 instalments). | Cost every purchase at the amount paid, as stamped purchases already are (`lot_rules.cost_per_unit`); outside sub-project 1 (the 7 Oct cost rule). | Needs a user decision (fix vs accept) |
| **A minor's folio imports under the guardian** | A folio held by a minor (no PAN, "Guardian:" line) has no member of its own; it shows under the statement's main investor. | A minor member type linked to the guardian. | Future feature |

## Sub-project 2 follow-ups (logged 2026-10-14, from Runs 8–11)
- **AMFI market-cap lists need a code edit each half-year** (`amfi_market_cap_client.py` URL table). Until added the job alerts and the Jul 2026 list stays in use. The job also exits 0 when a period fails (no CloudWatch alarm).
- **REIT/InvIT counted as equity** (equity "Other" slice) in the look-through asset allocation — manager to confirm.
- **Overlap payload size** — 344 KB for a 15-fund household (pairs stored in the matrix and the above-20% list). Store each pair once if it matters.
- **Stock fundamentals (attribute 15):** `as_of_date` is bumped even when an old ratio is kept; no time budget if Yahoo blocks the server (up to ~2k sequential screener.in calls, one commit at the end, could overrun the 06:30 recompute); a stock moved to BE/BZ series is treated as delisted and its ratios nulled; job exits 0 when P/B fails for every stock; missing-holding reason can show the wrong ratio's footnote.
- **Equity Savings hedged portion** for the arbitrage toggle (Q26 option C) and **debt by credit rating** (Q27 option B) are not built.
- **Nifty 500 comparison strip** for cap allocation not built (Q21); count-based version possible later.

### Added after the final Sub-project 2 review (2026-10-14)
Fixed in the review pass: excluded-share denominator now total portfolio value in every section; non-equity share no longer nets derivative/other lines; cap and asset-allocation row lists capped at 50 with counts; disclosure job no longer re-downloads/re-writes last month's file daily (skip by URL and as-of date, stale alert on days 10 and 20 only, new `target_month_not_published` alert); CloudWatch filters and alarms added for the market-cap and stock-fundamentals jobs (Terraform text, not applied).
Still open (all Low):
- **Retention vs a very stale NAV.** `prune_old_batches` keeps the newest 3 months plus the latest WRITTEN batch; a scheme whose NAV is over 3 months old (suspended or segregated) may need a batch that was pruned and shows as "not published".
- **Batch query is wider than needed.** `lookthrough.py` loads every WRITTEN batch for each held fund house, not just the held schemes (thousands of ORM rows per scope inside the 1024 MB recompute task).
- **First day on a wiped database.** `scheme_master_daily` (06:15) runs after the disclosure job (05:45), so every fund house alerts `zero_schemes_matched` and the stock universe is index constituents only until the next day. Staging already has a scheme master.
- **Disclosure fetches send a browser-style User-Agent** (needed for WhiteOak's UA gate); pacing is polite.
- **Accessibility:** `aria-controls` points at panels that exist only when expanded (same known pattern as the SIP tab limitation); the overlap concentration chart does nothing if the stock section is empty or failed.
- **A disclosure failure is not memoised**, so each of the five sections re-runs `compute_holdings` before failing.
- **Arbitrage-as-cash banner** still counts the arbitrage fund's futures in the single `excluded_share` figure.

## Added 2026-10-22 (category-alias data bug — `scheme_universe.py`, found during Scorer V2 planning, not scorer-specific)

**Not applied, no file touched — found while researching Scorer V2 item #8, but this is a
general category-matching bug that already affects the live V1 scorer and any other
feature that groups schemes by SEBI category, so it's tracked here as the primary record
rather than only inside the Scorer V2 annex
(`Docs/Scorer-V2/Scorer-v2-Calculation-Annex-Open-Questions.md`, item 8).**

`scheme_universe.py`'s `canonical_category()` already has an alias table
(`_CATEGORY_ALIASES`) to merge different AMCs' free-text category headings that describe
the same SEBI category (it already does this for several Hybrid/Debt headings). Two more
cases of the same bug shape were found live in AMFI's `NAVAll.txt` on 2026-10-21, confirmed
with zero AMC overlap between the two headings in each pair (i.e. definitely the same
category under two spellings, not a real split):

| Heading A | Heading B | AMCs on A | AMCs on B |
|---|---|---|---|
| `"Exchange Traded Funds (ETFs) - Gold ETF"` | `"Other Scheme - Gold ETF"` | 360 ONE, Axis, Baroda BNP, Choice, DSP, Groww, Invesco, Mirae, UTI, Zerodha (10 funds) | Angel One, Bandhan, Edelweiss, HDFC, HSBC, ICICI, Kotak, LIC, Motilal Oswal, Nippon, ... (15 funds) |
| `"Children's Fund - Childrens' Fund"` (curly apostrophe) | `"Solution Oriented Scheme - Children's Fund"` | Axis only (1 fund) | 9 other AMCs (11 funds) |

Fix, ready to paste into `_CATEGORY_ALIASES` whenever picked up (small, low-risk, but a
production code change, so not applied without sign-off):
```python
"Exchange Traded Funds (ETFs) - Gold ETF": "Other Scheme - Gold ETF",
"Children's Fund - Childrens' Fund": "Solution Oriented Scheme - Children's Fund",
```
Effect once applied: Gold ETF's true live population is 25 funds, not two separate pools
of 10 and 15; Children's Fund's is 12, not two pools of 1 and 11.

**A separate, bigger version of the same bug shape was also spotted, not fixed, and needs
different treatment:** `"Other Scheme - Index Funds"` (280 scheme rows) and `"Other Scheme
- Other ETFs"` (206 scheme rows) look like the same kind of AMC-specific catch-all
heading, but — unlike the two pairs above — their actual contents mix equity, debt, and
hybrid index funds/ETFs together rather than cleanly duplicating one real category. A
simple string alias would wrongly merge genuinely different fund types. Fixing this needs
holdings- or benchmark-based reclassification (look at what each fund actually tracks),
not a dictionary entry. Flagging as unsolved; whoever picks this up should start from the
same live-AMFI-pull method used to find it (see item 8 of the Scorer V2 annex for the
method), not re-derive it from scratch.


## Added 2026-10-22 (Home screen planning — sector view accuracy, not built)

**"What moved today" sector view: upgrade from pro-rata to sector-index-informed (B1 option 2).**
Decided 2026-10-22: Home ships with the pro-rata split only — each fund's exact rupee day
change spread over its sectors by its latest disclosed holdings, labelled "estimated". It
always reconciles to the exact headline, but every sector moves in the same direction as
its fund, so a losing sector inside a gaining fund can't show.

Revisit only if users question the sector split. The upgrade would be:
- Fetch about 12 NSE sector index returns a day (NSE's index API first, as used for the
  benchmarks; Yahoo chart only as a fallback — in the 2026-10-22 test it answered for the
  sector indices but returned missing days for several).
- Weight them by each fund's sector exposure; show the gap to the fund's exact change as an
  "other / unexplained" row so the total still reconciles.
- Cost: one new small table (sector index closes), a one-time sector-to-index mapping
  (`stock_master.sector` names come from NSE "Industry"), a fallback to the pro-rata split
  on missing days. Jobs: zero new if the daily benchmark job gets a second loop, else one
  small job and one cron line. Keep sector indices out of the `BenchmarkIndex` enum, or
  they appear in Analytics.
- Before building: backtest on staging disclosure data (dev has none) to confirm it beats
  pro-rata; accuracy is capped anyway by holdings being disclosed 10-40 days late.
- Not recommended: stock-price-based (about 1,400 symbols a day, fragile, largest ToS risk).

Detail: the planning artifact's B1 reply (`https://claude.ai/artifact/Hg7j92jMRCJqdsJw6ENQc5`).


## Added 2026-10-23 (Profile redesign planning — Connected Accounts section, not built)

**Profile > Connected Accounts is deferred; Profile v2 ships without it.** Decided by the owner
2026-10-23, while answering the Profile planning workbook
(`Docs/orchestration/2026-10-23-profile-planning-decisions-v1.html`). The design is kept here so
it can be built later without re-deciding it:
- The page (route `/profile/connected-accounts`, reserved in the shell contract) with the seven
  rows drawn on page 31 of `Docs/Web app UI mockups MFs.pdf`: Mutual Funds, Stocks & ETFs, Bank
  Accounts, Fixed Deposits & Bonds, Gold, US Stocks, Real Estate. Only Mutual Funds is live; the
  other six greyed with a "Coming soon" tag and no counts (answer L3).
- Mutual Funds row wording (answer C3, option A): "Mutual funds (CAS statements): N statements
  imported, last on <date>", built from the import history the Profile already loads; the arrow
  opens Import History.
- The "Add Account" button was left undecided (C4, no choice): the only thing a user can add today
  is a CAS import.
- Needs a home meanwhile: Import History (and the staging-only Import Health link) were to sit
  under this page (decision L8). Where they go while it is not built is an open question in the
  workbook (F1).
- The mockup says "CAS / MF Central"; we parse uploaded CAS files and I found no MF Central link
  (to verify).


## Added 2026-10-23 (Profile redesign planning — rest of Financial Details, not built)

**Profile > Personal Information > Financial Details: only the onboarding answers are built; the other fields are deferred.** Decided by the owner 2026-10-23 (planning workbook
`Docs/orchestration/2026-10-23-profile-planning-decisions-v1.html`, decisions L31, L43; the owner asked for this entry in answer G9). Built now: investor type and goals, read from
the onboarding answers already stored (`investor_type`, `primary_goals`; since 2026-11-03 `primary_goals` holds one to six of the six life-goal codes `wealth_creation`, `retirement`, `childrens_education`, `buy_home`, `financial_freedom`, `tax_planning`, and the old four product goals are gone) and edited with the existing `PATCH /auth/me`. Deferred, shown as greyed "Coming soon" rows: occupation,
industry, annual income range, net worth range, risk profile, investment experience. Kept here so the work is not re-decided:
- Storage (answer F4 A): nullable columns on the existing `users` table, validated pick-lists as check constraints (the pattern `primary_goals` uses). No new table.
- Pick-lists (answer F5 A): annual income: below 5 lakh; 5 to 10 lakh; 10 to 25 lakh; 25 to 50 lakh; 50 lakh to 1 crore; above 1 crore. Net worth: below 50 lakh; 50 lakh to 1 crore;
  1 to 5 crore; 5 to 10 crore; above 10 crore. Occupation: salaried; self-employed; business owner; professional; retired; homemaker; student; other. Industry: free text, up to 60
  characters. Risk profile (self-declared, not an assessment): conservative; moderate; aggressive. Investment experience: under 1 year; 1 to 3; 3 to 5; 5 to 10; over 10 years.
  The mockup's life goals (wealth creation, early retirement, buying a house, plus user-added) are separate from the four onboarding goals.
- Consent (answer F6 A): a one-line notice on the form ("Optional. Not used anywhere yet. You can clear it at any time."), no new consent record. The lawyer confirms before launch.
- Privacy: these would be the first stored personal data with no consumer; revisit the original data-minimisation stance (`decisions.md`) before building.


## Added 2026-10-23 (Profile redesign planning — manual Add Member, not built)

**Adding a household member by hand is deferred; for now people enter the household only through statements.** Decided by the owner 2026-10-23 (answer G1; decision L62 in
`Docs/orchestration/2026-10-23-profile-planning-decisions-v1.html`). The redesigned Profile has no Add Member button and no add-person path. Today's Profile also has none; the
import screen's "Select member" control only lists existing members (`MainDashboardFlow.tsx`), and new people appear when a statement contains them (`PeopleFoundDialog`).
What was designed, so it can be built later without re-deciding:
- An "Add Member" button on the member list and a dashed "Add Member" tile in the Family Account strip (the PDF's design, page 31).
- A small `AddMemberDialog`: name, relationship, and an "other" label when the relationship is other. It would call the existing `POST /household-members`
  (`createHouseholdMember` in `features/auth/api.ts`, which onboarding already uses); 409 means a self member already exists, 422 means an invalid name.
- Alternative placement: an "add a new person" link inside the "Add statement for whom?" dialog, then continue to upload for that person.
- Open when picked up: a member added by hand has no statements, so Delete member and the profile-completion chip must behave sensibly for an empty member (the delete service
  already removes a non-self member with no statements, covered by `backend/tests/services/import_/test_deletion.py`).


## Added 2026-10-23 (Mutual Funds page redesign planning — three items decided not to build this round)

Decided by the owner 2026-10-23 while resolving `Docs/orchestration/2026-10-23-mutual-funds-page-decisions.html`
(the open-questions artifact for the `/portfolio/mutual-funds` redesign, design doc
`Docs/orchestration/2026-10-23-mutual-funds-page-design.md`). Kept here so these aren't re-decided:

- **Growth/IDCW plan sub-type (Q4).** The redesigned holdings table ships Direct/Regular only, matching
  today's `PlanType` enum. No field anywhere in the schema or CAS-import pipeline distinguishes Growth from
  IDCW (Dividend) plans; building it means parsing a CAS attribute Unifolio doesn't currently extract, and the
  scope is unknown until someone checks what CAMS/KFintech statements actually expose for it. Owner confirmed:
  ship without it, revisit as its own small investigation later.
- ~~Fund Ranking (`FundRankingSection`, `ranking` analytics section) removed from the Mutual Funds analytics
  pages entirely.~~ **Reversed 2026-10-23.** The original Q7 discussion mislabeled this "proprietary" and
  conflated it with `ScorerSection` (Unifolio's actual proprietary score). `FundRankingSection` is a
  transparent, non-proprietary composite (3Y/5Y return, category-relative, volatility, TER) — the owner
  confirmed it stays on the portfolio-level Other Analytics page as its own group, see
  `2026-10-23-mutual-funds-page-design.md` §6/§7.6. Not deferred.
- **PDF export (`PrintAnalyticsView`, `pdf_export.py`) hidden from the UI, not removed.** Owner's call (Q9): once
  the single long-scroll Analytics page is split into six pages, "Download PDF" stops being a clear, well-scoped
  feature (one combined PDF across pages that no longer share one scroll). Rather than redesign it this round,
  the owner chose to keep 100% of today's export code (frontend button component, backend route, `pdf_export.py`)
  in place and working, just remove the visible "Download PDF" entry point from the Mutual Funds pages' UI.
  **Do not delete this code as "unused" in a later cleanup pass** — it is deliberately dormant, not dead, pending
  a real decision on combined-vs-per-page export once the new pages are built and proven.



## Added 2026-10-29 (Individual Fund release — open items, not built)

Source: register `Docs/orchestration/ui-redesign-decisions-register.md` (C177 to C183, L22, L23) and `Docs/orchestration/2026-10-29-orchestrator-handoff-7.md`.

- **IF-E2, more fund-name links.** Not linked on purpose in IF-E: the Ledger names (BE1 `scheme_id` is merged, the link is not), the Other tab, the overlap heatmap and top pairs, benchmark rows, the Worth a look cost and concentration cards, the nested "See Overlap" link on Insights (an accessibility compromise, C181 default 14). Holdings table rows stay unlinked (C159); the greeting link needs the owner's decision (C149).
- **Individual Fund backend asks (optional, the UI hides each element until built):** L22 BA1 to BA6 (`held` flag on scatter points, `benchmark_label`, unrounded decimals and ISO dates in insight text, category series on the fund's own dates, two missing goldens and the misnamed `risk_life_window.json`, a more realistic risk synthetic series); L23 BA1 to BA5 (`amc_name`, `aum`, `expense_ratio` on the compare route, CAGR rows, missing overlap goldens, the 35% vs 18% overlap check on real data, fund page links from `held_in_funds` / `top_overlap_funds`).
- **Mutual Funds backend asks not built:** holdings export route, family-view coverage-gap route, optional analytics recompute after an opening-balance post.
- **Owner sign-offs open:** Holdings lifetime XIRR (B12), the CAL1 table (B11), V7 sector-coverage numbers (no threshold), L13 (a fund redeemed on the latest price date counts in that day's change), the greeting link (C149).
- **Release process gap:** the whole-release independent review of IF-C, IF-D, IF-E and BE1 was skipped by the owner (`decisions.md` OD2); revisit if staging QA finds correctness bugs.

## Added 2026-10-29 (deploy hardening)

Source: register C185 and `Docs/orchestration/2026-10-29-vm-disk-resize-runbook.md` (section 7). None of these is built; each needs the owner's go.

- **H1, free-disk pre-check:** in `deploy-redesign.sh` before `exec deploy.sh`, and in `deploy.sh` before the front-end build (10 GB for `--full`, about 1 GB front-end only).
- **H2, skip the unchanged backend rebuild** when `git diff --quiet <last-deployed> HEAD -- backend`.
- **H3, one image for backend and worker:** worker `image: leapswitch-backend:latest`, no `build:` in `docker-compose.yml`.
- **H4, build before going live:** build backend and worker before the front end goes live, so a failed `--full` changes nothing live (today the front end is already live, `:previous` equals `:latest` so `rollback.sh` is a no-op for the backend, and there is no front-end rollback).
- **Disk alert at about 80%** (cron plus the existing ops alert path) and a build-cache cap (`docker builder prune --keep-storage`).
- **Prerequisite, not deferred:** the VM disk resize itself (see the runbook) must happen before the next `--full`.

## Added 2026-10-29 (Change of Head of Family, "make this new member the head" at Add Member, not built)

**For now only people already in the family can be made Head of Family.** Decided by the owner 2026-10-29 (change-briefing item 1, answers D3 option B and D10 option B in `Docs/orchestration/unifolio-change-briefing.html`). The first release adds a separate head flag, a "Change Head of Family" button on Profile > Family Members, and a two-code confirmation (one email code to the current head, one to the new head). Because option B moves the account's sign-in to the new head, a head change is the most sensitive action in the app.
Deferred until manual Add Member is built (see "Profile redesign planning, manual Add Member" above):
- In the Add Member dialog, an option "Make this person the Head of Family". It must use the same two-code rule and the same checks as a change of head; a person added a moment ago has no verified email, so the new head's code is the only proof.
- The eligibility rules, edge cases and follow-up questions D28 to D31 (phone number, relationship labels, a new head who already has an account, undo window) are written up in the change briefing so they are not re-decided.
- Open when picked up: whether a person created in the same dialog can receive the code in the same session, and what happens to the half-created member if either code is never entered.

## Added 2026-11-03 (opening-cost convention for a partly sold opening lot: OPEN, kept as is for now)

**Decision parked by the owner, 3 Nov 2026: document it and keep the current behaviour; take the call later.** For a statement whose window starts after a fund's first purchase, when some of the opening units are sold inside the window, `price_opening_lot` (`backend/app/services/import_/opening_balance.py`) costs the opening lot from **average cost** first (Root Cause A, commit `b584ef07`, 20 Oct 2026). The synthetic CAS generator prints the **FIFO remaining-lot cost** instead. Result: 3 of the 88 synthetic gate runs fail (`p20_3yr` normal and blocked, `p20_7yr` blocked; the Nippon Index Fund invested amount is off by about 7.2 lakh and 4.5 lakh). The same three fail at the start commit of UI round 2 (`0b73a390`), so it is not from that round; both passed before `b584ef07`.
- **Not settled:** which convention real CAMS and KFintech statements print. The evidence for average cost is casparser's source and web explainers; both real Chandra folios behind the fix had untouched opening lots, where the two readings are equal. No real statement with a partly sold opening lot has been checked.
- **Real-world effect if average cost is wrong:** funds with a partly sold opening lot get a shifted held-cost basis, invested amount, unrealised and realised gain, and XIRR opening flow. Funds with untouched opening lots, full-history statements and no opening balance are unaffected.
- **To settle it:** compare, on a real long-history statement (one CAMS, one KFintech), the FIFO-remaining cost and the average cost computed from the full ledger with the printed "Total Cost Value" for funds with partial sales. Then either re-baseline the generator (average is right), restore FIFO-first for touched lots (FIFO is right), or choose by RTA.
- **Full write-up, evidence, options and reproduction:** `Docs/investigations/2026-11-03-p20-opening-cost-convention-gate-failure.md`. Until decided, the gate's expected result is 85 of 88.
## Added 2026-11-03 (change requests release: deferred or open)

| Item | Status | Why deferred |
|---|---|---|
| Debt, liquid and hybrid composite benchmark indices (CRISIL composites, Nifty Liquid, Low Duration, G-Sec total return) | Not built | NSE's endpoint has no total-return series for them (G-Sec indices return a price series only, which leaves out interest); CRISIL has pages but no download API found. Those funds show "As printed in the fund house's factsheet" or "No benchmark" |
| Printed-return check (`benchmark_series_check.py`, ledger L7) for the 56 newly registered indices | To run at the staging deploy on a sample | Existence and freshness of the series were verified, not their agreement with printed returns |
| Notice to the previous PHONE after a contact change; a code to the old address | Not built | SMS is still a stub; the owner chose the lighter safeguard (notice plus 7-day lock) |
| Server-side consent for an ordinary new Terms version | Not built | Only a head change is enforced on data routes; enforcing every version bump needs its own decision |
| Retry or re-issue of a failed head-change notice email or a lost undo link | Not built | Failures are only recorded in the snapshot |
| OTP rows are keyed by destination (two accounts sharing a member's contact can cancel each other's codes); eligibility and contact-taken checks scan every user | Accepted Low | Scale and rarity; fix with request-scoped purposes and indexed lookups later |
| `find_or_backfill_phone_identity` is not guarded against a swap race | Accepted Low | Only accounts from before the old identity backfill |
| BSE filings as an official source for BSE-only stock ratios (replace the Yahoo step) | Research | One-stock probe from the VM first |
| UTI and Groww: since-inception returns; UTI hybrid P/E and P/B basis (whole fund or equity part) | Not read / to check by hand | No field for since-inception; the page does not say |
| Prettier labels for the 56 new indices (they show the upper-case NSE name); chart pickers for planning and scenarios know only 8 legacy keys | Cosmetic | One label function; keys fall back to the raw key |
| Remaining hard-coded `#22C55E` (about 250 places); a local copy of the 35 fund-house logos; removal of the Stock Concentration backend curve, `equity_outer` and the old rank, percentile and composite shapes | Later cleanup release | Tracked backlog, after staging is accepted |
| After an undo the previous head sees "You are now the Head of Family" on the agreement screen | Accepted | Wording only; change if it reads wrong |

## Added 2026-11-03 (after the Run 7 independent reviews: accepted Lows)

| Item | Status | Why deferred |
|---|---|---|
| `_taken_by_another_account` scans every user and identity in Python on the public reverse route | Accepted Low | only after a valid token; an indexed lookup later |
| Size-weighted Category Average has no minimum number of funds with a size | Accepted | the card shows how many funds were left out |
| Revised filing choice (`select_filing` takes the lexically largest address) is unverified against a real revision | To check on the VM | no real revision seen yet |
| New indices are `active=True` before the printed-return check (L7) | Accepted by the handoff | the owner reviews the L7 report; switch a row off with one update if it fails |
| UTI and Groww return tie check tolerance (1 percent) | Accepted | a wrong column is unlikely given the header proof |
| A first-time deadlock between two accounts' locks in the Google auto-link loop | Very unlikely | needs mirror-image concurrent sign-ins |

## Added 2026-12-11 (Gold and Real Estate program: known gaps, not built)

- Reminder Keep and Snooze buttons on properties are no-ops (no endpoint).
- The gold redemption question and the unit-split report control have no endpoint; the unit-split confirmation has no data source.
- No rent-renewal reminder label on the front end.
- Loan lender name and the "I know the balance" option are absent.
- Ready Reckoner difference amount and per-owner value shares need new backend fields.
- Physical-gold estimated cost needs preview fields from the backend.
- SGB payloads lack the interest-card rows, scheme code and ISIN, subscription window and held-since fields.
- The PIN directory CSV is not seeded (the monthly job loads it).
- The add screen has no rough-entry remainder text.
