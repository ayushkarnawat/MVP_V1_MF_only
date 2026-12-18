---
artifact: tdd
version: "2.0"
created: 2026-07-22
updated: 2026-12-18
status: current
last_verified_against_code: "2026-12-18 (36a7d8f1, tag qa-fixes-rc2, Alembic head 0099)"
product: Unifolio
scope: Web application (mutual funds, Gold, Real Estate, Explore, Vault, Tax, Journal, Admin console)
---

# Technical Design Document: Unifolio

> **Status: Current (v2.0).** Rewritten on 18 Dec 2026. v1.1 (22 Jul 2026) described an MF-only MVP on AWS (RDS, S3, ECS Express Mode, EventBridge). The system as built is a larger web platform on a single LeapSwitch VM. This document is the architecture overview; it points to the detailed references instead of repeating them.

## 1. Purpose and reading order

A new engineer should read, in order: `Docs/README.md` (index), this document, `Docs/PRDs/Database-Schema-Unifolio.md`, `Docs/API-Reference.md`, `Docs/Frontend-Architecture.md`, `Docs/Operations-and-Deployment.md`, then the PRD of the module being worked on. Decisions and their reasons: `Docs/PRDs/ADR-Technical-Stack-Decisions.md` (ADR-001 to 008) and `Docs/adr/` (ADR-009 to 025).

## 2. System at a glance

| Item | Fact | Source |
|---|---|---|
| Frontend | One React + Vite + TypeScript project that builds two single-page apps: the customer app (`index.html`) and the admin app (`admin.html`). The customer app also holds the print routes that PDF export renders | `frontend/`, ADR-001, ADR-021, ADR-019 |
| Backend | One FastAPI application (a monolith, not microservices). 413 routes in 80 router modules; 118 tables; 98 Alembic migration files (head 0099) | `backend/app/main.py`, `Docs/API-Reference.md`, `Docs/PRDs/Database-Schema-Unifolio.md` |
| Database | PostgreSQL 16 (Docker, on the VM). SQLite is for local development only. `transactions` and `nav_history` are range-partitioned by year | ADR-003, ADR-009, ADR-016 |
| Hosting | One CloudPe (LeapSwitch) VM: Docker Compose services `postgres`, `backend`, `worker`, `caddy`; HTTPS by Caddy; cron for jobs. **Staging only; no production environment exists** | ADR-009, `Docs/Operations-and-Deployment.md` |
| Object storage | S3-compatible LeapSwitch storage for backups, Vault documents and CAS files (CAS PDFs kept 30 days) | ADR-004 (amended), ADR-020 |
| E-mail | Amazon SES (OTP codes, notifications, alerts) | ADR-011 |
| Jobs | VM cron, 45 jobs run through `run-job.sh`; Admin job registry and history | ADR-017, `Docs/Background-Jobs-Reference.md` |
| Money | `Decimal` in Python, `Numeric` in the database, decimal strings in JSON. Never float | ADR-015 |
| Auth | Phone number is the account anchor, OTP sign-in, bearer session token; e-mail OTP for the e-mail identity; separate e-mail-code sign-in for admins | ADR-010, ADR-021 |

```mermaid
flowchart LR
    subgraph Client
        SPA["React SPA (Vite)"]
        ADM["Admin SPA"]
    end
    subgraph VM["LeapSwitch VM (Docker Compose)"]
        CADDY["Caddy (HTTPS, static bundles, reverse proxy)"]
        API["backend: FastAPI (uvicorn, 3 workers)"]
        WORK["worker: analytics recompute"]
        PG[("PostgreSQL 16")]
        CRON["cron to run-job.sh to Python jobs"]
        CHROME["headless Chromium (PDF export, inside backend image)"]
    end
    subgraph Ext["Outside services"]
        OBJ[("S3-compatible object storage")]
        SES["Amazon SES"]
        SRC["Reference data sources: AMFI, NSE, mfapi.in, RBI, AMC sites, GDELT"]
    end
    SPA --> CADDY
    ADM --> CADDY
    CADDY --> API
    API --> PG
    API --> WORK
    WORK --> PG
    API --> OBJ
    API --> SES
    API --> CHROME
    CHROME --> CADDY
    CRON --> API
    CRON --> PG
    CRON --> SRC
    CRON --> OBJ
```

