# Unifolio

> **Status: Current.** Last verified against code: 2026-12-18 (`36a7d8f1`, tag `qa-fixes-rc2`, Alembic head 0099).

Unifolio is a wealth-tracking and analytics web application for Indian households. A user imports a consolidated account statement (CAS), and Unifolio builds the family's mutual fund portfolio, scores and analyses it, and sits alongside Gold, Real Estate, documents (Vault), tax, a journal, reminders and a fund-discovery module (Explore).

**Where it stands.** The web app is feature complete for the current scope and runs on one staging environment (a single LeapSwitch VM). There is no production environment yet. Current status: `session.md`. What is knowingly not built: `DEFERRED_FEATURES.md`.

## What is in it

| Module | PRD |
|---|---|
| CAS import and parsing | `Docs/PRDs/PRD-01-CAS-Parser-v2.md` |
| Sign-up, sign-in, onboarding | `PRD-02`, `PRD-05` |
| Holdings dashboard, analytics, Mutual Funds pages | `PRD-03`, `PRD-04`, `PRD-06` |
| Explore and Debt Explorer | `PRD-09`, `PRD-10` |
| Gold and Real Estate | `Docs/gold-real-estate/prds/PRD-07`, `PRD-08` |
| Vault, Tax, Journal | `PRD-12`, `PRD-13`, `PRD-14` |
| Reminders, notifications, folio health, contacts | `PRD-17` |
| Home and net worth | `PRD-18` |

The full module map with status and release history is `Docs/PRDs/PRD-00-Product-Overview.md`.

## Stack

| Layer | Choice |
|---|---|
| Frontend | React + Vite + TypeScript. One project builds the customer app and a separate admin app |
| Backend | FastAPI (Python), one application, organised by domain under `backend/app/services/` |
| Database | PostgreSQL 16 (SQLite for local development only). Alembic migrations, head 0099 |
| Hosting | One LeapSwitch (CloudPe) VM: Docker Compose (`postgres`, `backend`, `worker`, `caddy`), cron for jobs |
| E-mail, storage | Amazon SES; S3-compatible object storage |
| Money | `Decimal` in code, `Numeric` in the database, decimal strings in JSON. Never float |

## Repository layout

| Path | Contents |
|---|---|
| `backend/` | FastAPI app (`app/api`, `app/services`, `app/models`), Alembic (`alembic/`), jobs and scripts (`scripts/`), tests (`tests/`) |
| `frontend/` | Customer SPA (`src/`, entry `index.html`), admin SPA (`src/admin/`, entry `admin.html`), tests |
| `deploy/leapswitch/` | Docker Compose, Caddyfile, cron table, deploy and backup scripts. The live hosting path |
| `infra/` | Terraform for the earlier AWS staging. Historical |
| `Docs/` | All documentation (start at `Docs/README.md`) |
| `AGENTS.md`, `CLAUDE.md` | Instructions for AI coding agents |
| `session.md`, `decisions.md`, `log.md`, `backend.md`, `database.md`, `DEFERRED_FEATURES.md` | Current status, decisions, history, change records, and the not-built list |

## Run it locally

```bash
# backend (from backend/)
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env            # set the values you need; see Docs/Configuration-Reference.md
alembic upgrade head
uvicorn app.main:app --reload

# frontend (from frontend/)
npm install
npm run dev                     # customer app; npm run dev:admin for the admin app
```

Tests: `pytest -m "not postgres"` in `backend/`; `npm test`, `npx tsc -b` and `npx oxlint src` in `frontend/`. The Postgres-only tests need a Postgres 16 and `TEST_DATABASE_URL` (`docker compose up postgres`). Details: `Docs/Testing-Strategy.md`.

## Documentation

Start at `Docs/README.md`. It lists every document, which wins when two disagree, and a reading order. The most useful first reads are `Docs/PRDs/PRD-00-Product-Overview.md`, `Docs/PRDs/TDD-Unifolio.md`, `Docs/PRDs/Database-Schema-Unifolio.md`, `Docs/API-Reference.md`, `Docs/Frontend-Architecture.md` and `Docs/Operations-and-Deployment.md`.

## Non-negotiables

- Money, units and NAV are `Decimal`, never float.
- PAN is stored only encrypted (with a lookup hash); the CAS PDF is kept 30 days and then deleted.
- Schema changes go through Alembic only.
- Tests first: a failing test before implementation code.
- Do not commit real statements, real personal data or secrets.
