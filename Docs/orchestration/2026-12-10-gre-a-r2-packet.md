# Antigravity packet A-R2: Add property: three steps (basics, cost and value, income and loan), the four-field quick layout, an old purchase and the duplicate check (R3, R4, R5, V7, W5)

**DRAFT** (10 Dec 2026). Until the RT4 red tests are merged and the two missing fixtures exist this packet is not ready to send, and `batch/gre` must contain them before the folder is cut. It needs (1) the H-RT4 red tests merged into `batch/gre` (they fix the props and test ids of the six components; the `<Component>.test.tsx` files do not exist on this branch yet), (2) `frontend/src/features/real-estate/fixtures/re_pin_lookup.json` and `re_estimate_preview.json` written (**MISSING: Claude to create**; neither is in `backend/tests/fixtures/gre/payloads/`; the RT4 handoff's Correction says Codex hand-writes small copies, shaped as section 5 describes), (3) H-FE1b merged (`api.ts`, `types.ts`, `hooks.ts` under `features/real-estate/` do not exist on this branch: **MISSING: the real-estate api and hooks files**), (4) the shell and foundation merged, the manifest built (done), and (5) **Claude's and the owner's answers to the open points in section 6** (there are plan-versus-code conflicts: the backend cannot take most of what steps 2 and 3 draw, and the duplicate check runs after save). **Owner approval is needed for the W5 wording** (`Worth about today?`, `Is this the same flat?`, the stamp-duty hint, the index-too-old note): the mockup says so in its note 1 and `realEstateCopy.ts` holds those strings under `TODO(copy)`. The packet cannot go out before that approval.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-gre-r2`. Branch: `ag/gre-r2`. New folder and project. Cut from `batch/gre`.

## 1. Status and parent
Plan card A-R2 (`Docs/superpowers/plans/2026-12-10-gold-real-estate-frontend-packets-plan.md`, "Card A-R2" and the packet standard "Task FM-3"). Standing rules: `Docs/orchestration/ui-common-rules-antigravity.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-10-gre-common-rules.md` (this packet adds to them and the program file wins where they differ). Test id prefix for property screens: `re-<screen>-<element>` (the plan's example is `re-add-step`); the exact ids come from the red tests (section 10). Backend on `batch/gre`: `backend/app/api/real_estate.py` (`POST /real-estate/properties`, `GET /real-estate/estimate`, `GET /real-estate/stamp-duty`, `POST /real-estate/properties/{id}/valuations`) and `backend/app/api/places.py` (`GET /places/pin/{pin}`). Foundation merged on `batch/gre`: `features/real-estate/realEstateCopy.ts`, `features/assets-shared/*` (`SourceBadge`, `StatusChip`), `lib/format.ts` (`formatRupees`, `formatCompactRupees`, `formatArea`, `AreaUnit`), `lib/decimal.ts`. **Out of this card:** the Real estate page and its `Add property` button (card A-R1 owns the page and decides when `AddPropertyFlow` is shown; this card only exports the flow), the property detail page and valuation sheet (A-R3), loan and rent panels after save (A-R4), the Ready Reckoner card (A-R5), the shell route flip, and any backend file.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| R3 | 1 | `Docs/orchestration/gre-mockups/R3/01-pick-a-type-say-who-owns-it-and-where-it-is-the-type-controls-which-size-field-a.html` | `Docs/orchestration/gre-mockups/R3/01-pick-a-type-say-who-owns-it-and-where-it-is-the-type-controls-which-size-field-a.png` | `Docs/orchestration/gre-mockups/R3/01-pick-a-type-say-who-owns-it-and-where-it-is-the-type-controls-which-size-field-a.tree.json` |
| R4 | 1 | `Docs/orchestration/gre-mockups/R4/01-what-the-family-actually-paid-not-just-the-agreement-price-and-today-s-value-wit.html` | `Docs/orchestration/gre-mockups/R4/01-what-the-family-actually-paid-not-just-the-agreement-price-and-today-s-value-wit.png` | `Docs/orchestration/gre-mockups/R4/01-what-the-family-actually-paid-not-just-the-agreement-price-and-today-s-value-wit.tree.json` |
| R5 | 1 | `Docs/orchestration/gre-mockups/R5/01-everything-here-is-optional-and-can-be-finished-later-from-the-property-page.html` | `Docs/orchestration/gre-mockups/R5/01-everything-here-is-optional-and-can-be-finished-later-from-the-property-page.png` | `Docs/orchestration/gre-mockups/R5/01-everything-here-is-optional-and-can-be-finished-later-from-the-property-page.tree.json` |
| V7 | 1 | `Docs/orchestration/gre-mockups/V7/01-type-pin-price-month-the-pin-fills-district-and-state-from-our-india-post-direct.html` | `Docs/orchestration/gre-mockups/V7/01-type-pin-price-month-the-pin-fills-district-and-state-from-our-india-post-direct.png` | `Docs/orchestration/gre-mockups/V7/01-type-pin-price-month-the-pin-fills-district-and-state-from-our-india-post-direct.tree.json` |
| W5 | 1 | `Docs/orchestration/gre-mockups/W5/01-three-review-driven-details-on-step-2-the-wording-is-illustrative-the-behaviour.html` | `Docs/orchestration/gre-mockups/W5/01-three-review-driven-details-on-step-2-the-wording-is-illustrative-the-behaviour.png` | `Docs/orchestration/gre-mockups/W5/01-three-review-driven-details-on-step-2-the-wording-is-illustrative-the-behaviour.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: no route of its own. The flow opens from the Real estate page (`/portfolio/real-estate`, route id `portfolio-real-estate`, currently a placeholder in `frontend/src/shell/routes/portfolio-real-estate.route.tsx`, A-R1 and Claude make it live) from its `Add property` button (`realEstateCopy.add`). **Modal or page: the plan says Modal** ("Reuse: `Modal`, steps pattern"), so `AddPropertyFlow` renders inside the existing `Modal` (`frontend/src/components/Modal.tsx`, `variant="center"`; the shell is not mounted under 768 px, so no sheet variant is needed). **The mockups do not say:** each frame is drawn as a plain card with a title strip (`div.chrome`: `Mockup R3`) and a centred `div.inner` (max-width 820 px for R3, R4, R5, W5; 780 px for V7), with no backdrop, no close button and no title bar. Open point 2 asks Claude to confirm the Modal. The address does not change while the flow is open (no step in the URL). Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY the content of the flow, from five drawn states. All five are narrow frames (the plan's "focus layout", not mobile). **The four frames of one flow:** R3 is step 1, R4 is step 2, R5 is step 3, W5 is step 2 with three extra conditions (an old purchase, a duplicate warning, a state without stamp-duty rules). **V7 is a different, shorter layout** (a title `Add a property`, four type tiles, then the four typed fields with green auto fields) that the plan card also lists; see open point 1.

**Step bar (R3, R4, R5, W5):** three items `1 Basics`, `2 Cost and value`, `3 Income and loan` joined by lines (`realEstateCopy.steps`). The item for the current step is `on` (number), earlier items are `done` (a tick in place of the number). 

**(1) `PropertyBasicsStep`, from R3 (note 1 says eight fields are mandatory across the flow):** a two-column grid of four fields, each with a label, an input and a grey hint: `Property name *` (a suggestion drawn as the value, hint `Suggested from type and locality`), `Property type *` (a two-level select: group first, then type, drawn `Residential › Flat / Apartment`, hint `Group first, then type. “Other” is always there.`), `City and locality *` (drawn `Baner, Pune`, hint `PIN, address and state optional`), `Occupancy` (drawn `Rented`, hint `Self-occupied, Rented, Vacant, Under construction`). Under the grid a panel `Owners and share` with a green badge `Total 100%`, a table of rows (name, share, a `✕` remove control) (`Mr X 50%`, `Mrs X 50%`), and two small buttons `+ Add family member` and `+ Add outside co-owner`. One button at the bottom right: `Continue`. **PIN auto-fill:** the plan says the PIN fills city and locality. R3 draws no PIN control (only the hint `PIN, address and state optional`); V7 draws it. Open point 1 decides the placement.

**(2) `CostValueStep`, from R4 (and W5 for the old-purchase variant):** a grid `Purchase price *` (`₹75,00,000`), `Purchase date *` (`15 Jun 2021`), `Stamp duty + registration` (`₹5,00,000`, hint `Optional. Date defaults to purchase date.`), `Renovation` (`₹3,00,000 · Oct 2021`, hint `Other capital items: brokerage, extensions`), `Total invested cost` (a green auto field, `₹83,00,000`, badge `auto`, hint `Recurring costs go in step 3`), `Carpet area *` (`1,200 sq ft`, hint `Show unit: sq ft · sq m · sq yd · acre · guntha`; R4 note 3: only the size field relevant to the type is shown). Then a panel `Today's value` (`realEstateCopy.todayValue`): `Current estimated value *` (`₹1,35,00,000`), `Valuation date *` (`30 Sep 2026`), `Source *` (a select drawn `Self-estimated ▾`; `realEstateCopy.selfEstimated`), `Value per sq ft` (green auto field `₹11,250 on 1,200 sq ft carpet`, badge `auto`). Below the panel the **index suggestion banner** (the blue info banner, `banner i`): the sentence `Index estimate, NHB RESIDEX Pune · Jun 2026:`, the bold value `₹1.31 Cr`, a small outlined badge `illustrative`, the sentence `Your value moved with the NHB Pune city index; your home may differ. Not a valuation.`, and at the right a button-like `Use suggestion`. R4 note 2: shown only for covered cities and never fills the field silently. Bottom row: `Back` at the left, `Continue` at the right.

**(3) `IncomeLoanStep`, from R5 (the whole step is skippable, note: everything is optional):** two panels side by side. Left, `Rent` with a small badge `shown because Rented`: `Monthly rent *` (`₹45,000`), `Annual rent` (green auto, `₹5,40,000`), `Rented since` (`Jul 2021`), `Security deposit` (a placeholder `Optional`, hint `Information only. It is money to return, not income.`); then a sub-heading `Yearly costs` with `Maintenance` (`₹5,000 monthly`, hint `Monthly or annual toggle`) and `Property tax` (`₹20,000`). Right, `Loan`: `Provider *` (`Home loan bank`), `Original amount *` (`₹51,50,000`), `Start date *` (`Jul 2021`), `Rate · tenure` (`8.5% · 20 years`), `EMI` (green auto, `₹44,693`, badge `auto`, hint `Calculated check`), `Outstanding` (green auto, `₹45,00,648`, badge `auto`, hint `Estimated from EMI schedule`). Bottom row: `Back` at the left; at the right `Skip for now` and `Save property`. R5 note 1: skipped parts show `Not rented · add rent` and `Loan: none` on the property card, never 0% (that is A-R1's card, listed here only so the skip is understood). R5 note 2: Outstanding is an estimate until the user types a real balance with an `as on` date; the real value always wins.

**(4) `DuplicatePropertyBanner`, from W5:** at the top of step 2, above the grid, a warning banner (`banner w`, triangle icon): bold `Is this the same flat?`, then `Mrs X already has a flat in 411045 bought for about ₹75 L.`, and at the right two choices `Yes, it is the same` and `No, add another` separated by a dot. W5 note 1: same PIN, type and price within 10 percent across two members (spec 12.A.5); the wording is NEW and needs owner approval.

**(5) `WorthAboutTodayField`, from W5:** inside the `Today's value` panel the field is labelled `Worth about today?` (not `Current estimated value *`), with the value `₹1,10,00,000` and the hint `Optional. The city index does not reach back to 2009, so growth stays hidden until you tell us.` Next to it `Valuation date *` (`30 Sep 2026`). Under the panel the blue info banner `No index estimate for a purchase this old. Appreciation is hidden for purchase-price-only values older than 5 years.` (no `Use suggestion`). W5 note 2: the field appears when no index covers the date or the purchase is over 5 years old (RR-37). The same state shows the stamp-duty field **empty** (placeholder style `in ph`) with the hint `Not available for Karnataka yet. Add the amount if you know it.` (W5 note 3: pre-fill exists only for Maharashtra and Delhi; elsewhere the field stays empty with this hint; when pre-filled it is labelled an estimate and editable).

**(6) the V7 layout (open point 1):** title `Add a property`; four type tiles (`Flat` Residential, `House` Residential, `Plot or land` Residential or agricultural, `Office or shop` Commercial), the first selected; a grid: `PIN code *` (`411045`), `Locality` (three chips `Baner`, `Balewadi`, `Pashan`, the first selected; hint `Pune · Maharashtra (from the PIN)`), `Purchase price *` (`₹75,00,000`), `Bought in *` (a select `June 2021 ▾`, hint `Day optional`), then four green auto fields: `Stamp duty and registration` (`₹5,55,000 · estimated`, badge `auto`, hint `Pune, man or joint: 5% duty + 1% metro cess + 1% local body tax, plus registration 1% capped at ₹30,000 (June 2026 guide; confirm with IGR)`), `Name` (`Flat · Baner`), `Owner` (`Mr X · 100%`, hint `Joint? Add owners in the next step`), `Value today` (`₹1,38,00,000 · index estimate`, hint `Your price moved with the NHB RESIDEX index for Pune · latest quarter · illustrative`). Under the grid a blue info banner (`Know the value yourself, or the rate per sq ft in your area? You can set it now or later. Rent, loan and size are optional: finish later from the property page.`, with `finish later` in bold) and a bottom row `Cancel` at the left, `Save property` at the right. V7 note 3: under 60 seconds is the target (PRD-08).

**Hidden regions:** nothing in these five states is hidden by a flag. A region whose data is unavailable shows its state, never an empty box (section 6).

### R3 state 1

```text
Strings:
1
Basics
2
Cost and value
3
Income and loan
Property name *
Pune Residential Flat – Baner
Suggested from type and locality
Property type *
Residential › Flat / Apartment
▾
Group first, then type. “Other” is always there.
City and locality *
Baner, Pune
▾
PIN, address and state optional
Occupancy
Rented
▾
Self-occupied, Rented, Vacant, Under construction
Owners and share
Total 100%
Mr X
50%
✕
Mrs X
50%
✕
+ Add family member
+ Add outside co-owner
Continue

Elements:
div.mock.narrow |
div.chrome |
span |
div.inner | padding:22px; max-width:820px; margin:0 auto
div.steps |
div.st.on |
i |
div.st |
i |
div.st |
i |
div.fgrid |
div.field |
label |
div.in |
span |
div.h |
div.field |
label |
div.in |
span |
span |
div.h |
div.field |
label |
div.in |
span |
span |
div.h |
div.field |
label |
div.in |
span |
span |
div.h |
div.panel | margin-top:14px
h6 |
span.badge.ok |
table.mt |
tbody |
tr |
td |
td | text-align:right
td.m |
tr |
td |
td | text-align:right
td.m |
div | margin-top:8px; display:flex; gap:8px
span.mb.sm |
span.mb.sm |
div | display:flex; justify-content:flex-end; margin-top:14px
span.mb.g |

Notes:
1. Eight mandatory fields: name, type, owners and shares, city and locality, purchase price, purchase date, current value, valuation source.
2. Locality search is a decision (Q10): v1 can be city list + free-text locality + PIN.
```

### R4 state 1

```text
Strings:
✓
Basics
2
Cost and value
3
Income and loan
Purchase price *
₹75,00,000
Purchase date *
15 Jun 2021
Stamp duty + registration
₹5,00,000
Optional. Date defaults to purchase date.
Renovation
₹3,00,000 · Oct 2021
Other capital items: brokerage, extensions
Total invested cost
₹83,00,000
auto
Recurring costs go in step 3
Carpet area *
1,200 sq ft
Show unit: sq ft · sq m · sq yd · acre · guntha
Today's value
Current estimated value *
₹1,35,00,000
Valuation date *
30 Sep 2026
Source *
Self-estimated
▾
Value per sq ft
₹11,250 on 1,200 sq ft carpet
auto
Index estimate, NHB RESIDEX Pune · Jun 2026:
₹1.31 Cr
illustrative
. Your value moved with the NHB Pune city index; your home may differ. Not a valuation.
Use suggestion
Back
Continue

Elements:
div.mock.narrow |
div.chrome |
span |
div.inner | padding:22px; max-width:820px; margin:0 auto
div.steps |
div.st.done |
i |
div.st.on |
i |
div.st |
i |
div.fgrid |
div.field |
label |
div.in |
span |
div.field |
label |
div.in |
span |
div.field |
label |
div.in |
span |
div.h |
div.field |
label |
div.in |
span |
div.h |
div.field |
label |
div.in.auto |
span |
span.badge.ok |
div.h |
div.field |
label |
div.in |
span |
div.h |
div.panel | margin-top:14px
h6 |
div.fgrid |
div.field |
label |
div.in |
span |
div.field |
label |
div.in |
span |
div.field |
label |
div.in |
span |
span |
div.field |
label |
div.in.auto |
span |
span.badge.ok |
div.banner.i | margin-top:10px
span |
b |
span.badge.o |
span.x |
div | display:flex; justify-content:space-between; margin-top:14px
span.mb |
span.mb.g |

Notes:
1. Value, date and source are one atomic save, so a value can never exist without its source.
2. The suggestion is only shown for covered cities and never fills the field silently (Q8).
3. Only the size field relevant to the type is shown.
```

### R5 state 1

```text
Strings:
✓
Basics
✓
Cost and value
3
Income and loan
Rent
shown because Rented
Monthly rent *
₹45,000
Annual rent
₹5,40,000
auto
Rented since
Jul 2021
Security deposit
Optional
Information only. It is money to return, not income.
Yearly costs
Maintenance
₹5,000 monthly
Monthly or annual toggle
Property tax
₹20,000
Loan
Provider *
Home loan bank
Original amount *
₹51,50,000
Start date *
Jul 2021
Rate · tenure
8.5% · 20 years
EMI
₹44,693
auto
Calculated check
Outstanding
₹45,00,648
auto
Estimated from EMI schedule
Back
Skip for now
Save property

Elements:
div.mock.narrow |
div.chrome |
span |
div.inner | padding:22px; max-width:820px; margin:0 auto
div.steps |
div.st.done |
i |
div.st.done |
i |
div.st.on |
i |
div.two |
div.panel |
h6 |
span.badge |
div.fgrid |
div.field |
label |
div.in |
span |
div.field |
label |
div.in.auto |
span |
span.badge.ok |
div.field |
label |
div.in |
span |
div.field |
label |
div.in.ph |
span |
div.h |
h6 | margin-top:12px
div.fgrid |
div.field |
label |
div.in |
span |
div.h |
div.field |
label |
div.in |
span |
div.panel |
h6 |
div.fgrid |
div.field |
label |
div.in |
span |
div.field |
label |
div.in |
span |
div.field |
label |
div.in |
span |
div.field |
label |
div.in |
span |
div.field |
label |
div.in.auto |
span |
span.badge.ok |
div.h |
div.field |
label |
div.in.auto |
span |
span.badge.ok |
div.h |
div | display:flex; justify-content:space-between; margin-top:14px
span.mb |
span | display:flex; gap:8px
span.mb |
span.mb.g |

Notes:
1. Skipped parts show "Not rented · add rent" and "Loan: none" on the card, never 0%.
2. Outstanding is an estimate until the user types a real balance with an "as on" date; the real value always wins.
```

### V7 state 1

```text
Strings:
Add a property
Flat
Residential
House
Residential
Plot or land
Residential or agricultural
Office or shop
Commercial
PIN code *
411045
Locality
Baner
Balewadi
Pashan
Pune · Maharashtra (from the PIN)
Purchase price *
₹75,00,000
Bought in *
June 2021
▾
Day optional
Stamp duty and registration
₹5,55,000 · estimated
auto
Pune, man or joint: 5% duty + 1% metro cess + 1% local body tax, plus registration 1% capped at ₹30,000 (June 2026 guide; confirm with IGR)
Name
Flat · Baner
auto
Owner
Mr X · 100%
auto
Joint? Add owners in the next step
Value today
₹1,38,00,000 · index estimate
auto
Your price moved with the NHB RESIDEX index for Pune · latest quarter · illustrative
Know the value yourself, or the rate per sq ft in your area? You can set it now or later. Rent, loan and size are optional:
finish later
from the property page.
Cancel
Save property

Elements:
div.mock.narrow |
div.chrome |
span |
div.inner | padding:22px; max-width:780px; margin:0 auto
h5 | font:700 20px var(--font-head); color:var(--text); margin:0 0 10px
div.tilepick |
div.on |
b |
span |
div |
b |
span |
div |
b |
span |
div |
b |
span |
div.fgrid | margin-top:16px
div.field |
label |
div.in |
span |
div.field |
label |
div.chips |
span.on |
span |
span |
div.h |
div.field |
label |
div.in |
span |
div.field |
label |
div.in |
span |
span |
div.h |
div.field |
label |
div.in.auto |
span |
span.badge.ok |
div.h |
div.field |
label |
div.in.auto |
span |
span.badge.ok |
div.field |
label |
div.in.auto |
span |
span.badge.ok |
div.h |
div.field |
label |
div.in.auto |
span |
span.badge.ok |
div.h |
div.banner.i | margin-top:14px
span |
b |
div | display:flex; justify-content:space-between; margin-top:16px
span.mb |
span.mb.g |

Notes:
1. Typed: type tile, PIN, price, month. Everything green is ours: pin_directory, stamp_duty_rules, price_index_series.
2. The index estimate is shown, not stored, until the user saves; on save the purchase price is the first valuation row and the estimate stays computed.
3. Under 60 seconds is the target (PRD-08 success measure).
```

### W5 state 1

```text
Strings:
✓
Basics
2
Cost and value
3
Income and loan
Is this the same flat?
Mrs X already has a flat in 411045 bought for about ₹75 L.
Yes, it is the same · No, add another
Purchase price *
₹32,00,000
Purchase date *
Mar 2009
Stamp duty + registration
Not available for Karnataka yet. Add the amount if you know it.
Carpet area *
950 sq ft
Today’s value
Worth about today?
₹1,10,00,000
Optional. The city index does not reach back to 2009, so growth stays hidden until you tell us.
Valuation date *
30 Sep 2026
No index estimate for a purchase this old. Appreciation is hidden for purchase-price-only values older than 5 years.
Back
Continue

Elements:
div.mock.narrow |
div.chrome |
span |
div.inner | padding:22px; max-width:820px; margin:0 auto
div.steps |
div.st.done |
i |
div.st.on |
i |
div.st |
i |
div.banner.w |
span |
b |
span.x |
div.fgrid |
div.field |
label |
div.in |
span |
div.field |
label |
div.in |
span |
div.field |
label |
div.h |
div.field |
label |
div.in |
span |
div.panel | margin-top:14px
h6 |
div.fgrid |
div.field |
label |
div.in |
span |
div.h |
div.field |
label |
div.in |
span |
div.banner.i | margin-top:10px
span |
div | display:flex; justify-content:space-between; margin-top:16px
span.mb |
span.mb.g |

Notes:
1. Duplicate check: same PIN, type and price within 10% across two members (spec 12.A.5). New wording, needs owner approval before any packet.
2. “Worth about today?” appears when no index covers the date or the purchase is over 5 years old (RR-37).
3. Stamp-duty pre-fill exists only for Maharashtra and Delhi; elsewhere the field stays empty with this hint (spec 12.C.7). When it is pre-filled it is labelled an estimate and editable.
```

## 4. Every string, verbatim

Strings come from the keys in `frontend/src/features/real-estate/realEstateCopy.ts` and `frontend/src/features/assets-shared/assetsSharedCopy.ts` (both read-only for you). Names, numbers, cities and dates drawn in the mockups are illustrative: they come from props, the user's typing or the API, never from copy. A string the mockup draws that has no key is listed below, reported under "strings flagged NEW" and **left out of the code** (render the key from the list below once Claude adds it; until then do not hard-code it).

**Already keyed and reused (exact text):** `realEstateCopy.add` (`Add property`), `realEstateCopy.steps` (`Basics`, `Cost and value`, `Income and loan`), `realEstateCopy.todayValue` (`Today's value`), `realEstateCopy.selfEstimated` (`Self-estimated`), `assetsSharedCopy.steps.back` (`Back`), `.continue` (`Continue`), `.save` (`Save`), `assetsSharedCopy.source.*` (source names for the `Source *` select, for example `Self-estimated`, `Broker estimate`, `Valuation report`, `Rate per sq ft`), `assetsSharedCopy.status.estimated` (`Estimated`) and `.lower_confidence` (`Lower confidence`), `assetsSharedCopy.estimateDisclaimer`. **Keyed but under `TODO(copy)` (owner approval pending, the W5 wording):** `realEstateCopy.todoCopy.worthToday` (`Worth about today?`), `.duplicate` (`Is this the same flat?`), `.indexExplanation` (`Your value moved with the NHB {city} city index; your home may differ. This is not a valuation.`).

**Keyed text differs from the drawing:** `todoCopy.indexExplanation` ends `This is not a valuation.` and the drawing (R4) ends `Not a valuation.`; keep the key's text and report the difference (the key is the owner-reviewed source).

**NEW copy keys Claude must add (text exactly as drawn; parameters in braces; each from the mockup named in brackets):**
- Step 1 [R3]: `Property name *`; `Suggested from type and locality`; `Property type *`; `Group first, then type. “Other” is always there.`; `City and locality *`; `PIN, address and state optional`; `Occupancy`; `Self-occupied, Rented, Vacant, Under construction`; `Owners and share`; `Total {n}%`; `+ Add family member`; `+ Add outside co-owner`. The type labels `Residential › Flat / Apartment` and the group names are drawn only for one option: MISSING: the full list of groups and types (the API has ten type values, section 5).
- Step 2 [R4]: `Purchase price *`; `Purchase date *`; `Stamp duty + registration`; `Optional. Date defaults to purchase date.`; `Renovation`; `Other capital items: brokerage, extensions`; `Total invested cost`; `auto` (the badge); `Recurring costs go in step 3`; `Carpet area *`; `Show unit: sq ft · sq m · sq yd · acre · guntha`; `Current estimated value *`; `Valuation date *`; `Source *`; `Value per sq ft`; `{rate} on {area} carpet`; `Index estimate, NHB RESIDEX {city} · {quarter}:`; `illustrative`; `Use suggestion`.
- Step 3 [R5]: `Rent`; `shown because Rented`; `Monthly rent *`; `Annual rent`; `Rented since`; `Security deposit`; `Optional`; `Information only. It is money to return, not income.`; `Yearly costs`; `Maintenance`; `Monthly or annual toggle`; `Property tax`; `Loan`; `Provider *`; `Original amount *`; `Start date *`; `Rate · tenure`; `EMI`; `Calculated check`; `Outstanding`; `Estimated from EMI schedule`; `Skip for now`; `Save property`.
- Quick layout [V7]: `Add a property`; tile titles `Flat`, `House`, `Plot or land`, `Office or shop` and their lines `Residential`, `Residential or agricultural`, `Commercial`; `PIN code *`; `Locality`; `{district} · {state} (from the PIN)`; `Purchase price *`; `Bought in *`; `Day optional`; `Stamp duty and registration`; `{amount} · estimated`; the stamp-duty explanation sentence (a template: `{city}, man or joint: 5% duty + 1% metro cess + 1% local body tax, plus registration 1% capped at ₹30,000 (June 2026 guide; confirm with IGR)` is drawn for one rule only: MISSING: its parameters, the API's `StampDutyEstimate` carries `duty_pct`, `cess_pct`, `registration_pct`, `registration_cap`, `note`); `Name`; `Owner`; `{name} · {share}%`; `Joint? Add owners in the next step`; `Value today`; `{value} · index estimate`; `Your price moved with the NHB RESIDEX index for {city} · latest quarter · illustrative`; the info-banner sentence with its bold `finish later`; `Cancel`.
- Old purchase [W5]: `{owner} already has a {type} in {pin} bought for about {amount}.`; `Yes, it is the same`; `No, add another`; `Not available for {state} yet. Add the amount if you know it.`; `Optional. The city index does not reach back to {year}, so growth stays hidden until you tell us.`; `No index estimate for a purchase this old. Appreciation is hidden for purchase-price-only values older than 5 years.`.
Everything in the NEW list is wording the owner has not approved except where a key exists; Claude gets it approved before merge. MISSING: any error or loading wording (the mockups draw none).

## 5. DOM, test ids, buttons, roles

**Files** (all under `frontend/src/features/real-estate/`; the six names are fixed by the plan card and by the RT4 handoff's Correction): `AddPropertyFlow.tsx` (the flow: `Modal`, step bar, step state, the final save), `PropertyBasicsStep.tsx` (step 1), `CostValueStep.tsx` (step 2), `IncomeLoanStep.tsx` (step 3), `DuplicatePropertyBanner.tsx`, `WorthAboutTodayField.tsx`. **Props: MISSING: the props of each component are fixed by the RT4 red tests, which are not merged.** Adopt exactly the props the tests pass; do not invent others. Beside each component the repo's precedent (`features/assets-shared/SourceBadge.props.ts`) is a `<Component>.props.ts` type file: create one only if the tests import it.

**Reuse (import, never edit):**
- `Modal` from `frontend/src/components/Modal.tsx` (`isOpen`, `onClose`, `title`, `variant`, `titleRef`; Escape closes, Tab is trapped, focus returns to the opener; `titleRef` is there so a multi-step dialog can move focus to the title when the step changes).
- The steps pattern: the existing multi-step dialog `frontend/src/features/mutual-funds/vault/ForwardingSetupDrawer.tsx` (numbered step circles, a done tick, `data-state` on each step, a `step` state `1 | 2 | 3 | 4`) and its stepper classes in `vault.module.css` (same folder). Copy the idea, not the files: you draw the bar from the R3 `steps` markup with live tokens.
- `SourceBadge` and `StatusChip` from `frontend/src/features/assets-shared/` (`SourceBadge({ source: ValuationSource })`; `StatusChip({ kind })` with kinds `rough, gift, estimated, indicative, lower_confidence, since_received`); `useFeatureFlag` there if a flag read is needed.
- `SectionState` (`frontend/src/features/individual-fund/components/SectionState.tsx`) for a loading or error region, `InfoPopover` (`frontend/src/components/info/InfoPopover.tsx`) if a hint needs an info mark, `useDebouncedValue` (`frontend/src/features/explore/useDebouncedValue.ts`) for the PIN and estimate lookups.
- `formatRupees`, `formatCompactRupees`, `formatArea` and `AreaUnit` from `frontend/src/lib/format.ts`; `sumDecimalStrings`, `compareDecimalStrings`, `diffDecimalStrings` from `frontend/src/lib/decimal.ts`; `cachedFetch`, `parseErrorDetail`, `invalidateApiCache` from `frontend/src/lib/apiClient.ts`. **Money is a decimal string end to end: never `toFixed`, `Number`, `parseFloat` or float arithmetic.** An amount is shown with `formatRupees` (`₹75,00,000`) or, for the index banner, `formatCompactRupees` (`₹1.31 Cr`); an area with `formatArea(value, unit)` (`1,200 sq ft`).
**Build** (`api.ts`, `types.ts`, `hooks.ts` are H-FE1b files and are not on this branch: MISSING: use them if merged, otherwise stop and report; do not write your own client): a PIN lookup call, an estimate call, a stamp-duty call, a create-property call, a post-valuation call.

**API contract (the contract is the backend file; a missing field: stop and report):**
1. `GET /places/pin/{pin}` (`backend/app/api/places.py`, `pin` matches `^[1-9][0-9]{5}$`) returns `PinInfo | null`: `{ offices: [{ office_name, office_type }], district, state_code, index_geo_code (nullable), sources: [{ name, url, attribution }] }`, `null` for an unknown PIN. It fills the city (`district`), the locality choices (`offices[].office_name`, the V7 chips `Baner`, `Balewadi`, `Pashan`) and the state (`state_code`, for example `MH`). **A state code to state name map is MISSING** (the drawing shows `Maharashtra` and `Karnataka`): report it, do not invent a table.
2. `GET /real-estate/estimate?pin=&type=&anchor_value=&anchor_date=` (`backend/app/api/real_estate.py::estimate_preview`) returns `{ estimate: EstimateView | null }`; `EstimateView = { value (string), source_label, as_of (date), revised, lower_confidence, residential_index_guide, disclaimer }`. `anchor_value` and `anchor_date` are the typed price and purchase date (or the typed value and its date); `anchor_date` in the future answers 422. `estimate: null` means no index covers the place or the date: show the W5 `No index estimate ...` banner and the `Worth about today?` field, never an empty banner. `source_label` is the quarter label from the index service: **MISSING: whether it already reads `NHB RESIDEX Pune · Jun 2026`** (R4 draws `Index estimate, NHB RESIDEX Pune · Jun 2026:`); build the sentence from the NEW template and `source_label`, and report what the fixture holds.
3. `GET /real-estate/stamp-duty?state_code=&property_kind=&area_kind=&buyer_kind=&price=&rr_value=&on=` returns `StampDutyEstimate | null` (`base_value, duty_pct, cess_pct, stamp_duty, registration_pct, registration_cap, registration, total, effective_from, source_notification_url, note`, decimals as strings); `null` for an unseeded state: the field stays empty with the W5 hint. `state_code` is two capitals, `property_kind` is `residential`, `commercial` or `land`, `area_kind` is `urban`, `rural` or `metro_cess`, `buyer_kind` is `male`, `female` or `joint`. **MISSING: how the packet picks `area_kind` and `buyer_kind`** (no mockup control; V7 reads `man or joint`): see open point 5.
4. `POST /real-estate/properties` (201) body `PropertyIn` (`extra=forbid`: any other key is a 422): `type` (one of `flat, house, plot, office, shop, commercial_other, agricultural, non_agricultural, land_other, residential_other`), `pin` (6 digits), `purchase_price` (decimal string, greater than 0), `purchase_month` (a date; `YYYY-MM` is accepted and read as the first of the month), optional `member_id`, `name` (1 to 200 chars), `locality` (up to 200), `owners` (list of `{ member_id | external_label, share_pct (at most 100) }`; shares must add to exactly 100 and at least one owner must be a family member, else 422), `worth_about_today` (decimal string; saved as a valuation dated today with source `self`), `value_mode` (`fixed` or `follow_index`), `occupancy` (`self_occupied`, `rented`, `vacant`; default `self_occupied`), `possession_status` (`ready`, `under_construction`; default `ready`). A purchase month in the future is a 422; an unknown member is a 404. Response `PropertyResponse = { property: PropertyView, valuations: [{ value, as_of, source, note }], estimate_preview: EstimateView | null, possible_duplicate_of: [uuid], ready_reckoner: null | { rr_source, value, difference_percent, label } }`; `PropertyView` carries `id, name, group, type, pin, locality, occupancy, possession_status, value_mode, share_pct, current_value, invested, loans, net_value, annual_rent, appreciation_pct, source_label, as_of, revised, lower_confidence, needs_worth_about_today, performance_eligible` (decimals as strings).
5. `POST /real-estate/properties/{id}/valuations` (201) body `{ value, as_of, source, note? }`, `source` one of `purchase, self, broker, valuation_report, ready_reckoner, index_estimate_accepted, rate_per_sqft, manual_override`.
**Golden payloads** (`backend/tests/fixtures/gre/payloads/`): `re_dashboard_family.json` exists (the dashboard answer: `as_of`, `scope`, `tiles`, `properties[]`; the existing properties the duplicate check refers to). `re_pin_lookup.json`: **MISSING: Claude to create** (shape: the `PinInfo` model of item 1, or `null`). `re_estimate_preview.json`: **MISSING: Claude to create** (shape: the `EstimateResponse` of item 2: `{ "estimate": { value, source_label, as_of, revised, lower_confidence, residential_index_guide, disclaimer } }` and a `{ "estimate": null }` case). The RT4 handoff has Codex hand-write copies of the two under `frontend/src/features/real-estate/fixtures/`; use those copies only through the tests. No stamp-duty fixture is named by the plan: **MISSING: a `StampDutyEstimate` fixture and its null case**.

**Test ids: MISSING: the ids come from the RT4 red tests** (convention `re-add-<element>`, for example the plan's `re-add-step`). Put the id on the element the mockup shows; where a test does not name an id, do not add one.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| step 1 | flow opened | step bar with `1 Basics` on; the R3 grid and the owners panel; one `Continue` | R3 |
| PIN known | `re_pin_lookup.json` with offices | city (district) and locality choices filled from the PIN; state shown | V7 |
| PIN unknown | the lookup answers `null` | **MISSING: copy and treatment (no mockup)**; city and locality stay typed by hand (R3 note 2: v1 can be a city list, free-text locality and PIN) | none |
| PIN lookup pending | request pending | **MISSING: treatment**; use `SectionState`'s loading look for the locality area only | none |
| step 2, index covers the place | `re_estimate_preview.json` with an `estimate` | R4 grid, `Current estimated value *`, and the blue banner with `Use suggestion` | R4 |
| suggestion used | press `Use suggestion` | the value field gets the estimate (a visible change, never silent); source reads as the accepted index estimate; the banner stays or goes: **MISSING: not drawn** | R4 note 2 |
| step 2, no index estimate | `{ "estimate": null }` | no banner with `Use suggestion`; the W5 info banner `No index estimate for a purchase this old...` when the purchase is old; the field is `WorthAboutTodayField` | W5 |
| old purchase | purchase date more than 5 years back, or no estimate | field labelled `Worth about today?`, optional, hint about the city index | W5 |
| stamp duty seeded | stamp-duty call returns a body (Maharashtra, Delhi) | field pre-filled, labelled as an estimate (`... · estimated`), editable | V7, W5 note 3 |
| stamp duty unseeded | stamp-duty call returns `null` | field empty with the hint `Not available for {state} yet. Add the amount if you know it.` | W5 |
| duplicate | `possible_duplicate_of` not empty | `DuplicatePropertyBanner` above the step 2 grid with `Yes, it is the same` and `No, add another` (open point 3: the API answers this only after the property is saved) | W5 |
| step 3, rented | occupancy rented | `Rent` panel with the badge `shown because Rented`; `Loan` panel | R5 |
| step 3, not rented | occupancy not rented | **MISSING: the mockup only draws the rented case**; R5's badge text says the rent block depends on Rented | R5 |
| step 3 skipped | press `Skip for now` | the property is saved with no rent and no loan | R5 |
| saving | create call pending | **MISSING: treatment** | none |
| save failed | 422 (future date, shares not 100, no family owner) or 404 | **MISSING: error wording (no mockup)**; the message is announced and the flow stays on the step | none |
| flag off, consent missing | `real_estate` flag off, or 403 from `get_asset_user` without the asset consent | not this card: the route and the consent screen (A-X1) handle both; the flow is never opened | none |
| empty, stale, unavailable | not applicable to a form | none | none |

**Open points for Claude and the owner (the packet goes out only after an answer on each; the default in brackets is what the packet assumes):**

1. **V7 against R3, R4, R5 (plan-versus-mockup).** The plan card lists R3, R4, R5 (a three-step flow) and V7 (a one-screen form of four typed fields: type tile, PIN, price, month) as one card. They are two different layouts. R3 draws no PIN control, yet `POST /real-estate/properties` requires `pin` and the plan says the PIN auto-fills city and locality. [Build the three-step flow of R3, R4, R5 inside `AddPropertyFlow`; add the V7 `PIN code *` field and the locality chips to `PropertyBasicsStep` as the first row of its grid, because the API cannot save without a PIN; use V7's four type tiles as a second option only if Claude says so. V7's `Save property` / `Cancel` row is not built unless Claude confirms V7 is the entry screen.]
2. **Modal or page.** [Modal, as the plan says.]
3. **Duplicate check runs after save.** `POST /real-estate/properties` creates the property first and only then returns `possible_duplicate_of` (a list of uuids, no owner name, no price). W5 draws the banner on step 2, before anything is saved, with `Mrs X`, `411045` and `₹75 L`. There is no pre-save check route, no delete route, and the banner's `Yes, it is the same` has no defined effect. The W5 example is also not within the rule it illustrates (₹32,00,000 against about ₹75 L is not within 10 percent), and the check needs at least two family members. [The component is built and tested with the data the tests pass; no network call is wired to it by this card. Claude decides the data source and the effect of `Yes` before sending.]
4. **The backend cannot save most of steps 2 and 3.** `PropertyIn` has no field for stamp duty, renovation, total invested cost, area or unit, valuation date, valuation source, rent, deposit, maintenance, property tax or loan; `extra=forbid` rejects them. `worth_about_today` is saved with today's date and source `self`; R4's `Valuation date *` and `Source *` cannot be sent with it, and R4 note 1 asks for value, date and source as one atomic save. The backend plan lists `POST /real-estate/properties/{id}/loan` and `/rent` (and `POST /loans/solve`) but none of them is in `real_estate.py` on `batch/gre`. [Build the form and its local state completely; the final save sends `PropertyIn` for the fields it has; every field with no endpoint is held in the flow's state and sent nowhere. Claude decides before sending whether to add backend routes or a second `/valuations` call.]
5. **Stamp-duty inputs.** `area_kind` and `buyer_kind` have no control in R3 to R5, W5 or V7 (V7's hint reads `man or joint`). [Not guessed: the stamp-duty call is made only when Claude confirms the two values.]
6. **Client arithmetic.** The plan says money is never summed on the client, yet R4 draws `Total invested cost` (the sum of price, stamp duty and renovation), `Value per sq ft` (a division), R5 draws `Annual rent` (monthly times twelve), `EMI` and `Outstanding` as green auto fields. [Use `sumDecimalStrings` (`lib/decimal.ts`, exact string arithmetic) for the sum; show the other auto fields as empty with the badge until Claude names their source (the planned `POST /loans/solve`). Nothing uses a float.]
7. **`Source *` is a select in R4, not source chips.** The plan card speaks of source chips; the chips are drawn in R7 (card A-R3). R4 and W5 draw a select (`Self-estimated ▾`). [A select, as drawn.]
8. **`Occupancy` against the API.** R3 lists four choices (`Self-occupied, Rented, Vacant, Under construction`); the API has `occupancy` (three values) and a separate `possession_status` (`ready` or `under_construction`). [`Under construction` sends `possession_status: under_construction` and leaves `occupancy` at its default; MISSING: Claude to confirm.]
9. **Type values.** V7's tiles and R3's two-level select name `Flat`, `House`, `Plot or land`, `Office or shop` and `Flat / Apartment`; the API has ten `type` values. [`Flat` is `flat`, `House` is `house`; `Plot or land` and `Office or shop` each have two or more API values, MISSING: the mapping and the full two-level list.]

## 7. Tokens

Map every value through `Docs/orchestration/gre-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (the tables below). Every frame is a centred column (`div.inner`: max-width 820 px, padding 22 px; V7 780 px) in a narrow frame, which is the plan's focus layout; inside the Modal the content width is the Modal's, so the grid is the drawn two-column `fgrid` (MISSING: any one-column behaviour for a narrow Modal; not drawn). The step bar is a row of three items joined by lines. Field = label above, input box below (an auto field has the green tint and the `auto` badge at the right), hint under the box in a smaller muted size. The owners panel and the `Today's value` panel are bordered cards with a small heading. R5 puts `Rent` and `Loan` in two equal columns (`two`). The bottom row is `justify-content: space-between` (`Back` left, `Continue` right); on step 1 only `Continue`, at the right. Banners (`banner i` blue info, `banner w` warning) are a single row: icon, text, optional action at the right. Read the exact sizes in the tables; map every inline pixel value to a live token through `gre-mockups/token-map.md` (the drawing's spacing and radius values that are not tokens are named differences, reported, not copied). Never use a literal colour.

### R3 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 756 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 171 | 1408 | 572 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 310 | 213 | 820 | 528 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 332 | 484 | 776 | 190 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| fgrid | 332 | 281 | 776 | 189 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 758 | 1408 | 70 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mt | 353 | 533 | 734 | 90 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 332 | 281 | 378 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 281 | 378 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 332 | 384 | 378 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 384 | 378 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| steps | 332 | 235 | 776 | 24 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| in    | 332 | 301 | 378 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 730 | 301 | 378 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 332 | 404 | 378 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 730 | 404 | 378 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| h | 332 | 349 | 378 | 17 | 11.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| h | 730 | 349 | 378 | 17 | 11.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| h | 332 | 452 | 378 | 17 | 11.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| h | 730 | 452 | 378 | 17 | 11.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m | 986 | 533 | 101 | 45 | 13.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m | 986 | 577 | 101 | 45 | 13.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mb sm | 501 | 630 | 154 | 24 | 11.5px 700 | rgb(17, 17, 17) | rgb(255, 255, 255) | 11px |
| mb sm | 353 | 630 | 140 | 24 | 11.5px 700 | rgb(17, 17, 17) | rgb(255, 255, 255) | 11px |
| st  | 665 | 235 | 127 | 24 | 12.5px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |

### R4 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 946 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 171 | 1408 | 761 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 310 | 213 | 820 | 718 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 332 | 564 | 776 | 299 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| fgrid | 332 | 281 | 776 | 269 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| fgrid | 353 | 612 | 734 | 142 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 948 | 1408 | 70 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| banner i | 353 | 764 | 734 | 64 | 13px 400 | rgb(37, 99, 235) | rgb(232, 240, 254) | 14px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 332 | 361 | 378 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 361 | 378 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 332 | 464 | 378 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 464 | 378 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| field | 332 | 281 | 378 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 281 | 378 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 353 | 612 | 357 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 612 | 357 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 353 | 692 | 357 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 692 | 357 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| steps | 332 | 235 | 776 | 24 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| in    | 332 | 301 | 378 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 730 | 301 | 378 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 332 | 381 | 378 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 730 | 381 | 378 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in auto   | 332 | 484 | 378 | 42 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| in    | 730 | 484 | 378 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |

### R5 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 719 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 147 | 1408 | 558 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 310 | 189 | 820 | 516 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| two | 332 | 257 | 776 | 378 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 332 | 257 | 462 | 378 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| panel | 810 | 257 | 298 | 378 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mock-annot | 16 | 722 | 1408 | 70 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| fgrid | 353 | 306 | 420 | 183 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| fgrid | 831 | 305 | 256 | 284 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 148 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| fgrid | 353 | 530 | 420 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 573 | 386 | 200 | 103 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 353 | 386 | 200 | 103 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| steps | 332 | 211 | 776 | 24 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| field | 573 | 530 | 200 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 353 | 530 | 200 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 23 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| field | 573 | 306 | 200 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 353 | 306 | 200 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 831 | 486 | 118 | 103 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 969 | 486 | 118 | 103 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 831 | 305 | 118 | 82 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 969 | 305 | 118 | 82 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| in auto   | 573 | 326 | 200 | 42 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| in  ph  | 573 | 406 | 200 | 42 | 13.5px 400 | rgb(155, 155, 155) | rgb(255, 255, 255) | 12px |
| in    | 573 | 550 | 200 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 353 | 326 | 200 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |

### V7 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 983 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 171 | 1408 | 777 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 330 | 213 | 780 | 734 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| fgrid | 352 | 365 | 736 | 434 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 964 | 1408 | 92 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| tilepick | 352 | 272 | 736 | 78 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| banner i | 352 | 814 | 736 | 63 | 13px 400 | rgb(37, 99, 235) | rgb(232, 240, 254) | 14px |
| field | 352 | 559 | 358 | 120 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 559 | 358 | 120 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 352 | 697 | 358 | 103 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 697 | 358 | 103 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 352 | 455 | 358 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 455 | 358 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| field | 352 | 365 | 358 | 72 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 365 | 358 | 72 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| h | 352 | 627 | 358 | 52 | 11.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| in    | 352 | 385 | 358 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 352 | 475 | 358 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 730 | 475 | 358 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in auto   | 352 | 579 | 358 | 42 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| in auto   | 730 | 579 | 358 | 42 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| in auto   | 352 | 717 | 358 | 42 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| in auto   | 730 | 717 | 358 | 42 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| on | 352 | 272 | 175 | 78 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 16px |
| h | 730 | 765 | 358 | 34 | 11.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |

### W5 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 865 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 171 | 1408 | 659 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 310 | 213 | 820 | 616 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 332 | 520 | 776 | 239 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mock-annot | 16 | 846 | 1408 | 92 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| fgrid | 332 | 340 | 776 | 166 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| fgrid | 353 | 568 | 734 | 103 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 353 | 568 | 357 | 103 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 568 | 357 | 103 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| banner w | 332 | 281 | 776 | 44 | 13px 400 | rgb(180, 83, 9) | rgb(254, 243, 226) | 14px |
| field | 332 | 420 | 378 | 85 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 420 | 378 | 85 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| banner i | 353 | 680 | 734 | 44 | 13px 400 | rgb(37, 99, 235) | rgb(232, 240, 254) | 14px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| field | 332 | 340 | 378 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 340 | 378 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| steps | 332 | 235 | 776 | 24 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| in    | 332 | 360 | 378 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 730 | 360 | 378 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 730 | 440 | 378 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in  ph  | 332 | 440 | 378 | 42 | 13.5px 400 | rgb(155, 155, 155) | rgb(255, 255, 255) | 12px |
| in    | 353 | 588 | 357 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 730 | 588 | 357 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| h | 353 | 636 | 357 | 34 | 11.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| h | 332 | 488 | 378 | 17 | 11.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| x | 868 | 293 | 225 | 20 | 13px 700 | rgb(180, 83, 9) | rgba(0, 0, 0, 0) | 0px |

## 9. Accessibility and keyboard

Everything in a `Modal` is already covered by it: `role="dialog"`, `aria-modal`, a title through `title`, Escape closes, Tab and Shift+Tab are trapped, focus goes to the first control on open and back to the opener on close. **On every step change move focus to the dialog title** (use `titleRef`); the step bar items carry `aria-current="step"` on the current one and a done item says so in text (the tick is not the only signal). Every field is a native control (`input`, `select`) with a real `label` tied by `htmlFor` and `id`; the hint is tied with `aria-describedby`; a required field (the star) has `aria-required`. The type control and the locality control are keyboard operable (arrow keys move through options, Enter chooses); locality chips are buttons in a group named by `Locality`, the chosen one has `aria-pressed`. Owner rows: each `✕` is a button named `Remove {name}` (MISSING: wording, NEW), the total badge is announced when it changes (`role="status"`). `Use suggestion` is a button, never a silent fill: after it is pressed the new value is announced. `DuplicatePropertyBanner` is `role="alert"` (a warning that appears while the user is typing) and its two choices are buttons. An auto field is a read-only field with its badge text (`auto`), colour is never the only signal. An error is announced and tied to its field. Focus ring is `--ui-focus`; reduced motion removes the step transition; no keyboard trap other than the Modal's.

## 10. Red tests and fixtures

**Red tests: handoff H-RT4** (`Docs/orchestration/2026-12-10-gre-h-rt4-handoff.md`, branch `batch/gre-h-rt4`, Codex, status OPEN). The test files sit beside the components in `frontend/src/features/real-estate/`: `AddPropertyFlow.test.tsx`, `PropertyBasicsStep.test.tsx`, `CostValueStep.test.tsx`, `IncomeLoanStep.test.tsx`, `DuplicatePropertyBanner.test.tsx`, `WorthAboutTodayField.test.tsx`. **MISSING: those files do not exist on this branch; the exact names and props are what the handoff's Component contract report fixes, and the file names above are the `<Component>.test.tsx` rule only.** The required test names for this card (from the plan's H-RT4 row): `four typed fields add flow (V7)`; `step 2 shows cost items, area unit hint, today's value block (R4)`; `step 3 skippable (R5)`; `"Worth about today?" appears for an old purchase (W5)`; `duplicate warning "Is this the same flat?" (W5)`; `stamp duty field empty with hint for an unseeded state (W5)`. Fixtures (copied into `frontend/src/features/real-estate/fixtures/` by the RT4 task): `re_dashboard_family.json` (golden copy), `re_pin_lookup.json` (**MISSING: Claude to create**, hand-made, shaped like `PinInfo`), `re_estimate_preview.json` (**MISSING: Claude to create**, hand-made, shaped like `EstimateResponse`). Show each test failing for the stated reason (a component is missing), build only the allowed files until they pass, run the touched tests and every test file that reads a name you changed. **You make the red tests green and add no test the packet does not name.** If a test and the mockup disagree, stop and report; do not edit a test.

## 11. Allowed and forbidden files

**Allowed to create** (only these), all under `frontend/src/features/real-estate/`: `AddPropertyFlow.tsx`, `PropertyBasicsStep.tsx`, `CostValueStep.tsx`, `IncomeLoanStep.tsx`, `DuplicatePropertyBanner.tsx`, `WorthAboutTodayField.tsx`; the `<Component>.props.ts` type files (repo precedent: `assets-shared/SourceBadge.props.ts`) only for a component whose red test imports one; and one stylesheet per component only if the repo's CSS-module pattern is used (`<Component>.module.css`, as `components/Modal.module.css`: **MISSING: whether Claude wants a CSS module per component or one shared file**; ask in the report if unsure, do not decide). **Allowed to edit:** none.

**Forbidden (read and import only):** everything else, in particular `backend/**`; `frontend/src/shell/**` (the route flip and the Add button live in A-R1 and the shell); `frontend/src/features/assets-shared/**` and `frontend/src/features/real-estate/realEstateCopy.ts` (a string you need and cannot find is reported, not added); `frontend/src/lib/**` (`format.ts`, `decimal.ts`, `apiClient.ts`, `dataDates.ts`); `frontend/src/components/**` (`Modal`, `InfoPopover`); `features/real-estate/{api.ts,types.ts,hooks.ts}` and `fixtures/**` (H-FE1b and RT4 files); the red-test files; the files of cards A-R1, A-R3, A-R4, A-R5 (`RealEstateDashboardPage`, `RealEstateTiles`, `PropertyCard`, `RealEstateGrowthChart`, `RealEstateEmptyState` and whatever they add); `package.json` and lockfiles (no new dependency); every existing screen. A file you need outside the list is reported, not edited.

## 12. Commands

Only `bash Docs/orchestration/wave-fe-check.sh ag-gre-r2 test src/features/real-estate`, then `types`, `lint src/features/real-estate`, and `build` at the end. No other command. (Full forms: `bash Docs/orchestration/wave-fe-check.sh ag-gre-r2 test src/features/real-estate`, `... ag-gre-r2 types`, `... ag-gre-r2 lint src/features/real-estate`, `... ag-gre-r2 build`; they run in WSL on a mirror of your folder.) You never run a git command that changes anything; read-only `git status`, `git diff`, `git log` are fine.

## 13. Report block

```
ANTIGRAVITY REPORT: A-R2
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Gold and Real Estate (Antigravity), card A-R2, Add property. Folder to open: C:\Users\Dell\ag-gre-r2. Branch: ag/gre-r2. This is a NEW folder and project, cut from batch/gre. Read, in order: 1. Docs/orchestration/ui-common-rules-antigravity.md  2. Docs/orchestration/wave-common-rules.md  3. Docs/orchestration/2026-12-10-gre-common-rules.md  4. this packet, top to bottom (Docs/orchestration/2026-12-10-gre-a-r2-packet.md), then the red tests listed in section 10. Show the tests failing, build only the allowed files in section 11 until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13, and nothing else. Build only the regions named in section 3. The mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field, string or file is missing (every item marked MISSING), stop and report; do not invent it. Money is a decimal string end to end: never toFixed, Number or float arithmetic. No literal colours, sizes, radii or spacing: tokens only. Do not edit any file outside section 11. Never run a git command that changes anything. Do not touch backend/** or the shell.
```

## Appendix A. Reference markup (verbatim, light)

### R3 state 1

```html
<div id="mk-estate" class="mkroot"><div class="mockhead"><span class="id">R3</span><h3>Add property · step 1 of 3: basics</h3></div><p class="mocknote">Pick a type, say who owns it and where it is. The type controls which size field and analytics appear later.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup R3</span></div><div class="inner" style="padding:22px;max-width:820px;margin:0 auto"><div class="steps"><div class="st on"><i>1</i>Basics</div><div class="ln"></div><div class="st "><i>2</i>Cost and value</div><div class="ln"></div><div class="st "><i>3</i>Income and loan</div></div><div class="fgrid"><div class="field"><label>Property name *</label><div class="in   "><span>Pune Residential Flat – Baner</span></div><div class="h">Suggested from type and locality</div></div><div class="field"><label>Property type *</label><div class="in   "><span>Residential › Flat / Apartment</span><span>▾</span></div><div class="h">Group first, then type. “Other” is always there.</div></div><div class="field"><label>City and locality *</label><div class="in   "><span>Baner, Pune</span><span>▾</span></div><div class="h">PIN, address and state optional</div></div><div class="field"><label>Occupancy</label><div class="in   "><span>Rented</span><span>▾</span></div><div class="h">Self-occupied, Rented, Vacant, Under construction</div></div></div>
  <div class="panel" style="margin-top:14px"><h6>Owners and share <span class="badge ok">Total 100%</span></h6><table class="mt"><tbody><tr><td>Mr X</td><td style="text-align:right">50%</td><td class="m">✕</td></tr><tr><td>Mrs X</td><td style="text-align:right">50%</td><td class="m">✕</td></tr></tbody></table><div style="margin-top:8px;display:flex;gap:8px"><span class="mb sm">+ Add family member</span><span class="mb sm">+ Add outside co-owner</span></div></div><div style="display:flex;justify-content:flex-end;margin-top:14px"><span class="mb g">Continue</span></div></div></div><div class="mock-annot"><div><i>1</i><span>Eight mandatory fields: name, type, owners and shares, city and locality, purchase price, purchase date, current value, valuation source.</span></div><div><i>2</i><span>Locality search is a decision (Q10): v1 can be city list + free-text locality + PIN.</span></div></div></div>
```

### R4 state 1

```html
<div id="mk-estate" class="mkroot"><div class="mockhead"><span class="id">R4</span><h3>Add property · step 2: cost, size and value</h3></div><p class="mocknote">What the family actually paid, not just the agreement price, and today's value with its source in one go.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup R4</span></div><div class="inner" style="padding:22px;max-width:820px;margin:0 auto"><div class="steps"><div class="st done"><i>✓</i>Basics</div><div class="ln"></div><div class="st on"><i>2</i>Cost and value</div><div class="ln"></div><div class="st "><i>3</i>Income and loan</div></div><div class="fgrid"><div class="field"><label>Purchase price *</label><div class="in   "><span>₹75,00,000</span></div></div><div class="field"><label>Purchase date *</label><div class="in   "><span>15 Jun 2021</span></div></div><div class="field"><label>Stamp duty + registration</label><div class="in   "><span>₹5,00,000</span></div><div class="h">Optional. Date defaults to purchase date.</div></div><div class="field"><label>Renovation</label><div class="in   "><span>₹3,00,000 · Oct 2021</span></div><div class="h">Other capital items: brokerage, extensions</div></div><div class="field"><label>Total invested cost</label><div class="in auto  "><span>₹83,00,000</span><span class="badge ok">auto</span></div><div class="h">Recurring costs go in step 3</div></div><div class="field"><label>Carpet area *</label><div class="in   "><span>1,200 sq ft</span></div><div class="h">Show unit: sq ft · sq m · sq yd · acre · guntha</div></div></div>
  <div class="panel" style="margin-top:14px"><h6>Today's value</h6><div class="fgrid"><div class="field"><label>Current estimated value *</label><div class="in   "><span>₹1,35,00,000</span></div></div><div class="field"><label>Valuation date *</label><div class="in   "><span>30 Sep 2026</span></div></div><div class="field"><label>Source *</label><div class="in   "><span>Self-estimated</span><span>▾</span></div></div><div class="field"><label>Value per sq ft</label><div class="in auto  "><span>₹11,250 on 1,200 sq ft carpet</span><span class="badge ok">auto</span></div></div></div><div class="banner i" style="margin-top:10px"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M12 11v5M12 8h.01"></path></svg><span>Index estimate, NHB RESIDEX Pune · Jun 2026: <b>₹1.31 Cr</b> <span class="badge o">illustrative</span>. Your value moved with the NHB Pune city index; your home may differ. Not a valuation.</span><span class="x">Use suggestion</span></div></div><div style="display:flex;justify-content:space-between;margin-top:14px"><span class="mb">Back</span><span class="mb g">Continue</span></div></div></div><div class="mock-annot"><div><i>1</i><span>Value, date and source are one atomic save, so a value can never exist without its source.</span></div><div><i>2</i><span>The suggestion is only shown for covered cities and never fills the field silently (Q8).</span></div><div><i>3</i><span>Only the size field relevant to the type is shown.</span></div></div></div>
```

### R5 state 1

```html
<div id="mk-estate" class="mkroot"><div class="mockhead"><span class="id">R5</span><h3>Add property · step 3: income and loan (skippable)</h3></div><p class="mocknote">Everything here is optional and can be finished later from the property page.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup R5</span></div><div class="inner" style="padding:22px;max-width:820px;margin:0 auto"><div class="steps"><div class="st done"><i>✓</i>Basics</div><div class="ln"></div><div class="st done"><i>✓</i>Cost and value</div><div class="ln"></div><div class="st on"><i>3</i>Income and loan</div></div><div class="two"><div class="panel"><h6>Rent <span class="badge">shown because Rented</span></h6><div class="fgrid"><div class="field"><label>Monthly rent *</label><div class="in   "><span>₹45,000</span></div></div><div class="field"><label>Annual rent</label><div class="in auto  "><span>₹5,40,000</span><span class="badge ok">auto</span></div></div><div class="field"><label>Rented since</label><div class="in   "><span>Jul 2021</span></div></div><div class="field"><label>Security deposit</label><div class="in  ph "><span>Optional</span></div><div class="h">Information only. It is money to return, not income.</div></div></div><h6 style="margin-top:12px">Yearly costs</h6><div class="fgrid"><div class="field"><label>Maintenance</label><div class="in   "><span>₹5,000 monthly</span></div><div class="h">Monthly or annual toggle</div></div><div class="field"><label>Property tax</label><div class="in   "><span>₹20,000</span></div></div></div></div>
  <div class="panel"><h6>Loan</h6><div class="fgrid"><div class="field"><label>Provider *</label><div class="in   "><span>Home loan bank</span></div></div><div class="field"><label>Original amount *</label><div class="in   "><span>₹51,50,000</span></div></div><div class="field"><label>Start date *</label><div class="in   "><span>Jul 2021</span></div></div><div class="field"><label>Rate · tenure</label><div class="in   "><span>8.5% · 20 years</span></div></div><div class="field"><label>EMI</label><div class="in auto  "><span>₹44,693</span><span class="badge ok">auto</span></div><div class="h">Calculated check</div></div><div class="field"><label>Outstanding</label><div class="in auto  "><span>₹45,00,648</span><span class="badge ok">auto</span></div><div class="h">Estimated from EMI schedule</div></div></div></div></div><div style="display:flex;justify-content:space-between;margin-top:14px"><span class="mb">Back</span><span style="display:flex;gap:8px"><span class="mb">Skip for now</span><span class="mb g">Save property</span></span></div></div></div><div class="mock-annot"><div><i>1</i><span>Skipped parts show "Not rented · add rent" and "Loan: none" on the card, never 0%.</span></div><div><i>2</i><span>Outstanding is an estimate until the user types a real balance with an "as on" date; the real value always wins.</span></div></div></div>
```

### V7 state 1

```html
<div id="v2mocks" class="mkroot"><div class="mockhead"><span class="id">V7</span><h3>Add a property in four typed fields</h3></div><p class="mocknote">Type, PIN, price, month. The PIN fills district and state from our India Post directory; stamp duty and today's value are estimated and labelled.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup V7</span></div><div class="inner" style="padding:22px;max-width:780px;margin:0 auto"><h5 style="font:700 20px var(--font-head);color:var(--text);margin:0 0 10px">Add a property</h5><div class="tilepick"><div class="on"><b>Flat</b><span>Residential</span></div><div class=""><b>House</b><span>Residential</span></div><div class=""><b>Plot or land</b><span>Residential or agricultural</span></div><div class=""><b>Office or shop</b><span>Commercial</span></div></div>
  <div class="fgrid" style="margin-top:16px"><div class="field"><label>PIN code *</label><div class="in   "><span>411045</span></div></div><div class="field"><label>Locality</label><div class="chips"><span class="on">Baner</span><span class="">Balewadi</span><span class="">Pashan</span></div><div class="h">Pune · Maharashtra (from the PIN)</div></div><div class="field"><label>Purchase price *</label><div class="in   "><span>₹75,00,000</span></div></div><div class="field"><label>Bought in *</label><div class="in   "><span>June 2021</span><span>▾</span></div><div class="h">Day optional</div></div><div class="field"><label>Stamp duty and registration</label><div class="in auto  "><span>₹5,55,000 · estimated</span><span class="badge ok">auto</span></div><div class="h">Pune, man or joint: 5% duty + 1% metro cess + 1% local body tax, plus registration 1% capped at ₹30,000 (June 2026 guide; confirm with IGR)</div></div><div class="field"><label>Name</label><div class="in auto  "><span>Flat · Baner</span><span class="badge ok">auto</span></div></div><div class="field"><label>Owner</label><div class="in auto  "><span>Mr X · 100%</span><span class="badge ok">auto</span></div><div class="h">Joint? Add owners in the next step</div></div><div class="field"><label>Value today</label><div class="in auto  "><span>₹1,38,00,000 · index estimate</span><span class="badge ok">auto</span></div><div class="h">Your price moved with the NHB RESIDEX index for Pune · latest quarter · illustrative</div></div></div>
  <div class="banner i" style="margin-top:14px"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M12 11v5M12 8h.01"></path></svg><span>Know the value yourself, or the rate per sq ft in your area? You can set it now or later. Rent, loan and size are optional: <b>finish later</b> from the property page.</span></div><div style="display:flex;justify-content:space-between;margin-top:16px"><span class="mb">Cancel</span><span class="mb g">Save property</span></div></div></div><div class="mock-annot"><div><i>1</i><span>Typed: type tile, PIN, price, month. Everything green is ours: <code>pin_directory</code>, <code>stamp_duty_rules</code>, <code>price_index_series</code>.</span></div><div><i>2</i><span>The index estimate is shown, not stored, until the user saves; on save the purchase price is the first valuation row and the estimate stays computed.</span></div><div><i>3</i><span>Under 60 seconds is the target (PRD-08 success measure).</span></div></div></div>
```

### W5 state 1

```html
<div id="mk-w" class="mkroot"><div class="mockhead"><span class="id">W5</span><h3>Add property: an old purchase, a duplicate check and a state without stamp duty rules</h3></div><p class="mocknote">Three review-driven details on step 2. The wording is illustrative; the behaviour is the requirement.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup W5</span></div><div class="inner" style="padding:22px;max-width:820px;margin:0 auto"><div class="steps"><div class="st done"><i>✓</i>Basics</div><div class="ln"></div><div class="st on"><i>2</i>Cost and value</div><div class="ln"></div><div class="st "><i>3</i>Income and loan</div></div><div class="banner w"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l10 18H2z"></path><path d="M12 10v5M12 18h.01"></path></svg><span><b>Is this the same flat?</b> Mrs X already has a flat in 411045 bought for about ₹75 L.</span><span class="x">Yes, it is the same &nbsp;·&nbsp; No, add another</span></div>
  <div class="fgrid"><div class="field"><label>Purchase price *</label><div class="in   "><span>₹32,00,000</span></div></div><div class="field"><label>Purchase date *</label><div class="in   "><span>Mar 2009</span></div></div><div class="field"><label>Stamp duty + registration</label><div class="in  ph "><span></span></div><div class="h">Not available for Karnataka yet. Add the amount if you know it.</div></div><div class="field"><label>Carpet area *</label><div class="in   "><span>950 sq ft</span></div></div></div>
  <div class="panel" style="margin-top:14px"><h6>Today’s value</h6><div class="fgrid"><div class="field"><label>Worth about today?</label><div class="in   "><span>₹1,10,00,000</span></div><div class="h">Optional. The city index does not reach back to 2009, so growth stays hidden until you tell us.</div></div><div class="field"><label>Valuation date *</label><div class="in   "><span>30 Sep 2026</span></div></div></div><div class="banner i" style="margin-top:10px"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M12 11v5M12 8h.01"></path></svg><span>No index estimate for a purchase this old. Appreciation is hidden for purchase-price-only values older than 5 years.</span></div></div><div style="display:flex;justify-content:space-between;margin-top:16px"><span class="mb">Back</span><span class="mb g">Continue</span></div></div></div><div class="mock-annot"><div><i>1</i><span>Duplicate check: same PIN, type and price within 10% across two members (spec 12.A.5). <b>New wording, needs owner approval before any packet.</b></span></div><div><i>2</i><span>“Worth about today?” appears when no index covers the date or the purchase is over 5 years old (RR-37).</span></div><div><i>3</i><span>Stamp-duty pre-fill exists only for Maharashtra and Delhi; elsewhere the field stays empty with this hint (spec 12.C.7). When it is pre-filled it is labelled an estimate and editable.</span></div></div></div>
```
