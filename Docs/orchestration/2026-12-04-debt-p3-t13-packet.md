# Antigravity packet debt-p3-t13: Admin "Classes changed" table and the Today debt lines

**Worker:** Antigravity · **Open this folder:** `C:\Users\Dell\ag-debt-p3-admin` · **Branch:** `ag/debt-p3-admin` (cut from `batch/debt-p3-rt` after Task 11 was committed) · **New clone**
**Parent:** `Docs/superpowers/plans/2026-12-02-debt-p3-yardsticks-risk-plan.md`, Task 13. Reference pages: `Docs/orchestration/debt-mockups/DA/01-today.html` (the Today lines) and `DA/03-reference-data-classes-changed.html` (the table and tabs). `DA/02` (Debt files) is not built (deferred). The mockup wins over prose.

## 1. What you may do (read this first)
You have no shell on this machine. **Run no commands at all.** Edit only the files named in section 6 with your file tools, re-read each edited file once for syntax, imports and strings, then reply with the report block. Claude runs every test, type check and screenshot after you.

## 2. What the user sees (Admin site)
1. **Reference data page** (`ReferencePage.tsx`): new tabs `Overrides`, `Classes changed`, `Unknown headings` as the mockup shows. **Classes changed** lists `Funds whose class changed since the last run` as a table (`debt-admin-classes-row` per row: fund name, the heading, the class before, the class now, the date seen) from `fetchClassesChanged` (already in `referenceApi.ts`). The tab is wired to its route and loads its data (no placeholder is ever left behind); `Overrides` shows the list from `fetchClassOverrides`; `Unknown headings` renders only if its data function already exists, else list it as a gap.
2. **Today page** (`TodayPage.tsx`): the debt lines the backend adds inside `needs_a_person.lines` render like every other line, with their text and link, and each one carries `data-testid="debt-admin-today-line"`. No new section: existing line component, existing styling.

## 3. Every string
Only strings from `referenceCopy.ts` and `todayCopy.ts` (the Task 11 additions) and response data. **Type no string literal in a component**; list any missing string instead of inventing it.

## 4. DOM and test ids (the Task 11 red tests are the contract)
`debt-admin-classes-row`, `debt-admin-today-line`; tests in `ReferencePage.debt-p3.test.tsx` and `TodayPage.debt-p3.test.tsx` beside the pages. Read them first.

## 5. Tokens, states, accessibility
Admin tokens only, no hex colours. Tables keep header cells with `scope`; tabs keep the existing tab pattern and keyboard behaviour. States: rows present, empty list (the sentence from copy), loading and error as every other Admin tab.

## 6. Allowed files and forbidden files
**Allowed:** `frontend/src/admin/features/reference/ReferencePage.tsx` and new sibling components (a `ClassesChangedTable.tsx`), `frontend/src/admin/features/today/TodayPage.tsx` (and its line component only if the id must be added there), an admin route registration file only if the tab needs one (say so).
**Forbidden:** every test file, the copy files, `debtTypes.ts`, `debtFixtures*.ts`, `referenceApi.ts`, `fixtures/**` (including `src/admin/fixtures/wire/**`), `backend/**`, anything under `src/features/`, any existing string. Admin code never imports from `src/features/` (a guard test enforces it).

## 7. Report block
```
ANTIGRAVITY REPORT: debt-p3-t13
Files changed:
Strings used (all from the copy files): yes/no (list any missing string)
Token classes used:
New props or exports added:
Older tests that will now fail (names):
Differences from the mockup you could not remove:
Gaps no task covers:
Anything needing the owner:
```

## 8. Paste-ready prompt
```
You are the frontend worker for Unifolio (Antigravity). Read, in order:
1. Docs/orchestration/ui-common-rules-antigravity.md
2. Docs/orchestration/wave-common-rules.md (wins where they differ)
3. Docs/orchestration/2026-12-04-debt-p3-t13-packet.md (your task)
Work only in C:\Users\Dell\ag-debt-p3-admin on branch ag/debt-p3-admin.
IMPORTANT: run NO shell commands at all: no wsl.exe, no npm or npx, no git, no tests, no type check, no lint, and never request a sandbox bypass. Claude runs all checks after you.
Do only this: read the packet and the files it names, edit only the allowed files with your file tools, re-read each once for syntax, imports and strings, then reply with the report block from the packet, nothing else. Use no wording of your own.
```
