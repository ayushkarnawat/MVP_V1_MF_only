# Scorer V2: Master Implementation Plan (9 Dec 2026)

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans (orchestrator) with the `model-orchestration` skill for every delegation. Steps use checkbox (`- [ ]`) syntax. Read this file, then only the plan for your lane: `2026-12-09-scorer-v2-backend-plan.md` (Codex) or `2026-12-09-scorer-v2-frontend-packets-plan.md` (Antigravity). Do not read the whole Scorer-V2 folder; each task names the exact section it needs.

**Goal:** Compute one monthly Unifolio Fund Score for the 11 diversified-equity categories (Direct and Regular apart, Growth only), publish it behind an owner QA hold, show it on every surface that ever showed a score, and delete V1 and the A09 leftovers in the same release.

**Architecture:** Explore already built the groundwork on `batch/x4` (metric library, `score_config`, peer rule, benchmark map, P/E tables and jobs, empty `fund_score_v2`, the score card, chip and methodology page, `explore.score_visible` off). This plan adds the pipeline that fills `fund_score_v2`, the Admin hold, the fund-level score API, the re-pointed surfaces, and the release that switches on and deletes V1.

**Tech Stack:** Python 3 / FastAPI / SQLAlchemy / Alembic / pytest (backend, Codex); React + TypeScript + Vitest (frontend, Antigravity); Postgres on the LeapSwitch VM; Admin hooks `register_setting_spec`, `JobSpec`, `register_today_provider`.

**Spec (source of truth, in this order):** `Docs/Scorer-V2/2026-12-03-scorer-v2-decisions-and-resolutions.md` (incl. section 14, 9 Dec built status) → `Docs/Scorer-V2/2026-12-01-scorer-v2-reconciliation-and-build-plan.html` (screens, "Scorers to retire") → `Docs/Scorer-V2/Unifolio_Fund_Score_v2_Developer_Specification_2026-11.pdf`. If a plan disagrees with the decisions file, stop and report; never pick one.

## Global Constraints

Every task includes these. Values are copied from the decisions file.

- Weights Median 20 / Hit 15 / Capture 25 / IR 10 / Sortino 15 / PE 10 / TER 5 = 100, asserted at import (`explore/score_config.py` already does).
- Windows: full = 84 monthly returns (85 month-ends), horizons {12: 0.20, 36: 0.40, 60: 0.40}; provisional = latest 36 months, horizons {12: 1/3, 36: 2/3}, flag PROVISIONAL, no rank. Half-life 36 months. Strict `>` for hit rate.
- Peer rule: under 6 full-history funds in (category, plan) = no score, no rank, never merge categories; 6 to 9 = score with `LOW_CONFIDENCE` ("small peer group"). The minimum is the setting `debt.peer_min_funds` (default 6) via `explore/peer_rule.py`.
- Missing component = 50 + flag `DATA_INCOMPLETE:<metric>`; weights never re-spread; over 25% missing weight = not scored (exactly 25% is scored).
- Risk-free: the dated 91-day T-bill series (`analytics/risk_free.py`); never 6.5%, never a typed rate. P/E: computed fund P/E only, 3-month averages; never the factsheet P/E. `RelPE < 0.60` keeps the score and raises `PE_DATA_CHECK`.
- Capture NULL if benchmark down-months < 12 or Up/Down capture % outside [20, 200]; TE = 0 or DD = 0 gives NULL.
- Scope: Large Cap, Large & Mid Cap, Mid Cap, Small Cap, Multi Cap, Flexi Cap, Focused, ELSS, Value, Contra, Dividend Yield. Benchmarks fixed per category (`explore/benchmarks.py`), never the factsheet benchmark. Plan type NULL or unclassified = "Not scored: plan type unknown", never pooled. IDCW holdings show the Growth twin's score.
- Bands: Excellent ≥ 80, Good ≥ 65, Average ≥ 50, Below Average ≥ 35, Weak below (`score_config.BAND_FLOORS`). Display rounds to 1 dp; stored values are unrounded.
- QA hold: a score moving more than 15 points from the last PUBLISHED row becomes HELD until the owner publishes or keeps it held. The first month has no hold.
- Copy: only the approved list (decisions section 12). Any other string is drafted in the task, listed in the task report, and goes to the owner before merge. Existing built wording is never changed.
- Nothing computes a score outside `scorer-v2-monthly`. Explore's J2 only copies a PUBLISHED row. Do not edit Admin code to add a setting or job; register it.
- Migrations: the number comes from the ledger at merge (head on `batch/x4` is 0083). Never hand-pick a number in a brief.
- Frontend: live design tokens only (`Docs/orchestration/explore-mockups/token-map.md`), never literal colours; light and dark; one-viewport fit rules of the host page unchanged.

