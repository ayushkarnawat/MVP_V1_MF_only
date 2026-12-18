---
artifact: app-flow
version: "2.0"
created: 2026-07-22
updated: 2026-12-18
status: current
last_verified_against_code: "2026-12-18 (36a7d8f1, tag qa-fixes-rc2, Alembic head 0099)"
product: Unifolio
scope: Web application, all modules
---

# App Flow: Unifolio

> **Status: Current (v2.0, 18 Dec 2026).** Part A (below) is the navigation map of the web app as built. Part B (from "Purpose" onward) is the original v1.2 MF-MVP flow document (screens S1 to S22, July to Aug 2026). Part B is kept for the reasoning and the onboarding and import sub-flows; **where it names screens or navigation that differ from Part A, Part A wins.** Engineering view of the same code: `Docs/Frontend-Architecture.md`.

## Part A: Navigation map as built

### A.1 What loads first (`frontend/src/main.tsx`)

The path is read before React Router exists, in this order:

| Path | Screen | Login needed |
|---|---|---|
| `/print/report` | PDF report template (`PrintReport`) | No (signed export pass token) |
| `/print/document` | Single-document PDF (for example the tax report) | No (signed token) |
| `/print/analytics...` | Older Analytics PDF | No (token in query string) |
| `/legal/terms`, `/legal/privacy` | Public legal pages | No |
| `/undo-head-change`, `/reverse-contact-change` | Links in security e-mails (ADR-007) | No |
| anything else | The app (`App.tsx`) | See A.2 |

The admin console is a separate single-page app (`admin.html`, host `admin.unifolio.in`) with its own router and its own e-mail-code sign-in (ADR-021).

### A.2 The auth and onboarding gate (`frontend/src/App.tsx`)

| State | What the user sees |
|---|---|
| Loading | Spinner |
| Account pending deletion | Pending-deletion screen (reactivate, or wait) |
| Mobile viewport (under 768 px, or a `/mobile` path) | Mobile landing, then sign-up or sign-in, then onboarding, then the mobile app (`MobileRoot`) |
| Desktop, not signed in | Sign-up and sign-in flow (PRD-05) |
| Desktop, signed in, onboarding not complete | Onboarding flow (PRD-02): questionnaire, family members, first CAS upload |
| Desktop, onboarded | Re-consent gate if consent text changed (ADR-013), then the shell |
| Development build only | `/dev/auth-screens` catalogue of the auth screens |

### A.3 The shell

After the gate, the customer app is one shell (`frontend/src/shell/`): a left navigation, a scope switcher (family or one member), an Add Data menu and the page area. Pages are registered one file per route in `frontend/src/shell/routes/` and loaded lazily. Navigation groups by the registry's `section` field: **main** (Home, Portfolio, Explore, Planning, Liabilities), **portfolio** (Equity, Mutual Fund, Debt, Direct Stocks, US Stock, FDs & bonds, Gold, Real Estate, Others) and **footer** (Contacts, Profile, Help & Support). Routes with no section (for example Explore sub-pages and Notifications) are reachable from inside pages. Scope is `family-or-member` (43 routes: the scope switcher applies) or `none` (24 routes).

### A.4 Registered routes (67)

Generated from `frontend/src/shell/routes/*.route.tsx`. **Status** is the registry's own flag: `live` is built; `placeholder` renders a placeholder page.

