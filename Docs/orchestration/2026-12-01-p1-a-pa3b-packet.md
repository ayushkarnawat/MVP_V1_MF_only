# Antigravity packet P1-a PA-3b: Add family member tile, toast and Family page wiring

**Worker:** Antigravity · **Open this folder:** `C:\Users\Dell\ag-p1-a` · **Branch:** `ag/p1-a-pa3b` (reuse the clone; new branch from `ag/p1-a-pa3`, which already holds your dialog) · **Cut from:** `batch/p1-a-rt` after PA-2's red tests are committed
**Status:** RELEASED 1 Dec 2026 (red tests `01cc5c14` on `batch/p1-a-rt`). PA-3a (the dialog) is done; this card builds the strip tile (A 1), the toast and new-member row highlight (A 5), and wires the dialog into the Family page.

## 1. Status and parent
Plan `Docs/superpowers/plans/2026-12-01-mf-p1-a-family-overview-plan.md`, **Task PA-3** (read that task fully: its region list, states table, test ids, new strings and allowed files are part of this packet). Spec: item A in `Docs/orchestration/2026-11-26-mf-new-features-plan.html`. Owner decisions that apply (1 Dec): neutral wording, never "her"/"his" (B1: the member's name or "their"); the MF Central row is **not rendered at all** while the flag is off.

## 2. Reference and "the mockup wins"
Sets and states for this card: `A` 1 (tile) and `A` 5 (toast, strip entry, row highlight); the dialog itself (A 2-4, AM 1) is already built. Files in your clone: `Docs/orchestration/mf-mockups/A/01-profile-tile.html`, `A/02-dialog-empty.html`, `A/03-dialog-filled.html`, `A/04-dialog-errors.html`, `A/05-added-no-statements-yet.html`, `AM/01-added-push-to-add-statement.html`, each with a `.dark.html`. Open them with your file tools and copy classes, sizes and text from the markup of the **dialog, tile, toast and success-step regions only**; the page chrome around them is not yours (plan conflict C3). Route `/profile/family`. **The mockup wins over every sentence here; if the mockup and an owner decision disagree, stop and report.**

## 3. What the user sees, top to bottom
As the plan's PA-3 "Region list": strip tile, dialog card, toast, success step. Map every mockup variable through `Docs/orchestration/mf-mockups/token-map.md` (mockup `--pos` is the live `--pos-text`; `--ac` is `--shell-accent`; `--ibd` is `--info-border`). Mockup classes such as `btn`, `btn q`, `chip`, `inp`, `ban b-i`, `toast`, `tile-ic` map to the app's existing button, chip, input, banner, toast and icon-tile components: use those components first, and only add CSS in `AddMemberDialog.module.css` with tokens.

## 4. Every string, verbatim
All strings are in `frontend/src/components/members/addMemberCopy.ts` (written by Codex, fixed). Import them; type no user-visible text of your own. "her"/"his" in the mockups is already "their" there.

## 5. DOM, test ids, buttons, roles
Props: the plan's PA-3 list **plus `onCreated({id, name})`** (called once the member is created; the red carry-on test expects it; reconciled 1 Dec).
Test ids as the plan's PA-3 list (`mf-a-*`, `mf-am-*`). Every `<button>` has `data-clickable` and a `data-effect` (`open`, `close`, `submit`, `navigate`). The dialog has `role="dialog"`, `aria-modal="true"` and `aria-labelledby` its heading; the create error is `role="alert"`.

## 6. States table
As the plan's PA-3 states table (Empty, Filled, Duplicate and Other error, Added, Success flag off / on). Each is reachable from the fixtures in `frontend/src/features/profile-v2/fixtures/addMember.ts`.

## 7. Tokens
Only `--ui-*`, `--shell-*`, `--pos*`, `--neg*`, `--warn*`, `--info*` through `token-map.md`. No hex. Mockup `--ln`, `--sk`, `--wbd` have no token: use `--ui-divider` for `--ln`, and report any place you needed the other two.

## 8. Layout
Dialog width, paddings and gaps as the reference markup (read the inline styles). The tile keeps `width:110px; padding:8px; border-radius:12px; gap:6px`. Same at 1280, 1440 and 1536 widths; the dialog never exceeds the viewport minus 32px.

## 9. Accessibility and keyboard
Focus lands on "Full name" when the dialog opens; Tab order follows the region order; Esc closes; Enter submits only when the primary button is enabled; focus returns to the tile on close; visible focus ring; motion respects `prefers-reduced-motion`.

## 10. Red tests (fixed; never edit, weaken or delete)
`frontend/src/features/profile-v2/components/FamilyStrip.test.tsx` (the "Add family member tile" tests and "a one-person household shows that person and the Add family member tile") and `frontend/src/features/profile-v2/pages/FamilyPage.test.tsx` (the "Add family member", "no members yet" and "the page" tests that assert the tile and the dialog). They fail now; build until both files pass. `AddMemberDialog.test.tsx` must stay green.

## 11. Allowed files / forbidden files
Allowed (change only these two): `frontend/src/features/profile-v2/components/FamilyStrip.tsx`, `frontend/src/features/profile-v2/pages/FamilyPage.tsx`. The dialog files are done: do not change them unless a test needs a prop wired, then report it. Forbidden: everything else, every `*.test.*`, `addMemberCopy.ts`, fixtures, `backend/**`, `frontend/src/shell/**`, `frontend/src/mobile/**`. Need another file? Stop and report it.

## 12. Commands
Run no shell commands except this, from any folder (Claude also runs it):
`wsl.exe -d Ubuntu -- env UNIFOLIO_WT_ROOT=/mnt/c/Users/Dell/lanes UNIFOLIO_AG_ROOT=/mnt/c/Users/Dell bash "/mnt/c/Users/Dell/ag-p1-a/Docs/orchestration/wave-fe-check.sh" ag-p1-a test src/components/members src/features/profile-v2` then the same with `types` and `lint src/features/profile-v2`. If the command is blocked on your machine, do not retry: say so in the report; Claude runs it.

## 13. Report block
```
ANTIGRAVITY REPORT: P1-a PA-3b
Files changed: <list; must be inside section 11>
Red first: <test names that failed before you built>
Now: <pass/fail counts per command, or "blocked">
New strings used: <none, or list>
Tokens escalated: <none, or list>
Differences from the reference I could not remove: <none, or list>
Open questions: <none, or list>
```

## 14. Paste-ready prompt
In the message Claude gives the owner (folder, branch, new clone, then the prompt).