## 3. Backend design

The backend is one FastAPI app. Business logic sits in `backend/app/services/<domain>/`, thin routers in `backend/app/api/`, SQLAlchemy models in `backend/app/models/`, Alembic migrations in `backend/alembic/versions/`, jobs in `backend/scripts/jobs/`.

| Domain package | Responsibility | PRD |
|---|---|---|
| `services/auth` | Phone/e-mail identities, OTP, sessions, request guard, head-of-family changes | PRD-02, PRD-05, ADR-010, ADR-007 |
| `services/import_` | CAS upload, `casparser` parsing, scheme matching and enrichment, member detection, confirm, PAN claims | PRD-01 |
| `services/dashboard` | FIFO holdings engine, allocation, SIPs, cash flow, snapshots, family aggregation, distributor comparison | PRD-03 |
| `services/analytics` | XIRR, category ranking, benchmark comparison, TER, look-through, stored analytics sections | PRD-04, ADR-014 |
| `services/home`, `services/networth`, `services/fund_page`, `services/search` | Home, net worth, individual fund page, global search | PRD-06, PRD-18 |
| `services/explore`, `services/metrics` | Explore module and precomputed fund metrics; debt classifier | PRD-09, PRD-10, ADR-024, ADR-025 |
| `services/assets`, `gold`, `metals`, `real_estate`, `places` | Non-MF assets: Gold and Real Estate | PRD-07, PRD-08, ADR-008 |
| `services/vault`, `stored_objects` | Vault documents, statement requests, encryption, object storage | PRD-12, ADR-020 |
| `services/tax` | Capital gains, tax profiles and rules | PRD-13 |
| `services/journal` | Notes, links, attachments, portfolio events | PRD-14 |
| `services/notifications`, `contacts`, `folio_health`, `freshness`, `events` | Reminders, notifications, folio facts and health, contact directory | PRD-17 |
| `services/export`, `reports` | PDF export (headless Chromium) and report payloads | ADR-019 |
| `services/admin`, `settings`, `ops`, `source_watch` | Admin console services, runtime settings and flags, job catalogue, source checks | ADR-021, ADR-022, ADR-023 |
| `services/news`, `legal` | News ingestion (off until enabled), consent text and legal documents | ADR-013 |

Cross-cutting rules:
- **Reference data is separate from user data.** Reference tables (schemes, NAV, TER, AAUM, benchmarks, holdings, stocks, rates) have no user key and are shared by all users.
- **Stored analytics.** Heavy analytics results are computed off the request and stored per user and scope in `analytics_sections`; requests read the stored result. The `worker` container runs recomputes (ADR-014).
- **Time.** "Now" comes from `get_now_ist`/`today_ist` dependencies so tests can pin it.
- **Blocking work.** Commits inside `async` handlers go through `commit_off_loop` (a thread) so one worker never freezes the event loop.
- **Settings.** Environment variables for secrets and infrastructure; runtime settings and feature flags with effective dates in `app_settings` and `feature_flags`, editable from the admin console (ADR-022). Full list: `Docs/Configuration-Reference.md`.

## 4. Frontend design

React + Vite + TypeScript, one SPA with feature folders under `frontend/src/features/` (analytics, auth, contacts, dashboard, explore, export, folio-health, gold, history, home, import, individual-fund, journal, legal, mutual-funds, notifications, planning, portfolio, profile, real-estate, scenarios, site-banner and others), a navigation `shell/`, a responsive `mobile/` layer, `print/` routes used by PDF export, and the separate admin SPA in `src/admin/`. Detail: `Docs/Frontend-Architecture.md`. Visual identity: `Docs/PRDs/Design-Schema-Unifolio.md` and the owner's mockup PDFs.

## 5. Data

118 tables across 32 model modules. See `Docs/PRDs/Database-Schema-Unifolio.md` (Part C is the full catalogue). Schema changes are Alembic migrations only; never edit a deployed schema by hand.

