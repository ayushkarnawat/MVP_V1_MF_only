# 11. Remaining work and risks (whole product)

Source: `DEFERRED_FEATURES.md` section A and `session.md` (18 Dec 2026). Check those for the current state.

## Blocks real users
Production environment; SMS provider; final legal texts; expert review of scenario assumptions and disclaimer; chartered-accountant answers for some tax rules; fund-manager factsheet access gaps (some fund houses need manual import, a few publish none).

## Open on the current release
- Owner's manual QA checklist (round 3), including the PDF exports, which failed on staging on 17 Dec; the fixes are deployed but not yet confirmed by hand.
- Expense-ratio pull is rate-limited by AMFI from the server, so some fund cost figures and rankings are incomplete.
- Holdings-history backfill not committed.

## Not built
Direct and US stocks, FDs and bonds, Others and stand-alone Liabilities; demat import; MF Central live fetch; billing; product analytics; connected accounts; extended financial profile.

## Engineering risks
| Risk | Note |
|---|---|
| Single VM, no tested restore recorded | Operations document |
| CI does not run Postgres-only tests or front-end tests | Testing strategy |
| Next yearly database partitions (2029 on) must be added | ADR-016 |
| Data sources block or change (AMFI, NSE, AMC sites) | Screens must cope with missing data |
| API can change with web releases | Gap G7 |
| Documentation was refreshed quickly and some items are marked unverified | `Docs/doc-refresh/` reports |
