# Packet a1-run1: Add data flow, print gate, tax chip, Data sources menu, New badges, contacts titles

**Worker:** Antigravity (frontend only). **Folder to open:** `C:\Users\Dell\ag-q2-a1`. **Branch:** `batch/q2-a1-ui` (new, cut from `release/qa-fixes-2`). **Base:** qa-fixes-rc1 (8492aff0) plus the round-2 PIN commit 940c5f56, branch release/qa-fixes-2.
**Read in order:** `Docs/orchestration/2026-12-16-qf-common-rules-antigravity.md`, then `Docs/orchestration/ui-common-rules-antigravity.md`, then `Docs/orchestration/wave-common-rules.md` (wins where they differ). Where the standing rules say no new wording, this packet's wording lines win.
**Spec:** `Docs/orchestration/2026-12-17-qa-round2-fixes-plan.html` (item ids are in each task header; it wins over the task text) and `Docs/orchestration/2026-12-17-qa-round2-report.md` section B for the evidence.
**Never touch:** `backend/**`, any file listed under another lane, the Off limits list in the plan.
**Task queue (in this order):** A1-1, A1-2, A1-3, A1-4, A1-5, A1-6.
Line numbers were read on the base; `git grep -n` is not available to you, so search by symbol and report if the code differs from the task.
**Do not stop for small drift.** If the code differs a little from a task (a constant, a helper's format, a missing example file), follow what the code already does, list it under decisions and carry on. Stop a task only if it needs a file outside its Files list or contradicts the spec in a way that changes behaviour.
**Mockups:** open the files named under each mockup (`Docs/orchestration/qa-fixes2-mockups/mk-N.html`, `mk-N.png` light, `mk-N.dark.png` dark). The After panel is the build target.

## Tasks

### Task A1-1 (R2-4): Add data and Add Investment: a pop-up to choose, then the whole page

**Files:**
- frontend/src/shell/nav/ImportProvider.tsx
- frontend/src/shell/AddDataMenu.tsx
- frontend/src/features/mutual-funds/frame/MutualFundsFrame.tsx
- the import page route and its page (`paths.ts` in `frontend/src/shell/nav/` holds the `/import` path)
- tests next to each (update the round-1 tests that pin the overlay; list each change)

**Interfaces:** Round 1 made the whole import flow open as an overlay. Restore the whole page. Add data: the small pop-up only asks which family member (keep today's chooser strings and rules; the page you were on stays visible behind it). After Continue, navigate to the full import page for that member, exactly like before round 1. Back returns to the page the user started on (keep that origin in route state). Add Investment: keep today's two steps exactly (member, then kind of investment; every string, step and rule unchanged); after the kind is chosen, open the full page for it, not a pop-up. Refresh on the full page keeps the page. Nothing else about Add Investment changes.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `chooser_is_a_popup_over_the_current_page`
  - `continue_navigates_to_the_full_import_page_for_the_member`
  - `back_returns_to_the_origin_page`
  - `refresh_on_the_import_page_keeps_it`
  - `add_investment_two_steps_unchanged_then_full_page`
  - `closing_the_chooser_leaves_the_page_untouched`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** Reuse the existing import route and page (it still exists for deep links). Delete only the overlay rendering of the flow, not the chooser.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

#### Mockup 1 (build the After panel; Before is context)
## Mockup 1: Mockup 1 · Add data and Add Investment: pop-up to choose, then the whole page
Items: R2-4
Files (open them): qa-fixes-mockups/mk-1.html, mk-1.png (light), mk-1.dark.png (dark)

### Verbatim strings (in reading order; build exactly these, nothing else)
- Mockup 1 · Add data and Add Investment: pop-up to choose, then the whole page
- R2-4 / G1. Round 1 kept the whole flow in a pop-up; this restores the whole page.
- Before
- Add data
- Importing for ROHAN
- 0 of 5 done
- How would you like to bring in your statement?
- Request from CAMS
- ›
- Upload a statement
- ›
- Everything above sits inside a pop-up.
- After
- Who is this for?
- Rohan Vijay Kulkarni
- Selected
- Priya Rohan Kulkarni
- + Add a family member
- Continue
- Step 1: small pop-up over the page you were on (Home, Portfolio...).
- ‹ Back
- Add data
- Importing for ROHAN
- How would you like to bring in your statement?
- Request from CAMS
- ›
- Step 2: the whole page, as before. Add Investment is the same after its kind is chosen.

### Elements with inline styles (first 120)
<body class="" style="margin:0;padding:24px;max-width:1240px">
<section class="mk" style="">
<div class="ref" style="">
<div class="row" style="">
<div class="before" style="">
<div class="lbl" style="">
<div class="box b" style="">
<span class="chip gd" style="">
<div class="bar" style="margin:10px 0">
<i class="" style="width:0">
<div class="mut" style="">
<div class="li" style="">
<span class="mut" style="">
<div class="li" style="">
<span class="mut" style="">
<div class="note" style="">
<div class="after" style="">
<div class="lbl" style="">
<div class="ov" style="">
<div class="box" style="">
<div class="li" style="">
<span class="chip ex" style="">
<div class="li" style="">
<div class="li" style="">
<p class="" style="text-align:right;margin:10px 0 0">
<span class="btn" style="">
<div class="note" style="">
<div class="box" style="margin-top:10px">
<div class="mut" style="">
<b class="" style="font-size:16px">
<span class="chip gd" style="">
<div class="li" style="">
<span class="mut" style="">
<div class="note" style="">

### Task A1-2 (R2-1): Print page: name the sections still waiting; ask once for the family holdings

**Files:**
- frontend/src/print/PrintReadyGate.tsx
- the print sections that request the family holdings: they call `frontend/src/features/dashboard/api.ts` line ~113 (`/household/aggregate/holdings`) through their section components under `frontend/src/print/` and `frontend/src/features/**/print*`; search by that function name
- tests: frontend/src/print/PrintReadyGate.test.tsx (create or extend)

**Interfaces:** Produces the root attribute `data-print-pending` = comma-separated ids from `sectionIds` that have not reported settled, written at the moment the 60 s timer sets `data-print-error`, and removed when the page becomes ready. Backend task C1-1 reads it. On staging the family export asked for the same holdings six times and one of 28 sections never reported.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `gate_sets_pending_ids_when_timeout_fires`
  - `gate_clears_pending_when_all_sections_settle`
  - `holdings_requested_once_for_all_print_sections (spy on the fetcher: one call for a page with several sections)`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** Use one shared query key (or one provider-level fetch) for the family holdings in print mode; sections read from it. Do not change section ids, the 60 s limit or the ready/error attributes.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task A1-3 (R2-2): Tax tab chip wording

**Files:**
- frontend/src/components/reports/reportsCopy.ts (line 8, `rules`)
- frontend/src/features/mutual-funds/tax-gains/taxGainsCopy.ts (line 4, `rules`)
- their tests

**Interfaces:** Owner-approved 17 Dec. Change `rules` to `"Rules {version}. Estimates only, not tax advice."` in both files. Leave `rulesChanged` and everything else as is.

**New wording (owner-approved unless marked TODO(copy)):** Rules {version}. Estimates only, not tax advice.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `rules_chip_reads_estimates_only`
  - `rules_chip_no_longer_says_ca_reviewed`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** Two string edits plus test updates.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task A1-4 (R2-16): Profile menu: Data sources

**Files:**
- frontend/src/features/profile-v2/lib/profileNav.ts
- profileNav.test.ts and ProfileNav.test.tsx
- frontend/src/shell/nav/paths.ts and registry only if the route needs it (it exists: `paths.dataSources` = `/profile/data-sources`, registry id `profile-data-sources`)

**Interfaces:** Add one menu item labelled `Data sources` directly after `Documents`, linking to the existing route. No badge. The existing page is unchanged.

**New wording (owner-approved unless marked TODO(copy)):** Data sources

- [ ] **Step 1: Write the failing tests** (exact names):
  - `menu_lists_data_sources_after_documents`
  - `data_sources_item_opens_the_existing_route`
  - `no_new_badge_on_the_item`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** One array entry plus tests that pin label and path.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

#### Mockup 9 (build the After panel; Before is context)
## Mockup 9: Mockup 9 · Profile menu with Data sources
Items: R2-16
Files (open them): qa-fixes-mockups/mk-9.html, mk-9.png (light), mk-9.dark.png (dark)

### Verbatim strings (in reading order; build exactly these, nothing else)
- Mockup 9 · Profile menu with Data sources
- R2-16 / G14.
- Before
- Folio health
- Documents
- Settings
- Tax Information
- Data & Privacy
- After
- Folio health
- Documents
- Data sources
- new item
- Settings
- Tax Information
- Data & Privacy

### Elements with inline styles (first 120)
<body class="" style="margin:0;padding:24px;max-width:1240px">
<section class="mk" style="">
<div class="ref" style="">
<div class="row" style="">
<div class="before" style="">
<div class="lbl" style="">
<div class="box b" style="">
<div class="li" style="">
<div class="li" style="">
<div class="li" style="">
<div class="li" style="">
<div class="li" style="">
<div class="after" style="">
<div class="lbl" style="">
<div class="box" style="">
<div class="li" style="">
<div class="li" style="">
<div class="li" style="">
<span class="chip ex" style="">
<div class="li" style="">
<div class="li" style="">
<div class="li" style="">

### Task A1-5 (R2-19): Remove the two permanent New badges and make the guard real

**Files:**
- frontend/src/shell/InvestmentsClassRows.tsx (lines ~49 to 51: Gold row, `assetsShellCopy.rows.new`)
- frontend/src/features/mutual-funds/holdings/HoldingsViewSwitch.tsx (line ~45: X-Ray `newTag`)
- frontend/src/features/folio-health/folioHealthCopy.ts (line 4) and frontend/src/features/mutual-funds/overview/synopsisCopy.ts (line 3): unused New strings
- frontend/src/shell/noPermanentNewBadges.test.ts

**Interfaces:** Remove both badges and the unused strings. The existing guard searches for a `<NewBadge` component that does not exist, so it can never fail: rewrite it to fail on (a) any JSX text or copy value equal to `New` / `new` used as a badge label outside a date-gated component, and (b) the strings `newTag` and `rows.new`.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `gold_row_has_no_new_badge`
  - `xray_switch_has_no_new_tag`
  - `guard_fails_when_a_permanent_badge_string_is_added (add a temp fixture string in the test, assert the scanner flags it)`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** Scan `frontend/src` with the same approach other guard tests in the repo use (see `frontend/src/features/mutual-funds/guards.test.ts`).
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task A1-6 (R2-20): Contacts group titles use the approved wording

**Files:**
- frontend/src/features/contacts/contactsCopy.ts (lines ~110 to 112)
- its test

**Interfaces:** Titles: `Your distributors` and `Regulators and complaints` (approved). Today they read `Found in your statements` and `Complaints and regulators`.

**New wording (owner-approved unless marked TODO(copy)):** Your distributors / Regulators and complaints

- [ ] **Step 1: Write the failing tests** (exact names):
  - `group_titles_match_the_approved_wording`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** Two string edits plus the test.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).


## Report format
Per task DONE/BLOCKED, files changed, test files written, disagreements with the mockup, `TODO(copy)` list, what you could not check.
