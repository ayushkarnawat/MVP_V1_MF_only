# Antigravity wiring packet: Overview section declaration (P1-a PA-15)

**Worker:** Antigravity · **Open this folder:** `C:\Users\Dell\ag-wire-a` · **Branch:** `ag/wire-a` (new clone from `batch/fe-a`)
**Status:** RELEASED 2 Dec 2026. Owner rule: Claude writes no code, so the plan's "Claude" wiring steps are yours. Plan: `Docs/superpowers/plans/2026-12-01-mf-p1-a-family-overview-plan.md`, **Task PA-15 (Step 2 only)** (read that task).

## What to do
Add `section("overview-at-a-glance", "Portfolio at a glance")` first in the overview list in `lib/pageSections.ts`, and make the band render that section id once so the section guard passes.

## Red tests (fixed; never edit them)
The updated `features/mutual-funds/guards.test.ts` and `lib/pageSections` tests, and `features/mutual-funds/frame/sectionGuard.test.tsx` must pass.

## Allowed files
`frontend/src/lib/pageSections.ts`, `features/mutual-funds/overview/SynopsisBand.tsx` (section id only).

## Rules
- Wiring only: mount and connect what is already built; do not restyle components. Colours only through app tokens; no new strings except those the plan or copy files give.
- Every <button> or link-button you add has data-clickable and data-effect.
- Never touch backend/** or any *.test.* file. Need another file? Stop and report it.
- Run no shell commands (Claude runs everything).

## Report block
```
ANTIGRAVITY REPORT: wire PA-15
Files changed: <list>
Red tests these files should now pass: <names>
Anything needed that was outside the allowed list: <none, or list>
Open questions: <none, or list>
```
