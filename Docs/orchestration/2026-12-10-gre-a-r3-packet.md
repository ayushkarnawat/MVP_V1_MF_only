# Antigravity packet A-R3: Property valuation tab, update value sheet, index estimate block, one-tap index check (R6, R7, V8, W9)

**DRAFT** (10 Dec 2026). **Status: READY once Claude confirms the W9 wording (see gate 5).** Gates (checked 10 Dec 2026 on `batch/gre`): (1) the red tests are merged (H-RT5: `frontend/src/features/real-estate/PropertyValuationTab.test.tsx`); (2) the fixtures are merged in `frontend/src/features/real-estate/fixtures/` (`re_property_valuation.json`, `re_update_value_sheet.json`, `re_index_check.json`, `re_index_revised.json`: byte-identical copies of the backend goldens); (3) the foundation is merged (`formatRupees`, `formatCompactRupees`, `formatPercent`, `formatArea`, `formatDate`, `realEstateCopy.ts` with `todoCopy`, `SourceBadge`, `StatusChip`, `Modal`); (4) the manifest is built; (5) **wording**: W6, W7, W9 and W10 wording sits under `TODO(copy)` in `realEstateCopy.ts` and the mockups' notes still say "needs owner approval"; the orchestrator handoff records the owner approving all W1 to W10 mockup wording, but **Claude confirms before sending**. This card needs no other Antigravity card merged first (it imports no component of A-R1, A-R2, A-R4 or A-R5). Before sending: Claude cuts `C:\Users\Dell\ag-gre-r3` from `batch/gre`, copies the git-ignored `.png` and `.tree.json` files named in section 2 into it, and answers the open points in section 6.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-gre-r3`. Branch: `ag/gre-r3`. New folder and project. Cut from `batch/gre`.

