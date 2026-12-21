# Handoff: gre-h-rt5 (H-RT5: red tests for valuation, loan, rent and Ready Reckoner, cards A-R3, A-R4 and A-R5)
**Status:** OPEN (started early, 10 Dec night). **Plan:** front-end plan, "Task H-RT1 to H-RT6", the H-RT5 row (eleven required test names), and the cards A-R3, A-R4, A-R5; rules `2026-12-10-gre-common-rules.md` (including "Fewer blocked reports"); front-end rules `ui-common-rules-codex.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-gre-f1`, branch `batch/gre-h-rt5` (cut from `batch/gre`). Worker: Codex. No shell, no git. **You cannot run the front-end checks.**
**Read first:** `ui-common-rules-codex.md`, `wave-common-rules.md`, the common rules, the plan row and the three cards, `2026-12-10-gre-h-rt4-handoff.md` and its merged tests (`frontend/src/features/real-estate/{AddPropertyFlow,PropertyCard,RealEstateDashboardPage}.test.tsx`: copy their style, imports, `afterEach(cleanup)`, formatter use), the merged foundation (`features/assets-shared/`, `features/real-estate/realEstateCopy.ts`, `lib/format.ts`, `lib/dataDates.ts`), the mockup states (manifest `Docs/orchestration/gre-mockups/manifest.json`, sets R6, R7, V8, W9, R8, R9, V9, V10, W6, R10, R11, W7, W10: open each state's `.html`, which embeds the numbered notes).
## Task queue
Write failing component tests, one per required test name, in `frontend/src/features/real-estate/`. Fixtures are copied **unchanged** from `backend/tests/fixtures/gre/payloads/` into `frontend/src/features/real-estate/fixtures/` (as H-RT4 did): `re_loan.json`, `re_rent.json`, `re_rent_check.json`, `re_index_check.json`, `re_index_revised.json`, `re_update_value_sheet.json`, `re_past.json` (only if a test uses it); `re_property_valuation.json` is already there (its `ready_reckoner` block gives the typed-rate card result, `rr_source: "placeholder"`). Required names (verbatim from the plan row):
- `valuation tab shows value, source badge, index estimate and net value (R6)`
- `update sheet Save disabled until a source chip is chosen (R7)` (chips Self-estimated, Broker estimate, Valuation report, Ready Reckoner, Index estimate, Other)
- `index label shows quarter and "Lower confidence" chip (W9)`; `"Keep my value fixed" toggle (W9)`
- `one-tap check buttons Keep, Use, Enter, "I know the rate per sq ft" (V8)`
- `loan panel solves any three of four (V9, R8)`; `borrower share chips (W6)`
- `outside co-owner entered as relation, no name field (R11, W6)`
- `rent panel and rent check (R9, V10)`
- `Ready Reckoner typed-rate card and Delhi category picker, result text "Reference rate for stamp duty, not market value" (R10, W10)`
- `combined reminder message and family limit (W7)`
## Component names (the plan's, do not invent others; import from `frontend/src/features/real-estate/`)
- A-R3: `PropertyValuationTab`, `UpdateValueSheet`, `IndexCheckCard`, `IndexEstimateBlock`.
- A-R4: `LoanPanel`, `LoanSolveSheet`, `RentExpensesPanel`, `RentCheckCard`, `OwnershipRelationRow`, `BorrowerShareChips`.
- A-R5: `ReadyReckonerCard`, `OwnershipSplitEditor`, `PropertyReminderCard` (buttons Update value, Keep this value, Snooze for 3 months), `RemindersSettingsBlock`.
Reuse the existing `Modal`, `SourceBadge`, `StatusChip`. Test ids: `re-<screen>-<element>` from the mockup elements. Money through `formatRupees` and `formatCompactRupees`, never `toFixed`; wording from `realEstateCopy.ts` or the mockup; wording not yet approved goes under "New copy for owner review".
## Decisions already taken
- No API route exists for the one-tap check, the Ready Reckoner card or reminders (`GET /real-estate/estimate` is the only index route; the loan solve is `POST /loans/solve`, returning `{amount, emi, rate, months}`): tests drive the components through props and callbacks, never `fetch`.
- `re_rr_delhi.json` (named by card A-R5) does not exist (MISSING): create a small hand-made copy in `fixtures/` shaped like `ReferenceCard` in `backend/app/services/real_estate/rr_card.py` (`label, disclaimer, rate, unit, area_basis, reference_value, difference_pct, zone_ref`) plus the category letters `A` to `H` from `zone_picker`; Delhi's rate is a placeholder until the table is signed. Do the same for a hand-made `re_reminders.json` (W7: one combined message, family limit lines). Say in the report which fixtures are hand-made.
- Every test must fail only because the component is missing, not because of a typo or a bad import of something that exists.
## What the plan leaves to you
Props and file names beyond the component names above; decide and report. **End your report with a "Component contract" list (component, props each test passes)** so the Antigravity packets adopt it exactly. Report line: CODEX REPORT: H-RT5.
