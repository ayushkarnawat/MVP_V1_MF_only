# PRD-00: Unifolio product overview and module map

**Status:** Current.
**Last verified against code:** 2026-12-18 (`36a7d8f1`, tag `qa-fixes-rc2`, Alembic head `0099`).
**Supersedes:** the "MF-only MVP" framing in the early `PRODUCT.md`, `AGENTS.md` and `CLAUDE.md`.

---

## 1. Purpose

Unifolio is a wealth-tracking and research platform for Indian households. A person imports a
Consolidated Account Statement (CAS) from CAMS or KFintech and sees every mutual fund their family owns in one
place, with accurate returns, tax, overlap and quality information. They can also track gold and real estate,
research any mutual fund in Explore, keep statements in a Vault, and export reports.

It began as a mutual-fund-only MVP (a free-core alternative to Mprofit). By December 2026 it is a multi-asset product:
mutual funds are the deepest module; gold and real estate are built behind per-account switches; Explore and the
Fund Scorer cover the whole fund universe, not only what a user holds.

This document is the map. Each module has its own PRD with the requirements; section 5 links them all.

## 2. Users and personas

One flow serves everyone. There is no HNI-versus-retail screen variant; tone and content carry the difference.

| Persona | Who | What they need |
|---|---|---|
| **Household owner (Head of Family)** | The adult who signs up and manages the family's investments | One consolidated view across members, tax and gains, reminders, exports |
| **Family member** | Spouse, parent, child, other relation whose holdings the Head tracks | Their own scoped view; their own PAN-matched statement |
| **Self-directed fund researcher** | Anyone comparing funds before buying | Explore: screener, compare, category pages, scores, calculators |
| **Asset tracker** | Owner of gold (physical, SGB, ETF, funds) or property | Valuation, returns, reminders, what share of wealth it is |
| **Staff admin** | Unifolio operators (roles Owner, Ops, Support, Reviewer) | Run jobs, review data quality and scorer results, manage flags, support users |

Back-end notes: a user account owns a household; a household has members (`household_members`); exactly one
member is the Head of Family (see section 6.2).

## 3. Product shape

- **Surface:** one responsive React single-page app (`frontend/`), a separate admin single-page app on its own host
  (`frontend/admin.html`, `frontend/src/admin/`), a print route used only by the PDF export
  (`frontend/src/print/`), and a mobile-width layer inside the same app (`frontend/src/mobile/`).
- **Back end:** one FastAPI application (`backend/app/main.py`) with about 410 route handlers, 114 tables across
  `backend/app/models/`, 98 Alembic migrations (head 0099), and 47 job scripts under
  `backend/scripts/jobs/` (about 50 crontab lines) (see `Docs/Background-Jobs-Reference.md`).
- **Data:** PostgreSQL 16 in staging and in functional tests; SQLite for quick local development.
- **Hosting today:** staging only, on one LeapSwitch/CloudPe VM (Docker Compose: Postgres, backend, worker container,
  Caddy). Hosts: `ls-redesign.unifolio.in` (app), `ls-staging-api.unifolio.in` (API), `admin.unifolio.in` (admin).
  No production environment exists yet. See `Docs/Operations-and-Deployment.md`.

## 4. Module map (everything built in code)

Legend: **Built** = live in code and reachable; **Flagged** = built, behind a switch that is off unless enabled for an
account or environment; **Partial** = some parts built, parts deferred; **Placeholder** = route exists, page is a
"coming soon" stub; **Deferred** = not built.

