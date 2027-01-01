# CLAUDE.md — Unifolio

## What this project is

Unifolio is a mutual fund portfolio tracking and wealth-management platform for the
Indian market. The web app is built (mutual funds, Explore, Debt Explorer, Gold, Real Estate, Vault,
Tax, Journal, reminders, admin console) and runs on one staging environment; there is no production
environment yet. Module map: `Docs/PRDs/PRD-00-Product-Overview.md`.

Setup commands, doc read-order, non-negotiables, and architecture: see `AGENTS.md` —
that file is the single source of truth for both Claude Code and Codex, read it first,
every session, before this one. Don't re-add any of that content here; edit `AGENTS.md`
and let this file point to it, so nothing drifts out of sync between agents.

## Working style

- Ask before assuming on anything the docs mark as an open question or "needs your
  input" — check `/Docs` for unresolved items before guessing.
- When a PRD, ADR, or the schema seems to conflict with what you're about to build, stop
  and say so — don't silently resolve the conflict in either direction.
- Explain non-obvious decisions inline as code comments where the *why* isn't in the
  docs (e.g., a specific edge case handled a specific way) — don't restate what's already
  in `/Docs`.

## Skill Observation

At the start of any task-oriented session — any interaction where you will
use tools and produce deliverables — invoke the task-observer skill before
beginning work. This ensures skill improvement opportunities are captured
throughout the session.

When loading any skill, check the observation log for OPEN observations
tagged to that skill. Apply their insights to the current work, even if
the skill file hasn't been updated yet. This enables immediate application
of observations before they're permanently integrated during the weekly
review.

## Model Orchestration

When delegating non-trivial implementation, refactor, boilerplate, or
research/lookup work — or dispatching parallelizable independent
subtasks that would otherwise mean multiple Claude subagents — invoke
the model-orchestration skill first. It governs the Claude
(orchestrator) / Codex (default worker) split, the mandatory per-task
handoff doc, and the mandatory adversarial-review gate before any
Codex-implemented change is considered done. Full design:
`Docs/superpowers/specs/2026-08-12-model-orchestration-skill-design.md`.

## Agent skills

### Issue tracker

GitHub Issues on `ayushkarnawat/MVP_V1_MF_only`, via the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Domain docs

Not the generic `CONTEXT.md`/`docs/adr/` layout — points at this repo's existing `/Docs`
system (schema, TDD, ADRs, PRDs, dated specs under `Docs/superpowers/`, `session.md`)
instead. See `docs/agents/domain.md`.

## Session State

*(Pointer only. Updated 2027-01-02. Do not append session narrative here: it drifts. Current status lives in
`session.md` (overwritten each session). Permanent history: `log.md` (append-only), `decisions.md`
(product and technical decisions), `backend.md` and `database.md` (backend and schema changes),
`Docs/orchestration/` (dated plans, handoffs, deploy guides and records) and `DEFERRED_FEATURES.md`.
Older dated paragraphs that used to be here (Sept to Dec 2026) are in the git history of this file and in `log.md`.)*

**Where things stand (2 Jan 2027):** the web app is feature complete for the current scope and deployed to the one
staging environment (LeapSwitch VM, `ls-redesign.unifolio.in`, admin at `admin.unifolio.in`) at tag `lt-sips-rr-rc1`
(`27b3e3a5`, Alembic 0104). QA round 4 is under way. Mira (the AI helper) is built
and switched off; tag `mira-rc1` (Alembic 0111) waits for the manager's deploy. Since 21 Dec 2026 `leapswitch-redesign` is the one working line
(branch rule in `AGENTS.md`). Details: `session.md`.

**⚠ PRIORITY 1 — status not confirmed since the 10 Nov 2026 06:00 IST run date passed (outcome of that `fund-managers-monthly` run is not recorded in this checkout; ask the owner before calling it open or closed):** fund-manager factsheet access gaps. 10 fund houses (689 live funds) need a monthly hand import and 5 (33 funds) have no factsheet; no alert exists for a skipped month; AWS-blocking of the 40 "automatic" ones is only partly answered (the 28 Oct run from the LeapSwitch VM processed 34 of 40; HDFC 403 and JM 406 still blocked); HDFC's passive file is untested; the long-term fix (ask AMCs / license vendor data) is undecided. **When asked what's left, start here:** `DEFERRED_FEATURES.md`'s top section (to-do list in order) and `Docs/orchestration/subproject1-execution/a04-factsheet-access-gaps.html`.


Knowledge graph (`.ua/knowledge-graph.json`) is stale; re-run `/understand` (incremental) before trusting it.