| Path | Label | Section | Layout | Scope | Status | Page module | Route file |
|---|---|---|---|---|---|---|---|
| `/contacts` | Contacts | footer | app | family-or-member | live | `src/features/contacts/ContactsPage` | `contacts.route.tsx` |
| `/explore/amcs/:amcKey` | Explore |  | app | family-or-member | live | `src/features/explore/AmcPage` | `explore-amc.route.tsx` |
| `/explore/categories/:categoryKey` | Explore |  | app | family-or-member | live | `src/features/explore/CategoryPage` | `explore-category.route.tsx` |
| `/explore/compare` | Explore |  | app | family-or-member | live | `src/features/explore/FundComparePage` | `explore-compare.route.tsx` |
| `/explore/funds/:schemeId` | Explore |  | app | family-or-member | live | `src/features/explore/ExploreFundPage` | `explore-fund.route.tsx` |
| `/explore/methodology` | Explore |  | app | family-or-member | live | `src/features/explore/components/MethodologyPage` | `explore-methodology.route.tsx` |
| `/explore/screener` | Explore |  | app | family-or-member | live | `src/features/explore/ScreenerPage` | `explore-screener.route.tsx` |
| `/explore/search` | Explore |  | app | family-or-member | placeholder | `../layout/PlaceholderPage` | `explore-search.route.tsx` |
| `/explore/stocks/:isin` | Explore |  | app | family-or-member | live | `src/features/explore/StockFundsPage` | `explore-stock.route.tsx` |
| `/explore/watchlist` | Explore |  | app | family-or-member | live | `src/features/explore/WatchlistPage` | `explore-watchlist.route.tsx` |
| `/explore` | Explore | main | app | family-or-member | live | `src/features/explore/ExplorePage` | `explore.route.tsx` |
| `/help` | Help & Support | footer | app | none | placeholder | `../layout/PlaceholderPage` | `help.route.tsx` |
| `/home` | Home | main | app | family-or-member | live | `src/features/home/HomePage` | `home.route.tsx` |
| `/import` | Add data |  | focus | none | live | `../wrappers/ImportWrapper` | `import.route.tsx` |
| `/liabilities` | Liabilities | main | app | none | placeholder | `../layout/PlaceholderPage` | `liabilities.route.tsx` |
| `*` | Page not found |  | app | none | live | `../layout/NotFoundPage` | `not-found.route.tsx` |
| `` | Notifications |  | app | none | live | `src/features/notifications/NotificationsPage` | `notifications.route.tsx` |
| `/planning` | Planning | main | app | none | live | `src/features/planning/PlanningPage` | `planning.route.tsx` |
| `/portfolio/debt` | Debt | portfolio | app | family-or-member | placeholder | `../layout/PlaceholderPage` | `portfolio-debt.route.tsx` |
| `/portfolio/equity/direct-stocks` | Direct Stocks | portfolio | app | family-or-member | placeholder | `../layout/PlaceholderPage` | `portfolio-equity-direct-stocks.route.tsx` |
| `/portfolio/equity/fds-bonds` | FDs & bonds | portfolio | app | family-or-member | placeholder | `../layout/PlaceholderPage` | `portfolio-equity-fds-bonds.route.tsx` |
| `/portfolio/equity/us-stocks` | US Stock | portfolio | app | family-or-member | placeholder | `../layout/PlaceholderPage` | `portfolio-equity-us-stocks.route.tsx` |
| `/portfolio/equity` | Equity | portfolio | app | none | live | `` | `portfolio-equity.route.tsx` |
| `` |  |  | app | family-or-member | live | `src/features/gold/AddGoldRoute` | `portfolio-gold-add.route.tsx` |
| `` |  |  | app | family-or-member | live | `src/features/gold/GoldHoldingRoute` | `portfolio-gold-holding.route.tsx` |
| `` |  |  | app | family-or-member | live | `src/features/gold/GoldHoldingRoute` | `portfolio-gold-past.route.tsx` |
| `` | Gold | portfolio | app | family-or-member | live | `src/features/gold/GoldDashboardRoute` | `portfolio-gold.route.tsx` |
| `/portfolio/mutual-funds/allocation` | Allocation |  | app | family-or-member | live | `src/features/mutual-funds/allocation/AllocationPage` | `portfolio-mutual-funds-allocation.route.tsx` |
| `/portfolio/mutual-funds/analytics` | Other Analytics |  | app | family-or-member | live | `src/features/mutual-funds/other/OtherAnalyticsPage` | `portfolio-mutual-funds-analytics.route.tsx` |
| `/portfolio/mutual-funds/funds/:schemeId/insights` | Fund Insights |  | app | family-or-member | live | `src/features/individual-fund/InsightsPage` | `portfolio-mutual-funds-fund-insights.route.tsx` |
| `/portfolio/mutual-funds/funds/:schemeId/overlap` | Fund Overlap |  | app | family-or-member | live | `src/features/individual-fund/OverlapPage` | `portfolio-mutual-funds-fund-overlap.route.tsx` |
| `/portfolio/mutual-funds/funds/:schemeId` | Fund Overview |  | app | family-or-member | live | `src/features/individual-fund/OverviewPage` | `portfolio-mutual-funds-fund.route.tsx` |
| `/portfolio/mutual-funds/history` | History |  | app | family-or-member | live | `../wrappers/HistoryWrapper` | `portfolio-mutual-funds-history.route.tsx` |
| `/portfolio/mutual-funds/holdings/x-ray` | Holdings |  | app | family-or-member | live | `src/features/mutual-funds/holdings/HoldingsPage` | `portfolio-mutual-funds-holdings-xray.route.tsx` |
| `/portfolio/mutual-funds/holdings` | Holdings |  | app | family-or-member | live | `src/features/mutual-funds/holdings/HoldingsPage` | `portfolio-mutual-funds-holdings.route.tsx` |
| `/portfolio/mutual-funds/journal` | Journal |  | app | family-or-member | live | `src/features/journal/JournalPage` | `portfolio-mutual-funds-journal.route.tsx` |
| `/portfolio/mutual-funds/overlap/compare/:fundA/:fundB` | Fund comparison |  | app | family-or-member | live | `src/features/individual-fund/ComparePage` | `portfolio-mutual-funds-overlap-compare.route.tsx` |
| `/portfolio/mutual-funds/overlap` | Overlap |  | app | family-or-member | live | `src/features/mutual-funds/overlap/OverlapPage` | `portfolio-mutual-funds-overlap.route.tsx` |
| `/portfolio/mutual-funds/performance` | Performance |  | app | family-or-member | live | `src/features/mutual-funds/performance/PerformancePage` | `portfolio-mutual-funds-performance.route.tsx` |
| `/portfolio/mutual-funds/tax-and-gains` | Tax & Gains |  | app | family-or-member | live | `src/features/mutual-funds/tax-gains/TaxGainsHost` | `portfolio-mutual-funds-tax-and-gains.route.tsx` |
| `/portfolio/mutual-funds/transactions` | Transactions |  | app | family-or-member | live | `src/features/mutual-funds/transactions/TransactionsPage` | `portfolio-mutual-funds-transactions.route.tsx` |
| `/portfolio/mutual-funds/vault/by-folio` | Vault |  | app | family-or-member | live | `src/features/mutual-funds/vault/VaultScreen` | `portfolio-mutual-funds-vault-by-folio.route.tsx` |
| `/portfolio/mutual-funds/vault` | Vault |  | app | family-or-member | live | `src/features/mutual-funds/vault/VaultScreen` | `portfolio-mutual-funds-vault.route.tsx` |
| `/portfolio/mutual-funds/what-if` | What-If |  | app | family-or-member | live | `src/features/mutual-funds/whatif/WhatIfHost` | `portfolio-mutual-funds-what-if.route.tsx` |
| `/portfolio/mutual-funds` | Mutual Fund | portfolio | app | family-or-member | live | `src/features/mutual-funds/overview/OverviewPage` | `portfolio-mutual-funds.route.tsx` |
| `/portfolio/others` | Others | portfolio | app | family-or-member | placeholder | `../layout/PlaceholderPage` | `portfolio-others.route.tsx` |
| `` |  |  | app | family-or-member | live | `src/features/real-estate/AddPropertyRoute` | `portfolio-real-estate-add.route.tsx` |
| `` | Real Estate |  | app | family-or-member | live | `src/features/real-estate/PropertyDetailRoute` | `portfolio-real-estate-property.route.tsx` |
| `` | Real Estate | portfolio | app | family-or-member | live | `src/features/real-estate/RealEstateDashboardRoute` | `portfolio-real-estate.route.tsx` |
| `/portfolio` | Portfolio | main | app | family-or-member | live | `src/features/portfolio/PortfolioPage` | `portfolio.route.tsx` |
| `/profile/connected-accounts` | Connected Accounts |  | app | none | live | `src/features/profile-v2/pages/comingSoonPages` | `profile-connected-accounts.route.tsx` |
| `/profile/data-privacy` | Data & Privacy |  | app | none | live | `src/features/profile-v2/pages/DataPrivacyPage` | `profile-data-privacy.route.tsx` |
| `` | Data sources |  | app | none | live | `src/features/assets-shared/DataSourcesRoute` | `profile-data-sources.route.tsx` |
| `/profile/documents` | Documents |  | app | none | live | `src/features/profile-v2/pages/ProfileDocumentsPage` | `profile-documents.route.tsx` |
| `/profile/family` | Family Members |  | app | none | live | `src/features/profile-v2/pages/FamilyPage` | `profile-family.route.tsx` |
| `` | Folio health |  | app | none | live | `../wrappers/FolioHealthWrapper` | `profile-folio-health.route.tsx` |
| `/profile/import-health` | Import health |  | app | none | live | `../wrappers/ImportHealthWrapper` | `profile-import-health.route.tsx` |
| `/profile/personal` | Personal Information |  | app | none | live | `src/features/profile-v2/pages/PersonalInfoPage` | `profile-personal.route.tsx` |
| `/profile/settings/import-history` | Import History |  | app | none | live | `src/features/profile-v2/pages/ImportHistoryPage` | `profile-settings-import-history.route.tsx` |
| `/profile/settings/notifications` | Notifications |  | app | none | live | `../wrappers/NotificationsSettingsWrapper` | `profile-settings-notifications.route.tsx` |
| `/profile/settings/preferences` | Preferences |  | app | none | live | `src/features/profile-v2/pages/comingSoonPages` | `profile-settings-preferences.route.tsx` |
| `/profile/settings/security` | Security |  | app | none | live | `src/features/profile-v2/pages/comingSoonPages` | `profile-settings-security.route.tsx` |
| `/profile/settings` | Settings |  | app | none | live | `src/features/profile-v2/pages/SettingsPage` | `profile-settings.route.tsx` |
| `/profile/subscription` | Subscription & Billing |  | app | none | live | `src/features/profile-v2/pages/SubscriptionPage` | `profile-subscription.route.tsx` |
| `/profile/tax` | Tax Information |  | app | none | live | `src/features/profile-v2/tax/TaxInformationRoute` | `profile-tax.route.tsx` |
| `/profile` | Profile | footer | app | none | live | `` | `profile.route.tsx` |
| `/` | Home |  | app | none | live | `` | `root.route.tsx` |

