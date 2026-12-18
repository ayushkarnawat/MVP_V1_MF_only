# 02. What is built (web and backend)

The web app is feature complete for the current scope and deployed to **staging** at tag `qa-fixes-rc2`. The last QA round passed its automated half; a manual checklist is still open (file 11).

**Legend:** Built = live. Flagged = built, off unless switched on for an account or environment. Placeholder = screen says "coming soon". Deferred = not built.

| Module | Status | PRD | Notes for mobile |
|---|---|---|---|
| CAS import (upload, parse, resolve, confirm; request from CAMS) | Built | PRD-01 | Core mobile journey |
| MF Central live fetch | Flagged off; fetch is a placeholder | PRD-01 | Do not plan on it |
| Sign-up, sign-in, onboarding, consent | Built | PRD-02, PRD-05 | |
| Home and net worth | Built | PRD-18 | |
| Mutual fund holdings, portfolio | Built | PRD-03, PRD-06 | |
| Analytics, individual fund page | Built | PRD-04, PRD-06 | |
| Fund Scorer V2 | Built; visibility is a flag | PRD-11 | |
| Explore (fund research) | Built; `/explore/search` placeholder; "fit" needs its own consent | PRD-09 | |
| Debt fund analysis | Built inside Explore, fund page, Planning; Portfolio Debt page is a placeholder | PRD-10 | |
| Gold tracker | Flagged (`gold`) | PRD-07 | |
| Real estate tracker | Flagged (`real_estate`) | PRD-08 | |
| Vault | Built; e-mail forwarding inbox flagged | PRD-12 | File upload and download |
| Tax and gains, what-if | Built; some rules await a chartered accountant | PRD-13 | |
| Journal | Built | PRD-14 | |
| PDF export and reports | Built; final staging check of exports still pending | PRD-16 | Server renders the PDF |
| Reminders, notifications, folio health, contacts | Built (in-app and e-mail). **No push** | PRD-17 | |
| Planning (scenarios, what-if) | Built; scenario assumptions need expert review | PRD-21 | |
| Profile, household, account deletion | Built; Connected Accounts and Subscription are informational | PRD-20 | |
| Admin console | Built (web only) | PRD-15 | Out of scope for mobile |
| Direct stocks, US stocks, FDs and bonds, Others, Liabilities page, Portfolio Debt, Help | Placeholder | PRD-19 | No APIs for the asset classes |
| Demat or stock statement import, billing, product analytics | Deferred | | |

## What the existing "mobile" web layer is
`frontend/src/mobile/` is a narrow-screen layer of the **web** app, shown under 768 px. It is not a native app and covers only a subset: a landing page, auth and onboarding screens, and four tabs (dashboard, analytics, scenarios, import), with holdings, history and member pieces. It does not have Explore, Gold, Real Estate, Vault, Tax, Journal or notifications. Use it as a UX reference, not as the scope. Related: `Docs/MOBILE_APP_EXECUTION.md` (mobile web rules), `Mobile UI Inspo/` (owner's reference screenshots and a recording).

## Test state on the release tag
Backend 7,161 tests passed (plus 2,055 on the final fixes), Postgres-only 117 of 117, front end 10,378 tests, type check and lint clean (from `session.md`; not re-run for this handoff).
