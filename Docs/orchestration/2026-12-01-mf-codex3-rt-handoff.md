# Handoff: mf-codex3-rt (Codex-3: front-end foundation and red tests for wave 1, plus the mockup renderer)
**Status:** OPEN (1 Dec 2026, wave 1). Each item runs in its own worktree (named per item below); Claude creates the next worktree before sending the item.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator). You never commit, push, merge, stash, reset or check out.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/superpowers/plans/2026-12-01-mf-new-features-master-plan.md` (Global Constraints), `Docs/superpowers/plans/2026-12-01-mf-cross-plan-contracts.md`, then your plan (below). **The plan wins over this handoff; the spec page `Docs/orchestration/2026-11-26-mf-new-features-plan.html` wins over the plan.** Owner answers: `Docs/superpowers/plans/2026-12-01-mf-owner-decisions.md` (all section A defaults accepted 1 Dec).

## Program overrides (1 Dec 2026)
- wave-common-rules' line "the only migration allowed is Batch B's" does **not** apply: this program's migrations are additive and **unnumbered** (file name `<plan-id>_<what>.py`, `down_revision` left as the current head `0054` with a `# NUMBERED AT MERGE` comment); Claude numbers them.
- Owner rule 1 Dec: **Claude writes no code.** Every task the plan marks "Claude" that edits code (config fields, `main.py` router lines, shell lines) is yours when this handoff lists it. Claude still runs the TestClient, async and Postgres tests, reviews, commits and merges.
- **One task at a time.** Do only the task the prompt names, then stop and reply with the CODEX REPORT block (rules file). Claude reviews, commits, and sends the next task id.
- You cannot run FastAPI TestClient, async or Postgres tests in your sandbox: write them, run once, report BLOCKED with the one-line error; Claude runs them.
- Wave-start check (first prompt only): before the first task, check that every file and name your plan's first three tasks list as "Modify" or "Consumes" still exists as described; report drift under Open questions and do not fix drift.

## Front-end specifics
- You write types, copy files, API functions, fixtures and **red tests** only; never a component an Antigravity packet builds. You cannot run WSL or Vitest here: write the tests, and Claude runs them through `wave-fe-check.sh` and tells you the result.
- **Strings** come verbatim from the mockup state named by the plan task; **test ids** (`mf-<item>-<element>`) come from the plan task (the mockups carry no test ids; 1 Dec).
- Every string comes verbatim from the mockup state named by the plan task. The extracted states are in `Docs/orchestration/mf-mockups/<set>/<NN>-<slug>.html` inside your worktree (Claude copies them in; they are git-ignored). Read the state file, not the plan prose, for strings and test ids.
- Packet standard: `Docs/superpowers/plans/2026-12-01-mf-antigravity-packet-standard.md` ("Red tests" and "Fixtures and states").

## Your queue (in this order; Claude names the worktree each time)
1. **P1-a PA-2** (Add family member foundation and red tests): `C:\Users\Dell\lanes\unifolio-p1-a-rt`, branch `batch/p1-a-rt`, plan `Docs/superpowers/plans/2026-12-01-mf-p1-a-family-overview-plan.md`.
2. **Master Task M0 step 2** (`Docs/orchestration/mf-mockups/render.py`: Playwright Chromium from the backend venv; `render(state_html: Path) -> None` writes `<state>.png` and `<state>.tree.json` at 1440 px full page, tree fields as the master plan's M0 Interfaces list; a CLI `python render.py <set-or-all>`): `C:\Users\Dell\lanes\unifolio-mf-m0`, branch `batch/mf-m0`. Playwright runs are BLOCKED for you: write it, Claude runs it.
3. **P1-ad-1 AD1-13, AD1-14, AD1-16** (admin foundation, sign-in with the 1 Dec amendment, shell and Today).
4. **P1-c1 Task 5** (X-Ray view foundation).
5. **P1-b Task 9** (RT-NT: bell, page, settings).
6. Then P1-ad-1 AD1-18, 20, 22; P1-c1 Task 7; P1-a PA-4, PA-6; P1-c3 Tasks 9, 11; P1-0b IN-13.
