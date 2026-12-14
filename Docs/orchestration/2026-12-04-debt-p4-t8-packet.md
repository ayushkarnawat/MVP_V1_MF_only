# Antigravity packet debt-p4-t8: debt rate and credit rows, crisis labels on the scenario screens

**Worker:** Antigravity · **Open this folder:** `C:\Users\Dell\ag-debt-p4` · **Branch:** `ag/debt-p4` (cut from `batch/debt-p4-rt` after Task 7 was committed as `99d5296d`, so the red tests, types, copy and fixtures exist) · **New clone**
**Parent:** `Docs/superpowers/plans/2026-12-02-debt-p4-scenarios-plan.md`, Task 8. Reference pages (open as web pages): `Docs/orchestration/debt-mockups/SC/02-proposed.html` (the mockup wins over prose) and `SC/01-today.html` (for contrast only).

## 1. What you may do (read this first)
You have no shell on this machine. **Run no commands at all.** Edit only the files named in section 7 with your file tools, re-read each edited file once for syntax, imports and strings, then reply with the report block. Claude runs every test, type check and screenshot after you.

## 2. What the user sees (Planning page: Planning › Explore market scenarios)
When a hypothetical scenario result carries `debt_rows`:
1. **Rate card** (full width): header with the title and subtitle from `debtScenarioCopy.ts`, a four-option segmented control (`+0.5%`, `+1%`, `+2%`, `−1%`; the active one follows `rate_change_pp`; choosing one refetches with `rate_pp`), then a six-column table `Fund | Debt type | Mod. duration | Your value | Estimated move | In rupees`: a debt-type chip, negative moves in the negative colour, a fund with no duration shows the "assumption, no duration" label instead of a move, and a bold total row `Your debt, total` from `debt_total` (server totals, never summed in the component).
2. **Below it, two cards side by side:** credit spreads (three rows `AAA & sovereign`, `AA`, `A & below` with the spread text and rupee move from `credit_rows`) and the crisis window card (title from the scenario name; per-fund basis notes from `basis` and `basis_label`).
3. When `debt_rows` is absent or empty (flag off, no approved assumptions, or no debt) **nothing new renders** and today's view stays exactly as it is.

## 3. Every string
Only strings from `frontend/src/lib/debtScenarioCopy.ts`, response data and existing copy. **Type no string literal in a component**; list any missing string in your report instead of inventing it. The credit note wording is pending the owner: render nothing for it.

## 4. DOM and test ids (the Task 7 red tests are the contract)
`debt-scenario-rate-table`, `debt-scenario-row`, `debt-scenario-total`, `debt-scenario-rate-switch`, `debt-scenario-credit-row`, `debt-scenario-basis-note`. Buttons keep `data-clickable` and `data-effect`.

## 5. Planning slot rule (decided)
`planning/sections/ScenarioDetail.tsx` returns null for a hypothetical scenario today and an existing test pins that. Keep it: add a slot that renders the debt result view **only when the response carries `debt_rows`**, so the existing test and today's behaviour are unaffected.

## 6. Tokens, states, accessibility
Only token classes and variables (`--ui-*`, `--neg`, `--c1` to `--c7`). No hex colours. States: normal (seven rows), a fund with no duration, no approved assumptions (today's view), crisis basis notes (own NAV and stand-in). The segmented control keeps its group role and `aria-pressed`; the table keeps header cells with scope; the estimate wording says "estimate" through the label, not colour alone.

## 7. Allowed files and forbidden files
**Allowed:** `frontend/src/features/scenarios/HypotheticalResultView.tsx`, `StandardResultView.tsx`, `ResultParts.tsx`, `frontend/src/features/planning/sections/ScenarioDetail.tsx` (the slot only), `frontend/src/features/planning/api.ts` (the `rate_pp` parameter only), and new files for the debt cards under `frontend/src/features/scenarios/`; a CSS or token file only if a class truly needs one (say so in the report).
**Forbidden:** every test file, `debtScenarioCopy.ts`, `debtScenarioTypes.ts`, the `types.ts` files, `fixtures/**`, `backend/**`, any existing string.

## 8. Report block
```
ANTIGRAVITY REPORT: debt-p4-t8
Files changed:
Strings used (all from the copy file): yes/no (list any missing string)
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
3. Docs/orchestration/2026-12-04-debt-p4-t8-packet.md (your task)
Work only in C:\Users\Dell\ag-debt-p4 on branch ag/debt-p4.
IMPORTANT: run NO shell commands at all: no wsl.exe, no npm or npx, no git, no tests, no type check, no lint, and never request a sandbox bypass. Claude runs all checks after you.
Do only this: read the packet and the files it names, edit only the allowed files with your file tools, re-read each once for syntax, imports and strings, then reply with the report block from the packet, nothing else. Use no wording of your own.
```
