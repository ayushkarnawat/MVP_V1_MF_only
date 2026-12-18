# Unifolio documentation index

**Status:** Current. **Last verified against code:** 2026-12-18 (`36a7d8f1`, tag `qa-fixes-rc2`, Alembic head `0099`).

This is the front door to every document in the repository. It tells you what each document family is,
which document wins when two disagree, and in what order a new engineer should read them.

Paths are relative to the repository root unless they start with `Docs/` (which is the `Docs` folder at the root).

---

## 1. How to read, in order (new engineer)

| Step | Read | Why | Time |
|---|---|---|---|
| 1 | `README.md` | What the product is, the stack, the repo layout, how to run it | 10 min |
| 2 | `Docs/PRDs/PRD-00-Product-Overview.md` | The whole product: modules, status, principles, release history | 20 min |
| 3 | `Docs/Glossary.md` | The vocabulary (CAS, folio, lot, XIRR, Head of Family, Vault, GRE) | 15 min |
| 4 | `Docs/PRDs/TDD-Unifolio.md` | Architecture: services, data flow, integrations | 30 min |
| 5 | `Docs/PRDs/Database-Schema-Unifolio.md` | Tables, keys, partitioning, reference vs user data | 30 min |
| 6 | `Docs/PRDs/ADR-Technical-Stack-Decisions.md` | Why the stack is what it is; decisions not to relitigate | 20 min |
| 7 | The PRD for the module you will touch (section 3 below) | Requirements, rules, edge cases, code map | 20 min each |
| 8 | `Docs/Operations-and-Deployment.md` and `deploy/leapswitch/README.md` | How the system is hosted, deployed, scheduled and monitored | 30 min |
| 9 | `Docs/Testing-Strategy.md` | How to run and write tests; what the gates are | 15 min |
| 10 | `session.md`, then `DEFERRED_FEATURES.md` | What is in flight and what is knowingly not built | 15 min |

Working with an AI coding agent? `AGENTS.md` is the single set of agent instructions (read order, commands,
non-negotiables). `CLAUDE.md` points at it.

---

## 2. Which document is authoritative (when two disagree)

Trust, from highest to lowest:

1. **The code** at the tagged commit (`backend/`, `frontend/`, `deploy/`, `infra/`).
2. **Alembic migrations** (`backend/alembic/versions/`, 0001 to 0099): the real schema.
3. **Tests** (`backend/tests/`, `frontend/src/**/*.test.ts(x)`): the executable rules.
4. **Living reference docs** refreshed against code (table in section 3). These are meant to equal the code.
5. **History files** (`decisions.md`, `log.md`, `session.md`, dated plans, specs and orchestration records): they
   explain *why* and *when*. They are never rewritten; a later entry supersedes an earlier one.
6. **Older PRDs, specs and analysis documents** marked Historical or Superseded.

| Question | Authoritative document |
|---|---|
| What does the product do, per module? | `Docs/PRDs/PRD-00-Product-Overview.md`, then the module PRD |
| What are the exact requirements of one module? | The module PRD (section 3 table) |
| What tables and columns exist? | `Docs/PRDs/Database-Schema-Unifolio.md` (and the migrations) |
| What endpoints exist? | `Docs/API-Reference.md` |
| What background jobs run, when? | `Docs/Background-Jobs-Reference.md` and `deploy/leapswitch/crontab.leapswitch` |
| What environment variables and flags exist? | `Docs/Configuration-Reference.md` and `backend/app/config.py` |
| Why was a technology or design chosen? | `Docs/PRDs/ADR-Technical-Stack-Decisions.md`, then `decisions.md` |
| What changed and when? | `log.md` (append-only), `decisions.md`, git tags (PRD-00 section 8) |
| What is the state right now? | `session.md` (overwritten each session) |
| What is deliberately not built? | `DEFERRED_FEATURES.md` and each PRD's "Out of scope" |
| How is it hosted and deployed? | `Docs/Operations-and-Deployment.md`, `deploy/leapswitch/README.md`, the dated deploy guides |
| What does a term mean? | `Docs/Glossary.md` |
| How should it look? | `Docs/PRDs/Design-Brief-Unifolio-updated.md`, `Design-Schema-Unifolio.md`, `frontend/src/styles/tokens.css` |
| How does the front end work? | `Docs/Frontend-Architecture.md` |

Where a living doc and the code disagree, the code wins and the disagreement is a documentation bug: fix the doc.

---

## 3. Living reference documents (kept equal to the code)

### 3.1 Product

| Document | Path | What it is |
|---|---|---|
| Product overview and module map | `Docs/PRDs/PRD-00-Product-Overview.md` | Vision, personas, every module and its status, principles, release history |
| Glossary | `Docs/Glossary.md` | Domain and system terms |
| Product context (design/brand strategy) | `PRODUCT.md` | Users, purpose, positioning, brand commitments, principles |

### 3.2 Module PRDs

