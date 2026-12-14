# Antigravity packet debt-p0-t10: class chip in Holdings and the arbitrage default on the Allocation card

**Worker:** Antigravity · **Open this folder:** `C:\Users\Dell\ag-debt-p0` · **Branch:** `ag/debt-p0` (cut from `batch/debt-p0-aux`, which holds the red tests) · **New clone**
**Parent:** `Docs/superpowers/plans/2026-12-02-debt-p0-classifier-plan.md`, Task 10. Owner decisions: Q2 (own "Arbitrage (cash-like)" slice by default, switch to show it as disclosed equity), Q3, spec sections 4 and 9.

## 1. What you may do (read this first)
You have no shell on this machine. **Run no commands at all.** Edit only the files named in section 9 with your file tools, re-read each edited file once for syntax, imports and strings, then reply with the report block. Claude runs every test, type check and screenshot after you.

## 2. Reference (the mockup wins over prose; where it is only illustrative, section 3 says what to keep)
Plan page `Docs/orchestration/2026-11-28-debt-funds-plan.html`, section 9. Extracted files in `Docs/orchestration/debt-mockups/` (open them as web pages): `HT/02-proposed.html` (Holdings table), `AL/02-proposed.html` (Allocation card, default state), `AL/03-proposed-arbitrage-as-disclosed-equity.html` (switch on). Routes `/portfolio/mutual-funds` and `/portfolio/mutual-funds/allocation`.