Not in the table above: routes inside a page (tabs, drawers and modals such as the fund detail drawers) and the mobile app's own navigation (`frontend/src/mobile/`). Whether a registered route is reachable from the left navigation is decided by its `section` and `order` fields.

### A.5 Where to read the details

| Topic | Document |
|---|---|
| Sign-up and sign-in screens, OTP, consent | `Docs/PRDs/PRD-05-Auth-Flow-Redesign.md` |
| Onboarding questionnaire and family upload | `Docs/PRDs/PRD-02-Signup-Onboarding.md` |
| CAS upload and member detection | `Docs/PRDs/PRD-01-CAS-Parser-v2.md`, `Updated-CAS-App-Flow.md` |
| Home and net worth | `Docs/PRDs/PRD-18-Home-and-Net-Worth.md` |
| Mutual Funds pages | `Docs/PRDs/PRD-06-Mutual-Funds-Page-Redesign.md` |
| Explore, Debt | `PRD-09-Explore.md`, `PRD-10-Debt-Explorer.md` |
| Gold, Real Estate | `Docs/gold-real-estate/prds/` |
| Vault, Tax, Journal, Reminders | `PRD-12`, `PRD-13`, `PRD-14`, `PRD-17` |

---

# Part B: Original MF-MVP flow (v1.2, historical reasoning)

