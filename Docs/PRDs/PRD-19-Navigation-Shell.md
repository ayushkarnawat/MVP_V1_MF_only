---
artifact: prd
version: "1.0"
created: 2026-12-18
updated: 2026-12-18
status: current
last_verified_against_code: "2026-12-18 (36a7d8f1, tag qa-fixes-rc2, Alembic 0099)"
product: Unifolio
module: Navigation shell
type: retrospective
---

# PRD-19: Navigation shell

> **Retrospective PRD (written 18 Dec 2026 from the built system).** This module was built from decision documents and plans before a PRD of this number existed. This file records what is built and the rules it follows, and points to the original design material. It does not invent requirements; anything not confirmed in code is listed under Open questions.

## Purpose
One consistent frame for every signed-in desktop page: navigation, member or family scope, adding data, and theme.

## Users
All signed-in desktop users. (The mobile layer has its own root, `frontend/src/mobile/`.)

## Scope (built)
`frontend/src/shell/`: a route registry (one file per route in `shell/routes/`, 67 routes, 59 live and 8 placeholders), a left navigation grouped by the registry `section` (main, portfolio, footer), a scope switcher (family or one member), an Add Data menu and overlay, and theme handling (light, dark by system or `data-theme`). Pages load lazily.

## Out of scope / deferred
Placeholder routes (8) render a placeholder page until built. Permanent "new" badges are forbidden by a guard test.

## User flows
Sign in, pass the re-consent gate if the consent text changed, land in the shell; switch scope; open Add Data to import a CAS or add a manual asset; navigate by sidebar.

## Functional requirements
FR-1 every route declares `path`, `label`, `section`, `order`, `layout`, `scope`, `status`, `page`. FR-2 `scope: family-or-member` pages show the scope switcher. FR-3 the registry is validated by tests (`registry.test.ts`, `guards.test.ts`).

## Business rules
Shell tokens (`--shell-*`) are separate from page tokens; a test keeps them reachable. The shell is the only place React Router is used for the customer app.

## Data
None of its own.

## Edge cases
Unknown path shows the not-found route; pending-deletion account never reaches the shell; re-consent required.

## Non-functional notes
Routes are code-split. See `Docs/Frontend-Architecture.md` section 6.

## Code map
`frontend/src/shell/` (`registry/`, `routes/`, `nav/`, `scope/`, `theme/`, `layout/`, `AddDataMenu.tsx`, `ShellRoot.tsx`).

## Test coverage pointers
`shell/*.test.ts(x)` (registry, guards, boundary, token reachability, no permanent new badges).

## Open questions
The 8 placeholder routes are `/explore/search`, `/help`, `/liabilities`, `/portfolio/debt`, `/portfolio/equity/direct-stocks`, `/portfolio/equity/fds-bonds`, `/portfolio/equity/us-stocks` and `/portfolio/others` (registry `status: placeholder`). Direct stocks, US stocks, FDs and bonds, liabilities and the portfolio-level debt page are therefore not built as screens.
Which placeholder routes are planned next (see `DEFERRED_FEATURES.md`).

## References
`Docs/PRDs/App-Flow-Unifolio.md` Part A; design documents `Docs/orchestration/2026-10-22-nav-shell-architecture.md` and `2026-10-22-nav-shell-contract-v1.md`.