| # | Module | Status | Where (front end) | Where (back end) | PRD |
|---|---|---|---|---|---|
| 1 | CAS import (upload, parse, review, confirm; CAMS mail-back request) | Built | `features/import`, `shell/nav/ImportProvider` | `api/imports.py`, `api/cas_imports.py`, `services/import_/` | PRD-01 |
| 1a | MF Central CAS fetch | Flagged (flag `mfcentral`, off; fetch itself is a placeholder in the admin catalogue) | none distinct | `services/mfc_quota.py`, `api/admin/mf_central.py`, `models/mfc_hit.py` | PRD-01 |
| 2 | Sign-up, onboarding | Built | `features/auth` | `api/auth.py`, `services/auth/` | PRD-02 |
| 3 | Authentication: phone OTP, email OTP, Google; consent gating | Built | `features/auth`, `features/legal` | `api/auth.py`, `api/legal.py`, `services/legal/` | PRD-05 |
| 4 | Mutual fund holdings dashboard | Built | `features/dashboard`, `features/mutual-funds`, `features/portfolio` | `api/dashboard.py`, `api/portfolio.py`, `services/dashboard/` | PRD-03, PRD-06 |
| 5 | Mutual fund analytics (allocation, performance, X-ray, overlap, benchmarks, risk) | Built | `features/analytics`, `features/individual-fund` | `api/analytics.py`, `api/fund_page.py`, `api/fund_xray.py`, `services/analytics/`, `services/fund_page/` | PRD-04 |
| 6 | Fund Scorer V2 (monthly score, bands, ranks) | Built (V1 retired) | `features/fund-scores`, Explore score card | `services/analytics/scorer_v2/`, `services/explore/score_*.py`, `api/explore_score.py` | PRD-11 |
| 7 | Gold tracker (physical, SGB, ETF, mutual-fund gold; in-house rate engine) | Flagged (flag `gold`) | `features/gold` | `api/gold.py`, `api/metals.py`, `services/gold/`, `services/metals/` | PRD-07 |
| 8 | Real estate tracker (property, loans, rent, index estimate, stamp duty) | Flagged (flag `real_estate`) | `features/real-estate` | `api/real_estate.py`, `api/places.py`, `services/real_estate/` | PRD-08 |
| 8a | Shared asset spine (assets, owners, valuations, cash flows, liabilities, reminders, asset consent) | Built (serves 7 and 8) | `features/assets-shared` | `api/assets.py`, `services/assets/`, `models/assets.py` | PRD-07, PRD-08 |
| 9 | Explore: home, categories, AMC pages, fund page (9 tabs), screener, compare, watchlist, stock pages, methodology, calculators | Built (`/explore/search` is a placeholder; Explore fit needs its own consent) | `features/explore` | `api/explore*.py` (about 30 routers), `services/explore/` | PRD-09 |
| 10 | Debt funds (peer stats, ratings, maturity and credit breakdown, rate and credit shock scenarios) | Built, inside Explore, fund page and Planning; Portfolio "Debt" route is a placeholder | `features/explore`, `features/planning` | `services/analytics/debt_*.py`, `services/fund_page/debt_*.py` | PRD-10 |
| 11 | Vault (documents, statement requests, forwarding inbox, passwords) | Built; forwarding is flagged (`vault_forwarding`) and inbound polling is off until a queue is configured | `features/profile` documents, MF Vault tabs | `api/vault.py`, `services/vault/` | PRD-12 |
| 12 | Tax and gains (FIFO lots, grandfathering, rules, reminders) and what-if tax | Built | `features/mutual-funds` Tax & Gains, What-If | `api/tax_gains.py`, `api/tax_profiles.py`, `api/what_if.py`, `services/tax/` | PRD-13, PRD-21 |
| 13 | Journal (notes, types, links, attachments, portfolio events, "worth noting") | Built | `features/journal` | `api/journal.py`, `services/journal/`, `services/events/` | PRD-14 |
| 14 | Admin console (Today, Jobs, Results, Quality, Sources, Settings, Flags, Tax rules, Users, Privacy, Content, Email, Scorer review, MF Central, Audit, Admins) | Built | `frontend/src/admin/` | `api/admin/`, `services/admin/` | PRD-15 |
| 15 | PDF export and reports (full report; Tax, Journal, What-if reports) | Built | `features/export`, `src/print/` | `api/export.py`, `api/reports.py`, `services/export/`, `services/reports/` | PRD-16 |
| 16 | Reminders, notifications (in-app and email), folio health, contacts directory, freshness | Built | `features/notifications`, `features/folio-health`, `features/contacts` | `api/notifications.py`, `api/reminders.py`, `api/folio_health.py`, `api/contacts.py`, `api/freshness.py` | PRD-17 |
| 17 | Home and net worth (wealth totals, allocation, movers, news, benchmarks) | Built | `features/home` | `api/home.py`, `api/home_news.py`, `services/home/`, `services/networth/`, `services/news/` | PRD-18 |
| 18 | Navigation shell (route registry, sidebar, scope switch, Add Data overlay, theme) | Built | `frontend/src/shell/` | none | PRD-19 |
| 19 | Profile and household (family, personal, tax info, settings, data and privacy, import health, subscription page) | Built (Connected Accounts and Subscription are informational) | `features/profile`, `features/profile-v2` | `api/auth.py`, `api/dashboard.py`, `services/dashboard/household_members.py` | PRD-20 |
| 20 | Planning (historical scenarios, what-if, debt shocks) | Built | `features/planning`, `features/scenarios` | `api/scenarios.py`, `api/what_if.py`, `services/analytics/scenario_*.py` | PRD-21 |
| 21 | Site banner, legal documents, account deletion (30-day grace), search | Built | `features/site-banner`, `features/legal` | `api/site_banner.py`, `api/legal.py`, `api/search.py`, `services/auth/account_deletion.py` | PRD-20, PRD-15 |
| 22 | Direct stocks, US stocks, FDs and bonds, Others, Liabilities (stand-alone page), Help and Support | Placeholder (routes exist, "coming soon") | `shell/routes/*.route.tsx` | none (loan data exists only inside real estate) | Deferred |
| 23 | Demat or stock statement import | Deferred (planned 2026-08-26, not built) | none | none | none |
| 24 | Product usage analytics (Google Analytics 4) | Deferred | none | none | `DEFERRED_FEATURES.md` |
| 25 | Subscription billing | Deferred (page is informational) | `profile-subscription.route.tsx` | none | PRD-20 |

