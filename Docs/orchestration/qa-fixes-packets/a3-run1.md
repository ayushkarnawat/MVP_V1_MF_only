# Packet a3-run1: What-If, Journal, two-decimal numbers, Profile Documents

**Worker:** Antigravity (frontend only). **Folder to open:** `C:\Users\Dell\ag-q-a3`. **Branch:** `batch/q-a3-mf-pages-ui`. **Base:** `gold-dispersion-rc7 (1680b5cf, plus the contracts commit)`.
**Read in order:** `Docs/orchestration/ui-common-rules-antigravity.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-11-18-palette-reference-for-workers.md`, `Docs/orchestration/2026-12-16-qf-common-rules-antigravity.md`, `Docs/orchestration/qa-fixes-mockups/token-map.md`, then this packet.
**Data contract fixtures:** contract-c-contacts.json (Contacts) in `Docs/orchestration/qa-fixes-fixtures/`; types in `frontend/src/types/qaFixes.ts`.
**Files you must not touch:** `backend/**`, any other lane's files (see "Owns" lines), `profileNav.ts` unless your task names it.
**Task queue (in this order):** A3-1, A3-2, A3-3, A3-4.
Line numbers come from tag `gre-rc5`; the base is newer. Search for the symbol and report if the code already changed.

## Mockups (look is the mockup, not the sentences; the **After** panel is what you build, **Before** is context only)

## Mockup 8: Mockup 8 · What-If: type, then calculate unchanged
Items: MF-05
Files (open them): qa-fixes-mockups/mk-8.html, mk-8.png (light), mk-8.dark.png (dark)

### Verbatim strings (in reading order; build exactly these, nothing else)
- Mockup 8 · What-If: type, then calculate
- unchanged
- MF-05
- The result section reloads with every digit typed.
- Before
- Amount: 1 → reload · 12 → reload · 125 → reload …
- After
- Amount to sell
- Show result
- Runs on Enter or the button, or 600 ms after the last key. Result keeps its place meanwhile.

### Elements with inline styles (first 120)
<body class="" style="margin:0;padding:24px;max-width:1240px">
<section class="mk" style="">
<span class="pill g" style="">
<div class="ref" style="">
<div class="prob" style="">
<div class="row" style="">
<div class="before" style="">
<div class="lbl" style="">
<div class="box b" style="">
<div class="after" style="">
<div class="lbl" style="">
<div class="box" style="">
<input class="f" style="width:140px">
<span class="btn" style="">
<div class="note" style="">


## Mockup 7: Mockup 7 · Journal: first view unchanged
Items: MF-06
Files (open them): qa-fixes-mockups/mk-7.html, mk-7.png (light), mk-7.dark.png (dark)

### Verbatim strings (in reading order; build exactly these, nothing else)
- Mockup 7 · Journal: first view
- unchanged
- MF-06 (best reading of your note; please correct me)
- On first open the suggestions are missing; they appear only after opening and closing a note.
- Before
- Journal: empty panel until a note is opened and closed.
- After
- Your notes
- Why I bought Parag Parikh
- 12 Dec
- Review SIP in March
- 3 Dec
- Suggestions
- Add a note on a recent change
- Set a review date for a fund
- Record why you sold
- + New note

### Elements with inline styles (first 120)
<body class="" style="margin:0;padding:24px;max-width:1240px">
<section class="mk" style="">
<span class="pill g" style="">
<div class="ref" style="">
<div class="prob" style="">
<div class="row" style="">
<div class="before" style="">
<div class="lbl" style="">
<div class="box b" style="">
<div class="after" style="">
<div class="lbl" style="">
<div class="box" style="">
<div class="grid2" style="">
<div class="li" style="">
<span class="mut" style="">
<div class="li" style="">
<span class="mut" style="">
<div class="li" style="">
<div class="li" style="">
<div class="li" style="">
<div class="" style="margin-top:8px">
<span class="btn" style="">


## Mockup 9: Mockup 9 · Profile > Documents: a simple list inside Profile (CHANGED) changed
Items: MF-4
Files (open them): qa-fixes-mockups/mk-9.html, mk-9.png (light), mk-9.dark.png (dark)

