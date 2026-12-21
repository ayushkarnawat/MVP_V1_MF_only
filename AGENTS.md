# AGENTS.md — Unifolio

> **Status: Current (refreshed 18 Dec 2026; verified against `36a7d8f1`, tag `qa-fixes-rc2`, Alembic 0099).**

Shared, agent-agnostic ground truth: setup, commands, read-order, and non-negotiables.
Read by Claude Code (via `CLAUDE.md`'s pointer) and by Codex natively. If you change
anything here, you change it for every agent working on this repo — don't duplicate
this content elsewhere, point to it instead.

## Project overview

Unifolio is a mutual-fund-led wealth platform for Indian households: CAS import, onboarding, holdings
dashboards, analytics, a fund scorer, Explore (fund discovery) and Debt Explorer, Gold and Real Estate
tracking, Vault, Tax, Journal, reminders and notifications, and an admin console. The web app is built and
running on one staging environment; there is no production environment yet. The module list and status of
each module are in `Docs/PRDs/PRD-00-Product-Overview.md`. Every product and technical decision behind the
build exists in `Docs/` and `decisions.md`; this file tells you where to look, not what to re-derive.

## Read this first, every session

Before writing any code in a fresh session, read in this order:
1. `Docs/README.md`: the documentation index, and which document wins when two disagree
2. `Docs/PRDs/Database-Schema-Unifolio.md`: the schema (Part C is the full table catalogue)
3. `Docs/PRDs/TDD-Unifolio.md`: architecture, hosting, integrations; then `Docs/API-Reference.md`
4. `Docs/PRDs/ADR-Technical-Stack-Decisions.md` (ADR-001 to 008) and `Docs/adr/` (ADR-009 to 025): decisions, with the current status of each
5. The PRD for the module you are working on (`Docs/PRDs/PRD-00` to `PRD-18`, and `Docs/gold-real-estate/prds/` for Gold and Real Estate)
6. `Docs/PRDs/App-Flow-Unifolio.md` (Part A is the current navigation map) and `Docs/Frontend-Architecture.md`
7. `Docs/PRDs/Design-Schema-Unifolio.md` and `Docs/PRDs/Design-Brief-Unifolio-updated.md`: for anything UI. The owner's mockup PDFs win over both
8. `session.md` (what is in flight now) and `DEFERRED_FEATURES.md` (what is knowingly not built)

`/App Flow References` contains Mprofit screenshots — reference for proven functional
*patterns* (table layout, allocation views), never for visual style. Unifolio's visual
identity is `Docs/PRDs/Design-Schema-Unifolio.md` plus the owner's mockup PDFs, full stop — do not imitate Mprofit's look.

The CAS parser (scaffold, `casparser` wrapper, `mfapi.in` enrichment, parse/confirm API
routes) has been ported per PRD-01 and lives in `backend/app/services/import_/`
(`parser.py`, `enrich.py`, `service.py`, `schemas.py`) — the standalone prototype backend
it was ported from no longer exists on this branch. `CAS Parsers/mf-import/frontend`
(vanilla TS prototype) is unaffected and still there as reference.

## Writing a staging deploy guide

Before writing any new staging deploy guide, read `Docs/orchestration/deploy-guide-standing-lessons.md` and carry
its lessons into the guide (look-gate allowed pages, searching every built file, reloading the AMFI cache,
expected counts, race-test commands). Append new lessons there after each deploy.

## Branches and environments (owner rule, 21 Dec 2026)

GitHub keeps exactly five branches. Do not create long-lived branches beside them.

| Branch | What it is | Rule |
|---|---|---|
| `leapswitch-redesign` | The one working line. Feeds the LeapSwitch (CloudPe) VM: `ls-redesign.unifolio.in` and `admin.unifolio.in`, checkout `/opt/unifolio-redesign`. | All work merges here. A deploy is a **tag** on this line (for example `qa-fixes-rc2`), never a separate release branch. |
| `feat/enhanced-ui` | The branch the AWS staging (ECS) deploy guides used, Sep to Oct 2026. | Frozen. Do not commit to it. It is kept until AWS staging is brought up to date. |
| `feat/leapswitch-staging` | Fed the first LeapSwitch link `ls-staging.unifolio.in` (Oct 2026). That link answers 404 since the VM moved to the redesign. | Frozen, kept for history. |
| `main`, `production` | Unchanged since 26 Sep 2026. `main` is GitHub's default branch and the branch CI runs on. | Do not move them until the staging work is finished and the move to AWS starts; the owner then sets the main, production and AWS rule. |

- Task branches, lane branches and worktrees (including `.claude/worktrees/agent-*` and WSL copies) are short-lived: delete them locally and on GitHub as soon as they are merged into `leapswitch-redesign`.
- If a release needs isolating from unfinished work, cut a tag (or a short-lived branch that is merged back and deleted after the deploy), not a standing `release/*` branch.
- The 21 Dec 2026 clean-up merged `release/qa-fixes-2` (the deployed `qa-fixes-rc2`) into `leapswitch-redesign` and deleted every other branch. A full backup of all refs and stashes from before it is at `D:\git-backups\2026-12-21\`.

## Setup commands

Run from the repository root unless stated. Full test guidance: `Docs/Testing-Strategy.md`.

- Backend tests, fast set: `cd backend && pytest -m "not postgres"`
- Backend tests that need Postgres: `cd backend && pytest -m postgres` (set `TEST_DATABASE_URL`; CI does not pass it yet, so these skip in CI)
- Backend run (local): `cd backend && uvicorn app.main:app --reload`
- Frontend dev (customer app): `cd frontend && npm run dev`; admin app: `npm run dev:admin`
- Frontend checks: `npm test` (vitest), `npx tsc -b`, `npx oxlint src`
- Migrations: `cd backend && alembic revision --autogenerate -m "<message>"`, then `alembic upgrade head`. Migration numbers are assigned linearly at merge; head is 0099.
- Local Postgres: `docker compose up postgres`
- Deploying to staging: `Docs/Operations-and-Deployment.md` and `deploy/leapswitch/README.md` (a guide per release lives in `Docs/orchestration/`)

## CAS test files and factsheets

- **Real CAS statements are never committed.** They live in `Desktop/Unifolio/CAS Files/`
  (WSL: `/mnt/c/Users/Dell/Desktop/Unifolio/CAS Files/`): personal data, read-only, plus the synthetic
  family pair `family_cas_1.pdf` / `family_cas_2.pdf`.
- **Synthetic CAS statements are in the repo** (since 2026-10-10; every person fictitious, password `MF@123`)
  under `Docs/CAS Files/synthetic/pdfs/`: `realistic/` (real-life scenarios for QA and new features),
  `regression/` (import edge cases for the synthetic gate, not for manual QA), `errors/` (broken files).
  Generators, harness and `truth.json` sit beside them (see that folder's README); `pdf_dir.py` gives the
  root (`UNIFOLIO_SYNTHETIC_CAS=<folder>` overrides it) and `pdf_path(name)` finds a file in any subfolder.
- **AMC factsheet PDFs (attribute 04) are never committed.** They live in `Desktop/Unifolio/Factsheets/`
  (`YYYY-MM/<FundHouse>_asof_<date>.pdf`, text dumps in `2026-10-catalogue/`; README there). Tests use the
  small text excerpts in `backend/tests/fixtures/factsheets/`.

## Non-negotiables

- **Test-driven, always.** Red (failing test) → green (minimal passing code) → refactor.
  No implementation code without a failing test first. This is enforced by the
  `superpowers` plugin's TDD skill if installed — don't bypass it.
- **The stack is decided, not up for debate mid-build.** React + Vite (no Next.js, no
  micro-frontends), FastAPI (no Django), PostgreSQL (16, in Docker on the LeapSwitch VM, ADR-009), S3-compatible object storage, VM cron for
  jobs (ADR-017). The earlier AWS plan (RDS, ECS Express Mode, EventBridge) was superseded; see ADR-009. If a real blocker makes one of these wrong, stop and
  flag it explicitly rather than silently deviating.
- **`Decimal`, never `float`**, for every money/units/NAV value. This is a repeated,
  explicit requirement across every PRD — a `float` anywhere in the money path is a bug.
- PAN and the raw CAS PDF are persisted in bounded, encrypted form (ADR-004 reopened 2026-09-18) — PAN encrypted per household member for attribution matching, the PDF for 30 days for dispute/re-parse support. See Docs/superpowers/specs/2026-09-18-pan-cas-attribution-design.md.
- **Build for the schema that exists**, including `transactions`/`nav_history` partitioning
  and the reference-data vs. user-data separation — don't simplify the schema during
  implementation without flagging why first.
- **Local development first.** SQLite (dev) + a local Postgres container (functional-test
  parity) per `Docs/PRDs/Migration-Plan-SQLite-to-Postgres.md` (historical: staging has run on Postgres since Sept 2026). Alembic migrations from the
  first schema change, no hand-edited dev schema.
- **Build what is scoped.** The foundation is solid and scalable in the ways the docs call out
  (partitioning, reference-data separation, one monolith at this team size). Do not gold-plate: check
  `DEFERRED_FEATURES.md` section A for what is knowingly not built (for example production hosting,
  HNI-specific flows, broker linking) and the PRD's "Out of scope" list before adding anything.
- **No in-process cache without a data version, and no silent guard without a record.** Staging runs three
  workers, each with its own memory, so a cache that is cleared only where a change happened shows different
  answers depending on which worker replies (21 Dec 2026: Performance showed -17.9% on a profit). Every new
  cache key or entry must carry a cheap fingerprint of the data it was built from (see `_holdings_data_version`
  in `services/dashboard/holdings.py` and `peer_data_version` in `services/fund_page/peer_cache.py`), and a
  two-worker test must prove a change on "another worker" is seen. Likewise every guard that skips or catches a
  failure so the page keeps working must also call `degraded.record_degraded(...)` (`services/admin/degraded.py`),
  so the owner is emailed and Admin Today lists it. Never record a person's data there.
  Known limits: the holdings fingerprint (count, sum of amount and units, newest import id) cannot see a plan-type
  or member-name change that leaves those the same, so another worker may serve old rows until the 15-minute TTL
  ends; the settings and feature-flag caches are 60-second TTL caches with no fingerprint; and a repeated failure
  from one worker is recorded at most once every ten minutes.

## Architecture at a glance

Backend: one FastAPI application (413 routes, 118 tables) organised by domain under
`backend/app/services/`. Frontend: one React/Vite project that builds the customer SPA and the admin SPA.
Hosting: one LeapSwitch VM (Docker Compose: postgres, backend, worker, caddy) plus cron jobs. Full detail in
`Docs/PRDs/TDD-Unifolio.md`. Do not introduce a second backend framework, a second frontend framework, or a
service split not already in that document.
