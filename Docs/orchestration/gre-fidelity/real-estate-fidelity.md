# Real estate fidelity pass (built components vs approved mockups)

Date: 11 Dec 2026. Branch `batch/gre`, folder `C:\Users\Dell\lanes\unifolio-gre`. Nothing in the repo was changed except this file.

## 1. How it was checked (and what it does not cover)

- Harness: a throwaway Vite app outside the repo (`C:\Users\Dell\AppData\Local\Temp\claude\fidelity-harness\`: `main.tsx`, `vite.config.ts`, `capture.py`, `contrast.py`), run in WSL against a hard-linked copy of the repo's `node_modules` (`~/fid-gre`), importing the repo's own `src` (real `index.css`, shell tokens, Tailwind, CSS modules) and the repo fixtures (`features/real-estate/fixtures/*.json`, the same props the red tests use). It worked at the first serious attempt.
- Screenshots were taken with Playwright Chromium from the backend venv (full-page captures, light and dark), not with the built-in browser pane: the pane scales a tall viewport down to about 374 px wide, which is useless for comparison. The pane was only used to confirm the server answers.
- Widths: the mockups draw the content column at about 752 px (the frame is 1002 px wide with a 200 px sidebar), so every state was captured at 752 px content width for a like-for-like picture; R1, R2, R12, R13, R6, R3 to R5, R8 to R11 were also captured at 1440x810 and 1280x600 (page width equals viewport width in every case: no horizontal overflow at 1440 or 1280).
- Dark: captured for every state; a scripted contrast scan (WCAG 4.5 body, 3.0 large) ran on every state in both themes.
- Not covered: the app shell, `PropertyDetailRoute` header, breadcrumb and tab strip (R6, R7, R8, R9, R10 draw them; they are not in the components), the route wrappers, W6 chips (`BorrowerShareChips`, `OwnershipRelationRow`) as a separate frame, `RentCheckCard` inside its modal. `compare_gre.py` was not run: it compares captured element trees against `.tree.json`, and this harness produces pictures, not trees; comparison here is visual plus measured widths.
- Fonts: DM Sans loaded from the app's own font link (mockups were drawn in a system font), so type differences below are sizes and weights only, never family.
- Ignored as accepted: 18px to 20px radius and spacing token mapping, raw values in inputs forced by tests (`7500000`, `2021-06-15`), elements with no payload field (R1 sparkline and data sub-lines, the three panel shells, R1 "Oldest valuation" value, R13 plot sub-type/acre line, V8 lead-in percent sentence, V10 renewal and suggestion lines).

Severity: BLOCKER = wrong or unusable as shipped; SHOULD = visibly differs from the approved drawing; NIT = polish.

## 2. Findings per card

### R1 `RealEstateDashboardPage` + `RealEstateTiles` + `PropertyCard` grid (states R1; 752, 1440, 1280; light, dark)

| # | Sev | Difference | Likely file and fix |
|---|---|---|---|
| 1 | SHOULD | Tiles are a ragged grid at 1440: 3 tiles, then 4, then one orphan ("Oldest valuation"). Drawing: hero spans 2 columns x 2 rows, then 2 + 2, then 3 (the last one wide). | `RealEstateTiles.tsx`: explicit grid areas (hero 2x2, then a 2-column block, then a 3-up row) |
| 2 | SHOULD | Hero tile is not larger or accented (no lavender wash, label in accent colour, bigger value). It reads as the first of eight. | `RealEstateTiles.tsx` hero variant class |
| 3 | SHOULD | Tile labels are sentence case, regular weight; drawing uses small uppercase tracked eyebrows. | `RealEstateTiles.tsx` label style (shared eyebrow token) |
| 4 | SHOULD | Value baseline jumps: tiles without a sub-line (Property loans, Annual rental income, Overall appreciation, Share of tracked wealth) push the value to the bottom, tiles with a sub-line keep it under the label. | `RealEstateTiles.tsx`: stop vertical space-between, reserve sub-line height or top-align |
| 5 | SHOULD | The three panel shells draw a bare heading in a 56 px box; fine as decided (D7), but the "By property group" caption sits far right with no content under it. | accepted shells; no change unless D7 is reopened |
| 6 | NIT | Group / Use / Sort selects have no chevron. | `RealEstateDashboardPage.tsx` select styling |
| 7 | NIT | Cards: hairline divider between source line and metrics (drawing has none), no soft shadow. | `PropertyCard.tsx` |
| 8 | NIT | Disclaimer runs full width at 1440 with no top rule, drawing is a small muted line under a rule. | `RealEstateDashboardPage.tsx` |
| 9 | SHOULD | At 752 px the page overflows horizontally by about 35 px (document 827 vs 792): the growth chart does not shrink. | `RealEstateGrowthChart.tsx` (see R12 row 4) |
| 10 | SHOULD | Primary green button (white text, token green) is 2.28:1 in both themes ("Add property"). | token-level (button primary background), not this file; shared with every primary button below |

Property card source badges are all grey because every fixture row says `self`; tone logic could not be seen with these fixtures (amber when stale appears correctly on the plot card). Dark mode of R1 matches the dark drawing in structure; no dark-only defect.

### R2 `RealEstateEmptyState` (R2; 752, 1440, 1280)

| # | Sev | Difference | Fix |
|---|---|---|---|
| 1 | NIT | Panel is white with a solid border; drawing has a lavender top wash and dashed border. | `RealEstateEmptyState.tsx` panel class |
| 2 | NIT | Option cards are grey-filled; drawing has white cards with soft shadow. | same |
| 3 | NIT | "Add property" buttons have no plus icon or glow. | same |

Copy, order and the missing upload option all match.

### R12 `RealEstateGrowthChart` (R12, and inside R1; 752, 1440, 1280; Net and Both)

| # | Sev | Difference | Fix |
|---|---|---|---|
| 1 | BLOCKER | "Invested cost" is drawn as a smooth dashed curve. The drawing, packet and R12 note require a STEP line (cost rises only on purchase or capital spend); a curve reads as growth. | `RealEstateGrowthChart.tsx`: use step-after curve for `invested` |
| 2 | SHOULD | Last x tick is clipped ("30 Sep 2"); same clip shows in R6's value chart. | chart right padding / `text-anchor` for last tick (shared chart code) |
| 3 | SHOULD | X ticks are full dates (`15 Jun 2021`, `01 Oct 2021`); drawing shows year-end ticks (2021 to 2026). | tick formatter |
| 4 | SHOULD | Plot area is about 160 px tall (drawing about 250 px) and has a fixed minimum width that causes the 752 px overflow. | chart height and `width: 100%` |
| 5 | NIT | Y axis starts at 60 L, drawing starts at 0; lines are 1.5 px (drawing 3 px) and have no end-point dots. | chart options |
| 6 | NIT | With `net_value: null` in the fixture "Net of loans" is in the legend but not drawn (fixture limit, not a defect). | none |

### R13 `PropertyCard` variants (R13; 752 three-up, 1440)

| # | Sev | Difference | Fix |
|---|---|---|---|
| 1 | SHOULD | "Under construction" badge is lavender/indigo; drawing is blue. Same info-tone mapping drives the info banners elsewhere (R4, R3). | info tone token vs drawing blue; confirm which is intended |
| 2 | NIT | "Not rented · add rent" is an underlined link; drawing is bold plain text. | `PropertyCard.tsx` |
| 3 | NIT | Stale chip wraps to three lines in a narrow card; single line from about 300 px. | `PropertyCard.tsx` chip `white-space` |
| 4 | NIT | Extra divider and shadow as in R1. | `PropertyCard.tsx` |

Content per variant (under construction, vacant, plot, hidden rows) matches the drawing.

### R3 / V7 `AddPropertyFlow` step 1 + `PropertyBasicsStep` (R3, V7; modal at 1440 tall)

Built is the V7 four-typed-fields layout inside a modal with the R3 step bar; R3's name/type/owners grid is not built (decided).

| # | Sev | Difference | Fix |
|---|---|---|---|
| 1 | SHOULD | Info banner is lavender with a tiny icon; drawing is blue with a larger icon and bold "finish later" plus linked "from the property page". | `AddPropertyFlow.tsx` banner |
| 2 | SHOULD | Stamp-duty and value-today hints are shorter than the drawing (no formula line, "NHB RESIDEX Pune . Jun 2026" only). | `PropertyBasicsStep.tsx` hints (copy file) |
| 3 | NIT | Dialog title 18 px; drawing 22 px bold; footer has an extra grey "Save property" beside "Continue". | accepted by flow design |
| 4 | NIT | Auto fields show an empty value with an "auto" pill until typed (Name). | `PropertyBasicsStep.tsx` |

### R4 `CostValueStep` (R4; modal at 1440 tall)

| # | Sev | Difference | Fix |
|---|---|---|---|
| 1 | BLOCKER | Two visible placeholder labels at the top of the step: "TODO(copy): Buyer kind" and "TODO(copy): Area kind" (Optional selects). Not in the drawing; unapproved copy reaches the user. | `CostValueStep.tsx` lines 90 and 112: real labels from the approved copy file, or hide until approved |
| 2 | SHOULD | "Value per sq ft" is a hard-coded dash even with area 1,200 and value 1,35,00,000 (drawing: "₹11,250 on 1,200 sq ft carpet"). | `CostValueStep.tsx` line 387: compute with decimal helper or hide until a value exists |
| 3 | SHOULD | "Use suggestion" is a wrapped, underlined two-line link; drawing is a one-line bold action at the right edge, with an "illustrative" chip inline. | banner layout in `CostValueStep.tsx` |
| 4 | SHOULD | "Today's value" card header carries a stray "Rs 1,35,00,000 -" at the right. | `CostValueStep.tsx` header |
| 5 | NIT | Carpet area is two boxes (number + unit select), 35 px unit hint wraps to two lines. | `CostValueStep.tsx` |
| 6 | NIT | Info banner colour (see R13 row 1). | token |

### R5 `IncomeLoanStep` (R5; modal at 1440 tall)

| # | Sev | Difference | Fix |
|---|---|---|---|
| 1 | SHOULD | Maintenance amount box is about 35 px wide beside a "Monthly" toggle (cannot show "5,000"). | `IncomeLoanStep.tsx` maintenance row grid |
| 2 | SHOULD | Loan grid: "Rate . tenure" field plus a separate "Tenure years" field, so tenure is asked twice; drawing is Provider/Original amount, Start date/Rate-tenure, EMI/Outstanding. | `IncomeLoanStep.tsx` loan grid |
| 3 | NIT | "shown because Rented" chip missing on the Rent panel. | `IncomeLoanStep.tsx` |
| 4 | NIT | Completed steps are outline circles; drawing is soft-green filled circle with tick. | step bar |

### W5 duplicate banner and old purchase (`DuplicatePropertyBanner`, `WorthAboutTodayField`; W5)

| # | Sev | Difference | Fix |
|---|---|---|---|
| 1 | SHOULD | Banner text reads "Is this the same flat? Baner Flat already has a flat in 411045": the property name is used where the drawing names the owner ("Mrs X already has"). | `realEstateCopy.todoCopy.duplicate` template or `DuplicatePropertyBanner.tsx` (payload has no owner: reword to "A flat you added, Baner Flat, ...") |
| 2 | SHOULD | Banner wraps to three lines with the two actions as underlined links; drawing is one line, bold actions. | `DuplicatePropertyBanner.tsx` layout |
| 3 | NIT | Hint under carpet area starts with a lone dash when empty ("- . Show unit ..."). Today's value header shows "- -". | `CostValueStep.tsx` |
| 4 | BLOCKER | (same as R4 row 1) TODO(copy) labels also show here. | see R4 |

### R6 `PropertyValuationTab` (R6; 1440)

| # | Sev | Difference | Fix |
|---|---|---|---|
| 1 | SHOULD | Four of ten metric tiles are drawn (current, net, invested, index estimate). Appreciation is in the payload (`appreciation_pct`) and "Last professional valuation" is derivable from `valuations`, but neither is drawn; CAGR, yield and value per sq ft have no field. | `PropertyValuationTab.tsx`: add appreciation and last-valuation-report tiles |
| 2 | SHOULD | Value-over-time chart: same clipped last tick (see R12 row 2), area gradient fill where drawing is a plain line. | chart |
| 3 | NIT | History table has no "By" column (no field); header "Date / Value / Source" are sentence case not uppercase small. | table head style |
| 4 | NIT | Tiles are a 3 + 1 grid with an orphan index tile (same grid story as R1 row 1). | grid |

### R7 `UpdateValueSheet` (R7; modal)

| # | Sev | Difference | Fix |
|---|---|---|---|
| 1 | SHOULD | Valuation date is a native `mm/dd/yyyy` date input with the browser calendar icon; drawing is a formatted "21 Nov 2026" field. Locale-dependent and breaks the "dd Mon yyyy" convention used elsewhere. | `UpdateValueSheet.tsx`: formatted text field or wrapper around the date input |
| 2 | SHOULD | Suggestion banner lacks the "illustrative" chip and is lavender not blue. | `UpdateValueSheet.tsx` |
| 3 | NIT | Close button shows the focus ring on open (autofocus). | `Modal` focus target (use first field) |
| 4 | NIT | Field labels are light grey regular; drawing is dark semi-bold. Title 18 vs 14 px. | label token |

### V8 `IndexCheckCard` (V8; 752)

Matches structure (three tiles, nudge, four actions). SHOULD: none beyond omitted data (lead-in percent sentence, warn icon, "Self-estimated . Sep 2026" badge position is in the title row, fine). NIT: "Use" button text contrast 2.28:1 (token).

### W9 `IndexEstimateBlock` (W9; 752)

| # | Sev | Difference | Fix |
|---|---|---|---|
| 1 | SHOULD | The grey disclaimer box ("Your value moved with the NHB ... This is not a valuation") is missing although the payload has `disclaimer`. | `IndexEstimateBlock.tsx`: render `estimate.disclaimer` |
| 2 | SHOULD | Info and warning banners have no leading icon (the drawing has both). | same |
| 3 | NIT | "On / Off" switch: selected state is a white pill, drawing is a black pill; "Lower confidence" chip contrast 4.45:1. | switch style |

### R8 `LoanPanel` (R8; 752, 1440)

| # | Sev | Difference | Fix |
|---|---|---|---|
| 1 | SHOULD | Rows "EMIs paid" and "Ends" are missing; stale nudge lacks "Balance last updated N months ago." | `LoanPanel.tsx` (derive from `first_emi_date`, `months`, `as_on` with the date helpers) |
| 2 | NIT | Row labels are 15 px, drawing 13 px; "Add another loan" button is above the nudge (drawing: in the title row). | type scale |

### V9 `LoanSolveSheet` (V9; modal)

| # | Sev | Difference | Fix |
|---|---|---|---|
| 1 | BLOCKER | The sheet has no title: the header bar is empty with only the close button (which takes the focus ring), and the dialog has no accessible name. Drawing: "Home loan . Flat . Baner". | `LoanSolveSheet.tsx` line 190: pass `title` to `Modal` |
| 2 | SHOULD | Fields: Lender and Start are missing; Tenure shows "240" (months) with no unit, Rate shows "8.5" with no "% a year"; no "Solved from the other three" hint; no "I know the balance" secondary button. | `LoanSolveSheet.tsx` |
| 3 | SHOULD | Summary line starts lowercase "outstanding about ..." and lost "After 63 EMIs:" and "ends Jun 2041". | copy file / `LoanSolveSheet.tsx` |

### R9 `RentExpensesPanel` (R9; 752, 1440)

| # | Sev | Difference | Fix |
|---|---|---|---|
| 1 | SHOULD | Percentages print to one decimal (4.0%, 6.5%, 3.4%); drawing prints two (4.00%, 6.51%, 3.41%). The "Yield on cost" tile has no "on Rs 83 L invested" sub-line. | `formatPercent` precision for yields; `RentExpensesPanel.tsx` |
| 2 | NIT | "Annual expenses" total row and "(5,000 x 12)" detail missing (no field). | none |

### V10 `RentCheckCard` (V10; 752)

NIT: shipped as a plain card, drawing is a centred modal card (wrapper must supply the sheet); yield line is 4.0% and 3.4% (one decimal). Renewal context and suggestion lines are omitted (no fields).

### R10 / W10 `ReadyReckonerCard` (R10, W10; 752)

| # | Sev | Difference | Fix |
|---|---|---|---|
| 1 | SHOULD | "Difference" prints only the percentage (26.14%); drawing prints amount and percentage ("27,97,659 . 26.14%"). | `ReadyReckonerCard.tsx` |
| 2 | SHOULD | "Where do I find my state's rate?" shows 2 of 5 links (Karnataka, Tamil Nadu, Other states are missing). | link list in `ReadyReckonerCard.tsx` / copy |
| 3 | SHOULD | W10: "Use" (Residential, auto) and "Area on RR basis" auto fields missing from the Delhi picker. | `ReadyReckonerCard.tsx` delhi mode |

### R11 `OwnershipSplitEditor` (R11; 752)

| # | Sev | Difference | Fix |
|---|---|---|---|
| 1 | SHOULD | Built is the editable W6 table (Owner, Relation, Share %); drawing's read-out columns "Value share" and "Net share" (with "not counted" for the outside owner) are absent, and the banner lacks "(75% of Rs 90.0 L), not Rs 90.0 L". | `OwnershipSplitEditor.tsx` (props carry only `familyNetValue`; needs total net for the share maths) |
| 2 | NIT | Save button sits outside the card. | layout |

### W7 `PropertyReminderCard`, `RemindersSettingsBlock` (W7; 752)

NIT only: the bold lead-in ("We are estimating this value from the NHB city index.") is regular weight; "for the whole family" sits next to the title rather than right-aligned; "Update value" contrast 2.28:1 (token).

## 3. Dark mode and contrast (scripted scan, all states)

- BLOCKER none. SHOULD: primary green buttons and step number badges use white on `#22c55e`-class green at 2.28:1 (Add property, Save property, Save value, Save loan, Continue, Yes, Update value, step "2"/"3") in light and dark; fix once in the primary button token, not per component.
- SHOULD: dark info banner text 4.37:1 (R4, W5, R11) just under 4.5.
- NIT: 12 px chips at 4.48:1 (Self-estimated, Rented, Land, Gross, Both) in light.
- Dark drawings match structurally (R1 checked against the dark PNG); no dark-only layout or token defect found.

## 4. Counts and top five

BLOCKER 4 rows (3 distinct defects: TODO(copy) labels in CostValueStep, V9 sheet without title, invested cost not a step line; the TODO(copy) one is listed under R4 and W5), SHOULD 30, NIT 21.

Five most important: (1) `CostValueStep.tsx` shows "TODO(copy): Buyer kind / Area kind" to users; (2) `LoanSolveSheet.tsx` has no dialog title, plus missing Lender/Start fields and unit-less tenure; (3) growth chart draws invested cost as a smooth curve instead of a step line, clips its last tick, and is too short and wide (752 overflow); (4) dashboard tiles: ragged grid, no hero emphasis, baselines drift, labels not eyebrow style; (5) primary green button contrast 2.28:1 everywhere (token), plus the unfinished V9/R5 field sets and the "Value per sq ft" hard-coded dash.
