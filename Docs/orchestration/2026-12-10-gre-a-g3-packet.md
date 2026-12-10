# Antigravity packet A-G3: Physical gold step, locker list, quick capture, unit split row (G6, V2, V3, V4, W3)

**DRAFT** (10 Dec 2026). **Status: DRAFT until A-G2 is merged into `batch/gre`.** This card starts only after card A-G2 (`AddGoldFlow`, `GoldTypeStep`, `SgbStep`, `EtfStep`, `GoldPurchaseStep`, `GoldReviewStep`, `RoughEntryPrompt`) is merged, because the red test file `frontend/src/features/gold/PhysicalGoldStep.test.tsx` imports `RoughEntryPrompt` from `./RoughEntryPrompt`, which **A-G2 builds, not this card**. If `frontend/src/features/gold/RoughEntryPrompt.tsx` is missing in your folder, stop and report; do not create it. Gates (checked 10 Dec 2026 on `batch/gre`): (1) red tests merged (H-RT2: `PhysicalGoldStep.test.tsx`, `QuickCapture.test.tsx`, plus A-G2's `AddGoldFlow.test.tsx`); (2) fixtures merged in `frontend/src/features/gold/fixtures/` (`gold_holding_physical.json`, `gold_rough_prompt.json`, `gold_locker_rows.json`, `gold_split_row.json`; the last three are hand-made, shaped by the tests); (3) foundation merged (`formatGrams`, `formatRupees`, `formatDate`, `goldCopy.ts` with `todoCopy`, `StatusChip`, `SourceBadge`); (4) manifest built; (5) **wording**: the W3 wording (`Units adjusted for {ratio} split on {date}`, `Not right? Tell us`, banner text) sits in `goldCopy.todoCopy` and the mockup note 1 says it needs owner approval; the orchestrator handoff records the owner approving all W1 to W10 wording, but **Claude confirms before sending**. Before sending: Claude cuts `C:\Users\Dell\ag-gre-g3` from `batch/gre` after A-G2 is merged, copies the git-ignored `.png` and `.tree.json` files named in section 2 into it, and answers the open points in section 6.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-gre-g3`. Branch: `ag/gre-g3`. New folder and project. Cut from `batch/gre`.

## 1. Status and parent
Plan card A-G3 (`Docs/superpowers/plans/2026-12-10-gold-real-estate-frontend-packets-plan.md`, "Card A-G3" and the packet standard "Task FM-3"). Standing rules: `Docs/orchestration/ui-common-rules-antigravity.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-10-gre-common-rules.md` (this packet adds to them; the program file wins where they differ). The red tests are the contract: they fix component names, files, props, test ids and strings. **What this card creates (four components and one copy file):** `PhysicalGoldStep`, `LockerList`, `QuickCapture`, `UnitSplitRow` and `goldPhysicalCopy.ts`. **What this card imports and does not create (A-G2's):** `RoughEntryPrompt` (imported by `PhysicalGoldStep.test.tsx`, whose second test `rough-entry prompt asks "Is this part of your rough entry of about 175 g?" with Yes default (W2)` is therefore A-G2's to make green; it must already be green when you start). `AddGoldFlow` and its steps are A-G2's and never mounted by you. **Presentational only.** The tests pass props and callbacks; there is no route (the locker bulk save `POST /gold/holdings/bulk`, the quick capture and the rough-entry answer have **no merged route: MISSING**; `backend/app/api/gold.py` has only `POST /gold/holdings` and `PATCH /gold/holdings/{id}`). Hooks, fetching, mounting inside `AddGoldFlow` (the Details step for a physical holding), the post-import page that shows quick capture, and the holding detail page that hosts the Transactions table are Claude's wiring and are not built here. **Out of this card:** the flow chrome of G6 and V2 (the step indicator `Type, Details, Review`, the `Back` and `Save` buttons: these belong to `AddGoldFlow`), the shell, the holding header and tabs drawn in W3 (A-G4), the property half of V4, any backend file.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| G6 | 1 | `Docs/orchestration/gre-mockups/G6/01-jewellery-coins-bars-purity-defaults-by-form-the-honest-number-is-the-gold-conte.html` | `Docs/orchestration/gre-mockups/G6/01-jewellery-coins-bars-purity-defaults-by-form-the-honest-number-is-the-gold-conte.png` | `Docs/orchestration/gre-mockups/G6/01-jewellery-coins-bars-purity-defaults-by-form-the-honest-number-is-the-gold-conte.tree.json` |
| V2 | 1 | `Docs/orchestration/gre-mockups/V2/01-presets-and-standard-weights-make-the-name-form-and-purity-a-tap-three-honest-wa.html` | `Docs/orchestration/gre-mockups/V2/01-presets-and-standard-weights-make-the-name-form-and-purity-a-tap-three-honest-wa.png` | `Docs/orchestration/gre-mockups/V2/01-presets-and-standard-weights-make-the-name-form-and-purity-a-tap-three-honest-wa.tree.json` |
| V3 | 1 | `Docs/orchestration/gre-mockups/V3/01-a-table-entry-for-families-adding-many-pieces-defaults-copy-down-each-row-can-us.html` | `Docs/orchestration/gre-mockups/V3/01-a-table-entry-for-families-adding-many-pieces-defaults-copy-down-each-row-can-us.png` | `Docs/orchestration/gre-mockups/V3/01-a-table-entry-for-families-adding-many-pieces-defaults-copy-down-each-row-can-us.tree.json` |
| V4 | 1 | `Docs/orchestration/gre-mockups/V4/01-the-moment-the-mutual-funds-land-two-questions-complete-the-family-picture-rough.html` | `Docs/orchestration/gre-mockups/V4/01-the-moment-the-mutual-funds-land-two-questions-complete-the-family-picture-rough.png` | `Docs/orchestration/gre-mockups/V4/01-the-moment-the-mutual-funds-land-two-questions-complete-the-family-picture-rough.tree.json` |
| W3 | 1 | `Docs/orchestration/gre-mockups/W3/01-some-gold-etfs-change-their-unit-size-four-did-in-2026-we-detect-the-nav-break-a.html` | `Docs/orchestration/gre-mockups/W3/01-some-gold-etfs-change-their-unit-size-four-did-in-2026-we-detect-the-nav-break-a.png` | `Docs/orchestration/gre-mockups/W3/01-some-gold-etfs-change-their-unit-size-four-did-in-2026-we-detect-the-nav-break-a.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: no route of its own. G6 and V2 draw the Details step of the Add gold flow for physical gold (narrow 780 px focus layout; the flow mounts `PhysicalGoldStep`, Claude wires it). V3 draws the locker list (a table entry reached from the flow). V4 draws quick capture on the page that follows a statement import (narrow). W3 draws the ETF holding's Transactions tab (the gold holding page under `paths.gold()`, from the code's `paths.ts`; full frame) and `UnitSplitRow` is only the banner, the table and the adjusted row. **How each is mounted is not drawn: MISSING (Claude).** Build the content as components that fill the width they are given.. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY the four components below. **G6 and V2 both draw the physical-gold Details step and they disagree; V2 wins because the red test is written against V2** (section 6, conflict 1). Everything else in the five frames (shell, step indicator, Back/Save, the holding page header and tabs, the property half of V4, the V4 banner) is not built.

**(1) `PhysicalGoldStep`, from V2 (G6 is superseded), top to bottom:** label `What is it?` and a row of nine preset chips, in this order: `Necklace`, `Chain`, `Bangles`, `Ring`, `Earrings`, `Mangalsutra`, `Coin`, `Bar`, `Other` (real `button`s with `aria-pressed`). Then a two-column grid: left field `Gold weight (grams) *` with the hint `With stones? Enter the gold weight only.`; right field `Purity` with four chips `24K`, `22K`, `18K`, `14K` (`aria-pressed`; the pressed one is `value.purity_code` upper-cased) and the hint `22K is the default for jewellery`. Second grid row: `Owner` (a select of `members`, value `value.member_id`) and `Name` (a text input showing `value.name`). Then the heading `What did it cost?` and **three tiles in a row**: `I know what I paid` / `Date and the bill amount. Price per gram is calculated.`, `Estimate it for me` / `Just the year. We use our gold rate then, plus typical making charges.`, `Gift or inheritance` / `The year you received it. Returns start from then.`. The tile matching `value.cost_basis_kind` is selected (`purchase`, `estimated_from_rate`, `gift_or_inheritance`). When the estimate tile is selected, a field `Bought around` (a year, hint `Month or year is enough`) is drawn below. Last, a green info line: `Fine gold` **54.96 g** `· value today` **₹8,51,880**, and for the estimate option the sentence `Returns will say "based on estimated cost".`. The fine grams and the value come from the `preview` prop (the server computed them): **never multiply 60 by 0.916 on the client**. The drawn `Estimated cost ≈ ₹1,63,100 auto` field and its formula line are **not built**: the `preview` payload has no estimated-cost field (MISSING, section 6). Coins and bars: mockup note 1 says the weight field is replaced by the weight chips `1, 2, 5, 8, 10, 20, 50, 100 g`; this is in a note only, never drawn: build it only when `value.form` is `coin` or `bar` (chips in the same chip style, labels `{n} g`, selecting one calls `onChange` with `gross_weight_g` set to the number as a string) and report it as undrawn.

**(2) `LockerList`, from V3:** title `Add several pieces`, hint `Type one row per piece. Leave cost blank to estimate it later.`, then a table with columns `Piece`, `Owner`, `Grams`, `Purity`, `Cost`, `Value today`. One body row per piece: an editable text input (name), an owner select, an editable grams input, a purity select (`24K`, `22K`, `18K`, `14K`), the cost cell, and the value as text. The cost cell is **read-only text** derived from the piece: `Estimated · 2015` (`estimated_from_rate`), `Gift · 1998` (`gift_or_inheritance`), `₹1,34,000 · 2018` (`purchase`: `formatRupees(amount)` then the year), `Add later` (`unknown`). Below the rows: `+ Add a row`. Totals row (`gd-locker-total`): `4 pieces`, `144 g` (`formatGrams(totals.gross_grams)`), `₹20,96,592` (`formatRupees(totals.value)`). Footer: `Cancel` and the green `Save 4 pieces`. Per-row cost **editing** (each row can use any of the three cost paths) is not drawn: MISSING, section 6.

**(3) `QuickCapture`, from V4, gold half only:** heading `Two quick questions for a full picture` and hint `Rough is fine. You can add the details any time.`; one panel with the question `About how much gold does the family have?` and the muted `jewellery, coins, bars`; the chip row `None`, `Under 50 g`, `50–100 g`, `100–250 g`, `250–500 g`, `500 g+`, `Type a number` (en dash U+2013 in the three ranges); below it the hint line (`gd-capture-preview`) `Saved as about 175 g of 22K gold · Rough` once a chip is chosen; footer `Skip for now` (left) and the green `Add to my net worth` (right). **The eight weight chips `1 g, 2 g, 5 g, 8 g, 10 g, 20 g, 50 g, 100 g` are required by the red test and by the plan but are not drawn in V4** (section 6, conflict 4): build them as a second chip row directly under the band row, same chip style, labels `{n} g`. The drawn property question, its table, the green banner `Your mutual funds are in: ₹2.00 Cr across 2 members.` and `+ Add another` are **not built** (no prop carries the amounts; the property half has no test).

**(4) `UnitSplitRow`, from W3:** the info banner, then the Transactions table. Banner: the text of `data.banner`, in `data-testid="gd-split-banner"`, with the action `Not right? Tell us` (a real `button`, calls `onReport`). Table (accessible name `Transactions`, columns `Date`, `What`, `Units`, `Price`, `Amount`): one row per `data.rows` entry. A plain row: date (`formatDate`), the label, units, price, amount. **The adjusted row** (`data-testid="gd-split-row"`, a `tr`, class list containing exactly `bg-[var(--info-bg)]`): date, the label `Units adjusted for 10:1 split on 6 Feb` with the muted second line `added by Unifolio, not by you` (both from the row's `label` and `note`), units `+36,000`, and an en dash in each of the price and amount cells (the last two cells). Last row `Total`: units `40,000`, `₹6.65 avg`, amount `₹2,65,800` (from `total_units`, `average_price`, `total_amount`).

### G6 state 1

```text
Strings:
✓
Type
2
Details
3
Purchase
Name *
22K necklace set
Free text, for example “Wedding necklace set”
Form *
Jewellery
Coin
Bar
Gross weight (grams) *
60
With stones? Enter the gold weight only.
Purity *
24K · 1.000
22K · 0.916
18K · 0.750
14K · 0.585
Default 22K for jewellery, 24K for coins and bars
Making charges
Optional
For information. Never added back to value.
Hallmark ID (HUID)
Optional
Fine gold: 60 g × 0.916 =
54.96 g
. Valued on gold content at the Unifolio gold rate for 999.
Back
Continue

Elements:
div.mock.narrow |
div.chrome |
span |
div.inner | padding:22px; max-width:760px; margin:0 auto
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
div.h |
div.field |
label |
div.chips |
span.on |
span |
span |
div.field |
label |
div.in |
span |
div.h |
div.field |
label |
div.chips |
span |
span.on |
span |
span |
div.h |
div.field |
label |
div.in.ph |
span |
div.h |
div.field |
label |
div.in.ph |
span |
div.banner.g | margin-top:14px
span |
b |
div | display:flex; justify-content:space-between; margin-top:14px
span.mb |
span.mb.g |

Notes:
1. Purity list and factors live in app_settings (configurable, as the PDF asks).
2. Always manual. HUID lookup to pre-fill purity is a later idea.
```

### V2 state 1

```text
Strings:
✓
Type
2
Details
3
Review
What is it?
Necklace
Chain
Bangles
Ring
Earrings
Mangalsutra
Coin
Bar
Other
Gold weight (grams) *
60
With stones? Enter the gold weight only.
Purity
24K
22K
18K
14K
22K is the default for jewellery
Owner
Mrs X
▾
Name
22K necklace
auto
What did it cost?
I know what I paid
Date and the bill amount. Price per gram is calculated.
Estimate it for me
Just the year. We use our gold rate then, plus typical making charges.
Gift or inheritance
The year you received it. Returns start from then.
Bought around
2015
▾
Month or year is enough
Estimated cost
≈ ₹1,63,100
auto
54.96 g fine × ₹2,650 / g (our 999 rate, Oct 2015, illustrative) × 1.12 making
Fine gold
54.96 g
· value today
₹8,51,880
. Returns will say "based on estimated cost".
Back
Save

Elements:
div.mock.narrow |
div.chrome |
span |
div.inner | padding:22px; max-width:780px; margin:0 auto
div.steps |
div.st.done |
i |
div.st.on |
i |
div.st |
i |
div.field |
label |
div.chips |
span.on |
span |
span |
span |
span |
span |
span |
span |
span |
div.fgrid | margin-top:12px
div.field |
label |
div.in |
span |
div.h |
div.field |
label |
div.chips |
span |
span.on |
span |
span |
div.h |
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
h5 | font:700 15px var(--font-head); color:var(--text); margin:18px 0 8px
div.tilepick | grid-template-columns:repeat(3,minmax(0,1fr))
div |
b |
span |
div.on |
b |
span |
div |
b |
span |
div.fgrid | margin-top:12px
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
div.banner.g | margin-top:14px
span |
b |
b |
div | display:flex; justify-content:space-between; margin-top:16px
span.mb |
span.mb.g |

Notes:
1. Three typed values: the preset tap, the weight, and the year. Coins and bars show weight chips (1, 2, 5, 8, 10, 20, 50, 100 g) instead of a weight field.
2. Default making % per form lives in app_settings (jewellery 12, coin 3, bar 1).
3. The estimate is a cash flow with is_estimate = true; the card shows an "Estimated cost" chip.
```

### V3 state 1

```text
Strings:
Add several pieces
Type one row per piece. Leave cost blank to estimate it later.
Piece
Owner
Grams
Purity
Cost
Value today
Necklace
Mrs X
60
22K
Estimated · 2015
₹8,51,880
Bangles (pair)
Mrs X
32
22K
Gift · 1998
₹4,54,336
Coins
Mr X
40
24K
₹1,34,000 · 2018
₹6,20,000
Chain
Mr X
12
22K
Add later
₹1,70,376
+ Add a row
4 pieces
144 g
₹20,96,592
Cancel
Save 4 pieces

Elements:
div.mock |
div.chrome |
span |
div.inner | padding: 22px; max-width: 780px; margin: 0px auto; zoom: 0.945283
h5 | font:700 18px var(--font-head); color:var(--text); margin:0 0 4px
div.hint | margin-bottom:12px
table.mt |
thead |
tr |
th |
th |
th | text-align:right
th |
th |
th | text-align:right
tbody |
tr |
td |
b |
td.m |
td | text-align:right
td |
td |
span.badge |
td | text-align:right
tr |
td |
b |
td.m |
td | text-align:right
td |
td |
span.badge |
td | text-align:right
tr |
td |
b |
td.m |
td | text-align:right
td |
td |
span.badge.ok |
td | text-align:right
tr |
td |
b |
td.m |
td | text-align:right
td |
td |
span.m |
td | text-align:right
tr |
td.m |
tr.tot |
td |
td | text-align:right
td | text-align:right
div | display:flex; justify-content:space-between; margin-top:16px
span.mb |
span.mb.g |

Notes:
1. Calls POST /gold/holdings/bulk. Owner and purity copy down from the row above.
2. "Add later" rows save with cost basis "unknown": value shows, return and XIRR show "–" until a cost is added.
```

### V4 state 1

```text
Strings:
Your mutual funds are in:
₹2.00 Cr
across 2 members.
Two quick questions for a full picture
Rough is fine. You can add the details any time.
About how much gold does the family have?
jewellery, coins, bars
None
Under 50 g
50–100 g
100–250 g
250–500 g
500 g+
Type a number
Saved as about 175 g of 22K gold ≈ ₹24.8 L · Rough
Does the family own property?
Flat
Pune · 411045
about ₹1.35 Cr
Plot
Lonavala
about ₹1.75 Cr
+ Add another
Skip for now
Add to my net worth

Elements:
div.mock.narrow |
div.chrome |
span |
div.inner | padding:22px; max-width:780px; margin:0 auto
div.banner.g |
span |
b |
h5 | font:700 20px var(--font-head); color:var(--text); margin:16px 0 4px
div.hint | margin-bottom:14px
div.panel |
h6 |
span.hint |
div.chips |
span |
span |
span |
span.on |
span |
span |
span |
div.hint | margin-top:8px
div.panel | margin-top:12px
h6 |
table.mt |
tbody |
tr |
td |
b |
td |
td | text-align:right
tr |
td |
b |
td |
td | text-align:right
tr |
td.m |
div | display:flex; justify-content:space-between; margin-top:16px
span.mb |
span.mb.g |

Notes:
1. Owner decision N1: do rough entries count in net worth? Recommended yes, with a footnote "includes 3 rough entries".
2. Each rough row becomes a holding with entry_precision = rough; refining replaces it, never duplicates it.
```

### W3 state 1

```text
Strings:
Back
Investments
Mutual Funds
Equity
Soon
Debt
Soon
Gold
Live
Real Estate
Others
Soon
Profile
Help
Ask Mira
Add data
Family combined ▾
Gold › Gold ETF
Groww Gold ETF
Mr X · Demat
Units adjusted
Add purchase
Record sale
Overview
Transactions
Price history
Groww Gold ETF changed its unit size 10 for 1 on 6 Feb 2026.
We adjusted the units you typed so your value stays right. Your invested amount did not change.
Not right? Tell us
Date
What
Units
Price
Amount
14 Mar 2024
Purchase
1,500
₹58.20
₹87,300
02 Jan 2025
Purchase
2,500
₹71.40
₹1,78,500
06 Feb 2026
Units adjusted for 10:1 split on 6 Feb
added by Unifolio, not by you
+36,000
–
–
Total
40,000
₹6.65 avg
₹2,65,800

Elements:
div.mock |
div.chrome |
span |
div.inner | zoom: 0.945283
div.app |
aside.side |
div.nv.back |
span |
div.nv | color:var(--text); font-weight:700
span |
div.nv |
span |
div.nv.dis |
span |
span.soon |
div.nv.dis |
span |
span.soon |
div.nv.on |
span |
span.new |
div.nv |
span |
div.nv.dis |
span |
span.soon |
div.nv |
span |
div.nv |
span |
div.main |
div.topbar |
span.ask |
span.mb.sm |
span.sel |
div.bar |
div |
div.hint |
h5 |
div.sub |
div | display:flex; gap:6px; align-items:center
span.badge.i |
span.mb |
span.mb |
div.tabsm |
span |
span.on |
span |
div.banner.i |
span |
b |
span.x |
div.panel |
table.mt |
thead |
tr |
th |
th |
th | text-align:right
th | text-align:right
th | text-align:right
tbody |
tr |
td |
td |
td | text-align:right
td | text-align:right
td | text-align:right
tr |
td |
td |
td | text-align:right
td | text-align:right
td | text-align:right
tr | background:var(--info-soft)
td |
td |
b |
div.hint |
td | text-align:right
b |
td | text-align:right
td | text-align:right
tr.tot |
td |
td | text-align:right
td | text-align:right
td | text-align:right

Notes:
1. Detector proposes at a 3x NAV break; the owner confirms in the admin site; only then are typed units rescaled (scheme_corporate_actions). Units from a statement import are already right and untouched. New wording, needs owner approval before any packet.
2. Without this a typed ETF would show a 90 to 99% loss after a split (GR-37).
3. Illustrative fund and figures.
```

## 4. Every string, verbatim

**Rule (the owner's, 10 Dec): only strings drawn in these five mockups may be used, verbatim, through keys. A string you need that is not listed below is reported under "strings flagged NEW" and left out of the code.** Names, numbers and dates drawn in the mockups are illustrative: they come from props or the payload, never from copy. The adjusted-row label, its note and the banner come from `data` (the payload), not from copy.

**Already keyed and reused (exact text, read-only):** `goldCopy.todoCopy.splitHelp` (`Not right? Tell us`; **the button name is this key**), `goldCopy.todoCopy.unitSplit` (`Units adjusted for {ratio} split on {date}`: the test builds the expected row text from it; the component renders the payload's own `label`, identical text for the fixture), `goldCopy.todoCopy.roughPrompt` and `extraGold` (A-G2's).

**NEW copy keys, in ONE new file `frontend/src/features/gold/goldPhysicalCopy.ts`, exporting `export const goldPhysicalCopy = { ... } as const;`, exactly these keys and text (mockup in brackets; nothing else goes in the file):**
- `physical.whatIsIt`: `What is it?` [V2]
- `physical.presets`: `["Necklace", "Chain", "Bangles", "Ring", "Earrings", "Mangalsutra", "Coin", "Bar", "Other"]` [V2]
- `physical.weight`: `Gold weight (grams) *` [V2]; `physical.weightHint`: `With stones? Enter the gold weight only.` [V2]
- `physical.purity`: `Purity` [V2]; `physical.purityChips`: `["24K", "22K", "18K", "14K"]` [V2]; `physical.purityHint`: `22K is the default for jewellery` [V2]
- `physical.owner`: `Owner` [V2]; `physical.name`: `Name` [V2]
- `physical.costTitle`: `What did it cost?` [V2]
- `physical.costOptions`: three objects `{ title, hint }`: `I know what I paid` / `Date and the bill amount. Price per gram is calculated.`; `Estimate it for me` / `Just the year. We use our gold rate then, plus typical making charges.`; `Gift or inheritance` / `The year you received it. Returns start from then.` [V2]
- `physical.boughtAround`: `Bought around` [V2]; `physical.boughtHint`: `Month or year is enough` [V2]
- `physical.fineGold`: `Fine gold` [V2]; `physical.valueToday`: `· value today` [V2]; `physical.estimateNote`: `Returns will say "based on estimated cost".` [V2] (straight quotes as drawn)
- `locker.title`: `Add several pieces` [V3]; `locker.hint`: `Type one row per piece. Leave cost blank to estimate it later.` [V3]
- `locker.columns`: `["Piece", "Owner", "Grams", "Purity", "Cost", "Value today"]` [V3]
- `locker.estimated`: `Estimated · {year}`; `locker.gift`: `Gift · {year}`; `locker.paid`: `{amount} · {year}`; `locker.addLater`: `Add later` [V3]
- `locker.addRow`: `+ Add a row`; `locker.pieces`: `{count} pieces`; `locker.cancel`: `Cancel`; `locker.save`: `Save {count} pieces` [V3]
- `capture.heading`: `Two quick questions for a full picture` [V4]; `capture.hint`: `Rough is fine. You can add the details any time.` [V4]; `capture.question`: `About how much gold does the family have?` [V4]; `capture.kinds`: `jewellery, coins, bars` [V4]
- `capture.none`: `None`; `capture.bands`: `["Under 50 g", "50–100 g", "100–250 g", "250–500 g", "500 g+"]` (en dashes); `capture.typeNumber`: `Type a number` [V4]; `capture.gramsChip`: `{n} g` [V4, from the unit]
- `capture.saved`: `Saved as about {grams} g of 22K gold · Rough` [V4; the drawn `≈ ₹24.8 L` is left out, section 6]; `capture.skip`: `Skip for now`; `capture.add`: `Add to my net worth` [V4]
- `split.tableName`: `Transactions` [W3, the tab name, used as the table's accessible name]; `split.columns`: `["Date", "What", "Units", "Price", "Amount"]`; `split.total`: `Total`; `split.avg`: `avg` [W3]; `split.noValue`: one en dash, U+2013 [W3]

**Band keys (not copy; API values the test pins):** `Under 50 g` to `Under 50 g`, `50–100 g` to `50 to 100 g`, `100–250 g` to `100 to 250 g`, `250–500 g` to `250 to 500 g`, `500 g+` to `500 g+`. The drawn label (en dash) is shown; the callback receives the backend key (`backend/app/services/gold/quick_capture.py::BANDS`). Keep the mapping as a typed constant in `QuickCapture.tsx`. The preview grams per band are the backend's: 25, 75, 175, 375, 600 (same file), also a constant (the test pins only `600 g` for `500 g+`).

**Drawn but NOT built (do not add keys):** V2's `Estimated cost`, `auto`, the formula line; G6's `Name *`, `Form`, `Gross weight (grams) *`, `Making charges`, `Optional`, `Hallmark ID (HUID)`, `24K · 1.000` style factor labels; V4's property block, banner and `+ Add another`; W3's page header, `Units adjusted` badge, `Add purchase`, `Record sale`, `Overview`, `Price history`; the step indicator, `Back`, `Continue`; the mockup annotations (team notes, never UI).

## 5. DOM, test ids, buttons, roles

**Files, export names and props (fixed by the red tests; invent no other prop; `M` is `{ id: string; name: string }`):**

| File | Export | Props (from the test's render) |
|---|---|---|
| `features/gold/PhysicalGoldStep.tsx` | `PhysicalGoldStep` | `value` (a locker piece: `{ member_id, name, gross_weight_g, purity_code: "24k" or "22k" or "18k" or "14k", form, cost_basis_kind: "purchase" or "estimated_from_rate" or "gift_or_inheritance" or "unknown", acquired_on: string or null, acquired_on_precision, amount: string or null }`), `members: M[]`, `preview` (shape of `gold_holding_physical.json`: `holding.fine_grams`, `holding.value`, `gross_weight_g`), `onChange(next: piece)` |
| `features/gold/LockerList.tsx` | `LockerList` | `pieces: piece[]`, `members: M[]`, `values: string[]` (one per piece, same order), `totals: { gross_grams: string; value: string }`, `onChange(next: piece[])`, `onSave(pieces: piece[])`, `onCancel()` |
| `features/gold/QuickCapture.tsx` | `QuickCapture` | `memberId: string`, `onSubmit({ member_id: string; grams: string })`, `onSkip()` |
| `features/gold/UnitSplitRow.tsx` | `UnitSplitRow` | `data` (shape of `gold_split_row.json`: `banner`, `rows[]` of `{ date, label, units, price, amount, note? }`, `total_units`, `average_price`, `total_amount`), `onReport()` |
| `features/gold/goldPhysicalCopy.ts` | `goldPhysicalCopy` | none |

Declare the types yourself (list any `.props.ts` you add). Decimals are strings: never `Number`, `parseFloat`, `toFixed`.

**Test ids:** `gd-physical-fine-grams`, `gd-physical-value`, `gd-locker-piece` (each body row), `gd-locker-total`, `gd-capture-preview`, `gd-split-row`, `gd-split-banner`. Add no other `data-testid`.

**Gotchas the tests force (read each against the test file):**
1. **Tiles and chips are `button`s whose accessible name is exactly the title.** `getByRole("button", { name: "I know what I paid", exact: true })` fails if the description sits inside the button's name. Put the title and the description in separate elements with ids and use `aria-labelledby` (title) and `aria-describedby` (description) on the button.
2. `getByLabelText(/Gold weight/)` must find the weight input and `toHaveValue("60")` expects a **string**: use `type="text"` with `inputMode="decimal"`, **not** `type="number"` (it would return the number 60 and fail). Tie label and input with `htmlFor` and `useId`.
3. Purity chips are named `24K` to `14K` with no factor; clicking `18K` calls `onChange` with `purity_code: "18k"` (the API code, lower case). The three cost tiles call `onChange` with `cost_basis_kind` `purchase`, `estimated_from_rate`, `gift_or_inheritance`. Always call `onChange` with the whole piece (`{ ...value, change }`). The test asserts with `expect.objectContaining`, so extra keys are fine.
4. Preset chips: each of the nine names must match exactly one button on screen. What a preset sets (name, form, default purity) is **not specified anywhere: MISSING** (the notes only say `22K default for jewellery`, making percentages live in settings). Until Claude answers: a preset click calls `onChange` with `name` set to the preset label and nothing else changed; it is pressed when `value.name` equals the label.
5. `gd-physical-fine-grams` must contain `formatGrams(preview.holding.fine_grams)` (`54.96 g`); `gd-physical-value` must contain `formatRupees(preview.holding.value)` (`₹8,51,880`). Two small elements, one value each.
6. `LockerList`: role `table`; the six column headers are exact (`getByRole("columnheader", { name })`). Each body row has `data-testid="gd-locker-piece"`; `within(row).getByDisplayValue(piece.name)` and `getByDisplayValue(piece.gross_weight_g)` must each find exactly one element, so no other control in the row may display the same text. The value cell text is `formatRupees(values[index])`. Row 4 contains `Add later`. `onSave` is called **once with the `pieces` prop itself** (deep equality; add no `item_preset` or `held_in`, do not reorder). The save button is named `Save 4 pieces` (template `Save {count} pieces`, count `pieces.length`); the one-piece wording is not drawn (MISSING, report).
7. `+ Add a row`: appends a piece through `onChange(next)` (owner and purity copied from the row above, V3 note 1; name and grams empty; `cost_basis_kind: "unknown"`, `amount: null`, `acquired_on: null`, `acquired_on_precision: "year"`, `form: "jewellery"`). A row with no `values[index]` shows an empty value cell. No test covers it.
8. `QuickCapture`: every chip is a `button` with `aria-pressed`; one selection at a time across both rows; `Add to my net worth` always exists. Submit calls `onSubmit({ member_id: memberId, grams })`, `grams` being the digit string for a weight chip (`"1"` to `"100"`) and the **backend key** for a band (`"50 to 100 g"`, not the drawn label). The test clicks a chip, submits, then clicks the next chip: selection must be replaceable and submit must keep working. After `500 g+`, `gd-capture-preview` contains `600 g`. `None` and `Type a number` exist as buttons; their behaviour is not tested or drawn (MISSING): make them pressable only.
9. `UnitSplitRow`: `getByRole("table", { name: "Transactions" })` (use `aria-label` from `split.tableName`); `getAllByText("Purchase")` inside it must have length 2 (the two plain rows' `label`). The adjusted row's last two cells are exactly the en dash. The row text must contain `+36,000`: render the sign `+` then `formatIndianInteger(BigInt(digits))` from `lib/format.ts` (units are counts, not money); plain rows' units use the same grouping. The row's class list contains the literal `bg-[var(--info-bg)]`.
10. Dates: `formatDate(iso)` gives `14 Mar 2024`, `02 Jan 2025`, `06 Feb 2026` as drawn. Price and average: use `formatRupees` (the foundation), which shows `₹58`, `₹71`, `₹7`, **not** the drawn `₹58.20`, `₹71.40`, `₹6.65`: a named difference, report it (section 6, conflict 5).

## 6. States table

| State | Trigger | What shows | Reference |
|---|---|---|---|
| physical step, jewellery, estimate | `value` = `locker.pieces[0]` (`estimated_from_rate`, `22k`) | presets, weight field, purity, owner, name, estimate tile selected, `Bought around`, fine gold line with `estimateNote` | V2 |
| physical step, purchase or gift selected | `cost_basis_kind` `purchase` or `gift_or_inheritance` | tile selected; **fields for those two options (date and bill amount; year received) are not drawn: MISSING** | none |
| physical step, coin or bar | `value.form` coin or bar | weight chips instead of the weight field (note 1, undrawn) | V2 note 1 |
| physical step, no preview | `preview` fields absent | **MISSING: not drawn**; render nothing for the fine gold line | none |
| locker list, four pieces | `gold_locker_rows.json` | as V3; `Save 4 pieces` | V3 |
| locker list, loading, error, empty, one piece | **MISSING: not drawn** | the page that mounts it decides | none |
| quick capture, nothing chosen | initial | no preview line; `Add to my net worth` present (its enabled state with nothing chosen: MISSING) | V4 |
| quick capture, a chip chosen | click | chip pressed, preview line, submit calls `onSubmit` | V4 |
| quick capture, family already has a rough entry | backend refuses (`Refine the existing rough entry first`) | **MISSING: not drawn, no prop** | none |
| split row, ready | `gold_split_row.json` | banner, three data rows, total | W3 |
| split row, no adjusted row | `rows` without a note | plain table (MISSING: not drawn) | none |

**Open points for Claude (conflicts and MISSING). Antigravity reports, never decides:**
1. **G6 versus V2.** G6 draws `Name *`, `Form` (Jewellery, Coin, Bar), `Gross weight (grams) *`, purity chips with factors (`24K · 1.000`), `Making charges`, `Hallmark ID (HUID)`; V2 draws presets, `Gold weight (grams) *`, plain purity chips, `Owner`, `Name`, three cost tiles. The red test is written against V2 (`Gold weight` label, `24K` exact names, three cost options). V2 is built; G6 is a named difference. Is G6 retired in the plan page?
2. **Preset to form and purity mapping** (item 4 of section 5) and the `Other` preset: MISSING.
3. **Fields behind `I know what I paid` and `Gift or inheritance`**, the per-row cost editor of V3, the `Estimated cost` preview field of V2 (no payload field), the `Bought around` option list (build a text input for the year, writing `acquired_on` as `YYYY-01-01` with `acquired_on_precision: "year"` as the fixtures do; report): MISSING.
4. **V4 weight chips.** The test and the plan require `1 g` to `100 g` chips, V4 draws only the bands. Placement (second row under the bands) is a Claude decision to confirm.
5. **Band label versus key**: the mockup says `50–100 g`, the backend key is `50 to 100 g`; the label comes from the mockup, the key goes to the callback (the test fixes both). **Preview text**: the mockup says `22K gold ≈ ₹24.8 L`; the backend stores the rough entry as **fine grams** (`quick_capture.py` writes `fine_weight_g`), so `22K` may be wrong, and the rupee amount has no source (MISSING: no prop, no payload). The packet renders `Saved as about {grams} g of 22K gold · Rough` as drawn minus the rupee part: Claude decides the final wording. **Formatters**: `formatRupees` drops paise, the drawing shows `₹58.20` and `₹6.65`: the foundation wins; a two-decimal formatter would be a new foundation change.
6. **Wiring**: the bulk save route, the quick-capture route, the property half of V4, the page that hosts the Transactions table, and the answer to what `onReport` opens: MISSING (Claude).

## 7. Tokens

Map every value through `Docs/orchestration/gre-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (the tables below the generated sections). V2, G6 and V4 are narrow frames (`div.inner`, `max-width 780px` or 760 px, `padding 22px`, centred); V3 and W3 are full frames. They use the plan's `.panel`, `.chips`, `.field`, `.fgrid`, `.tilepick` classes: use the tables for sizes and the token map for roles. Readable from the markup: the V2 cost tiles are a 3-column grid (`repeat(3, minmax(0,1fr))`), the selected tile has the `on` treatment (hue border and soft hue background); the field grid is two columns with `margin-top: 12px`; the heading `What did it cost?` is `font: 700 15px var(--font-head)` with `margin: 18px 0 8px`; the fine gold line is the green banner (`banner g`) with `margin-top: 14px`; footer buttons use `space-between`. V3's table is `table.mt` in a panel and its totals row is the last row. V4: `h5` is `font: 700 20px var(--font-head)` with `margin: 16px 0 4px`, the hint has `margin-bottom: 14px`, the preview hint `margin-top: 8px`, the footer `margin-top: 16px`. W3: banner above a `table.mt`; the adjusted row carries the blue info tint and a muted second line. Radius 18 px, 10 px, 11 px and 14 px have no token (tokens are 8, 12 and 20 px): named fidelity differences, do not add a token. Paddings of 5, 9, 11 and 22 px are named differences; use `--space-*` where equal (4, 8, 12, 16, 24). The primary green button is the repo's existing green primary button (`components/Button.tsx` or `components/ui/button.tsx`, whichever the shipped A-R1 and A-X1 cards use; MISSING: Claude names it before sending); never write its gradient as hex. Plan colours map as in `token-map.md` (`--accent` is `--pos`, `--accent-ink` is `--pos-text`, `--info` has no exact live tint: use `--info-bg` and report).

### G6 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 693 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 147 | 1408 | 553 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 340 | 189 | 760 | 510 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| fgrid | 362 | 257 | 716 | 315 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 716 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 148 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 362 | 361 | 348 | 108 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 361 | 348 | 108 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| banner g | 362 | 586 | 716 | 44 | 13px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 14px |
| field | 362 | 257 | 348 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 257 | 348 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 362 | 486 | 348 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 486 | 348 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chips | 730 | 381 | 348 | 64 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| steps | 362 | 211 | 716 | 24 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| in    | 362 | 277 | 348 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 362 | 381 | 348 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in  ph  | 362 | 506 | 348 | 42 | 13.5px 400 | rgb(155, 155, 155) | rgb(255, 255, 255) | 12px |
| in  ph  | 730 | 506 | 348 | 42 | 13.5px 400 | rgb(155, 155, 155) | rgb(255, 255, 255) | 12px |
| mocknote | 16 | 108 | 625 | 23 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| chips | 730 | 277 | 348 | 29 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| h | 362 | 325 | 348 | 17 | 11.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| h | 362 | 429 | 348 | 17 | 11.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| h | 730 | 451 | 348 | 17 | 11.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| h | 362 | 555 | 348 | 17 | 11.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mb g | 992 | 645 | 86 | 32 | 12.5px 700 | rgb(255, 255, 255) | rgba(0, 0, 0, 0) | 11px |
| on | 825 | 381 | 88 | 29 | 12.5px 600 | rgb(252, 252, 252) | rgb(17, 17, 17) | 999px |

### V2 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 930 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 171 | 1408 | 724 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 330 | 213 | 780 | 681 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 911 | 1408 | 92 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| fgrid | 352 | 341 | 736 | 166 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| fgrid | 352 | 664 | 736 | 103 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| tilepick | 352 | 553 | 736 | 98 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 352 | 664 | 358 | 103 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 664 | 358 | 103 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 352 | 281 | 736 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| banner g | 352 | 780 | 736 | 44 | 13px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 14px |
| field | 352 | 341 | 358 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 341 | 358 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| on | 601 | 553 | 237 | 98 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 16px |
| field | 352 | 445 | 358 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 445 | 358 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chips | 352 | 301 | 736 | 29 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| steps | 352 | 235 | 736 | 24 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| in    | 352 | 361 | 358 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 352 | 465 | 358 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in auto   | 730 | 465 | 358 | 42 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| in    | 352 | 684 | 358 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in auto   | 730 | 684 | 358 | 42 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| h | 730 | 732 | 358 | 34 | 11.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| chips | 730 | 361 | 358 | 29 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |

### V3 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 647 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 171 | 1408 | 463 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 351 | 213 | 737 | 420 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mt | 372 | 287 | 696 | 278 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 649 | 1408 | 70 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| tot | 372 | 523 | 696 | 42 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 372 | 259 | 696 | 16 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m | 372 | 480 | 188 | 43 | 13.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m | 560 | 307 | 78 | 43 | 13.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m | 560 | 350 | 78 | 43 | 13.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m | 560 | 394 | 78 | 43 | 13.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mb g | 960 | 580 | 108 | 31 | 12.5px 700 | rgb(255, 255, 255) | rgba(0, 0, 0, 0) | 11px |
| m | 560 | 437 | 78 | 43 | 13.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mb | 372 | 580 | 69 | 31 | 12.5px 700 | rgb(17, 17, 17) | rgb(255, 255, 255) | 11px |
| badge | 800 | 322 | 97 | 17 | 10.5px 700 | rgb(113, 113, 113) | rgb(245, 245, 245) | 999px |
| badge ok | 800 | 409 | 94 | 17 | 10.5px 700 | rgb(21, 128, 61) | rgb(234, 251, 240) | 999px |
| badge | 800 | 365 | 67 | 17 | 10.5px 700 | rgb(113, 113, 113) | rgb(245, 245, 245) | 999px |
| id | 16 | 74 | 40 | 24 | 12px 500 | rgb(217, 119, 6) | rgb(254, 243, 226) | 99px |
| m | 800 | 450 | 52 | 17 | 13.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |

### V4 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 776 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 171 | 1408 | 592 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 330 | 213 | 780 | 549 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 352 | 490 | 736 | 202 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mock-annot | 16 | 779 | 1408 | 70 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mt | 373 | 538 | 694 | 135 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 352 | 356 | 736 | 122 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| banner g | 352 | 235 | 736 | 44 | 13px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 14px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| chips | 373 | 405 | 694 | 29 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| m | 373 | 628 | 288 | 45 | 13.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 352 | 325 | 736 | 17 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 373 | 442 | 694 | 17 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mb g | 935 | 708 | 153 | 32 | 12.5px 700 | rgb(255, 255, 255) | rgba(0, 0, 0, 0) | 11px |
| mb | 352 | 708 | 107 | 32 | 12.5px 700 | rgb(17, 17, 17) | rgb(255, 255, 255) | 11px |
| on | 618 | 405 | 85 | 29 | 12.5px 600 | rgb(252, 252, 252) | rgb(17, 17, 17) | 999px |
| hint | 952 | 375 | 115 | 17 | 12px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| id | 16 | 74 | 41 | 24 | 12px 500 | rgb(217, 119, 6) | rgb(254, 243, 226) | 99px |

### W3 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 886 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 194 | 1408 | 612 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 236 | 1002 | 569 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 236 | 1002 | 569 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 236 | 802 | 569 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 822 | 1408 | 136 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 535 | 752 | 243 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mt | 262 | 553 | 713 | 207 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| side | 17 | 236 | 200 | 569 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 195 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| bar | 242 | 322 | 752 | 65 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| banner i | 242 | 461 | 752 | 60 | 13px 400 | rgb(37, 99, 235) | rgb(232, 240, 254) | 14px |
| mocknote | 16 | 108 | 625 | 70 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 253 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| tot | 262 | 718 | 713 | 42 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| tabsm | 242 | 405 | 289 | 38 | 13.5px 400 | rgb(75, 75, 75) | rgb(245, 245, 245) | 99px |
| ask | 252 | 262 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |
| logo | 30 | 255 | 173 | 38 | 17px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| nv back | 30 | 296 | 173 | 35 | 13px 500 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv | 30 | 339 | 173 | 35 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv   | 30 | 378 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 416 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 454 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv on  | 30 | 492 | 173 | 35 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv   | 30 | 531 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 569 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv | 30 | 716 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |

## 9. Accessibility and keyboard

`PhysicalGoldStep`: chips and tiles are real buttons with `aria-pressed`; groups get `role="group"` named by their label; every input has a real label; the selected tile is not conveyed by colour alone. `LockerList`: a real table with `th scope="col"`; every cell input has an accessible name that is not the header text alone and never contains the word `name` as a label (use `aria-label` built from the header and the row number); the totals row is `tfoot`; focus order is row by row. `QuickCapture`: chips are buttons with `aria-pressed`; the preview line is `aria-live="polite"`. `UnitSplitRow`: the adjusted row is announced through its text (tint is not the only signal); the banner is a `role="status"` region; `Not right? Tell us` is a native button with a visible focus ring (`--ui-focus`). No motion is drawn; respect `prefers-reduced-motion` for any you add.

## 10. Red tests and fixtures

**Red tests: handoff H-RT2** (`Docs/orchestration/2026-12-10-gre-h-rt2-handoff.md`; merged on `batch/gre`; read each file before you build, they are the contract).

| Test file | Test name (exact) | Component under test | Status when you start |
|---|---|---|---|
| `frontend/src/features/gold/PhysicalGoldStep.test.tsx` | `physical step shows purity list and the three "how do you know the cost" options (V2)` | `PhysicalGoldStep` | red: module missing |
| `frontend/src/features/gold/PhysicalGoldStep.test.tsx` | `rough-entry prompt asks "Is this part of your rough entry of about 175 g?" with Yes default (W2)` | `RoughEntryPrompt` (**A-G2's**) | must already be green; if red, stop and report |
| `frontend/src/features/gold/PhysicalGoldStep.test.tsx` | `locker list saves many pieces (V3)` | `LockerList` | red: module missing |
| `frontend/src/features/gold/QuickCapture.test.tsx` | `quick capture chips 1, 2, 5, 8, 10, 20, 50, 100 g (V4)` | `QuickCapture` | red: module missing |
| `frontend/src/features/gold/QuickCapture.test.tsx` | `split row "Units adjusted for 10:1 split on 6 Feb" is visible (W3)` | `UnitSplitRow` | red: module missing |

**Fixtures (merged, beside the tests, read-only):** `frontend/src/features/gold/fixtures/gold_holding_physical.json` (byte-identical backend golden: `holding.fine_grams` `"54.96"`, `holding.value` `"851880"`, `gross_weight_g` `"60"`, `purity_code` `"22k"`), `gold_locker_rows.json` (**hand-made**: `pieces` x4, `values` x4, `total_value` `"2096592"`, `gross_grams` `"144"`), `gold_split_row.json` (**hand-made**: `banner`, `rows` x3, the adjusted row has `units "+36000"`, `price` null, `amount` null, `note`; `total_units "40000"`, `average_price "6.65"`, `total_amount "265800"`), `gold_rough_prompt.json` (A-G2's, hand-made). The hand-made shapes are guesses of future API shapes (the bulk-save and split-row payloads do not exist yet: MISSING for Claude, a mapper may be needed).

**Test-versus-mockup differences you keep (the test wins):** the `Gold weight` label and factor-less purity chips (V2, not G6); the weight input shows the raw decimal string, the drawing shows formatted text; the weight chips in quick capture though V4 does not draw them; the `Save 4 pieces` button name; the table name `Transactions`.

Show each of the four red tests failing for the stated reason (the component file is missing), build only the allowed files until they pass, run the commands in section 12. **You make the red tests green and add no test the packet does not name.** If a test and the mockup disagree, build to the test and list the difference in your report; do not edit a test.

## 11. Allowed and forbidden files

**Allowed to create (only these), all under `frontend/src/features/gold/`:** `PhysicalGoldStep.tsx`, `LockerList.tsx`, `QuickCapture.tsx`, `UnitSplitRow.tsx`, `goldPhysicalCopy.ts` (exactly the NEW keys of section 4). A `<Component>.props.ts` beside a component only if you need a shared type file (list it in the report). Styling uses the repo's Tailwind class pattern with token variables, as `StatusChip.tsx` and `SourceBadge.tsx` do; **no new stylesheet and no CSS module.** **Allowed to edit: none.**

**Imported, never created or edited (A-G2's):** `RoughEntryPrompt.tsx` (and `AddGoldFlow.tsx` with its steps).

**Forbidden (read and import only):** `backend/**`; `frontend/src/shell/**`; `frontend/src/lib/**` (`format.ts`, `dataDates.ts`, `featureFlags.ts`); `frontend/src/components/**` (`Modal`, `Button`, `LineAreaChart`); `frontend/src/features/assets-shared/**` (`SourceBadge`, `StatusChip`, the copy files); `goldCopy.ts`, `realEstateCopy.ts` (imported, never edited); every red-test file and fixture; `package.json` and lockfiles (no new dependency); every existing screen. A file you need outside the list is reported, not edited. Also forbidden: `frontend/src/features/gold/{AddGoldFlow,GoldTypeStep,SgbStep,EtfStep,GoldPurchaseStep,GoldReviewStep,RoughEntryPrompt,GoldDashboardPage}.*` and every other gold component of cards A-G1, A-G2, A-G4 to A-G6.

## 12. Commands

Only `bash Docs/orchestration/wave-fe-check.sh ag-gre-g3 test src/features/gold/PhysicalGoldStep.test.tsx src/features/gold/QuickCapture.test.tsx src/features/gold/goldCopy.test.ts`, then `... ag-gre-g3 types`, `... ag-gre-g3 lint src/features/gold`, and `... ag-gre-g3 build` at the end. Do not pass the directory `src/features/gold` to the test command (it would run other cards' tests). No other command. They run in WSL on a mirror of your folder. You never run a git command that changes anything; read-only `git status`, `git diff`, `git log` are fine.

## 13. Report block

```
ANTIGRAVITY REPORT: A-G3
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Gold and Real Estate (Antigravity), card A-G3. Folder to open: C:\Users\Dell\ag-gre-g3. Branch: ag/gre-g3. This is a NEW folder and project, cut from batch/gre. Read, in order: 1. Docs/orchestration/ui-common-rules-antigravity.md  2. Docs/orchestration/wave-common-rules.md  3. Docs/orchestration/2026-12-10-gre-common-rules.md  4. this packet, top to bottom (Docs/orchestration/2026-12-10-gre-a-g3-packet.md), then the red tests listed in section 10 and their fixtures. Show the tests failing for the stated reason, build only the files allowed in section 11 until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13, and nothing else. Build only the four components named in section 3: PhysicalGoldStep, LockerList, QuickCapture, UnitSplitRow, plus goldPhysicalCopy.ts. RoughEntryPrompt belongs to card A-G2 and must already exist; if it does not, stop and report. Where G6 and V2 disagree, V2 and the red test win. The mockup wins over every sentence in the packet, except where a red test and the mockup disagree: then the test wins and you report the difference; never edit a test. If a field, string or file is missing (every item marked MISSING), stop and report that item and finish the rest; do not invent it. Use only the strings of section 4, verbatim, through the new copy file and the existing keys; any other string goes under strings flagged NEW and stays out of the code. Components are presentational: props in, callbacks out, no fetch, no hooks that fetch (Claude wires them). Money is a decimal string end to end: never toFixed, Number or float arithmetic (the only exception is a chart's plotting values). No literal colours, sizes, radii or spacing: tokens only. Do not edit any file outside section 11. Never run a git command that changes anything. Do not touch backend/** or the shell.
```

## Appendix A. Reference markup (verbatim, light)

### G6 state 1

```html
<div id="mk-gold" class="mkroot"><div class="mockhead"><span class="id">G6</span><h3>Add gold · step 2: physical gold</h3></div><p class="mocknote">Jewellery, coins, bars. Purity defaults by form. The honest number is the gold content.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup G6</span></div><div class="inner" style="padding:22px;max-width:760px;margin:0 auto"><div class="steps"><div class="st done"><i>✓</i>Type</div><div class="ln"></div><div class="st on"><i>2</i>Details</div><div class="ln"></div><div class="st "><i>3</i>Purchase</div></div><div class="fgrid"><div class="field"><label>Name *</label><div class="in   "><span>22K necklace set</span></div><div class="h">Free text, for example “Wedding necklace set”</div></div><div class="field"><label>Form *</label><div class="chips"><span class="on">Jewellery</span><span class="">Coin</span><span class="">Bar</span></div></div><div class="field"><label>Gross weight (grams) *</label><div class="in   "><span>60</span></div><div class="h">With stones? Enter the gold weight only.</div></div><div class="field"><label>Purity *</label><div class="chips"><span class="">24K · 1.000</span><span class="on">22K · 0.916</span><span class="">18K · 0.750</span><span class="">14K · 0.585</span></div><div class="h">Default 22K for jewellery, 24K for coins and bars</div></div><div class="field"><label>Making charges</label><div class="in  ph "><span>Optional</span></div><div class="h">For information. Never added back to value.</div></div><div class="field"><label>Hallmark ID (HUID)</label><div class="in  ph "><span>Optional</span></div></div></div><div class="banner g" style="margin-top:14px"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12l5 5 9-10"></path></svg><span>Fine gold: 60 g × 0.916 = <b>54.96 g</b>. Valued on gold content at the Unifolio gold rate for 999.</span></div><div style="display:flex;justify-content:space-between;margin-top:14px"><span class="mb">Back</span><span class="mb g">Continue</span></div></div></div><div class="mock-annot"><div><i>1</i><span>Purity list and factors live in <code>app_settings</code> (configurable, as the PDF asks).</span></div><div><i>2</i><span>Always manual. HUID lookup to pre-fill purity is a later idea.</span></div></div></div>
```

### V2 state 1

```html
<div id="v2mocks" class="mkroot"><div class="mockhead"><span class="id">V2</span><h3>Physical gold: tap, type the weight, pick how you know the cost</h3></div><p class="mocknote">Presets and standard weights make the name, form and purity a tap. Three honest ways to record the cost, because most family gold has no bill.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup V2</span></div><div class="inner" style="padding:22px;max-width:780px;margin:0 auto"><div class="steps"><div class="st done"><i>✓</i>Type</div><div class="ln"></div><div class="st on"><i>2</i>Details</div><div class="ln"></div><div class="st "><i>3</i>Review</div></div><div class="field"><label>What is it?</label><div class="chips"><span class="on">Necklace</span><span class="">Chain</span><span class="">Bangles</span><span class="">Ring</span><span class="">Earrings</span><span class="">Mangalsutra</span><span class="">Coin</span><span class="">Bar</span><span class="">Other</span></div></div>
  <div class="fgrid" style="margin-top:12px"><div class="field"><label>Gold weight (grams) *</label><div class="in   "><span>60</span></div><div class="h">With stones? Enter the gold weight only.</div></div><div class="field"><label>Purity</label><div class="chips"><span class="">24K</span><span class="on">22K</span><span class="">18K</span><span class="">14K</span></div><div class="h">22K is the default for jewellery</div></div><div class="field"><label>Owner</label><div class="in   "><span>Mrs X</span><span>▾</span></div></div><div class="field"><label>Name</label><div class="in auto  "><span>22K necklace</span><span class="badge ok">auto</span></div></div></div>
  <h5 style="font:700 15px var(--font-head);color:var(--text);margin:18px 0 8px">What did it cost?</h5>
  <div class="tilepick" style="grid-template-columns:repeat(3,minmax(0,1fr))"><div class=""><b>I know what I paid</b><span>Date and the bill amount. Price per gram is calculated.</span></div><div class="on"><b>Estimate it for me</b><span>Just the year. We use our gold rate then, plus typical making charges.</span></div><div class=""><b>Gift or inheritance</b><span>The year you received it. Returns start from then.</span></div></div>
  <div class="fgrid" style="margin-top:12px"><div class="field"><label>Bought around</label><div class="in   "><span>2015</span><span>▾</span></div><div class="h">Month or year is enough</div></div><div class="field"><label>Estimated cost</label><div class="in auto  "><span>≈ ₹1,63,100</span><span class="badge ok">auto</span></div><div class="h">54.96 g fine × ₹2,650 / g (our 999 rate, Oct 2015, illustrative) × 1.12 making</div></div></div>
  <div class="banner g" style="margin-top:14px"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12l5 5 9-10"></path></svg><span>Fine gold <b>54.96 g</b> · value today <b>₹8,51,880</b>. Returns will say "based on estimated cost".</span></div><div style="display:flex;justify-content:space-between;margin-top:16px"><span class="mb">Back</span><span class="mb g">Save</span></div></div></div><div class="mock-annot"><div><i>1</i><span>Three typed values: the preset tap, the weight, and the year. Coins and bars show weight chips (1, 2, 5, 8, 10, 20, 50, 100 g) instead of a weight field.</span></div><div><i>2</i><span>Default making % per form lives in <code>app_settings</code> (jewellery 12, coin 3, bar 1).</span></div><div><i>3</i><span>The estimate is a cash flow with <code>is_estimate = true</code>; the card shows an "Estimated cost" chip.</span></div></div></div>
```

### V3 state 1

```html
<div id="v2mocks" class="mkroot"><div class="mockhead"><span class="id">V3</span><h3>Locker list: the whole locker in one go</h3></div><p class="mocknote">A table entry for families adding many pieces. Defaults copy down; each row can use any of the three cost paths.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup V3</span></div><div class="inner" style="padding: 22px; max-width: 780px; margin: 0px auto; zoom: 0.945283;"><h5 style="font:700 18px var(--font-head);color:var(--text);margin:0 0 4px">Add several pieces</h5><div class="hint" style="margin-bottom:12px">Type one row per piece. Leave cost blank to estimate it later.</div>
  <table class="mt"><thead><tr><th>Piece</th><th>Owner</th><th style="text-align:right">Grams</th><th>Purity</th><th>Cost</th><th style="text-align:right">Value today</th></tr></thead><tbody>
  <tr><td><b>Necklace</b></td><td class="m">Mrs X</td><td style="text-align:right">60</td><td>22K</td><td><span class="badge">Estimated · 2015</span></td><td style="text-align:right">₹8,51,880</td></tr>
  <tr><td><b>Bangles (pair)</b></td><td class="m">Mrs X</td><td style="text-align:right">32</td><td>22K</td><td><span class="badge">Gift · 1998</span></td><td style="text-align:right">₹4,54,336</td></tr>
  <tr><td><b>Coins</b></td><td class="m">Mr X</td><td style="text-align:right">40</td><td>24K</td><td><span class="badge ok">₹1,34,000 · 2018</span></td><td style="text-align:right">₹6,20,000</td></tr>
  <tr><td><b>Chain</b></td><td class="m">Mr X</td><td style="text-align:right">12</td><td>22K</td><td><span class="m">Add later</span></td><td style="text-align:right">₹1,70,376</td></tr>
  <tr><td class="m">+ Add a row</td><td></td><td></td><td></td><td></td><td></td></tr>
  <tr class="tot"><td>4 pieces</td><td></td><td style="text-align:right">144 g</td><td></td><td></td><td style="text-align:right">₹20,96,592</td></tr></tbody></table><div style="display:flex;justify-content:space-between;margin-top:16px"><span class="mb">Cancel</span><span class="mb g">Save 4 pieces</span></div></div></div><div class="mock-annot"><div><i>1</i><span>Calls <code>POST /gold/holdings/bulk</code>. Owner and purity copy down from the row above.</span></div><div><i>2</i><span>"Add later" rows save with cost basis "unknown": value shows, return and XIRR show "–" until a cost is added.</span></div></div></div>
```

### V4 state 1

```html
<div id="v2mocks" class="mkroot"><div class="mockhead"><span class="id">V4</span><h3>Quick capture right after the statement import</h3></div><p class="mocknote">The moment the mutual funds land, two questions complete the family picture. Rough entries count in net worth and are flagged until refined.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup V4</span></div><div class="inner" style="padding:22px;max-width:780px;margin:0 auto"><div class="banner g"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12l5 5 9-10"></path></svg><span>Your mutual funds are in: <b>₹2.00 Cr</b> across 2 members.</span></div><h5 style="font:700 20px var(--font-head);color:var(--text);margin:16px 0 4px">Two quick questions for a full picture</h5><div class="hint" style="margin-bottom:14px">Rough is fine. You can add the details any time.</div>
  <div class="panel"><h6>About how much gold does the family have? <span class="hint">jewellery, coins, bars</span></h6><div class="chips"><span class="">None</span><span class="">Under 50 g</span><span class="">50–100 g</span><span class="on">100–250 g</span><span class="">250–500 g</span><span class="">500 g+</span><span class="">Type a number</span></div><div class="hint" style="margin-top:8px">Saved as about 175 g of 22K gold ≈ ₹24.8 L · Rough</div></div>
  <div class="panel" style="margin-top:12px"><h6>Does the family own property?</h6><table class="mt"><tbody><tr><td><b>Flat</b></td><td>Pune · 411045</td><td style="text-align:right">about ₹1.35 Cr</td></tr><tr><td><b>Plot</b></td><td>Lonavala</td><td style="text-align:right">about ₹1.75 Cr</td></tr><tr><td class="m">+ Add another</td><td></td><td></td></tr></tbody></table></div><div style="display:flex;justify-content:space-between;margin-top:16px"><span class="mb">Skip for now</span><span class="mb g">Add to my net worth</span></div></div></div><div class="mock-annot"><div><i>1</i><span>Owner decision N1: do rough entries count in net worth? Recommended yes, with a footnote "includes 3 rough entries".</span></div><div><i>2</i><span>Each rough row becomes a holding with <code>entry_precision = rough</code>; refining replaces it, never duplicates it.</span></div></div></div>
```

### W3 state 1

```html
<div id="mk-w" class="mkroot"><div class="mockhead"><span class="id">W3</span><h3>Unit split: typed units are adjusted, visibly</h3></div><p class="mocknote">Some gold ETFs change their unit size (four did in 2026). We detect the NAV break, a person at Unifolio confirms it in the admin site, and units the user typed are rescaled with a row that says so.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup W3</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span><span class="new">Live</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><div class="hint">Gold › Gold ETF</div><h5>Groww Gold ETF</h5><div class="sub">Mr X · Demat</div></div><div style="display:flex;gap:6px;align-items:center"><span class="badge i">Units adjusted</span><span class="mb">Add purchase</span><span class="mb">Record sale</span></div></div><div class="tabsm"><span>Overview</span><span class="on">Transactions</span><span>Price history</span></div><div class="banner i"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M12 11v5M12 8h.01"></path></svg><span><b>Groww Gold ETF changed its unit size 10 for 1 on 6 Feb 2026.</b> We adjusted the units you typed so your value stays right. Your invested amount did not change.</span><span class="x">Not right? Tell us</span></div><div class="panel"><table class="mt"><thead><tr><th>Date</th><th>What</th><th style="text-align:right">Units</th><th style="text-align:right">Price</th><th style="text-align:right">Amount</th></tr></thead><tbody><tr><td>14 Mar 2024</td><td>Purchase</td><td style="text-align:right">1,500</td><td style="text-align:right">₹58.20</td><td style="text-align:right">₹87,300</td></tr><tr><td>02 Jan 2025</td><td>Purchase</td><td style="text-align:right">2,500</td><td style="text-align:right">₹71.40</td><td style="text-align:right">₹1,78,500</td></tr><tr style="background:var(--info-soft)"><td>06 Feb 2026</td><td><b>Units adjusted for 10:1 split on 6 Feb</b><div class="hint">added by Unifolio, not by you</div></td><td style="text-align:right"><b>+36,000</b></td><td style="text-align:right">–</td><td style="text-align:right">–</td></tr><tr class="tot"><td>Total</td><td></td><td style="text-align:right">40,000</td><td style="text-align:right">₹6.65 avg</td><td style="text-align:right">₹2,65,800</td></tr></tbody></table></div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>Detector proposes at a 3x NAV break; the owner confirms in the admin site; only then are typed units rescaled (<code>scheme_corporate_actions</code>). Units from a statement import are already right and untouched. <b>New wording, needs owner approval before any packet.</b></span></div><div><i>2</i><span>Without this a typed ETF would show a 90 to 99% loss after a split (GR-37).</span></div><div><i>3</i><span>Illustrative fund and figures.</span></div></div></div>
```
