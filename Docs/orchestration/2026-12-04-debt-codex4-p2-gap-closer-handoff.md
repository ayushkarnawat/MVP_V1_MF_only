# Handoff: debt-codex4-p2-gap-closer (Codex-4: copy, types and wiring gaps left by the Antigravity builds)
**Status:** OPEN (4 Dec 2026, wave 2). **Parent plan:** `Docs/superpowers/plans/2026-12-02-debt-p2-screens-plan.md` (Tasks 9, 10, 12 follow-up); rules `Docs/orchestration/2026-12-04-debt-common-rules.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-debt-p2-rt` (branch `batch/debt-p2-rt`, now holding Tasks 8 to 12). Never in the main checkout. **Worker:** Codex. **Committer:** Claude. Claude runs vitest, tsc, oxlint (you cannot).
**Read first:** `ui-common-rules-codex.md`, `wave-common-rules.md`, the common rules above, then the three packets `2026-12-04-debt-p2-t9-packet.md`, `-t10-packet.md`, `-t12-packet.md`.

## Goal
Make these 6 failing tests pass and close the gaps below, without touching any test except where stated, and without changing any equity behaviour.
Failing now: `FundAllocation.debt.test.tsx` (tabs), `InvestmentDetails.debt.test.tsx` (Debt type row), `StatBand.debt.test.tsx` (3 cases), `mutual-funds/guards.test.ts` (scan list).

## Work list (edit only these areas)
1. **Copy (strings in constants, never typed in a component).** In `individual-fund/fundCopy.ts` add: `Unifolio score`, `Debt type`, `Category`, `Unknown`, `Unrated bonds`, `Class`, the six riskometer words, the three PRC risk words (`relatively low`, `moderate`, `relatively high`), the instrument kind labels (`G-Sec`, `Bond`, `NCD`, `T-bill`, `CD`, `CP`) and `NR`. In `mutual-funds/mfCopy.ts` (`YOUR_DEBT_COPY`) add the `yrs` suffix, the `≈` prefix, the unknown-tile dash, the subtitle variant with no missing files, and an empty message for the Maturity view. Then replace the literals in `DebtProfileBand.tsx`, `TopHoldings.tsx`, `NotScoredCard.tsx`, `DebtStateNotes.tsx`, `DebtCard.tsx`, `DebtDrill.tsx` with these constants (string constants only; no logic change). Add the missing `--nt` token to `palette-tokens.css` (light and dark) using the neutral grey the other tokens use, and drop the `var(--nt, ...)` fallbacks.
2. **Types.** `individual-fund/types.ts`: add `debt_type: { key: string; label: string } | null` to the debt profile block of `CompositionResponse` (the label drives the Investment details row). `mutual-funds/types.ts` `DebtLookThrough`: add `by_maturity` (same row shape as `by_type`) and `credit_funds: DebtCreditFundRow[]` (the AA-or-lower rows per fund). These fields are PROVISIONAL: the backend does not send them yet (P2 Tasks 2, 4, 6); mark each with a one-line comment and list them under "Backend asks" in your report. Keep them optional so old responses still type-check.
3. **Wiring.** `StatBand.tsx`: `composition` prop becomes `CompositionResponse | null` (the test passes the data, not a section); `OverviewPage.tsx` passes `composition.status === "ready" ? composition.data : null`. `InvestmentDetails.tsx`: for a debt fund add the `Debt type` row after `Category` (add the `Category` row only if the debt test needs it; equity rows unchanged). `Segmented.tsx` (shared, additive only): accept an optional `optionTestId` prop applied to each option button; `FundAllocation.tsx` passes `debt-fund-allocation-tab` for the debt tabs and the wrapper testid goes. `NotScoredCard`: add the `Unifolio score` heading. `DebtStateNotes`: add the `Unknown`, `Unrated bonds`, `Class` labels from copy. `AllocationPage.tsx`: pass `creditFunds={data.credit_funds}` to `DebtCard` and render the Maturity view from `by_maturity` when present.
4. **Guards test (authorised edit).** `mutual-funds/guards.test.ts` "scans the files the packets create": add `allocation/DebtCard.tsx` and `allocation/DebtDrill.tsx` to the expected list (nothing else in that file).

## Out of scope
No backend. No other test edits. No hex colours. No new endpoints.

## Report
CODEX REPORT block (`wave-common-rules.md`): files changed, tests run or BLOCKED, "Backend asks" (the provisional fields), open questions, drift.
