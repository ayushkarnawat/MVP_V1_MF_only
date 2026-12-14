# Antigravity packet debt-p3-subtitle: the risk card's "bands vs" line

**Worker:** Antigravity · **Open this folder:** `C:\Users\Dell\ag-debt-p3-subtitle` · **Branch:** `ag/debt-p3-subtitle` (cut from `batch/debt-candidate` at `cbb09cbd`) · **New clone**
**Parent:** P3 Task 12 gap. The mockup `Docs/orchestration/debt-mockups/FP/03-proposed-lower-half.html` (and `FP/04-proposed-liquid-fund.html`) shows a small line under the "Risk metrics" heading saying which group the bands compare against. It was left out because the risk response did not carry the fund's debt type; it now does (`debt_type` on the debt risk response, `DebtRiskResponse.debt_type` in `features/individual-fund/types.ts`).

## 1. What you may do (read this first)
You have no shell on this machine. **Run no commands at all.** Edit only the files in section 5 with your file tools, re-read each edited file once for syntax, imports and strings, then reply with the report block. Claude runs every test, type check and screenshot, and writes the tests.

## 2. What the user sees (debt funds only; equity funds unchanged)
Under the "Risk metrics" heading of a debt fund, one muted line:
- `debt_type` is `overnight_liquid` or `money_market`: the text `fundCopy.risk.liquidBands` (in `fundCopy.ts`, today "3Y · bands vs Overnight & liquid funds").
- `debt_type` is `medium_long`: `fundCopy.risk.mediumLongBands` ("3Y · bands vs Medium & long funds").
- any other `debt_type`, or null: **no line** (the copy has no wording for those groups; do not write any).
Find the exact copy object that holds `mediumLongBands` and `liquidBands` in `fundCopy.ts` and import it the way the other risk strings are imported in `RiskMetrics.tsx`.

## 3. Every string
Only `mediumLongBands` and `liquidBands` from `fundCopy.ts`. Type no string literal in the component.

## 4. DOM and test ids
`data-testid="risk-bands-subtitle"` on the line. Existing ids stay.

## 5. Allowed files and forbidden files
**Allowed:** `frontend/src/features/individual-fund/overview/RiskMetrics.tsx` only (the debt branch where `debtData` is used; the equity branch is not touched).
**Forbidden:** every test file, `fundCopy.ts`, `types.ts`, `fixtures/**`, `backend/**`, any existing string.

## 6. Tokens
Only token classes already used in that file for muted text (the footnote line uses `text-xs text-[var(--ui-text-muted)]`). No hex colours.

## 7. Report block
```
ANTIGRAVITY REPORT: debt-p3-subtitle
Files changed:
Where the line is placed (heading, line):
Debt types that show a line / that show none:
Older tests that will now fail (names):
Anything needing the owner:
```

## 8. Paste-ready prompt
```
You are the frontend worker for Unifolio (Antigravity). Read, in order:
1. Docs/orchestration/ui-common-rules-antigravity.md
2. Docs/orchestration/wave-common-rules.md (wins where they differ)
3. Docs/orchestration/2026-12-05-debt-p3-subtitle-packet.md (your task)
Work only in C:\Users\Dell\ag-debt-p3-subtitle on branch ag/debt-p3-subtitle.
IMPORTANT: run NO shell commands at all: no wsl.exe, no npm or npx, no git, no tests, no type check, no lint, and never request a sandbox bypass. Claude runs all checks after you.
Do only this: read the packet and the files it names, edit only the allowed files with your file tools, re-read each once for syntax, imports and strings, then reply with the report block from the packet, nothing else. Use no wording of your own.
```
