# Antigravity wiring packet: Contacts route and navigation (P1-c3 Task 14, front end)

**Worker:** Antigravity · **Open this folder:** `C:\Users\Dell\ag-wire-c3` · **Branch:** `ag/wire-c3` (new clone from `batch/fe-c3`)
**Status:** RELEASED 2 Dec 2026. Owner rule: Claude writes no code, so the plan's "Claude" wiring steps are yours. Plan: `Docs/superpowers/plans/2026-12-01-mf-p1-c3-contacts-plan.md`, **Task 14 (front-end parts only; cron, job registry and settings are a back-end worker's)** (read that task).

## What to do
Add `shell/routes/contacts.route.tsx` (id contacts, path /contacts, label "Contacts", section footer, order 1.5 between Profile and Help & Support, scope family-or-member, live, the sidebar icon of the reference), `paths.contacts(view?, amc?)`, the sidebar footer item, and the fund page link "Contact {amc}" to `/contacts?view=fund-houses&amc=<name>` (encoded).

## Red tests (fixed; never edit them)
The updated tests for FundPageFrame, Sidebar, paths, registry and wrappers.

## Allowed files
`shell/routes/contacts.route.tsx`, `shell/nav/paths.ts`, the sidebar component, the fund page frame component the tests name, `shell/registry/` only if needed.

## Rules
- Wiring only: mount and connect what is already built; do not restyle components. Colours only through app tokens; no new strings except those the plan or copy files give.
- Every <button> or link-button you add has data-clickable and data-effect.
- Never touch backend/** or any *.test.* file. Need another file? Stop and report it.
- Run no shell commands (Claude runs everything).

## Report block
```
ANTIGRAVITY REPORT: wire P1-c3 Task 14
Files changed: <list>
Red tests these files should now pass: <names>
Anything needed that was outside the allowed list: <none, or list>
Open questions: <none, or list>
```
