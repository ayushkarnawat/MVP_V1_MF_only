# Packet a1-run1: Score card, not-scored states, disclaimer, fund-page layout

**Worker:** Antigravity (frontend only). **Folder to open:** `C:\Users\Dell\ag-q-a1`. **Branch:** `batch/q-a1-scorer-ui`. **Base:** `gold-dispersion-rc7 (1680b5cf, plus the contracts commit)`.
**Read in order:** `Docs/orchestration/ui-common-rules-antigravity.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-11-18-palette-reference-for-workers.md`, `Docs/orchestration/2026-12-16-qf-common-rules-antigravity.md`, `Docs/orchestration/qa-fixes-mockups/token-map.md`, then this packet.
**Data contract fixtures:** contract-a-score-card.json and contract-a-not-scored-index.json in `Docs/orchestration/qa-fixes-fixtures/`; types in `frontend/src/types/qaFixes.ts`.
**Files you must not touch:** `backend/**`, any other lane's files (see "Owns" lines), `profileNav.ts` unless your task names it.
**Task queue (in this order):** A1-1, A1-2, A1-3, A1-4.
Line numbers come from tag `gre-rc5`; the base is newer. Search for the symbol and report if the code already changed.

## Mockups (look is the mockup, not the sentences; the **After** panel is what you build, **Before** is context only)

## Mockup 1: Mockup 1 · Score card and band (CHANGED) changed
Items: SC-10
Files (open them): qa-fixes-mockups/mk-1.html, mk-1.png (light), mk-1.dark.png (dark)

### Verbatim strings (in reading order; build exactly these, nothing else)
- Mockup 1 · Score card and band (CHANGED)
- changed
- UI1 / SC-10. Fund page, Parag Parikh Flexi Cap (Direct). The current layout, with better spacing and a calmer look.
- Looks poor; the rank line wrongly says Regular plans for a Direct fund (SCA); no not-advice line (S3); the Cost part is neutral on every fund (SCB).
- Before
- Unifolio score
- 88.0
- Excellent
- Rank 3 of 23 · Flexi Cap, Regular plans
- Rolling returns 86.4 · Beats benchmark 77.3 · Market capture 100 · Information ratio 72.7 · Sortino 95.5 · Valuation 100 · Cost (data incomplete)
- After
- Unifolio score
- 88.0
- Excellent
- As of 30 Nov 2026
- method 2.0
- Rank 3 of 23 · Flexi Cap, Direct plans
- Rolling returns
- 20%
- 86.4
- Beats benchmark
- 15%
- 77.3
- Market capture
- 25%
- 100
- Information ratio
- 10%
- 72.7
- Sortino
- 15%
- 95.5
- Valuation
- 10%
- 100
- Cost
- 5%
- not available, counted as 50
- Band scale: Weak <35 · Below average 35 · Average 50 · Good 65 · Excellent 80.
- This is information, not advice.
- How is this calculated?
- Same content and wording as today. Only the spacing, type size and alignment change, bars are thin and one colour, and the rank line says Direct plans.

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
<div class="after" style="">
<div class="lbl" style="">
<div class="box" style="padding:24px 26px;max-width:460px">
<div class="" style="display:flex;justify-content:space-between;align-items:flex-start">
<div class="mut" style="font-size:12px">
<div class="" style="display:flex;align-items:baseline;gap:10px;margin-top:2px">
<span class="" style="font-size:34px;font-weight:600;letter-spacing:-.02em">
<span class="chip ex" style="">
<div class="mut" style="font-size:12px;text-align:right;line-height:1.5">
<div class="" style="margin:6px 0 16px;font-size:13px">
<div class="" style="padding:11px 0;border-top:1px solid #f0f1f2">
<div class="" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:7px">
<span class="" style="font-size:13px">
<span class="mut" style="font-size:11px;margin-left:4px">
<span class="" style="font-size:13px;font-variant-numeric:tabular-nums">
<div class="" style="height:4px;border-radius:9px;background:#eef0f1;overflow:hidden">
<i class="" style="display:block;height:100%;width:86.4%;background:#166534">
<div class="" style="padding:11px 0;border-top:1px solid #f0f1f2">
<div class="" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:7px">
<span class="" style="font-size:13px">
<span class="mut" style="font-size:11px;margin-left:4px">
<span class="" style="font-size:13px;font-variant-numeric:tabular-nums">
<div class="" style="height:4px;border-radius:9px;background:#eef0f1;overflow:hidden">
<i class="" style="display:block;height:100%;width:77.3%;background:#166534">
<div class="" style="padding:11px 0;border-top:1px solid #f0f1f2">
<div class="" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:7px">
<span class="" style="font-size:13px">
<span class="mut" style="font-size:11px;margin-left:4px">
<span class="" style="font-size:13px;font-variant-numeric:tabular-nums">
<div class="" style="height:4px;border-radius:9px;background:#eef0f1;overflow:hidden">
<i class="" style="display:block;height:100%;width:100%;background:#166534">
<div class="" style="padding:11px 0;border-top:1px solid #f0f1f2">
<div class="" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:7px">
<span class="" style="font-size:13px">
<span class="mut" style="font-size:11px;margin-left:4px">
<span class="" style="font-size:13px;font-variant-numeric:tabular-nums">
<div class="" style="height:4px;border-radius:9px;background:#eef0f1;overflow:hidden">
<i class="" style="display:block;height:100%;width:72.7%;background:#166534">
<div class="" style="padding:11px 0;border-top:1px solid #f0f1f2">
<div class="" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:7px">
<span class="" style="font-size:13px">
<span class="mut" style="font-size:11px;margin-left:4px">
<span class="" style="font-size:13px;font-variant-numeric:tabular-nums">
<div class="" style="height:4px;border-radius:9px;background:#eef0f1;overflow:hidden">
<i class="" style="display:block;height:100%;width:95.5%;background:#166534">
<div class="" style="padding:11px 0;border-top:1px solid #f0f1f2">
<div class="" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:7px">
<span class="" style="font-size:13px">
<span class="mut" style="font-size:11px;margin-left:4px">
<span class="" style="font-size:13px;font-variant-numeric:tabular-nums">
<div class="" style="height:4px;border-radius:9px;background:#eef0f1;overflow:hidden">
<i class="" style="display:block;height:100%;width:100%;background:#166534">
<div class="" style="padding:11px 0;border-top:1px solid #f0f1f2">
<div class="" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:7px">
<span class="" style="font-size:13px">
<span class="mut" style="font-size:11px;margin-left:4px">
<span class="chip av" style="">
<div class="" style="height:4px;border-radius:9px;background:#eef0f1;overflow:hidden">
<i class="" style="display:block;height:100%;width:50%;background:#d1d5db">
<div class="mut" style="border-top:1px solid #f0f1f2;padding-top:14px;margin-top:2px;font-size:12px">
<div class="" style="display:flex;justify-content:space-between;margin-top:6px">
<div class="note" style="">