## 1. Status and parent
Plan card A-R3 (`Docs/superpowers/plans/2026-12-10-gold-real-estate-frontend-packets-plan.md`, "Card A-R3" and the packet standard "Task FM-3"). Standing rules: `Docs/orchestration/ui-common-rules-antigravity.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-10-gre-common-rules.md` (this packet adds to them; the program file wins where they differ). The red tests are the contract: they fix component names, files, props, test ids and strings. **What this card creates (four components and one copy file):** `PropertyValuationTab`, `UpdateValueSheet`, `IndexEstimateBlock`, `IndexCheckCard`, `realEstateValuationCopy.ts`. **Presentational only:** props in, callbacks out. There is no merged route for the one-tap check or for appending a valuation from the front end (`GET /real-estate/estimate` is the only index route; the valuation write is `PropertyValueIn` in `backend/app/api/real_estate.py`, wiring is Claude's: MISSING). Hooks, fetching, the property detail page (breadcrumb, title, `Rented` badge, tab strip) and the dashboard that hosts the one-tap card are **not built here**; the plan has no card for the property detail shell: MISSING (Claude). **Out of this card:** the shell, `PropertyCard` and the dashboard (A-R1), `AddPropertyFlow` (A-R2), loan, rent and ownership panels (A-R4), Ready Reckoner and reminders (A-R5), any backend file.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| R6 | 1 | `Docs/orchestration/gre-mockups/R6/01-ten-property-metrics-source-badge-staleness-nudge-history-tabs-for-valuation-ren.html` | `Docs/orchestration/gre-mockups/R6/01-ten-property-metrics-source-badge-staleness-nudge-history-tabs-for-valuation-ren.png` | `Docs/orchestration/gre-mockups/R6/01-ten-property-metrics-source-badge-staleness-nudge-history-tabs-for-valuation-ren.tree.json` |
| R7 | 1 | `Docs/orchestration/gre-mockups/R7/01-value-date-and-source-together-a-suggested-estimate-is-offered-never-applied-sil.html` | `Docs/orchestration/gre-mockups/R7/01-value-date-and-source-together-a-suggested-estimate-is-offered-never-applied-sil.png` | `Docs/orchestration/gre-mockups/R7/01-value-date-and-source-together-a-suggested-estimate-is-offered-never-applied-sil.tree.json` |
| V8 | 1 | `Docs/orchestration/gre-mockups/V8/01-a-new-index-quarter-moved-the-estimate-more-than-2-from-the-user-s-value-the-car.html` | `Docs/orchestration/gre-mockups/V8/01-a-new-index-quarter-moved-the-estimate-more-than-2-from-the-user-s-value-the-car.png` | `Docs/orchestration/gre-mockups/V8/01-a-new-index-quarter-moved-the-estimate-more-than-2-from-the-user-s-value-the-car.tree.json` |
| W9 | 1 | `Docs/orchestration/gre-mockups/W9/01-the-label-always-names-the-index-and-quarter-older-estimates-are-marked-lower-co.html` | `Docs/orchestration/gre-mockups/W9/01-the-label-always-names-the-index-and-quarter-older-estimates-are-marked-lower-co.png` | `Docs/orchestration/gre-mockups/W9/01-the-label-always-names-the-index-and-quarter-older-estimates-are-marked-lower-co.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: no route of its own. R6 draws the property detail page's Valuation tab (`/investments/real-estate/...`, the path comes from `paths.ts` and the shipped A-R1 route; **how the detail page mounts the tab is not built here: MISSING**). R7 draws the Update value sheet over it. V8 draws the one-tap check card on the Real Estate dashboard (the card sits in a property's panel). W9 draws the Valuation tab's estimated-value section. Build the four components as content that fills the width given.. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY the four components below. Everything else in the frames (shell, breadcrumb, title, subtitle, the `Rented` badge, the tab strip `Valuation, Rent, Loan, Documents`, the dashboard heading and `Add property`, the dimmed page behind the sheet) is not built.

**(1) `PropertyValuationTab`, from R6.** Primary action `Update value` (green button, calls `onUpdateValue`). A tile row; build **only the tiles whose value the payload supplies**: the hero tile `Current value` (`data-testid="re-valuation-current-value"` on the whole tile): label, `formatCompactRupees(data.property.current_value)` (`₹1.35 Cr`) and the sub line made of the `SourceBadge` for `data.property.source_label` (`self` gives `Self-estimated`) followed by ` · ` and `formatDate(data.property.as_of)` (`30 Sep 2026`); the tile `Net property value` (`re-valuation-net-value`): `formatCompactRupees(net_value)` (`₹90.0 L`, green) and the sub `after ₹45.0 L loan` (`formatCompactRupees(property.loans)`); the tile `Invested cost` (`formatCompactRupees(invested)`, sub `incl. stamp duty, renovation`); when `estimate` is not null the tile `Index estimate` (`re-valuation-index-estimate`): `formatCompactRupees(estimate.value)` and the sub `estimate.source_label` (as V8's second tile). **Not built (the payload cannot supply them, section 6):** `Last professional valuation`, `Value per sq ft`, `Appreciation` (the rupee amount; only a long percent string exists), `CAGR`, `Yield gross · net`, the staleness line `Value last updated 14 months ago · Update` (R14, no field). Then the panel `Valuation history` with the hint `never overwritten` and a table (accessible name `Valuation history`) with columns `Date`, `Value`, `Source`: per `data.valuations` entry `formatDate(as_of)`, `formatRupees(value)` (first row bold), `SourceBadge` for `source`. The drawn `By` column (`Client`, `Advisor`, `System`) is **not built** (no field). Beside it the panel `Value over time` with the hint `₹ lakh · from the history on the left`: `LineAreaChart` plotting the valuations oldest first (the one allowed `Number(str)` is the plotting values; tick and tooltip text through `formatCompactRupees(String(n))`; no step option exists, named difference). Last the mini disclaimer `realEstateCopy.disclaimer` (shown exactly once).

**(2) `UpdateValueSheet`, from R7:** a `Modal` (`variant="sheet"`, title `Update value`, `isOpen={open}`, `onClose={onCancel}`). Fields in a two-column grid: `Current estimated value *` and `Valuation date *`; then `Source *` with six chips `Self-estimated`, `Broker estimate`, `Valuation report`, `Ready Reckoner`, `Index estimate`, `Other` (buttons with `aria-pressed`); then `Note` (placeholder `For example, broker name or report reference`). When `estimate` is given, the blue info banner: `{estimate.source_label} suggests about **{formatCompactRupees(estimate.value)}**. Your value moved with the city index; your home may differ.` and the action `Use`. Footer right-aligned: `Cancel` and the green `Save value`, **disabled until a source chip is chosen**. The drawn `illustrative` badge inside the banner marks the drawing's example number: **do not render it** (decision, section 6).

**(3) `IndexEstimateBlock`, from W9:** a panel headed `Estimated value` with the outlined chip `Estimated` (`StatusChip` kind `estimated`); the big figure `formatCompactRupees(estimate.value)` (`₹1.39 Cr`); under it a line holding `estimate.source_label` in its own element (`NHB RESIDEX Pune · Jun 2026`). **Not built:** `· from your value of ₹1.20 Cr on 15 Mar 2024` (no typed-value field in `estimate`) and the insight line `Your value moved with the NHB Pune city index; your home may differ. This is not a valuation.` (`todoCopy.indexExplanation` needs `{city}`, which no payload carries: MISSING). When `estimate.revised` is true **and** `previousEstimate` is not null: the info banner with the bold lead `The index was revised.` (its own element) and, in an element with `data-testid="re-index-revision"`, the sentence `so this estimate moved from ₹1.38 Cr to ₹1.40 Cr.` (previous and current through `formatCompactRupees`); the drawn lead-in `NHB updated Mar 2026,` has no field (MISSING). When `estimate.lower_confidence`: the amber banner `Estimates that reach back more than 10 years are marked` + `StatusChip` `lower_confidence` + `. Nothing is estimated before Jun 2013.`. Last a panel row `Keep my value fixed` with a switch drawn as the two chips `On` and `Off` and, under it, the hint `With this on, net worth uses your typed value, however old, and we keep reminding you.`.

**(4) `IndexCheckCard`, from V8:** a panel headed with `property.name` and the outlined `SourceBadge` for the property's source; three tiles: `Current value` (`₹1.35 Cr`, sub badge and date as in (1)), `Index estimate` (`₹1.40 Cr`, sub `estimate.source_label`), `Net value` (`₹0.90 Cr`, sub `after ₹45.0 L loan`). The amber banner holds only the bold question `Still about ₹1.35 Cr?` (the drawn lead `Prices in Pune moved 3.7% since your last value.` needs a city and a percent change the payload does not carry: MISSING). Four buttons: `Keep ₹1.35 Cr`, `Use ₹1.40 Cr` (green), `Enter a new value`, `I know the rate per sq ft`. Last the mini disclaimer, once.

### R6 state 1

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
Real Estate
Live
Others
Soon
Profile
Help
Ask Mira
Add data
Family combined ▾
Real Estate › Residential
Baner Flat · Pune
Mr X 50% · Mrs X 50% · Rented · 1,200 sq ft carpet
Rented
Update value
Current value
₹1.35 Cr
Self-estimated · 30 Sep 2026
Last professional valuation
₹1.22 Cr
Valuation report · 31 Mar 2025
Value per sq ft
₹11,250
on 1,200 sq ft carpet
Net property value
₹90.0 L
after ₹45.0 L loan
Invested cost
₹83.0 L
incl. stamp duty, renovation
Appreciation
₹52.0 L
62.65%
CAGR
9.62% p.a.
5.30 years held
Yield gross · net
4.00% · 3.41%
on current value
Valuation
Rent
Loan
Documents
Valuation history
never overwritten
Date
Value
Source
By
30 Sep 2026
₹1,35,00,000
Self-estimated
Client
31 Mar 2025
₹1,22,00,000
Valuation report
Advisor
31 Mar 2023
₹98,00,000
Broker estimate
Advisor
15 Jun 2021
₹75,00,000
Purchase price
System
Value over time
₹ lakh · from the history on the left
Property values are estimates based on the source and date shown and may differ from the price achievable on sale. Ready Reckoner and third-party values are reference figures only. Rental yields are gross or net as labelled and do not account for taxes. This is not a valuation report.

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
div.nv |
span |
div.nv.on |
span |
span.new |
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
span.badge |
span.mb.g |
div.tiles.big |
div.tile.hero |
div.l |
div.v |
div.s |
div.tile |
div.l |
div.v |
div.s |
div.tile |
div.l |
div.v |
div.s |
div.tile |
div.l |
div.v.pos |
div.s |
div.tile |
div.l |
div.v |
div.s |
div.tile |
div.l |
div.v.pos |
div.s |
div.tile |
div.l |
div.v |
div.s |
div.tile |
div.l |
div.v |
div.s |
div.tabsm |
span.on |
span |
span |
span |
div.two |
div.panel |
h6 |
span.hint |
table.mt |
thead |
tr |
th |
th | text-align:right
th |
th |
tbody |
tr |
td |
td | text-align:right
b |
td |
span.badge |
td.m |
tr |
td |
td | text-align:right
td |
span.badge.ok |
td.m |
tr |
td |
td | text-align:right
td |
span.badge.i |
td.m |
tr |
td |
td | text-align:right
td |
span.badge.o |
td.m |
div.panel |
h6 |
div.hint |
div.mini-disc |

Notes:
1. Update value is the primary action; it opens the sheet in R7.
2. If the newest value is older than 12 months the card and this page show "Value last updated 14 months ago · Update" (R14).
3. Documents tab holds a notes field in v1, not file uploads (Q12).
```

### R7 state 1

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
Real Estate
Live
Others
Soon
Profile
Help
Ask Mira
Add data
Family combined ▾
Baner Flat · Pune
Valuation
Update value
Valuation history
dimmed behind the sheet
Update value
Current estimated value *
₹1,38,00,000
Valuation date *
21 Nov 2026
Source *
Self-estimated
Broker estimate
Valuation report
Ready Reckoner
Index estimate
Other
Note
For example, broker name or report reference
NHB RESIDEX Pune index suggests about
₹1.31 Cr
illustrative
. Your value moved with the city index; your home may differ.
Use
Cancel
Save value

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
div.nv |
span |
div.nv.on |
span |
span.new |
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
h5 |
div.sub |
div | display:flex; gap:8px; align-items:center; flex-wrap:wrap
span.mb.g |
div.panel | opacity:.55
h6 |
div.hint |
div.scrim |
div.sheet |
h5 | margin:0 0 10px; font-family:var(--font-head); color:var(--text)
div.fgrid |
div.field |
label |
div.in |
span |
div.field |
label |
div.in |
span |
div.field | margin-top:10px
label |
div.chips |
span.on |
span |
span |
span |
span |
span |
div.field | margin-top:10px
label |
div.in.ph |
div.banner.i | margin-top:10px
span |
b |
span.badge.o |
span.x |
div | display:flex; justify-content:flex-end; gap:8px; margin-top:12px
span.mb |
span.mb.g |

Notes:
1. Save stays disabled until source is chosen. Choosing "Index estimate" labels the row "Estimated from the NHB RESIDEX Pune index".
2. The sheet writes one append-only asset_valuations row.
```

### V8 state 1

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
Real Estate
Live
Others
Soon
Profile
Help
Ask Mira
Add data
Family combined ▾
Real Estate
Family combined
Add property
Flat · Baner
Self-estimated · Sep 2026
Current value
₹1.35 Cr
Self-estimated · 30 Sep 2026
Index estimate
₹1.40 Cr
NHB RESIDEX Pune · Jun 2026
Net value
₹0.90 Cr
after ₹45.0 L loan
Prices in Pune moved 3.7% since your last value.
Still about ₹1.35 Cr?
Keep ₹1.35 Cr
Use ₹1.40 Cr
Enter a new value
I know the rate per sq ft
Property values are estimates based on the source and date shown and may differ from the price achievable on sale. Ready Reckoner and third-party values are reference figures only. Rental yields are gross or net as labelled and do not account for taxes. This is not a valuation report.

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
div.nv |
span |
div.nv.on |
span |
span.new |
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
h5 |
div.sub |
div | display:flex; gap:8px; align-items:center; flex-wrap:wrap
span.mb.g |
div.panel |
h6 |
span.badge.o |
div.tiles |
div.tile |
div.l |
div.v |
div.s |
div.tile |
div.l |
div.v |
div.s |
div.tile |
div.l |
div.v |
div.s |
div.banner.w | margin-top:12px
span |
b |
div | display:flex; gap:8px; margin-top:10px; flex-wrap:wrap
span.mb |
span.mb.g |
span.mb |
span.mb |
div.mini-disc |

Notes:
1. "Use ₹1.40 Cr" appends a valuation with source "Index estimate (accepted)". "Keep" records the confirmation date, which resets the staleness nudge.
2. Owner decision N2 (decided): net worth follows the index continuously from the typed value’s date, with a "keep my value fixed" switch. The one-tap check compares with the last typed value.
```

### W9 state 1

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
Real Estate
Live
Others
Soon
Profile
Help
Ask Mira
Add data
Family combined ▾
Real Estate › Flat · Pune
Value
Valuation
Rent
Loan
Notes
Estimated value
Estimated
₹1.39 Cr
NHB RESIDEX Pune · Jun 2026 · from your value of ₹1.20 Cr on 15 Mar 2024
Your value moved with the NHB Pune city index; your home may differ. This is not a valuation.
The index was revised.
NHB updated Mar 2026, so this estimate moved from ₹1.38 Cr to ₹1.39 Cr.
Estimates that reach back more than 10 years are marked
Lower confidence
. Nothing is estimated before Jun 2013.
Keep my value fixed
On
Off
With this on, net worth uses your typed value, however old, and we keep reminding you.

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
div.nv |
span |
div.nv.on |
span |
span.new |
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
span.seg |
span.on |
span |
span |
span |
div.panel |
h6 |
span.badge.o |
div | font:700 26px var(--font-head); color:var(--text)
div.hint |
div.insight |
div.banner.i |
span |
b |
div.banner.w |
span |
span.badge.o |
div.panel |
div.kv |
b |
span.chips | display:inline-flex
span |
span.on |
div.hint | margin-top:4px

Notes:
1. The index is applied continuously from the typed value’s date, not as a jump at 12 months (owner, 10 Dec). Each new quarter moves net worth. New wording, needs owner approval before any packet.
2. A quarter’s index is placed mid-quarter; only the assessment series is used. A revised first-published value is kept and the change is shown here.
3. Never forecasts beyond the latest published quarter.
```

## 4. Every string, verbatim

**Rule (the owner's, 10 Dec): only strings drawn in these four mockups may be used, verbatim, through keys. A string you need that is not listed below is reported under "strings flagged NEW" and left out of the code.** Names, numbers and dates drawn are illustrative: they come from props or the payload.

**Already keyed and reused (exact text, read-only):** `realEstateCopy.selfEstimated`, `realEstateCopy.disclaimer`, `realEstateCopy.todoCopy.indexRevised` (`The index was revised.`), `todoCopy.keepFixed` (`Keep my value fixed`), `todoCopy.fixedExplanation`; `assetsSharedCopy.source.*` (through `SourceBadge`: `Self-estimated`, `Broker estimate`, `Valuation report`, `Ready Reckoner`, `Index estimate`, `Purchase`), `assetsSharedCopy.status.*` (through `StatusChip`: `Estimated`, `Lower confidence`), `assetsSharedCopy.steps` (not used).

**NEW copy keys, in ONE new file `frontend/src/features/real-estate/realEstateValuationCopy.ts`, exporting `export const realEstateValuationCopy = { ... } as const;`, exactly these keys and text (mockup in brackets; nothing else goes in the file):**
- `tab.updateValue`: `Update value` [R6]; `tab.currentValue`: `Current value` [R6]; `tab.netValue`: `Net property value` [R6]; `tab.invested`: `Invested cost` [R6]; `tab.investedSub`: `incl. stamp duty, renovation` [R6]; `tab.indexEstimate`: `Index estimate` [V8]; `tab.afterLoan`: `after {amount} loan` [R6]
- `tab.historyTitle`: `Valuation history` [R6]; `tab.historyHint`: `never overwritten` [R6]; `tab.historyColumns`: `["Date", "Value", "Source"]` [R6]; `tab.chartTitle`: `Value over time` [R6]; `tab.chartHint`: `₹ lakh · from the history on the left` [R6]
- `sheet.title`: `Update value` [R7]; `sheet.value`: `Current estimated value *` [R7]; `sheet.date`: `Valuation date *` [R7]; `sheet.source`: `Source *` [R7]; `sheet.chips`: `["Self-estimated", "Broker estimate", "Valuation report", "Ready Reckoner", "Index estimate", "Other"]` [R7]; `sheet.note`: `Note` [R7]; `sheet.notePlaceholder`: `For example, broker name or report reference` [R7]
- `sheet.suggests`: `{label} suggests about` [R7]; `sheet.suggestTail`: `Your value moved with the city index; your home may differ.` [R7]; `sheet.use`: `Use` [R7]; `sheet.cancel`: `Cancel` [R7]; `sheet.save`: `Save value` [R7]
- `block.title`: `Estimated value` [W9]; `block.revisionTail`: `so this estimate moved from {from} to {to}.` [W9, the drawn lead-in `NHB updated Mar 2026,` omitted]; `block.lowerLead`: `Estimates that reach back more than 10 years are marked` [W9]; `block.lowerTail`: `. Nothing is estimated before Jun 2013.` [W9]; `block.on`: `On`; `block.off`: `Off` [W9]
- `check.stillAbout`: `Still about {amount}?` [V8]; `check.keep`: `Keep {amount}` [V8]; `check.use`: `Use {amount}` [V8]; `check.enter`: `Enter a new value` [V8]; `check.ratePerSqFt`: `I know the rate per sq ft` [V8]

**Drawn but NOT built (do not add keys):** R6's breadcrumb, title, `Rented`, `Last professional valuation`, `Value per sq ft`, `Appreciation`, `CAGR`, `Yield gross · net`, the tab strip, `By`, `Client`, `Advisor`, `System`; V8's `Prices in Pune moved 3.7% since your last value.`; W9's `from your value of ₹1.20 Cr on 15 Mar 2024`, the insight line, `NHB updated Mar 2026,`; the badge `illustrative` of R7; the mockup annotations (team notes, never UI).

## 5. DOM, test ids, buttons, roles

**Files, export names and props (fixed by the red tests; invent no other prop):**

| File (all under `frontend/src/features/real-estate/`) | Export | Props (from the test's render) |
|---|---|---|
| `PropertyValuationTab.tsx` | `PropertyValuationTab` | `data` (shape of `re_property_valuation.json`: `property`, `valuations[]` of `{ value, as_of, source, note }`), `estimate` (`{ value, source_label, as_of, revised, lower_confidence, residential_index_guide, disclaimer }` or null), `onUpdateValue()` |
| `UpdateValueSheet.tsx` | `UpdateValueSheet` | `open: boolean`, `initialValue: { value: string; as_of: string; source: string or null; note: string or null }`, `estimate` (as above or null), `onSave(v: { value, as_of, source, note })`, `onCancel()` |
| `IndexEstimateBlock.tsx` | `IndexEstimateBlock` | `estimate`, `previousEstimate` (estimate or null), `fixed: boolean`, `onFixedChange(next: boolean)` |
| `IndexCheckCard.tsx` | `IndexCheckCard` | `property` (the `property` object), `estimate`, `onKeep()`, `onUse({ value, as_of, source })`, `onEnter()`, `onRatePerSqFt()` |
| `realEstateValuationCopy.ts` | `realEstateValuationCopy` | none |

Declare the estimate and property types yourself (H-FE1b's `types.ts` is not in your folder; list any `.props.ts` you add). Decimals stay strings.

**Test ids (all fixed by the tests):** `re-valuation-current-value`, `re-valuation-net-value`, `re-valuation-index-estimate`, `re-index-revision`; the shared `gx-source-badge` and `gx-status-chip` come from `SourceBadge` and `StatusChip`. Add no other `data-testid`.

**Gotchas the tests force:**
1. `re-valuation-current-value` must contain the formatted value **and** a `gx-source-badge` whose text contains `Self-estimated` (put the testid on the whole tile). `SourceBadge`'s prop is `ValuationSource`; `property.source_label` is `"self"` in the fixture (cast it; do not map it yourself).
2. The history table: `getByRole("table", { name: "Valuation history" })` (use `aria-label`); inside it `getByText(formatRupees(value))` must find exactly one element per row (`₹75,00,000`, `₹98,00,000`, `₹1,22,00,000`, `₹1,35,00,000`), so write each value once per row. `realEstateCopy.disclaimer` must appear once on the whole tab (`getByText`).
3. `UpdateValueSheet` inputs: `getByLabelText(/Current estimated value/)` has the **raw string** value `"13500000"` (`type="text"`, `inputMode="decimal"`; the drawing's `₹1,38,00,000` formatted text is a named difference: show a `₹` adornment outside the input), `getByLabelText(/Valuation date/)` has `"2026-09-30"` (`type="date"`), `getByLabelText("Note")` is an exact label. With `initialValue.source` null all six chips have `aria-pressed="false"` and `Save value` is `disabled` (a native disabled button; clicking it must not call `onSave`).
4. Save payload: after choosing `Self-estimated`, `onSave` is called with exactly `{ value, as_of, source: "self", note: null }` (deep equality with the fixture: keys `value`, `as_of`, `source`, `note` and no others; an empty note is `null`, never `""`). Chip to source value: `Self-estimated` `self`, `Broker estimate` `broker`, `Valuation report` `valuation_report`, `Ready Reckoner` `ready_reckoner`, `Index estimate` `index_estimate_accepted` (the only index value the backend accepts), `Other`: **MISSING** (the backend list `PropertyValueIn.source` has no `other`; use a single exported constant `OTHER_SOURCE = "manual_override"` marked `TODO(Claude)` and report it).
5. `Use` (exact name, only one such button): sets the value input to `estimate.value` (`"13800000"`), presses the `Index estimate` chip, and the next save carries `source: "index_estimate_accepted"`. It leaves the date alone (undrawn: MISSING).
6. The dialog: `getByRole("dialog", { name: "Update value" })` (the `Modal` title provides the name); `getByRole("button", { name: "Cancel" })` must be unique (the Modal's own close button is named `Close modal`); `Cancel` calls `onCancel` once.
7. `IndexEstimateBlock`: `getByText(estimate.source_label)` must match one element exactly, so the label sits alone in its element (not inside a sentence). `queryByText("Lower confidence")` is null unless `estimate.lower_confidence`; the chip found by `getByText("Lower confidence")` must be the `StatusChip` (`gx-status-chip`), so the banner's own words must not be inside that same element. `queryByText("The index was revised.")` is null unless `estimate.revised && previousEstimate`; the bold lead is its own element. `re-index-revision` contains both `₹1.38 Cr` (previous) and `₹1.40 Cr` (current).
8. The switch: `role="switch"` named exactly `Keep my value fixed` (`aria-labelledby` pointing at the label, so the `On`/`Off` chips do not enter the name), `aria-checked={fixed}`, a click calls `onFixedChange(!fixed)`. `fixedExplanation` appears exactly once.
9. `IndexCheckCard`: buttons named exactly `Keep ₹1.35 Cr` and `Use ₹1.40 Cr` (`formatCompactRupees`), `Enter a new value`, `I know the rate per sq ft`; nothing is called on render; `onUse` receives `{ value: estimate.value, as_of: estimate.as_of, source: "index_estimate_accepted" }`; `onKeep` and the others are called with no argument. `getByText(estimate.source_label)` matches once (the tile sub line).

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| tab, ready | `re_property_valuation.json` + `re_index_check.json` | tiles, history, chart, disclaimer | R6 |
| tab, no estimate | `estimate` null | the `Index estimate` tile is absent | none (not drawn) |
| tab, stale value | no field | **MISSING**: the R14 line `Value last updated 14 months ago · Update` | R6 note 2 |
| tab, loading, error, empty, flag off, consent missing | **MISSING: not drawn; the page that mounts it decides (S8 states belong to the page)** | none | none |
| sheet, opened empty | `initialValue.source` null | no chip pressed, `Save value` disabled | R7 |
| sheet, source chosen | click a chip | chip pressed, `Save value` enabled | R7 |
| sheet, suggestion used | `Use` | value field filled, `Index estimate` pressed | R7 |
| sheet, no estimate | `estimate` null | no banner | none (not drawn) |
| block, normal | `re_index_check.json` | no chip, no revision banner | W9 |
| block, revised and lower confidence | `re_index_revised.json` with `lower_confidence: true` and `previousEstimate` | revision banner, `Lower confidence` chip and its banner | W9 |
| block, fixed on | `fixed` true | switch checked, explanation shown | W9 |
| check card, ready | `re_index_check.json` + the property | tiles, banner question, four buttons | V8 |
| check card, the index moved less than 2 percent | the caller does not render the card | not this component | V8 caption |

**Open points for Claude (conflicts and MISSING). Antigravity reports, never decides:**
1. **R6 shows ten metrics; the payload supplies four.** Appreciation in rupees, CAGR, value per sq ft (needs area), last professional valuation, gross and net yield need fields (or client arithmetic, which is forbidden): the tiles are left out. Claude asks for a `metrics` block from the backend or approves client picks (the last professional valuation is only a pick from `valuations`).
2. **`illustrative` badge in R7**: read as the drawing's marker for an example number, not UI (unlike R10 and W10, where the red test requires the word). Confirm.
3. **Raw values in inputs**: the test needs `"13500000"` in the value input and `"2026-09-30"` in the date input, the drawing shows `₹1,38,00,000` and `21 Nov 2026`. The test wins.
4. **Index banner and block need the city** (`NHB RESIDEX Pune index`, `NHB Pune city index`) and the typed value and date (`from your value of ₹1.20 Cr on 15 Mar 2024`), plus the revision month (`NHB updated Mar 2026`) and a percent change (V8). None is in the `estimate` payload: MISSING (a `city`, `typed_value`, `typed_as_of`, `revised_in`, `change_percent` addition, or Claude approves the reduced text).
5. **`Other` source** has no backend value (item 4 of section 5). `Ready Reckoner` and `Index estimate` chips: the backend list has `ready_reckoner` and `index_estimate_accepted`.
6. **Names**: the drawing says `Purchase price` and the tab `Documents`; the foundation says `Purchase` (`assetsSharedCopy.source.purchase`) and `realEstateCopy.tabs` says `Notes`. The foundation wins; the tab strip is not built here.
7. **History badge colours**: R6 draws broker as blue and valuation report as green, purchase outlined; `SourceBadge` draws broker amber, valuation report green and purchase neutral. `SourceBadge` wins (read-only); report.
8. **Staleness nudge (R14)** and the property detail shell: no field, no card: MISSING (Claude).

## 7. Tokens

Map every value through `Docs/orchestration/gre-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (the tables below the generated sections). R6, R7 and V8 and W9 are drawn inside `div.inner` with `zoom: 0.945283` (a drawing artefact: read sizes as proportions). R6: a tile row `tiles big` with the first tile `hero` (green gradient tile, as in the A-R1 dashboard), then a two-column row `two`: the history panel (`table.mt`, the newest row bold) and the chart panel; the disclaimer is `mini-disc` below. R7: the sheet `div.sheet` over a scrim, `h5` title, a two-column field grid, the chips row, `Note`, the blue banner (`banner i`, `margin-top 10px`) with the `Use` action at the right (`.x`), the footer `flex-end` with `gap 8px`, `margin-top 12px`. V8: a panel with `h6` and a tile row of three, the amber banner (`banner w`, `margin-top 12px`), the button row `gap 8px`, `margin-top 10px`, wrapping. W9: a panel with `h6` and the badge, the figure `font: 700 26px var(--font-head)`, a hint line, an insight, then two banners and a panel with the switch row (`kv`). Radius 18 px, 10 px, 11 px and 14 px have no token (tokens are 8, 12 and 20 px): named fidelity differences, do not add a token. Paddings of 5, 9, 11 and 22 px are named differences; use `--space-*` where equal (4, 8, 12, 16, 24). The primary green button is the repo's existing green primary button (`components/Button.tsx` or `components/ui/button.tsx`, whichever the shipped A-R1 and A-X1 cards use; MISSING: Claude names it before sending); never write its gradient as hex. Plan colours map as in `token-map.md` (`--accent` is `--pos`, `--accent-ink` is `--pos-text`, `--info` has no exact live tint: use `--info-bg` and report).

### R6 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 1148 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 171 | 1408 | 964 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 213 | 1002 | 921 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 213 | 1002 | 921 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 213 | 802 | 921 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| tiles big | 242 | 382 | 752 | 331 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| two | 242 | 788 | 752 | 257 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| side | 17 | 213 | 200 | 921 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 788 | 448 | 257 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mock-annot | 16 | 1151 | 1408 | 70 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| tile hero | 242 | 382 | 370 | 226 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 18px |
| mt | 262 | 834 | 412 | 193 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 705 | 788 | 289 | 257 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| bar | 242 | 298 | 752 | 65 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| hsp | 243 | 493 | 368 | 113 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 230 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| tile  | 625 | 621 | 370 | 92 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mini-disc | 242 | 1064 | 752 | 43 | 11px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| tile  | 816 | 382 | 178 | 120 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile  | 625 | 382 | 178 | 120 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile  | 816 | 515 | 178 | 92 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile  | 625 | 515 | 178 | 92 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile  | 242 | 621 | 178 | 92 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile  | 433 | 621 | 178 | 92 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| v  | 260 | 418 | 334 | 40 | 40px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |

### R7 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 905 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 147 | 1408 | 744 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 189 | 1002 | 701 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 189 | 1002 | 701 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 189 | 802 | 701 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| scrim | 217 | 422 | 802 | 469 | 13.5px 400 | rgb(75, 75, 75) | rgba(8, 16, 12, 0.34) | 0px |
| sheet | 401 | 450 | 435 | 412 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 22px |
| side | 17 | 189 | 200 | 701 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 907 | 1408 | 70 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 342 | 752 | 80 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| chrome | 17 | 148 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 206 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| bar | 242 | 275 | 752 | 48 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 423 | 561 | 391 | 79 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| banner i | 423 | 716 | 391 | 78 | 13px 400 | rgb(37, 99, 235) | rgb(232, 240, 254) | 14px |
| chips | 423 | 578 | 391 | 61 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| fgrid | 423 | 493 | 391 | 58 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 423 | 649 | 391 | 58 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| in ph | 423 | 666 | 391 | 40 | 13.5px 400 | rgb(155, 155, 155) | rgb(255, 255, 255) | 12px |
| mocknote | 16 | 108 | 625 | 23 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 262 | 387 | 713 | 16 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| field | 423 | 493 | 186 | 58 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 628 | 493 | 186 | 58 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| ask | 252 | 215 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |
| in    | 423 | 511 | 186 | 40 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 628 | 511 | 186 | 40 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| logo | 30 | 208 | 173 | 38 | 17px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |

### V8 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 757 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 171 | 1408 | 572 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 213 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 213 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 213 | 802 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 365 | 752 | 280 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| side | 17 | 213 | 200 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 759 | 1408 | 70 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| tiles | 262 | 411 | 713 | 109 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 230 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| bar | 242 | 298 | 752 | 48 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mini-disc | 242 | 664 | 752 | 43 | 11px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| banner w | 262 | 540 | 713 | 41 | 13px 400 | rgb(180, 83, 9) | rgb(254, 243, 226) | 14px |
| tile  | 443 | 411 | 168 | 109 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile  | 625 | 411 | 168 | 109 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile  | 262 | 411 | 168 | 109 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| ask | 252 | 238 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |
| logo | 30 | 231 | 173 | 38 | 17px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| nv back | 30 | 272 | 173 | 35 | 13px 500 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv | 30 | 316 | 173 | 35 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv   | 30 | 354 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 392 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 431 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv   | 30 | 469 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv on  | 30 | 507 | 173 | 35 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |

### W9 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 870 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 171 | 1408 | 642 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 213 | 1002 | 599 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 213 | 1002 | 599 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 213 | 802 | 599 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 359 | 752 | 220 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mock-annot | 16 | 828 | 1408 | 113 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| side | 17 | 213 | 200 | 599 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 692 | 752 | 93 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 230 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| banner w | 242 | 635 | 752 | 41 | 13px 400 | rgb(180, 83, 9) | rgb(254, 243, 226) | 14px |
| bar | 242 | 298 | 752 | 41 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| banner i | 242 | 579 | 752 | 41 | 13px 400 | rgb(37, 99, 235) | rgb(232, 240, 254) | 14px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| insight | 262 | 466 | 713 | 37 | 12.5px 400 | rgb(75, 75, 75) | rgb(245, 245, 245) | 12px |
| kv | 262 | 710 | 713 | 37 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 262 | 438 | 713 | 16 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 262 | 750 | 713 | 16 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| ask | 252 | 238 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |
| seg | 758 | 308 | 236 | 32 | 13.5px 400 | rgb(75, 75, 75) | rgb(245, 245, 245) | 99px |
| logo | 30 | 231 | 173 | 38 | 17px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| nv back | 30 | 272 | 173 | 35 | 13px 500 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv | 30 | 316 | 173 | 35 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv   | 30 | 354 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 392 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 431 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |

## 9. Accessibility and keyboard

`PropertyValuationTab`: a real table with `th scope="col"`; the chart has an `ariaLabel` built from `Value over time`; the update action is a native button. `UpdateValueSheet`: the `Modal` traps focus and closes on `Escape`; every input has a real label (`htmlFor` and `useId`); the required marks are inside the label text; chips are buttons with `aria-pressed`; `Save value` is a native disabled button, and a short reason for the disabled state is exposed with `aria-describedby` only if a drawn string exists (none does: MISSING, do not invent); the banner is not a live region. `IndexEstimateBlock`: the switch has a visible focus ring (`--ui-focus`) and `aria-checked`; the revision and lower-confidence banners are `role="status"`. `IndexCheckCard`: the four actions are native buttons in the drawn order; the order of focus is Keep, Use, Enter, rate per sq ft. Respect `prefers-reduced-motion` for any motion you add (none is drawn).

## 10. Red tests and fixtures

**Red tests: handoff H-RT5** (`Docs/orchestration/2026-12-10-gre-h-rt5-handoff.md`; merged on `batch/gre`; read the file before you build: it is the contract).

| Test file | Test name (exact) | Component under test | Status when you start |
|---|---|---|---|
| `frontend/src/features/real-estate/PropertyValuationTab.test.tsx` | `valuation tab shows value, source badge, index estimate and net value (R6)` | `PropertyValuationTab` | red: module missing |
| same | `update sheet Save disabled until a source chip is chosen (R7)` | `UpdateValueSheet` | red: module missing |
| same | `index label shows quarter and "Lower confidence" chip (W9)` | `IndexEstimateBlock` | red: module missing |
| same | `"Keep my value fixed" toggle (W9)` | `IndexEstimateBlock` | red: module missing |
| same | `one-tap check buttons Keep, Use, Enter, "I know the rate per sq ft" (V8)` | `IndexCheckCard` | red: module missing |

**Fixtures (merged, read-only, in `frontend/src/features/real-estate/fixtures/`):** `re_property_valuation.json` (`property.current_value "13500000"`, `net_value "9000000"`, `loans "4500000"`, `source_label "self"`, four valuations), `re_update_value_sheet.json` (`{ value "13500000", as_of "2026-09-30", source "self", note null }`), `re_index_check.json` (`estimate.value "13800000"`, `source_label "NHB RESIDEX Pune · Jun 2026"`), `re_index_revised.json` (`estimate.value "14000000"`, `revised true`). All four are byte-identical backend goldens. Show each of the five tests failing for the stated reason (the component file is missing), build only the allowed files until they pass, run the commands in section 12. **You make the red tests green and add no test the packet does not name.** If a test and the mockup disagree, build to the test and list the difference in your report; do not edit a test.

## 11. Allowed and forbidden files

**Allowed to create (only these), all under `frontend/src/features/real-estate/`:** `PropertyValuationTab.tsx`, `UpdateValueSheet.tsx`, `IndexEstimateBlock.tsx`, `IndexCheckCard.tsx`, `realEstateValuationCopy.ts` (exactly the NEW keys of section 4). A `<Component>.props.ts` only if you need a shared type file (list it in the report). Styling uses the repo's Tailwind class pattern with token variables, as `StatusChip.tsx` and `SourceBadge.tsx` do; **no new stylesheet and no CSS module.** **Allowed to edit: none.**

**Forbidden (read and import only):** `backend/**`; `frontend/src/shell/**`; `frontend/src/lib/**` (`format.ts`, `dataDates.ts`, `featureFlags.ts`); `frontend/src/components/**` (`Modal`, `Button`, `LineAreaChart`); `frontend/src/features/assets-shared/**` (`SourceBadge`, `StatusChip`, the copy files); `goldCopy.ts`, `realEstateCopy.ts` (imported, never edited); every red-test file and fixture; `package.json` and lockfiles (no new dependency); every existing screen. A file you need outside the list is reported, not edited. Also forbidden: every other component of `features/real-estate` (cards A-R1, A-R2, A-R4, A-R5) and `features/real-estate/{api.ts,types.ts,hooks.ts}` if present.

## 12. Commands

Only `bash Docs/orchestration/wave-fe-check.sh ag-gre-r3 test src/features/real-estate/PropertyValuationTab.test.tsx src/features/real-estate/realEstateCopy.test.ts src/features/assets-shared/assetsSharedCopy.test.ts`, then `... ag-gre-r3 types`, `... ag-gre-r3 lint src/features/real-estate`, and `... ag-gre-r3 build` at the end. Do not pass the directory `src/features/real-estate` to the test command (it would run other cards' tests). No other command. They run in WSL on a mirror of your folder. You never run a git command that changes anything; read-only `git status`, `git diff`, `git log` are fine.

## 13. Report block

```
ANTIGRAVITY REPORT: A-R3
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Gold and Real Estate (Antigravity), card A-R3. Folder to open: C:\Users\Dell\ag-gre-r3. Branch: ag/gre-r3. This is a NEW folder and project, cut from batch/gre. Read, in order: 1. Docs/orchestration/ui-common-rules-antigravity.md  2. Docs/orchestration/wave-common-rules.md  3. Docs/orchestration/2026-12-10-gre-common-rules.md  4. this packet, top to bottom (Docs/orchestration/2026-12-10-gre-a-r3-packet.md), then the red tests listed in section 10 and their fixtures. Show the tests failing for the stated reason, build only the files allowed in section 11 until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13, and nothing else. Build only the four components of section 3: PropertyValuationTab, UpdateValueSheet, IndexEstimateBlock, IndexCheckCard, plus realEstateValuationCopy.ts. Build no tile, line or button that the payload cannot supply (section 3 lists them); report each. The mockup wins over every sentence in the packet, except where a red test and the mockup disagree: then the test wins and you report the difference; never edit a test. If a field, string or file is missing (every item marked MISSING), stop and report that item and finish the rest; do not invent it. Use only the strings of section 4, verbatim, through the new copy file and the existing keys; any other string goes under strings flagged NEW and stays out of the code. Components are presentational: props in, callbacks out, no fetch, no hooks that fetch (Claude wires them). Money is a decimal string end to end: never toFixed, Number or float arithmetic (the only exception is a chart's plotting values). No literal colours, sizes, radii or spacing: tokens only. Do not edit any file outside section 11. Never run a git command that changes anything. Do not touch backend/** or the shell.
```

## Appendix A. Reference markup (verbatim, light)

### R6 state 1

```html
<div id="mk-estate" class="mkroot"><div class="mockhead"><span class="id">R6</span><h3>Property detail: valuation tab</h3></div><p class="mocknote">Ten property metrics, source badge, staleness nudge, history. Tabs for Valuation, Rent, Loan and Documents (notes).</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup R6</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span><span class="new">Live</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><div class="hint">Real Estate › Residential</div><h5>Baner Flat · Pune</h5><div class="sub">Mr X 50% · Mrs X 50% · Rented · 1,200 sq ft carpet</div></div><div style="display:flex;gap:6px;align-items:center"><span class="badge">Rented</span><span class="mb g">Update value</span></div></div>
  <div class="tiles big"><div class="tile hero"><div class="l">Current value</div><div class="v ">₹1.35 Cr</div><div class="s">Self-estimated · 30 Sep 2026</div><div class="hsp"><svg viewBox="0 0 300 90" preserveAspectRatio="none" aria-hidden="true"><polygon points="0,90 0.0,80.0 27.3,75.7 54.5,76.8 81.8,67.2 109.1,60.8 136.4,61.9 163.6,52.3 190.9,45.9 218.2,48.0 245.5,36.3 272.7,28.8 300.0,16.0 300,90" fill="var(--hue)" fill-opacity=".13"></polygon><polyline points="0.0,80.0 27.3,75.7 54.5,76.8 81.8,67.2 109.1,60.8 136.4,61.9 163.6,52.3 190.9,45.9 218.2,48.0 245.5,36.3 272.7,28.8 300.0,16.0" fill="none" stroke="var(--hue)" stroke-width="2.2" stroke-linejoin="round" vector-effect="non-scaling-stroke"></polyline></svg></div></div><div class="tile "><div class="l">Last professional valuation</div><div class="v ">₹1.22 Cr</div><div class="s">Valuation report · 31 Mar 2025</div></div><div class="tile "><div class="l">Value per sq ft</div><div class="v ">₹11,250</div><div class="s">on 1,200 sq ft carpet</div></div><div class="tile "><div class="l">Net property value</div><div class="v pos">₹90.0 L</div><div class="s">after ₹45.0 L loan</div></div><div class="tile "><div class="l">Invested cost</div><div class="v ">₹83.0 L</div><div class="s">incl. stamp duty, renovation</div></div><div class="tile "><div class="l">Appreciation</div><div class="v pos">₹52.0 L</div><div class="s">62.65%</div></div><div class="tile "><div class="l">CAGR</div><div class="v ">9.62% p.a.</div><div class="s">5.30 years held</div></div><div class="tile "><div class="l">Yield gross · net</div><div class="v ">4.00% · 3.41%</div><div class="s">on current value</div></div></div>
  <div class="tabsm"><span class="on">Valuation</span><span>Rent</span><span>Loan</span><span>Documents</span></div>
  <div class="two"><div class="panel"><h6>Valuation history <span class="hint">never overwritten</span></h6><table class="mt"><thead><tr><th>Date</th><th style="text-align:right">Value</th><th>Source</th><th>By</th></tr></thead><tbody><tr><td>30 Sep 2026</td><td style="text-align:right"><b>₹1,35,00,000</b></td><td><span class="badge">Self-estimated</span></td><td class="m">Client</td></tr><tr><td>31 Mar 2025</td><td style="text-align:right">₹1,22,00,000</td><td><span class="badge ok">Valuation report</span></td><td class="m">Advisor</td></tr><tr><td>31 Mar 2023</td><td style="text-align:right">₹98,00,000</td><td><span class="badge i">Broker estimate</span></td><td class="m">Advisor</td></tr><tr><td>15 Jun 2021</td><td style="text-align:right">₹75,00,000</td><td><span class="badge o">Purchase price</span></td><td class="m">System</td></tr></tbody></table></div><div class="panel"><h6>Value over time</h6><svg viewBox="0 0 220 44" width="100%" height="44" preserveAspectRatio="none" aria-hidden="true"><polyline points="0.0,40.0 31.4,39.4 62.9,35.8 94.3,26.2 125.7,22.6 157.1,11.8 188.6,8.2 220.0,4.0" fill="none" stroke="var(--accent)" stroke-width="2" stroke-linejoin="round"></polyline></svg><div class="hint">₹ lakh · from the history on the left</div></div></div><div class="mini-disc">Property values are estimates based on the source and date shown and may differ from the price achievable on sale. Ready Reckoner and third-party values are reference figures only. Rental yields are gross or net as labelled and do not account for taxes. This is not a valuation report.</div></div></div></div></div><div class="mock-annot"><div><i>1</i><span><b>Update value</b> is the primary action; it opens the sheet in R7.</span></div><div><i>2</i><span>If the newest value is older than 12 months the card and this page show "Value last updated 14 months ago · Update" (R14).</span></div><div><i>3</i><span>Documents tab holds a notes field in v1, not file uploads (Q12).</span></div></div></div>
```

### R7 state 1

```html
<div id="mk-estate" class="mkroot"><div class="mockhead"><span class="id">R7</span><h3>Update value sheet</h3></div><p class="mocknote">Value, date and source together. A suggested estimate is offered, never applied silently.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup R7</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span><span class="new">Live</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><h5>Baner Flat · Pune</h5><div class="sub">Valuation</div></div><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><span class="mb g"><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Update value</span></div></div><div class="panel" style="opacity:.55"><h6>Valuation history</h6><div class="hint">dimmed behind the sheet</div></div><div class="scrim"><div class="sheet"><h5 style="margin:0 0 10px;font-family:var(--font-head);color:var(--text)">Update value</h5><div class="fgrid"><div class="field"><label>Current estimated value *</label><div class="in   "><span>₹1,38,00,000</span></div></div><div class="field"><label>Valuation date *</label><div class="in   "><span>21 Nov 2026</span></div></div></div><div class="field" style="margin-top:10px"><label>Source *</label><div class="chips"><span class="on">Self-estimated</span><span class="">Broker estimate</span><span class="">Valuation report</span><span class="">Ready Reckoner</span><span class="">Index estimate</span><span class="">Other</span></div></div><div class="field" style="margin-top:10px"><label>Note</label><div class="in ph">For example, broker name or report reference</div></div><div class="banner i" style="margin-top:10px"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M12 11v5M12 8h.01"></path></svg><span>NHB RESIDEX Pune index suggests about <b>₹1.31 Cr</b> <span class="badge o">illustrative</span>. Your value moved with the city index; your home may differ.</span><span class="x">Use</span></div><div style="display:flex;justify-content:flex-end;gap:8px;margin-top:12px"><span class="mb">Cancel</span><span class="mb g">Save value</span></div></div></div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>Save stays disabled until source is chosen. Choosing "Index estimate" labels the row "Estimated from the NHB RESIDEX Pune index".</span></div><div><i>2</i><span>The sheet writes one append-only <code>asset_valuations</code> row.</span></div></div></div>
```

### V8 state 1

```html
<div id="v2mocks" class="mkroot"><div class="mockhead"><span class="id">V8</span><h3>When the index moves: one-tap check</h3></div><p class="mocknote">A new index quarter moved the estimate more than 2% from the user's value. The card asks once; nothing changes without an answer.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup V8</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span><span class="new">Live</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><h5>Real Estate</h5><div class="sub">Family combined</div></div><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><span class="mb g"><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add property</span></div></div><div class="panel"><h6>Flat · Baner <span class="badge o">Self-estimated · Sep 2026</span></h6><div class="tiles"><div class="tile "><div class="l">Current value</div><div class="v ">₹1.35 Cr</div><div class="s">Self-estimated · 30 Sep 2026</div></div><div class="tile "><div class="l">Index estimate</div><div class="v ">₹1.40 Cr</div><div class="s">NHB RESIDEX Pune · Jun 2026</div></div><div class="tile "><div class="l">Net value</div><div class="v ">₹0.90 Cr</div><div class="s">after ₹45.0 L loan</div></div></div>
  <div class="banner w" style="margin-top:12px"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M12 11v5M12 8h.01"></path></svg><span>Prices in Pune moved 3.7% since your last value. <b>Still about ₹1.35 Cr?</b></span></div><div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap"><span class="mb">Keep ₹1.35 Cr</span><span class="mb g">Use ₹1.40 Cr</span><span class="mb">Enter a new value</span><span class="mb">I know the rate per sq ft</span></div></div><div class="mini-disc">Property values are estimates based on the source and date shown and may differ from the price achievable on sale. Ready Reckoner and third-party values are reference figures only. Rental yields are gross or net as labelled and do not account for taxes. This is not a valuation report.</div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>"Use ₹1.40 Cr" appends a valuation with source "Index estimate (accepted)". "Keep" records the confirmation date, which resets the staleness nudge.</span></div><div><i>2</i><span>Owner decision N2 (decided): net worth follows the index continuously from the typed value’s date, with a "keep my value fixed" switch. The one-tap check compares with the last typed value.</span></div></div></div>
```

### W9 state 1

```html
<div id="mk-w" class="mkroot"><div class="mockhead"><span class="id">W9</span><h3>Index estimate: the quarter, the confidence and a revision</h3></div><p class="mocknote">The label always names the index and quarter. Older estimates are marked lower confidence, and when NHB revises a number the user is told why a value moved.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup W9</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span><span class="new">Live</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><div class="hint">Real Estate › Flat · Pune</div><h5>Value</h5></div><span class="seg"><span class="on">Valuation</span><span>Rent</span><span>Loan</span><span>Notes</span></span></div><div class="panel"><h6>Estimated value <span class="badge o">Estimated</span></h6><div style="font:700 26px var(--font-head);color:var(--text)">₹1.39 Cr</div><div class="hint">NHB RESIDEX Pune · Jun 2026 · from your value of ₹1.20 Cr on 15 Mar 2024</div><div class="insight">Your value moved with the NHB Pune city index; your home may differ. This is not a valuation.</div><div style="margin-top:10px"><svg viewBox="0 0 420 48" width="100%" height="48" preserveAspectRatio="none" aria-hidden="true"><polyline points="0.0,44.0 60.0,39.0 120.0,36.5 180.0,31.5 240.0,24.0 300.0,19.0 360.0,11.5 420.0,4.0" fill="none" stroke="var(--muted)" stroke-width="2" stroke-linejoin="round"></polyline></svg></div></div>
  <div class="banner i"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M12 11v5M12 8h.01"></path></svg><span><b>The index was revised.</b> NHB updated Mar 2026, so this estimate moved from ₹1.38 Cr to ₹1.39 Cr.</span></div><div class="banner w"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l10 18H2z"></path><path d="M12 10v5M12 18h.01"></path></svg><span>Estimates that reach back more than 10 years are marked <span class="badge o">Lower confidence</span>. Nothing is estimated before Jun 2013.</span></div><div class="panel"><div class="kv">Keep my value fixed<b><span class="chips" style="display:inline-flex"><span>On</span><span class="on">Off</span></span></b></div><div class="hint" style="margin-top:4px">With this on, net worth uses your typed value, however old, and we keep reminding you.</div></div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>The index is applied continuously from the typed value’s date, not as a jump at 12 months (owner, 10 Dec). Each new quarter moves net worth. <b>New wording, needs owner approval before any packet.</b></span></div><div><i>2</i><span>A quarter’s index is placed mid-quarter; only the assessment series is used. A revised first-published value is kept and the change is shown here.</span></div><div><i>3</i><span>Never forecasts beyond the latest published quarter.</span></div></div></div>
```
