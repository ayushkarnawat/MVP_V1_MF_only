# Packet a1-run2: calendar pickers in Gold and Property flows; links that leave the page; Journal buttons

**Folder to open:** `C:\Users\Dell\ag-q2-a1` (NOT ag-q-a1). **Branch:** `batch/q2-a1-ui` (reuse). **Worker:** Antigravity (frontend only). **Rules:** same as your run-1 packet (read `2026-12-16-qf-common-rules-antigravity.md`, `ui-common-rules-antigravity.md`, `wave-common-rules.md`). Run no shell and no git. Do not touch `backend/**`. **Do not stop for small drift:** follow what the code does, list it under decisions. Stop only if a task needs a file outside its list. **Spec:** `Docs/orchestration/2026-12-17-qa-round2-fixes-plan.html`. Run 1 of your lane is merged into `release/qa-fixes-2`; your branch is behind it: Claude has merged it into your branch before this run (check `git`-free: your folder already holds the merged files).

## Task A1-7 (R2-11): a calendar on every date field of the Gold and Property flows
Owner note QA GR-08/GR-11: no date may be typed by hand. The shared component `frontend/src/components/DatePicker.tsx` (props `id, value (ISO yyyy-mm-dd), onChange(nextIso), required, placeholder, className`; shows dd/mm/yyyy) already exists and is used on Add property's purchase date. Replace each native date input in these files with it, keeping labels, ids, validation, min/max rules and test ids:
- `frontend/src/features/gold/GoldPurchaseStep.tsx`, `PhysicalGoldStep.tsx`, `SgbStep.tsx`, `StalePriceSheet.tsx`, `GoldHoldingRoute.tsx`
- `frontend/src/features/real-estate/PropertyDetailRoute.tsx` (rent and EMI dates), `UpdateValueSheet.tsx`
Not in scope: vault upload, notifications, opening-balance, journal export (other pages; list them in your report as left unchanged).
- [ ] Tests (exact names, one per file edited, next to each file's existing test): `<file>_date_field_opens_calendar_and_blocks_typing` (renders the picker, no `type="date"` input, typing into it changes nothing, picking a day calls the same handler with the ISO date), plus run the file's existing tests and fix expectations that read a native date input.
- [ ] Implement. Keep each form's submitted values identical (ISO strings).

## Task A1-8 (R2-21 part): links that leave the page, and dead Journal buttons
1. `frontend/src/features/gold/GoldDashboardRoute.tsx` line ~55, `frontend/src/features/mutual-funds/vault/VaultScreen.tsx` line ~78, `frontend/src/features/mutual-funds/whatif/BlockedUnits.tsx` line ~60: they call `paths.import()` directly (a plain link or navigate). Route them through the same entry the Add data menu uses so the member pop-up shows first and the page behind stays (use the import-provider hook that `AddDataMenu.tsx` uses; read it first). Keep every string. Tests: `gold_empty_state_import_opens_member_chooser`, `vault_import_opens_member_chooser`, `blocked_units_import_opens_member_chooser`.
2. `frontend/src/features/journal/JournalPage.tsx` line ~484 and `WorthNoting.tsx` line ~99: "See all N" and "Manage" do nothing. Until an owner decision exists, do not remove them silently: hide both controls (render nothing), keep the data, and add a code comment `// hidden until the owner decides the destination`. Test: `see_all_and_manage_are_not_rendered`.
3. Add one front-end test for zero-value member hiding on Home (`FamilyCards`): `member_with_zero_value_and_unique_pan_stays_visible` (the API now decides who is listed; the card renders every member it is given).

## Report
Per task DONE/BLOCKED, files changed, test files, decisions, what you could not check.