| PRD | Path | Module |
|---|---|---|
| PRD-01 | `Docs/PRDs/PRD-01-CAS-Parser-v2.md` | CAS import (CAMS, KFintech, MF Central) |
| PRD-02 | `Docs/PRDs/PRD-02-Signup-Onboarding.md` | Sign-up and onboarding |
| PRD-03 | `Docs/PRDs/PRD-03-Main-Dashboard.md` | Mutual fund holdings dashboard |
| PRD-04 | `Docs/PRDs/PRD-04-MF-Analytics-Dashboard.md` | Mutual fund analytics |
| PRD-05 | `Docs/PRDs/PRD-05-Auth-Flow-Redesign.md` | Authentication (phone OTP, email OTP, Google) |
| PRD-06 | `Docs/PRDs/PRD-06-Mutual-Funds-Page-Redesign.md` | Mutual Funds page redesign |
| PRD-07 | `Docs/gold-real-estate/prds/PRD-07-Gold-Tracker.md` | Gold |
| PRD-08 | `Docs/gold-real-estate/prds/PRD-08-Real-Estate-Tracker.md` | Real estate |
| PRD-09 | `Docs/PRDs/PRD-09-Explore.md` | Explore (mutual fund research) |
| PRD-10 | `Docs/PRDs/PRD-10-Debt-Explorer.md` | Debt funds in Explore and Planning |
| PRD-11 | `Docs/PRDs/PRD-11-Fund-Scorer-V2.md` | Fund Scorer V2 |
| PRD-12 | `Docs/PRDs/PRD-12-*.md` | Vault |
| PRD-13 | `Docs/PRDs/PRD-13-*.md` | Tax and gains |
| PRD-14 | `Docs/PRDs/PRD-14-*.md` | Journal |
| PRD-15 | `Docs/PRDs/PRD-15-Admin-Console.md` | Admin console |
| PRD-16 | `Docs/PRDs/PRD-16-Export-and-Reports.md` | Export and reports |
| PRD-17 | `Docs/PRDs/PRD-17-*.md` | Reminders, notifications, folio health, contacts |
| PRD-18 | `Docs/PRDs/PRD-18-*.md` | Home and net worth |
| PRD-19 | `Docs/PRDs/PRD-19-Navigation-Shell.md` | Navigation shell |
| PRD-20 | `Docs/PRDs/PRD-20-Profile-and-Household.md` | Profile and household |
| PRD-21 | `Docs/PRDs/PRD-21-Planning.md` | Planning (scenarios, what-if) |

The `*` stands for the descriptive part of the file name; list `Docs/PRDs/` to see it.
Supporting CAS documents: `Docs/PRDs/Updated-CAS-PRD.md` and `Docs/PRDs/Updated-CAS-App-Flow.md` (the CAS import
lifecycle and its screens). Early page-level PRD drafts dated 2026-10-23 sit in `Docs/PRDs/2026-10-23-*-prd.md`
(home, individual fund, planning scenarios, profile, shell); the numbered PRDs above supersede them.
`Docs/PRD-03-Main-Dashboard.md` and `Docs/PRD-04-MF-Analytics-Dashboard.md` (directly under `Docs/`) are older
copies: the copies under `Docs/PRDs/` are the ones to use.

### 3.3 Engineering reference

| Document | Path | What it is |
|---|---|---|
| Architecture (TDD) | `Docs/PRDs/TDD-Unifolio.md` | Services, request flow, integrations, jobs |
| Database schema | `Docs/PRDs/Database-Schema-Unifolio.md` | Every table, with migration history |
| ADRs | `Docs/PRDs/ADR-Technical-Stack-Decisions.md` | Accepted and proposed architecture decisions (ADR-001 to ADR-008) |
| API reference | `Docs/API-Reference.md` | Every HTTP route, grouped by router |
| Background jobs | `Docs/Background-Jobs-Reference.md` | Every scheduled job: schedule, purpose, owner |
| Configuration | `Docs/Configuration-Reference.md` | Environment variables, feature flags, admin settings |
| Frontend architecture | `Docs/Frontend-Architecture.md` | Shell, route registry, features, print route, admin app |
| App flow | `Docs/PRDs/App-Flow-Unifolio.md` | Screen-to-screen navigation |
| Design brief and schema | `Docs/PRDs/Design-Brief-Unifolio-updated.md`, `Docs/PRDs/Design-Schema-Unifolio.md` | Visual direction and tokens |
| Operations and deployment | `Docs/Operations-and-Deployment.md` | Hosting, deploy, rollback, backups, monitoring |
| Testing strategy | `Docs/Testing-Strategy.md` | Suites, markers, gates, how to run |
| LeapSwitch deploy kit | `deploy/leapswitch/README.md` | The staging stack's own README |
| Migration plan, SQLite to Postgres | `Docs/PRDs/Migration-Plan-SQLite-to-Postgres.md` | Completed history of the move to Postgres |

### 3.4 Agent and project-management files (repo root)