The full route table (which route is `live` and which is `placeholder`) is in
`frontend/src/shell/routes/*.route.tsx`; the front-end side of this table is documented in `Docs/Frontend-Architecture.md`.

## 5. Module summaries

**CAS import (PRD-01).** The user uploads a CAS PDF (password-protected statements are supported) or asks CAMS to mail
one. The back end parses it with `casparser`, enriches schemes with `mfapi.in` and the AMFI scheme master, attributes
the statement to a household member by PAN and name, shows a preview with any issues to resolve (add as family, name
mismatch, wrong PAN, same person), and on confirm writes folios and transactions. It records coverage per member,
opening balances for partial statements, and an import history. PAN is stored encrypted per member; the raw PDF is
kept 30 days. See `Docs/PRDs/PRD-01-CAS-Parser-v2.md`.

**Sign-up, onboarding, auth (PRD-02, PRD-05).** Passwordless: phone OTP, email OTP, or Google. Every account
converges on a verified phone number and an email. Sign-up records consent (Terms, Privacy, PAN disclaimer) as
append-only consent records. Onboarding captures name, relationship and one or more of six life goals. A request guard
rate-limits code sends and checks per address and per client. Admin sign-in is a separate system.

**Holdings dashboard and MF page (PRD-03, PRD-06).** Per member and family-combined holdings: value, invested, gain,
XIRR (the lead return) with absolute return on the flip side, day change, allocation by category and AMC, history
chart, transactions, and the fund overview, insights and overlap sub-pages.

**Analytics (PRD-04).** Category and market-cap allocation, look-through (what stocks and sectors your funds hold),
portfolio and fund X-ray (top-3 fund holdings and changes), performance against up to three benchmarks, risk
metrics, valuation by fund (P/E, P/B), distributor comparison, SIP views, and results stored in
`analytics_sections` so pages read quickly.

