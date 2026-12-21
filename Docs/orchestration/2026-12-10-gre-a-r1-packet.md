# Antigravity packet A-R1: Property dashboard, empty state, growth chart, card variants (R1, R2, R12, R13)

**DRAFT** (10 Dec 2026). **Status: READY (10 Dec 2026), owner decisions D1 to D8 recorded in section 6.** Gates checked on `batch/gre`: (1) the red tests are merged: `frontend/src/features/real-estate/RealEstateDashboardPage.test.tsx`, `PropertyCard.test.tsx`, `RealEstateGrowthChart.test.tsx` (RT4; the tests of `RealEstateTiles` and `RealEstateEmptyState` live inside the dashboard test file); (2) the fixtures are merged in `frontend/src/features/real-estate/fixtures/` (`re_dashboard_family.json`, `re_empty.json`, `re_growth.json`, `re_card_variants.json`); (3) the foundation is merged (H-FE1a). **H-FE1b (`api.ts`, `types.ts`, `hooks.ts`) is NOT a gate and is not in the tree:** every component of this card is presentational and takes props; Antigravity builds no hook and no fetch, Claude wires them later. Not in this card: the add flow (A-R2), the property page (A-R3 and later), the route flip, the shell. The NEW copy keys are not added to `realEstateCopy.ts` (read-only for you): section 4 gives a local copy module you create.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-gre-r1`. Branch: `ag/gre-r1`. New folder and project. Cut from `batch/gre`.

## 1. Status and parent
Plan card A-R1 (`Docs/superpowers/plans/2026-12-10-gold-real-estate-frontend-packets-plan.md`, "Card A-R1"; packet standard "Task FM-3"). Test id prefix `re-<screen>-<element>` (property). Red tests (merged): handoff `Docs/orchestration/2026-12-10-gre-h-rt4-handoff.md` (H-RT4). **The merged tests are the contract: props, test ids and strings in section 5 are read from them.** Back end merged on `batch/gre`: `backend/app/api/real_estate.py` (`GET /real-estate/dashboard`, `GET /real-estate/properties/{id}/growth`; golden payloads `backend/tests/fixtures/gre/payloads/re_dashboard_family.json`, `re_empty.json`, `re_growth.json`, `re_card_variants.json`). Foundation merged and used: H-FE1a (`frontend/src/lib/format.ts`, `lib/dataDates.ts`, `features/assets-shared/*`, `features/real-estate/realEstateCopy.ts`). **Not in the tree and not needed: H-FE1b** (`api.ts`, `types.ts`, `hooks.ts`; the fixtures ARE merged). Props types are declared locally (section 5). **Out of this card:** the add-property flow and its button target (A-R2), the property detail page, valuation, loan and rent panels (A-R3, A-R4, A-R5), the sidebar, Investments rows, Add Data and consent screen (A-X1), the Home donut (A-X2).

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| R1 | 1 | `Docs/orchestration/gre-mockups/R1/01-eight-headline-numbers-allocation-by-property-group-property-cards-the-weakest-e.html` | `Docs/orchestration/gre-mockups/R1/01-eight-headline-numbers-allocation-by-property-group-property-cards-the-weakest-e.png` | `Docs/orchestration/gre-mockups/R1/01-eight-headline-numbers-allocation-by-property-group-property-cards-the-weakest-e.tree.json` |
| R2 | 1 | `Docs/orchestration/gre-mockups/R2/01-a-balance-sheet-module-not-a-property-manager-one-primary-action-and-a-time-prom.html` | `Docs/orchestration/gre-mockups/R2/01-a-balance-sheet-module-not-a-property-manager-one-primary-action-and-a-time-prom.png` | `Docs/orchestration/gre-mockups/R2/01-a-balance-sheet-module-not-a-property-manager-one-primary-action-and-a-time-prom.tree.json` |
| R12 | 1 | `Docs/orchestration/gre-mockups/R12/01-built-from-valuation-history-for-each-year-end-the-latest-value-on-or-before-it.html` | `Docs/orchestration/gre-mockups/R12/01-built-from-valuation-history-for-each-year-end-the-latest-value-on-or-before-it.png` | `Docs/orchestration/gre-mockups/R12/01-built-from-valuation-history-for-each-year-end-the-latest-value-on-or-before-it.tree.json` |
| R13 | 1 | `Docs/orchestration/gre-mockups/R13/01-cards-hide-what-does-not-apply-instead-of-showing-zeros.html` | `Docs/orchestration/gre-mockups/R13/01-cards-hide-what-does-not-apply-instead-of-showing-zeros.png` | `Docs/orchestration/gre-mockups/R13/01-cards-hide-what-does-not-apply-instead-of-showing-zeros.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: `/portfolio/real-estate` (decision D1: the code's `paths.realEstate()` in `frontend/src/shell/nav/paths.ts`; the plan's `/investments/real-estate` is superseded). This card builds the page component only; Claude flips the route live (`portfolio-real-estate` is still a placeholder) and wires data. The address carries no filters in this card. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY these regions, from **R1 state 1** (the numbered notes 1 to 5 below it say what each holds), **R2 state 1**, **R12 state 1** and **R13 state 1**. The mockup draws the app shell around R1, R2 and R12 (sidebar, top bar, Family combined selector): do not build it.

**From R1 (the page, with properties):**
1. **Page header** (`PageLayout`): title `realEstateCopy.title` (`Real Estate`); under it the sub-line `Values as entered · source and date on every card` (NEW key, section 4); the action button `realEstateCopy.add` (`Add property`). The button calls a prop `onAddProperty`; the add flow is A-R2 and is not built here.
2. **`RealEstateTiles`** (R1 `div.tiles.big`): exactly **eight tiles, in the drawn order**: the six drawn tiles then the last two (the test fixes the labels: `realEstateCopy.tiles[0..4]`, then `Overall appreciation`, `Share of tracked wealth`, `Oldest valuation`; test id `re-dashboard-tile` on each, `re-dashboard-tile-label` and `re-dashboard-tile-value` inside). **Value by tile (decisions D3 and the test):** Total property value (`tiles.current_value`), Property loans (`tiles.loans`), Net real estate wealth (`tiles.net_value`, positive tone), Annual rental income (`tiles.annual_rent`), Total invested cost (`tiles.invested`), each through `formatCompactRupees`; Overall appreciation shows `formatPercent(tiles.appreciation_pct)` as its value (the drawing's rupee amount `₹3.30 Cr` has no API field: not drawn); Share of tracked wealth and Oldest valuation show the dash `–` with a `title` attribute (non-empty text from the local copy module) because no field exists for them. **A `null` value in any tile draws `–` (en dash) with a non-empty `title`** (the test checks tiles 2 and 3 with `loans` and `net_value` null). The static sub-lines `flows to net worth` (net tile) and `incl. stamp duty etc.` (invested tile) are drawn; the data sub-lines (`5 properties`, `LTV 24.7%`, `4.83% on rented`, `63.5% on cost`, `net basis · of ₹8.80 Cr`, `Plot · Lonavala`) are **not built, by decision D3** (no field; no client arithmetic). The hero tile is first and larger; **the hero sparkline is not built, by decision D3.**
3. **`PropertyCard` grid** (R1 `div.panel` headed `Properties`, then `div.pcards`): one `PropertyCard` per entry of `data.properties`, in the API's order. Each card root is `data-testid="re-property-card"`; **clicking the card root calls `onOpenProperty(property.id)` (the test clicks the root)**; the property name inside the card is a real `button` (keyboard access, no handler of its own: the click bubbles to the root). Buttons inside a card (`Update`, `Not rented · add rent`) stop propagation. Key each card on id plus index.
4. **`RealEstateGrowthChart` panel** (R1 `div.panel` headed `Growth over time`, with the chart and the three-item legend). The same component is the full-width chart of R12 (see below). The heading, sub-line, switch, select, legend and table belong to `RealEstateGrowthChart` itself (the chart test renders it alone and finds the heading there); the page only wraps it in an element with `data-testid="re-dashboard-growth"` and adds no second heading.
5. **Disclaimer line** (R1 `div.mini-disc`): `realEstateCopy.disclaimer`, verbatim.

**Panels the test forces into the page, built minimal (the red test wins over decision D7; see the disagreement list in section 6):** the page must contain elements with test ids `re-dashboard-allocation` (panel `By property group`, whose text includes the drawing's caption `gross value`), `re-dashboard-rented-yield` (panel `Rented, by yield`), `re-dashboard-gross-net` (panel `Gross vs net`) and `re-dashboard-filters` (the row with the three selects `Group: All`, `Use: All`, `Sort: Value`), plus the header switch of two buttons `Gross` and `Net of loans` (`aria-pressed`; `Net of loans` is pressed by default; pressing `Gross` presses it; **neither changes any number on the page**, the test checks the net tile keeps its value). Because no named component and no payload field exists for the contents, these are **shells: the heading and the drawn caption, no donut, no rows, no computed figure, no sentence, selects without behaviour**. Everything else the drawing has in those panels is **not built, by decision D7** (donut and its percentages, yield rows, the Weighted line, the Gross-vs-net figures and insight sentence). The Family combined selector is the shell's.

**From R13 (`PropertyCard` variants, a narrow frame: it is the card's own layout, not mobile):** the card hides what does not apply instead of showing zeros. **Under construction** (`possession_status = under_construction`): badge `Under construction` (info tone), big figure, a plain badge `Amount paid so far` instead of the source badge, then only `Growth –` and `Yield –` and the note `Growth and yield appear after possession.` (no Loan, no Net value row, no Rent row). **Vacant** (`occupancy = vacant`): badge `Vacant` (warn tone), source badge with date, then `Rent` with the text `Not rented · add rent`, `Loan` (`none` when there is no loan) and `Net value`; no Growth row is drawn for this card in the mockup. **Plot** (`group = land`): badge `Land`, sub-line `Land · Agricultural · 2 acre`, a warn-tone stale badge `Value last updated 14 months ago · Update`, then `Growth` and `Rent` with the text `Lease optional`; no Loan, no Net value row. The mockup's closing line `Example cards, not in the PDFs.` is a drawing caption: do not build it.

**From R12 (`RealEstateGrowthChart`, full width):** a panel with the title `Growth over time`, the sub-line `Family · all properties`, a three-way switch `Gross | Net | Both` and a select `All years`, then the chart (three series: gross value, net of loans, invested cost as a STEP line), the three-item legend and a text alternative for screen readers. The mockup's closing line `Chart has a table alternative for screen readers. Numbers illustrative.` is a drawing caption: build the table alternative, not the sentence.

**From R2 (`RealEstateEmptyState`):** when the family has no property. Header: the same title and the sub-line `Nothing added yet`, the `Add property` action. Body, one centred block: the heading `Add your first property in 2 to 3 minutes`, the paragraph `Eight fields are enough to see value, growth and what it adds to family wealth. Rent and loans can wait.` (decision D8: kept as drawn; the red test does not assert this sentence, only the heading and the three option titles), three small option blocks (`What you will need`, `Do not have a value?`, `Loans and rent`, each with its hint line) and the button `Add property`. There is NO upload option, on purpose (R2 note 1).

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

All strings come from `realEstateCopy.ts`, `assetsSharedCopy.ts`, the foundation formatters (all read-only) and **one new local copy module you create, `frontend/src/features/real-estate/realEstateDashboardCopy.ts`** (precedent: `assets-shared/assetsShellCopy.ts`; Claude later merges it into `realEstateCopy.ts`). Numbers, names and dates drawn in the mockup are illustrative: they come from props. A string the mockup shows that is in neither place and is not listed here is reported under "strings flagged NEW" and left out.

**Already keyed (import, never retype):** `realEstateCopy.title` (`Real Estate`), `.add` (`Add property`), `.tiles[0..4]`, `.disclaimer` (rendered exactly once on the page), `.selfEstimated`; `SourceBadge` (test id `gx-source-badge`) draws `assetsSharedCopy.source.*`.

**Goes into `realEstateDashboardCopy.ts` (text exactly as the drawing, unless the test fixes it):**
- Page: `subtitle` "Values as entered · source and date on every card"; `emptySubtitle` "Nothing added yet" (must appear exactly once on the empty page); `propertiesHeading` "Properties"; `growthHeading` "Growth over time" (a visible heading; the test uses `getByText("Growth over time")`, so this text appears **once** as text: the chart's `aria-label` is an attribute, and no table caption or other element repeats it); `growthSubtitle` "Family · all properties"; `switchGross` "Gross"; `switchNet` "Net of loans"; `loadingText`; `errorText`; `retry` "Try again" (fixed by the test).
- Tiles: `Overall appreciation`, `Share of tracked wealth`, `Oldest valuation` (labels fixed by the test); `netFlows` "flows to net worth"; `investedIncl` "incl. stamp duty etc."; `notAvailable` (the `title` of a dash tile): wording `Not available yet`, NEW, Claude approves.
- Panels forced by the test: `allocationHeading` "By property group", `allocationCaption` "gross value", `ratedYieldHeading` "Rented, by yield", `grossNetHeading` "Gross vs net", `filterGroup` "Group: All", `filterUse` "Use: All", `filterSort` "Sort: Value".
- Card: labels `growth` "Growth", `rentPerYear` "Rent / yr", `rent` "Rent", `yield` "Yield", `loan` "Loan", `netValue` "Net value"; `loanNone` "none"; `notRented` "Not rented · add rent" (fixed by the test); `leaseOptional` "Lease optional" (fixed); badges `rented` "Rented", `selfOccupied` "Self-occupied", `vacant` "Vacant" (fixed), `land` "Land", `underConstruction` "Under construction" (fixed), `amountPaid` "Amount paid so far" (fixed), `afterPossession` "Growth and yield appear after possession." (fixed); `staleValue` "Value last updated {n} months ago" and the separate button text `Update` (the test finds the text `/Value last updated/` in `re-property-stale` and a button named exactly `Update`). Group and type labels for the sub-line (`Residential · Flat`, `Commercial · Office`, ...): one label per `group` value (`residential`, `commercial`, `land`) and per `type` value in the fixtures (`residential`, `commercial`, `land`, `flat`, `plot`); an unknown value is printed capitalised as stored and reported. The area part (`2 acre`) is not drawn.
- Chart: `Both` (fixed), `Gross` (visible label), `Net`; legend labels fixed by the test: `Gross value`, `Net of loans (loan balance history estimated from EMI where not updated)`, `Invested cost`; `allYears` "All years"; the table column headers: the same three series names plus a date column.
- Empty state (fixed by the test): `Add your first property in 2 to 3 minutes`; `What you will need`; `Do not have a value?`; `Loans and rent`; body paragraph and the three hint lines as drawn (`emptyBody` "Eight fields are enough to see value, growth and what it adds to family wealth. Rent and loans can wait.", `emptyNeedBody`, `emptyNoValueBody`, `emptyOptionalBody`). **No string containing `upload` anywhere on the empty page** (the test checks, case-insensitive).

**Left out on purpose:** `illustrative`, `Numbers illustrative.`, `Example cards, not in the PDFs.`, every shell string, the data sub-lines and donut/yield/Gross-vs-net contents listed in section 3.

**Named differences accepted (decision D6):** the formatters win over the drawing: `₹38.00 L` against the drawing's `₹38.0 L`, `-₹2.10 Cr` with the ASCII hyphen against the drawing's minus sign. **The missing-figure dash is the en dash `–` in the places the red tests fix** (tile value, card growth and yield, growth table cell); the foundation formatters print an em dash `—` for a null, so where the test expects `–`, print the literal en dash yourself and do not pass a null into a formatter there. The dates in the table and tooltip come from `formatDate`.

## 5. DOM, test ids, buttons, roles

**Files** (all new, under `frontend/src/features/real-estate/`; names and props are fixed by the merged tests; where the packet and a test differ, the test wins):
- `RealEstateDashboardPage.tsx` props: `data` (the dashboard payload `{ as_of, scope, tiles, properties }` or `null`), `growth` (`{ property_id, points } | null`), `status?: "loading" | "error"` (absent means ready), `onRetry?`, `onAddProperty`, `onOpenProperty(id)`. **No hook, no fetch, no router import**: Claude wires them. Branches: `status="loading"` renders an element with `data-testid="re-dashboard-loading"` (`role="status"`) and no tile; `status="error"` renders `data-testid="re-dashboard-error"` (`role="alert"`) with a button `Try again` calling `onRetry`; `data.properties.length === 0` renders the header with `emptySubtitle` and `RealEstateEmptyState` (no tiles, no cards, no table); otherwise the full page. The header (`PageLayout`: title, subtitle, action) always shows the single `Add property` button (`realEstateCopy.add`) calling `onAddProperty`. The page passes `asOf={data.as_of}` to every card.
- `RealEstateTiles.tsx` props: `{ tiles }` (the test renders it alone and counts **8** `re-dashboard-tile`).
- `PropertyCard.tsx` props: `property`, `asOf` (ISO date string), `onOpen(id)`, `onAddRent(id)`, `onUpdateValue(id)`. It picks the variant itself (rules below): no `variant` prop.
- `RealEstateGrowthChart.tsx` props: `{ data }` where `data` is the growth payload `{ property_id, points }` (**not** a bare points array).
- `RealEstateEmptyState.tsx` props: `{ onAddProperty }`.
- `RealEstateDashboardPage.props.ts` (allowed): the local types `DashboardData`, `DashboardTiles`, `PropertyView`, `GrowthData`, `GrowthPoint`, structurally matching the fixtures (money fields `string`, nullable where a fixture has null: `appreciation_pct`, `net_value`, `loans`, `possession_status`, `pin`, `locality`). H-FE1b's `types.ts` does not exist; Claude swaps these for it later. The tests pass the fixtures as imported JSON, so the types must accept them (`group` and `type` as `string`).
- Tests beside each are RT4's and already merged; you write none.

**Reuse (verified on `batch/gre`):** `frontend/src/shell/layout/PageLayout.tsx` (header); `frontend/src/components/ui/charts/line-area-chart.tsx` (`LineAreaChart`, read-only; `series: LineSeries[]` `{ key, name, color, values, area?, visible?, dashed? }`, `labels`, `formatValue`, `ariaLabel`); `frontend/src/features/assets-shared/SourceBadge.tsx` (`{ source }`, test id `gx-source-badge`); `frontend/src/lib/format.ts` (`formatCompactRupees`, `formatRupees`, `formatPercent(v, { digits: 1 })`, `formatDate`); `frontend/src/lib/dataDates.ts` (`formatDataDateParts("propertyValue", iso).value` for the source line's date). `SectionState` is NOT used for the page states (its text is `Retry`, the test wants `Try again` and its own test ids). Not reused: `Modal`, `InfoPopover`, `ReturnsFootnote`.

**Money rule.** Money fields are decimal STRINGS. Show them only through the formatters, never `toFixed`, never `Number(...)` for display, never a sum, difference or ratio. The one allowed numeric conversion is `Number(str)` into `LineSeries.values` for plotting; tick and tooltip text still go through `formatCompactRupees(String(n))`. **Allowed date arithmetic (not money):** whole months between two ISO dates for the stale line.

**Card variants, decided from the payload only:** (1) `possession_status === "under_construction"`: under-construction card. (2) else `group === "land"`: plot card. (3) else `occupancy === "vacant"`: vacant card. (4) else the standard card.

**Test ids and queries the red tests make (the contract):**
- Page: `re-dashboard-tile` (8), `re-dashboard-tile-label`, `re-dashboard-tile-value` (carries a `title` when it shows `–`), `re-dashboard-allocation`, `re-dashboard-rented-yield`, `re-dashboard-gross-net`, `re-dashboard-filters`, `re-dashboard-growth` (the chart panel), `re-dashboard-loading`, `re-dashboard-error`; buttons named exactly `Add property` (one on the page), `Net of loans`, `Gross`, `Try again`; the disclaimer text exactly once.
- Card: `re-property-card` (root), `re-property-value` (`formatCompactRupees(current_value)`), `re-property-net-value` (standard and vacant cards, `formatCompactRupees(net_value)`; absent on under-construction and plot cards by the drawing), `re-property-growth`, `re-property-yield`, `re-property-loan`, `re-property-stale`, `gx-source-badge` (text contains `Self-estimated` for `source_label: "self"`). The property name is text inside the card (`getByText(name)`, exactly once).
- Chart: `re-growth-chart`, `re-growth-series` (one element per visible series, `data-key` = `gross_value` | `net_value` | `invested`, in that order; the invested one has `data-curve="step"`), `re-growth-legend`, `re-growth-table`; inside `re-growth-chart` exactly one element with `role="img"` and accessible name `Growth over time` (if `LineAreaChart` already renders one in jsdom, give its `ariaLabel` a different text, or put the single `role="img"` on the wrapper and none inside: check, and report which).
- **Chart switch accessible names (test-driven):** the page test queries `getByRole("button", { name: "Gross" })` and the chart is on the same page, so the chart's buttons must not be named exactly `Gross`. Draw the visible labels `Gross`, `Net`, `Both`, with `aria-label="Gross value series"` and `aria-label="Net of loans series"` on the first two and no aria-label on `Both` (the chart test queries the name `Both`). The chart's `aria-pressed` toggles; default pressed is `Net`.

**Card rules from the tests.**
- Standard card: name, sub-line `<Group> · <Type>`, occupancy badge, `re-property-value`, source line (`SourceBadge` then a muted ` · ` and the date), rows Growth (`re-property-growth`, `formatPercent`), `Rent / yr` (`re-property-yield`, `formatCompactRupees(annual_rent)`, `–` when the rent string is `0`), Loan (`re-property-loan`, `none` when `0` or null), Net value (`re-property-net-value`).
- Under-construction: badge `Under construction`, big figure, the plain badge `Amount paid so far` (and no `gx-source-badge` is required), `re-property-growth` text exactly `–`, `re-property-yield` text exactly `–`, the note `Growth and yield appear after possession.`; no Loan and no Net rows.
- Plot (`group === "land"`): badge `Land`, `Growth` row with `formatPercent(appreciation_pct)`, `Rent` row `Lease optional` (and never `Not rented · add rent`), the stale element `re-property-stale` containing `Value last updated {n} months ago` and a button named exactly `Update` that calls `onUpdateValue(id)` and not `onOpen`; no Loan and no Net rows.
- Vacant: badge `Vacant`, a button named exactly `Not rented · add rent` calling `onAddRent(id)` and not `onOpen`; **no `re-property-yield` element**; `re-property-loan` shows `formatCompactRupees(loans)`; `re-property-net-value`.
- Stale rule (decision D4, adjusted to the test's props): the test gives the card `asOf`, not a stale flag, so the card shows the stale line for any non-under-construction property when the whole months between `property.as_of` and `asOf` exceed **12** (a named constant); the dashboard fixture's plot card (`2025-07-30` against `2026-09-30`, 14 months) shows it.

**Payload to element:** `tiles.*` as in section 3; `properties[].group/type/occupancy/possession_status/current_value/loans/net_value/annual_rent/appreciation_pct/source_label/as_of/performance_eligible` as the rules above; `source_label` `payments_so_far` draws the plain badge `Amount paid so far`; any other non-`ValuationSource` label is printed as plain badge text and reported; `performance_eligible: false` turns the Growth figure into `–`. `points[]`: `date` (x position, `formatDate` in the table and tooltip), `gross_value` (series `gross_value`), `net_value` (series `net_value`; `null` points are skipped, **never filled**; four of five fixture points are null), `invested` (series `invested`). Not drawn: `id`, `pin`, `locality`, `share_pct`, `value_mode`, `revised`, `lower_confidence`, `needs_worth_about_today`, `excluded_*`, `estimated`, `property_id`.

## 6. States table

Hooks and fetching are Claude's: the page is driven by its props. Fixtures are in `frontend/src/features/real-estate/fixtures/`.

| State | Trigger (prop) | What shows | Reference |
|---|---|---|---|
| loading | `status="loading"` | `re-dashboard-loading` (`role="status"`); header and `Add property` shown; no tile | none |
| error | `status="error"` | `re-dashboard-error` (`role="alert"`) and a `Try again` button calling `onRetry` | none |
| ready | `re_dashboard_family.json` plus `re_growth.json` | header, eight tiles, the four shells, five cards, chart panel, disclaimer | R1 |
| ready, variants | `re_card_variants.json` cards | the three cards (R13) | R13 |
| empty | `re_empty.json` (`properties: []`) | header with `Nothing added yet`, `RealEstateEmptyState`; no tiles, cards, table or chart | R2 |
| null tile value | `loans` / `net_value` null | the tile shows `–` with a non-empty `title` | R1 |
| growth missing | `growth === null` | the chart panel shows a plain unavailable line (own text, NEW, reported); tiles and cards stay | none |
| stale | card `as_of` more than 12 months before `asOf` | stale line with `Update` | R13 |
| chart switch | `Gross` / `Net` / `Both` | only chosen series visible; default `Net` | R12 |
| flag off, consent missing | not this card | the route and consent screen are Claude's and A-X1's | none |

**Owner and orchestrator decisions (not open questions):**

- **D1 Route:** `/portfolio/real-estate` (`paths.realEstate()`); the plan's `/investments/real-estate` is superseded.
- **D2 Growth data:** there is no family-level growth endpoint. `RealEstateGrowthChart` takes its series as the prop `data` exactly as the test defines; Claude wires the data later; you draw what the prop gives.
- **D3 Tiles with no data:** Overall appreciation amount, Share of tracked wealth, LTV and rent yield are not rendered as figures; the hero sparkline is not built. **Not built, by decision:** the hero sparkline; the rupee amount, the `63.5% on cost` line, `net basis · of ₹8.80 Cr`, `LTV 24.7%`, `4.83% on rented`, `5 properties`, `Plot · Lonavala`. *Test-versus-decision disagreement:* the red test counts eight tiles with the labels of all eight, so the tiles Share of tracked wealth and Oldest valuation exist with the value `–`; the test wins (see the report).
- **D4 Stale:** limit 12 months; see the card rules (the test's props make the card derive it from `asOf`; no other computation).
- **D5 Step curve:** `LineAreaChart` has no step curve (it draws `curveMonotoneX`). Draw the invested-cost series with the existing chart primitives; the series marker still carries `data-curve="step"` as the test requires; if a step cannot be drawn, draw it straight and report it as a deviation (selector, expected, found).
- **D6 Formatting:** the foundation formatters win even where the drawing differs (`₹38.00 L`, `-₹2.10 Cr`); en dash where the tests fix it. Accepted named differences, listed in your report.
- **D7 Panels with no named component:** `By property group`, `Rented, by yield`, `Gross vs net`, the header `Gross | Net of loans` switch and the `Group`, `Use`, `Sort` selects are NOT built beyond the minimal shells that the red test forces (section 3). *Test-versus-decision disagreement:* the test requires their test ids and the two switch buttons; the test wins, shells only.
- **D8 `Eight fields are enough`:** rendered exactly as drawn; the red test asserts only the heading and the three option titles, so there is no disagreement with the test; the add flow is four typed fields (V7): a copy conflict the owner has accepted for now.
- **Other:** `All years` select has the single option `All years`; `excluded_count` is not drawn; dates in the table are `formatDate`; the drawing's closing captions are not built.

## 7. Tokens

Map every value through `Docs/orchestration/gre-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (boxes below, from the rendered mockup trees; the drawing's inner zoom is 0.945 and its pixel sizes are NOT multiplied by 1.3: use the role through `Docs/orchestration/gre-mockups/token-map.md`). The tiles are a grid of eight with the hero tile first and larger (no sparkline); the cards are a responsive grid of equal cards (`div.pcards`); each card has a header row (name and sub-line left, occupancy badge right), the big figure, the source line, then label/value rows (`div.kv`, label left, bold value right). The growth panel is one full-width panel; the chart keeps the drawing's proportion (viewBox 520 by 190). The empty state is one centred block with three option blocks in a row and the button below. The three-way switch and the select sit on one row beside the panel title. A card variant that hides rows has a shorter card: do not stretch it with empty rows. Read the exact boxes below; where a colour or size has no live token (token-map rows marked "named difference", for example the plan's `--faint`, the `--brick` tints and `--shadow`), list it in your report and do not turn it into a literal.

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

Every control is a real button, link or native form control with a visible label or `aria-label`; the focus ring is the live token `--ui-focus`; tab order follows the visual order: `Add property`, then (when built) the `Gross | Net | Both` switch and the `All years` select. A property card opens the property on click (the test clicks the card root); keyboard access is the property name rendered as a real `button` inside the card, and the card's other buttons (`Update`, `Not rented · add rent`) stop propagation. The `Gross | Net | Both` switch is a group of three buttons with `aria-pressed` (Tab moves between them, Space or Enter presses), or a radio group with arrow keys; the pressed item is announced. The chart has the accessible name `Growth over time` on exactly one `role="img"` element and an always-present screen-reader table of the same points (`re-growth-table`: a real `table`, `th scope="col"` headers in the first row, then one row per point whose four cells are all `td`: date through `formatDate`, gross, net (`–` when null), invested, money through `formatCompactRupees`; no caption that repeats `Growth over time`), hidden visually, never `display:none`; colour is never the only signal (the legend names each series; the amber stale state also carries words; the under-construction state carries the words `Amount paid so far`). A region whose data is unavailable renders a plain unavailable line, never an empty box. Loading is `role="status"`; errors are `role="alert"`. Animation must respect `prefers-reduced-motion` (add none of your own). Contrast comes from the tokens. The page has exactly one `h1` (the title, from `PageLayout`); panel headings are `h2`.

## 10. Red tests and fixtures

**Merged red tests (RT4, on `batch/gre`):** `frontend/src/features/real-estate/RealEstateDashboardPage.test.tsx` (tests `property dashboard tiles and cards (R1)` and `empty state R2`; also covers `RealEstateTiles` and `RealEstateEmptyState`), `frontend/src/features/real-estate/PropertyCard.test.tsx` (`card variants under construction, vacant, plot (R13)`), `frontend/src/features/real-estate/RealEstateGrowthChart.test.tsx` (`growth chart renders three series (R12)`). **Read these three files first: they are the contract** (props, test ids, strings, order of tiles and series). Fixtures: `fixtures/re_dashboard_family.json`, `re_empty.json`, `re_growth.json`, `re_card_variants.json`. Show each test failing for the stated reason (module not found), then make it pass. You add no test. The drawing's illustrative numbers differ from the fixtures: assert nothing against drawing text; the tests compare to fixtures through the formatters. Watch: `re_growth.json` has `net_value: null` on four of five points while the test expects the `net_value` series marker (skip null points, never fill); `re_card_variants.json` repeats one `id` (key on id plus index); the plot card of the family fixture is stale (14 months) and also shows an `Update` button.

## 11. Allowed and forbidden files

Allowed to create (and nothing else): `frontend/src/features/real-estate/RealEstateDashboardPage.tsx`, `RealEstateTiles.tsx`, `PropertyCard.tsx`, `RealEstateGrowthChart.tsx`, `RealEstateEmptyState.tsx`, `RealEstateDashboardPage.props.ts` (local types), `realEstateDashboardCopy.ts` (local copy module, section 4), plus one CSS module per component only if the repo's `<Component>.module.css` pattern is used (list any you add in the report). Forbidden: `backend/**`; `frontend/src/shell/**`; `frontend/src/lib/**`; `frontend/src/features/real-estate/realEstateCopy.ts`, `realEstateCopy.test.ts`, `fixtures/**`, every `*.test.tsx`; `frontend/src/features/assets-shared/**`; `frontend/src/features/individual-fund/**`; `frontend/src/components/**` (including `ui/charts/**`: do not edit `LineAreaChart`); `frontend/src/features/gold/**`; any `package.json` or lockfile; the add-property flow files (card A-R2); every existing screen; `api.ts`, `types.ts`, `hooks.ts` (not yours: build no hook and no fetch). A file you need outside the list is reported, not edited. No literal colours, sizes, radii or spacing: tokens only.

## 12. Commands

Only `bash Docs/orchestration/wave-fe-check.sh ag-gre-r1 test src/features/real-estate/RealEstateDashboardPage.test.tsx src/features/real-estate/PropertyCard.test.tsx src/features/real-estate/RealEstateGrowthChart.test.tsx`, then `bash Docs/orchestration/wave-fe-check.sh ag-gre-r1 types`, `bash Docs/orchestration/wave-fe-check.sh ag-gre-r1 lint src/features/real-estate`, and `bash Docs/orchestration/wave-fe-check.sh ag-gre-r1 build` at the end. **Do not pass the directory `src/features/real-estate` to the test command**: it would also run the other cards' tests (`AddPropertyFlow`, `LoanRentPanels`, `PropertyValuationTab`, `ReadyReckonerCard`), which stay red. No other command. They run in WSL on a mirror of your folder. You never run a git command that changes anything; read-only `git status`, `git diff`, `git log` are fine.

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
You are the front-end builder for Unifolio Gold and Real Estate (Antigravity), card A-R1, the property dashboard.
Folder to open: C:\Users\Dell\ag-gre-r1
Branch: ag/gre-r1 (cut from batch/gre). New folder and project.
Read in order: 1. Docs/orchestration/ui-common-rules-antigravity.md  2. Docs/orchestration/wave-common-rules.md  3. Docs/orchestration/2026-12-10-gre-common-rules.md  4. Docs/orchestration/2026-12-10-gre-a-r1-packet.md (this packet, top to bottom), then the three red tests of its section 10 (they are the contract) and the fixtures they import.
Show the three tests failing, build only the allowed files of section 11 until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13 (reply with that block, nothing else). Build only the regions named in section 3. Every component is presentational and props-based: build no hook, no fetch, no router code (Claude wires them). The decisions D1 to D8 in section 6 are settled: do not re-ask them. Where a red test and the mockup or a decision disagree, the test wins: build what the test needs and list the disagreement in the report. Any other missing field, string or file: stop and report that item and finish the rest. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only. Money is a decimal string end to end: never add on the client and never toFixed. Mobile is not touched.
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
