# Packet a4-run2b: the two admin items A4-6 could not find

**Worker:** Antigravity (frontend only). **Folder to open:** `C:\Users\Dell\ag-q-a4`. **Branch:** `batch/q-a4-nav-explore-ui` (reuse; run 2 is committed). **Read in order:** `Docs/orchestration/ui-common-rules-antigravity.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-16-qf-common-rules-antigravity.md`, then this packet.
The admin console front end is in `frontend/src/admin/` (not elsewhere). Admin has its own guards: `frontend/src/admin/guards.test.ts` and `adBlockerSafeClasses.test.ts`. Never use class names an ad blocker hides (see that test); never edit either guard.

## Task 1: "9 to verify" with no rows (artifact item TX-3)
`frontend/src/admin/features/reference/referenceCopy.ts` line ~7 has the segment label hard-coded: `"Escalation · 9 to verify"`. Make the count come from the data: the Escalation tab label shows the number of rows that need verification from the same payload `VerifyPanel.tsx` lists (read `referenceApi.ts` and `VerifyPanel.tsx`); when the count is 0 the label is `Escalation` with no number; when it is above 0 the panel must list exactly that many rows. Test (new, in `ReferencePage.test.tsx` or a new file): `escalation_label_count_equals_listed_rows` (3 rows -> "Escalation · 3 to verify" and 3 rows listed), `escalation_label_has_no_number_when_zero`. Existing reference tests must pass unchanged; if they pin the literal "9 to verify", update only that literal in the fixture.

## Task 2: email "Sent 3" versus five rows (artifact item TX-3)
`frontend/src/admin/features/email/EmailPage.tsx` and `emailApi.ts`. The back end now accepts `GET /admin/api/email/log?status=sent` (the 30-day window of the Sent tile). Add a small "Sent only" toggle above the log (default off, so the log still shows every outcome); when on, request with `status=sent`. The tile count must equal the number of rows shown when the toggle is on. New wording: `Sent only` (approved). Tests: `sent_only_toggle_requests_status_sent`, `default_log_shows_all_rows`, `sent_tile_equals_rows_when_toggle_on`.

**Look:** same as the other admin pages (existing classes and tokens; no new colours). **Not to touch:** `backend/**`, any other admin feature.
**Report block (10 lines max):** per task DONE, PARTIAL or BLOCKED; files changed; test files written; disagreements; `TODO(copy)`.