## Mockup 13: Mockup 13 · Fund with no score: no card, full-width stat band (CHANGED) changed
Items: SC-9
Files (open them): qa-fixes-mockups/mk-13.html, mk-13.png (light), mk-13.dark.png (dark)

### Verbatim strings (in reading order; build exactly these, nothing else)
- Mockup 13 · Fund with no score: no card, full-width stat band (CHANGED)
- changed
- SC-9, owner item 9. Example: DSP Nifty Next 50 Index Fund (the fund page in your screenshot)
- A tall card of dashes and a blank area on the left for every unscored fund.
- Before
- Stat band
- Current · Invested · Gain · XIRR · Expense ratio
- (large blank area)
- Unifolio Fund Score
- Not scored yet: our score covers diversified equity funds for now
- Rolling returns –
- Beats benchmark –
- Market capture –
- … seven dashes
- After (liquid, arbitrage, debt: permanent, no card)
- Direct Plan
- Debt
- Not scored: liquid funds are not scored
- Stat band, full width
- Current · Invested · Gain · XIRR · Expense ratio
- Below it, the rest of the page moves up.
- After (index fund or ETF: same treatment)
- Not scored: index funds are not scored
- one line in the header chips, no card
- After (a scoreable fund with a data gap)
- Score pending: November expense ratio not loaded
- a slim one-line card, no seven dashes.

### Elements with inline styles (first 120)
<body class="" style="margin:0;padding:24px;max-width:1240px">
<section class="mk" style="">
<span class="pill w" style="">
<div class="ref" style="">
<div class="prob" style="">
<div class="row" style="">
<div class="before" style="">
<div class="lbl" style="">
<div class="box b" style="display:grid;grid-template-columns:1.6fr 1fr;gap:10px">
<div class="" style="border:1px solid #e5e7eb;border-radius:8px;padding:8px;height:200px">
<span class="mut" style="">
<span class="mut" style="">
<div class="" style="border:1px solid #e5e7eb;border-radius:8px;padding:8px;height:200px">
<span class="mut" style="">
<div class="after" style="">
<div class="lbl" style="">
<div class="box" style="">
<div class="" style="margin-bottom:8px">
<span class="chip gd" style="">
<span class="chip gd" style="">
<span class="chip av" style="">
<div class="" style="border:1px solid #e5e7eb;border-radius:8px;padding:8px">
<span class="mut" style="">
<div class="note" style="">
<div class="box" style="margin-top:10px">
<div class="lbl" style="color:#6b7280">
<span class="chip av" style="">
<span class="mut" style="">
<div class="box" style="margin-top:10px">
<div class="lbl" style="color:#6b7280">
<span class="chip av" style="">


## Mockup 2: Mockup 2 · Fund page layout: the empty left area unchanged
Items: SC-04
Files (open them): qa-fixes-mockups/mk-2.html, mk-2.png (light), mk-2.dark.png (dark)

### Verbatim strings (in reading order; build exactly these, nothing else)
- Mockup 2 · Fund page layout: the empty left area
- unchanged
- UI2 / SC-04
- The left box is stretched to the height of the score card, leaving a large blank space.
- Before
- Stat band
- (rest of the box is empty)
- Score card + Risk diagnostics (tall)
- After
- Stat band, full width (NAV · returns · risk · cost · size)
- Score card
- Risk diagnostics, 8 rows in two columns

