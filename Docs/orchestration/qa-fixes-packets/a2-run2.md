# Packet a2-run2: Gold page, Real Estate page, Add property form

**Worker:** Antigravity (frontend only). **Folder to open:** `C:\Users\Dell\ag-q-a2`. **Branch:** `batch/q-a2-home-gold-ui`. **Base:** `gold-dispersion-rc7 (1680b5cf, plus the contracts commit)`.
**Read in order:** `Docs/orchestration/ui-common-rules-antigravity.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-11-18-palette-reference-for-workers.md`, `Docs/orchestration/2026-12-16-qf-common-rules-antigravity.md`, `Docs/orchestration/qa-fixes-mockups/token-map.md`, then this packet.
**Data contract fixtures:** contract-b-wealth.json (Home) and contract-d-gold-stamp.json (Gold, property) in `Docs/orchestration/qa-fixes-fixtures/`; types in `frontend/src/types/qaFixes.ts`.
**Files you must not touch:** `backend/**`, any other lane's files (see "Owns" lines), `profileNav.ts` unless your task names it.
**Task queue (in this order):** A2-3, A2-4, A2-5.
Line numbers come from tag `gre-rc5`; the base is newer. Search for the symbol and report if the code already changed.

## Mockups (look is the mockup, not the sentences; the **After** panel is what you build, **Before** is context only)

## Mockup 11: Mockup 11 · Add property: PIN fills the locality, calendar only unchanged
Items: 
Files (open them): qa-fixes-mockups/mk-11.html, mk-11.png (light), mk-11.dark.png (dark)

### Verbatim strings (in reading order; build exactly these, nothing else)
- Mockup 11 · Add property: PIN fills the locality, calendar only
- unchanged
- GP1, GD1 / GR-08, GR-11 (needs the PIN directory loaded)
- Before
- PIN 110001 · Locality (blank)
- Purchase date: free typing, no calendar icon on one form
- After
- PIN code
- Locality
- auto
- Purchase date
- Locality is editable. Dates use a calendar picker only, shown as dd/mm/yyyy.

### Elements with inline styles (first 120)
<body class="" style="margin:0;padding:24px;max-width:1240px">
<section class="mk" style="">
<span class="pill g" style="">
<div class="ref" style="">
<div class="row" style="">
<div class="before" style="">
<div class="lbl" style="">
<div class="box b" style="">
<div class="after" style="">
<div class="lbl" style="">
<div class="box" style="">
<div class="grid2" style="">
<input class="f" style="">
<span class="chip ex" style="">
<input class="f" style="">
<div class="" style="margin-top:8px">
<input class="f" style="">
<div class="note" style="">


## Tasks (tests are written by you with file tools, then Claude runs them)

### Task A2-3: Gold page (GD-1, GD-2, GD-3 front end)
**Data:** Contract D fixture.
- [ ] Tests: `sentence_reads_down_when_direction_down` (no "up -₹"), `one_year_hidden_when_null_and_since_date_shown`, `estimated_row_shows_making_charge_pct`, `xirr_dash_shows_needs_year_hint`. Update `goldBenchmarkCopy.ts` (lines 21 to 23) and `SameMoneyInGoldCard.tsx` (lines 103 to 106). **New wording:** "XIRR needs a year of history", "since <date>" form, the down/fell phrasing (approved). Implement, PASS, commit. pass 2 where it needs the corrected rates.

### Task A2-4: Real Estate page and zero member (HM-5, HM-6)
- [ ] Tests: `tiles_show_values_not_dashes`, `empty_chart_cards_are_hidden`, `zero_value_member_row_hidden`, `coming_soon_placeholders_hidden`. Modify `RealEstateTiles.tsx` (lines 74 to 81) and the member list. Implement, PASS, commit.

### Task A2-5: Add property (mockup 11; GD-6, GD-7)
**Files:** `PropertyBasicsStep.tsx` (163 to 190), `CostValueStep.tsx` (line 125), `AddPropertyRoute.tsx` (94 to 95), a shared `DatePicker`.
- [ ] Tests: `single_pin_office_fills_locality_and_stays_editable`, `several_offices_show_chips`, `date_field_has_calendar_and_rejects_typed_text`, `stamp_duty_hint_when_buyer_kind_missing`, `delhi_shows_no_rules_card`, `purchase_date_sent_to_stamp_duty`. **New wording:** the hints "choose buyer kind to fill stamp duty" and "Delhi circle rates are not loaded; enter yours". Implement, PASS, compare mockup 11, commit.

---
**Wording:** all new wording is approved and listed in `Docs/orchestration/2026-12-16-qa-fixes-approved-wording.md`; use those exact strings instead of `TODO(copy)`.

**Report block (10 lines max):** per task DONE, PARTIAL or BLOCKED; files changed; test files written (names); every place the mockup, the task text and the existing screen disagreed; every string you left as `TODO(copy)`.
