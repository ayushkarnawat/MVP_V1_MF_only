# Antigravity wiring packet: X-Ray route and links (P1-c1 Task 9)

**Worker:** Antigravity · **Open this folder:** `C:\Users\Dell\ag-wire-c1` · **Branch:** `ag/wire-c1` (new clone from `batch/fe-c1`)
**Status:** RELEASED 2 Dec 2026. Owner rule: Claude writes no code, so the plan's "Claude" wiring steps are yours. Plan: `Docs/superpowers/plans/2026-12-01-mf-p1-c1-xray-plan.md`, **Task 9** (read that task).

## What to do
Add the X-Ray route `/portfolio/mutual-funds/holdings/x-ray` (a copy of the Holdings route, parent portfolio-mutual-funds, same page), `paths.mutualFunds.holdingsXray`, and make the Overlap page's link to the Holdings All Stocks table carry `?view=across#all-holdings` (the Holdings page now opens on By fund). The Holdings subtitle is already done.

## Red tests (fixed; never edit them)
The tests in `shell/routes/wrappers.test.tsx`, `shell/registry/registry.test.ts`, `shell/nav/paths.test.ts`, `features/mutual-funds/guards.test.ts`, `features/mutual-funds/overlap/OverlapPage.test.tsx` (already red).

## Allowed files
`shell/routes/` (new x-ray route file), `shell/nav/paths.ts`, `shell/registry/` only if the tests require, `features/mutual-funds/overlap/` link component(s).

## Rules
- Wiring only: mount and connect what is already built; do not restyle components. Colours only through app tokens; no new strings except those the plan or copy files give.
- Every <button> or link-button you add has data-clickable and data-effect.
- Never touch backend/** or any *.test.* file. Need another file? Stop and report it.
- Run no shell commands (Claude runs everything).

## Report block
```
ANTIGRAVITY REPORT: wire P1-c1 Task 9
Files changed: <list>
Red tests these files should now pass: <names>
Anything needed that was outside the allowed list: <none, or list>
Open questions: <none, or list>
```
