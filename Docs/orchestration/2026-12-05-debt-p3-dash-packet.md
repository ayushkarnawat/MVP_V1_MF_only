# Antigravity packet debt-p3-dash: the dashed peer-median line

**Worker:** Antigravity · **Open this folder:** `C:\Users\Dell\ag-debt-p3-dash` · **Branch:** `ag/debt-p3-dash` (cut from `batch/debt-candidate` at `db2602c6`) · **New clone**
**Parent:** P3 Task 12 follow-up. The mockup `Docs/orchestration/debt-mockups/FP/02-proposed-top-of-page.html` draws the peer median as a **dashed** line; today it is solid because the chart has no dashed option.

## 1. What you may do (read this first)
You have no shell on this machine. **Run no commands at all.** Edit only the files named in section 5 with your file tools, re-read each edited file once for syntax and imports, then reply with the report block. Claude runs every test, type check and screenshot, and writes the tests.

## 2. What the user sees
Only the peer-median line on a debt fund's Performance chart becomes dashed (same colour slot as today, `var(--c3)`). Fund, benchmark and every other chart in the app look exactly as before.

## 3. What to build
1. `frontend/src/components/ui/charts/line-area-chart.tsx`: add an optional `dashed?: boolean` to `LineSeries`. Where a series' line path is drawn, add `strokeDasharray="6 4"` when `dashed` is true, and leave the attribute off otherwise (no change for any caller that does not pass it). If the hover dot, end label or legend of the chart reads the stroke, leave them as they are.
2. `frontend/src/features/individual-fund/overview/PerformanceChart.tsx`: set `dashed: true` on the `peer_median` series object (the one with key `"peer_median"`) and nothing else.

## 4. Strings, DOM, tokens
No strings. No new ids. No colours: the series keeps `var(--c3)`; the dash pattern is a plain attribute value.

## 5. Allowed files and forbidden files
**Allowed:** the two files above. **Forbidden:** every test file, every other component (including `WealthGraph.tsx` and the `DebtPeerLegend`), copy files, `fixtures/**`, `backend/**`.

## 6. Report block
```
ANTIGRAVITY REPORT: debt-p3-dash
Files changed:
Where the dash attribute is applied (line):
Callers affected (should be none beyond the peer series):
Older tests that will now fail (names):
Anything needing the owner:
```

## 7. Paste-ready prompt
```
You are the frontend worker for Unifolio (Antigravity). Read, in order:
1. Docs/orchestration/ui-common-rules-antigravity.md
2. Docs/orchestration/wave-common-rules.md (wins where they differ)
3. Docs/orchestration/2026-12-05-debt-p3-dash-packet.md (your task)
Work only in C:\Users\Dell\ag-debt-p3-dash on branch ag/debt-p3-dash.
IMPORTANT: run NO shell commands at all: no wsl.exe, no npm or npx, no git, no tests, no type check, no lint, and never request a sandbox bypass. Claude runs all checks after you.
Do only this: read the packet and the files it names, edit only the allowed files with your file tools, re-read each once for syntax and imports, then reply with the report block from the packet, nothing else. Use no wording of your own.
```
