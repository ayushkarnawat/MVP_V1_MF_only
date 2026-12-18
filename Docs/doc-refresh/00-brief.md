# Documentation refresh, 2026-12-18: common brief for every lane

Goal: every document in this repository describes the system AS IT IS BUILT today, at industry level
(accurate, complete, navigable, consistent, no stale claims), so a new engineering team can rely on it.

## Ground truth
- **Code truth** = branch `release/qa-fixes-2`, tag `qa-fixes-rc2`, commit `36a7d8f1` (17 Dec 2026), Alembic head **0099**.
  Read it, read-only, at `C:/Users/Dell/lanes/unifolio-q2-rel` (backend/, frontend/, deploy/, infra/, scripts).
  NEVER edit anything in that folder. Never run git commands that change state anywhere. No commit, no push, no stash.
- **Write documents here**: `C:/Users/Dell/Desktop/MVP v1/wt/docs` (branch `leapswitch-redesign`). Its own code folders
  are STALE (Alembic 0054); do not read code from here. Its docs are the newest docs, but some docs exist only in
  the code-truth folder (read them there when relevant: e.g. `Docs/orchestration`, `Docs/superpowers`).
- Other sources of truth, in order of trust: the code > migrations > tests > `decisions.md`/`log.md`/`session.md`
  (history, in this folder) > older PRDs/specs (may be wrong). Where code and a document disagree, the code wins,
  and you record the disagreement.
- Never trust a number, name, count or status from an old doc: re-derive from code (e.g. count routes, list tables).

## Rules
1. Update documents IN PLACE where they are living reference docs. Keep useful history, but make the top of each
   document state its status: `Status: Current / Superseded by X / Historical`, `Last verified against code: 2026-12-18
   (36a7d8f1, Alembic 0099)`. Do not silently delete content that holds a still-valid decision rationale: fix or
   move it. Delete nothing at all (no file deletions); mark obsolete files `Status: Historical` with a pointer.
2. Append-only history files (`log.md`, dated plans/specs/handoffs/orchestration records, `delegation-log.md`) are
   NOT rewritten. Never edit files under `Docs/orchestration/` except where your lane says so.
3. Write what IS, plus an honest "Not built / deferred" list and an "Open questions" list. Never invent behaviour.
   If you cannot verify a claim in code, say "unverified" or leave it out.
4. CLAUDE.md working style: when a PRD, ADR or the schema conflicts with the code or with each other, do not resolve it
   silently: fix the document to match the code AND log the conflict in your lane report.
5. Money is `Decimal`; no floats (state it where relevant). Stack facts must match code (e.g. hosting is the
   LeapSwitch VM with Caddy, not AWS ECS, if that is what the code and deploy/ show; AWS Terraform in infra/ is the
   earlier staging path: verify and label each accurately).
6. Do NOT mention any plan to hire an agency, outsource, or build a mobile app anywhere (the existing `frontend/src/mobile`
   code is a responsive/mobile web layer: describe only what the code does). Do not write handoff-to-agency material:
   that is a later step.
7. Do not include secrets, real personal data, real PANs, emails of customers. Server hostnames already in docs are fine.
8. Style: plain English, short sentences, tables for catalogues, headings that match a table of contents. Every
   PRD gets: Purpose, Users, Scope (built) , Out of scope / deferred, User flows, Functional requirements, Business rules,
   Data (tables/APIs), Edge cases, Non-functional notes, Code map (paths), Test coverage pointers, Open questions.
   Cite code paths in backticks (e.g. `backend/app/api/vault.py`).
9. Own ONLY your lane's files (listed in your prompt). Link to other lanes' documents using the registry below.
   If you find a needed change in someone else's file, put it in your lane report, not in the file.
10. Finish with a lane report at `Docs/doc-refresh/<lane-id>-report.md`: files changed/created (one line each),
    code-vs-doc conflicts found, open questions for the owner, things you could not verify, anything stale you
    noticed outside your files. Then reply with a SHORT summary (under 200 words).

## Document registry (so links agree across lanes)
| Doc | Path | Lane |
|---|---|---|
| Documentation index | `Docs/README.md` | L1 |
| Product overview and module map | `Docs/PRDs/PRD-00-Product-Overview.md` | L1 |
| Glossary | `Docs/Glossary.md` | L1 |
| Database schema | `Docs/PRDs/Database-Schema-Unifolio.md` | L2 |
| TDD (architecture) | `Docs/PRDs/TDD-Unifolio.md` | L3 |
| API reference | `Docs/API-Reference.md` | L3 |
| Background jobs reference | `Docs/Background-Jobs-Reference.md` | L3 |
| Configuration and environment reference | `Docs/Configuration-Reference.md` | L3 |
| ADRs | `Docs/PRDs/ADR-Technical-Stack-Decisions.md` | L4 |
| PRD-01 CAS import, PRD-02 onboarding, PRD-05 auth | `Docs/PRDs/PRD-01*, PRD-02*, PRD-05*` | L5a |
| PRD-03 holdings dashboard, PRD-04 analytics, PRD-06 MF page | `Docs/PRDs/PRD-03*, PRD-04*, PRD-06*` | L5b |
| PRD-11 Fund Scorer V2 | `Docs/PRDs/PRD-11-Fund-Scorer-V2.md` | L5b |
| PRD-07 Gold, PRD-08 Real estate | `Docs/gold-real-estate/prds/` | L6a |
| PRD-09 Explore, PRD-10 Debt Explorer | `Docs/PRDs/PRD-09-Explore.md`, `PRD-10-Debt-Explorer.md` | L6a |
| PRD-12 Vault, 13 Tax, 14 Journal, 15 Admin console, 16 Export and reports | `Docs/PRDs/PRD-12..16-*.md` | L6b |
| PRD-17 Reminders/notifications/folio health/contacts, 18 Home and net worth, 19 Navigation shell, 20 Profile and household, 21 Planning (scenarios, what-if) | `Docs/PRDs/PRD-17..21-*.md` | L6c |
| App flow, design brief, design schema, frontend architecture | `Docs/PRDs/App-Flow-Unifolio.md`, `Design-*`, `Docs/Frontend-Architecture.md` | L7 |
| Infrastructure, deployment, operations, testing strategy | `Docs/Operations-and-Deployment.md`, `Docs/Testing-Strategy.md`, `deploy/leapswitch/README.md` | L8 |
| Deferred features, session state, agent docs | `DEFERRED_FEATURES.md`, `session.md`, `Docs/agents/` | L8 |