**Fund Scorer V2 (PRD-11).** A monthly score per fund from a locked methodology, with bands (words approved by the
owner), peer-group ranks (peer rule: 6 funds minimum, flagged for 6 to 9), a QA hold that withholds a changed score
until an admin reviews it, and a reminder email job. V1 and its tables are removed (migrations 0085, 0097).

**Gold (PRD-07) and Real estate (PRD-08).** Built over one shared asset spine. Gold: physical, Sovereign Gold Bonds,
gold ETFs and gold funds, a locker view, a rate engine built in-house from free sources, estimated cost when the
user lacks the bill, "same money in gold" comparison, SGB maturity reminders. Real estate: property details, ownership
shares, loans, rent, recurring items, index-based value estimate, stamp-duty and ready-reckoner references, PIN
directory lookup. Both are off by default and enabled per account or per environment through feature flags and need
the asset-tracking consent.

**Explore (PRD-09) and Debt (PRD-10).** Research the whole fund universe: categories, AMC directory, a screener, compare,
watchlist with change notifications, a nine-tab fund page (Overview, Portfolio, Performance, Risk, AUM and flows, Fund
manager, Expenses, News, Scheme details), stock pages ("which funds hold this stock"), calculators, a methodology
page, and "Portfolio fit" (needs a separate consent). Debt funds add rating, maturity and credit views and a
rate-and-credit shock scenario.

**Vault (PRD-12).** Encrypted per-file storage for statements and forms (kinds: SOA, gains, confirmation, form, KYC
acknowledgement, nomination acknowledgement, other, report), per-folio view, statement requests to registrars,
optional email forwarding to a per-user inbox, document passwords, storage limits, withdrawal of consent, and
crypto-shredding on delete.

**Tax (PRD-13) and what-if (PRD-21).** Capital gains per member and per household by financial year with FIFO lots,
grandfathered values, versioned tax rules edited and approved in Admin, tax profiles, estimates, reminders for lots
turning long-term, and a what-if redemption calculator (with exit load).

**Journal (PRD-14).** Rich-text notes with types, collections, links to funds and events, attachments, versions,
auto-generated portfolio events ("worth noting") and review-date reminders.

**Admin console (PRD-15).** Separate site, separate session system, four roles with explicit permissions, time-boxed
break-glass grants, an append-only hash-chained audit log, a job registry with drift detection against the crontab,
results rebuilds, data-quality checks, outside-source watch, settings and feature flags with propose-and-approve,
tax rule editor, user support tools, privacy requests, content and email management, scorer review.

**Export and reports (PRD-16).** A headless browser renders the app's print route to PDF behind a short-lived signed
pass. One full report (up to 24 sections) plus stand-alone Tax, Journal and What-if reports, produced as background
jobs with progress, then filed in the Vault as kind `report`.

**Reminders, notifications, folio health, contacts (PRD-17).** 23 notification kinds with per-kind in-app and email
preferences, immediate or digest delivery, signed unsubscribe links, SES feedback handling and suppression; folio
health checks (nominee, KYC, contact differences, missing from statement, units differ); a contacts directory of
registered intermediaries (SEBI register copy) with escalation entries; and a data-freshness read model.

**Home and net worth (PRD-18).** Greeting, household wealth totals (gross for allocation donuts, net of liabilities
for tracked wealth), allocation, movers, "worth a look" cards, benchmark comparison and a news feed (GDELT).

**Shell (PRD-19), Profile (PRD-20), Planning (PRD-21).** See the module PRDs.

## 6. Cross-cutting principles

### 6.1 Money is `Decimal`
Every money, units and NAV value is `Decimal` in Python and a decimal string in JSON. No `float` in the money path
(`backend/app/core/decimal_utils.py` quantises). The front end formats with `frontend/src/lib/decimal.ts`.

### 6.2 Household and member model
A user account owns one household. The household has members, each with a relationship and optional PAN (encrypted).
**Head of Family** is a role held by exactly one member; changing it is a guarded flow (undo window, cooling-off,
notice to the previous contact, re-consent; ADR-007). Every data endpoint is either family-combined
(`/household/aggregate/...`) or member-scoped (`/household-members/{member_id}/...`). Members can be merged and
renamed with history kept.