## Purpose

This document connects the four PRDs' user stories into actual navigable flows —
screen to screen, including branches, error states, and where each user story lives.
It's the missing link between "what each module must do" (the PRDs) and "how the
database and TDD need to model it" (next). No visual/interaction design here — that's
the Design Brief/Schema's job — this is structure only: what screen leads to what, and
why.

## Screen Inventory

| ID | Screen | Module / PRD | Entry Points |
|---|---|---|---|
| S0 | Phone Entry | Onboarding (PRD-02) | From S23 |
| S1 | OTP Verify | Onboarding (PRD-02) | From S0 |
| S2 | ~~Trust Primer~~ (removed 2026-10-01; consent is now a checkbox at sign-up) | Onboarding (PRD-02) | Was: first login only, after S1 |
| S3 | Q1 — Name | Onboarding (PRD-02) | After S2; revisitable via back-nav per FR-7a |
| S4 | Q2 — Investing Behavior | Onboarding (PRD-02) | After S3; skippable/revisitable per FR-7/FR-7a |
| S5 | Q3 — Purpose | Onboarding (PRD-02) | After S4; skippable/revisitable per FR-7/FR-7a |
| S6 | ~~Q4 — Household~~ (removed 2026-09-29, CAS member detection) | Onboarding (PRD-02) | Was: after S5. Household members are now detected from the first CAS |
| S7 | ~~Add Family Member(s)~~ (left onboarding 2026-09-29) | Onboarding (PRD-02) | Was: from S6 if "Family too". Members are now detected from the CAS and open directly; a profile nudge offers the Complete profile popup (2026-10-01) |
| S8 | CAS Upload | Import (PRD-01) | From the privacy/security page (S5 -> S8 directly, amended 2026-09-29); also from S16 (ongoing). New after S8/S9: "We found N people" popup, then the import confirms automatically (no review screen, 2026-10-08; a small dialog only for an unidentified held fund), and, for a detected person, a direct open with a profile nudge and the Complete profile popup (no unlock screen, 2026-10-01) |
| S9 | Import Parsing (loading) | Import (PRD-01) | From S8 |
| S10 | ~~Import Review~~ (removed 2026-10-08, PRD-01 FR-10) | Import (PRD-01) | Was: from S9 on success. Now only a "Which fund is this?" dialog when a held fund can’t be identified |
| S11 | Import Error | Import (PRD-01) | From S9 on failure (wrong password / scanned / wrong CAS type / generic) |
| S12 | ~~Import Confirmed (payoff)~~ (removed 2026-10-08) | Import (PRD-01) | Was: from S10 on confirm. Now the dashboard opens with an "N transactions added" notice |
| S13 | Main Dashboard (per-member) | Main Dashboard (PRD-03) | Switch from S14; drill-down view; **also the default** for users with no family members set up (no aggregate to default to) |
| S14 | Main Dashboard (family aggregate) | Main Dashboard (PRD-03) | From S12; **default landing** for returning users who have family members set up |
| S15 | Fund Detail | Main Dashboard (PRD-03) | Tap a holding on S13/S14 |
| S16 | Add Data (re-entry to import) | Main Dashboard (PRD-03) | From S13/S14 nav, routes to S8 |
| S17 | Distributor Comparison | Main Dashboard (PRD-03) | From S15, when a scheme has multiple ARNs |
| S18 | Analytics Dashboard (per-member) | Analytics (PRD-04) | Nav from S13 |
| S19 | Analytics Dashboard (family aggregate) | Analytics (PRD-04) | Nav from S14 |
| S20 | Fund Score Detail | Analytics (PRD-04) | Tap a fund's score on S18/S19 |
| S21 | Empty State — No Holdings Yet | Main Dashboard (PRD-03) | Reached instead of S13/S14 if no import completed |
| S22 | Family Member Placeholder | Main Dashboard (PRD-03) | Within S14, per member with no CAS yet |
| S23 | Landing (Sign Up / Log In) | Onboarding (PRD-02) | **App launch, no session (added v1.2)** — the true first screen, supersedes S0 in that role; both buttons lead to S0 |
| S24 | ~~Family CAS Upload~~ (removed 2026-09-29, CAS member detection) | Import (PRD-01) / Onboarding (PRD-02) | **Added v1.2.** From S7, once family setup is done — one independent upload card per member added at S7 |
| S25 | ~~Upload My CAS? (Now / Later)~~ (removed 2026-09-29) | Onboarding (PRD-02) | **Added v1.2.** From S24, once every member's card is Uploaded or explicitly skipped |
| S26 | ~~Parse Queue~~ (removed 2026-09-29) | Import (PRD-01) / Onboarding (PRD-02) | **Added v1.2.** From S25 ("Later"), or after S8/S9 completes a queued upload reached via S24/S25 ("Now") — lists every queued-but-not-yet-parsed file with a single "Parse Files" action |

