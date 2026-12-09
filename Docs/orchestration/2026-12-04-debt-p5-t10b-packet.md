# Antigravity packet debt-p5-t10b: the "includes an opening balance" label on the screens that lack it

**Worker:** Antigravity · **Open this folder:** `C:\Users\Dell\ag-debt-p5-approx` · **Branch:** `ag/debt-p5-approx` (cut from `batch/debt-candidate` at `e07693c7`) · **New clone**
**Parent:** `Docs/superpowers/plans/2026-12-02-debt-p5-special-cases-tax-class-plan.md`, Task 10 second part. **The list and the reasons are in `Docs/orchestration/debt-p5-approximate-audit.md` (read it first).** No mockup exists: this packet reuses the wording and look the app already has. Owner decisions of 4 Dec: build A1, A2, A7 (existing text) and, by Claude's recommendation, A3, A5, A6 as below. **A4 (Sold funds, Closed holdings) is NOT in this packet** (it needs a backend field first).

## 1. What you may do (read this first)
You have no shell on this machine. **Run no commands at all.** Edit only the files named in section 6 with your file tools, re-read each edited file once for syntax, imports and strings, then reply with the report block. Claude runs every test, type check and screenshot after you, and writes the render tests (there are no red tests for this packet).

## 2. What the user sees (one rule, six places)
The one wording is in `frontend/src/lib/approximateCopy.ts` (`APPROXIMATE_COPY.note` = "Includes an opening balance", `.badge` = "cost approximate", `.marker` = "≈"). **Type no string literal in a component.** The condition is the one the app already uses: the holding (or fund page summary) has an `opening_lot`. Nothing shows when there is no opening lot, so every screen is unchanged for funds without one.

| # | Place | What to add |
|---|---|---|
| A1 | Individual fund page: `InvestmentDetails.tsx` (and `StatBand.tsx` only if invested or returns sit there) | the note under the invested figure, same look as the Overview table note (`block text-xs`, muted token); use `cost_source === "nav_on_start"` to show the badge as `FundDetailModal.tsx` does, otherwise the note |
| A2 | Printed report holdings table: `print/groups/overview/OverviewSections.tsx` | the same note under the fund name where the screen table shows it; print styles only, no interactivity |
| A3 | Printed returns and XIRR: `print/groups/performance/ReturnsXirrPrint.tsx` | the same note beside the fund's returns row when its `opening_lot` is set; if the data this component receives has no opening flag, list it as a gap and change nothing |
| A5 | Portfolio summary strip: `features/portfolio/sections/SummaryStrip.tsx` | one muted line under the invested and returns figures with the note, shown only when the data it already receives says any holding has an opening lot; if it receives no such flag, list a gap and change nothing |
| A6 | Mobile holding cards: `mobile/features/dashboard/MobileHoldingCard.tsx`, `MobileHoldingCardSummary.tsx` | the marker `≈` before the invested value, with `title` and an accessible name from the note, never the colour alone |
| A7 | Mobile detail sheet: `mobile/features/holdings/MobileFundDetailSheet.tsx` | the same note or badge rule as the mobile detail view (`MobileFundDetailView.tsx:511`) |

## 3. Every string
Only `APPROXIMATE_COPY` and existing copy. **List any missing string; do not invent one.**

## 4. DOM and test ids
Add `data-testid="approx-note"` (note, A1/A2/A3/A5/A7), `approx-badge` (badge), `approx-marker` (A6). Existing ids stay.

## 5. Tokens and accessibility
Only token classes and variables already used on those screens (`--ui-text-muted`, the warning badge component `Badge variant="warning"`). No hex colours. The note is text; the marker has an accessible name.

## 6. Allowed files and forbidden files
**Allowed:** the six component files named in the table (plus `MobileHoldingCardSummary.tsx`, and `features/individual-fund/types.ts` only to replace `opening_lot: unknown` with `{ units: string; since: string; cost_source: "cas_cost" | "nav_on_start" | "manual" } | null`, the exact shape the route sends).
**Forbidden:** every test file, `approximateCopy.ts`, all copy files, `fixtures/**`, `backend/**`, any existing string.

## 7. Report block
```
ANTIGRAVITY REPORT: debt-p5-t10b
Files changed:
Strings used (all from approximateCopy.ts): yes/no (list any missing string)
Placements done (A1, A2, A3, A5, A6, A7) and any left as a gap with the reason:
Token classes used:
New props or exports added:
Older tests that will now fail (names):
Differences from the audit you could not remove:
Anything needing the owner:
```

## 8. Paste-ready prompt
```
You are the frontend worker for Unifolio (Antigravity). Read, in order:
1. Docs/orchestration/ui-common-rules-antigravity.md
2. Docs/orchestration/wave-common-rules.md (wins where they differ)
3. Docs/orchestration/debt-p5-approximate-audit.md
4. Docs/orchestration/2026-12-04-debt-p5-t10b-packet.md (your task)
Work only in C:\Users\Dell\ag-debt-p5-approx on branch ag/debt-p5-approx.
IMPORTANT: run NO shell commands at all: no wsl.exe, no npm or npx, no git, no tests, no type check, no lint, and never request a sandbox bypass. Claude runs all checks after you.
Do only this: read the packet and the files it names, edit only the allowed files with your file tools, re-read each once for syntax, imports and strings, then reply with the report block from the packet, nothing else. Use no wording of your own.
```