### Elements with inline styles (first 120)
<body class="" style="margin:0;padding:24px;max-width:1240px">
<section class="mk" style="">
<span class="pill g" style="">
<div class="ref" style="">
<div class="prob" style="">
<div class="row" style="">
<div class="before" style="">
<div class="lbl" style="">
<div class="box" style="display:grid;grid-template-columns:1fr 1fr;gap:10px">
<div class="b" style="height:170px;padding:8px">
<span class="mut" style="">
<div class="b" style="height:170px;padding:8px">
<div class="after" style="">
<div class="lbl" style="">
<div class="box" style="display:grid;gap:10px">
<div class="b" style="padding:8px">
<div class="grid2" style="">
<div class="b" style="padding:8px;height:80px">
<div class="b" style="padding:8px;height:80px">


## Tasks (tests are written by you with file tools, then Claude runs them)

**NOTE for A1-1 (Claude checked the base):** `sv2-retire` already removed most dead V1 files; of the list only `AnalyticsView.tsx` still exists. Run a search for each name, delete only what still exists and has no import, and report what was already gone. The `ScoreDisclaimer` part is unchanged.

### Task A1-1: ScoreDisclaimer and dead V1 removal (SC-5, SC-4)
**Files:** Create `frontend/src/components/ScoreDisclaimer.tsx` and test; modify the score card, Fund scores table footer, mobile list, PDF score page; delete the dead V1 files (`AnalyticsView`, `ScorerSection`, `ScorerGroup`, `FundScoreDetailModal`, `FundScoreCard`, the old `ScoreCard`, `scoreBand()` with Strong/Poor) after `git grep` proves no import.
**Interfaces:** Produces `<ScoreDisclaimer />` (no props; renders the existing methodology not-advice sentence, test id `qf-sc-disclaimer`). A2 and A3 add it to the Home Worth card and the Insights line after this merges.
- [ ] Write `ScoreDisclaimer.test.tsx`: `renders_the_methodology_sentence`, `appears_on_card_table_mobile_list_and_pdf_page`. Expect FAIL.
- [ ] Implement, delete dead files, run lane check, expect PASS. Commit.

### Task A1-2: Score card look and label (mockup 1; SC-1, SC-10)
**Files:** Modify the fund-page `ScoreCard.tsx` (near line 220 for the plan label) and its styles.
**Data:** Contract A fixture `contract-a-score-card.json`.
**States:** scored (full card), provisional (existing chip kept), cost not available (the "not available, counted as 50" chip), loading skeleton, flag off (renders nothing).
**New wording:** none (same labels as today; the plan label reads "Direct plans" or "Regular plans" from `plan`).
- [ ] Tests: `rank_line_says_direct_plans_for_direct`, `cost_part_shows_not_available_chip_and_half_bar`, `seven_parts_with_weights_and_values`, `band_scale_line_and_disclaimer_present`, `renders_nothing_when_flag_off`. Expect FAIL.
- [ ] Rebuild the card to mockup 1: header with "Unifolio score", 34 px score and band chip; rank line; seven rows with weight (muted, 11 px) and value right-aligned with a 4 px neutral bar filled in the single accent; footer with band scale line, not-advice line, "How is this calculated?" link. Run, PASS, compare mockup 1, commit.

### Task A1-3: Not-scored states and fund-page layout (mockups 13 and 2; SC-6, SC-9, SC-8 closed)
**Files:** Modify the score card container, fund-page layout (`stat band` spans full width), `exploreCopy.ts`.
**Data:** Contract A (`not_scored_reason`).
**States:** per reason group: permanent (`debt`, `liquid`, `arbitrage`, `index`, `sectoral_thematic`, `hybrid`, `solution_oriented`, `fund_of_funds`) show one chip line in the header chips row and **no card**; temporary (`history_under_3_years`, `small_group`, `plan_unknown`, `data_missing`) show a slim one-line card naming the reason.
**New wording (to be approved by the owner before merge):** the chip lines `Not scored: liquid funds are not scored`, `... index funds are not scored`, `... sector funds are not scored`, `... hybrid funds are not scored`, `... arbitrage funds are not scored`, `... debt funds are not scored`, plus the slim-card lines per temporary reason. Until approved, keep them as `TODO(copy)` constants.
- [ ] Tests: `permanent_reason_renders_one_chip_and_no_card` (parametrised over the 8), `temporary_reason_renders_slim_card`, `stat_band_is_full_width_without_score_card`, `no_empty_score_rows_for_unscored_fund`. Expect FAIL.
- [ ] Implement per mockups 13 and 2; check at 1280 and 1440. Run, PASS, compare, commit.

### Task A1-4: Methodology tie line (SC-7)
- [ ] Test `methodology_mentions_full_precision_ranking` (one sentence, wording from the packet's New wording list, approved before merge). Implement, commit.

---

---
**Report block (10 lines max):** per task DONE, PARTIAL or BLOCKED; files changed; test files written (names); every place the mockup, the task text and the existing screen disagreed; every string you left as `TODO(copy)`.
