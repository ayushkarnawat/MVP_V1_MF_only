# Debt wave 1: paste-ready Codex prompts (4 Dec 2026)

One prompt per lane. Open the named folder in its own Codex project, paste the block, return the CODEX REPORT to Claude.

### Codex-1: P0 classifier, back-end chain
**Worker:** Codex · **Open this folder:** `C:\Users\Dell\lanes\unifolio-debt-p0-be` · **Branch:** `batch/debt-p0-be` · **New** (first prompt for this lane)

```
You are the backend worker for Unifolio (Codex). Read, in order:
1. Docs/orchestration/ui-common-rules-codex.md
2. Docs/orchestration/wave-common-rules.md (wins where they differ)
3. Docs/orchestration/2026-12-04-debt-common-rules.md
4. Docs/orchestration/2026-12-04-debt-codex1-p0-be-handoff.md (your queue)
5. Docs/superpowers/plans/2026-12-02-debt-p0-classifier-plan.md (your plan; it wins over the handoff)
Work only in C:\Users\Dell\lanes\unifolio-debt-p0-be on branch batch/debt-p0-be.
Do Task 2 only: first the wave-start check from the common rules (report drift, do not fix it), then the task's failing tests, then the code. You cannot run TestClient, async or Postgres tests: write them, run once, report BLOCKED with the one-line error. Never commit, push, merge, stash, reset or check out. Reply with the CODEX REPORT block, nothing else.
```

### Codex-2: P0 aliases, then P0 front-end foundation
**Worker:** Codex · **Open this folder:** `C:\Users\Dell\lanes\unifolio-debt-p0-aux` · **Branch:** `batch/debt-p0-aux` · **New** (first prompt for this lane)

```
You are the backend worker for Unifolio (Codex). Read, in order:
1. Docs/orchestration/ui-common-rules-codex.md
2. Docs/orchestration/wave-common-rules.md (wins where they differ)
3. Docs/orchestration/2026-12-04-debt-common-rules.md
4. Docs/orchestration/2026-12-04-debt-codex2-p0-aux-handoff.md (your queue)
5. Docs/superpowers/plans/2026-12-02-debt-p0-classifier-plan.md (your plan; it wins over the handoff)
Work only in C:\Users\Dell\lanes\unifolio-debt-p0-aux on branch batch/debt-p0-aux.
Do Task 5 only: first the wave-start check from the common rules (report drift, do not fix it), then the task's failing tests, then the code. You cannot run TestClient, async or Postgres tests: write them, run once, report BLOCKED with the one-line error. Never commit, push, merge, stash, reset or check out. Reply with the CODEX REPORT block, nothing else.
```

### Codex-3: P1 migration, then the parser
**Worker:** Codex · **Open this folder:** `C:\Users\Dell\lanes\unifolio-debt-p1-be-a` · **Branch:** `batch/debt-p1-be-a` · **New** (first prompt for this lane)

```
You are the backend worker for Unifolio (Codex). Read, in order:
1. Docs/orchestration/ui-common-rules-codex.md
2. Docs/orchestration/wave-common-rules.md (wins where they differ)
3. Docs/orchestration/2026-12-04-debt-common-rules.md
4. Docs/orchestration/2026-12-04-debt-codex3-p1-be-a-handoff.md (your queue)
5. Docs/superpowers/plans/2026-12-02-debt-p1-data-capture-plan.md (your plan; it wins over the handoff)
Work only in C:\Users\Dell\lanes\unifolio-debt-p1-be-a on branch batch/debt-p1-be-a.
Do Task 2 only: first the wave-start check from the common rules (report drift, do not fix it), then the task's failing tests, then the code. You cannot run TestClient, async or Postgres tests: write them, run once, report BLOCKED with the one-line error. Never commit, push, merge, stash, reset or check out. Reply with the CODEX REPORT block, nothing else.
```

### Codex-4: P1 rating normaliser and encoders
**Worker:** Codex · **Open this folder:** `C:\Users\Dell\lanes\unifolio-debt-p1-be-b` · **Branch:** `batch/debt-p1-be-b` · **New** (first prompt for this lane)

```
You are the backend worker for Unifolio (Codex). Read, in order:
1. Docs/orchestration/ui-common-rules-codex.md
2. Docs/orchestration/wave-common-rules.md (wins where they differ)
3. Docs/orchestration/2026-12-04-debt-common-rules.md
4. Docs/orchestration/2026-12-04-debt-codex4-p1-be-b-handoff.md (your queue)
5. Docs/superpowers/plans/2026-12-02-debt-p1-data-capture-plan.md (your plan; it wins over the handoff)
Work only in C:\Users\Dell\lanes\unifolio-debt-p1-be-b on branch batch/debt-p1-be-b.
Do Task 3 only: first the wave-start check from the common rules (report drift, do not fix it), then the task's failing tests, then the code. You cannot run TestClient, async or Postgres tests: write them, run once, report BLOCKED with the one-line error. Never commit, push, merge, stash, reset or check out. Reply with the CODEX REPORT block, nothing else.
```

### Codex-5: P3 migration, peer median, risk-free reader
**Worker:** Codex · **Open this folder:** `C:\Users\Dell\lanes\unifolio-debt-p3-be` · **Branch:** `batch/debt-p3-be` · **New** (first prompt for this lane)

```
You are the backend worker for Unifolio (Codex). Read, in order:
1. Docs/orchestration/ui-common-rules-codex.md
2. Docs/orchestration/wave-common-rules.md (wins where they differ)
3. Docs/orchestration/2026-12-04-debt-common-rules.md
4. Docs/orchestration/2026-12-04-debt-codex5-p3-be-handoff.md (your queue)
5. Docs/superpowers/plans/2026-12-02-debt-p3-yardsticks-risk-plan.md (your plan; it wins over the handoff)
Work only in C:\Users\Dell\lanes\unifolio-debt-p3-be on branch batch/debt-p3-be.
Do Task 5 only: first the wave-start check from the common rules (report drift, do not fix it), then the task's failing tests, then the code. You cannot run TestClient, async or Postgres tests: write them, run once, report BLOCKED with the one-line error. Never commit, push, merge, stash, reset or check out. Reply with the CODEX REPORT block, nothing else.
```