## Primary Flow

```mermaid
%% Top-level navigation: first-time signup through ongoing use
flowchart TD
    Start(["App launch"]) --> HasSession{"Existing session?"}
    HasSession -- No --> S23["Landing - Sign Up / Log In"]
    HasSession -- Yes --> HasFamily{"Family members set up?"}
    HasFamily -- Yes --> S14["Main Dashboard - family aggregate"]
    HasFamily -- No --> S13["Main Dashboard - per member"]

    S23 --> S0["Phone Entry"]
    S0 --> S1["OTP Verify"]
    S1 --> FirstLogin{"First login?"}
    FirstLogin -- Yes --> S2["Trust Primer"]
    FirstLogin -- No --> HasFamily

    S2 --> S3["Q1 - Name"]
    S3 --> S4["Q2 - Investing Behavior"]
    S4 --> S5["Q3 - Purpose"]
    S5 --> S8["CAS Upload"]
    S8 --> P1["NEW: We found N people popup"]
    P1 --> P2["Confirms automatically; dialog only for an unidentified held fund"]
    P2 --> P3["NEW: member opens directly; profile nudge + Complete profile popup"]

    S8 -- "parse immediately (S24-S26 removed 2026-09-29)" --> S9["Import Parsing"]
    S9 -- success --> S10["Confirm automatically (dashboard notice: N transactions added)"]
    S9 -- failure --> S11["Import Error"]
    S11 -- retry --> S8
    S10 -- "no holdings imported" --> S21["Empty State"]
    S10 --> HasFamily

    S14 -- "drill into own view" --> S13
    S13 -- "back to family view" --> S14
    S13 --> S15["Fund Detail"]
    S14 --> S15
    S13 --> S16["Add Data"]
    S14 --> S16
    S16 --> S8
    S15 -- "multiple ARNs on this fund" --> S17["Distributor Comparison"]

    S13 -- "nav: Analytics" --> S18["Analytics Dashboard - per member"]
    S14 -- "nav: Analytics" --> S19["Analytics Dashboard - family aggregate"]
    S18 --> S20["Fund Score Detail"]
    S19 --> S20

    S21 -- "first import" --> S8
    S14 -.-> S22["Family Member Placeholder"]
    S22 -- "add that member's data" --> S8
```

