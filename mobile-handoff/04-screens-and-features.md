# 04. Screens and features

Web routes are listed as the reference for behaviour. Full route table with status: `Docs/PRDs/App-Flow-Unifolio.md` Part A. Contracts: `api/endpoint-catalogue.md`. For layout, open the same page in the web app; the code folder is under `frontend/src/features/`.

## Entry and onboarding
| Screen | Behaviour | APIs | Code |
|---|---|---|---|
| Landing, sign up, log in | Phone first; unknown number at log in goes to sign up | `/auth/otp/request`, `/auth/otp/verify` | `auth/redesign/` |
| E-mail step | Verify e-mail by OTP | `/auth/signup/email`, `/auth/email-otp/*` | |
| Google | ID token sent to server | `/auth/oauth/google` | |
| Consent | Show documents, send accepted versions | `/legal/documents`, `/legal/consents*` | `legal/` |
| Onboarding | name, investing style, goals, CAS upload, connected accounts (informational), all set | `PATCH /auth/me` | `auth/OnboardingFlow.tsx`, `onboardingSteps.ts` |
| Pending deletion | Reactivate or wait | `/auth/reactivate` | `profile/PendingDeletionScreen.tsx` |

## Import
| Screen | APIs |
|---|---|
| Choose path: upload or request from CAMS | `/cas-imports/cams-link`, `/cas-imports/request`, `/cas-imports/pending` |
| Upload PDF with password, parsing state | `/imports/parse` (multipart) |
| Resolve steps: add as family, name, self, PAN, same person, acknowledge; discard | `/imports/sessions/{id}/...` |
| Confirm | `/imports/confirm` |
| History, delete an import, new funds | `/imports/history`, `/imports/{id}`, `/imports/{id}/new-funds` |

## Home
Wealth totals, value-over-time, allocation, movers, "worth a look", benchmarks, news (news may be off). APIs: `/household/aggregate/home/*` and `/household-members/{id}/home/*`, plus `home_news` routes. PRD-18.

## Portfolio and mutual funds
| Screen | Web route | APIs |
|---|---|---|
| Overview | `/portfolio/mutual-funds` | holdings, allocation, sips, portfolio-summary |
| Performance | `.../performance` | snapshots, value series, analytics |
| Allocation | `.../allocation` | allocation, `/analytics/{scope}` |
| Holdings and X-ray | `.../holdings`, `.../x-ray` | holdings, fund x-ray routes |
| Transactions | `.../transactions` | cash-flow |
| Overlap | `.../overlap` | analytics |
| Other analytics | `.../analytics` | `/analytics/{scope}` |
| Tax and gains, What-if | `.../tax-and-gains`, `.../what-if` | `/tax*`, `/what-if*` |
| Individual fund (overview, overlap, insights) | `.../funds/{schemeId}` | `/fund-page/{scheme_id}/*` |
| Distributor comparison | in holdings | `.../distributor-comparison` |

Analytics are **stored results** computed off the request: a section may be pending or failed; offer retry (`POST /analytics/{scope}/retry`).

## Explore
Home, category, AMC, fund (tabs), screener, compare, watchlist, stock pages, methodology, calculators. Fund routes under `/funds/...` and `/explore...` (see catalogue). "Portfolio fit" needs a separate consent. PRD-09, PRD-10.

## Planning
Scenario list and results (standard, multi-phase, redemption freeze, hypothetical), what-if with tax. PRD-21.

## Gold and Real Estate (flagged)
Holdings of gold, property, loans, rent, valuations, reminders; needs asset-tracking consent. Routes: `gold`, `real_estate`, `assets`, `networth`, `places` groups. PRD-07, PRD-08.

## Vault, Journal
Vault: list, upload, download, statement requests, passwords; consent required; `vault_on_hold` is possible. Journal: notes, types, links, attachments. PRD-12, PRD-14.

## Notifications and reminders, folio health, contacts
`/notifications*`, `/reminders*`, folio health and contacts routes. PRD-17.

## Profile
Personal, family, tax information, documents, data and privacy, data sources, import health, folio health, settings (preferences, notifications, security, import history), subscription (informational), connected accounts (coming soon), help (coming soon). Head-of-Family change and contact change are guarded multi-step flows (`/auth/head-change/*`, `/auth/contact-change/*`). PRD-20.

## Exports and reports
Full report: `/export/report` (start, poll, download once). Documents (tax, journal, what-if): `/reports*`.
