# Antigravity packet P1-b Tasks 13 and 19: wire the bell, notification routes, Home freshness and the family selector

**Worker:** Antigravity · **Open this folder:** `C:\Users\Dell\ag-wire-b` · **Branch:** `ag/wire-b` (new clone from the combined P1-b front end)
**Status:** RELEASED 2 Dec 2026 (red tests df483221 on batch/fe-b). Owner rule: Claude writes no code, so the plan's "Claude" wiring tasks are yours.

## 1. Status and parent
Plan `Docs/superpowers/plans/2026-12-01-mf-p1-b-freshness-folio-health-plan.md`, **Tasks 13 and 19** (read that task fully: its reference, component tree, region list, states, test ids, new strings and allowed files are part of this packet). Wiring only: mount existing components; do not restyle them. Components already built in this branch: BellButton and the notifications page (features/notifications), NotificationsSettingsPanel, components/freshness (popover, update menu, slim bar, pill, last-statement cell), components/mf/ChangeSummaryDialog, features/folio-health page and FixDrawer. Freshness boundary: due soon is days 31 to 35, outdated over 35 (day 30 is current). Also mount FixDrawer from the Folio health row action. Fix-link hrefs stay null where the copy file has none (destinations not verified yet).

## 2. Reference and "the mockup wins"
References: NT state 1 (bell placement), FR and 04 states for the Home bar, chip, popover, pill, last-statement cell and change summary. Routes /notifications, /profile/settings/notifications, /profile/folio-health. The state files are copied into your clone under `Docs/orchestration/mf-mockups/`. Open them with your file tools and copy classes, sizes and text from the markup of the regions your task builds. **The mockup wins over every sentence here; if the mockup and an owner decision disagree, stop and report.**

## 3. What the user sees, top to bottom
As the plan task's region list. Map every mockup variable through `Docs/orchestration/mf-mockups/token-map.md` (mockup `--pos` is the live `--pos-text`; `--ac` is `--shell-accent`). Use the app's existing components first; new CSS only in the CSS file the task allows, tokens only.

## 4. Every string, verbatim
All strings are in the copy file the red lane wrote (the folio-health copy file under `frontend/src/features/folio-health/`); import them and type no user-visible text of your own. Never "her"/"his" (owner B1), never "pp" (B2), no emojis.

## 5. DOM, test ids, buttons, roles
Test ids as the plan task lists. Every `<button>` has `data-clickable` and a `data-effect`. Roles and `aria-*` as the red tests assert.

## 6. States table
As the plan task's states table; every state is reachable from the fixtures the red lane wrote.

## 7. Tokens
Only `--ui-*`, `--shell-*`, `--pos*`, `--neg*`, `--warn*`, `--info*`, `--c1`..`--c7` through `token-map.md`. No hex. Mockup `--ln` maps to `--ui-divider`; report any use of `--sk` or `--wbd`.

## 8. Layout
As the plan task's layout line; same at 1280, 1440 and 1536 widths.

## 9. Accessibility and keyboard
Visible focus ring; Esc closes any popover or dialog and returns focus; Enter activates; errors in `role="alert"`; motion respects `prefers-reduced-motion`.

## 10. Red tests (fixed; never edit, weaken or delete)
the wiring tests Codex wrote: shell/layout/TopBar.test.tsx, shell/routes/wrappers.test.tsx, shell/registry/registry.test.ts, shell/wrappers/NotificationsSettingsWrapper.test.tsx, shell/layout/FamilySelector.test.tsx, shell/layout/AppLayout.test.tsx, features/mutual-funds/frame/MutualFundsFrame.test.tsx, features/home/sections/Greeting.test.tsx and the Update-action test. Build until all pass. (ShellRoot.test "resolves /portfolio/equity" already fails on the untouched base: not yours.)

## 11. Allowed files / forbidden files
Allowed: TopBar.tsx, AppLayout.tsx, FamilySelector.tsx, shell/routes (new notifications.route.tsx; edit profile-settings-notifications.route.tsx and the folio-health route), shell/wrappers (NotificationsSettingsWrapper.tsx, FolioHealthWrapper.tsx), features/home/sections/Greeting.tsx, features/home/HomePage.tsx, features/mutual-funds/frame/MutualFundsFrame.tsx (the Data as on row only), features/profile-v2 member rows (Last statement cell only), features/folio-health/FolioHealthPage.tsx (mount the drawer only), shell registry as the tests require. Forbidden: everything else, every `*.test.*`, copy, types, logic and fixture files from the red lane, `backend/**`, `frontend/src/shell/**`, `frontend/src/mobile/**`. Need another file? Stop and report it.

## 12. Commands
Run none. Claude runs `wave-fe-check.sh ag-p1-b test|types|lint src/features/notifications` after you.

## 13. Report block
```
ANTIGRAVITY REPORT: P1-b wiring
Files changed: <list; must be inside section 11>
Red tests these files should now pass: <names>
New strings used: <none, or list>
Tokens escalated: <none, or list>
Differences from the reference I could not remove: <none, or list>
Open questions: <none, or list>
```

## 14. Paste-ready prompt
In the message Claude gives the owner (folder, branch, new clone, then the prompt).
