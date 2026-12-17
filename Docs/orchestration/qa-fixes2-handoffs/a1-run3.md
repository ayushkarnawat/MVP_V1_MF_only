# Packet a1-run3: report dialog "Run in background" with a top-bar chip (R2-3, option A, owner: "whatever you recommend")

**Folder to open:** `C:\Users\Dell\ag-q2-a1` (NOT ag-q-a1). **Branch:** `batch/q2-a1-ui` (reuse; run 2 must be finished and merged first). **Worker:** Antigravity (frontend only). Rules and no-shell/no-git rules as in a1-run1. Do not touch `backend/**`. Do not stop for small drift: follow the code, list it under decisions.
**Mockup:** `Docs/orchestration/qa-fixes2-mockups/mk-3.html` (png light and dark). Build panel **A**. The strings in that panel are owner-approved by approving the mockup: `Preparing your report... 62%` (the number is the live progress) and `Your report is ready. Open`. The button label is the app's existing `Run in background` (already used in the Analytics export dialog).

## Problem (QA RT-04)
The Tax report progress dialog (`frontend/src/components/reports/ReportProgress.tsx`, shown by `ReportJobFlow.tsx`) says "You can keep using Unifolio. The report goes to Vault > Reports when it's ready." (`reportsCopy.ts` `keepUsing`) but its only button is Cancel, and the dialog blocks the page.

## Task A1-9
Files: `frontend/src/components/reports/ReportProgress.tsx`, `ReportJobFlow.tsx`, `reportsCopy.ts` (add two strings), `frontend/src/lib/reports/useReportJob.ts` (read first; do not change its public behaviour), new `frontend/src/components/reports/BackgroundReports.tsx` (+ small store file `backgroundReports.ts`), `frontend/src/shell/layout/TopBar.tsx` (render the chip), `frontend/src/shell/layout/AppLayout.tsx` (mount the host once). Tests next to each.
- While the job is running, `ReportProgress` shows a second button `Run in background` beside Cancel. Clicking it hands the running `ReportJob` to a module-level store (`backgroundReports.ts`, `useSyncExternalStore`), then calls `onClose()` so the dialog closes and the page is usable. Cancel behaves exactly as today.
- `BackgroundReports` (mounted once in `AppLayout`, outside any page) follows each handed-over job with `useReportJob` and exposes `{stage, percent}` to the chip. `TopBar` renders a small chip (copy and look from mockup 3 panel A, tokens only, no new colours): `Preparing your report... {percent}%`. When the job is ready: the chip becomes `Your report is ready. Open` and opens the saved report (reuse the same navigation `onDone` / `downloadAgain` use today; the report also stays in Vault > Reports). When the job fails, show the existing failure copy from `ReportProgress`. The chip disappears after the user opens it or dismisses it with the existing Esc/close pattern; a page reload drops the chip (the report still lands in Vault > Reports).
- Tests (exact names): `run_in_background_closes_dialog_and_keeps_job`, `cancel_still_cancels`, `chip_shows_percent_while_running`, `chip_becomes_ready_link_and_opens_report`, `chip_not_rendered_when_no_background_job`, `failed_job_shows_existing_failure_copy`.

## Task A1-10: the last typed dates in the Add property flow (found by Claude in review of run 2)
`frontend/src/features/real-estate/IncomeLoanStep.tsx` still has plain text inputs where people type a date: `Rented since` (`copy.rentedSinceLabel`) and the loan `Start date *` (`startDateLabel`). Replace each with the shared `DatePicker` (`frontend/src/components/DatePicker.tsx`, ISO value in, ISO out; read how `CostValueStep.tsx` uses it), keeping labels, validation and the submitted ISO strings. Tests next to `IncomeLoanStep` (find its test file): `rented_since_opens_calendar_and_blocks_typing` and `loan_start_date_opens_calendar_and_blocks_typing`: click the field, assert the calendar dialog (`data-testid="qf-date-calendar"`), assert typing changes nothing, click a day (its accessible name is like `15 December 2026`, so use `{ name: /^15 / }`), assert the onChange got the ISO date. There is a helper `frontend/src/test/pickDate.ts` (`pickDate(field, iso)`) you may use.

## Test notes learned in run 2 (apply them)
- The DatePicker day buttons are named like `15 December 2026`; never look them up by the bare number.
- Components that use `useImport()` throw when no provider is mounted; use `useOptionalImport()` (in `shell/scope/ScopeContext.tsx`) when a screen can render without the shell, and give tests an `ImportProvider` plus a mocked `AuthContext` (see `shell/nav/ImportProvider.test.tsx`).
- Type-check your new fixtures: missing required fields fail `tsc -b`.

## Report
Per task DONE/BLOCKED, files changed, test files, decisions, what you could not check.
