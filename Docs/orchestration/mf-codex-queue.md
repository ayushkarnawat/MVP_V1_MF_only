# MF: Codex items queued for the next prompts (owner, 1 Dec: hold Codex prompts until the reports arrive, then fold these in)

## Codex-7 (after its AD1-22 report), lane unifolio-p1-ad-1-rt
1. `frontend/src/admin/guards.test.ts`: widen the colour-token regex to also allow `--info-*`, `--c1`..`--c7`, `--shadow-sm`, `--shadow-md`; raw rgba/hex stay banned.
2. `jobsCopy.ts`: key for "{name} didn't start" (JobsPage Missed note).
3. Shell copy: keys for the sidebar brand "Unifolio" and the "Admin" badge.
4. `auditCopy.ts`: key for the count suffix "entries" (AuditFilters).
5. `AuditPage.test.tsx` line ~38: match "Scheduled xray.change_pct" with a function matcher on the row text (so the action can sit in a mono span as AD state 14 draws it); then AG-2 restores the mono span.

## Codex-8 (after its IN-13 fixture + PA-12 report), lane unifolio-p1-c1-rt
1. Rewrite the 19 older Holdings tests that expect the stacked default (HoldingsPage.test.tsx lines ~49-112, HoldingsPage.search.test.tsx, route.test.tsx holdings case, frame/sectionGuard.test.tsx 'holdings') for the new By fund default: keep each test's intent under `?view=across` where it is about the stacked cards and search.

## Codex-3 (after its P1-c3 Task 11 report)
1. `contactsCopy.ts`: a "Cancel" key for the delete confirmation (ContactMenu uses `retry` today).

## Antigravity follow-ups that wait on the items above
- AG-2: swap the "didn't start" literal in JobsSummary.tsx and "entries" in AuditFilters.tsx for the new keys.
- AG-3: swap "Unifolio" / "Admin" in AdminSidebar.tsx for the new keys.
- AG-1: ContactMenu delete-confirm dismiss label -> the new Cancel key.
