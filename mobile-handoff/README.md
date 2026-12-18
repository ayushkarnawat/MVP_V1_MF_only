# Unifolio mobile handoff

**Start here.** This folder is what a team building the Unifolio mobile app needs: what the product is, what already exists, what the app must do, how to talk to the backend, what the backend still lacks, and what is undecided.

**Written:** 18 December 2026. **Code truth:** branch `release/qa-fixes-2`, tag `qa-fixes-rc2` (`36a7d8f1`), database head 0099.

## Read in this order
| # | File | What it answers |
|---|---|---|
| 01 | [01-product-overview.md](01-product-overview.md) | What is Unifolio, for whom, in what words |
| 02 | [02-current-state.md](02-current-state.md) | What is built, flagged, placeholder or missing |
| 03 | [03-mobile-requirements.md](03-mobile-requirements.md) | What the mobile app must do, and how it is accepted |
| 04 | [04-screens-and-features.md](04-screens-and-features.md) | Screen by screen, with routes and APIs |
| 05 | [05-backend-integration.md](05-backend-integration.md) | Auth, errors, data rules, key flows |
| 06 | [06-backend-gaps-for-mobile.md](06-backend-gaps-for-mobile.md) | What the server must gain before the app can ship |
| 07 | [07-business-rules.md](07-business-rules.md) | Rules the app must not break |
| 08 | [08-design.md](08-design.md) | Visual identity and UX rules |
| 09 | [09-decisions.md](09-decisions.md) | Decisions already made, and proposed mobile decisions |
| 10 | [10-environments-and-testing.md](10-environments-and-testing.md) | Running it locally, test data, what to request |
| 11 | [11-remaining-work-and-risks.md](11-remaining-work-and-risks.md) | Open items across the product, and risks |
| 12 | [12-open-questions.md](12-open-questions.md) | Decisions needed before or during the build |
| | [api/openapi.json](api/openapi.json), [api/endpoint-catalogue.md](api/endpoint-catalogue.md) | Request and response contracts |

## The full product documentation
This folder summarises and points; it does not copy. The canonical documents are in the same repository (start at `Docs/README.md`): PRDs in `Docs/PRDs/` (00 to 21) and `Docs/gold-real-estate/prds/` (07, 08), ADRs in `Docs/PRDs/ADR-Technical-Stack-Decisions.md` and `Docs/adr/`, schema in `Docs/PRDs/Database-Schema-Unifolio.md`, calculations in `Docs/Calculation-Reference.md`.

**Which wins:** the code, then `openapi.json`, then this folder and the PRD "As built" tables, then older text. If you find a disagreement, report it.

**Important about branches.** The newest documents are on `leapswitch-redesign`. The code on that branch is old (database head 0054). Build against `release/qa-fixes-2`.
