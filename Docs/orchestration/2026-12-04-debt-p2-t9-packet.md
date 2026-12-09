# Antigravity packet debt-p2-t9: debt cards on the fund page (Overview tab)

**Worker:** Antigravity · **Open this folder:** `C:\Users\Dell\ag-debt-p2-fund` · **Branch:** `ag/debt-p2-fund` (cut from `batch/debt-p2-rt` AFTER P2 Task 8 is committed there, so the red tests and fixtures exist) · **New clone**
**Parent:** `Docs/superpowers/plans/2026-12-02-debt-p2-screens-plan.md`, Task 9. Spec: `Docs/orchestration/2026-11-28-debt-funds-plan.html`, section 9, mockup set `FP`.

## 1. What you may do (read this first)
You have no shell on this machine. **Run no commands at all.** Edit only the files named in section 9 with your file tools, re-read each edited file once for syntax, imports and strings, then reply with the report block. Claude runs every test, type check and screenshot after you.

## 2. Reference (the mockup wins over prose; where it is only illustrative, section 3 says what to keep)
Extracted files in `Docs/orchestration/debt-mockups/` (open as web pages): `FP/02-proposed-top-of-page.html` (a corporate bond fund) and `FP/04-proposed-liquid-fund.html` (money-market content). Route `/funds/<schemeId>`, Overview tab. The mockup is simplified: the live Overview page keeps every card it has today; only the debt additions below are new.

## 3. What the user sees (only when the composition response says `kind` is `debt`)
An equity fund's page must stay exactly as it is today.

**A. Stat band (`overview/StatBand.tsx`).** Two more cells at the end of the figures: `YTM` and `Mod. duration`, label in the eyebrow style of the other cells, value in the info colour (`text-[var(--info-text)]`). Values come from `composition.debt_profile.ytm` (shown as a percent with two decimals, `7.38%`) and `modified_duration` (`3.1 yrs`, one decimal). `OverviewPage` already loads `composition`; pass it to `StatBand` as a new optional prop (`composition?`), and show the cells only when `kind === "debt"` and the value is not null (no placeholder cell for a null).

**B. Right column, debt funds only (`overview/OverviewPage.tsx`).** Three new cards come first in the right column, in this order, then the existing Details, Risk and Allocation cards unchanged:
1. **Debt profile** (`DebtProfileBand`, `data-testid="debt-fund-profile-band"`): header row (`h3` title `Debt profile`, right-aligned small muted line with the basis, for example "From the fund house's portfolio file, 31 Oct 2026", built from the `as_of` and `basis` data); a 3-column grid (14px row gap, 18px column gap) of six cells, each cell an eyebrow label over a 18px value (`data-testid="debt-fund-profile-cell"`): `Portfolio YTM`, `Mod. duration`, `Macaulay duration`, `Avg maturity`, `Risk class (PRC)` (shown as the cell, for example `B-III`, from `prc_rate_class` and `prc_credit_class`), `Riskometer` (words from the number). A cell whose `basis` is `computed` or `factsheet` shows a small chip `Computed` or `Factsheet` (`data-testid="debt-fund-basis-chip"`); a cell with a null value shows its reason sentence (from `state_notes`, matched as the Task 8 tests expect) instead of a value. Below the grid, a small muted line with the PRC sentence (not for liquid funds).
2. **Credit quality** (`CreditQualityBar`, `data-testid="debt-fund-credit-bar"`): header row (title, muted subtitle `Share of the fund`); a stacked bar 14px high with radius 7, one segment per row of `allocation_rating` (width = percentage, `title` = label); a legend row below (dot, label, bold percent), wrapping, 6px/16px gaps. Segment colours by bucket key, using the chart slot variables: sovereign `--c2`, AAA and A1+ `--c1`, AA `--c3`, A and below `--nt`, cash and TREPS `--c6`, unrated a neutral token.
3. **Maturity ladder** (`MaturityLadder`, rows `data-testid="debt-fund-ladder-row"`): header row (title, muted subtitle `When the fund's bonds pay back`); one row per `allocation_maturity` item: a small row with a dot, the label (semibold) at left and the bold percent at right, over an 8px bar whose width is the percentage doubled (so 38% draws 76%), colour `--c3`, 11px gap between rows. The labels come from the data (the backend sends day labels for a liquid fund and year labels otherwise).

