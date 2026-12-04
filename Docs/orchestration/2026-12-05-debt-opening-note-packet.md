# Antigravity packet debt-opening-note: the "Includes an opening balance" note on the printed XIRR table and the summary strip

**Worker:** Antigravity · **Open this folder:** `C:\Users\Dell\ag-debt-print` · **Branch:** `ag/debt-print` · **Same clone as debt-print, second round** (Claude commits the first round and merges the candidate in before you start; if `frontend/src/features/mutual-funds/types.ts` has no `has_opening_lot`, stop and say so).
**Parent:** P5 Task 10 second part, owner decisions A3 and A5 (4 Dec).

## 1. What you may do (read this first)
No shell on this machine. **Run no commands at all.** Edit only the files in section 4 with your file tools, re-read each edited file once for syntax, imports and strings, then reply with the report block. Claude runs every test, type check and screenshot.

## 2. What the user sees
The backend now sends `has_opening_lot` (true when any lot in the figures is an opening-balance lot): as `xirr.has_opening_lot` on the holdings bundle (`XirrBundle`, optional) and as `has_opening_lot` on the portfolio summary response (optional; old payloads omit it).
1. **A3, printed Returns and XIRR table** (`print/groups/performance/ReturnsXirrPrint.tsx`): when `has_opening_lot` is true, one muted line under the table with `APPROXIMATE_COPY.note` (`lib/approximateCopy.ts`), styled like the muted `text-xs` text the disclaimer panel already uses. Keep the existing disclaimer panel exactly as it is.
2. **A5, portfolio summary strip** (`features/portfolio/sections/SummaryStrip.tsx`): when `has_opening_lot` is true, one muted line under the totals with `APPROXIMATE_COPY.note`. Nothing when false or absent. Do not touch the XIRR disclaimer behaviour or any existing line.
If the value does not reach the component through the hook the component already uses, list it as a gap and change nothing for that piece.

## 3. Strings and ids
No typed strings: only `APPROXIMATE_COPY.note`. Test ids: `print-opening-note`, `summary-opening-note`.

## 4. Files
**Allowed:** `frontend/src/print/groups/performance/ReturnsXirrPrint.tsx`, `frontend/src/features/portfolio/sections/SummaryStrip.tsx`.
**Forbidden:** every test file, fixtures, types, copy files, shared components, `backend/**`.

## 5. Report block
```
ANTIGRAVITY REPORT: debt-opening-note
Files changed:
Placements done (A3, A5) and any gap with the reason:
Data each one reads:
Strings typed (should be none):
Older tests that will now fail (names):
Anything needing the owner:
```

## 6. Paste-ready prompt
```
You are the frontend worker for Unifolio (Antigravity). Read, in order:
1. Docs/orchestration/ui-common-rules-antigravity.md
2. Docs/orchestration/wave-common-rules.md (wins where they differ)
3. Docs/orchestration/2026-12-05-debt-opening-note-packet.md (your task)
Work only in C:\Users\Dell\ag-debt-print on branch ag/debt-print.
IMPORTANT: run NO shell commands at all: no wsl.exe, no npm or npx, no git, no tests, no type check, no lint, and never request a sandbox bypass. Claude runs all checks after you.
Do only this: read the packet and the files it names, edit only the allowed files with your file tools, re-read each once for syntax, imports and strings, then reply with the report block from the packet, nothing else. Use no wording of your own.
```