## Sub-flow: Onboarding Questionnaire (PRD-02 detail)

```mermaid
%% Expands S2-S8/S24-S26 with the exact branching logic from PRD-02
flowchart TD
    T["Trust Primer"] --> Q1["Q1: What should we call you?"]
    Q1 --> Q2["Q2: How are you investing right now?"]
    Q2 -- "self-directed" --> Q3
    Q2 -- "advisor-assisted" --> Q3
    Q2 -- "mix of both" --> Q3
    Q2 -- "just getting started" --> Q3["Q3: What brings you to Unifolio?"]
    Q3 --> Import["CAS Upload (S8) — members detected from the statement"]
    Import --> People["NEW: We found N people popup"] --> Ribbons["Confirms automatically"]
    Ribbons --> Unlock["NEW: member opens directly; profile nudge + Complete profile popup"]
```

*Note: per PRD-02 FR-7/FR-7a, every step here is resumable and (aside from Q4's family
branch) skippable **and revisitable** via back-navigation — the diagram shows the
intended forward path, not a one-way gate. Added v1.2: Q4's "Family too" branch no
longer lands directly on CAS Upload — it now goes through Family CAS Upload (S24),
detailed in its own sub-flow below, since PRD-02 v1.3 resolved the "before or after own
import" open question that way.*

## Sub-flow: Family CAS Upload (PRD-02 detail, added v1.2)

```mermaid
%% Expands S24-S26 — per-member independent upload state, then batch parse
flowchart TD
    Entry(["Entry: from S7, family setup done"]) --> Cards["Family CAS Upload (S24) - one card per member"]
    Cards --> MemberChoice{"Per member, independently"}
    MemberChoice -- "Upload CAS" --> MemberUpload["That member's CAS Upload (S8) - file added to queue, not parsed yet"]
    MemberUpload --> Status["Card status: Uploaded"]
    MemberChoice -- "Skip for now" --> StatusSkip["Card status: Not Uploaded"]
    Status --> AllDone{"Every member Uploaded or explicitly skipped?"}
    StatusSkip --> AllDone
    AllDone -- No --> Cards
    AllDone -- Yes --> Own["Upload My CAS? (S25)"]
    Own -- "Upload Now" --> OwnUpload["Own CAS Upload (S8) - also added to queue"]
    Own -- "Upload Later" --> Queue["Parse Queue (S26)"]
    OwnUpload --> Queue
    Queue -- "Parse Files" --> ParseEach["Parse every queued file independently (FR-13)"]
    ParseEach --> ReviewEach["Review + Confirm one member at a time (S10-S12, reused as-is)"]
    ReviewEach --> MoreQueued{"More queued files left?"}
    MoreQueued -- Yes --> ReviewEach
    MoreQueued -- No --> Done(["Continue existing flow: S12 -> HasFamily"])
```

