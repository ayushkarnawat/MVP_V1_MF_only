# Antigravity packet debt-p2-t12: the "Your debt" card and its credit drill on the Allocation page

**Worker:** Antigravity · **Open this folder:** `C:\Users\Dell\ag-debt-p2-alloc` · **Branch:** `ag/debt-p2-alloc` (cut from `batch/debt-p2-rt` AFTER P2 Task 11 is committed there, so the red tests, types, copy and fixtures exist) · **New clone**
**Parent:** `Docs/superpowers/plans/2026-12-02-debt-p2-screens-plan.md`, Task 12. Spec: `Docs/orchestration/2026-11-28-debt-funds-plan.html`, section 9, mockup set `AL`.

## 1. What you may do (read this first)
You have no shell on this machine. **Run no commands at all.** Edit only the files named in section 9 with your file tools, re-read each edited file once for syntax, imports and strings, then reply with the report block. Claude runs every test, type check and screenshot after you.

## 2. Reference (the mockup wins over prose; where it is only illustrative, section 3 says what to keep)
Extracted files in `Docs/orchestration/debt-mockups/` (open as web pages): `AL/02-proposed.html` (the card, "Debt type" view) and `AL/04-proposed-credit-drill.html` (the same card on the "Credit quality" view). Route `/portfolio/mutual-funds/allocation`. The mockup is simplified: the live Allocation page keeps every card it has today; this packet adds one card. `AL/03` (arbitrage as disclosed equity) and the asset-class card were done in another packet.

## 3. What the user sees
**Where it goes.** On the Allocation page (`allocation/AllocationPage.tsx`, the cards from line ~63 on), a new card `Your debt` sits beside the asset-class card in a two-column row (`1fr` and `1.25fr` on wide screens, one column on narrow screens), the asset-class card in the first column. Keep the existing order of the other cards below. The card is **hidden entirely** when the member has no debt funds (no placeholder).

**The card (`allocation/DebtCard.tsx`, new, `data-testid="debt-card"`).**
1. **Header:** left, `h3` title `Your debt` over a small muted subtitle built from the data: "₹43.0 L across 9 funds · look-through of 8 (1 FMP file missing)" (the amount, fund counts and the missing-file wording come from the response and the copy file); right, a three-option segmented control `Debt type`, `Credit quality`, `Maturity` (use the existing `Segmented` pattern; default `Debt type`).
2. **Four tiles** (`data-testid="debt-card-tile"`), a 4-column grid with 12px gap and 16px below: each tile a bordered box (1px divider colour, 12px radius, 12px 14px padding) with a small uppercase eyebrow over a 19px value: `Weighted YTM` (7.02%), `Weighted mod. duration` (1.9 yrs), `AAA & sovereign` (88%), `If rates rise 1%` (shown as "≈ −₹81,700" in the negative colour; the value is an estimate and keeps its `≈` and minus sign from the data). A tile with no value shows its reason text from the data, not a number.
3. **Body, by view:**
   - **Debt type:** six horizontal bars (`data-testid="debt-card-bar"`): a row with a dot and the type label (semibold small) at left and "₹14.2 L · 33%" (bold, tabular) at right, over an 8px bar whose width is the percentage tripled and capped at 100 (33% draws 99%). 11px gap between rows. Types and their order come from the data (Overnight & liquid, Money market, Short term, Medium & long, Target maturity, Government). Colours by position from the chart slot variables.
   - **Credit quality** (the drill, `allocation/DebtDrill.tsx`, `data-testid="debt-drill-table"` on its table): the card title changes to `Your debt · Credit quality`; a stacked bar 14px high (radius 7), one segment per bucket (Sovereign, AAA & A1+, AA, A & below, Cash & TREPS; widths are the percentages), a wrapping legend (dot, label, bold percent), then a table titled by its first header `AA and below, by fund` with columns `Debt type` (neutral chip), `Your money in AA or lower` (right aligned, rupees) and `Share of fund` (right aligned, percent), one row per fund (fund name bold).
   - **Maturity:** the same bar rows as Debt type, with the maturity buckets from the data.
4. **Footnote:** a small muted line under the bars: `The rate estimate uses each fund's modified duration; it ignores convexity and credit moves and is not a forecast.`
5. Switching the view changes only the body and the title; the header, tiles and footnote stay.

## 4. Every string
Only strings from `mfCopy.ts` and response data: `Your debt`, the subtitle frame, `Debt type`, `Credit quality`, `Maturity`, `Weighted YTM`, `Weighted mod. duration`, `AAA & sovereign`, `If rates rise 1%`, the footnote, `Your debt · Credit quality`, `AA and below, by fund`, `Your money in AA or lower`, `Share of fund`. **Type no string literal in a component**; list any missing string in your report instead of inventing it.

## 5. DOM and test ids
`debt-card`, `debt-card-tile`, `debt-card-bar`, `debt-drill-table` (the Task 11 red tests are the contract). Buttons keep `data-clickable` and `data-effect`.

