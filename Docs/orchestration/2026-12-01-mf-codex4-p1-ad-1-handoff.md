# Handoff: mf-codex4-p1-ad-1 (Codex-4: Admin core)
**Status:** OPEN (1 Dec 2026, wave 1). **Parent plan:** `Docs/superpowers/plans/2026-12-01-mf-p1-ad-1-admin-core-plan.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-p1-ad-1-be` (worktree, branch `batch/p1-ad-1-be`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator). You never commit, push, merge, stash, reset or check out.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/superpowers/plans/2026-12-01-mf-new-features-master-plan.md` (Global Constraints), `Docs/superpowers/plans/2026-12-01-mf-cross-plan-contracts.md`, then your plan (below). **The plan wins over this handoff; the spec page `Docs/orchestration/2026-11-26-mf-new-features-plan.html` wins over the plan.** Owner answers: `Docs/superpowers/plans/2026-12-01-mf-owner-decisions.md` (all section A defaults accepted 1 Dec).

## Program overrides (1 Dec 2026)
- wave-common-rules' line "the only migration allowed is Batch B's" does **not** apply: this program's migrations are additive and **unnumbered** (file name `<plan-id>_<what>.py`, `down_revision` left as the current head `0054` with a `# NUMBERED AT MERGE` comment); Claude numbers them.
- Owner rule 1 Dec: **Claude writes no code.** Every task the plan marks "Claude" that edits code (config fields, `main.py` router lines, shell lines) is yours when this handoff lists it. Claude still runs the TestClient, async and Postgres tests, reviews, commits and merges.
- **One task at a time.** Do only the task the prompt names, then stop and reply with the CODEX REPORT block (rules file). Claude reviews, commits, and sends the next task id.
- You cannot run FastAPI TestClient, async or Postgres tests in your sandbox: write them, run once, report BLOCKED with the one-line error; Claude runs them.
- Wave-start check (first prompt only): before the first task, check that every file and name your plan's first three tasks list as "Modify" or "Consumes" still exists as described; report drift under Open questions and do not fix drift.

## Your task queue (in this order; Claude says which one to start)
**Read the plan's "Owner amendments, 1 Dec" block first: Admin sign-in is the email code only (no TOTP, no recovery codes, no pyotp, no QR); `ADMIN_ORIGIN=https://admin.unifolio.in`.**
1. **AD1-1** (config fields; plan says Claude, now yours; four fields, no `admin_totp_key`).
2. **AD1-2 to AD1-11** in order (Opus security gate after AD1-3, AD1-4, AD1-5). The router and lifespan lines of AD1-1 Step 3 and AD1-12 are yours too when Claude asks.
