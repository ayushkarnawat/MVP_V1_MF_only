---
artifact: prd
version: "1.0"
created: 2026-12-18
updated: 2026-12-18
status: current
last_verified_against_code: "2026-12-18 (36a7d8f1, tag qa-fixes-rc2, Alembic 0099)"
product: Unifolio
module: Planning (scenarios and what-if)
type: retrospective
---

# PRD-21: Planning (scenarios and what-if)

> **Retrospective PRD (written 18 Dec 2026 from the built system).** This module was built from decision documents and plans before a PRD of this number existed. This file records what is built and the rules it follows, and points to the original design material. It does not invent requirements; anything not confirmed in code is listed under Open questions.

## Purpose
Let a user test how the portfolio would have behaved in past market events and how a change (switching funds, a shock to debt) would affect results and tax.

## Users
Investors using the Planning area.

## Scope (built)
Screens: `PlanningPage` with a scenario list and detail (`frontend/src/features/planning/sections/`), and `ScenariosScreen` with result views by shape: standard, multi-phase, redemption freeze and hypothetical (`frontend/src/features/scenarios/`; the result shape is chosen by `resolveResultShape.ts`). Route `/planning` (registered with scope `none`).
Historical scenarios (stored scenario results, category averages and hypothetical assumptions), What-if comparisons with tax effect and a What-if PDF report, and debt shocks. Routes: `GET /scenarios`, `GET /scenarios/{scenario_id}/results`, `POST /what-if`, `GET /what-if/funds`, `POST /what-if/save`, `POST /what-if/report`. Hypothetical assumptions are always labelled hypothetical.

## Out of scope / deferred
Anything beyond the routes listed here is not built; check `DEFERRED_FEATURES.md` before assuming otherwise.

## User flows
Pick a scenario, read the drawdown and recovery against the user's holdings; run a What-if, save it, export the report.

## Functional requirements
FR-1 scenario results are computed with the same XIRR and metric library as the rest of the app. FR-2 What-if uses the Tax rules and FIFO lots (PRD-13). FR-3 hypotheticals are flagged in the UI and in the PDF.

## Business rules
Decimal money; no float. Stored results are refreshed with the analytics recompute.

## Data
`scenarios`, `scenario_scheme_results`, `scenario_category_averages`, `scenario_hypothetical_assumptions` (module `reference.py`).

## Edge cases
Funds younger than the scenario window; funds without NAV in the window; lots with grandfathering.

## Non-functional notes
Heavy math runs off-request where possible (ADR-014).

## Code map
`frontend/src/features/planning`, `frontend/src/features/scenarios`, `backend/app/api/scenarios.py`, `backend/app/api/what_if.py`, `backend/app/services/analytics/scenario_*.py`.

## Test coverage pointers
Scenario and what-if tests in `backend/tests/` and the feature folders.

## Open questions
Whether goals and retirement planning are intended as part of Planning later. Detailed design set: `Docs/orchestration/2026-10-23-planning-scenarios-*.md`.

## References
`Docs/analytics/2026-10-08-attribute-11-scenario-simulator-spec.md`, PRD-13, ADR-014.