## Review Focus

Five failure modes the spec implies; each has a test in the owning task.

1. **A rerun, or a run while a month is HELD or PUBLISHED**, must not duplicate rows, flip PUBLISHED back to DRAFT, or lose a hold (owner: SB-7).
2. **A fund with a hole in its month-end NAVs** (128 staging rows today) must drop to provisional or "Not scored", never crash the category or shift other funds' ranks (SB-2, SB-4).
3. **A category with exactly 5, 6, 9 and 10 funds** (Contra and Dividend Yield sit under 6; Multi Cap sits near 7 to 8) gets no score, a flag, a flag, and no flag (SB-2, SB-5).
4. **Switch leaks:** with `explore.score_visible` off, or before the first published month, no API, Home card, chip, PDF page or Insight may show a number or a band; after release no V1 number appears anywhere (SB-10, SB-16, SF-all).
5. **A holding whose plan or option is unknown or IDCW** (CAS vs MF Central mapping) shows the right line, never a guess and never another plan's score (SB-14, SB-10).

## Plan set and lanes

| File | Worker | Content |
|---|---|---|
| this file | Claude (orchestrator) | gates, order, review gates, release, budget rules |
| `…-backend-plan.md` | Codex (default), fallback below | tasks SB-1 to SB-17 |
| `…-frontend-packets-plan.md` | Antigravity | mockups (Claude) then cards SF-1 to SF-6, the packet standard |

Fallback order when Codex is out of usage: Antigravity Sonnet 5.5, then Gemini, then all-Claude (owner rule). Codex cannot run API `TestClient` tests (they stall); Claude runs those.

**Branches.** Integration branch `batch/sv2` cut from `leapswitch-redesign` after Explore and debt are merged (gate G1). Each task gets its own lane branch `batch/sv2-<task>` in `C:\Users\Dell\lanes\unifolio-sv2-<task>` (backend) and `ag/sv2-<card>` in `C:\Users\Dell\ag-sv2-<card>` (frontend, cloned by Claude). Claude merges lanes into `batch/sv2` with `--no-ff`, greps for conflict markers before committing, never commits a merge in a loop. Docs-only and small fixes go straight to `leapswitch-redesign`.

## Gates (Claude checks; none is a question for the owner except G0)

