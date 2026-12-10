# Antigravity packet A-R1: Property dashboard, empty state, growth chart, card variants (R1, R2, R12, R13)

**DRAFT** (10 Dec 2026). Not ready to send. It stays DRAFT until (1) the H-RT4 red tests are merged into `batch/gre` and the test file paths in section 10 are confirmed against them, (2) a fixture check is done (the four golden payloads are copied into `frontend/src/features/real-estate/fixtures/` and the packet's field table is checked against them and against H-FE1b's `types.ts`, `api.ts` and `hooks.ts`, which are not in the tree yet), (3) H-FE1b is merged, (4) Claude has added the NEW copy keys of section 4 and the owner has approved their wording, and (5) the owner has answered the open points after section 6. No composed screen is involved: R1, R2, R12 and R13 are drawn mockups.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-gre-r1`. Branch: `ag/gre-r1`. New folder and project. Cut from `batch/gre`.

## 1. Status and parent
Plan card A-R1 (`Docs/superpowers/plans/2026-12-10-gold-real-estate-frontend-packets-plan.md`, "Card A-R1"; packet standard "Task FM-3"). Test id prefix `re-<screen>-<element>` (property). Red tests: handoff `Docs/orchestration/2026-12-10-gre-h-rt4-handoff.md` (H-RT4, branch `batch/gre-h-rt4`; its "Correction" section fixes the component names used here). Back end merged on `batch/gre`: `backend/app/api/real_estate.py` (`GET /real-estate/dashboard`, `GET /real-estate/properties/{id}/growth`; golden payloads `backend/tests/fixtures/gre/payloads/re_dashboard_family.json`, `re_empty.json`, `re_growth.json`, `re_card_variants.json`). Foundation merged and used: H-FE1a (`frontend/src/lib/format.ts`, `lib/dataDates.ts`, `features/assets-shared/*`, `features/real-estate/realEstateCopy.ts`). **Not merged yet (checked 10 Dec): H-FE1b** (`features/real-estate/api.ts`, `types.ts`, `hooks.ts`, `fixtures/*.json` do not exist in the tree). **Out of this card:** the add-property flow and its button target (A-R2), the property detail page, valuation, loan and rent panels (A-R3, A-R4, A-R5), the sidebar, Investments rows, Add Data and consent screen (A-X1), the Home donut (A-X2).

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| R1 | 1 | `Docs/orchestration/gre-mockups/R1/01-eight-headline-numbers-allocation-by-property-group-property-cards-the-weakest-e.html` | `Docs/orchestration/gre-mockups/R1/01-eight-headline-numbers-allocation-by-property-group-property-cards-the-weakest-e.png` | `Docs/orchestration/gre-mockups/R1/01-eight-headline-numbers-allocation-by-property-group-property-cards-the-weakest-e.tree.json` |
| R2 | 1 | `Docs/orchestration/gre-mockups/R2/01-a-balance-sheet-module-not-a-property-manager-one-primary-action-and-a-time-prom.html` | `Docs/orchestration/gre-mockups/R2/01-a-balance-sheet-module-not-a-property-manager-one-primary-action-and-a-time-prom.png` | `Docs/orchestration/gre-mockups/R2/01-a-balance-sheet-module-not-a-property-manager-one-primary-action-and-a-time-prom.tree.json` |
| R12 | 1 | `Docs/orchestration/gre-mockups/R12/01-built-from-valuation-history-for-each-year-end-the-latest-value-on-or-before-it.html` | `Docs/orchestration/gre-mockups/R12/01-built-from-valuation-history-for-each-year-end-the-latest-value-on-or-before-it.png` | `Docs/orchestration/gre-mockups/R12/01-built-from-valuation-history-for-each-year-end-the-latest-value-on-or-before-it.tree.json` |
| R13 | 1 | `Docs/orchestration/gre-mockups/R13/01-cards-hide-what-does-not-apply-instead-of-showing-zeros.html` | `Docs/orchestration/gre-mockups/R13/01-cards-hide-what-does-not-apply-instead-of-showing-zeros.png` | `Docs/orchestration/gre-mockups/R13/01-cards-hide-what-does-not-apply-instead-of-showing-zeros.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: `/investments/real-estate` in the plan card. **Conflict with the code:** the live shell route is `portfolio-real-estate`, path `/portfolio/real-estate` (`paths.realEstate()` in `frontend/src/shell/nav/paths.ts`), `status: "placeholder"`. This card builds the page component only; Claude flips the route live after review and settles the path. The address carries no filters in this card. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY these regions, from **R1 state 1** (the numbered notes 1 to 5 below it say what each holds), **R2 state 1**, **R12 state 1** and **R13 state 1**. The mockup draws the app shell around R1, R2 and R12 (sidebar, top bar, Family combined selector): do not build it.

**From R1 (the page, with properties):**
1. **Page header** (`PageLayout`): title `realEstateCopy.title` (`Real Estate`); under it the sub-line `Values as entered · source and date on every card` (NEW key, section 4); the action button `realEstateCopy.add` (`Add property`). The button calls a prop `onAddProperty`; the add flow is A-R2 and is not built here.
2. **`RealEstateTiles`** (R1 `div.tiles.big`): the hero tile `Total property value` (the first tile, larger, with the small area sparkline drawn in the mockup, `div.hsp`) then the other tiles in the drawn order. Section 5 says which tiles have API data. **Tiles with data (build):** Total property value (`tiles.current_value`, sub-line `<n> properties` where n is `properties.length`), Property loans (`tiles.loans`), Net real estate wealth (`tiles.net_value`, positive tone, sub-line `flows to net worth`), Annual rental income (`tiles.annual_rent`), Total invested cost (`tiles.invested`, sub-line `incl. stamp duty etc.`). **Tiles the API cannot fill (render nothing, never an empty box, never a zero):** Overall appreciation (the drawing's big figure is value minus cost, which the API does not send; only `tiles.appreciation_pct` exists), Share of tracked wealth, and the sub-lines `LTV 24.7%` and `4.83% on rented`. **Oldest valuation** (`14 months`, names the property): MISSING decision, see the open points after section 6, point 4. The hero sparkline has no data source in the API (it is drawn from nothing the payload carries): MISSING, draw no sparkline.
3. **`PropertyCard` grid** (R1 `div.panel` headed `Properties`, then `div.pcards`): one `PropertyCard` per entry of `properties`, in the API's order (the API already sorts by value, largest first).
4. **`RealEstateGrowthChart` panel** (R1 `div.panel` headed `Growth over time`, with the chart and the three-item legend). The same component is the full-width chart of R12 (see below).
5. **Disclaimer line** (R1 `div.mini-disc`): `realEstateCopy.disclaimer`, verbatim.

**Not built in this card (the mockup draws them; the plan card names no component for them and the API has no field for them; build nothing, render nothing):** the `Gross | Net of loans` switch in the header; the `By property group` donut; the `Rented, by yield` table; the `Gross vs net` panel and its sentence; the three selects `Group: All`, `Use: All`, `Sort: Value`; the Family combined selector (shell). See the open points after section 6, points 1 to 3.

**From R13 (`PropertyCard` variants, a narrow frame: it is the card's own layout, not mobile):** the card hides what does not apply instead of showing zeros. **Under construction** (`possession_status = under_construction`): badge `Under construction` (info tone), big figure, a plain badge `Amount paid so far` instead of the source badge, then only `Growth –` and `Yield –` and the note `Growth and yield appear after possession.` (no Loan, no Net value row, no Rent row). **Vacant** (`occupancy = vacant`): badge `Vacant` (warn tone), source badge with date, then `Rent` with the text `Not rented · add rent`, `Loan` (`none` when there is no loan) and `Net value`; no Growth row is drawn for this card in the mockup. **Plot** (`group = land`): badge `Land`, sub-line `Land · Agricultural · 2 acre`, a warn-tone stale badge `Value last updated 14 months ago · Update`, then `Growth` and `Rent` with the text `Lease optional`; no Loan, no Net value row. The mockup's closing line `Example cards, not in the PDFs.` is a drawing caption: do not build it.

**From R12 (`RealEstateGrowthChart`, full width):** a panel with the title `Growth over time`, the sub-line `Family · all properties`, a three-way switch `Gross | Net | Both` and a select `All years`, then the chart (three series: gross value, net of loans, invested cost as a STEP line), the three-item legend and a text alternative for screen readers. The mockup's closing line `Chart has a table alternative for screen readers. Numbers illustrative.` is a drawing caption: build the table alternative, not the sentence.

**From R2 (`RealEstateEmptyState`):** when the family has no property. Header: the same title and the sub-line `Nothing added yet`, the `Add property` action. Body, one centred block: the heading `Add your first property in 2 to 3 minutes`, the paragraph `Eight fields are enough to see value, growth and what it adds to family wealth. Rent and loans can wait.` (see open point 5: the add flow is four typed fields), three small option blocks (`What you will need`, `Do not have a value?`, `Loans and rent`, each with its hint line) and the button `Add property`. There is NO upload option, on purpose (R2 note 1).

### R1 state 1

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
Values as entered · source and date on every card
Gross
Net of loans
Add property
Total property value
₹8.50 Cr
5 properties
Property loans
₹2.10 Cr
LTV 24.7%
Net real estate wealth
₹6.40 Cr
flows to net worth
Annual rental income
₹18.60 L
4.83% on rented
Total invested cost
₹5.20 Cr
incl. stamp duty etc.
Overall appreciation
₹3.30 Cr
63.5% on cost
Share of tracked wealth
72.7%
net basis · of ₹8.80 Cr
Oldest valuation
14 months
Plot · Lonavala
By property group
gross value
Residential
₹4.25 Cr
50%
Commercial
₹2.50 Cr
29.4%
Land
₹1.75 Cr
20.6%
Rented, by yield
Office · Andheri E
5.37%
Shop · FC Road
5.00%
Baner Flat
4.00%
Weighted: ₹18.60 L ÷ ₹3.85 Cr = 4.83%. All real estate: 2.19%.
Gross vs net
Gross value
₹8.50 Cr
Loans
−₹2.10 Cr
Net
₹6.40 Cr
Gross exposure is 60.1% of assets; net is 72.7% of tracked wealth.
Properties
Group: All ▾
Use: All ▾
Sort: Value ▾
Baner Flat · Pune
Residential · Flat
Rented
₹1.35 Cr
Self-estimated · 30 Sep 2026
Growth
62.7%
Rent / yr
₹5.40 L
Loan
₹0.45 Cr
Net value
₹0.90 Cr
Family home · Kothrud
Residential · House
Self-occupied
₹2.90 Cr
Valuation report · Mar 2025
Growth
81.3%
Rent / yr
–
Loan
₹1.00 Cr
Net value
₹1.90 Cr
Office · Andheri E
Commercial · Office
Rented
₹1.90 Cr
Broker estimate · Mar 2024
Growth
35.7%
Rent / yr
₹10.20 L
Loan
₹0.65 Cr
Net value
₹1.25 Cr
Shop · FC Road
Commercial · Shop
Rented
₹0.60 Cr
Self-estimated · Jun 2026
Growth
62.2%
Rent / yr
₹3.00 L
Loan
none
Net value
₹0.60 Cr
Plot · Lonavala
Land · Non-agricultural
Land
₹1.75 Cr
Self-estimated · Jul 2025
Growth
75.0%
Rent / yr
–
Loan
none
Net value
₹1.75 Cr
Growth over time
illustrative
0
₹3 Cr
₹6 Cr
₹9 Cr
2021
2022
2023
2024
2025
2026
Gross value
Net of loans
Invested cost (steps up on purchase)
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
span.seg |
span |
span.on |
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
div.v.neg |
div.s |
div.three |
div.panel |
h6 |
span.hint |
div.donutwrap |
div | flex:1; min-width:130px
div.legrow |
span |
span |
small |
div.legrow |
span |
span |
small |
div.legrow |
span |
span |
small |
div.panel |
h6 |
table.mt |
tbody |
tr |
td |
td | text-align:right
b |
tr |
td |
td | text-align:right
b |
tr |
td |
td | text-align:right
b |
div.hint |
div.panel |
h6 |
div.kv |
b |
div.kv |
b |
div.kv |
b |
div.insight |
div.panel |
h6 |
span | display:flex; gap:6px; flex-wrap:wrap
span.sel |
span.sel |
span.sel |
div.pcards |
div.pcard |
div.hd |
div |
div.nm |
div.lc |
span.badge |
div.big |
div.lc |
span.badge |
div | margin-top:8px
div.kv |
b.pos |
div.kv |
b |
div.kv |
b |
div.kv |
b |
div.pcard |
div.hd |
div |
div.nm |
div.lc |
span.badge |
div.big |
div.lc |
span.badge.ok |
div | margin-top:8px
div.kv |
b.pos |
div.kv |
b |
div.kv |
b |
div.kv |
b |
div.pcard |
div.hd |
div |
div.nm |
div.lc |
span.badge |
div.big |
div.lc |
span.badge.w |
div | margin-top:8px
div.kv |
b.pos |
div.kv |
b |
div.kv |
b |
div.kv |
b |
div.pcard |
div.hd |
div |
div.nm |
div.lc |
span.badge |
div.big |
div.lc |
span.badge |
div | margin-top:8px
div.kv |
b.pos |
div.kv |
b |
div.kv |
b |
div.kv |
b |
div.pcard |
div.hd |
div |
div.nm |
div.lc |
span.badge |
div.big |
div.lc |
span.badge.w |
div | margin-top:8px
div.kv |
b.pos |
div.kv |
b |
div.kv |
b |
div.kv |
b |
div.panel | margin-top:14px
h6 |
span.hint |
svg |
text |
text |
text |
text |
text |
text |
text |
text |
text |
text |
div.legend | margin:4px 0 0
span |
span |
span |
div.mini-disc |

Notes:
1. Net tile "flows to net worth" uses family share of net value, so a property co-owned with an outsider counts only the family's part.
2. Source badge on every card: grey self-estimated, green report or API, amber when the value is older than the limit, outlined for Ready Reckoner.
3. Growth chart never mistakes a purchase for growth: cost is a step line.
4. Oldest valuation tile drives the 12-month update habit.
5. Chart numbers are illustrative; real ones come from asset_valuations history.
```

### R2 state 1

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
Nothing added yet
Add property
Add your first property in 2 to 3 minutes
Eight fields are enough to see value, growth and what it adds to family wealth. Rent and loans can wait.
What you will need
Name, type, who owns it, city, purchase price and date, and today's estimated value.
Do not have a value?
We start at the purchase price and can keep it moving with the NHB RESIDEX city index (50 cities).
Loans and rent
Optional. Add them now or later from the property page.
Add property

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
div.empty |
b |
div.opts |
div |
b |
span.hint |
div |
b |
span.hint |
div |
b |
span.hint |
div | margin-top:16px
span.mb.g |

Notes:
1. No upload option, on purpose: there is no statement for property.
```

### R12 state 1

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
Growth over time
Family · all properties
Gross
Net
Both
All years ▾
0
₹3 Cr
₹6 Cr
₹9 Cr
2021
2022
2023
2024
2025
2026
Gross value
Net of loans (loan balance history estimated from EMI where not updated)
Invested cost
Chart has a table alternative for screen readers. Numbers illustrative.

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
span.seg |
span |
span.on |
span |
span.sel |
div.panel |
svg |
text |
text |
text |
text |
text |
text |
text |
text |
text |
text |
div.legend | margin:4px 0 0
span |
span |
span |
div.hint |

Notes:
1. Uses the same visx or d3-shape approach as the existing wealth graph. Step line for cost.
```

### R13 state 1

```text
Strings:
Tower B · Wakad
Residential · Flat
Under construction
₹38.0 L
Amount paid so far
Growth
–
Yield
–
Growth and yield appear after possession.
Flat · Hinjewadi
Residential · Flat
Vacant
₹62.0 L
Self-estimated · Aug 2026
Rent
Not rented · add rent
Loan
none
Net value
₹62.0 L
Farm plot · Mulshi
Land · Agricultural · 2 acre
Land
₹90.0 L
Value last updated 14 months ago · Update
Growth
50.0%
Rent
Lease optional
Example cards, not in the PDFs.

Elements:
div.mock.narrow |
div.chrome |
span |
div.inner | padding:18px
div.pcards |
div.pcard |
div.hd |
div |
div.nm |
div.lc |
span.badge.i |
div.big |
div.lc |
span.badge |
div | margin-top:8px
div.kv |
b |
div.kv |
b |
div.hint |
div.pcard |
div.hd |
div |
div.nm |
div.lc |
span.badge.w |
div.big |
div.lc |
span.badge |
div | margin-top:8px
div.kv |
b |
div.kv |
b |
div.kv |
b |
div.pcard |
div.hd |
div |
div.nm |
div.lc |
span.badge |
div.big |
div.lc |
span.badge.w |
div | margin-top:8px
div.kv |
b.pos |
div.kv |
b |
div.hint | margin-top:8px

Notes:
1. Staleness chip is amber, text plus colour. Limits are configurable (12 months value, 6 months loan).
```

## 4. Every string, verbatim

All strings by key in `realEstateCopy.ts`, `assetsSharedCopy.ts` and the foundation formatters (read-only for you). The numbers, names and dates in the mockup are illustrative: they come from the API payload, never from copy. A string the mockup shows that has no key is reported under "strings flagged NEW" and left out of the code (a `TODO(copy)` placeholder is Claude's, not yours).

**Already keyed and reused (import, never retype):**
- `realEstateCopy.title` (`Real Estate`), `realEstateCopy.add` (`Add property`), `realEstateCopy.tiles[0..4]` (`Total property value`, `Property loans`, `Net real estate wealth`, `Annual rental income`, `Total invested cost`), `realEstateCopy.disclaimer` (identical to the R1 footer text), `realEstateCopy.selfEstimated`, `realEstateCopy.valuationReport`.
- `assetsSharedCopy.source.*` through `SourceBadge` (`Self-estimated`, `Valuation report`, `Broker estimate`, `Ready Reckoner`, `Index estimate`), `assetsSharedCopy.status.lower_confidence` through `StatusChip` (`Lower confidence`).

**NEW copy keys Claude must add to `realEstateCopy.ts` before this packet goes out (text exactly as the drawing; the red-test handoff adds an exact-match test per key; none is typed by you):**
- Page: `subtitle` "Values as entered · source and date on every card"; `emptySubtitle` "Nothing added yet"; `propertiesHeading` "Properties"; `growthHeading` "Growth over time"; `growthSubtitle` "Family · all properties".
- Tile sub-lines: `propertyCount` "{n} properties" (the drawing shows only the plural; `1 property` is NEW with no mockup text, owner to approve); `netFlows` "flows to net worth"; `investedIncl` "incl. stamp duty etc.".
- Card labels: `growth` "Growth"; `rentPerYear` "Rent / yr"; `rent` "Rent"; `yield` "Yield"; `loan` "Loan"; `netValue` "Net value"; `loanNone` "none"; `notRented` "Not rented · add rent"; `leaseOptional` "Lease optional"; the missing-figure dash is the en dash `–` the drawing prints (open point 6: the foundation formatters print `—`).
- Badges: `occupancy.rented` "Rented", `occupancy.self_occupied` "Self-occupied", `occupancy.vacant` "Vacant"; `badgeLand` "Land"; `underConstruction` "Under construction"; `amountPaid` "Amount paid so far"; `afterPossession` "Growth and yield appear after possession."; `staleValue` "Value last updated {n} months ago · Update".
- Group and type names for the card sub-line (`Residential · Flat`, `Commercial · Office`, `Commercial · Shop`, `Land · Non-agricultural`, `Land · Agricultural · 2 acre`, `Residential · House`): one key per `group` value (`Residential`, `Commercial`, `Land`) and per `type` value. The mapping of the API's `type` values to labels is MISSING (open point 7).
- Chart: `legendGross` "Gross value"; `legendNet` "Net of loans (loan balance history estimated from EMI where not updated)"; `legendCost` "Invested cost" (R1 draws `Invested cost (steps up on purchase)`, R12 draws `Invested cost`: two texts, owner to choose one); `seriesGross` "Gross"; `seriesNet` "Net"; `seriesBoth` "Both"; `allYears` "All years" (the other options of this select are not drawn: open point 8); the chart's accessible label and the screen-reader table (caption, column headers): MISSING text, no mockup wording.
- Empty state (R2): `emptyHeading` "Add your first property in 2 to 3 minutes"; `emptyBody` "Eight fields are enough to see value, growth and what it adds to family wealth. Rent and loans can wait."; `emptyNeedTitle` "What you will need"; `emptyNeedBody` "Name, type, who owns it, city, purchase price and date, and today's estimated value."; `emptyNoValueTitle` "Do not have a value?"; `emptyNoValueBody` "We start at the purchase price and can keep it moving with the NHB RESIDEX city index (50 cities)."; `emptyOptionalTitle` "Loans and rent"; `emptyOptionalBody` "Optional. Add them now or later from the property page.".
- Tile labels the drawing has but `realEstateCopy.tiles` lacks: `Overall appreciation`, `Share of tracked wealth`, `Oldest valuation` (only if open points 1 and 4 are approved).
- States (section 6): loading, error and unavailable lines come from `SectionState` as it is (its own text) with its `label` prop; a real-estate sentence for `asset_consent_required` is A-X1's (W4): MISSING here.

**Left out on purpose (listed so nothing is a surprise):** the `Gross`/`Net of loans` header switch, `By property group` and its legend, `Rented, by yield` and its footnote, `Gross vs net` and its insight sentence, `Group: All`, `Use: All`, `Sort: Value`, `Oldest valuation` (until open point 4), the words `illustrative` and `Numbers illustrative`, `Example cards, not in the PDFs.`, and every string of the shell.

## 5. DOM, test ids, buttons, roles

**Files** (all new, under `frontend/src/features/real-estate/`; export names exactly as the plan card lists them; props below are this packet's proposal, **the red tests win**: if a test passes a different prop name or queries a different test id, follow the test and say so in the report):
- `RealEstateDashboardPage.tsx` (the route component; no props from outside except `onAddProperty?: () => void`). Fetches through the H-FE1b hook (name MISSING until H-FE1b merges: `features/real-estate/hooks.ts`), maps its status to `SectionState` and renders the regions of section 3.
- `RealEstateTiles.tsx` `{ tiles: DashboardTiles; propertyCount: number }` (`DashboardTiles` is H-FE1b's `types.ts` type of the response's `tiles`; the exported name is MISSING until it merges: never redeclare it).
- `PropertyCard.tsx` `{ property: PropertyView }` (H-FE1b's type of one entry of `properties`; same rule). It picks the variant itself from the property (rules below): **no `variant` prop**.
- `RealEstateGrowthChart.tsx` `{ points: GrowthPoint[] }` (H-FE1b type of `points`). Uses `LineAreaChart`.
- `RealEstateEmptyState.tsx` `{ onAddProperty: () => void }`.
- Tests beside each: `<Component>.test.tsx` (written by RT4, not by you).

**Reuse (verified present on `batch/gre`, 10 Dec; real paths):**
- `frontend/src/shell/layout/PageLayout.tsx` (`PageLayout` `{ title, subtitle?, actions?, search?, tabs?, children? }`): the header.
- `frontend/src/features/individual-fund/components/SectionState.tsx` (`SectionState` `{ status: "loading" | "ready" | "unavailable" | "error"; label; reason?; onRetry?; skeleton?; children }`; the `status` type is `FundSectionStatus` from `features/individual-fund/useFundSection.ts`). Wrap the tiles, the cards and the chart each (a failed chart must not blank the tiles).
- `frontend/src/components/ui/charts/line-area-chart.tsx` (`LineAreaChart`; props `series: LineSeries[]` (`{ key, name, color, values: number[], area?, visible?, dashed? }`), `labels(index)`, `formatValue(n)`, `ariaLabel`, `dates?`, `tooltipLabel?`, `height?`, `width?`). Do not edit it.
- `frontend/src/features/assets-shared/SourceBadge.tsx` (`{ source: ValuationSource }`, test id `gx-source-badge`), `StatusChip.tsx` (`{ kind }`; not drawn in this card), `useFeatureFlag.ts` (not needed: the route is flag-gated by the shell).
- `frontend/src/lib/format.ts`: `formatCompactRupees` (tiles, card values, chart ticks), `formatRupees` (full figures, e.g. the screen-reader table), `formatPercent(v, { digits: 1 })` (growth), `formatDate`. `frontend/src/lib/dataDates.ts`: `formatDataDateParts("propertyValue", iso)` (its `.value` is `30 Sep 2026`, the form the card's source line uses); never hard-code `as on` / `as of`.
- Not reused here: `Modal`, `InfoPopover`, `PriceSourceLine` (gold), `ReturnsFootnote` (open point 9).

**Money rule.** Every money field is a decimal STRING. Show it only through the formatters above, never `toFixed`, never `Number(...)` for display, never a sum, difference or ratio on the client. The one allowed numeric conversion is for the chart: `Number(str)` into `LineSeries.values` for plotting only (the display-only rule); its tick and tooltip text still comes from `formatCompactRupees(String(n))`.

**Payload field to element (golden: `re_dashboard_family.json`, `re_card_variants.json`, `re_empty.json`, `re_growth.json`; contract `backend/app/api/real_estate.py`).** Any field the mockup needs that is not in the table below: stop and report; any payload field the table does not list as drawn: do not draw it.

| API field | Element |
|---|---|
| `as_of` (dashboard) | not drawn in R1 |
| `scope` | request parameter only (`combined`, or the member scope the shell supplies); not drawn |
| `tiles.current_value` | hero tile `Total property value`, `formatCompactRupees` (85000000 draws `₹8.50 Cr`) |
| `properties.length` | hero sub-line `{n} properties` (a count, not money) |
| `tiles.loans` | tile `Property loans` (`₹2.10 Cr`); `null` draws `—` |
| `tiles.net_value` | tile `Net real estate wealth` (positive tone), `null` draws `—` |
| `tiles.annual_rent` | tile `Annual rental income` (`₹18.60 L`) |
| `tiles.invested` | tile `Total invested cost` (`₹5.20 Cr`) |
| `tiles.appreciation_pct` | no tile in this card (the drawing's figure is `₹3.30 Cr` plus `63.5% on cost`; open point 1) |
| `tiles.excluded_count`, `tiles.excluded_value` | not drawn (open point 9) |
| `properties[].id` | React key (the `re_card_variants.json` golden repeats one id twice: key on id plus index) |
| `properties[].name` | card name (`.nm`); print as stored (open point 7) |
| `properties[].group`, `properties[].type` | card sub-line `<Group> · <Type>` through NEW label keys |
| `properties[].occupancy` | the badge at the top right: `rented`, `self_occupied`, `vacant` |
| `properties[].possession_status` | `under_construction` selects the under-construction variant |
| `properties[].current_value` | `.big` figure, `formatCompactRupees` (for an under-construction property the API already sends the paid amount here) |
| `properties[].source_label`, `as_of` | the source line: `SourceBadge` (when `source_label` is a `ValuationSource` key such as `self`) followed by a muted ` · ` and `formatDataDateParts("propertyValue", as_of).value`; the value `payments_so_far` draws the plain badge `Amount paid so far` (NEW key) and no date; any other value: open point 10 |
| `properties[].appreciation_pct` | `Growth` row, `formatPercent(v, { digits: 1 })`, positive tone (`62.7%`); `null` draws the missing-figure dash |
| `properties[].annual_rent` | `Rent / yr` row, `formatCompactRupees`; the string `0` draws the dash on a self-occupied card, `Not rented · add rent` on a vacant card |
| `properties[].loans` | `Loan` row, `formatCompactRupees`; the string `0` or `null` draws `none`, only where the drawing draws a Loan row |
| `properties[].net_value` | `Net value` row, `formatCompactRupees` |
| `properties[].lower_confidence` | not drawn here (the `Lower confidence` chip belongs to card A-R3) |
| `properties[].invested`, `share_pct`, `pin`, `locality`, `value_mode`, `revised`, `needs_worth_about_today`, `performance_eligible` | not drawn (`performance_eligible: false` only turns the Growth figure into the dash) |
| `points[].date` | x-axis position and label (a year on the axis, `formatDate` in the tooltip and the table) |
| `points[].gross_value` | series `Gross value` (`--pos`) |
| `points[].net_value` | series `Net of loans` (info colour); `null` points: open point 11 |
| `points[].invested` | series `Invested cost` (muted, STEP line, open point 12) |
| `points[].estimated`, `property_id` | not drawn |

**Card variant rules (R13), decided from the payload, nothing else:** (1) `possession_status === "under_construction"`: the under-construction card. (2) else `group === "land"`: the plot card (Growth row, `Rent` row with `Lease optional`, no Loan and no Net rows). (3) else `occupancy === "vacant"`: the vacant card. (4) else the standard R1 card: Growth, Rent / yr, Loan, Net value. A `performance_eligible: false` card shows the dash in the Growth row.

**Test ids (suggested by the plan's convention; the red tests' queries replace any of these):** `re-dashboard-page`, `re-dashboard-add`, `re-dashboard-tiles`, `re-dashboard-tile` (each), `re-dashboard-cards`, `re-dashboard-card` (each), `re-dashboard-growth`, `re-dashboard-disclaimer`, `re-dashboard-empty`; inside a card `re-card-name`, `re-card-sub`, `re-card-occupancy`, `re-card-value`, `re-card-source`, `re-card-growth`, `re-card-rent`, `re-card-loan`, `re-card-net`, `re-card-stale`, `re-card-note`; the chart `re-growth-chart`, `re-growth-series` (each, `data-series` = `gross` | `net` | `cost`), `re-growth-mode` (the switch), `re-growth-table` (screen-reader table), `re-growth-legend`; the empty state `re-empty-heading`, `re-empty-option`, `re-empty-add`. Native roles first: heading, button, table, group.

**API contract.** `GET /real-estate/dashboard?scope=combined` returns `{ as_of, scope, tiles, properties }` (shapes in the table above; decimals are strings; `properties` is already sorted by value, largest first, and may be empty). `GET /real-estate/properties/{id}/growth` returns `{ property_id, points: [{ date, gross_value, net_value, invested, estimated }] }` for ONE property: **there is no family-level growth endpoint** (open point 2). Errors: `403` with `detail.code = asset_consent_required` (consent not given). **A missing field the packet names: stop and report.**

## 6. States table

The page has no flag or consent screen of its own: the route is registered live by Claude only when the `real_estate` flag is on (`frontend/src/shell/registry/buildRegistry.ts` already maps the route id `portfolio-real-estate` to that flag), and the consent screen is card A-X1 (W4). Hook and fixture names below are H-FE1b's (MISSING until it merges); fixtures are copied by RT4 into `features/real-estate/fixtures/`.

| State | Trigger (fixture) | What shows | Copy key | Reference |
|---|---|---|---|---|
| loading | request pending | `SectionState` skeleton (`role="status"`, `Loading <label>`) per region; header and `Add property` already shown | `SectionState`'s own text, `label` = `realEstateCopy.title` | none (S8 pattern) |
| ready | `re_dashboard_family.json` (5 properties) | header, tiles with data, five cards (Kothrud first: API order), chart, disclaimer | `realEstateCopy.tiles[0..4]`, NEW keys of section 4 | R1 |
| ready, variants | `re_card_variants.json` (under construction, vacant, plot) | the three cards of section 3 (R13) | NEW `underConstruction`, `amountPaid`, `afterPossession`, `notRented`, `leaseOptional` | R13 |
| empty | `re_empty.json` (`properties: []`, tiles all `"0"`) | `RealEstateEmptyState` instead of tiles, cards and chart; the header keeps `Add property` | NEW `empty*` keys, `emptySubtitle` | R2 |
| error | the request rejects (not 403) | `SectionState` error with `Retry`; header stays; the other regions unaffected | `SectionState`'s own text | none |
| unavailable | the hook returns status `unavailable` | `SectionState` unavailable line, never an empty box | `unavailableText(reason)` of `fundCopy.ts` for the reason the hook passes | none |
| stale | a card with an old `as_of` | amber source badge plus the line `Value last updated {n} months ago · Update` | NEW `staleValue`; how the limit is known: MISSING (open point 10) | R13 (plot), R1 (Plot card) |
| low confidence | `lower_confidence: true` | nothing in this card (A-R3 draws the chip) | `assetsSharedCopy.status.lower_confidence`, used by A-R3 | none |
| flag off | `real_estate` flag false | the page is not reachable: the sidebar keeps `Soon` (shell); nothing to build here | `assetsSharedCopy.soon` | none |
| consent missing | `403`, `detail.code = asset_consent_required` | `SectionState` unavailable in place of the regions (no empty box); the consent screen itself is A-X1 | MISSING: sentence for this case (W4 wording is A-X1's, not approved) | none |
| growth with no points | `points: []` (an under-construction property returns none) | the chart panel shows `SectionState` unavailable; tiles and cards stay | MISSING wording (`unavailableText("no_history")` reads "No price history yet for this fund.", which is fund wording and must not be used) | none |
| growth switch | `Gross` / `Net` / `Both` pressed | only the chosen series are visible (`LineSeries.visible`); the default is `Net`, the drawing's pressed item (R12) | NEW `seriesGross`, `seriesNet`, `seriesBoth` | R12 |

R12 and R13 are visual states of the same page: no extra route.

**Open points for the owner or Claude** (the packet goes out only after an answer on each; defaults in brackets):

1. **Tiles the API cannot fill.** R1 draws eight tiles; the API gives value, loans, net, rent, invested and a percent. `Overall appreciation` (`₹3.30 Cr`), `Share of tracked wealth`, `LTV 24.7%` and `4.83% on rented` need a difference, a ratio or the net-worth total, which the client may not compute. [Hidden; five tiles built. Recommendation: a small back-end card adds `appreciation_amount`, `ltv_pct`, `rent_yield_pct` to `Tiles`.]
2. **Growth is per property, the chart is family.** The only growth endpoint is `GET /real-estate/properties/{id}/growth`; R1 and R12 draw `Family · all properties`. [The chart component takes `points` and is built; what feeds it on the family dashboard is MISSING. Recommendation: a family growth endpoint, or Claude picks one property for the page chart.]
3. **Panels with no component in the plan card:** `By property group`, `Rented, by yield`, `Gross vs net`, the header `Gross | Net of loans` switch, and the selects `Group`, `Use`, `Sort`. [Not built.]
4. **`Oldest valuation` tile.** It can be derived from the smallest `properties[].as_of` (a date, not money) and that property's name, but the drawing's `14 months` needs a month count and the red tests do not say. [Not built until the owner says.]
5. **R2 says `Eight fields are enough`; the plan's A-R2 add flow is four typed fields (V7).** Copy conflict. [The R2 text is kept as drawn; owner to confirm.]
6. **Dash, decimals, minus.** The drawing prints `–` (en dash), one decimal in `₹38.0 L`, and a true minus in `−₹2.10 Cr`; the foundation formatters print `—` (em dash), two decimals (`₹38.00 L`) and `-₹2.10 Cr`. [Formatters win; each is a named difference in your report.]
7. **Location and type labels.** The drawing's `Baner Flat · Pune` and `Land · Agricultural · 2 acre` need a locality and an area the dashboard payload does not carry (`locality` is null in the golden; area is not a field), and the golden's `type` values (`residential`, `commercial`, `land`, `flat`, `plot`) differ from the add-flow types in `PropertyType` (`flat`, `house`, `plot`, `office`, `shop`, ...). [Print the stored `name`; the sub-line uses only `group` and `type` labels; the area part is not drawn. Mapping of unknown type values: MISSING.]
8. **`All years` select options.** Only the closed select is drawn. [Select built with the single option `All years`; other options MISSING.]
9. **`excluded_count`.** The plan's review focus says the returns footnote appears when `excluded_count > 0`; R1 draws no footnote for property and the golden has `0`. [Not drawn; `ReturnsFootnote` is gold wording.]
10. **Stale rule and unknown source labels.** The drawing's limit is 12 months for a value (configurable); no payload field or setting carries it. `source_label` can also be a free label (`payments_so_far`, an `NHB RESIDEX ...` text; see `backend/app/api/real_estate.py`) that is not a `SourceBadge` key; and `SourceBadge` draws no date (the drawing's single pill includes it). [The stale state is built behind a `stale?: boolean` prop the page passes as false until Claude supplies the rule; an unknown `source_label` is printed as plain badge text and reported; the date is a muted text after the badge: a named difference.]
11. **Null `net_value` points.** `LineSeries.values` is `number[]` and cannot hold a gap; four of five points in `re_growth.json` have `net_value: null`. [Report; do not fabricate a value. Claude decides between omitting the series or drawing it from the points that exist.]
12. **Step line and year-end points.** `LineAreaChart` always draws a monotone curve (no step option) and plots by index, while R12 draws year ticks and its sub-line says one value per year-end; the API returns event dates. [Report the cost series as a named difference; use the API's points as sent, with the year as the axis label; do not resample.]
13. **Mockup captions that are drawing text:** `illustrative`, `Numbers illustrative.`, `Example cards, not in the PDFs.` [Not built.]

## 7. Tokens

Map every value through `Docs/orchestration/gre-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (boxes below, from the rendered mockup trees; the drawing's inner zoom is 0.945 and its pixel sizes are NOT multiplied by 1.3: use the role through `Docs/orchestration/gre-mockups/token-map.md`). The tiles are a grid of eight with the hero tile first and larger; the cards are a responsive grid of equal cards (`div.pcards`); each card has a header row (name and sub-line left, occupancy badge right), the big figure, the source line, then label/value rows (`div.kv`, label left, bold value right). The growth panel is one full-width panel; the chart keeps the drawing's proportion (viewBox 520 by 190). The empty state is one centred block with three option blocks in a row and the button below. The three-way switch and the select sit on one row beside the panel title. A card variant that hides rows has a shorter card: do not stretch it with empty rows. Read the exact boxes below; where a colour or size has no live token (token-map rows marked "named difference", for example the plan's `--faint`, the `--brick` tints and `--shadow`), list it in your report and do not turn it into a literal.

### R1 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 2153 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 194 | 1408 | 1821 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 236 | 1002 | 1778 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 236 | 1002 | 1778 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 236 | 802 | 1778 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 988 | 752 | 575 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| side | 17 | 236 | 200 | 1778 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| pcards | 262 | 1045 | 713 | 499 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 2031 | 1408 | 194 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 1575 | 752 | 350 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tiles big | 242 | 389 | 752 | 336 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| three | 242 | 744 | 752 | 228 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| tile hero | 242 | 389 | 370 | 220 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 18px |
| panel | 242 | 744 | 278 | 228 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| chrome | 17 | 195 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| pcard | 262 | 1045 | 229 | 250 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 16px |
| pcard | 504 | 1045 | 229 | 250 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 16px |
| pcard | 746 | 1045 | 229 | 250 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 16px |
| pcard | 262 | 1309 | 229 | 235 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 16px |
| pcard | 504 | 1309 | 229 | 235 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 16px |
| panel | 772 | 744 | 222 | 228 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| panel | 535 | 744 | 222 | 228 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mocknote | 16 | 108 | 625 | 70 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hsp | 243 | 494 | 368 | 113 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| donutwrap | 262 | 790 | 238 | 163 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| tile  | 625 | 622 | 370 | 103 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| topbar | 242 | 253 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |

### R2 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 712 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 147 | 1408 | 572 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 189 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 189 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 189 | 802 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| empty | 242 | 342 | 752 | 301 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 22px |
| side | 17 | 189 | 200 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| opts | 268 | 450 | 701 | 110 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 735 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 148 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 206 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| bar | 242 | 275 | 752 | 48 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 23 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 522 | 469 | 186 | 73 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 284 | 469 | 183 | 54 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 760 | 469 | 182 | 54 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| ask | 252 | 215 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |
| logo | 30 | 208 | 173 | 38 | 17px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| nv back | 30 | 249 | 173 | 35 | 13px 500 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv | 30 | 292 | 173 | 35 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv   | 30 | 331 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 369 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 407 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv   | 30 | 445 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv on  | 30 | 484 | 173 | 35 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 522 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv | 30 | 630 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |

### R12 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 736 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 171 | 1408 | 572 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 213 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 213 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 213 | 802 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 365 | 752 | 322 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| side | 17 | 213 | 200 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 759 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 230 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| bar | 242 | 298 | 752 | 48 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| legend | 262 | 652 | 713 | 18 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 242 | 688 | 752 | 16 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| ask | 252 | 238 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |
| logo | 30 | 231 | 173 | 38 | 17px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| nv back | 30 | 272 | 173 | 35 | 13px 500 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv | 30 | 316 | 173 | 35 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv   | 30 | 354 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 392 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 431 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv   | 30 | 469 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv on  | 30 | 507 | 173 | 35 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 545 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv | 30 | 653 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv | 30 | 691 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| seg | 749 | 314 | 155 | 32 | 13.5px 400 | rgb(75, 75, 75) | rgb(245, 245, 245) | 99px |

### R13 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 465 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 147 | 1408 | 325 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 189 | 1406 | 282 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| pcards | 35 | 207 | 1370 | 220 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| pcard | 958 | 207 | 447 | 220 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 16px |
| pcard | 35 | 207 | 447 | 220 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 16px |
| pcard | 496 | 207 | 447 | 220 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 16px |
| mock-annot | 16 | 488 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 148 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| hint | 35 | 435 | 1370 | 17 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 23 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hd | 975 | 224 | 413 | 34 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| hd | 52 | 224 | 413 | 34 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| hd | 513 | 224 | 413 | 34 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| kv | 975 | 324 | 413 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 975 | 353 | 413 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 52 | 324 | 413 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 52 | 353 | 413 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 513 | 324 | 413 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 513 | 353 | 413 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 513 | 382 | 413 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| big | 975 | 270 | 413 | 23 | 20px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| big | 52 | 270 | 413 | 23 | 20px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| big | 513 | 270 | 413 | 23 | 20px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| lc | 975 | 297 | 413 | 19 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| lc | 52 | 297 | 413 | 19 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| lc | 513 | 297 | 413 | 19 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |

## 9. Accessibility and keyboard

Every control is a real button, link or native form control with a visible label or `aria-label`; the focus ring is the live token `--ui-focus`; tab order follows the visual order: `Add property`, then (when built) the `Gross | Net | Both` switch and the `All years` select. Property cards are not interactive here: no link, no button, no tab stop (the mockup notes give no card click; the property page is A-R3). The `Gross | Net | Both` switch is a group of three buttons with `aria-pressed` (Tab moves between them, Space or Enter presses), or a radio group with arrow keys; the pressed item is announced. The chart has an `ariaLabel` (text MISSING, NEW) and an always-present screen-reader table of the same points (a real `table`, `th scope="col"` headers, one row per point, money through `formatRupees`), hidden visually, never `display:none`; colour is never the only signal (the legend names each series; the amber stale state also carries words; the under-construction state carries the words `Amount paid so far`). A region whose data is unavailable renders its `SectionState`, never an empty box. Loading is `role="status"`; errors are `role="alert"` (both already inside `SectionState`). Animation must respect `prefers-reduced-motion` (add none of your own). Contrast comes from the tokens. The page has exactly one `h1` (the title, from `PageLayout`); panel headings are `h2`.

## 10. Red tests and fixtures

Red tests (Codex, handoff H-RT4 `Docs/orchestration/2026-12-10-gre-h-rt4-handoff.md`, branch `batch/gre-h-rt4`, **not yet merged; paths to be confirmed**): `frontend/src/features/real-estate/RealEstateDashboardPage.test.tsx`, `RealEstateTiles.test.tsx`, `PropertyCard.test.tsx`, `RealEstateGrowthChart.test.tsx`, `RealEstateEmptyState.test.tsx` (beside the components, `<Component>.test.tsx`; the A-R2 tests `AddPropertyFlow.test.tsx` and its steps belong to card A-R2, not this one). The plan row for H-RT4 names these A-R1 tests (the worker makes exactly these green and adds no test the packet does not name): `property dashboard tiles and cards (R1)`; `card variants under construction, vacant, plot (R13)`; `empty state R2`; `growth chart renders three series (R12)`. Fixtures (copied by RT4 and H-FE1b into `frontend/src/features/real-estate/fixtures/`): `re_dashboard_family.json`, `re_empty.json`, `re_growth.json`, `re_card_variants.json` (copies of `backend/tests/fixtures/gre/payloads/*.json`). **Show each red test failing for the stated reason (component missing), then make it pass.** Run them only with the commands of section 12. Tensions to watch: `re_growth.json` has `net_value: null` on four of its five points while the test expects three series (open point 11); `re_card_variants.json` repeats one `id` (key on id plus index). The drawing's illustrative numbers differ from the fixtures: assert against fixture values through the formatters, not the drawing's text.

## 11. Allowed and forbidden files

Allowed to create (and nothing else): `frontend/src/features/real-estate/RealEstateDashboardPage.tsx`, `frontend/src/features/real-estate/RealEstateTiles.tsx`, `frontend/src/features/real-estate/PropertyCard.tsx`, `frontend/src/features/real-estate/RealEstateGrowthChart.tsx`, `frontend/src/features/real-estate/RealEstateEmptyState.tsx`, plus a `<Component>.props.ts` beside a component only if the repo convention requires it (the `assets-shared` components have one; if you add any, list them in the report). Forbidden: `backend/**`; `frontend/src/shell/**` (Claude flips the route live: `portfolio-real-estate` is still `status: "placeholder"` pointing at `PlaceholderPage`, path `/portfolio/real-estate` from `paths.realEstate()`); `frontend/src/lib/**` (formatters and `dataDates.ts`: read-only; a missing helper is reported, not added); `frontend/src/features/real-estate/realEstateCopy.ts`, `realEstateCopy.test.ts`, `api.ts`, `types.ts`, `hooks.ts`, `fixtures/**` and every red-test file (read-only: a string, type or fixture you need and cannot find is reported, not created); `frontend/src/features/assets-shared/**`; `frontend/src/features/individual-fund/**` (import `SectionState`, never edit it); `frontend/src/components/ui/charts/**` (do not edit `LineAreaChart`); `frontend/src/features/gold/**`; any `package.json` or lockfile (no new dependency); the add-property flow files (card A-R2); any existing screen. A file you need outside the list is reported, not edited. No literal colours, sizes, radii or spacing: tokens only.

## 12. Commands

Only `bash Docs/orchestration/wave-fe-check.sh ag-gre-r1 test src/features/real-estate`, then `bash Docs/orchestration/wave-fe-check.sh ag-gre-r1 types`, `bash Docs/orchestration/wave-fe-check.sh ag-gre-r1 lint src/features/real-estate`, and `bash Docs/orchestration/wave-fe-check.sh ag-gre-r1 build` at the end. No other command. You never run a git command that changes anything (Claude commits).

## 13. Report block

```
ANTIGRAVITY REPORT: A-R1
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Gold and Real Estate (Antigravity).
Folder to open: C:\Users\Dell\ag-gre-r1
Branch: ag/gre-r1 (cut from batch/gre). New folder and project.
Read in order: 1. Docs/orchestration/ui-common-rules-antigravity.md  2. Docs/orchestration/wave-common-rules.md  3. Docs/orchestration/2026-12-10-gre-common-rules.md  4. Docs/orchestration/2026-12-10-gre-a-r1-packet.md (this packet), then the red tests listed in its section 10.
Show the tests failing, build only the allowed files until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13 (reply with that block, nothing else). Build only the regions named in section 3; the mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only. Money is never added on the client and never goes through toFixed. Mobile is not touched.
```

## Appendix A. Reference markup (verbatim, light)

### R1 state 1

```html
<div id="mk-estate" class="mkroot"><div class="mockhead"><span class="id">R1</span><h3>Real estate dashboard, family combined</h3></div><p class="mocknote">Eight headline numbers, allocation by property group, property cards, the weakest-earner table and growth over time. Gross vs net toggle follows the PDF: donuts use gross, the net-worth tile uses net.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup R1</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span><span class="new">Live</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><h5>Real Estate</h5><div class="sub">Values as entered · source and date on every card</div></div><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><span class="seg"><span>Gross</span><span class="on">Net of loans</span></span><span class="mb g"><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add property</span></div></div><div class="tiles big"><div class="tile hero"><div class="l">Total property value</div><div class="v ">₹8.50 Cr</div><div class="s">5 properties</div><div class="hsp"><svg viewBox="0 0 300 90" preserveAspectRatio="none" aria-hidden="true"><polygon points="0,90 0.0,80.0 27.3,75.7 54.5,76.8 81.8,67.2 109.1,60.8 136.4,61.9 163.6,52.3 190.9,45.9 218.2,48.0 245.5,36.3 272.7,28.8 300.0,16.0 300,90" fill="var(--hue)" fill-opacity=".13"></polygon><polyline points="0.0,80.0 27.3,75.7 54.5,76.8 81.8,67.2 109.1,60.8 136.4,61.9 163.6,52.3 190.9,45.9 218.2,48.0 245.5,36.3 272.7,28.8 300.0,16.0" fill="none" stroke="var(--hue)" stroke-width="2.2" stroke-linejoin="round" vector-effect="non-scaling-stroke"></polyline></svg></div></div><div class="tile "><div class="l">Property loans</div><div class="v ">₹2.10 Cr</div><div class="s">LTV 24.7%</div></div><div class="tile "><div class="l">Net real estate wealth</div><div class="v pos">₹6.40 Cr</div><div class="s">flows to net worth</div></div><div class="tile "><div class="l">Annual rental income</div><div class="v ">₹18.60 L</div><div class="s">4.83% on rented</div></div><div class="tile "><div class="l">Total invested cost</div><div class="v ">₹5.20 Cr</div><div class="s">incl. stamp duty etc.</div></div><div class="tile "><div class="l">Overall appreciation</div><div class="v pos">₹3.30 Cr</div><div class="s">63.5% on cost</div></div><div class="tile "><div class="l">Share of tracked wealth</div><div class="v ">72.7%</div><div class="s">net basis · of ₹8.80 Cr</div></div><div class="tile "><div class="l">Oldest valuation</div><div class="v neg">14 months</div><div class="s">Plot · Lonavala</div></div></div><div class="three"><div class="panel"><h6>By property group <span class="hint">gross value</span></h6><div class="donutwrap"><div style="width:96px;height:96px;border-radius:50%;background:conic-gradient(#D97706 0% 50%,#2563EB 50% 79.41176470588235%,#22C55E 79.41176470588235% 100%);display:grid;place-items:center;flex:none"><div style="width:54px;height:54px;border-radius:50%;background:var(--bg)"></div></div><div style="flex:1;min-width:130px"><div class="legrow"><span><span class="dotk" style="background:#D97706"></span>Residential</span><span>₹4.25 Cr <small>50%</small></span></div><div class="legrow"><span><span class="dotk" style="background:#2563EB"></span>Commercial</span><span>₹2.50 Cr <small>29.4%</small></span></div><div class="legrow"><span><span class="dotk" style="background:#22C55E"></span>Land</span><span>₹1.75 Cr <small>20.6%</small></span></div></div></div></div>
  <div class="panel"><h6>Rented, by yield</h6><table class="mt"><tbody><tr><td>Office · Andheri E</td><td style="text-align:right"><b>5.37%</b></td></tr><tr><td>Shop · FC Road</td><td style="text-align:right"><b>5.00%</b></td></tr><tr><td>Baner Flat</td><td style="text-align:right"><b>4.00%</b></td></tr></tbody></table><div class="hint">Weighted: ₹18.60 L ÷ ₹3.85 Cr = 4.83%. All real estate: 2.19%.</div></div>
  <div class="panel"><h6>Gross vs net</h6><div class="kv">Gross value<b>₹8.50 Cr</b></div><div class="kv">Loans<b>−₹2.10 Cr</b></div><div class="kv">Net<b>₹6.40 Cr</b></div><div class="insight">Gross exposure is 60.1% of assets; net is 72.7% of tracked wealth.</div></div></div>
  <div class="panel"><h6>Properties <span style="display:flex;gap:6px;flex-wrap:wrap"><span class="sel">Group: All ▾</span><span class="sel">Use: All ▾</span><span class="sel">Sort: Value ▾</span></span></h6><div class="pcards"><div class="pcard"><div class="hd"><div><div class="nm">Baner Flat · Pune</div><div class="lc">Residential · Flat</div></div><span class="badge">Rented</span></div><div class="big">₹1.35 Cr</div><div class="lc"><span class="badge">Self-estimated · 30 Sep 2026</span></div><div style="margin-top:8px"><div class="kv">Growth<b class="pos">62.7%</b></div><div class="kv">Rent / yr<b>₹5.40 L</b></div><div class="kv">Loan<b>₹0.45 Cr</b></div><div class="kv">Net value<b>₹0.90 Cr</b></div></div></div><div class="pcard"><div class="hd"><div><div class="nm">Family home · Kothrud</div><div class="lc">Residential · House</div></div><span class="badge">Self-occupied</span></div><div class="big">₹2.90 Cr</div><div class="lc"><span class="badge ok">Valuation report · Mar 2025</span></div><div style="margin-top:8px"><div class="kv">Growth<b class="pos">81.3%</b></div><div class="kv">Rent / yr<b>–</b></div><div class="kv">Loan<b>₹1.00 Cr</b></div><div class="kv">Net value<b>₹1.90 Cr</b></div></div></div><div class="pcard"><div class="hd"><div><div class="nm">Office · Andheri E</div><div class="lc">Commercial · Office</div></div><span class="badge">Rented</span></div><div class="big">₹1.90 Cr</div><div class="lc"><span class="badge w">Broker estimate · Mar 2024</span></div><div style="margin-top:8px"><div class="kv">Growth<b class="pos">35.7%</b></div><div class="kv">Rent / yr<b>₹10.20 L</b></div><div class="kv">Loan<b>₹0.65 Cr</b></div><div class="kv">Net value<b>₹1.25 Cr</b></div></div></div><div class="pcard"><div class="hd"><div><div class="nm">Shop · FC Road</div><div class="lc">Commercial · Shop</div></div><span class="badge">Rented</span></div><div class="big">₹0.60 Cr</div><div class="lc"><span class="badge">Self-estimated · Jun 2026</span></div><div style="margin-top:8px"><div class="kv">Growth<b class="pos">62.2%</b></div><div class="kv">Rent / yr<b>₹3.00 L</b></div><div class="kv">Loan<b>none</b></div><div class="kv">Net value<b>₹0.60 Cr</b></div></div></div><div class="pcard"><div class="hd"><div><div class="nm">Plot · Lonavala</div><div class="lc">Land · Non-agricultural</div></div><span class="badge">Land</span></div><div class="big">₹1.75 Cr</div><div class="lc"><span class="badge w">Self-estimated · Jul 2025</span></div><div style="margin-top:8px"><div class="kv">Growth<b class="pos">75.0%</b></div><div class="kv">Rent / yr<b>–</b></div><div class="kv">Loan<b>none</b></div><div class="kv">Net value<b>₹1.75 Cr</b></div></div></div></div></div>
  <div class="panel" style="margin-top:14px"><h6>Growth over time <span class="hint">illustrative</span></h6><svg viewBox="0 0 520 190" width="100%" role="img" aria-label="Value over time, illustrative"><line x1="34" x2="510" y1="168" y2="168" stroke="var(--line)"></line><text x="4" y="172" font-size="10" fill="var(--muted)">0</text><line x1="34" x2="510" y1="115.33333333333334" y2="115.33333333333334" stroke="var(--line)"></line><text x="4" y="119.33333333333334" font-size="10" fill="var(--muted)">₹3 Cr</text><line x1="34" x2="510" y1="62.66666666666667" y2="62.66666666666667" stroke="var(--line)"></line><text x="4" y="66.66666666666667" font-size="10" fill="var(--muted)">₹6 Cr</text><line x1="34" x2="510" y1="10" y2="10" stroke="var(--line)"></line><text x="4" y="14" font-size="10" fill="var(--muted)">₹9 Cr</text><text x="24" y="184" font-size="10" fill="var(--muted)">2021</text><text x="119.19999999999999" y="184" font-size="10" fill="var(--muted)">2022</text><text x="214.4" y="184" font-size="10" fill="var(--muted)">2023</text><text x="309.6" y="184" font-size="10" fill="var(--muted)">2024</text><text x="404.8" y="184" font-size="10" fill="var(--muted)">2025</text><text x="500" y="184" font-size="10" fill="var(--muted)">2026</text><polyline points="34,134.64444444444445 129.2,122.35555555555555 224.4,99.53333333333333 319.6,69.68888888888888 414.8,38.088888888888874 510,18.77777777777777" fill="none" stroke="var(--accent)" stroke-width="2.2" stroke-linejoin="round"></polyline><polyline points="34,148.6888888888889 129.2,138.15555555555557 224.4,118.84444444444443 319.6,96.02222222222223 414.8,71.44444444444444 510,55.644444444444446" fill="none" stroke="var(--info)" stroke-width="2.2" stroke-linejoin="round"></polyline><polyline points="34,139.9111111111111 129.2,139.9111111111111 129.2,122.35555555555555 224.4,122.35555555555555 224.4,122.35555555555555 319.6,122.35555555555555 319.6,99.53333333333333 414.8,99.53333333333333 414.8,76.71111111111111 510,76.71111111111111 510,76.71111111111111" fill="none" stroke="var(--muted)" stroke-width="2" stroke-dasharray="4 3"></polyline><circle cx="510" cy="18.77777777777777" r="4" fill="var(--accent)"></circle><circle cx="510" cy="55.644444444444446" r="4" fill="var(--info)"></circle></svg><div class="legend" style="margin:4px 0 0"><span><span class="dotk" style="background:var(--accent)"></span>Gross value</span><span><span class="dotk" style="background:var(--info)"></span>Net of loans</span><span><span class="dotk" style="background:var(--muted)"></span>Invested cost (steps up on purchase)</span></div></div><div class="mini-disc">Property values are estimates based on the source and date shown and may differ from the price achievable on sale. Ready Reckoner and third-party values are reference figures only. Rental yields are gross or net as labelled and do not account for taxes. This is not a valuation report.</div></div></div></div></div><div class="mock-annot"><div><i>1</i><span><b>Net tile "flows to net worth"</b> uses family share of net value, so a property co-owned with an outsider counts only the family's part.</span></div><div><i>2</i><span><b>Source badge</b> on every card: grey self-estimated, green report or API, amber when the value is older than the limit, outlined for Ready Reckoner.</span></div><div><i>3</i><span><b>Growth chart</b> never mistakes a purchase for growth: cost is a step line.</span></div><div><i>4</i><span><b>Oldest valuation</b> tile drives the 12-month update habit.</span></div><div><i>5</i><span>Chart numbers are illustrative; real ones come from <code>asset_valuations</code> history.</span></div></div></div>
```

### R2 state 1

```html
<div id="mk-estate" class="mkroot"><div class="mockhead"><span class="id">R2</span><h3>Empty state: no property yet</h3></div><p class="mocknote">A balance-sheet module, not a property manager. One primary action and a time promise.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup R2</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span><span class="new">Live</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><h5>Real Estate</h5><div class="sub">Nothing added yet</div></div><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><span class="mb g"><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add property</span></div></div><div class="empty"><b>Add your first property in 2 to 3 minutes</b>Eight fields are enough to see value, growth and what it adds to family wealth. Rent and loans can wait.<div class="opts"><div><b>What you will need</b><span class="hint">Name, type, who owns it, city, purchase price and date, and today's estimated value.</span></div><div><b>Do not have a value?</b><span class="hint">We start at the purchase price and can keep it moving with the NHB RESIDEX city index (50 cities).</span></div><div><b>Loans and rent</b><span class="hint">Optional. Add them now or later from the property page.</span></div></div><div style="margin-top:16px"><span class="mb g">Add property</span></div></div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>No upload option, on purpose: there is no statement for property.</span></div></div></div>
```

### R12 state 1

```html
<div id="mk-estate" class="mkroot"><div class="mockhead"><span class="id">R12</span><h3>Growth over time, full width</h3></div><p class="mocknote">Built from valuation history: for each year-end, the latest value on or before it for every property owned then.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup R12</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span><span class="new">Live</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><h5>Growth over time</h5><div class="sub">Family · all properties</div></div><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><span class="seg"><span>Gross</span><span class="on">Net</span><span>Both</span></span><span class="sel">All years ▾</span></div></div><div class="panel"><svg viewBox="0 0 520 190" width="100%" role="img" aria-label="Value over time, illustrative"><line x1="34" x2="510" y1="168" y2="168" stroke="var(--line)"></line><text x="4" y="172" font-size="10" fill="var(--muted)">0</text><line x1="34" x2="510" y1="115.33333333333334" y2="115.33333333333334" stroke="var(--line)"></line><text x="4" y="119.33333333333334" font-size="10" fill="var(--muted)">₹3 Cr</text><line x1="34" x2="510" y1="62.66666666666667" y2="62.66666666666667" stroke="var(--line)"></line><text x="4" y="66.66666666666667" font-size="10" fill="var(--muted)">₹6 Cr</text><line x1="34" x2="510" y1="10" y2="10" stroke="var(--line)"></line><text x="4" y="14" font-size="10" fill="var(--muted)">₹9 Cr</text><text x="24" y="184" font-size="10" fill="var(--muted)">2021</text><text x="119.19999999999999" y="184" font-size="10" fill="var(--muted)">2022</text><text x="214.4" y="184" font-size="10" fill="var(--muted)">2023</text><text x="309.6" y="184" font-size="10" fill="var(--muted)">2024</text><text x="404.8" y="184" font-size="10" fill="var(--muted)">2025</text><text x="500" y="184" font-size="10" fill="var(--muted)">2026</text><polyline points="34,134.64444444444445 129.2,122.35555555555555 224.4,99.53333333333333 319.6,69.68888888888888 414.8,38.088888888888874 510,18.77777777777777" fill="none" stroke="var(--accent)" stroke-width="2.2" stroke-linejoin="round"></polyline><polyline points="34,148.6888888888889 129.2,138.15555555555557 224.4,118.84444444444443 319.6,96.02222222222223 414.8,71.44444444444444 510,55.644444444444446" fill="none" stroke="var(--info)" stroke-width="2.2" stroke-linejoin="round"></polyline><polyline points="34,139.9111111111111 129.2,139.9111111111111 129.2,122.35555555555555 224.4,122.35555555555555 224.4,122.35555555555555 319.6,122.35555555555555 319.6,99.53333333333333 414.8,99.53333333333333 414.8,76.71111111111111 510,76.71111111111111 510,76.71111111111111" fill="none" stroke="var(--muted)" stroke-width="2" stroke-dasharray="4 3"></polyline><circle cx="510" cy="18.77777777777777" r="4" fill="var(--accent)"></circle><circle cx="510" cy="55.644444444444446" r="4" fill="var(--info)"></circle></svg><div class="legend" style="margin:4px 0 0"><span><span class="dotk" style="background:var(--accent)"></span>Gross value</span><span><span class="dotk" style="background:var(--info)"></span>Net of loans (loan balance history estimated from EMI where not updated)</span><span><span class="dotk" style="background:var(--muted)"></span>Invested cost</span></div></div><div class="hint">Chart has a table alternative for screen readers. Numbers illustrative.</div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>Uses the same visx or d3-shape approach as the existing wealth graph. Step line for cost.</span></div></div></div>
```

### R13 state 1

```html
<div id="mk-estate" class="mkroot"><div class="mockhead"><span class="id">R13</span><h3>Card variants: under construction, vacant, plot</h3></div><p class="mocknote">Cards hide what does not apply instead of showing zeros.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup R13</span></div><div class="inner" style="padding:18px"><div class="pcards"><div class="pcard"><div class="hd"><div><div class="nm">Tower B · Wakad</div><div class="lc">Residential · Flat</div></div><span class="badge i">Under construction</span></div><div class="big">₹38.0 L</div><div class="lc"><span class="badge">Amount paid so far</span></div><div style="margin-top:8px"><div class="kv">Growth<b>–</b></div><div class="kv">Yield<b>–</b></div><div class="hint">Growth and yield appear after possession.</div></div></div>
  <div class="pcard"><div class="hd"><div><div class="nm">Flat · Hinjewadi</div><div class="lc">Residential · Flat</div></div><span class="badge w">Vacant</span></div><div class="big">₹62.0 L</div><div class="lc"><span class="badge">Self-estimated · Aug 2026</span></div><div style="margin-top:8px"><div class="kv">Rent<b>Not rented · add rent</b></div><div class="kv">Loan<b>none</b></div><div class="kv">Net value<b>₹62.0 L</b></div></div></div>
  <div class="pcard"><div class="hd"><div><div class="nm">Farm plot · Mulshi</div><div class="lc">Land · Agricultural · 2 acre</div></div><span class="badge">Land</span></div><div class="big">₹90.0 L</div><div class="lc"><span class="badge w">Value last updated 14 months ago · Update</span></div><div style="margin-top:8px"><div class="kv">Growth<b class="pos">50.0%</b></div><div class="kv">Rent<b>Lease optional</b></div></div></div></div><div class="hint" style="margin-top:8px">Example cards, not in the PDFs.</div></div></div><div class="mock-annot"><div><i>1</i><span>Staleness chip is amber, text plus colour. Limits are configurable (12 months value, 6 months loan).</span></div></div></div>
```