**C. Top holdings (`overview/TopHoldings.tsx`).** For `kind === "debt"` it shows bond columns and the data from `bond_top10`; for any other kind it renders exactly as today. Table (`data-testid="debt-fund-bond-table"`): headers `Instrument`, `Rating`, `Type`, `Yield`, `Matures`, `% of fund` (Yield, `% of fund` right aligned). Cells: instrument name bold; rating as a chip (`SOV` for sovereign in the info chip colours, the AA bucket in the warn chip colours, every other rating in the positive chip colours, an unrated row shows `NR` in neutral); type muted (G-Sec, Bond, NCD, T-bill, CD, CP from `instrument_kind`); yield with two decimals and `%`; maturity as `14 Aug 2033`; share with one decimal and `%` in bold. A row with no yield or date shows `—`. The card's header link reads `All N holdings` where N is the real count (the existing dialog opens as today; the dialog's own columns are not part of this packet).

**Not in this packet** (leave them alone): the fund-page header chip `Debt · Medium & long`, the Fund allocation tabs, the score card, the Investment details row, the late-data banner (Task 10); the peer median and benchmark table (a later plan). If you see a gap between the mockup and the page that no task covers, list it in your report.

## 4. Every string
Only the strings in `fundCopy.ts` and the response data: card titles `Debt profile`, `Credit quality`, `Maturity ladder`, `Top holdings`; subtitles `Share of the fund`, `When the fund's bonds pay back`; the six profile labels; the chips `Computed`, `Factsheet`; the table headers; `All N holdings`; `YTM`, `Mod. duration`. **Type no string literal in a component**; if a string you need is not in `fundCopy.ts`, list it in your report instead of inventing it.

## 5. DOM and test ids
`debt-fund-profile-band`, `debt-fund-profile-cell`, `debt-fund-basis-chip`, `debt-fund-credit-bar`, `debt-fund-ladder-row`, `debt-fund-bond-table`. Interactive items keep `data-clickable` and `data-effect`. The red tests in section 10 are the contract.

## 6. States
Corporate bond fund (all three cards, five-row bond table); liquid fund (day labels in the ladder, CP, CD and T-bill types, no PRC sentence); a fund with partial data (some cells show the reason sentence, the others show values); a debt fund with no file (the three cards show their reason sentence in place of data, never a blank card). Equity fund: nothing changes. Fixtures: `fixtures/debtFund.ts`.

## 7. Tokens
Only token classes and variables (`--info-*`, `--warn-*`, `--pos-*`, `--ui-*`, `--c1` to `--c6`, `--nt`). No hex colours.

## 8. Accessibility
The stacked bar has an accessible name listing the segments; the ladder rows are a list; the bond table keeps header cells with scope; chips are text, not buttons.

## 9. Allowed files and forbidden files
**Allowed:** `frontend/src/features/individual-fund/overview/StatBand.tsx`, `overview/TopHoldings.tsx`, `OverviewPage.tsx`, and these new files in `overview/`: `DebtProfileBand.tsx`, `CreditQualityBar.tsx`, `MaturityLadder.tsx`; a CSS or token file only if a class truly needs one (say so in the report).
**Forbidden:** every test file, `fundCopy.ts`, `types.ts`, `api.ts`, `fixtures/**`, `backend/**`, `FundPageFrame.tsx`, `FundAllocation.tsx`, `InvestmentDetails.tsx`, any existing string.

## 10. Red tests (already written by Codex in Task 8, do not edit)
The three card files (`DebtProfileBand.tsx`, `CreditQualityBar.tsx`, `MaturityLadder.tsx`) already exist as EMPTY files: write the component into each and export it by the exact name the matching `*.test.tsx` imports (read each test for its props and test ids). The tests for this packet are `DebtProfileBand.test.tsx`, `CreditQualityBar.test.tsx`, `MaturityLadder.test.tsx`, `TopHoldings.debt.test.tsx` and `OverviewPage.debt.test.tsx`. The stat band's two new cells have no red test: build them as section 3A says and Claude checks them by screenshot.
In `StatBand.test.tsx`, `TopHoldings.test.tsx`, `OverviewPage.test.tsx` and the three new component test files next to your new components: the cases for `DebtProfileBand`, `CreditQualityBar`, `MaturityLadder`, the bond table and "chooses debt cards by kind and leaves an equity fund unchanged". Older tests that assert the old layout must not break; if one will, list it.

