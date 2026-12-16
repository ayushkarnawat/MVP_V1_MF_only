# Packet a4-run1: Add data overlay, arrow and badges, news tab and percentile line

**Worker:** Antigravity (frontend only). **Folder to open:** `C:\Users\Dell\ag-q-a4`. **Branch:** `batch/q-a4-nav-explore-ui`. **Base:** `gold-dispersion-rc7 (1680b5cf, plus the contracts commit)`.
**Read in order:** `Docs/orchestration/ui-common-rules-antigravity.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-11-18-palette-reference-for-workers.md`, `Docs/orchestration/2026-12-16-qf-common-rules-antigravity.md`, `Docs/orchestration/qa-fixes-mockups/token-map.md`, then this packet.
**Data contract fixtures:** none (existing endpoints) in `Docs/orchestration/qa-fixes-fixtures/`; types in `frontend/src/types/qaFixes.ts`.
**Files you must not touch:** `backend/**`, any other lane's files (see "Owns" lines), `profileNav.ts` unless your task names it.
**Task queue (in this order):** A4-1, A4-2, A4-4.
Line numbers come from tag `gre-rc5`; the base is newer. Search for the symbol and report if the code already changed.

## Mockups (look is the mockup, not the sentences; the **After** panel is what you build, **Before** is context only)

## Mockup 6: Mockup 6 · Add data and Add Investment unchanged
Items: 
Files (open them): qa-fixes-mockups/mk-6.html, mk-6.png (light), mk-6.dark.png (dark)

### Verbatim strings (in reading order; build exactly these, nothing else)
- Mockup 6 · Add data and Add Investment
- unchanged
- GN2, GN3, GN4 / GR-14
- Add Investment never offers Gold or Real Estate; clicking Mutual Fund changes the page behind the pop-up; a stray arrow icon sits left of Add data; "New" badges are permanent.
- Before
- [▶ + Add data] Investments: Gold
- new
- Click "Mutual Fund": the page behind becomes the CAS upload page.
- After
- + Add data
- + Add Investment ▾
- Mutual fund (CAS upload)
- Gold
- Real estate
- Pop-up: choose family member → upload options
- The page behind stays on Investments.
- No arrow icon, no "New" chips anywhere.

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
<span class="chip av" style="">
<div class="after" style="">
<div class="lbl" style="">
<div class="box" style="">
<span class="btn o" style="">
<span class="btn" style="">
<div class="box" style="margin-top:8px;padding:6px 10px">
<div class="li" style="">
<div class="li" style="">
<div class="li" style="">
<div class="ov" style="margin-top:10px">
<div class="box" style="">
<span class="mut" style="">
<div class="note" style="">


## Mockup 4: Mockup 4 · Explore: news that can be opened unchanged
Items: EX-03
Files (open them): qa-fixes-mockups/mk-4.html, mk-4.png (light), mk-4.dark.png (dark)

### Verbatim strings (in reading order; build exactly these, nothing else)
- Mockup 4 · Explore: news that can be opened
- unchanged
- E4 / EX-03
- The news tab shows only Unifolio's own disclosure notices, with no link; Home news is clickable.
- Before
- Disclosure notice, 12 Dec
- Disclosure notice, 5 Dec
- (plain text, nothing happens on click)
- After
- Nippon India Small Cap: monthly portfolio disclosed
- Fund house · AMC site · 3 h ago
- ↗
- Small-cap funds see record SIP inflows
- Sector news · Mint · 6 h ago
- ↗
- Opens the source in a new tab. Same card style as Home news.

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
<span class="mut" style="">
<div class="after" style="">
<div class="lbl" style="">
<div class="box" style="">
<div class="li" style="">
<div class="mut" style="">
<div class="li" style="">
<div class="mut" style="">
<div class="note" style="">


## Tasks (tests are written by you with file tools, then Claude runs them)

### Task A4-1: Import overlay and Add Investment menu (mockup 6; NV-1, NV-2)
**Files:** `shell/nav/ImportProvider.tsx` (line 37), `MutualFundsFrame.tsx` (line 176), `shell/AddDataMenu.tsx`.
**States:** menu closed, open, flags off (Gold and Real estate hidden), overlay open with the page behind unchanged.
- [ ] Tests: `add_data_overlay_does_not_change_route`, `back_button_closes_overlay_and_keeps_page`, `refresh_keeps_page`, `add_investment_menu_lists_mutual_fund_gold_real_estate`, `gold_and_real_estate_hidden_when_flags_off`. Expect FAIL, implement (overlay driven by route state), PASS, compare mockup 6, commit.

### Task A4-2: Remove the arrow and permanent badges (NV-3)
**Files:** `FocusLayout.tsx` (line 28), `MutualFundsFrame.tsx` (four tabs), `FolioHealthPage`, `SynopsisBand`, `exportSections`.
- [ ] Tests: `no_back_arrow_left_of_add_data`, `no_new_badge_without_new_until_date` (a repo-wide test that scans for the badge component and requires a `newUntil` prop). Implement, commit.

### Task A4-4: News tab and percentile line (mockup 4; EX-2, EX-4)
- [ ] Tests: `news_item_with_url_opens_in_new_tab`, `news_item_without_url_is_not_a_link`, `percentile_line_hidden_when_rank_switch_off`. Cards use the Home news card style. Commit.

---
**Report block (10 lines max):** per task DONE, PARTIAL or BLOCKED; files changed; test files written (names); every place the mockup, the task text and the existing screen disagreed; every string you left as `TODO(copy)`.
