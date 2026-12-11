# Gold fidelity pass (built components vs approved mockups)

Date: 11 Dec 2026. Branch `batch/gre`, folder `C:\Users\Dell\lanes\unifolio-gre`. Nothing in the repo was changed except this file.

## 1. How it was checked (and what it does not cover)

- Harness: the same throwaway Vite app as the real-estate pass (`C:\Users\Dell\AppData\Local\Temp\claude\fidelity-harness\`), extended in `main.tsx` with 34 gold cases built from `features/gold/fixtures/*.json` (the red-test props). Run in WSL (`~/fid-gre`, Playwright Chromium, `capture.py`, `contrast.py`). Captures are in `fidelity-harness\outg\`.
- Widths: every state at 752 px content width, light and dark (66 PNGs). Dashboard states (family, member, rough, unavailable, empty) also at 1440x810; dashboard, G9, G10, G13 also at 1280x600. No horizontal overflow at 752, 1440 or 1280.
- Compared by eye against the `.png` mockups; dark checked structurally against `G1.dark.png`, other dark states only through the contrast scan (no dark-only layout defect seen).
- Interactive captures also taken: SGB search results (G4), ETF search and pick (G5).
- Not covered: app shell, sidebar, route headers, breadcrumb and tab strips (G9, G10, G13 draw Overview / Transactions / Interest / Price history and Current / Past holdings tabs, Add purchase / Record sale / Edit buttons; these live in routes, not in the components), W4 consent, W8 data sources, G15 demat import (Phase 3), `GoldHoldingRoute` and `AddGoldRoute` wiring, loading skeleton and error states beyond a glance (they look fine).
- Fixture limits: the family fixture carries no `chip` values, no member name for the owner picker, no online price shown; "Share of tracked wealth" is "—" because the payload has no value. Those are flagged only where the component, not the fixture, is the cause.
- Ignored as accepted: no sparkline, legend percents, extra filters (Held in / Sort / Owner), step 3 labelled Review, raw input values (`92400`, `2.5`), whole-rupee rounding of amounts, token mapping (18 vs 20 px radius, lavender info tone).
- Severity: BLOCKER = wrong or unusable as shipped; SHOULD = visibly differs from the approved drawing; NIT = polish.

## 2. Findings per card

### A-G1 Gold dashboard (G1, G1b, G2, W1, G11 dashboard side; states: family, member+SGB filter, rough, unavailable, stale, empty, loading, error)

| # | Sev | Difference | Likely file and fix |
|---|---|---|---|
| 1 | SHOULD | Hero tile "Total gold value" is a solid saturated green block (white text, 2.28:1); drawing is a warm amber wash with accent eyebrow label, larger value and a gold identity. | `GoldTiles.tsx` hero variant: amber wash + dark text |
| 2 | SHOULD | Tile grid: 2 columns at 752 (8 tiles in 4 rows); 4 + 4 at 1440 with the hero the same size as the rest. Drawing: hero 2x2, then a 2 + 2 block, then 3 (last one wide). | `GoldTiles.tsx` explicit grid areas |
| 3 | SHOULD | Tile labels are sentence case regular; drawing uses small uppercase tracked eyebrows. | `GoldTiles.tsx` label style (shared eyebrow token) |
| 4 | SHOULD | Sub-lines missing: "215.7% return" under Profit/loss, "of Rs 8.80 Cr tracked" under Share of wealth, "Series I . 20 g" under Next maturity, hero "30 Sep 2026 . 6 holdings". Value baseline drifts (tiles without a sub-line sit lower). | `GoldTiles.tsx`; fields exist in `tiles` payload except tracked-wealth |
| 5 | SHOULD | "Gold itself" benchmark card is not on the page; the type-split card stays half width with an empty slot beside it at 1440. Drawing puts the card there (V6 component exists and is correct). | `GoldDashboardPage.tsx`: render `GoldBenchmarkCard` beside the donut (integration, not a component defect) |
| 6 | SHOULD | Donut card lacks the grey note "63% of your gold is in paper form (SGB, ETF, fund); 37% is physical." | `GoldAllocationDonut.tsx` |
| 7 | SHOULD | Table with the chip column wraps values at 752: "Rs 3.10 / L", "19,233 / u", "about 175 / g", family total (W1 and G12 views); drawing fits one line per cell. | `GoldHoldingsTable.tsx`: `white-space: nowrap` on numeric cells, tighter column padding |
| 8 | SHOULD | G1b: no scope subtitle ("Mrs X . SGB only . 30 Sep 2026"); tile still reads "Family gold XIRR" for one member (drawing "XIRR", "held 2.8 years"); all 8 tiles shown where drawing re-scopes to 4. | `GoldDashboardPage.tsx` subtitle, `GoldTiles.tsx` label by scope |
| 9 | SHOULD | Stale state (`status: "stale"`, 4 business days) shows nothing: no "feed delayed" subtitle, no amber banner with Details, no "Price delayed" chip on the row. The holding detail does show the banner, the dashboard does not. | `GoldDashboardPage.tsx` (no stale branch at all), `GoldHoldingsTable.tsx` chip |
| 10 | SHOULD | Row chips (Early exit open, Matures '31, NAV price, From MF statement, 22K . 54.96 g fine) never appear with the family fixture; only Rough and Gift chips render (W1). Confirm the backend sends `chip` for every row or derive them. | `GoldHoldingsTable.tsx` / payload |
| 11 | NIT | Active type chip is soft green; drawing is a black pill. | `GoldFilters.tsx` |
| 12 | NIT | Donut legend sorted alphabetically (ETF, Fund, Physical, SGB), drawing order SGB, ETF, Fund, Physical; ETF colour teal vs drawing yellow. | `GoldAllocationDonut.tsx` |
| 13 | NIT | Return column is green text; drawing is plain. | `GoldHoldingsTable.tsx` |
| 14 | NIT | Disclaimer has no top rule and runs full width at 1440 (drawing: small muted two lines under a rule). | `GoldDisclaimer.tsx` |
| 15 | NIT | W1 banner sits above the tiles and is lavender; drawing is below the tiles and blue, "Add a cost" in bold blue not underlined (same info-tone token as the real-estate pass). | `GoldDashboardPage.tsx`, info token |

Empty state (G2) via `GoldEmptyState`:

| # | Sev | Difference | Fix |
|---|---|---|---|
| 1 | NIT | Panel is white with a solid border; drawing has an amber top wash and dashed border. | `GoldEmptyState.tsx` |
| 2 | NIT | Option cards grey-filled; drawing white with soft shadow. | same |
| 3 | NIT | "Add gold" buttons have no plus icon or glow. | same |
| 4 | NIT | "Nothing added yet" is a grey chip; drawing is a plain subtitle under the title. | `GoldDashboardPage.tsx` empty branch |

Copy, order and the disabled "Upload a demat statement / Coming soon" card match.

### A-G2 Add gold flow (G3, G4 / V1, G5, G7, G8, W2)

| # | Sev | Difference | Fix |
|---|---|---|---|
| G3-1 | NIT | Type cards are 2x2 at 752; drawing is a 4-up row. | `GoldTypeStep.tsx` grid |
| G3-2 | NIT | Owner and Held-in selects have no chevron; "Held in" shows "Locker / home" before any type is picked (drawing: only after Physical). | `GoldTypeStep.tsx` |
| G3-3 | NIT | Selected-card green outline state not captured (initial state has no pick). | check manually |
| G4-1 | SHOULD | All dates are native `mm/dd/yyyy` inputs with the browser calendar icon (also G5, G7 purchase table, G11 sheet); drawing shows "28 Apr 2020". Locale dependent. | `SgbStep.tsx`, `GoldPurchaseStep.tsx`, `StalePriceSheet.tsx`: formatted display or text field |
| G4-2 | SHOULD | V1 info banner "12 interest payments so far, Rs 1,159.75 each = Rs 13,917. Value today 20 g x Rs 15,500 ..." is missing (G4 draws a shorter schedule line). | `SgbStep.tsx` |
| G4-3 | NIT | Search results omit "Subscribed 20 to 24 Apr 2020 ... (Rs 4,589 online)" line; the Grams and "How did you buy it?" blocks stack instead of sitting side by side. | `SgbStep.tsx` |
| G4-4 | NIT | Interest-rate field shows "2.5" with a "% p.a., half-yearly" suffix (raw value accepted); Maturity does not show "8 years from issue". | `SgbStep.tsx` |
| G5-1 | SHOULD | After picking the scheme the name box still shows the typed text ("Gold"), not "Nippon India ETF Gold BeES"; "Scheme code" auto field absent. | `EtfStep.tsx` |
| G5-2 | SHOULD | Units are asked twice: a "Units" field in the details step and again in the purchase table underneath. | `EtfStep.tsx` / `AddGoldFlow.tsx` (details + purchase merged on one screen) |
| G5-3 | NIT | Gram factor shows "0.0088" without "g (illustrative)". | `EtfStep.tsx` |
| G7-1 | SHOULD | Per-unit prices rounded to whole rupees: "Rs 69 average" for 68.50 (also W3 below). Whole-rupee rounding of amounts is accepted; a per-unit price needs two decimals. | `GoldPurchaseStep.tsx` use 2-digit price format |
| G7-2 | NIT | Total row is a plain bold line; drawing has a grey band. | `GoldPurchaseStep.tsx` |
| G8/W2-1 | BLOCKER | Rough-entry prompt says "Yes, take it out of the rough entry (about 175 g left)": after adding 54.96 g fine the remainder should be about 120 g. The flow passes the prompt total as the remainder. (The red test passes the correct subtraction directly to `RoughEntryPrompt`, so the test does not catch the wiring.) | `AddGoldFlow.tsx` line 209: `remainingFineGrams` should be `roughPrompt.fine_grams - reviewData.holding.fine_grams` (decimal helper) |
| G8/W2-2 | NIT | Prompt box has no warning icon and no second line "You told us about 175 g of gold for Mrs X after your statement import." (G8 review card itself matches). | `RoughEntryPrompt.tsx` |

### A-G3 Physical step, locker list, quick capture, unit split (V2 / G6, V3, V4, W3)

| # | Sev | Difference | Fix |
|---|---|---|---|
| V2-1 | SHOULD | "Estimated cost" auto field with "~ Rs 1,63,100" and the formula line (54.96 g fine x Rs 2,650 / g ... x 1.12 making) is missing; only the fine-gold summary line is shown. | `PhysicalGoldStep.tsx` (needs a field in `preview`; confirm with backend) |
| V2-2 | NIT | "Bought around" is a plain text box; drawing is a select with a year. Preset chip not highlighted for a free-text name. | `PhysicalGoldStep.tsx` |
| V2-3 | NIT | G6's Making charges and Hallmark ID fields are not built (V2 supersedes G6; confirm that was decided). | none if decided |
| V2-4 | NIT | Owner select has no chevron; summary line lacks the check icon. | `PhysicalGoldStep.tsx` |
| V3-1 | NIT | Owner cells are muted grey boxes with no chevron; total row not banded. | `LockerList.tsx` |
| V4-1 | NIT | Only the grams question is built (success banner and the property question are other scope). "Saved as about 175 g of 22K gold ~ Rs 24.8 L . Rough" preview line appears only after a pick (not captured). | `QuickCapture.tsx` |
| W3-1 | SHOULD | Prices print whole rupees: "Rs 58", "Rs 71", "Rs 7 avg" for 58.20, 71.40, 6.65 (a 6.65 unit price reads as 7). | `UnitSplitRow.tsx` 2-digit price format |
| W3-2 | NIT | Banner is lavender with "Not right? Tell us" on its own line below (drawing: blue, link right-aligned in bold); no "Units adjusted" chip; adjusted row lavender vs blue. | `UnitSplitRow.tsx` |

### A-G4 Holding detail (G9, G10, G11, G12)

| # | Sev | Difference | Fix |
|---|---|---|---|
| G9-1 | SHOULD | "The twelve attributes" shows 7: Current price, Investment date, Purchase price, With interest and Maturity are missing; Interest card lacks Per payment, Payments so far, Next interest rows (it shows only Maturity and the correct-a-payment link). | `SgbDetail.tsx` |
| G9-2 | SHOULD | All 12 interest rows are listed; drawing shows 3 and "9 more payments . show all", and a "you edited" source tag for corrected rows. | `SgbDetail.tsx` |
| G9-3 | NIT | Header has no "Held in ..." line and no Add purchase / Record sale / Edit buttons (route level); price history chart absent (accepted). | route / `GoldHoldingHeader.tsx` |
| G10-1 | SHOULD | Header sub-line "Mrs X . Locker / home . 60 g . 22K" and a "Pledged" chip are missing (only "Mrs X"). | `GoldHoldingHeader.tsx` |
| G10-2 | SHOULD | "Resale deduction: None applied . Add a jeweller quote" row is missing; the quote link floats below the price-source row. | `PhysicalDetail.tsx` |
| G10-3 | NIT | Hero tile solid green (see GD row 1); Invested has no "bill incl. making and GST" sub-line; XIRR no "since 18 Oct 2015". | `PhysicalDetail.tsx` |
| G10-4 | NIT | "Why this number" box is lavender, drawing neutral grey. | `PhysicalDetail.tsx` |
| G10-5 | NIT | Pledge is an on/off switch; drawing is Yes / No chips; cards stack at 752 where drawing sits side by side. | `PhysicalDetail.tsx` |
| G11-1 | NIT | Override sheet: close button carries the focus ring on open (autofocus); date field is native (see G4-1). | `Modal` focus target |
| G12-1 | NIT | Banner lavender with link on its own line, no info icon (drawing: blue, "View in Mutual Funds" right-aligned bold); chip "From MF statement" amber (drawing neutral grey). Wrapped values: see dashboard row 7. | `GoldFundLinkCard.tsx` |
| G12-2 | NIT | Fund name drawn "SBI Gold Fund Direct Growth" without the dash. | copy / fixture |

### A-G5 Past holdings and reminders (G13, G14)

| # | Sev | Difference | Fix |
|---|---|---|---|
| G13-1 | NIT | Column headers are sentence case, drawing small uppercase tracked; "Sold on" and "Sale proceeds" print dashes (known payload gap, covered by the test). | `PastHoldingsTab.tsx` |
| G13-2 | NIT | No Current / Past holdings tab strip or "Past holdings" subtitle (route). | route |
| G14-1 | SHOULD | Rows have no second line (drawing: "SGB 2020-21 Series I . Mr X . 20 g . value Rs 3,10,000", "Both SGBs . estimated Rs 3,484 total", "reminder 60 days before"); titles are the raw messages ("Next interest on 28 Oct" vs "Half-yearly interest"). | `GoldRemindersPanel.tsx` (needs holding name and value in payload) |
| G14-2 | NIT | Date chips use three tones (amber, grey, lavender); drawing amber, grey, blue. 12 px chip contrast 4.48 / 4.37. | `GoldRemindersPanel.tsx` |

### A-G6 Price source sheet and benchmark (V5, V6)

| # | Sev | Difference | Fix |
|---|---|---|---|
| V5-1 | NIT | Explanation panel lavender (drawing grey) and "14 gold ETFs" not bold; header bar with a focus-ringed close button (drawing has the title inline, no bar). | `PriceSourceSheet.tsx` |
| V5-2 | NIT | Last RBI check label wraps differently; matches otherwise (no "IBJA", copy approved). | none |
| V6-1 | SHOULD | The verdict sentence "Your SGB interest added more than your jewellery's making charges cost you." under the two tiles is absent (payload has no such field: confirm whether it is dropped on purpose). | `SameMoneyInGoldCard.tsx` |
| V6-2 | NIT | "benchmark" chip lavender vs blue; the benchmark card and the "Your gold vs plain 24K gold" card touch with no gap in this fragment (check the real page spacing); the "illustrative" suffix is dropped from the footer line. | `GoldBenchmarkCard.tsx` |

## 3. Dark mode and contrast (scripted scan, 23 states, both themes)

- Dark: every state captured; dashboard compared with `G1.dark.png`: same structure, no dark-only layout or token defect found.
- SHOULD: white on token green 2.28:1 in light and dark: hero tile (label, value, sub-line) on the dashboard, G10 and G11 detail, and every primary button (Add gold, Continue, Review, Save holding, Save 4 pieces, Add to my net worth, step tick). Same cause as the real-estate pass: one fix in the primary button / hero token.
- SHOULD: dark info banner text 4.37:1 (G12 fund link, G14 date chip).
- NIT: grey 13 px labels on the tile fill at 4.48:1 (all dashboard tiles, G10 labels, G14 chip, estimated / gift chips in V3, XIRR note on G8), W3 "added by Unifolio" 4.22:1, V6 "Rs 62,400" green on lavender 4.34:1.
- "Coming soon" 1.60:1 (light) and 2.52:1 (dark) is the disabled demat card; intended, noted only.

## 4. Counts and top five

BLOCKER 1, SHOULD 25 (23 card rows plus the two token-level contrast items), NIT about 38 (card rows plus the contrast group; approximate because some rows bundle two small items).

Five most important:
1. `AddGoldFlow.tsx` line 209 (W2): the rough-entry prompt shows "about 175 g left" after adding 54.96 g, because it passes the prompt total instead of total minus the added fine grams (about 120 g). Only blocker.
2. Dashboard stale state shows no warning at all (no banner, subtitle or "Price delayed" chip), although the holding detail does; `GoldDashboardPage.tsx` has no stale branch (G11).
3. Dashboard tiles and hero: solid green hero, 2-up grid at 752 and ragged 4 + 4 at 1440, sentence-case labels, missing sub-lines; benchmark card "Gold itself" not placed on the page and the donut note missing (G1).
4. Holdings table wraps values mid-cell at 752 once the chip column exists ("Rs 3.10 / L"), and row chips never render from the family fixture (G1, W1, G12).
5. Detail pages are thin against the drawings: G9 shows 7 of 12 attributes and none of the interest-card rows, G10 lacks the header sub-line, Pledged chip and resale-deduction row; add-flow dates are native `mm/dd/yyyy`; per-unit prices round to whole rupees (G7, W3); primary-green contrast 2.28:1 everywhere.