## 6. API

413 routes. Catalogue with method, path, handler and auth: `Docs/API-Reference.md`. Member routes use a bearer token; admin routes use an admin session; 16 routes are public or token-authenticated.

## 7. Key flows

| Flow | Summary | Detail |
|---|---|---|
| Sign-up and sign-in | Phone OTP creates or finds the account; e-mail OTP for the e-mail identity; consent records are written append-only before upload | PRD-05, ADR-010, ADR-013 |
| CAS import | Upload (PDF + password) to parse to member detection and PAN check to review summary to confirm to dedupe-constrained insert to stored analytics recompute | PRD-01, ADR-012 |
| Holdings and dashboards | Read paths over folios and transactions with the FIFO engine and latest NAV | PRD-03, PRD-18 |
| Analytics | Stored sections per scope, refreshed after import or on schedule | PRD-04, ADR-014 |
| PDF export | Frontend asks for an export job; the backend opens the print bundle in headless Chromium with a signed pass token and stores the PDF | ADR-019 |
| Vault | Upload or mail-in; encrypted at rest; statement requests to CAMS/KFintech | PRD-12, ADR-020 |
| Reference refresh | Cron jobs pull AMFI, NSE and other sources; each run is recorded in `job_executions` | Background-Jobs-Reference |

## 8. External integrations

Hosts, jobs that use them and known access problems are in `Docs/Background-Jobs-Reference.md` section 4. Summary: AMFI (NAV, TER, AAUM, market cap, ARN directory), mfapi.in, NSE and BSE files, RBI (T-bill and SGB notices), AMC factsheets and disclosures (about 50 hosts), GDELT news (off by default), SEBI/IRDAI registers, Amazon SES, CloudPe object storage, CAMS/KFintech mail-back (Vault statement requests). Sourcing policy: ADR-023. The MF Central client exists behind a flag and quota; whether it is live is unverified.

## 9. Deployment and operations

Single-VM Docker Compose, Caddy, cron, release tags (`*-rc`) and manual Alembic migration before deploy: see `Docs/Operations-and-Deployment.md` and `deploy/leapswitch/README.md`. The AWS Terraform in `infra/` is the earlier staging path and is historical.

## 10. Non-functional requirements (as built)

| Area | As built |
|---|---|
| Security | Bearer sessions with expiry; auth request guard (rate limits, 429); PAN encrypted (AES-256-GCM) with HMAC lookup; Vault documents encrypted; admin console with e-mail-code sign-in, lockouts and a tamper-evident audit log; consent records append-only |
| Privacy | Account deletion flow with survey; privacy-request handling in the admin console; DPDP audit in `Docs/orchestration/2026-10-16-security-and-dpdp-compliance-audit.md` |
| Performance | Stored analytics, precomputed Explore metrics, partitioned large tables, 3 uvicorn workers, a separate recompute worker (3 GB, 3 slots) |
| Reliability | Nightly backup job to object storage; restore test outcome not recorded (see Operations section 8) |
| Observability | Admin job history and "missed" detection, disk and memory check scripts, SES feedback events |
| Accessibility and UI | Mobile-responsive layer in the web app; fidelity gate against mockups (see Testing Strategy) |

## 11. Testing

See `Docs/Testing-Strategy.md`: pytest (fast and Postgres-only markers), synthetic CAS gates, vitest, guard tests, fidelity checks, QA rounds. CI runs backend jobs only; the Postgres-only tests skip in CI because `TEST_DATABASE_URL` is not passed (known gap).

## 12. Risks and open items

| Risk | Note |
|---|---|
| No production environment, no restore test on record | Operations section 8 and 12 |
| Yearly partitions beyond 2028 do not exist | ADR-016; add a migration before 1 Jan 2029 |
| Reference sources that block cloud IPs or change layout | Source watch and job alerts; fund-manager factsheet access gaps are the biggest (see `session.md`) |
| CI does not run Postgres-only tests or front-end tests | Testing Strategy, known gaps |
| Stale AWS-era comments in `backend/app/config.py` and `main.py` | Listed in `Docs/doc-refresh/L3-config-notes.md` |