### 6.3 Freshness and honesty about data
Every number carries its date. Nightly jobs refresh NAV, benchmarks, expense ratios and portfolio disclosures; a
freshness read model and Admin "Today" show what is stale. Missing data shows a reason ("P/E missing for now",
"Needs more history"), not a zero. Stale gold rates and property values prompt reminders.

### 6.4 Consent
Consent is append-only (`consent_records`), versioned and hashed to the exact text shown. Document types: terms,
privacy, PAN disclaimer, Vault storing, Vault forwarding, Explore portfolio fit, asset tracking. Uploads, Vault and
asset modules are gated on the matching consent. A Head change forces re-agreement.

### 6.5 Security and privacy
Passwordless auth with a per-address request guard; PAN and statement files encrypted; Vault files per-file
encrypted with key versions and crypto-shredding; the raw CAS PDF expires in 30 days; account deletion has a
30-day grace period; admin site is origin-checked, optionally IP-allow-listed, with an audited, tamper-evident log.

### 6.6 Export
One print pipeline: signed read-only pass, headless Chromium, per-section error boundaries, two-pass contents page
numbers. All reports are generated asynchronously.

### 6.7 Admin and operability
Every scheduled job is recorded in a registry; a watcher alerts on missed runs; feature flags and settings change
through draft, approve, publish; the owner is told by email when a job fails.

### 6.8 Design principles
Numbers are the product; Apple-inspired restraint; one flow not segmented by user type; reveal-based motion with no
gamification; proven information structure with distinctive execution (details in `PRODUCT.md` and the design docs).

## 7. Not built or deferred (product level)

See `DEFERRED_FEATURES.md` for the full list. Headline items:
- Production deployment, and the AMC factsheet access gap (about 10 fund houses need a monthly hand import;
  detail in `DEFERRED_FEATURES.md` priority 1).
- Direct stocks, US stocks, FDs and bonds, stand-alone Liabilities, Others, Help and Support (placeholders).
- Demat or stock statement import; GA4 usage analytics; paid subscriptions; MF Central live fetch.
- Maharashtra stamp-duty full table (Delhi shows "not loaded; enter yours"), Tax report real fix (C3-5) and some
  Explore data gaps listed in the latest QA report.

## 8. Release history

Source: git tags on `release/qa-fixes-2` plus `decisions.md`, `log.md` and `session.md`. "Deployed" means the owner's
staging VM; no tag has gone to production.

