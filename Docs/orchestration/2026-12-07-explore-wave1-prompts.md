# Explore wave 1, round 1: paste-ready Codex prompts (7 Dec 2026)

Five Codex lanes run in parallel. Open the named folder in its own Codex project, paste the block, return the CODEX REPORT to Claude. Each lane's plan wins over its handoff.

### Codex-1 (C1): X0-1 partitions 2027 and 2028 and the December guard
**Worker:** Codex · **Open this folder:** `C:\Users\Dell\lanes\unifolio-explore-x0-partitions` · **Branch:** `batch/x0-partitions` · **New** (first prompt for this lane)

```
You are the backend worker for Unifolio (Codex). Read, in order:
1. Docs/orchestration/ui-common-rules-codex.md
2. Docs/orchestration/wave-common-rules.md (wins where they differ)
3. Docs/orchestration/2026-12-07-explore-common-rules.md
4. Docs/orchestration/2026-12-07-explore-codex1-x0-partitions-handoff.md (your queue)
5. Docs/superpowers/plans/2026-12-07-explore-x0-data-fixes-plan.md (your plan; it wins over the handoff)
Work only in C:\Users\Dell\lanes\unifolio-explore-x0-partitions on branch batch/x0-partitions.
Do Task X0-1 only: first the wave-start check from the common rules (report drift, do not fix it), then the task's failing tests, then the code. You cannot run TestClient, async or Postgres tests: write them, run once, report BLOCKED with the one-line error. Never commit, push, merge, stash, reset or check out. Reply with the CODEX REPORT block, nothing else.
```

### Codex-2 (C2): X0-2 `scheme_holdings_history` and archive-before-delete
**Worker:** Codex · **Open this folder:** `C:\Users\Dell\lanes\unifolio-explore-x0-history` · **Branch:** `batch/x0-history` · **New**

```
You are the backend worker for Unifolio (Codex). Read, in order:
1. Docs/orchestration/ui-common-rules-codex.md
2. Docs/orchestration/wave-common-rules.md (wins where they differ)
3. Docs/orchestration/2026-12-07-explore-common-rules.md
4. Docs/orchestration/2026-12-07-explore-codex2-x0-history-handoff.md (your queue)
5. Docs/superpowers/plans/2026-12-07-explore-x0-data-fixes-plan.md (your plan; it wins over the handoff)
Work only in C:\Users\Dell\lanes\unifolio-explore-x0-history on branch batch/x0-history.
Do Task X0-2 only: first the wave-start check from the common rules (report drift, do not fix it), then the task's failing tests, then the code. You cannot run TestClient, async or Postgres tests: write them, run once, report BLOCKED with the one-line error. Never commit, push, merge, stash, reset or check out. Reply with the CODEX REPORT block, nothing else.
```

### Codex-3 (C3): X0-4 raw files, then X0-6 sector map (one bundle, one report)
**Worker:** Codex · **Open this folder:** `C:\Users\Dell\lanes\unifolio-explore-x0-rawsector` · **Branch:** `batch/x0-rawsector` · **New**

```
You are the backend worker for Unifolio (Codex). Read, in order:
1. Docs/orchestration/ui-common-rules-codex.md
2. Docs/orchestration/wave-common-rules.md (wins where they differ)
3. Docs/orchestration/2026-12-07-explore-common-rules.md
4. Docs/orchestration/2026-12-07-explore-codex3-x0-rawsector-handoff.md (your queue)
5. Docs/superpowers/plans/2026-12-07-explore-x0-data-fixes-plan.md (your plan; it wins over the handoff)
Work only in C:\Users\Dell\lanes\unifolio-explore-x0-rawsector on branch batch/x0-rawsector.
Do Task X0-4, then Task X0-6, in that order (a bundle: one report with a section per task): first the wave-start check from the common rules (report drift, do not fix it), then each task's failing tests, then its code. You cannot run TestClient, async or Postgres tests: write them, run once, report BLOCKED with the one-line error. Never commit, push, merge, stash, reset or check out. Reply with the CODEX REPORT block, nothing else.
```

### Codex-4 (C4): X0-7 `scheme_facts` and the extraction runner
**Worker:** Codex · **Open this folder:** `C:\Users\Dell\lanes\unifolio-explore-x0-facts` · **Branch:** `batch/x0-facts` · **New**

```
You are the backend worker for Unifolio (Codex). Read, in order:
1. Docs/orchestration/ui-common-rules-codex.md
2. Docs/orchestration/wave-common-rules.md (wins where they differ)
3. Docs/orchestration/2026-12-07-explore-common-rules.md
4. Docs/orchestration/2026-12-07-explore-codex4-x0-facts-handoff.md (your queue)
5. Docs/superpowers/plans/2026-12-07-explore-x0-data-fixes-plan.md (your plan; it wins over the handoff)
Work only in C:\Users\Dell\lanes\unifolio-explore-x0-facts on branch batch/x0-facts.
Do Task X0-7 only: first the wave-start check from the common rules (report drift, do not fix it), then the task's failing tests, then the code. You cannot run TestClient, async or Postgres tests: write them, run once, report BLOCKED with the one-line error. Never commit, push, merge, stash, reset or check out. Reply with the CODEX REPORT block, nothing else.
```

### Codex-5 (C5): X1-2 normaliser, then X1-1 search columns (one bundle, one report)
**Worker:** Codex · **Open this folder:** `C:\Users\Dell\lanes\unifolio-explore-x1-searchcols` · **Branch:** `batch/x1-searchcols` · **New**

```
You are the backend worker for Unifolio (Codex). Read, in order:
1. Docs/orchestration/ui-common-rules-codex.md
2. Docs/orchestration/wave-common-rules.md (wins where they differ)
3. Docs/orchestration/2026-12-07-explore-common-rules.md
4. Docs/orchestration/2026-12-07-explore-codex5-x1-searchcols-handoff.md (your queue)
5. Docs/superpowers/plans/2026-12-07-explore-x1-search-fund-page-plan.md (your plan; it wins over the handoff)
Work only in C:\Users\Dell\lanes\unifolio-explore-x1-searchcols on branch batch/x1-searchcols.
Do Task X1-2, then Task X1-1, in that order (a bundle: one report with a section per task): first the wave-start check from the common rules (report drift, do not fix it), then each task's failing tests, then its code. You cannot run TestClient, async or Postgres tests: write them, run once, report BLOCKED with the one-line error. Never commit, push, merge, stash, reset or check out. Reply with the CODEX REPORT block, nothing else.
```