*Per FR-10, every member's card/upload/status is independent — this diagram shows one
member's path through `MemberChoice`, but each member takes it separately and none of
their state is shared. Per FR-13, "Review + Confirm" here is not a new screen — it's
PRD-01's existing S10 (Import Review) and S12 (Import Confirmed), invoked once per
queued file, never combined across members.*

## Sub-flow: CAS Import / Review / Confirm (PRD-01 detail)

```mermaid
%% Covers both first-time onboarding import and ongoing "Add Data" re-entry
flowchart TD
    Entry(["Entry: onboarding (S8) or Add Data (S16)"]) --> Upload["CAS Upload - file + password"]
    %% Added v1.2: when entered from the Family CAS Upload queue (S24-S26), "Entry" is
    %% per-file — each queued file runs this whole sub-flow independently, tagged to its
    %% owning member per FR-13, before the next queued file starts.
    Upload --> Parse["Parsing"]
    Parse -- "wrong password" --> ErrPwd["Error: incorrect password"]
    Parse -- "scanned/unreadable" --> ErrScan["Error: scanned PDF"]
    Parse -- "Summary CAS, not Detailed" --> ErrType["Error: wrong CAS type"]
    Parse -- "other failure" --> ErrGeneric["Error: generic, sanitized message"]
    Parse -- success --> People["We found N people popup (skipped for one named person)"]

    ErrPwd --> Upload
    ErrScan --> Upload
    ErrType --> Upload
    ErrGeneric --> Upload

    %% 2026-10-08 (PRD-01 FR-10): the Import Review screen is removed.
    People --> Unknown{"A held fund not identified by ISIN or NAV?"}
    Unknown -- Yes --> Pick["Which fund is this? pick a suggestion or Not listed"]
    Pick --> Confirm
    Unknown -- No --> Confirm["Confirm automatically"]
    Confirm --> Dedupe["Server: dedupe against existing transactions"]
    Dedupe --> Result["Dashboard notice: N transactions added · M already saved"]
    Result --> Dashboard(["Main Dashboard"])
```

## Navigation Shell (structural, not visual)