- [ ] **G0 (needed before SB-7 only) Owner confirms the three Phase 3 points** (decisions section 14): add `held_reason` and `published_at`; `scorer_v2/` imports the built library and config; backfills confirmed first. Defaults are proposed there; proceed on those if the owner says go.
- [ ] **G1 Base branch:** `batch/sv2` is cut from the Explore integration branch (`batch/x4` / `explore-rc`, final re-cut), which already contains the debt plan's risk-free pieces. **Nothing is deployed in between:** as with the MF new features, the debt open items and Explore, everything is built and reviewed first, then staged **once, together, by the owner's manager** (the manager's Claude runs the guide). Scorer V2 work therefore tests against the local database and fixtures only.
- [ ] **G2 Inputs (a step of the manager's staging guide, not a gate before building):** price gap repair, `valuation-monthly` and `backfill_stock_pe.py`, T-bill history, then the SB-15 input check and dry run, with a go/no-go before the first month is published. Building, review and the front end never wait on it.
- [ ] **G3 Mockups approved** by the owner (SF-0) before any Antigravity packet is sent.

## Execution order (waves)

| Wave | Tasks | Parallel? |
|---|---|---|
| 0 | SB-2, SB-3, SB-14 (Codex); SF-0 mockups (Claude); G0 | all in parallel |
| 1 | SB-4 → SB-5 (with display-only) → SB-7 (with the migration) | sequential, then **Opus review R1** |
| 2 | SB-8, SB-9, SB-10 | parallel (disjoint files) |
| 3 | SB-11, SB-12 (with PDF data), then SB-17 red tests per card as each API lands, then SF-1 to SF-5 (G3 passed) | Codex up to 5 lanes, Antigravity up to 4 |
| 4 | SB-15 (script and report built and unit-tested; run later by the manager), integration run, whole-branch review **R2** (Opus), tag `sv2-rc` | sequential |
| 5 | SB-16 + SF-6 (retire V1), integration, deploy guide (only on the owner's word), first run, switch on, QA round | SB-16 and SF-6 parallel, then sequential |

**Merged runs (19 Codex runs total):** SB-1 (migration) runs first inside SB-7's lane; SB-6 (display-only record) runs inside SB-5's lane; SB-13 (PDF payload) runs inside SB-12's lane. Each keeps its own tests and its own commit; only the handoff, the lane and the review are shared. Task ids are unchanged.

## Token budget rules (binding on the orchestrator)

The Explore planning used up a whole usage window. This plan is written so that execution does not.

1. **Write each packet or handoff just in time**, one lane at a time, from the task block here. Never draft all of them up front. Use `explore-mockups/make_packet.py` to generate the packet body from the approved mockup; Claude fills only the hand part.
2. **Read only what a task names.** Do not re-read the decisions file, the HTML page or the PDF; the task blocks carry the values. Use `git show batch/x4:<path>` for a single built file, never whole-repo greps with output.
3. **Models:** Claude orchestrator on Sonnet. Codex does all backend bodies. Haiku/Sonnet subagents for mid reviews. **Opus only at the named gates R1 (SB-4 to SB-7 formulas and persistence), R2 (whole branch before release)**, plus the SB-16 deletion list check by Sonnet. Never Opus for a single task.
4. **Test runs:** targeted tests per task; **one** full backend run and **one** full front-end run (`wave-fe-check.sh <lane> test`) per integration, in the background, never in a loop. Print counts only.
5. **Reviews cost one pass:** the adversarial review the skill requires is one Sonnet subagent given the diff and the task block only (not the conversation). Fixes go back to the same worker, not a re-review of everything.
6. **Reports:** every worker returns the changed-file list, test counts, and open questions in under 25 lines. Claude reads the report and the diff stat, not the full diff, unless a gate fails.
7. **No polling.** Background commands notify on exit. Do not schedule wake-ups to check lanes; check when a lane reports.
8. Update `Docs/orchestration/delegation-log.md` once per wave, not per task. Update `session.md` and `00-RESUME-HERE.md` once at the end of each wave.

## Review gates

- **R1 (Opus, after SB-7):** read the SB-4 to SB-7 diff against decisions section 1, the spec §5 to §8 transcription and the worked example. Checklist: weights, windows, strict `>`, tie ranks, NULL handling, 25% rule, provisional ranking against all peers on 36 months, idempotency, hold rule.
- **R2 (Opus, whole branch, before the deploy guide):** the formulas again at the integration level, the Switch-leak tests, the retirement list against the real tree, migrations, Admin actions, copy against section 12.
- **Per card (Sonnet):** the packet's fidelity gate (below, in the frontend plan) plus the one-pass diff review.

## Execution strategy (same as the MF new features, debt open items and Explore)

- Lanes in worktrees (`C:/Users/Dell/lanes/unifolio-sv2-<task>`, Antigravity folders `C:/Users/Dell/ag-sv2-<card>`); every prompt names the worker, the folder to open, the branch, and new or reuse.
- Claude orchestrates, Codex builds the backend, Antigravity builds the front end; each Codex task has a handoff doc and an adversarial review before it counts as done; Claude merges into `batch/sv2` and never commits a merge in a loop.
- Orchestrator handoff docs (`Docs/orchestration/<date>-sv2-orchestrator-handoff-N.md`) are written at each wave end or account switch, so a fresh Claude can resume; `delegation-log.md`, `decisions.md` (Lows and owner decisions), `session.md` and `00-RESUME-HERE.md` are updated once per wave.
- After Wave 4: final Opus review (R2), triage of its findings with the owner's decisions recorded, fix lanes for the accepted ones, one full backend run and one full front-end run, then the final tag `sv2-rc` on the last commit.
- **Staging is not part of the build.** When everything is done the owner tells Claude to write the staging guide; Claude then writes `Docs/orchestration/<date>-staging-deploy-guide-scorer-v2.md` (in the shape of the Explore guide: CHECK items, honest "what differed" record slots, manager prompt as the last section), commits and pushes it, and gives the owner the manager prompt as one copy-paste block for the manager's Claude. Claude does not write the guide, tag for deploy, or touch staging before that word.

## Release content (what the guide will contain, written later on the owner's word)

- Migrations; confirm backfills (G2); `scorer-v2-monthly --as-of <latest month-end>` dry run, read the sanity report, then the real run; the first month publishes without a hold; set `explore.score_visible` true; front end that reads only V2; V1 already deleted in the same build; one combined QA round (`Docs/orchestration/2026-11-19-combined-qa-checklist.md` extended with the scorer states); the stakeholder message.
- Docs updated at that time: `00-RESUME-HERE.md`, `DEFERRED_FEATURES.md`, `session.md`, `decisions.md`, the CLAUDE.md Session State pointer.
- Carried to the owner: counsel reviews band words before the commercial launch (Explore 0G O1); the optional FYI note to Pratik is not sent.

## Task index

| Id | Task | Worker | Size | Needs |
|---|---|---|---|---|
| SB-1 | Migration: `held_reason`, `published_at` on `fund_score_v2` | Codex, inside SB-7's run | S | G0 |
| SB-2 | `scorer_v2/universe.py`: eligible funds and gates | Codex | M | |
| SB-3 | `scorer_v2/inputs.py`: bulk month-end series loader | Codex | M | |
| SB-4 | `scorer_v2/pipeline.py`: full run, components, score | Codex | L | SB-2, SB-3 |
| SB-5 | Provisional run, peer flags, ranks (+ SB-6) | Codex | M | SB-4 |
| SB-6 | `display_only` record and `PE_DATA_CHECK` | Codex, inside SB-5's run | S | SB-4 |
| SB-7 | `persist.py`: idempotent write, QA hold (+ SB-1) | Codex | M | G0, SB-5 |
| SB-8 | `scorer-v2-monthly` job, `--as-of`, run summary, alert line | Codex | M | SB-7 |
| SB-9 | Admin: JobSpec, held-scores provider, publish and keep-held | Codex | M | SB-7 |
| SB-10 | Fund-level score API (fund page, held-funds list) | Codex + Claude tests | M | SB-7 |
| SB-11 | Home: chip, weak card, band-drop card | Codex | M | SB-10 |
| SB-12 | Insights: band-change line, rewire off `scorer.py` (+ SB-13) | Codex | M | SB-10 |
| SB-13 | PDF export payload: "Fund scores" rows | Codex, inside SB-12's run | S | SB-10 |
| SB-14 | CAS and MF Central scheme mapping checks | Codex | S | |
| SB-15 | Input check, dry run script, sanity report | Codex + manager | M | G2, SB-8 |
| SB-16 | Retire V1 and A09 leftovers (backend) | Codex, Sonnet list check | L | all FE cards merged |
| SB-17 | Red tests, types, fixtures per frontend card | Codex | S each | SB-10..13 |
| SF-0 | Mockup sets for every new surface | Claude | M | |
| SF-1 to SF-5 | Cards: fund page, Home, Fund scores table, mobile, PDF | Antigravity | M each | SB-17, G3 |
| SF-6 | Retire V1 front end | Codex | M | SF-1 to SF-5 merged |
