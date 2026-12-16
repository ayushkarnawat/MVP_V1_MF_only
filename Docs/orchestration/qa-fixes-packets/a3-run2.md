# Packet a3-run2: Contacts suggestions, debt empty states, tax report dialog (after A1 is merged)

**Worker:** Antigravity (frontend only). **Folder to open:** `C:\Users\Dell\ag-q-a3`. **Branch:** `batch/q-a3-mf-pages-ui`. **Base:** `gold-dispersion-rc7 (1680b5cf, plus the contracts commit)`.
**Read in order:** `Docs/orchestration/ui-common-rules-antigravity.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-11-18-palette-reference-for-workers.md`, `Docs/orchestration/2026-12-16-qf-common-rules-antigravity.md`, `Docs/orchestration/qa-fixes-mockups/token-map.md`, then this packet.
**Data contract fixtures:** contract-c-contacts.json (Contacts) in `Docs/orchestration/qa-fixes-fixtures/`; types in `frontend/src/types/qaFixes.ts`.
**Files you must not touch:** `backend/**`, any other lane's files (see "Owns" lines), `profileNav.ts` unless your task names it.
**Task queue (in this order):** A3-5, A3-6.
Line numbers come from tag `gre-rc5`; the base is newer. Search for the symbol and report if the code already changed.

## Mockups (look is the mockup, not the sentences; the **After** panel is what you build, **Before** is context only)

## Mockup 10: Mockup 10 · Contacts: everything stays, suggestions in three groups, names filled (CHANGED) changed
Items: MF-5
Files (open them): qa-fixes-mockups/mk-10.html, mk-10.png (light), mk-10.dark.png (dark)

### Verbatim strings (in reading order; build exactly these, nothing else)
- Mockup 10 · Contacts: everything stays, suggestions in three groups, names filled (CHANGED)
- changed
- MF-5, owner items 5 and 6. Add, edit, delete and search are unchanged.
- The names of both distributors read "Name not found at AMFI" even though the ARN is known.
- Before (from the owner's screenshot)
- Found in your statements
- Dismiss
- 2 distributors from your folios aren't in your contacts yet.
- Name not found at AMFI
- ARN-0145 · CHANDRA TRIPATHI
- + Add
- Name not found at AMFI
- ARN-0845 · CHANDRA TRIPATHI
- + Add
- After
- + Add contact
- Found in your statements
- names from AMFI's register
- Sample Wealth Services Pvt Ltd
- ARN-1234 · 3 funds · AMFI register, checked 14 Dec
- + Add
- ARN-0145
- not in the register
- + Add
- Fund houses and registrars for your funds
- DSP Mutual Fund
- Investor service · 1 fund
- + Add
- CAMS
- Registrar · 4 funds
- + Add
- Complaints and regulators
- SEBI SCORES
- Complaints about listed entities and intermediaries
- + Add
- Your contacts
- (unchanged)
- Anil Kumar · Adviser
- edit · delete
- Nothing is added until you press + Add. Dismiss hides a group.

### Elements with inline styles (first 120)
<body class="" style="margin:0;padding:24px;max-width:1240px">
<section class="mk" style="">
<span class="pill w" style="">
<div class="ref" style="">
<div class="prob" style="">
<div class="row" style="">
<div class="before" style="">
<div class="lbl" style="">
<div class="box b" style="">
<span class="mut" style="">
<div class="li" style="">
<div class="mut" style="">
<span class="btn o" style="">
<div class="li" style="">
<div class="mut" style="">
<span class="btn o" style="">
<div class="after" style="">
<div class="lbl" style="">
<div class="box" style="">
<div class="" style="display:flex;gap:8px;margin-bottom:8px">
<input class="f" style="">
<span class="btn" style="">
<span class="chip gd" style="">
<div class="li" style="">
<div class="mut" style="">
<span class="btn o" style="">
<div class="li" style="">
<span class="chip av" style="">
<div class="mut" style="">
<input class="f" style="width:150px;display:inline-block;padding:3px">
<span class="btn o" style="">
<b class="" style="display:block;margin-top:8px">
<div class="li" style="">
<div class="mut" style="">
<span class="btn o" style="">
<div class="li" style="">
<div class="mut" style="">
<span class="btn o" style="">
<b class="" style="display:block;margin-top:8px">
<div class="li" style="">
<div class="mut" style="">
<span class="btn o" style="">
<b class="" style="display:block;margin-top:8px">
<span class="mut" style="">
<div class="li" style="">
<div class="mut" style="">
<div class="note" style="">


**Data for A3-5:** the grouped suggestions come from the new route `GET /contacts/suggestions/grouped` (back end lane C3, run 1c), typed `ContractCContacts` in `frontend/src/types/qaFixes.ts`; the existing suggestions route stays for the old strip. Build the hook against the fixture `frontend/src/test/fixtures/qa-fixes/contract-c-contacts.json`. The `ScoreDisclaimer` component from lane A1 is already in your branch (use it in A3-6 on the Insights line).

## Tasks (tests are written by you with file tools, then Claude runs them)

### Task A3-5: Contacts (mockup 10; MF-5)
**Files:** `SuggestionStrip.tsx` (line 45), `ContactsPage.tsx` (line 191), `contactsCopy.ts`.
**Data:** Contract C fixture.
**States:** suggestions with names, name null (shows the ARN, a "not in the register" chip and a typed-name field), empty contacts (suggestions still shown), dismiss per group, add button adds one contact only.
- [ ] Tests: `renders_three_groups`, `null_name_shows_arn_and_type_a_name_field`, `typed_name_is_saved_on_add`, `existing_contacts_list_unchanged`, `suggestions_visible_when_no_contacts`, `dismiss_hides_group_only`. Implement, PASS, compare, commit. **New wording:** group titles, "not in the register", "Type a name (optional)", "names from AMFI's register".

### Task A3-6: Debt empty states and tax report dialog (MF-7, MF-8)
- [ ] Tests: `debt_tiles_say_holdings_not_loaded_yet`, `debt_rating_says_ratings_not_provided`, `report_dialog_shows_message_on_409_and_429`. Modify the tiles and `CreateTaxReportDialog.tsx` (line 104). Add `ScoreDisclaimer` to the Insights line when A1-1 has merged. Commit.

---

---
**Wording:** all new wording is approved and listed in `Docs/orchestration/2026-12-16-qa-fixes-approved-wording.md`; use those exact strings instead of `TODO(copy)`.

**Report block (10 lines max):** per task DONE, PARTIAL or BLOCKED; files changed; test files written (names); every place the mockup, the task text and the existing screen disagreed; every string you left as `TODO(copy)`.
