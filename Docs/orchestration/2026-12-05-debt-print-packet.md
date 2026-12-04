# Antigravity packet debt-print: debt cards in the Export (print) report

**Worker:** Antigravity · **Open this folder:** `C:\Users\Dell\ag-debt-print` · **Branch:** `ag/debt-print` (cut from `batch/debt-candidate` at `f4a44264`) · **New clone**
**Parent:** debt P2 Task 13 step 1 (print check). **Finding (5 Dec, read-only audit):** the Export report (`frontend/src/print/**`) holds only the MF portfolio sections; it has no individual-fund page (that stays out: it is new scope, not asked). Three debt pieces that belong in the sections that already exist are missing. **No new section ids**: the section registry and page-section lists are MF-owned and stay untouched.

## 1. What you may do (read this first)
You have no shell on this machine. **Run no commands at all.** Edit only the files in section 5 with your file tools, re-read each edited file once for syntax, imports and strings, then reply with the report block. Claude runs every test, type check and screenshot, and writes the tests.

## 2. What the user sees
1. **Allocation print, "Look-Through Asset Allocation" section** (`allocation-asset-class`): the "Your debt" card (`features/mutual-funds/allocation/DebtCard.tsx`) printed below the asset-class body, using the same `debt` data the screen passes it (`asset.data?.debt`, `credit_funds`). Not shown when there is no debt data (the card already returns nothing).
2. **Overview print, the "Mutual funds" section** (`overview-mutual-funds`, `OverviewSections.tsx`): the not-counted banner (`NotCountedBanner`, as `OverviewPage.tsx` renders it) above the holdings table, and the Closed holdings card (`ClosedHoldings`, as `OverviewPage.tsx` renders it) in place of nothing next to the existing `SoldFundsSection` (keep `SoldFundsSection`; add the card below it only when the data the page uses for it is present). Find in `OverviewPage.tsx` which data each one reads (`dash.notCounted.data`, the closed-holdings source) and read the same data in print through the same hooks the print section already uses (`useMfHoldings()` and its siblings); if a needed piece of data is not available to the print section, list it as a gap and change nothing for that piece.
3. Print styling only: no interactivity, no hover or focus styles added, the card looks as on screen. Where a control exists inside the card (the view switch or a drill button), leave it as the card renders it in print; do not remove controls from the shared component.

## 3. Every string
None typed. All text comes from the existing components. **List any string you would have had to type.**

## 4. DOM and test ids
Existing ids stay. Add none, unless a wrapper needs one: then `data-testid="print-debt-card"`, `print-not-counted`, `print-closed-holdings`.

## 5. Allowed files and forbidden files
**Allowed:** `frontend/src/print/groups/allocation/AllocationSections.tsx` (and `AllocationBodies.tsx` only if the card must sit inside the asset-class body), `frontend/src/print/groups/overview/OverviewSections.tsx`.
**Forbidden:** every test file, `sectionRegistry.ts`, `lib/pageSections.ts`, the shared components (`DebtCard`, `NotCountedBanner`, `ClosedHoldings`, `HoldingsTable`), copy files, `fixtures/**`, `backend/**`, any existing string.

## 6. Report block
```
ANTIGRAVITY REPORT: debt-print
Files changed:
Placements done (1, 2a not-counted, 2b closed holdings) and any left as a gap with the reason:
Data hooks the print sections read for each:
Strings typed (should be none):
Older tests that will now fail (names):
Anything needing the owner:
```

## 7. Paste-ready prompt
```
You are the frontend worker for Unifolio (Antigravity). Read, in order:
1. Docs/orchestration/ui-common-rules-antigravity.md
2. Docs/orchestration/wave-common-rules.md (wins where they differ)
3. Docs/orchestration/2026-12-05-debt-print-packet.md (your task)
Work only in C:\Users\Dell\ag-debt-print on branch ag/debt-print.
IMPORTANT: run NO shell commands at all: no wsl.exe, no npm or npx, no git, no tests, no type check, no lint, and never request a sandbox bypass. Claude runs all checks after you.
Do only this: read the packet and the files it names, edit only the allowed files with your file tools, re-read each once for syntax, imports and strings, then reply with the report block from the packet, nothing else. Use no wording of your own.
```