## 3. What the user sees
**A. Holdings table (`overview/HoldingsTable.tsx`).** The mockup is a simplified table; the live table keeps all its columns (Fund, Invested, Value, Gain, Returns, XIRR, Today). Change only the Category column:
- Header text `Category` becomes `Class · type` (use `CLASSIFICATION_COPY.columnHeader` from `mfCopy.ts`). Keep the header's existing classes and width.
- The cell (keep `data-testid="category"` on the `<td>`) holds one flex row with a 6px gap: a chip, then the type in small body text. Chip: `data-testid="debt-holdings-class-chip"`, the pill look of the mockup (`chip`): inline-flex, rounded-full, padding 2px 10px, 12px semibold. Text is the class label (Debt, Hybrid, Equity, Gold, Silver, Overseas, Other). Colours through existing token classes: **Debt** `bg-[var(--info-bg)] text-[var(--info-text)]`; **Hybrid** `bg-[var(--warn-bg)] text-[var(--warn-text)]`; every other class uses the neutral chip classes already used elsewhere in this feature (search for `rounded-full` chips in `mutual-funds/common/`), never a hex colour. When the row's `low_confidence` is true the chip gets `title={CLASSIFICATION_COPY.lowConfidenceTitle}`.
- The type text: `data-testid="debt-holdings-type-text"`, 11.5px, body colour (`text-[var(--shell-text-body)]`), content `DEBT_TYPE_LABELS[row.debt_type]` for debt types; for other classes a type text only when the row has one (Equity Savings shows `Equity savings` from the row's data); no type, no element.
- No Status column (that is a later plan). No other column changes.

**B. Allocation card (`allocation/AssetClassCard.tsx`, `allocationLogic.ts`).** Keep the card's structure (info line, coverage banner, chart toggle, drill). Change only:
- Default variant: when `data.arbitrage_funds.length > 0` the card shows `data.arbitrage_as_cash` by default; the checkbox is **unchecked** by default and means "show as disclosed equity" (checked shows `data.as_disclosed`). When there are no arbitrage funds there is no checkbox and no slice.
- Checkbox label text: `Show arbitrage as disclosed equity` (`CLASSIFICATION_COPY.arbitrageToggle`); keep `data-testid="arbitrage-toggle"`, `data-clickable` and `data-effect="switch"` and the existing label layout (the mockup draws a pill switch at the card's top right; the live checkbox style stays, this difference is accepted).
- The legend and donut gain an `arbitrage` slice labelled `Arbitrage (cash-like)` (`CLASSIFICATION_COPY.arbitrageSlice`), in the app's chart colour for slot 2 (the teal after green and blue; read `allocationLogic.ts` for the existing slot colours and add the entry the same way). Its legend entry stays a button like the others and carries `data-testid="debt-alloc-arbitrage-slice"`. `ASSET_LABELS` (an exhaustive record) needs the new key, which is why `allocationLogic.ts` is allowed.
- **Do not change** the existing `arbitrage-note` paragraph ("Applies to ... moves to Debt ..."): its wording is now inaccurate and the owner will approve new words; list it in your report.

## 4. Every string
`Class · type` · `Arbitrage (cash-like)` · `Show arbitrage as disclosed equity` · `Decided from the fund's name` · the eight debt-type labels (`DEBT_TYPE_LABELS`). All already in `mfCopy.ts`; **type no string literal in a component.**

## 5. DOM and test ids
`debt-holdings-class-chip`, `debt-holdings-type-text` (new), `category` (existing, kept), `arbitrage-toggle` (existing), `debt-alloc-arbitrage-slice` (new). Buttons keep `data-clickable` and `data-effect`.

## 6. States
Holdings: debt index fund (`Debt` chip, `Target maturity`); Equity Savings (`Hybrid` warn chip); low-confidence row (chip has the title). Allocation: default (arbitrage slice shown, toggle unchecked, Equity 55.0%, Arbitrage 5.0%); toggle checked (no slice, Equity 58.0%, Debt 35.0%); no arbitrage funds (no toggle, no slice). Fixtures: `fixtures/classification.ts`.

## 7. Tokens
Only token classes (`--info-*`, `--warn-*`, `--shell-*`, `--ui-*`, `--c1` to `--c7` for chart slots). No hex.

## 8. Accessibility
The chip is text, not a button. The checkbox keeps its label association and `aria-checked`. The legend buttons keep their keyboard behaviour.

## 9. Allowed files and forbidden files
**Allowed:** `frontend/src/features/mutual-funds/overview/HoldingsTable.tsx`, `frontend/src/features/mutual-funds/allocation/AssetClassCard.tsx`, `frontend/src/features/mutual-funds/allocation/allocationLogic.ts`, and a CSS or token file only if a chip class truly needs one (say so in the report).
**Forbidden:** every test file (red tests are fixed), `mfCopy.ts`, `types.ts`, `fixtures/**`, `backend/**`, any other component, any existing string.

## 10. Red tests (already written, do not edit)
`HoldingsTable.test.tsx` and `AssetClassCard.test.tsx`, the cases under `describe("debt classification")`: 7 tests, currently failing. Older tests that still assert the `Category` header or the old arbitrage behaviour will fail after your change: do not edit them; list their names in your report and Claude has them updated.

## 11. Report block
```
ANTIGRAVITY REPORT: debt-p0-t10
Files changed:
Strings used (all from mfCopy.ts): yes/no
Token classes used for Debt / Hybrid / neutral chips:
Chart colour used for the arbitrage slice:
Older tests that will now fail (names):
Differences from the mockup you could not remove:
Anything needing the owner:
```

## 12. Paste-ready prompt
```
You are the frontend worker for Unifolio (Antigravity). Read, in order:
1. Docs/orchestration/ui-common-rules-antigravity.md
2. Docs/orchestration/wave-common-rules.md (wins where they differ)
3. Docs/orchestration/2026-12-04-debt-p0-t10-packet.md (your task)
Work only in C:\Users\Dell\ag-debt-p0 on branch ag/debt-p0.
IMPORTANT: run NO shell commands at all: no wsl.exe, no npm or npx, no git, no tests, no type check, no lint, and never request a sandbox bypass. Claude runs all checks after you.
Do only this: read the packet and the files it names, edit only the three allowed files with your file tools, re-read each once for syntax, imports and strings, then reply with the report block from the packet, nothing else. Use no wording of your own.
```

## Appendix A. Reference markup (verbatim, light), new regions only
Holdings, one row: `<tr><td><b>Delta CRISIL-IBX Gilt Apr 2029 Index Fund</b></td><td><span class="f" style="gap:6px"><span class="chip k-i">Debt</span><span class="xs bd">Target maturity</span></span></td><td class="r">...</td></tr>`; Hybrid row: `<span class="chip k-w">Hybrid</span><span class="xs bd">Equity savings</span>`.
Allocation legend row: `<div class="rw sm" style="padding:7px 0"><span class="f" style="gap:8px"><span class="dot" style="background:var(--c2)"></span>Arbitrage (cash-like)</span><span class="num b6">5%</span></div>`; donut order Equity, Debt, Arbitrage (cash-like), Gold, Others.