| Date (2026) | Release / tag | What it carried | Alembic |
|---|---|---|---|
| 4 Aug to Sep | MVP foundation (no tags) | Schema, CAS import, auth, onboarding, holdings dashboard, analytics, Scorer V1, Postgres move, AWS staging, email OTP (Postmark then SES), PAN persistence (ADR-004 reopened 18 Sep) | to ~0021 |
| Oct | Analytics sub-projects 1 and 2 (no tags) | Fund manager, ranking, scenario simulator, investment withdrawal, look-through engine; LeapSwitch staging replaces AWS as the live path | to ~0046 |
| 29 Oct | Individual Fund release (no tags) | Fund overview, insights and overlap pages | 0046 |
| 31 Oct to 3 Nov | `cr-run-1-done`, `cr-run-2-done`, change-requests release | Head of Family with safeguards, 79-index benchmark registry, 60 percent valuation rule | 0052 |
| 3 to 4 Nov | `ui-s0-done` to `ui-s6-done` | UI round 2, six life goals, auth visual redesign | 0053 |
| 19 Nov | `m1-rc` | Milestone 1: sign-up and sign-in (Batch B), holdings hygiene (C), audit script (L) | 0054 |
| 20 Nov | `m2-rc`, `m2b-rc` | M2: number fixes (A), benchmark checklist and graph, day's-change pop-up (D) | 0054 |
| 23 Nov | `m3-rc` | M3: search, shell, Valuation by Fund (K, F, E) | 0054 |
| 24 Nov | `m4-rc` | M4: PDF export, floating CAMS checklist | 0054 |
| 25 to 26 Nov | `xr-rc`, `qa-rc`, `qa4-rc`, `qa5-rc` | XIRR-leads change, QA-round patches, Head of Family fixes | (see decisions 25 Nov) |
| 3 to 4 Dec | `mf-rc`, `mf-rc2` | MF new features (Vault, Journal, Tax, Contacts, Admin console, notifications), deployed 4 Dec with `admin.unifolio.in` | 0069 |
| 5 to 10 Dec | `debt-rc`, `debt-rc2`, `debt-rc3`, `explore-rc` | Debt Explorer; Explore build | 0083 at `explore-rc` |
| 9 Dec | `sv2-rc`, `sv2-retire-rc` | Scorer V2; V1 retirement | 0084, 0085 |
| 11 to 15 Dec | `gre-rc` to `gre-rc5`, `gre-notices-rc4`, `gold-spread-rc6`, `gold-dispersion-rc7` | Gold and Real Estate program | to ~0096 |
| 14 to 15 Dec | `mf-rc3` to `mf-rc6`, `explore-rc2` to `explore-rc5`, `explore-data-rc4`, `explore-history-rc4`, `explore-perf-rc4`, `sv2-rc2` to `sv2-rc5`, `sv2-retire-rc2` to `-rc4`, `admin-rc7` | Release-candidate re-cuts per lane | up to 0098 |
| 16 Dec | `vault-withdraw-rc7`, `tax-d3d4-rc7`, `tests-clean-rc7`, `staging-rc8` | Vault consent withdrawal, Tax D3/D4, test clean-up, integrated candidate | 0098 |
| 17 Dec | `qa-fixes-rc1`, `qa-fixes-rc2` (`36a7d8f1`) | QA fixes: scorer fixes, household wealth, Add Data overlay, Journal, What-If, Documents, Maharashtra stamp-duty rule source | **0099** |
| 18 Dec | Staging deploy of `qa-fixes-rc2` | Current staging build; QA round 3 report in `Docs/orchestration/2026-12-18-qa-round3-report.md` | 0099 |

Alembic numbers in the "~" rows are approximate and unverified for the exact tag; the exact head per tag is in
each tag's `backend/alembic/versions/`.

## 9. Open questions (owner)

1. When is the first production deployment, and on which host? (The AWS Terraform in `infra/` was the earlier path.)
2. Factsheet access for about 10 fund houses: hand import, AMC agreements, or vendor data licence? (`DEFERRED_FEATURES.md`.)
3. Which placeholder modules (direct stocks, US stocks, FDs and bonds, Liabilities, Help) are next, if any?
4. MF Central: is the live fetch to be built, or removed from the catalogue?
5. Explore portfolio-fit consent text: still a draft per the QA notes.
6. Chain gold estimated costs entered before the new rule (QA round 3, F3): leave or recompute?

## 10. Code map

| Area | Path |
|---|---|
| API routers | `backend/app/api/` (admin in `backend/app/api/admin/`) |
| Domain services | `backend/app/services/<module>/` |
| Tables | `backend/app/models/` |
| Migrations | `backend/alembic/versions/` |
| Jobs | `backend/scripts/jobs/`, schedule in `deploy/leapswitch/crontab.leapswitch` |
| Front-end features | `frontend/src/features/` |
| Shell and routes | `frontend/src/shell/` |
| Admin app | `frontend/src/admin/`, `frontend/admin.html` |
| Print route | `frontend/src/print/` |
| Deploy | `deploy/leapswitch/`, earlier Terraform in `infra/` |

## 11. Test coverage pointers

About 790 back-end test files under `backend/tests/` (including `functional_postgres/` and `golden/`) and about 1,100
front-end test files beside the code. The strategy is in `Docs/Testing-Strategy.md`.