## 11. Report block
```
ANTIGRAVITY REPORT: debt-p2-t9
Files changed:
Strings used (all from fundCopy.ts): yes/no (list any missing string)
Token classes used for the chips and the bar segments:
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
3. Docs/orchestration/2026-12-04-debt-p2-t9-packet.md (your task)
Work only in C:\Users\Dell\ag-debt-p2-fund on branch ag/debt-p2-fund.
IMPORTANT: run NO shell commands at all: no wsl.exe, no npm or npx, no git, no tests, no type check, no lint, and never request a sandbox bypass. Claude runs all checks after you.
Do only this: read the packet and the files it names, edit only the allowed files with your file tools, re-read each once for syntax, imports and strings, then reply with the report block from the packet, nothing else. Use no wording of your own.
```

## Appendix A. Reference markup (verbatim, light), new regions only
Debt profile card: `<div class="cd"><div class="fb" style="margin-bottom:12px"><span class="h3">Debt profile</span><span class="xs mu">From the fund house's portfolio file, 31 Oct 2026</span></div><div class="g" style="grid-template-columns:repeat(3,1fr);gap:14px 18px"><div><div class="eyebrow">Portfolio YTM</div><div class="mid" style="margin-top:3px;font-size:18px">7.38%</div></div> ... five more cells ...</div><div class="xs mu" style="margin-top:12px">PRC B-III: moderate interest-rate risk, relatively high credit risk allowed by the scheme rules (the limit, not what it holds now).</div></div>`
Credit quality: `<div class="bar" style="height:14px;border-radius:7px"><i style="width:22%;background:var(--c2)" title="Sovereign"></i><i style="width:63%;background:var(--c1)" title="AAA & A1+"></i><i style="width:9%;background:var(--c3)" title="AA"></i><i style="width:2%;background:var(--nt)" title="A & below"></i><i style="width:4%;background:var(--c6)" title="Cash & TREPS"></i></div><div class="f xs" style="flex-wrap:wrap;gap:6px 16px;margin-top:10px"><span class="f" style="gap:6px"><span class="dot" style="background:var(--c2)"></span>Sovereign <b class="num">22%</b></span> ...`
Maturity ladder row: `<div style="margin-bottom:11px"><div class="fb sm" style="margin-bottom:5px"><span class="f" style="gap:8px"><span class="dot" style="background:var(--c3)"></span><span class="b6">1 to 3 years</span></span><span class="num bd">38%</span></div><div class="bar"><i style="width:76%;background:var(--c3)"></i></div></div>`
Top holdings table: `<div class="cd" style="padding:8px 20px"><div class="fb" style="padding:10px 0"><span class="h3">Top holdings</span><span class="sm lnk">All 64 holdings</span></div><table><thead><tr><th>Instrument</th><th>Rating</th><th>Type</th><th class="r">Yield</th><th>Matures</th><th class="r">% of fund</th></tr></thead><tbody><tr><td><b>7.18% GOI 2033</b></td><td><span class="chip k-i">SOV</span></td><td class="mu">G-Sec</td><td class="r">6.52%</td><td>14 Aug 2033</td><td class="r b6">9.4%</td></tr><tr><td><b>7.55% REC Ltd</b></td><td><span class="chip k-pos">AAA</span></td><td class="mu">Bond</td><td class="r">7.21%</td><td>10 May 2030</td><td class="r b6">6.8%</td></tr> ... <tr><td><b>8.65% Aadhar Housing Finance</b></td><td><span class="chip k-w">AA</span></td> ...`
Stat band cells: `<div style="border-left:1px solid var(--dv);padding-left:16px"><div class="eyebrow">YTM</div><div class="mid " style="margin-top:4px;color:var(--it)">7.38%</div></div>` and the same with `Mod. duration` and `3.1 yrs`.
