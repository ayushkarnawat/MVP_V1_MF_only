# Antigravity packet debt-p5-t9: Holdings status column, Closed holdings card and the side-pocket drawer

**Worker:** Antigravity · **Open this folder:** `C:\Users\Dell\ag-debt-p5-holdings` · **Branch:** `ag/debt-p5-holdings` (cut from `batch/debt-p5-rt` after Task 8 was committed as `5024b88c`, so the red tests, types, copy and fixtures exist) · **New clone**
**Parent:** `Docs/superpowers/plans/2026-12-02-debt-p5-special-cases-tax-class-plan.md`, Task 9. Reference pages (open as web pages): `Docs/orchestration/debt-mockups/HT/02-proposed.html` (Status column, indented side-pocket row, Closed holdings card) and `HT/03-proposed-side-pocket-detail.html` (the drawer). The mockup wins over prose.

## 1. What you may do (read this first)
You have no shell on this machine. **Run no commands at all.** Edit only the files named in section 8 with your file tools, re-read each edited file once for syntax, imports and strings, then reply with the report block. Claude runs every test, type check and screenshot after you.

## 2. What the user sees (route `/portfolio/mutual-funds`)
1. **Status column** in the holdings table (`HoldingsTable.tsx`): shown only when at least one row has a `status`. Chips: info or neutral for "Matures ..." (`maturity_date`, with `maturity_approximate` shown as the month only), negative colour for "Wound up" and "Side pocket", "No price". A held fund with the plain status shows no chip. `data-testid="debt-holdings-status-chip"`.
2. **Indented side-pocket row** under its fund (`debt-holdings-side-row`), label from copy. The "Side pocket" chip is a button that opens the drawer.
3. **Side-pocket drawer** (`SidePocketDrawer.tsx`, new, `data-testid="debt-pocket-drawer"`): a right drawer over the table, role `dialog` named by its title; title, subtitle, a two-column table (`debt-pocket-row`) with original cost, main NAV and pocket NAV on the split date, cost kept and cost moved with their shares, then the explanation lines and the info banner. Closes on the close button and on Escape. Values come from the row's `segregation` block (decimal strings, never recomputed here; a null NAV shows its dash). Use the corrected split from the data (212486.06 and 37513.94), not the mockup's rounded numbers.
4. **Closed holdings card** (`ClosedHoldings.tsx`, new, collapsed by default with a chevron): lists the realized funds that carry a `closed_reason` (matured plans and wound-up schemes) with `Matured <date>` and `Paid out ... · gain ... · XIRR ...` from the data (`debt-closed-row`). Decision: these rows appear here and **not** in the existing Sold funds list (no duplicate); Sold funds keeps its other rows exactly as today. If the existing Sold funds component needs a one-line filter for this, it is allowed (section 8).

## 3. Every string
Only strings from `DEBT_HOLDINGS_COPY` in `frontend/src/features/mutual-funds/mfCopy.ts` and response data. **Type no string literal in a component**; list any missing string in your report instead of inventing it.

## 4. DOM and test ids (the Task 8 red tests are the contract)
`debt-holdings-status-chip`, `debt-holdings-side-row`, `debt-closed-row`, `debt-pocket-drawer`, `debt-pocket-row`. Buttons keep `data-clickable` and `data-effect`.

## 5. States
Normal table with chips, no status on any row (no column, exactly today's table), side pocket row plus open drawer, wound-up row, closed card collapsed and open, drawer with a missing NAV (dash and no share).

## 6. Tokens
Only token classes and variables (`--ui-*`, `--info-*`, `--neg`, `--warn-*`, `--c1` to `--c7`). No hex colours.

## 7. Accessibility
The drawer is a dialog with a focus trap that returns focus to the chip on close, Escape closes it, the chevron is a button with `aria-expanded`, status is text (not colour alone).

## 8. Allowed files and forbidden files
**Allowed:** `frontend/src/features/mutual-funds/overview/HoldingsTable.tsx`, new `ClosedHoldings.tsx` and `SidePocketDrawer.tsx` in the same folder, the Sold funds section component only for the one-line filter above, `OverviewPage.tsx` (one slot to mount the Closed holdings card next to Sold funds); a CSS or token file only if a class truly needs one (say so).
**Forbidden:** every test file, `mfCopy.ts`, `types.ts`, `fixtures/**`, `backend/**`, the Home components and `NotCountedBanner.tsx` (another packet), any existing string.

## 9. Report block
```
ANTIGRAVITY REPORT: debt-p5-t9
Files changed:
Strings used (all from mfCopy.ts): yes/no (list any missing string)
Token classes used:
New props or exports added:
Older tests that will now fail (names):
Differences from the mockup you could not remove:
Gaps no task covers:
Anything needing the owner:
```

## 10. Paste-ready prompt
```
You are the frontend worker for Unifolio (Antigravity). Read, in order:
1. Docs/orchestration/ui-common-rules-antigravity.md
2. Docs/orchestration/wave-common-rules.md (wins where they differ)
3. Docs/orchestration/2026-12-04-debt-p5-t9-packet.md (your task)
Work only in C:\Users\Dell\ag-debt-p5-holdings on branch ag/debt-p5-holdings.
IMPORTANT: run NO shell commands at all: no wsl.exe, no npm or npx, no git, no tests, no type check, no lint, and never request a sandbox bypass. Claude runs all checks after you.
Do only this: read the packet and the files it names, edit only the allowed files with your file tools, re-read each once for syntax, imports and strings, then reply with the report block from the packet, nothing else. Use no wording of your own.
```