Post-onboarding, the app has one persistent navigation surface reachable from every
authenticated screen (per PRD-03/04's shared nav needs):
- **Dashboard** (S13/S14) — default landing for returning users
- **Analytics** (S18/S19) — same per-member/family-aggregate split as Dashboard
- **Add Data** (S16) — always reachable, not buried in a settings menu, per PRD-01/03's
  Ongoing Data Addition requirement
- **Family/member switcher** — a persistent control, not a separate screen, since both
  Dashboard and Analytics need it identically

**Onboarding back-navigation (added v1.2, per PRD-02 FR-7a):** within the onboarding
flow specifically (S2-S26, before the user reaches the Dashboard), a back control must
be reachable from every step, including steps the user skipped. Skipping a question does
not remove it from the navigation history — the user can return to S3/S4/S5 (and, per
FR-10, to any individual family member's card in S24) and answer or change it later.
This is a property of the onboarding flow's own history stack, distinct from the
post-onboarding Navigation Shell described above.

Exact placement (footer tools, sidebar, etc. — mentioned in early product direction) is a
Design Schema/prototyping concern, not resolved here — this section only establishes
that these four things must always be reachable, structurally.

## Screen States

Every screen in the inventory above needs, at minimum, these states — called out here
because they affect flow (an error state routes back into the flow, an empty state is a
distinct screen, not a variant to gloss over):

| State | Applies To | Behavior |
|---|---|---|
| Loading | S9 (parsing), S13/S14/S18/S19 (data fetch) | Per Design Brief's "reveal, not pop-in" motion principle |
| Empty | S21 (no holdings), S22 (member placeholder) | Not an error — an invitation to act (Design Brief voice/tone principle) |
| Error | S11 (import failure) | Specific, actionable message per PRD-01's FR-12–14 |
| Stale data | S13/S14/S15 (old NAV), S18/S19 (old TER reference period) | Visually distinct per Design Schema's `color-warning` token, not presented as current |
| Gated/unresolved | S15 (unclassified Direct/Regular), S20 (insufficient history for score) | Labeled explicitly, never silently defaulted |
| Per-item status (added v1.2) | S24 (per-member card: Not Uploaded/Uploaded), S26 (per-queued-file: queued/parsing/done/failed) | Each item's state is independent — one member's/file's state never implies or changes another's, per FR-10/FR-12 |

## Traceability: User Stories → Screens

A sample of the mapping (full mapping should live in the eventual TDD/ticket breakdown,
not duplicated here in full) — enough to confirm every P0 story has a home:

| User Story | Screens |
|---|---|
| PRD-02 US-1 (understand data safety before sharing) | S2 |
| PRD-02 US-2 (family setup during onboarding) | S6, S7, S24, S25, S26 (added v1.2) |
| PRD-01 US-2 (see what was parsed before saving) | S10 |
| PRD-01 US-3 (low-confidence matches flagged) | S10 (Resolve branch) |
| PRD-03 US-4 (Direct/Regular visible on holdings) | S13, S14, S15 |
| PRD-03 US-9 (add data anytime post-onboarding) | S16 |
| PRD-04 US-5 (portfolio XIRR vs. benchmarks) | S18, S19 |
| PRD-04 US-7 (cap-wise/overlap) | Not mapped — deferred per PRD-04's standing reminder |

## Open Questions

Both open items from the initial draft are resolved:
- **Default landing**: family aggregate (S14) for returning users who have family
  members set up; per-member (S13) remains default for users without family set up
  (nothing to aggregate). Reflected in the Primary Flow diagram's `HasFamily` branch.
- **S17 (Distributor Comparison) entry point**: confirmed as drawn — reachable only from
  Fund Detail (S15) when a scheme has multiple ARNs, no separate standalone nav item.

None remaining from this pass.

## Appendix

### Related Documents
- PRD-01: CAS Parser v2 — Import flow detail
- PRD-02: Signup & Onboarding — Questionnaire flow detail
- PRD-03: Main Dashboard — Screen inventory, Add Data requirement
- PRD-04: MF Analytics Dashboard — Screen inventory
- Design Brief / Design Schema — motion and empty-state principles referenced in
  Screen States

### Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-07-22 | Claude (PM partner) | Initial draft |
| 1.1 | 2026-07-22 | Claude (PM partner) | Default landing resolved to family aggregate (S14) for users with family set up, per-member (S13) as fallback for those without; S17 entry point confirmed as-drawn. Primary Flow diagram updated accordingly. |
| 1.2 | 2026-08-05 | Claude (PM partner), from team brainstorm relayed by Ayush | Added S23 (Landing: Sign Up/Log In) as the true first screen; added S24 (Family CAS Upload), S25 (Upload My CAS? Now/Later), S26 (Parse Queue) per PRD-02 v1.3's Family CAS Upload flow; updated Screen Inventory, Primary Flow diagram, and Onboarding Questionnaire sub-flow accordingly; added a new Family CAS Upload sub-flow diagram; added onboarding back-navigation note to Navigation Shell per FR-7a; added per-item status row to Screen States; updated Traceability for PRD-02 US-2 |
| 1.3 | 2026-09-29 | Claude, CAS member detection | Onboarding flow redrawn: Q4 (S6), Add Family Members (S7) and S24-S26 removed; S5 goes straight to S8. Added the "We found N people" popup, ribbon review with Confirm imports, and the member unlock screen. The older Family CAS Upload sub-flow diagram below is superseded. |
| 1.4 | 2026-10-01 | Claude, member profile completion | Detected members no longer unlock on first open: the dashboard opens directly, with a profile nudge and the Complete profile popup (name, PAN, relationship, phone, email; none required except PAN when the CAS had none) and a red banner when the PAN is on another account |
| 1.5 | 2026-10-08 | Claude (orchestrator), CAS import fixes Phase 7 | Import Review (S10) and Import Confirmed (S12) removed per PRD-01 FR-10: the import confirms after the people popup and lands on the dashboard with a notice; a "Which fund is this?" dialog only for an unidentified held fund. The Family CAS Upload sub-flow’s "Review + Confirm" references are historical. |
