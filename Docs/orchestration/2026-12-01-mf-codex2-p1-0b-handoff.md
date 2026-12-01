# Handoff: mf-codex2-p1-0b (Codex-2: both ways in)
**Status:** OPEN (1 Dec 2026, wave 1). **Parent plan:** `Docs/superpowers/plans/2026-12-01-mf-p1-0b-two-ways-in-plan.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-p1-0b-be` (worktree, branch `batch/p1-0b-be`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator). You never commit, push, merge, stash, reset or check out.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/superpowers/plans/2026-12-01-mf-new-features-master-plan.md` (Global Constraints), `Docs/superpowers/plans/2026-12-01-mf-cross-plan-contracts.md`, then your plan (below). **The plan wins over this handoff; the spec page `Docs/orchestration/2026-11-26-mf-new-features-plan.html` wins over the plan.** Owner answers: `Docs/superpowers/plans/2026-12-01-mf-owner-decisions.md` (all section A defaults accepted 1 Dec).

## Program overrides (1 Dec 2026)
- wave-common-rules' line "the only migration allowed is Batch B's" does **not** apply: this program's migrations are additive and **unnumbered** (file name `<plan-id>_<what>.py`, `down_revision` left as the current head `0054` with a `# NUMBERED AT MERGE` comment); Claude numbers them.
- Owner rule 1 Dec: **Claude writes no code.** Every task the plan marks "Claude" that edits code (config fields, `main.py` router lines, shell lines) is yours when this handoff lists it. Claude still runs the TestClient, async and Postgres tests, reviews, commits and merges.
- **One task at a time.** Do only the task the prompt names, then stop and reply with the CODEX REPORT block (rules file). Claude reviews, commits, and sends the next task id.
- You cannot run FastAPI TestClient, async or Postgres tests in your sandbox: write them, run once, report BLOCKED with the one-line error; Claude runs them.
- Wave-start check (first prompt only): before the first task, check that every file and name your plan's first three tasks list as "Modify" or "Consumes" still exists as described; report drift under Open questions and do not fix drift.

## Your task queue (in this order; Claude says which one to start)
1. **IN-1** (T10 first), then **IN-2 to IN-10** in order.
2. **IN-11, IN-12** only after Claude has merged P1-0a's settings into your branch (Claude tells you).
3. **IN-14** (scenarios S1 to S16, backfill script). IN-13 is the red-test lane's (Codex-3).
