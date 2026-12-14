# Antigravity packet debt-p2-t10: debt fund page states, allocation tabs and the score card

**Worker:** Antigravity · **Open this folder:** `C:\Users\Dell\ag-debt-p2-states` · **Branch:** `ag/debt-p2-states` (cut from `batch/debt-p2-rt` AFTER Task 9 is merged into it, so the debt cards and Task 8's red tests exist) · **New clone**
**Parent:** `Docs/superpowers/plans/2026-12-02-debt-p2-screens-plan.md`, Task 10. Spec: `Docs/orchestration/2026-11-28-debt-funds-plan.html`, section 9, mockup sets `FP` and `UK`.

## 1. What you may do (read this first)
You have no shell on this machine. **Run no commands at all.** Edit only the files named in section 9 with your file tools, re-read each edited file once for syntax, imports and strings, then reply with the report block. Claude runs every test, type check and screenshot after you.

## 2. Reference (the mockup wins over prose; where it is only illustrative, section 3 says what to keep)
Extracted files in `Docs/orchestration/debt-mockups/` (open as web pages): `FP/03-proposed-lower-half.html` (allocation tabs, score card, Investment details), `FP/05-proposed-late-or-partial-data.html` and `UK/01-a-fund-with-partial-data.html` (late banner, where each number comes from, the unknown-and-why rows, the low-confidence chip). Route `/funds/<schemeId>`, Overview tab. `UK/02` (matured plan with no price) is not in this packet. Everything below applies only when the composition response says `kind` is `debt`; an equity fund must stay exactly as it is today.

## 3. What the user sees
**A. Fund allocation tabs (`overview/FundAllocation.tsx`).** For a debt fund the three tabs are `Rating`, `Instrument`, `Maturity` (the default tab is Instrument, as in the mockup; the equity tabs stay for other kinds). Each tab lists rows from `allocation_rating`, `allocation_instrument` or `allocation_maturity` (key, label, percentage): per row a flex line with a dot, the label (semibold, small) at left and the bold percent at right, over an 8px bar whose width is the percentage doubled (61% draws 100% at most, 18% draws 36%), 11px gap between rows, each row's colour from the chart slot variables (`--c1` to `--c7`, in the order the rows arrive). The existing slice dialog is not used for the debt tabs.

**B. Score card (`overview/NotScoredCard.tsx`, new).** For a debt fund the Unifolio score card is replaced by a card with title `Unifolio score` and an info banner (`data-testid="debt-fund-not-scored"`): bold `Not scored yet.` followed by the reason sentence from the copy file. Render it where the equity fund's score is drawn today (the existing `ScoreCard` stays untouched for equity funds).

**C. Investment details (`overview/InvestmentDetails.tsx`).** For a debt fund add one row `Debt type` after `Category` (label muted, value bold, from the debt type label in the data, for example `Medium & long`). Nothing else in this card changes.

**D. States (`overview/DebtStateNotes.tsx`, new).** Reads `state_notes` from the composition response (card key, reason, sentence) and the data dates:
1. **Late-file banner** (`data-testid="debt-fund-late-banner"`): a warning banner above the cards: "The October portfolio file from Alpha Mutual Fund is not in yet. Holdings and credit quality below are from **30 Sep 2026**." The month, fund house and date come from the data; the sentence frame is in the copy file.
2. **Where each number comes from** (shown when any debt metric has a basis other than the portfolio file): a card with title and one row per source (muted small label left, value right: for example `Portfolio YTM, durations, avg maturity` and `Factsheet, 31 Oct`).
3. **Unknown and why rows** (`data-testid="debt-fund-state-row"`): when a profile value is unknown, a row with the label, the word `Unknown` in bold and the reason sentence from `state_notes` in small muted text under it. When some bonds have no rating, a row `Unrated bonds` with `N% of the fund` and its sentence.
4. **Low-confidence class chip**: when the class came from the fund's name, a small card `Class` with the chip `Debt · from the name` (warn colours) and its sentence (the fund is in no scheme master, so its class comes from its name). Show it only when the data carries that note.

## 4. Every string
Only strings from `fundCopy.ts` and response data: `Rating`, `Instrument`, `Maturity`, `Debt type`, `Unifolio score`, `Not scored yet.`, the reason sentence of the score card (`Our score covers diversified equity funds for now; parts like P/E and benchmark capture do not apply to bonds. A debt score is planned.`), the late-banner frame, `Where each number comes from`, `Unknown`, `Unrated bonds`, `Debt · from the name`, and the six reason sentences of spec section 11. **Type no string literal in a component**; list any missing string in your report instead of inventing it.

## 5. DOM and test ids
`debt-fund-allocation-tab` (each tab button), `debt-fund-not-scored`, `debt-fund-state-row`, `debt-fund-late-banner`. Tabs keep the existing `Segmented` component and its behaviour. Interactive items keep `data-clickable` and `data-effect`.

## 6. States
Normal corporate bond fund (three tabs, not-scored card, Debt type row, no banner); partial data (late banner, Where each number comes from, Unknown rows with reasons, Unrated bonds row); low-confidence class (the Class chip card); debt fund with no file (the tabs show the reason sentence instead of rows). Equity fund: unchanged. Fixtures: `fixtures/debtFund.ts`.

## 7. Tokens
Only token classes and variables (`--info-*`, `--warn-*`, `--ui-*`, `--c1` to `--c7`). No hex colours.

## 8. Accessibility
Tabs keep the Segmented group role and `aria-pressed`; the late banner has `role="status"`; Unknown rows are plain text (not colour alone).

## 9. Allowed files and forbidden files
**Allowed:** `frontend/src/features/individual-fund/overview/FundAllocation.tsx`, `overview/InvestmentDetails.tsx`, `OverviewPage.tsx` (only to place the banner, the state cards and the not-scored card for debt funds, on top of Task 9's merged work), and the new files `overview/NotScoredCard.tsx` and `overview/DebtStateNotes.tsx`; a CSS or token file only if a class truly needs one (say so in the report).
**Forbidden:** every test file, `fundCopy.ts`, `types.ts`, `api.ts`, `fixtures/**`, `backend/**`, `StatBand.tsx`, `TopHoldings.tsx` and Task 9's three card components, any existing string.

## 10. Red tests (already written by Codex in Task 8, do not edit)
`FundAllocation.test.tsx` (the debt tabs case), `NotScoredCard.test.tsx`, the partial-data and late-banner cases (`OverviewPage.test.tsx` and `DebtStateNotes.test.tsx`), `InvestmentDetails.test.tsx` (the Debt type row). Older tests that assert the old layout must not break; if one will, list it.

## 11. Report block
```
ANTIGRAVITY REPORT: debt-p2-t10
Files changed:
Strings used (all from fundCopy.ts): yes/no (list any missing string)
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
3. Docs/orchestration/2026-12-04-debt-p2-t10-packet.md (your task)
Work only in C:\Users\Dell\ag-debt-p2-states on branch ag/debt-p2-states.
IMPORTANT: run NO shell commands at all: no wsl.exe, no npm or npx, no git, no tests, no type check, no lint, and never request a sandbox bypass. Claude runs all checks after you.
Do only this: read the packet and the files it names, edit only the allowed files with your file tools, re-read each once for syntax, imports and strings, then reply with the report block from the packet, nothing else. Use no wording of your own.
```

## Appendix A. Reference markup (verbatim, light), new regions only
Allocation row: `<div style="margin-bottom:11px"><div class="fb sm" style="margin-bottom:5px"><span class="f" style="gap:8px"><span class="dot" style="background:var(--c1)"></span><span class="b6">Corporate bonds & NCDs</span></span><span class="num bd">61%</span></div><div class="bar"><i style="width:100%;background:var(--c1)"></i></div></div>` (next rows: Government securities 18%, State loans (SDL) 4%, Securitised debt (PTC) 9%, CDs & CP 4%, TREPS & cash 4%).
Score card: `<div class="cd"><div class="h3">Unifolio score</div><div class="ban b-i" style="margin-top:10px"><span><b>Not scored yet.</b> Our score is built for equity funds; parts like P/E and benchmark capture do not apply to bonds. A debt score is planned.</span></div></div>` (the shipped sentence is the one in section 4, changed on 3 Dec for the equity-only Scorer V2.0).
Investment details rows: `<div class="rw"><span class="bd">Category</span><b>Corporate Bond Fund</b></div><div class="rw"><span class="bd">Debt type</span><b>Medium & long</b></div>`.
Late banner: `<div class="ban b-w" style="margin-bottom:16px"><span>The October portfolio file from Alpha Mutual Fund is not in yet. Holdings and credit quality below are from <b>30 Sep 2026</b>.</span></div>`.
Unknown row: `<div class="rw" style="align-items:flex-start"><span class="bd" style="min-width:170px">Modified duration</span><span style="flex:1"><b>Unknown</b><div class="xs mu" style="margin-top:3px">The file has no duration summary and the October factsheet is not in yet. Shown when either arrives.</div></span></div>`; with a value and basis: `<b>7.41%</b> <span class="chip k-m">Computed</span><div class="xs mu" style="margin-top:3px">Computed from the rows of the 30 Sep file.</div>`.
Where each number comes from: `<div class="cd"><div class="h3">Where each number comes from</div><div class="rw sm"><span class="bd">Portfolio YTM, durations, avg maturity</span><span>Factsheet, 31 Oct</span></div><div class="rw sm"><span class="bd">Credit quality, instruments, maturity ladder</span><span>Portfolio file, 30 Sep</span></div><div class="rw sm"><span class="bd">Rating of 3 bonds</span><span>Not in file, shown as Unrated</span></div></div>`.
Low-confidence class: `<div class="cd"><div class="h3" style="margin-bottom:8px">Class</div><div class="f" style="gap:8px"><span class="chip k-w">Debt · from the name</span></div><div class="xs mu" style="margin-top:8px">This fund is in no scheme master, so its class comes from its name, not its category.</div></div>`.
