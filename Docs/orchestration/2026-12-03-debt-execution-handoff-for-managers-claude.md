# Debt funds program: handoff to the manager's Claude (orchestrator)

**Date:** 3 Dec 2026. **From:** the planning Claude (owner's account). **To:** the manager's Claude, who becomes the **orchestrator** for the debt funds program. Branch `leapswitch-redesign`, planning commit `bbb89a1d`. Read this file, then act. Nothing in the debt program is built yet.

## What you are taking over

The **debt funds program**: make debt and debt-like funds as accurate as equity funds in Unifolio (one classifier, bond data from public files, debt screens, yardsticks and risk numbers, scenarios, special cases). It is fully planned and all 44 product questions are decided. You run the build with the same strategy as M1 to M4 and the MF program: **you orchestrate; Codex builds the back end and the front-end foundation and red tests; Antigravity builds the front-end UI from your packets.** You never delegate design, interfaces, merges or reviews. You do not write product code yourself except as the last fallback (below).

## Read first, in this order (all under `Docs/`)

1. `AGENTS.md` and `CLAUDE.md` (project rules; CLAUDE.md says to invoke the `task-observer` and `model-orchestration` skills for task sessions and delegation).
2. `superpowers/plans/2026-12-02-debt-funds-master-plan.md` (index, decisions table, ownership of shared files, lanes, merge order, gates, deploy). It is your program map.
3. The phase plan you are about to run, from `superpowers/plans/`: `2026-12-02-debt-p0-classifier-plan.md` first. Then P1 data capture, P2 screens, P3 yardsticks and risk, P4 scenarios, P5 special cases and tax class (same folder, same date prefix, names `debt-pN-...`).
4. The spec: `orchestration/2026-11-28-debt-funds-plan.html` v3 (section 16 lists the 44 decisions; the page wins over any plan's prose).
5. `orchestration/wave-common-rules.md`, `ui-common-rules-codex.md`, `ui-common-rules-antigravity.md`, `.claude/skills/model-orchestration/` (handoff template), and the MF packet standard `superpowers/plans/2026-12-01-mf-antigravity-packet-standard.md` (your Antigravity packets follow it, with the debt mockups).
6. Do not edit any MF plan, MF script or MF mockup file. The MF program is a separate stream (see below).

## State

- **Planned and committed:** master plan, P0 to P5, the debt mockup extractor (`orchestration/debt-mockups/extract.mjs`, `manifest.json`; 19 states in 6 sets; generated folders are git-ignored and you regenerate them in master Task M0).
- **Decided (2 Dec):** all 44 questions. 42 took the recommended option; Q28 was left to the planner (done); **Q29: the product owner signs off the finance items** (Q15, Q18, Q21, Q23, spec section 10); the CA is only the Reviewer role in the Admin panel.
- **Not started:** every task. No lanes exist, no branches cut, no migration written.
- **Order:** P0 first. P1 after P0. P3 can start beside P1 once its gates hold. P2 waits for P1 plus one monthly data run (Q8). P4 and P5 wait for their gates (P1 data; MF P2-a merged and the finance sign-off). One combined debt release (Q1).

## The MF program runs in parallel (do not disturb it)

MF new features are being built by another session with its own lane board: `orchestration/mf-codex-queue.md` (live) and `superpowers/plans/2026-12-01-mf-owner-decisions.md`. Its migration ledger is `orchestration/mf-migration-ledger.md`; **your migrations take numbers from it at merge** (Q41). Debt depends on MF in two places: **P3 needs the MF Admin job registry and settings readers merged; P5 needs MF P2-a (the `tds` type, `tax_class_for`, tax lots).** Check their state in the MF queue before starting those plans. Ask the manager whether MF execution also transfers to you; this handoff assumes it does not.

## Your first actions

1. `git fetch`; read `git log --oneline -15`; confirm the Alembic head against the MF ledger.
2. Invoke the `task-observer` skill and the `model-orchestration` skill.
3. Run **master Task M0** (extract the 19 debt mockup states) and **Task M1** (lane setup; add `wave-fe-check.sh` cases for new worktrees). Confirm each lane folder path on your machine (paths in the plans are the first laptop's; the move script is `orchestration/2026-11-23-new-laptop-lane-setup.ps1`).
4. Start **P0**: its Task 1 (AMFI fixture, yours), then write the Codex handoff for Tasks 2 and 3 using `.claude/skills/model-orchestration/references/handoff-doc-template.md`. Log each handoff in `orchestration/delegation-log.md`.
5. Write Antigravity packets only when a task starts, from the plan's task card plus the extracted reference, with the packet standard's 15 sections. The look gate (render at 1440x810, 1280x600, 1536x730, light and dark, next to the reference PNG, exact difference list) is part of done.

## Working rules you must keep (from the owner)

- **Every worker prompt starts with: worker, the project folder to open, the branch, and whether the folder is new or reused.**
- **Codex cannot run FastAPI `TestClient`, async or Postgres tests, and has no WSL.** It writes the tests, tries once, reports BLOCKED; **you run them.** No `@pytest.mark.asyncio`: use `asyncio.run(...)`. Never pass shell variables inline through `wsl.exe` (use scripts); never put `rsync --delete` in a brief. Frontend checks go through `orchestration/wave-fe-check.sh <lane> test|types|lint|build`.
- **Worker fallback when a worker hits its limit:** Antigravity with Claude Sonnet 5.5 high, then Gemini, then you inline.
- **Reviews:** adversarial review of Codex work (independent Sonnet reviewer or the owner-relayed Codex review), a Sonnet review of the front end, a whole-branch Sonnet review per plan. **Opus only for named whole-batch gates** (the finance items in P5), after telling the owner. A finding closes only when fixed test-first or accepted by the owner.
- **Never `git add -A`.** Another session has an untracked `orchestration/2026-11-21-gold-real-estate-integration-plan.md` and a pending deletion in the main checkout. Commit explicit paths only; never force-push; never push to main. Co-author trailer on commits.
- One combined deploy at the end with one guide (master Task M4); you do not deploy, the manager's deploy session does, at the owner's go. Copy never changes beyond what a plan names; the mockup wins over prose; no emojis, no "pp", no advice wording; invented data only; no PAN or token in any file.
- Keep token use low: run only the affected tests; read only the lines a task needs; one plan at a time; no large parallel agent fan-outs.

## Decisions waiting on people (each plan's "Conflicts" section has the full list)

- **P1:** `scheme_reported_valuation` has CHECK constraints that only allow `pe` and `pb`; the plan widens them (additive) and stores the origin in `method`. Year-only bond maturities ("GOI 2033") are stored as no date.
- **P3:** a second small migration (class log, band thresholds); the T-bill source is unknown until the Task 1 spike (if it cannot be read automatically, the owner picks again); the Admin "Debt files" view is not built (pipelines screens deferred 2 Dec).
- **P4:** the five hypothetical scenarios have no rate or spread numbers today; Task 0 drafts them for the product owner's sign-off; they stay off until approved. The mockup's planning note ("need sign-off") must not ship.
- **P5:** "Closed holdings" in the mockup versus the live "Sold funds" list; FMP maturity from a day count is approximate; the Home "not counted" note has no mockup; changing segregated units from zero cost needs the owner's yes because MF P2-a's golden tests change.
- **Owner tasks outside the build:** capture AMFI's data call in DevTools (Q10); ask CRISIL and NSE for licence quotes (Q11); the T-bill source spike (Q37, in P3 Task 1).
- **Sign-offs:** the product owner signs the P4 assumptions packet and the P5 finance packet before those plans merge.

## What "done" looks like

Each plan ends with its QA rows; the program ends with the single debt QA round, the P0 before and after report attached for the owner, the deploy guide (master Task M4) and the tag. If a plan and the code disagree, stop and tell the manager and owner; do not resolve it silently.
