# Antigravity packet debt-p3-t12: risk card and the peer-median line on the fund page chart

**Worker:** Antigravity · **Open this folder:** `C:\Users\Dell\ag-debt-p3-risk` · **Branch:** `ag/debt-p3-risk` (cut from `batch/debt-p3-rt` after Task 11 was committed, so types, copy, wire-based fixtures and red tests exist) · **New clone**
**Parent:** `Docs/superpowers/plans/2026-12-02-debt-p3-yardsticks-risk-plan.md`, Task 12. Reference pages (open as web pages): `Docs/orchestration/debt-mockups/FP/02-proposed-top-of-page.html` (dashed peer line, legend, info banner, three-row table), `FP/03-proposed-lower-half.html`, `FP/04-proposed-liquid-fund.html` (risk card for a liquid fund). The mockup wins over prose.

## 1. What you may do (read this first)
You have no shell on this machine. **Run no commands at all.** Edit only the files named in section 7 with your file tools, re-read each edited file once for syntax, imports and strings, then reply with the report block. Claude runs every test, type check and screenshot after you.

## 2. What the user sees (individual fund page, debt funds only)
1. **Risk card** (`RiskMetrics.tsx`): for a debt fund, `Mod. duration` (row `risk-row-modified_duration`, from `modified_duration.value`, two decimals) takes beta's place; band chips (Low, Typical, High) next to volatility, drawdown and Sharpe when the response gives a band; the rate line from `risk_free_label` (`Risk-free rate: <label>`); for a liquid or money-market fund Sharpe and beta show the reason line (`debt-risk-hidden-reason`, text from copy for `hidden_reason = "not_meaningful_for_type"`) and no bar. Equity funds look exactly as today.
2. **Performance chart** (`PerformanceChart.tsx`): when `peer_median.state` is `ok` or `small`, a dashed peer-median series and a legend (`debt-peer-legend`) with the label from the response and the `not an index` chip; state `small` adds the chip `Small peer group` (`debt-peer-small-chip`); state `hidden` draws nothing new. The printed returns table (`debt-printed-returns`) lays out as in the mockup from the response fields the red test names.

## 3. Every string
Only strings from the Task 11 copy keys (`fundCopy.ts`) and response data. **Type no string literal in a component**; list any missing string in your report instead of inventing it.

## 4. DOM and test ids (the Task 11 red tests are the contract)
`risk-row-modified_duration`, `debt-risk-hidden-reason`, `debt-peer-legend`, `debt-peer-small-chip`, `debt-printed-returns`. The tests are in `RiskMetrics.debt-p3.test.tsx` and `PerformanceChart.debt-p3.test.tsx` beside the components; read them first, they say exactly what each must show.

## 5. Tokens, states, accessibility
Only token classes and variables (`--ui-*`, `--c1` to `--c7`, `--neg`, `--info-*`). No hex colours. The dashed line uses a chart slot, not a colour literal. Band chips carry their word (not colour alone). The legend is text; the chip is not a button.

## 6. States
Normal debt fund, small group, hidden below the minimum, liquid fund (reasons shown, no Sharpe or beta bar), equity fund (unchanged), late or partial data (`FP/05`: existing patterns only).

## 7. Allowed files and forbidden files
**Allowed:** `frontend/src/features/individual-fund/overview/RiskMetrics.tsx`, `PerformanceChart.tsx` (extra series and legend slot only) and new component files beside them for the legend and the printed table; a CSS or token file only if a class truly needs one (say so in the report).
**Forbidden:** every test file, `fundCopy.ts`, `types.ts`, `fixtures/**` (including `fixtures/wire/**`), `backend/**`, any existing string.

## 8. Report block
```
ANTIGRAVITY REPORT: debt-p3-t12
Files changed:
Strings used (all from fundCopy.ts): yes/no (list any missing string)
Token classes and chart slots used:
New props or exports added:
Older tests that will now fail (names):
Differences from the mockup you could not remove:
Gaps no task covers:
Anything needing the owner:
```

## 9. Paste-ready prompt
```
You are the frontend worker for Unifolio (Antigravity). Read, in order:
1. Docs/orchestration/ui-common-rules-antigravity.md
2. Docs/orchestration/wave-common-rules.md (wins where they differ)
3. Docs/orchestration/2026-12-04-debt-p3-t12-packet.md (your task)
Work only in C:\Users\Dell\ag-debt-p3-risk on branch ag/debt-p3-risk.
IMPORTANT: run NO shell commands at all: no wsl.exe, no npm or npx, no git, no tests, no type check, no lint, and never request a sandbox bypass. Claude runs all checks after you.
Do only this: read the packet and the files it names, edit only the allowed files with your file tools, re-read each once for syntax, imports and strings, then reply with the report block from the packet, nothing else. Use no wording of your own.
```