### Verbatim strings (in reading order; build exactly these, nothing else)
- Mockup 9 · Profile > Documents: a simple list inside Profile (CHANGED)
- changed
- MF-4, owner item 4. The Vault stays exactly as it is.
- Before
- Profile → Documents → jumps to Mutual Funds → Vault (a second copy of the same list, with all the Vault tools).
- After
- Personal
- Family
- Documents
- Data sources
- Your documents
- A simple view. To request statements or upload, use the Vault.
- Open Vault ↗
- All 9
- Statements 4
- SOAs 2
- Tax 2
- Other 1
- CAS statement, Nov 2026
- Statements · 2 Dec 2026 · 412 KB
- View
- ·
- Download
- SOA, Parag Parikh Flexi Cap
- SOAs · 14 Nov 2026 · 96 KB
- View
- ·
- Download
- Capital gains report FY 2025-26
- Tax · 3 Aug 2026 · 188 KB
- View
- ·
- Download
- Read-only: no upload, no request, no delete here. If Vault consent is not accepted (or was withdrawn) this page shows: "Documents live in your Vault. Open Vault to get started."

### Elements with inline styles (first 120)
<body class="" style="margin:0;padding:24px;max-width:1240px">
<section class="mk" style="">
<span class="pill w" style="">
<div class="ref" style="">
<div class="row" style="">
<div class="before" style="">
<div class="lbl" style="">
<div class="box b" style="">
<div class="after" style="">
<div class="lbl" style="">
<div class="box" style="">
<span class="chip gd" style="">
<span class="chip gd" style="">
<span class="chip ex" style="">
<span class="chip gd" style="">
<div class="" style="display:flex;justify-content:space-between;align-items:center;margin:10px 0">
<div class="mut" style="">
<span class="btn o" style="">
<div class="" style="margin-bottom:6px">
<span class="chip ex" style="">
<span class="chip gd" style="">
<span class="chip gd" style="">
<span class="chip gd" style="">
<span class="chip gd" style="">
<div class="li" style="">
<div class="mut" style="">
<div class="li" style="">
<div class="mut" style="">
<div class="li" style="">
<div class="mut" style="">
<div class="note" style="">


## Tasks (tests are written by you with file tools, then Claude runs them)

### Task A3-1: What-If (mockup 8; MF-1)
**Files:** `useWhatIf.ts` (line 78), `SellStep.tsx` (line 108).
- [ ] Tests: `previous_result_stays_while_loading`, `runs_on_enter`, `runs_on_button`, `runs_600ms_after_last_key`, `typing_1_12_125_issues_one_final_request`. Expect FAIL, implement, PASS, commit.

### Task A3-2: Journal first view (mockup 7; MF-2)
**Files:** `JournalPage.tsx` (line 474).
- [ ] Tests: `first_visit_shows_notes_and_suggestions`, `empty_notes_still_shows_suggestions`. Implement, commit.

### Task A3-3: Two-decimal numbers (MF-3)
**Files:** `ByFundStrip.tsx` (line 21), `holdingsViewLogic.ts` (line 40).
- [ ] Tests: `percent_shows_max_two_decimals` (9.4177 shows 9.42%), `overlap_never_over_100`. Commit.

### Task A3-4: Profile Documents (mockup 9; MF-4)
**Files:** `profileNav.ts` (line 55: path and the permanent "New" badge removed), create `features/profile-v2/pages/ProfileDocumentsPage.tsx`.
**Data:** the existing Vault documents list hook, read-only.
**States:** list (grouped chips All, Statements, SOAs, Tax, Other), empty, loading, error, no Vault consent or withdrawn (shows "Documents live in your Vault. Open Vault to get started." and the button).
**New wording:** that sentence, "A simple view. To request statements or upload, use the Vault.", button "Open Vault".
- [ ] Tests: `documents_tab_stays_in_profile`, `list_equals_vault_list`, `row_has_view_and_download_only`, `no_upload_request_or_delete`, `open_vault_button_navigates_to_vault`, `no_consent_shows_vault_empty_state`. Expect FAIL, implement, PASS, compare mockup 9, commit.

---
**Report block (10 lines max):** per task DONE, PARTIAL or BLOCKED; files changed; test files written (names); every place the mockup, the task text and the existing screen disagreed; every string you left as `TODO(copy)`.
