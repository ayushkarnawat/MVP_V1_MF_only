# Antigravity packet A-R2: Add property: three steps (basics, cost and value, income and loan), the four-field quick layout, an old purchase and the duplicate check (R3, R4, R5, V7, W5)

**DRAFT** (10 Dec 2026). **Status: READY (10 Dec 2026), owner decisions D9 to D12 and the shared ones recorded in section 6.** Gates checked on `batch/gre`: (1) the red tests are merged: `frontend/src/features/real-estate/AddPropertyFlow.test.tsx` (RT4; one file holds the tests of all six components: `PropertyBasicsStep`, `CostValueStep`, `IncomeLoanStep`, `DuplicatePropertyBanner`, `WorthAboutTodayField` and the flow); (2) the fixtures are merged in `frontend/src/features/real-estate/fixtures/` (`re_pin_lookup.json`, `re_estimate_preview.json`, `re_dashboard_family.json`, `re_property_valuation.json`); (3) the foundation is merged (H-FE1a). **H-FE1b (`api.ts`, `types.ts`, `hooks.ts`) is NOT a gate and is not in the tree:** the flow is presentational and props-based; Antigravity builds no hook, no fetch and no API client; Claude wires PIN lookup, estimate, stamp duty and saving later through the `onSave` prop and the data props. The NEW copy keys are not added to `realEstateCopy.ts` (read-only for you): section 4 gives a local copy module you create.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-gre-r2`. Branch: `ag/gre-r2`. New folder and project. Cut from `batch/gre`.

## 1. Status and parent
Plan card A-R2 (`Docs/superpowers/plans/2026-12-10-gold-real-estate-frontend-packets-plan.md`, "Card A-R2" and the packet standard "Task FM-3"). Standing rules: `Docs/orchestration/ui-common-rules-antigravity.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-10-gre-common-rules.md` (this packet adds to them and the program file wins where they differ). Test id prefix for property screens: `re-<screen>-<element>` (the plan's example is `re-add-step`); the exact ids are read from the merged red tests (section 10). Backend on `batch/gre` (context only: you call none of it): `backend/app/api/real_estate.py` (`POST /real-estate/properties`, `GET /real-estate/estimate`, `GET /real-estate/stamp-duty`, `POST /real-estate/properties/{id}/valuations`) and `backend/app/api/places.py` (`GET /places/pin/{pin}`). Foundation merged on `batch/gre`: `features/real-estate/realEstateCopy.ts`, `features/assets-shared/*` (`SourceBadge`, `StatusChip`), `lib/format.ts` (`formatRupees`, `formatCompactRupees`, `formatArea`, `AreaUnit`), `lib/decimal.ts`. **Out of this card:** the Real estate page and its `Add property` button (card A-R1 owns the page and decides when `AddPropertyFlow` is shown; this card only exports the flow), the property detail page and valuation sheet (A-R3), loan and rent panels after save (A-R4), the Ready Reckoner card (A-R5), the shell route flip, and any backend file.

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

Route: no route of its own. The flow is mounted by the Real estate page (`/portfolio/real-estate`, `paths.realEstate()`; decision D1) from its `Add property` button, by Claude. **Decision D9: `AddPropertyFlow` renders inside the existing `Modal`** (`frontend/src/components/Modal.tsx`, `variant="center"`, `isOpen` always true because the parent mounts and unmounts the flow: the red tests pass no `isOpen`; `onClose` is the `onCancel` prop; `title` is `Add a property`). The mockups draw a plain card without backdrop, close button or title bar: **the Modal wins**, a named difference. The address does not change while the flow is open. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY the content of the flow, from five drawn states. All five are narrow frames (the plan's "focus layout", not mobile). **The four frames of one flow:** R3 is step 1, R4 is step 2, R5 is step 3, W5 is step 2 with three extra conditions (an old purchase, a duplicate warning, a state without stamp-duty rules). **V7 is a different, shorter layout** (a title `Add a property`, four type tiles, then the four typed fields with green auto fields) that the plan card also lists; decision D9: its field set is step 1.

**Step bar (R3, R4, R5, W5):** three items `1 Basics`, `2 Cost and value`, `3 Income and loan` joined by lines (`realEstateCopy.steps`). The item for the current step is `on` (number), earlier items are `done` (a tick in place of the number). 

**(1) `PropertyBasicsStep`, from R3 (note 1 says eight fields are mandatory across the flow):** a two-column grid of four fields, each with a label, an input and a grey hint: `Property name *` (a suggestion drawn as the value, hint `Suggested from type and locality`), `Property type *` (a two-level select: group first, then type, drawn `Residential › Flat / Apartment`, hint `Group first, then type. “Other” is always there.`), `City and locality *` (drawn `Baner, Pune`, hint `PIN, address and state optional`), `Occupancy` (drawn `Rented`, hint `Self-occupied, Rented, Vacant, Under construction`). Under the grid a panel `Owners and share` with a green badge `Total 100%`, a table of rows (name, share, a `✕` remove control) (`Mr X 50%`, `Mrs X 50%`), and two small buttons `+ Add family member` and `+ Add outside co-owner`. One button at the bottom right: `Continue`. **Decision D9 (what step 1 is):** step 1 is R3's frame (step bar, Continue) carrying **V7's field set** (the test requires it at step 1): the four type tiles, `PIN code *`, locality chips, `Purchase price *`, `Bought in *`, the auto fields and the V7 banner, plus the R3 `Occupancy` select. R3's drawn `Property name *` / `Property type *` select / `City and locality *` grid is replaced by those controls (the label of the name field is `Name`). R3's `Owners and share` panel and its two add buttons are **not built**: the props carry one `member`, and step 1 shows the single owner line (V7); MISSING: where several owners are edited (no prop for a member list), ask Claude.

**(2) `CostValueStep`, from R4 (and W5 for the old-purchase variant):** a grid `Purchase price *` (`₹75,00,000`), `Purchase date *` (`15 Jun 2021`), `Stamp duty + registration` (`₹5,00,000`, hint `Optional. Date defaults to purchase date.`), `Renovation` (`₹3,00,000 · Oct 2021`, hint `Other capital items: brokerage, extensions`), `Total invested cost` (a green read-only auto field showing the `investedCost` prop through `formatRupees`, badge `auto`, hint `Recurring costs go in step 3`), `Carpet area *` (`1,200 sq ft`, hint `Show unit: sq ft · sq m · sq yd · acre · guntha`; R4 note 3: only the size field relevant to the type is shown). Then a panel `Today's value` (`realEstateCopy.todayValue`): `Current estimated value *` (`₹1,35,00,000`), `Valuation date *` (`30 Sep 2026`), `Source *` (a select drawn `Self-estimated ▾`; `realEstateCopy.selfEstimated`), `Value per sq ft` (green auto field, badge `auto`; **empty, never computed on the client**, decision D11). Below the panel the **index suggestion banner** (the blue info banner, `banner i`): the sentence `Index estimate, NHB RESIDEX Pune · Jun 2026:`, the bold value `₹1.31 Cr`, a small outlined badge `illustrative`, the sentence `Your value moved with the NHB Pune city index; your home may differ. Not a valuation.`, and at the right a button-like `Use suggestion`. R4 note 2: shown only for covered cities and never fills the field silently. Bottom row: `Back` at the left, `Continue` at the right.

**(3) `IncomeLoanStep`, from R5 (the whole step is skippable, note: everything is optional):** two panels side by side. Left, `Rent` with a small badge `shown because Rented`: `Monthly rent *` (`₹45,000`), `Annual rent` (green auto, `₹5,40,000`), `Rented since` (`Jul 2021`), `Security deposit` (a placeholder `Optional`, hint `Information only. It is money to return, not income.`); then a sub-heading `Yearly costs` with `Maintenance` (`₹5,000 monthly`, hint `Monthly or annual toggle`) and `Property tax` (`₹20,000`). Right, `Loan`: `Provider *` (`Home loan bank`), `Original amount *` (`₹51,50,000`), `Start date *` (`Jul 2021`), `Rate · tenure` (`8.5% · 20 years`), `EMI` (green auto, `₹44,693`, badge `auto`, hint `Calculated check`), `Outstanding` (green auto, `₹45,00,648`, badge `auto`, hint `Estimated from EMI schedule`). Bottom row: `Back` at the left; at the right `Skip for now` and `Save property`. R5 note 1: skipped parts show `Not rented · add rent` and `Loan: none` on the property card, never 0% (that is A-R1's card, listed here only so the skip is understood). R5 note 2: Outstanding is an estimate until the user types a real balance with an `as on` date; the real value always wins.

**(4) `DuplicatePropertyBanner`, from W5:** at the top of step 2, above the grid, a warning banner (`banner w`, triangle icon): bold `Is this the same flat?`, then `Mrs X already has a flat in 411045 bought for about ₹75 L.`, and at the right two choices `Yes, it is the same` and `No, add another` separated by a dot. W5 note 1: same PIN, type and price within 10 percent across two members (spec 12.A.5); the wording is NEW and needs owner approval.

**(5) `WorthAboutTodayField`, from W5:** inside the `Today's value` panel the field is labelled `Worth about today?` (not `Current estimated value *`), with the value `₹1,10,00,000` and the hint `Optional. The city index does not reach back to 2009, so growth stays hidden until you tell us.` Next to it `Valuation date *` (`30 Sep 2026`). Under the panel the blue info banner `No index estimate for a purchase this old. Appreciation is hidden for purchase-price-only values older than 5 years.` (no `Use suggestion`). W5 note 2: the field appears when no index covers the date or the purchase is over 5 years old (RR-37). The same state shows the stamp-duty field **empty** (placeholder style `in ph`) with the hint `Not available for Karnataka yet. Add the amount if you know it.` (W5 note 3: pre-fill exists only for Maharashtra and Delhi; elsewhere the field stays empty with this hint; when pre-filled it is labelled an estimate and editable).

**(6) the V7 layout (decision D9: it is step 1's field set):** title `Add a property`; four type tiles (`Flat` Residential, `House` Residential, `Plot or land` Residential or agricultural, `Office or shop` Commercial), the first selected; a grid: `PIN code *` (`411045`), `Locality` (three chips `Baner`, `Balewadi`, `Pashan`, the first selected; hint `Pune · Maharashtra (from the PIN)`), `Purchase price *` (`₹75,00,000`), `Bought in *` (a select `June 2021 ▾`, hint `Day optional`), then four green auto fields: `Stamp duty and registration` (`₹5,55,000 · estimated`, badge `auto`, hint `Pune, man or joint: 5% duty + 1% metro cess + 1% local body tax, plus registration 1% capped at ₹30,000 (June 2026 guide; confirm with IGR)`), `Name` (`Flat · Baner`), `Owner` (`Mr X · 100%`, hint `Joint? Add owners in the next step`), `Value today` (`₹1,38,00,000 · index estimate`, hint `Your price moved with the NHB RESIDEX index for Pune · latest quarter · illustrative`). Under the grid a blue info banner (`Know the value yourself, or the rate per sq ft in your area? You can set it now or later. Rent, loan and size are optional: finish later from the property page.`, with `finish later` in bold) and a bottom row `Cancel` at the left, `Save property` at the right. V7 note 3: under 60 seconds is the target (PRD-08).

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

Strings come from `realEstateCopy.ts`, `assetsSharedCopy.ts` (both read-only) and **one new local copy module you create, `frontend/src/features/real-estate/realEstateAddCopy.ts`** (precedent: `assets-shared/assetsShellCopy.ts`; Claude later merges it into `realEstateCopy.ts`). Names, numbers, cities and dates drawn in the mockups are illustrative: they come from props or typing. A string the mockup draws that is not in the files, not in the list below and not asserted by a test is reported under "strings flagged NEW" and left out.

**Already keyed (import):** `realEstateCopy.add`, `.steps` (the three step labels, each shown exactly once on the page), `.todayValue` (`Today's value`, exactly once), `.selfEstimated`, `.todoCopy.worthToday` (`Worth about today?`, the label text exactly), `.todoCopy.duplicate` (`Is this the same flat?`, in its own element so `getByText` finds it), `.todoCopy.indexExplanation`; `assetsSharedCopy.steps.back/continue`, `.source.*` (names of the `Source` select options), `.status.estimated`, `.estimateDisclaimer`. The keyed `indexExplanation` ends `This is not a valuation.`; the drawing ends `Not a valuation.`: keep the key, report the difference.

**Goes into `realEstateAddCopy.ts` (text exactly as the drawing, unless a test fixes it):**
- Dialog and step 1 (V7 and R3): `Add a property` (the dialog title); type tiles `Flat`, `House`, `Plot or land`, `Office or shop` (button names fixed by the test) and their lines `Residential`, `Residential`, `Residential or agricultural`, `Commercial`; labels `PIN code *` (the test finds `/PIN code/`), `Locality` (the chip group), `Purchase price *` (`/Purchase price/`), `Bought in *` (`/Bought in/`), `Name` (exactly `Name`), `Owner`, `Stamp duty and registration`, `Value today`, `Occupancy`; hints `{district} · {state} (from the PIN)` (the test expects the text `Pune · Maharashtra (from the PIN)`), `Day optional` (fixed), `Joint? Add owners in the next step`, `{amount} · estimated` (the stamp-duty field text, fixed by the test as containing `estimated`), `{value} · index estimate`, `Your price moved with the NHB RESIDEX index for {city} · latest quarter · illustrative`; the V7 banner `Know the value yourself, or the rate per sq ft in your area? You can set it now or later. Rent, loan and size are optional: finish later from the property page.` (the test finds `/Rent, loan and size are optional/` inside one element; `finish later` bold is allowed if the regexp still matches one element's text: if bolding splits the text across elements so that the regexp fails, drop the bold and report); buttons `Save property`, `Cancel`, `Continue`; the occupancy options `Self-occupied`, `Rented`, `Vacant`, `Under construction`. The stamp-duty hint sentence of V7 depends on the rule's parameters, which the props do not carry: not built (report).
- Step 2 (R4, W5): `Purchase price *`, `Purchase date *`, `Stamp duty + registration` (the test finds `/Stamp duty \+ registration/`; the field is editable, never `readonly`), `Optional. Date defaults to purchase date.`, `Renovation`, `Other capital items: brokerage, extensions` (exact), `Total invested cost` with the badge `auto`, `Recurring costs go in step 3` (exact), `Carpet area *` (the test finds `/Carpet area/`; **no label matching `/Plot area/`**), `Show unit: sq ft · sq m · sq yd · acre · guntha` (exact), `Current estimated value *`, `Valuation date *`, `Source *` (a select), `Value per sq ft` with `auto`, `Index estimate, {source_label}:` built from the prop's `source_label` (the fixture's `source_label` already reads `NHB RESIDEX Pune · Jun 2026`), `illustrative`, `Use suggestion` (fixed), `Not available for {state} yet. Add the amount if you know it.` (fixed, `{state}` = the `stateName` prop), `Optional. The city index does not reach back to {year}, so growth stays hidden until you tell us.`, `No index estimate for a purchase this old. Appreciation is hidden for purchase-price-only values older than 5 years.` (fixed, exact element text).
- Step 3 (R5): `Rent` (exactly once as an element text), `shown because Rented`, `Monthly rent *`, `Annual rent`, `Rented since`, `Security deposit`, `Optional`, `Information only. It is money to return, not income.`, `Yearly costs` (exactly once), `Maintenance`, `Property tax`, `Loan` (exactly once as an element text), `Provider *`, `Original amount *`, `Start date *`, `Rate · tenure`, `EMI`, `Calculated check`, `Outstanding`, `Estimated from EMI schedule`, `Skip for now` (fixed), `Save property` (fixed), `Back`.
- Duplicate banner (W5): `Yes, it is the same` and `No, add another` (fixed); the sentence is built from the property's own fields (`name`, `pin`, type, `invested` through `formatCompactRupees`): `{name} already has a {type} in {pin} bought for about {amount}.` The drawing's owner name (`Mrs X`) is not in the props: wording is NEW and unapproved, report it.
- Not asserted and not drawn with data: loading, saving and error wording (MISSING: no mockup; render nothing for them, report).

**Named differences accepted (decision D6):** formatter output wins over the drawing; the Modal wins over the drawn card (D9); the month control is a native select of `YYYY-MM` options labelled like `June 2021`.

## 5. DOM, test ids, buttons, roles

**Files** (all under `frontend/src/features/real-estate/`; names and props are fixed by the merged test file `AddPropertyFlow.test.tsx`; the test wins over this packet where they differ). **Every component is presentational and props-based: no hook, no fetch, no API client, no router.**

| Component | Props (from the test) |
|---|---|
| `AddPropertyFlow` | `asOf` (ISO date), `member: { id, name }`, `pinLookup` (`re_pin_lookup.json` shape or `null`), `estimatePreview` (`{ estimate }`, `estimate` may be `null`), `stampDutyEstimate: string \| null`, `onSave(values)`, `onCancel()`, `onUseExisting(id)`, `initialStep?: 1 \| 2 \| 3` (default 1), `initialValues?` (the form state, below), `possibleDuplicates?` (array of dashboard `properties` entries) |
| `PropertyBasicsStep` | `value` (`{ type, pin, purchase_price, purchase_month, locality }`), `pinLookup`, `onChange(next)` |
| `CostValueStep` | `value` (form state below), `investedCost: string`, `estimatePreview`, `stampDutyEstimate: string \| null`, `stateName?: string`, `onChange(next)` |
| `IncomeLoanStep` | `value`, `onChange`, `onSkip`, `onSave`, `onBack` |
| `DuplicatePropertyBanner` | `properties` (array), `onSame(id)`, `onAddAnother()` |
| `WorthAboutTodayField` | `value: string`, `onChange(value: string)` |

**Form state** (the test's own `costValue` and `basics` objects; "form state, not a new API request shape"): `type` (`flat` | `house` | `plot` | `office`, plus the other API type values only if the tiles need them), `pin`, `purchase_price`, `purchase_month` (`YYYY-MM`), `locality`, `purchase_date` (`YYYY-MM-DD`), `stamp_duty`, `capital_items: [{ kind: "renovation", amount, flow_date }]`, `area`, `area_unit` (`AreaUnit`), `valuation: { value, as_of, source }` (`source` includes `self` and `index_estimate_accepted`), `name`, `occupancy`, `possession_status`, and the step 3 fields (rent, deposit, maintenance, property tax, loan provider, amount, start date, rate, tenure) held in state. Declare it as a type in `AddPropertyFlow.props.ts` (allowed). `onSave` receives this object; the parent maps it to the API (decision D9: saving is wired by Claude). The later steps' extra fields are collected in component state and handed to `onSave`; nothing is sent anywhere by you.

**Behaviour fixed by the tests.**
- **Step 1** (`initialStep={1}`): the three step labels `Basics`, `Cost and value`, `Income and loan` visible; the four type tiles (buttons with `aria-pressed`, names `Flat`, `House`, `Plot or land`, `Office or shop`; the one matching `value.type` is pressed); `PIN code` input; locality chips (one button per `pinLookup.offices[].office_name`, `aria-pressed` on the chosen); the text `Pune · Maharashtra (from the PIN)` (district from `pinLookup.district`, state name from the `state_code`: **write a local map of the Indian two-letter state and UT codes to names in `PropertyBasicsStep.tsx`; it is a named table in the file, verified by Claude**, MISSING otherwise); `Purchase price`, `Bought in` (a select whose options are `YYYY-MM` values from 40 years before `asOf` up to the `asOf` month; label like `June 2021`; the test sets `2021-06` by `fireEvent.change`), `Day optional`. The flow adds under the basics: `Name` (an auto field, value `<Type label> · <locality>`, e.g. `Flat · Baner`, so `Name` has that value once type and locality are chosen), `re-add-owner` (text `Mr X · 100%` from `member.name`), `re-add-stamp-duty` (text `formatRupees(stampDutyEstimate)` plus `· estimated`, hidden or empty-with-hint when the prop is null), `re-add-estimate` (text `formatCompactRupees(estimatePreview.estimate.value)` and its `source_label`; nothing when `estimate` is null), the V7 banner, and the buttons `Cancel`, `Continue` (to step 2) and `Save property`. **`Save property` is disabled until `type`, `pin`, `purchase_price` and `purchase_month` are all set**; pressing it calls `onSave` once with the form state (`type`, `pin`, `purchase_price`, `purchase_month` exactly as typed).
- **Step 2** (`initialStep={2}`): `CostValueStep` as in section 4 and the test: field labels and texts; `re-add-invested-cost` (text `formatRupees(investedCost)`); `re-add-area-preview` (text `formatArea(area, area_unit)`); `re-add-current-value` (text `formatRupees(value.valuation.value)`, an element in the `Today's value` panel header); `re-add-estimate` (inside the banner: the estimate's `source_label`); `re-add-appreciation` (text exactly `–` when no estimate; **no source for a figure exists in the props when an estimate is present, so draw `–` there too and report**); `Use suggestion` calls `onChange` with the form state whose `valuation` is `{ value: estimate.value, as_of: estimate.as_of, source: "index_estimate_accepted" }`; nothing calls `onChange` on mount. **When `estimatePreview.estimate` is `null`** the `Current estimated value` field is replaced by `WorthAboutTodayField` (label `Worth about today?`, not required), the banner `No index estimate for a purchase this old...` shows (also for a recent purchase: the test only fixes the field), and there is no `Use suggestion`. Stamp duty: editable input; `onChange` with `stamp_duty` on typing; with `stampDutyEstimate === null` the field is empty, not required, and the hint `Not available for {stateName} yet. Add the amount if you know it.` shows (the flow passes `stateName` from the state-name map).
- **Duplicate:** when `possibleDuplicates` is non-empty at step 2 the `DuplicatePropertyBanner` shows above the grid; `Yes, it is the same` calls `onUseExisting(properties[0].id)` and never `onSave`; `No, add another` hides the banner (local state).
- **Step 3** (`initialStep={3}`): `IncomeLoanStep` with the `Rent`, `Yearly costs` and `Loan` panels always present (the `shown because Rented` badge only when `occupancy === "rented"`); `Skip for now` is always enabled and calls `onSkip`, which in the flow calls `onSave` once with the state so far (`objectContaining(initialValues)`); `Save property` calls `onSave`; `Back` returns to step 2.
- **Total invested cost (decision D11):** the flow computes it with `sumDecimalStrings` (`frontend/src/lib/decimal.ts`) over `purchase_price`, `stamp_duty` and each capital item `amount` (empty strings count as `0`) and passes it as `investedCost`; this is the only client-side sum. `Annual rent`, `EMI`, `Outstanding` and `Value per sq ft` are auto fields that render from props or stay empty: never computed.
- **Occupancy (decision D12):** the option `Under construction` writes `possession_status: "under_construction"` into the form state and leaves `occupancy` at its previous value (default `self_occupied`); the other three options write `occupancy` and `possession_status: "ready"`. The tests do not assert this.
- **Focus:** on every step change move focus to the dialog title with `titleRef` (the `Modal` prop).

**Reuse (import, never edit):** `Modal` (`frontend/src/components/Modal.tsx`); `SourceBadge` and `StatusChip` from `features/assets-shared/` if a badge is needed; `formatRupees`, `formatCompactRupees`, `formatArea`, `AreaUnit` from `frontend/src/lib/format.ts`; `sumDecimalStrings` from `frontend/src/lib/decimal.ts`. Not used: `useDebouncedValue`, `apiClient`, `SectionState`, any hook. The step bar is drawn from R3's markup with live tokens (precedent for the idea: `ForwardingSetupDrawer.tsx`; copy the idea, not the files).

**Money rule.** Decimal strings end to end: never `toFixed`, `Number`, `parseFloat` or float arithmetic.

**Source select (decision D10):** the select the mockup draws, options from `assetsSharedCopy.source`: `self`, `broker`, `valuation_report`, `rate_per_sqft`, plus `index_estimate_accepted` as the current value after `Use suggestion`. No chips.

**Test ids the tests query:** `re-add-owner`, `re-add-stamp-duty`, `re-add-estimate`, `re-add-invested-cost`, `re-add-area-preview`, `re-add-current-value`, `re-add-appreciation`. Add no other id.

## 6. States table

Every state is driven by props; nothing is fetched here.

| State | Trigger (prop) | What shows | Reference |
|---|---|---|---|
| step 1 | `initialStep=1` | step bar, V7 field set, auto fields, banner, `Cancel` `Continue` `Save property` (disabled until the four required fields are set) | V7, R3 |
| PIN known | `pinLookup` with offices | locality chips from `offices`, `{district} · {state} (from the PIN)` | V7 |
| PIN unknown | `pinLookup === null` | no chips, no state line; locality can be typed by hand (a plain input labelled `Locality`); no new wording | none |
| step 2, estimate | `estimatePreview.estimate` present | R4 grid, `Current estimated value`, blue banner with `Use suggestion` | R4 |
| suggestion used | `Use suggestion` pressed | `onChange` with the accepted valuation; the value field shows it | R4 |
| step 2, no estimate | `estimate: null` | `WorthAboutTodayField`, the `No index estimate ...` banner, no `Use suggestion`, `re-add-appreciation` shows `–` | W5 |
| stamp duty seeded | `stampDutyEstimate` string | step 1 `re-add-stamp-duty` shows it with `· estimated`; editable | V7, W5 |
| stamp duty unseeded | `stampDutyEstimate === null` | field empty, not required, hint with `stateName` | W5 |
| duplicate | `possibleDuplicates` non-empty | `DuplicatePropertyBanner` above the step 2 grid | W5 |
| step 3 | `initialStep=3` | `Rent`, `Yearly costs`, `Loan` panels; `Back`, `Skip for now`, `Save property` | R5 |
| skipped | `Skip for now` | `onSave` with the state so far | R5 |
| saving, save failed | not drawn | MISSING: no mockup, no test; the parent owns them; render nothing | none |
| flag off, consent missing | not this card | the flow is never mounted | none |

**Decisions (settled, not questions):**

- **D1 Route:** `/portfolio/real-estate` (`paths.realEstate()`).
- **D6 Formatting:** the foundation formatters win over the drawing's text; accepted named differences, listed in your report.
- **D9 Modal and step 1:** the flow opens in the existing `Modal` (Modal wins over the drawn card). Step 1 also contains the PIN field (V7) because the API requires `pin`. Saving is wired by Claude through `onSave`; the later steps' extra fields (stamp duty, renovation, valuation date and source, rent, loan) are collected in component state and handed to `onSave` as the form state defines. The duplicate banner is a presentational component driven by the `possibleDuplicates` prop; `Yes, it is the same` calls `onUseExisting`.
- **D10 Source:** a select, as the mockup draws it.
- **D11 Sums:** `sumDecimalStrings` only for the total invested cost; every other auto field renders from props or stays empty, never computed client-side.
- **D12 Occupancy:** `Under construction` maps to `possession_status` in the form state.
- **Duplicate check timing, stamp-duty inputs, backend gaps:** none of these is yours: no network call is made by this card. The duplicate banner shows only the data the parent passes; `area_kind` and `buyer_kind` are the parent's business.

**Remaining MISSING (ask Claude in the report, do not invent):** where several owners are edited (the props carry one `member`); the source of the appreciation figure when an estimate exists; the stamp-duty rule sentence parameters; loading, saving and error wording.

## 7. Tokens

Map every value through `Docs/orchestration/gre-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (the tables below). Every frame is a centred column (`div.inner`: max-width 820 px, padding 22 px; V7 780 px) in a narrow frame, which is the plan's focus layout; inside the Modal the content width is the Modal's, so the grid is the drawn two-column `fgrid` (one-column behaviour for a narrow Modal is not drawn: keep the two columns, report if it breaks). The step bar is a row of three items joined by lines. Field = label above, input box below (an auto field has the green tint and the `auto` badge at the right), hint under the box in a smaller muted size. The owners panel and the `Today's value` panel are bordered cards with a small heading. R5 puts `Rent` and `Loan` in two equal columns (`two`). The bottom row is `justify-content: space-between` (`Back` left, `Continue` right); on step 1 only `Continue`, at the right. Banners (`banner i` blue info, `banner w` warning) are a single row: icon, text, optional action at the right. Read the exact sizes in the tables; map every inline pixel value to a live token through `gre-mockups/token-map.md` (the drawing's spacing and radius values that are not tokens are named differences, reported, not copied). Never use a literal colour.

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

Everything in a `Modal` is already covered by it: `role="dialog"`, `aria-modal`, a title through `title`, Escape closes, Tab and Shift+Tab are trapped, focus goes to the first control on open and back to the opener on close. **On every step change move focus to the dialog title** (use `titleRef`); the step bar items carry `aria-current="step"` on the current one and a done item says so in text (the tick is not the only signal). Every field is a native control (`input`, `select`) with a real `label` tied by `htmlFor` and `id`; the hint is tied with `aria-describedby`; a required field (the star) has `aria-required`. The type control and the locality control are keyboard operable (arrow keys move through options, Enter chooses); locality chips are buttons in a group named by `Locality`, the chosen one has `aria-pressed`. (No owner rows are built: decision D9.) `Use suggestion` is a button, never a silent fill: after it is pressed the new value is announced. `DuplicatePropertyBanner` is `role="alert"` and its two choices are buttons. An auto field is a read-only field with its badge text (`auto`), colour is never the only signal. An error is announced and tied to its field. Focus ring is `--ui-focus`; reduced motion removes the step transition; no keyboard trap other than the Modal's.

## 10. Red tests and fixtures

**Merged red tests (RT4, on `batch/gre`):** one file, `frontend/src/features/real-estate/AddPropertyFlow.test.tsx`, holding the six tests of this card: `four typed fields add flow (V7)`; `step 2 shows cost items, area unit hint, today's value block (R4)`; `step 3 skippable (R5)`; `"Worth about today?" appears for an old purchase (W5)`; `duplicate warning "Is this the same flat?" (W5)`; `stamp duty field empty with hint for an unseeded state (W5)`. **Read it first: it is the contract** (component names and props, test ids, strings, the form state objects `basics` and `costValue`). Fixtures: `fixtures/re_pin_lookup.json`, `re_estimate_preview.json`, `re_dashboard_family.json`, `re_property_valuation.json` (`property.invested` `8300000`, `property.current_value`, `property.as_of` are what the test passes as `investedCost` and `valuation`). Show the tests failing for the stated reason (a component is missing), build only the allowed files until they pass; you add no test and edit none. Watch: `getByLabelText` regexps must each match exactly one control (`/Source/`, `/Purchase price/`, `/PIN code/`): do not label two controls alike, and keep helper text out of `label` elements; `getByText` calls (`Rent`, `Loan`, `Yearly costs`, the step labels, `Today's value`) must match exactly one element.

## 11. Allowed and forbidden files

**Allowed to create** (only these), all under `frontend/src/features/real-estate/`: `AddPropertyFlow.tsx`, `PropertyBasicsStep.tsx`, `CostValueStep.tsx`, `IncomeLoanStep.tsx`, `DuplicatePropertyBanner.tsx`, `WorthAboutTodayField.tsx`, `AddPropertyFlow.props.ts` (the shared form-state and prop types), `realEstateAddCopy.ts` (local copy module, section 4), and one CSS module per component only if the repo's `<Component>.module.css` pattern is used (list any you add in the report). **Allowed to edit:** none.

**Forbidden (read and import only):** `backend/**`; `frontend/src/shell/**`; `frontend/src/features/assets-shared/**`; `frontend/src/features/real-estate/realEstateCopy.ts`, `realEstateCopy.test.ts`, `fixtures/**`, every `*.test.tsx`; `frontend/src/lib/**`; `frontend/src/components/**` (`Modal`, `InfoPopover`); `api.ts`, `types.ts`, `hooks.ts` (build none); the files of card A-R1 (`RealEstateDashboardPage`, `RealEstateTiles`, `PropertyCard`, `RealEstateGrowthChart`, `RealEstateEmptyState`) and of the later property-page cards; `package.json` and lockfiles; every existing screen. A file you need outside the list is reported, not edited.

## 12. Commands

Only `bash Docs/orchestration/wave-fe-check.sh ag-gre-r2 test src/features/real-estate/AddPropertyFlow.test.tsx`, then `bash Docs/orchestration/wave-fe-check.sh ag-gre-r2 types`, `bash Docs/orchestration/wave-fe-check.sh ag-gre-r2 lint src/features/real-estate`, and `bash Docs/orchestration/wave-fe-check.sh ag-gre-r2 build` at the end. **Do not pass the directory `src/features/real-estate` to the test command**: it would also run the other cards' tests, which stay red. No other command. They run in WSL on a mirror of your folder. You never run a git command that changes anything; read-only `git status`, `git diff`, `git log` are fine.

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
You are the front-end builder for Unifolio Gold and Real Estate (Antigravity), card A-R2, Add property. Folder to open: C:\Users\Dell\ag-gre-r2. Branch: ag/gre-r2. This is a NEW folder and project, cut from batch/gre. Read, in order: 1. Docs/orchestration/ui-common-rules-antigravity.md  2. Docs/orchestration/wave-common-rules.md  3. Docs/orchestration/2026-12-10-gre-common-rules.md  4. this packet, top to bottom (Docs/orchestration/2026-12-10-gre-a-r2-packet.md), then the red test file AddPropertyFlow.test.tsx of its section 10 (the contract) and the fixtures it imports. Show the tests failing, build only the allowed files in section 11 until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13, and nothing else. Build only the regions named in section 3. Every component is presentational and props-based: build no hook, no fetch, no API client, no router code (Claude wires them). The decisions in section 6 (D9 to D12 and the shared ones) are settled: do not re-ask them. Where a red test and the mockup or a decision disagree, the test wins: build what the test needs and list the disagreement in the report. Any other missing field, string or file (every item still marked MISSING): stop and report that item and finish the rest; do not invent it. Money is a decimal string end to end: never toFixed, Number or float arithmetic. No literal colours, sizes, radii or spacing: tokens only. Do not edit any file outside section 11. Never run a git command that changes anything. Do not touch backend/** or the shell.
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