## 6. States
Normal (nine funds, eight looked through: all three views); a member with no debt funds (the card is absent); partial look-through (the subtitle names the missing files); a tile whose value is unknown (reason text). Fixtures: `fixtures/yourDebt.ts` (the mockup's numbers).

## 7. Tokens
Only token classes and variables (`--ui-*`, `--neg`, `--c1` to `--c7`, `--nt`). No hex colours.

## 8. Accessibility
The segmented control keeps its group role and `aria-pressed`; the stacked bar has an accessible name listing the segments; the table keeps header cells with scope; the rate-estimate tile text says "estimate" through its label, not colour alone.

## 9. Allowed files and forbidden files
**Allowed:** `frontend/src/features/mutual-funds/allocation/AllocationPage.tsx` (one slot, the two-column row), and new files `allocation/DebtCard.tsx` and `allocation/DebtDrill.tsx`; a CSS or token file only if a class truly needs one (say so in the report).
**Forbidden:** every test file, `mfCopy.ts`, `types.ts`, `fixtures/**`, `backend/**`, `AssetClassCard.tsx`, `allocationLogic.ts`, `HoldingsTable.tsx`, any other component, any existing string.

## 10. Red tests (already written by Codex in Task 11, do not edit)
`DebtCard.test.tsx` and `DebtDrill.test.tsx`: shows four tiles and the by-type bars; rate estimate tile is negative and labelled; view switch changes the bars; hidden when the member has no debt funds; coverage text names missing files; drill lists funds holding AA or lower in rupees. Older tests of the Allocation page must not break; if one will, list it.

## 11. Report block
```
ANTIGRAVITY REPORT: debt-p2-t12
Files changed:
Strings used (all from mfCopy.ts): yes/no (list any missing string)
Token classes and chart slots used:
New props or exports added:
Older tests that will now fail (names):
Differences from the mockup you could not remove:
Gaps no task covers:
Anything needing the owner:
```

## 12. Paste-ready prompt
```
You are the frontend worker for Unifolio (Antigravity). Read, in order:
1. Docs/orchestration/ui-common-rules-antigravity.md
2. Docs/orchestration/wave-common-rules.md (wins where they differ)
3. Docs/orchestration/2026-12-04-debt-p2-t12-packet.md (your task)
Work only in C:\Users\Dell\ag-debt-p2-alloc on branch ag/debt-p2-alloc.
IMPORTANT: run NO shell commands at all: no wsl.exe, no npm or npx, no git, no tests, no type check, no lint, and never request a sandbox bypass. Claude runs all checks after you.
Do only this: read the packet and the files it names, edit only the allowed files with your file tools, re-read each once for syntax, imports and strings, then reply with the report block from the packet, nothing else. Use no wording of your own.
```

## Appendix A. Reference markup (verbatim, light), new regions only
Header, tiles and a bar row: `<div class="cd"><div class="fb" style="margin-bottom:14px"><div><span class="h3">Your debt</span><div class="xs mu" style="margin-top:2px">₹43.0 L across 9 funds · look-through of 8 (1 FMP file missing)</div></div><span class="seg"><span class="on">Debt type</span><span class="">Credit quality</span><span class="">Maturity</span></span></div><div class="g" style="grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:16px"><div style="border:1px solid var(--dv);border-radius:12px;padding:12px 14px"><div class="eyebrow">Weighted YTM</div><div class="mid " style="margin-top:4px;font-size:19px">7.02%</div></div> ... <div style="border:1px solid var(--dv);border-radius:12px;padding:12px 14px"><div class="eyebrow">If rates rise 1%</div><div class="mid neg" style="margin-top:4px;font-size:19px">≈ −₹81,700</div></div></div><div style="margin-bottom:11px"><div class="fb sm" style="margin-bottom:5px"><span class="f" style="gap:8px"><span class="dot" style="background:var(--c2)"></span><span class="b6">Overnight & liquid</span></span><span class="num bd">₹14.2 L · 33%</span></div><div class="bar"><i style="width:99%;background:var(--c2)"></i></div></div> ... <div class="xs mu">The rate estimate uses each fund's modified duration; it ignores convexity and credit moves and is not a forecast.</div></div>`
Credit view: `<div class="cd"><div class="fb" style="margin-bottom:12px"><span class="h3">Your debt · Credit quality</span><span class="seg"><span class="">Debt type</span><span class="on">Credit quality</span><span class="">Maturity</span></span></div><div class="bar" style="height:14px;border-radius:7px"><i style="width:31%;background:var(--c2)" title="Sovereign"></i><i style="width:57%;background:var(--c1)" title="AAA & A1+"></i><i style="width:7%;background:var(--c3)" title="AA"></i><i style="width:1%;background:var(--nt)" title="A & below"></i><i style="width:4%;background:var(--c6)" title="Cash & TREPS"></i></div><div class="f xs" style="flex-wrap:wrap;gap:6px 16px;margin-top:10px"><span class="f" style="gap:6px"><span class="dot" style="background:var(--c2)"></span>Sovereign <b class="num">31%</b></span> ...</div><table style="margin-top:16px"><thead><tr><th>AA and below, by fund</th><th>Debt type</th><th class="r">Your money in AA or lower</th><th class="r">Share of fund</th></tr></thead><tbody><tr><td><b>Alpha Corporate Bond</b></td><td><span class="chip k-m">Medium & long</span></td><td class="r">₹84,300</td><td class="r">11%</td></tr><tr><td><b>Crest Credit Risk</b></td><td><span class="chip k-m">Credit risk</span></td><td class="r">₹1,62,900</td><td class="r">58%</td></tr><tr><td><b>Delta Short Term</b></td><td><span class="chip k-m">Short term</span></td><td class="r">₹41,200</td><td class="r">6%</td></tr></tbody></table></div>`
