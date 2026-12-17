# Packet a2-run1: Held-fund layout, scores table, expense ratio, news rows, watchlist compare, gold page

**Worker:** Antigravity (frontend only). **Folder to open:** `C:\Users\Dell\ag-q2-a2`. **Branch:** `batch/q2-a2-ui` (new, cut from `release/qa-fixes-2`). **Base:** qa-fixes-rc1 (8492aff0) plus the round-2 PIN commit 940c5f56, branch release/qa-fixes-2.
**Read in order:** `Docs/orchestration/2026-12-16-qf-common-rules-antigravity.md`, then `Docs/orchestration/ui-common-rules-antigravity.md`, then `Docs/orchestration/wave-common-rules.md` (wins where they differ). Where the standing rules say no new wording, this packet's wording lines win.
**Spec:** `Docs/orchestration/2026-12-17-qa-round2-fixes-plan.html` (item ids are in each task header; it wins over the task text) and `Docs/orchestration/2026-12-17-qa-round2-report.md` section B for the evidence.
**Never touch:** `backend/**`, any file listed under another lane, the Off limits list in the plan.
**Task queue (in this order):** A2-1, A2-2, A2-3, A2-4, A2-5, A2-6.
Line numbers were read on the base; `git grep -n` is not available to you, so search by symbol and report if the code differs from the task.
**Do not stop for small drift.** If the code differs a little from a task (a constant, a helper's format, a missing example file), follow what the code already does, list it under decisions and carry on. Stop a task only if it needs a file outside its Files list or contradicts the spec in a way that changes behaviour.
**Mockups:** open the files named under each mockup (`Docs/orchestration/qa-fixes2-mockups/mk-N.html`, `mk-N.png` light, `mk-N.dark.png` dark). The After panel is the build target.

## Tasks

### Task A2-1 (R2-5): Held-fund page: stat band across the full width, no empty block

**Files:**
- the held-fund overview page (route /portfolio/mutual-funds/funds/:id; find the component that renders `Current value`, `Invested`, `Total gain`, `XIRR` next to `ScoreCard`: `git grep -n "Unifolio score" frontend/src`)
- its test

**Interfaces:** On staging the left box under the fund header stretches to the height of the score card and shows a large empty area. Build mockup 4 After: the stat band is full width; the score card and risk diagnostics flow beneath it. No stretched empty box at 1280 and 1440 px.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `stat_band_is_full_width_and_not_stretched`
  - `score_card_renders_below_the_band`
  - `no_element_has_a_forced_min_height_equal_to_the_card (assert the band container has no fixed or stretched height class)`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** Layout change only (grid areas or stacking); no copy change.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

#### Mockup 4 (build the After panel; Before is context)
## Mockup 4: Mockup 4 · Held-fund page: no empty block on the left
Items: R2-5
Files (open them): qa-fixes-mockups/mk-4.html, mk-4.png (light), mk-4.dark.png (dark)

### Verbatim strings (in reading order; build exactly these, nothing else)
- Mockup 4 · Held-fund page: no empty block on the left
- R2-5 / G2.
- Before
- Current value / invested / gain / XIRR
- (large empty white area under the numbers)
- 88.0
- Excellent
- After
- Current value
- ₹3,46,491
- Total gain
- +₹93,890
- Unifolio score 88.0
- Excellent
- Stat band across the full width; the score card sits under it.

### Elements with inline styles (first 120)
<body class="" style="margin:0;padding:24px;max-width:1240px">
<section class="mk" style="">
<div class="ref" style="">
<div class="row" style="">
<div class="before" style="">
<div class="lbl" style="">
<div class="row" style="">
<div class="box b" style="min-height:150px">
<div class="mut" style="">
<div class="note" style="">
<div class="box" style="">
<div class="big" style="">
<span class="chip ex" style="">
<div class="bar" style="margin-top:8px">
<i class="" style="width:86%">
<div class="after" style="">
<div class="lbl" style="">
<div class="box" style="">
<div class="grid2" style="">
<div class="mut" style="">
<div class="mut" style="">
<div class="box" style="margin-top:10px">
<div class="row" style="">
<span class="chip ex" style="">
<div class="bar" style="margin-top:8px">
<i class="" style="width:86%">
<div class="note" style="">

### Task A2-2 (R2-7): Scores table: plain flags and a rank or a reason

**Files:**
- frontend/src/features/fund-scores/fundScoresLogic.ts (line ~33 builds `DATA INCOMPLETE: ${metric}`)
- the fund scores table component and copy file in the same folder
- frontend/src/types/qaFixes.ts or the table row type (add optional `not_ranked_reason`)
- tests next to each

**Interfaces:** Plain flags replace the capital-letter text: expense ratio -> `Expense ratio missing for now`, P/E -> `P/E missing for now` (proposed; awaiting owner approval, so keep them as constants in the copy file marked `TODO(copy)`). Rank cell: show the rank when present; when `rank` is null and the new optional field `not_ranked_reason` is set show `Not ranked yet` (proposed, `TODO(copy)`) with the reason as a tooltip: provisional = `Needs more history`, small_group = `Too few funds in its group`, data_gap = `Data missing`. When the field is absent (older API) show the dash as today.

**New wording (owner-approved unless marked TODO(copy)):** Expense ratio missing for now / P/E missing for now / Not ranked yet (+3 tooltips), all TODO(copy)

- [ ] **Step 1: Write the failing tests** (exact names):
  - `flag_text_is_plain_for_ter_and_pe`
  - `rank_shown_when_present`
  - `reason_shown_when_rank_null_and_reason_set`
  - `dash_when_no_reason_field`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** Copy goes in the copy file; the table reads the optional field defensively.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

#### Mockup 5 (build the After panel; Before is context)
## Mockup 5: Mockup 5 · Fund scores table: plain flags, and a rank or a reason
Items: R2-7
Files (open them): qa-fixes-mockups/mk-5.html, mk-5.png (light), mk-5.dark.png (dark)

### Verbatim strings (in reading order; build exactly these, nothing else)
- Mockup 5 · Fund scores table: plain flags, and a rank or a reason
- R2-7 / G6. Flag wording to be approved.
- Before
- Parag Parikh Flexi Cap
- 88.0 · rank
- -
- DATA INCOMPLETE: TER
- DATA INCOMPLETE: PE
- After
- Parag Parikh Flexi Cap
- 88.0 · rank
- 3 of 24
- Expense ratio missing for now
- P/E missing for now
- If a fund truly cannot be ranked: "Not ranked yet: too few funds in its group".

### Elements with inline styles (first 120)
<body class="" style="margin:0;padding:24px;max-width:1240px">
<section class="mk" style="">
<div class="ref" style="">
<div class="row" style="">
<div class="before" style="">
<div class="lbl" style="">
<div class="box b" style="">
<div class="li" style="">
<span class="chip gd" style="">
<span class="chip gd" style="">
<div class="after" style="">
<div class="lbl" style="">
<div class="box" style="">
<div class="li" style="">
<span class="chip gd" style="">
<span class="chip gd" style="">
<div class="note" style="">

### Task A2-3 (R2-8): Expense ratio: one value in all three places

**Files:**
- frontend/src/features/explore/components/ContextNumber.tsx and ContextNumber.props.ts
- frontend/src/features/explore/components/ReportCard.tsx
- frontend/src/features/explore/exploreCopy.ts (`no_cost_data` near line 548; `expenseMissing` line 105)
- types: frontend/src/features/explore/types.ts
- tests next to each

**Interfaces:** Backend task C2-2 adds optional `expense_ratio_value` (string, two decimals) and `expense_ratio_as_of` (`YYYY-MM`) to the key-number entry for expense ratio and to the report-card cost row. Build mockup 6 After: Key numbers shows `0.38%` with a small `as of Oct 2026` line instead of a dash; the report card cost row shows the ratio when there is no peer comparison instead of `Expense ratio not available.` Use the existing comparison sentence when a percentile exists. New strings (proposed; `TODO(copy)`): `as of {month} {year}` and `Expense ratio {value}%.` Everything else keeps today's text. If the fields are absent, behave exactly as today.

**New wording (owner-approved unless marked TODO(copy)):** as of {month} {year} / Expense ratio {value}%. both TODO(copy)

- [ ] **Step 1: Write the failing tests** (exact names):
  - `key_number_shows_value_and_as_of_when_fields_present`
  - `key_number_unchanged_when_fields_absent`
  - `report_card_shows_ratio_when_no_percentile`
  - `report_card_keeps_comparison_sentence_when_percentile_exists`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** Read only from the payload; no client-side maths.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

#### Mockup 6 (build the After panel; Before is context)
## Mockup 6: Mockup 6 · One expense ratio everywhere on the fund page
Items: R2-8
Files (open them): qa-fixes-mockups/mk-6.html, mk-6.png (light), mk-6.dark.png (dark)

### Verbatim strings (in reading order; build exactly these, nothing else)
- Mockup 6 · One expense ratio everywhere on the fund page
- R2-8 / G7.
- Before
- Fund at a glance
- 0.38%
- Key numbers
- -
- Report card
- Expense ratio not available
- After
- Fund at a glance
- 0.38%
- as of Oct 2026
- Key numbers
- 0.38%
- as of Oct 2026
- Report card
- Cost: 0.38%, better than 60% of similar funds

### Elements with inline styles (first 120)
<body class="" style="margin:0;padding:24px;max-width:1240px">
<section class="mk" style="">
<div class="ref" style="">
<div class="row" style="">
<div class="before" style="">
<div class="lbl" style="">
<div class="row3" style="">
<div class="box b" style="">
<div class="mut" style="">
<div class="box b" style="">
<div class="mut" style="">
<div class="box b" style="">
<div class="mut" style="">
<div class="after" style="">
<div class="lbl" style="">
<div class="row3" style="">
<div class="box" style="">
<div class="mut" style="">
<div class="note" style="">
<div class="box" style="">
<div class="mut" style="">
<div class="note" style="">
<div class="box" style="">
<div class="mut" style="">

### Task A2-4 (R2-17): News rows: the arrow always means a site opens

**Files:**
- frontend/src/features/explore/components/UpdatesList.tsx and its types
- frontend/src/features/explore/types.ts (add optional `link_kind`)
- UpdatesList.test.tsx

**Interfaces:** Backend task C2-3 adds `link_kind: "source" | "fund_page" | "none"` on each item (`url` unchanged). Mockup 7 After: `source` -> row is a link that opens `url` in a new tab (`target=_blank`, `rel=noopener noreferrer`) with the existing arrow; `fund_page` -> in-app link to the fund page tab, no outward arrow, label unchanged; `none` -> not a link, no arrow, no pointer cursor. If `link_kind` is absent derive it: `url` starting `http` -> source, starting `/` -> fund_page, null -> none. Keep every existing string.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `source_row_opens_url_in_new_tab_with_arrow`
  - `fund_page_row_is_in_app_without_outward_arrow`
  - `none_row_is_not_clickable_and_has_no_arrow`
  - `kind_is_derived_from_url_when_field_missing`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** One small helper `linkKind(item)` in the component folder.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

#### Mockup 7 (build the After panel; Before is context)
## Mockup 7: Mockup 7 · News rows: an arrow always means a site opens
Items: R2-17
Files (open them): qa-fixes-mockups/mk-7.html, mk-7.png (light), mk-7.dark.png (dark)

### Verbatim strings (in reading order; build exactly these, nothing else)
- Mockup 7 · News rows: an arrow always means a site opens
- R2-17 / G11.
- Before
- Fund manager change at XYZ ↗
- opens Portfolio tab
- Scheme update ↗
- nothing happens
- After
- Fund manager change at XYZ
- moneycontrol.com ↗
- Scheme update
- no link, not clickable
- What changed this month
- Open Portfolio tab ›

### Elements with inline styles (first 120)
<body class="" style="margin:0;padding:24px;max-width:1240px">
<section class="mk" style="">
<div class="ref" style="">
<div class="row" style="">
<div class="before" style="">
<div class="lbl" style="">
<div class="box b" style="">
<div class="li" style="">
<span class="mut" style="">
<div class="li" style="">
<span class="mut" style="">
<div class="after" style="">
<div class="lbl" style="">
<div class="box" style="">
<div class="li" style="">
<div class="li" style="">
<span class="mut" style="">
<div class="li" style="">

### Task A2-5 (R2-18): Watchlist: tick funds to compare

**Files:**
- frontend/src/features/explore/WatchlistPage.tsx
- frontend/src/features/explore/components/WatchlistRow.tsx
- the existing compare tray hook frontend/src/features/explore/useCompareTray.ts (use as is)
- tests next to each

**Interfaces:** Mockup 8 After. Each watchlist row gets a checkbox bound to the existing compare tray (`tray.add/remove/has`, max 3). The existing `Compare side by side` button turns on at two funds and links to `tray.href`. Accessible name uses the existing compare copy (`exploreCompareCopy`), with the fund name. No new visible words.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `ticking_two_rows_enables_compare_and_links_to_tray_href`
  - `third_tick_allowed_fourth_blocked_with_existing_full_state`
  - `unticking_removes_from_tray`
  - `checkbox_state_matches_tray_after_reload (sessionStorage)`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** Reuse the tray; do not add state.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

#### Mockup 8 (build the After panel; Before is context)
## Mockup 8: Mockup 8 · Watchlist: tick two funds to compare
Items: R2-18
Files (open them): qa-fixes-mockups/mk-8.html, mk-8.png (light), mk-8.dark.png (dark)

### Verbatim strings (in reading order; build exactly these, nothing else)
- Mockup 8 · Watchlist: tick two funds to compare
- R2-18 / G12.
- Before
- ICICI Prudential Focused
- Off
- Remove
- Invesco India Contra
- Off
- Remove
- Compare side by side (greyed): add at least two funds. No way to add.
- After
- ☑ ICICI Prudential Focused
- Off
- Remove
- ☑ Invesco India Contra
- Off
- Remove
- Compare side by side →
- 2 of 3 chosen. One more allowed.

### Elements with inline styles (first 120)
<body class="" style="margin:0;padding:24px;max-width:1240px">
<section class="mk" style="">
<div class="ref" style="">
<div class="row" style="">
<div class="before" style="">
<div class="lbl" style="">
<div class="box b" style="">
<div class="li" style="">
<span class="chip gd" style="">
<div class="li" style="">
<span class="chip gd" style="">
<div class="note" style="">
<div class="after" style="">
<div class="lbl" style="">
<div class="box" style="">
<div class="li" style="">
<span class="chip gd" style="">
<div class="li" style="">
<span class="chip gd" style="">
<p class="" style="text-align:right;margin:10px 0 0">
<span class="btn" style="">
<div class="note" style="">

### Task A2-6 (R2-15): Gold page: one price date; empty Past holdings sentence

**Files:**
- frontend/src/features/gold/GoldDashboardPage.tsx (header `Prices as on ...` and the value card date)
- frontend/src/features/gold/PastHoldingsTab.tsx and goldPastCopy.ts
- tests next to each

**Interfaces:** Mockup 11 After. The header and the Total gold value card both show the price date from the same field (staging showed 16 Dec in the header and 17 Dec on the card). Past holdings with no rows shows the approved sentence `No past holdings yet.` under the heading; the table headers stay hidden when empty.

**New wording (owner-approved unless marked TODO(copy)):** No past holdings yet.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `header_and_card_use_the_same_date`
  - `past_holdings_empty_shows_sentence_and_no_table_headers`
  - `past_holdings_with_rows_unchanged`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** Date comes from the payload (`prices_as_of` or the field the header already reads).
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

#### Mockup 11 (build the After panel; Before is context)
## Mockup 11: Mockup 11 · Gold page: one price date, a sentence when empty
Items: R2-15
Files (open them): qa-fixes-mockups/mk-11.html, mk-11.png (light), mk-11.dark.png (dark)

### Verbatim strings (in reading order; build exactly these, nothing else)
- Mockup 11 · Gold page: one price date, a sentence when empty
- R2-15 / G16, G17.
- Before
- Gold
- Prices as on 16 Dec 2026
- Total gold value ... 17 Dec 2026
- Past holdings
- HOLDING OWNER SOLD ON ...
- After
- Gold
- Prices as on 16 Dec 2026
- Total gold value as on 16 Dec 2026
- Past holdings
- No past holdings yet.

### Elements with inline styles (first 120)
<body class="" style="margin:0;padding:24px;max-width:1240px">
<section class="mk" style="">
<div class="ref" style="">
<div class="row" style="">
<div class="before" style="">
<div class="lbl" style="">
<div class="box b" style="">
<div class="mut" style="">
<div class="mut" style="">
<b class="" style="display:block;margin-top:10px">
<div class="mut" style="">
<div class="after" style="">
<div class="lbl" style="">
<div class="box" style="">
<div class="mut" style="">
<div class="mut" style="">
<b class="" style="display:block;margin-top:10px">
<p class="mut" style="">


## Report format
Per task DONE/BLOCKED, files changed, test files written, disagreements with the mockup, `TODO(copy)` list, what you could not check.