| File | Role | Edited how |
|---|---|---|
| `AGENTS.md` | Single instruction file for coding agents | Edited in place |
| `CLAUDE.md` | Claude Code working style; points at `AGENTS.md` | Edited in place |
| `session.md` | Current state, overwritten each session | Overwritten |
| `log.md` | Session-by-session permanent record | Append-only |
| `decisions.md` | Product and technical decisions, dated | Append-only |
| `backend.md`, `database.md` | Back-end and schema change records | Append-only |
| `DEFERRED_FEATURES.md` | Features knowingly not built, open items | Edited in place |
| `Docs/agents/` | Issue tracker and domain-doc pointers for agents | Edited in place |

---

## 4. History and planning documents (read for context, not for truth)

| Family | Location | Contents | Status |
|---|---|---|---|
| Plans | `Docs/superpowers/plans/` | Dated implementation plans (about 139 files) | Historical once executed |
| Specs | `Docs/superpowers/specs/` | Dated design specs (about 34 files), including the PAN/CAS attribution design | Historical; the spec's decision still stands unless `decisions.md` says otherwise |
| Orchestration | `Docs/orchestration/` | Handoffs, lane boards, staging deploy guides and records, QA reports, relay prompts (about 980 files) | Append-only history. The latest deploy record and QA report show what ran on staging |
| Standing lessons for deploys | `Docs/orchestration/deploy-guide-standing-lessons.md` | Lessons every deploy guide must carry | Current; appended after each deploy |
| UI redesign decisions register | `Docs/orchestration/ui-redesign-decisions-register.md` | Decisions C1 to C183 and L-items for the UI redesign | Historical register |
| Gold and Real Estate program | `Docs/gold-real-estate/` | Program scope, plan, specs, three review reports, research, outreach | `PROGRAM-SCOPE.md` and the PRDs are current; the rest is history |
| Scorer V2 | `Docs/Scorer-V2/` | Spec, decisions O1 to O10, resolutions, build plans | Decisions are final; `00-RESUME-HERE.md` is the entry |
| Scorer V1 methodology | `Docs/Scorer-Methodology-Unifolio.md` | The retired V1 scorer's method | Historical (V1 retired by migration 0085 and 0097) |
| Analytics specs | `Docs/analytics/` | Sub-project 1 and 2 specs (fund manager, ranking, scenario simulator, look-through) | Historical specs; behaviour is in PRD-04 and the code |
| Investigations | `Docs/investigations/` | Dated bug and design investigations | Historical |
| AWS readiness | `AWS Readiness/` | Go-live audit of the AWS path | Historical: AWS was the first staging path; staging now runs on LeapSwitch (see Operations) |
| Infrastructure as code | `infra/` | Terraform for the AWS staging stack | Kept, not the live path; see `Docs/Operations-and-Deployment.md` |
| Intern and competitor material | `Docs/Intern/`, `Docs/Competitor Analysis/`, `Docs/mprofit-case-study.md.pdf` | Onboarding packs and market research | Historical |
| Brand and mockups | `Docs/brand/`, `Logo/`, `Docs/*.pdf`, `Web app UI mockups MFs.pdf`, `Mobile UI Inspo/`, `Onboarding Illustrations/`, `App Flow References/` | Source design assets and reference screenshots | Reference only; tokens in code win |
| External API references | `Docs/MF Central API.pdf`, `Docs/MF Engine V2 API Docs.pdf`, `Docs/749204247-MFCentral-*.txt`, `Docs/900967534-cas-summary-5.txt`, `CAS Parsers/` | Third-party API documents and the CAS parser prototype | Reference |
| CAS test data | `Docs/CAS Files/synthetic/` | Synthetic CAS PDFs, generators, truth files (fictitious people) | Current test fixtures |
| Doc-refresh working files | `Docs/doc-refresh/` | The 2026-12-18 documentation refresh brief and lane reports | Working record of this refresh |

Individual older documents may carry a `Status:` line at the top. If a document has none and is dated before
December 2026, treat it as history and check the living reference for the current behaviour.

---

## 5. Conventions every living document follows

- Top of file: `Status: Current / Superseded by X / Historical` and `Last verified against code: <date> (<commit>, Alembic <head>)`.
- Money, units and NAV are `Decimal` in Python and decimal strings over the wire. A `float` in the money path is a bug.
- Code paths are written in backticks, relative to the repository root.
- Each PRD has: Purpose, Users, Scope (built), Out of scope / deferred, User flows, Functional requirements,
  Business rules, Data (tables and APIs), Edge cases, Non-functional notes, Code map, Test coverage pointers,
  Open questions.
- A document that cannot verify a claim in code says "unverified" instead of guessing.
- History files are never rewritten; corrections are new dated entries.

## 6. Known gaps in the documentation set

- No production deployment exists yet; every environment statement describes staging (LeapSwitch VM) or local development.
- `Docs/Frontend-Architecture.md`, `Docs/API-Reference.md`, `Docs/Background-Jobs-Reference.md`,
  `Docs/Configuration-Reference.md`, `Docs/Operations-and-Deployment.md` and `Docs/Testing-Strategy.md` are produced
  by the same refresh as this index; if one is missing from your checkout, the refresh lane that owns it has not landed yet.
- The knowledge graph under `.ua/` is generated and was not regenerated in this refresh.
