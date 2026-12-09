# Antigravity wiring packet: Admin entry and routes (P1-ad-1 AD1-24)

**Worker:** Antigravity · **Open this folder:** `C:\Users\Dell\ag-wire-ad1` · **Branch:** `ag/wire-ad1` (new clone from `batch/fe-ad1`)
**Status:** RELEASED 2 Dec 2026. Owner rule: Claude writes no code, so the plan's "Claude" wiring steps are yours. Plan: `Docs/superpowers/plans/2026-12-01-mf-p1-ad-1-admin-core-plan.md`, **Task AD1-24 (read the Owner amendments block: email-code sign-in only)** (read that task).

## What to do
Create the separate Admin app entry: `frontend/admin.html`, `frontend/vite.admin.config.ts` (second entry, outDir `dist-admin`, dev proxy `/admin/api`), `package.json` scripts `dev:admin` and `build:admin` (no new dependency), `src/admin/main.tsx` and `AdminApp.tsx` (react-router: `/admin/sign-in`, then every built admin page inside `AdminShell`: Today, jobs, audit, admins; signed-out users redirect to sign-in; Admins access as the tests say). The customer build must not include the admin code.

## Red tests (fixed; never edit them)
`src/admin/AdminApp.test.tsx`, `src/admin/entry.test.ts`, `src/admin/guards.test.ts`.

## Allowed files
`frontend/admin.html`, `frontend/vite.admin.config.ts`, `frontend/package.json` (scripts only), `frontend/src/admin/main.tsx`, `frontend/src/admin/AdminApp.tsx`, `frontend/tsconfig*.json` only if the tests require it.

## Rules
- Wiring only: mount and connect what is already built; do not restyle components. Colours only through app tokens; no new strings except those the plan or copy files give.
- Every <button> or link-button you add has data-clickable and data-effect.
- Never touch backend/** or any *.test.* file. Need another file? Stop and report it.
- Run no shell commands (Claude runs everything).

## Report block
```
ANTIGRAVITY REPORT: wire AD1-24
Files changed: <list>
Red tests these files should now pass: <names>
Anything needed that was outside the allowed list: <none, or list>
Open questions: <none, or list>
```
