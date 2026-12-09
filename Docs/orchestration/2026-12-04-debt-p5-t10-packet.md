# Antigravity packet debt-p5-t10: the "not counted" banner on Holdings

**Worker:** Antigravity · **Open this folder:** `C:\Users\Dell\ag-debt-p5-notes` · **Branch:** `ag/debt-p5-notes` (cut from `batch/debt-p5-rt` after Task 8 was committed as `5024b88c`) · **New clone**
**Parent:** `Docs/superpowers/plans/2026-12-02-debt-p5-special-cases-tax-class-plan.md`, Task 10 (banner part only). Reference page: `Docs/orchestration/debt-mockups/UK/02-a-matured-plan-with-no-price.html` (the warning banner above the table: alert icon, bold lead sentence, a link). The mockup wins over prose.
**Not in this packet:** the Home "not counted" note and the "approximate" label placements. They have no mockup and wait for Claude's Task 6 audit and the owner's look; do not touch Home files.

## 1. What you may do (read this first)
You have no shell on this machine. **Run no commands at all.** Edit only the files named in section 6 with your file tools, re-read each edited file once for syntax, imports and strings, then reply with the report block. Claude runs every test, type check and screenshot after you.

## 2. What the user sees (route `/portfolio/mutual-funds`)
`NotCountedBanner.tsx` (new, `data-testid="debt-not-counted-banner"`), mounted above the holdings table when the dashboard response carries a non-empty `not_counted` list: a warning banner with an alert icon, a bold lead sentence (`1 fund is not counted in your totals.` or the plural), one detail line per fund (`<name> has no price. Last NAV 14 Mar 2023.`; the reason arrives as a CODE, today only `no_price`, and you map it through `notCountedReasons` in copy, never showing the code; an unknown code falls back to the `no_price` wording), and a `Why?` button that calls `onWhy` (the page opens the existing explanation; if none exists yet, `onWhy` scrolls to the table and Claude adds the explainer later). Nothing renders for an empty or absent list: today's page is unchanged.

## 3. Every string
Only strings from `DEBT_HOLDINGS_COPY` in `frontend/src/features/mutual-funds/mfCopy.ts` (`notCounted`, `notCountedReasons`, `notCountedDetail`, `why`). **Type no string literal in a component**; list any missing string.

## 4. DOM and test ids (the Task 8 red test is the contract)
`debt-not-counted-banner`; the button keeps `data-clickable` and `data-effect`.

## 5. Tokens, states, accessibility
Warning tokens only (`--warn-*`, `--ui-*`). States: one fund, several funds, empty list (nothing). The banner is `role="status"`, the alert icon is decorative (`aria-hidden`), the link is a real button.

## 6. Allowed files and forbidden files
**Allowed:** new `frontend/src/features/mutual-funds/overview/NotCountedBanner.tsx`; `OverviewPage.tsx` (one slot above the table; Task 9 edits the table and a separate slot, so touch only this one); a CSS or token file only if a class truly needs one (say so).
**Forbidden:** every test file, `mfCopy.ts`, `types.ts`, `fixtures/**`, `backend/**`, `HoldingsTable.tsx`, the Home components, any existing string.

## 7. Report block
```
ANTIGRAVITY REPORT: debt-p5-t10
Files changed:
Strings used (all from mfCopy.ts): yes/no (list any missing string)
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
3. Docs/orchestration/2026-12-04-debt-p5-t10-packet.md (your task)
Work only in C:\Users\Dell\ag-debt-p5-notes on branch ag/debt-p5-notes.
IMPORTANT: run NO shell commands at all: no wsl.exe, no npm or npx, no git, no tests, no type check, no lint, and never request a sandbox bypass. Claude runs all checks after you.
Do only this: read the packet and the files it names, edit only the allowed files with your file tools, re-read each once for syntax, imports and strings, then reply with the report block from the packet, nothing else. Use no wording of your own.
```
