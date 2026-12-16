# Packet a4-run2: Explore fit card, SIP calculator, counts and admin fixes (after A2 run 1 is merged)

**Worker:** Antigravity (frontend only). **Folder to open:** `C:\Users\Dell\ag-q-a4`. **Branch:** `batch/q-a4-nav-explore-ui`. **Base:** `gold-dispersion-rc7 (1680b5cf, plus the contracts commit)`.
**Read in order:** `Docs/orchestration/ui-common-rules-antigravity.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-11-18-palette-reference-for-workers.md`, `Docs/orchestration/2026-12-16-qf-common-rules-antigravity.md`, `Docs/orchestration/qa-fixes-mockups/token-map.md`, then this packet.
**Data contract fixtures:** none (existing endpoints) in `Docs/orchestration/qa-fixes-fixtures/`; types in `frontend/src/types/qaFixes.ts`.
**Files you must not touch:** `backend/**`, any other lane's files (see "Owns" lines), `profileNav.ts` unless your task names it.
**Task queue (in this order):** A4-3, A4-5, A4-6.
Line numbers come from tag `gre-rc5`; the base is newer. Search for the symbol and report if the code already changed.

## Mockups (look is the mockup, not the sentences; the **After** panel is what you build, **Before** is context only)

## Mockup 5: Mockup 5 · SIP calculator: visible slider and typed amount unchanged
Items: EX-04
Files (open them): qa-fixes-mockups/mk-5.html, mk-5.png (light), mk-5.dark.png (dark)

### Verbatim strings (in reading order; build exactly these, nothing else)
- Mockup 5 · SIP calculator: visible slider and typed amount
- unchanged
- E5, E6 / EX-04
- The dot has no visible track, so it is not clear that it can be dragged; amounts cannot be typed.
- Before
- Monthly amount
- After
- Monthly amount
- ₹
- drag or type
- ₹500
- ₹1,00,000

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
<span class="" style="display:inline-block;width:18px;height:18px;border-radius:50%;background:var(--g);margin-left:90px">
<div class="after" style="">
<div class="lbl" style="">
<div class="box" style="">
<div class="" style="display:flex;gap:8px;align-items:center;margin-top:6px">
<span class="mut" style="">
<input class="f" style="width:130px">
<span class="mut" style="">
<div class="track" style="">
<span class="thumb" style="">
<div class="mut" style="display:flex;justify-content:space-between">


**Moved from the back end (Claude decision):** (a) fix the doubled word ("small cap fund funds") produced by the template at `frontend/src/features/explore/exploreCopy.ts` near line 526 and rendered by `components/ReportCard.tsx`: the category label already ends in "fund", so the sentence must not append "funds" again (use the wording rule: category name as shown, then the existing verb phrase); add a test `no_doubled_fund_word`. (b) hide the percentile line in `ReportCard.tsx` when the report-card payload field `rank_visible` is `false` (field is added by the back end lane; treat a missing field as `true`); test `percentile_hidden_when_rank_visible_false`.

## Tasks (tests are written by you with file tools, then Claude runs them)

### Task A4-3: Explore fit card and consent (EX-1, TX-1 consumer)
**Files:** `PortfolioFitCard.tsx` (line 647).
**States:** 403 consent_required with draft text shows "Not available yet" (no red box); published not accepted shows the shared consent screen (from A2-1); ready shows fit.
- [ ] Tests: `draft_consent_shows_not_available_yet`, `needs_consent_shows_consent_screen`, `ready_shows_fit`, `expense_ratio_matches_stat_band`. **New wording:** "Not available yet". Implement, commit. Depends on A2-1's component: merge order A2 before A4 for this file.

### Task A4-5: SIP calculator (mockup 5; EX-5)
**Files:** `CalculatorCard.tsx` (lines 255 to 271).
- [ ] Tests: `slider_has_visible_track_and_end_labels`, `typed_amount_updates_slider`, `slider_updates_typed_amount`, `typed_amount_clamped_to_range`. Compare mockup 5, commit.

### Task A4-6: Counts label and admin small fixes (EX-6, TX-3)
- [ ] Tests: `stock_count_shows_current_and_exited`, `admin_reference_data_lists_rows_to_verify`, `admin_email_sent_count_matches_rows`. Commit.

---
**Wording:** all new wording is approved and listed in `Docs/orchestration/2026-12-16-qa-fixes-approved-wording.md`; use those exact strings instead of `TODO(copy)`.

**Report block (10 lines max):** per task DONE, PARTIAL or BLOCKED; files changed; test files written (names); every place the mockup, the task text and the existing screen disagreed; every string you left as `TODO(copy)`.
