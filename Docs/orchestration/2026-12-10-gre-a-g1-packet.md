# Antigravity packet A-G1: Gold dashboard, empty state, filtered view, loading/partial/error, returns footnote (G1, G1b, G2, S8, W1)

**DRAFT** (10 Dec 2026). **Status: READY for the seven components this card builds** (gates checked 10 Dec 2026 on `batch/gre`): (1) the red tests are merged: `frontend/src/features/gold/GoldDashboardPage.test.tsx` (H-RT1, seven tests); (2) the fixtures are merged in `frontend/src/features/gold/fixtures/` (`gold_dashboard_family.json`, `gold_dashboard_member.json`, `gold_empty.json`, `gold_stale.json`, `gold_error.json` are byte copies of `backend/tests/fixtures/gre/payloads/gold_*.json`; `gold_dashboard_rough.json` and `gold_dashboard_unavailable.json` are hand-made, shaped like the `Dashboard` payload); (3) the foundation is merged (`lib/format.ts` incl. `formatGrams`, `lib/dataDates.ts` incl. `goldRate`, `features/assets-shared/{ReturnsFootnote,StatusChip,PriceSourceLine}`, `features/gold/goldCopy.ts`); (4) the manifest is built; (5) the W1 wording is owner-approved (orchestrator handoff: all W1-W10 mockup wording approved) although the mockup's note 1 still says "needs owner approval". **Not in this card (MISSING or other cards):** the benchmark card "Gold itself" (card A-G6), the hero sparkline (no series in the payload), the data fetch and the route wiring (Claude), the stale-price state (no test, not drawn in these five states; card A-G4/A-G6). Before sending: Claude cuts `C:\Users\Dell\ag-gre-g1` from `batch/gre` and copies the git-ignored `.png` and `.tree.json` files named in section 2 into it.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-gre-g1`. Branch: `ag/gre-g1`. New folder and project (git branch `ag/gre-g1`). Cut from `batch/gre`.

## 1. Status and parent
Plan card A-G1 (`Docs/superpowers/plans/2026-12-10-gold-real-estate-frontend-packets-plan.md`, "Card A-G1" and the packet standard "Task FM-3"). Standing rules: `Docs/orchestration/ui-common-rules-antigravity.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-10-gre-common-rules.md` (this packet adds to them; the program file wins where they differ). The red test is the contract: it fixes component names, files, props, test ids and strings. The handoff `Docs/orchestration/2026-12-10-gre-h-rt1-handoff.md` asked Codex to end its report with a "Component contract" list, but that report is not in the repo, so the test file itself is the only contract (read into section 5). **What this card builds:** `GoldDashboardPage`, `GoldTiles`, `GoldHoldingsTable`, `GoldAllocationDonut`, `GoldEmptyState`, `GoldFilters`, `GoldDisclaimer`, plus a copy file and a types file. **Props, no hooks:** every component is presentational; you build no fetch, no hook, no router call and no context use (the tests mount them bare). Claude wires data and the Add gold handler afterwards. **Foundation to reuse (paths verified 10 Dec):** `frontend/src/lib/format.ts` (`formatRupees`, `formatCompactRupees`, `formatPercent`, `formatGrams`, `formatDate`, `formatIndianInteger`), `frontend/src/lib/dataDates.ts` (`formatDataDate`, kind `goldRate`), `frontend/src/features/assets-shared/ReturnsFootnote.tsx` (props `count`, `value`, `onAddCost?`; test id `gx-returns-footnote`), `StatusChip.tsx` (prop `kind`; test id `gx-status-chip`), `PriceSourceLine.tsx` (prop `quote`; test id `gx-price-source-line`; it already prints `Prices as on <date> · Unifolio gold rate (999)`), `assetsSharedCopy.ts` (`holding`, `holdings`, `status.*`, `addCost`), `frontend/src/features/gold/goldCopy.ts` (`title`, `add`, `tiles`, `columns`, `disclaimer`, `rateSource`), `frontend/src/shell/layout/PageLayout.tsx` (props `title`, `subtitle`, `actions`, `children`; renders the `h1`), `frontend/src/components/Button.tsx` (variant `primary`), `frontend/src/components/ui/skeleton.tsx` (`Skeleton`). `SectionState` exists at `frontend/src/features/individual-fund/components/SectionState.tsx` but prints `Couldn't load ...` and its own unavailable text, which are not this page's wording: **do not use it for the loading and error states**; build them as the S8 drawing and the test say. `LineAreaChart` (`frontend/src/components/ui/charts/line-area-chart.tsx`) is **not used**: the hero sparkline has no data in the payload. **Route:** `paths.gold()` from `frontend/src/shell/nav/paths.ts`, which is `/portfolio/gold` (the plan's `/investments/gold` is wrong; use the code). The route file `portfolio-gold.route.tsx` stays a placeholder: Claude flips it at wiring, not you.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| G1 | 1 | `Docs/orchestration/gre-mockups/G1/01-where-gold-in-the-sidebar-lands-eight-headline-numbers-type-split-benchmark-card.html` | `Docs/orchestration/gre-mockups/G1/01-where-gold-in-the-sidebar-lands-eight-headline-numbers-type-split-benchmark-card.png` | `Docs/orchestration/gre-mockups/G1/01-where-gold-in-the-sidebar-lands-eight-headline-numbers-type-split-benchmark-card.tree.json` |
| G1b | 1 | `Docs/orchestration/gre-mockups/G1b/01-the-filter-bar-re-scopes-every-tile-same-screen-mrs-x-type-sgb-the-scope-switche.html` | `Docs/orchestration/gre-mockups/G1b/01-the-filter-bar-re-scopes-every-tile-same-screen-mrs-x-type-sgb-the-scope-switche.png` | `Docs/orchestration/gre-mockups/G1b/01-the-filter-bar-re-scopes-every-tile-same-screen-mrs-x-type-sgb-the-scope-switche.tree.json` |
| G2 | 1 | `Docs/orchestration/gre-mockups/G2/01-shown-on-the-gold-page-and-the-gold-row-on-investments-three-honest-ways-in-with.html` | `Docs/orchestration/gre-mockups/G2/01-shown-on-the-gold-page-and-the-gold-row-on-investments-three-honest-ways-in-with.png` | `Docs/orchestration/gre-mockups/G2/01-shown-on-the-gold-page-and-the-gold-row-on-investments-three-honest-ways-in-with.tree.json` |
| S8 | 1 | `Docs/orchestration/gre-mockups/S8/01-same-patterns-as-the-existing-pages-skeleton-dash-with-tooltip-retry.html` | `Docs/orchestration/gre-mockups/S8/01-same-patterns-as-the-existing-pages-skeleton-dash-with-tooltip-retry.png` | `Docs/orchestration/gre-mockups/S8/01-same-patterns-as-the-existing-pages-skeleton-dash-with-tooltip-retry.tree.json` |
| W1 | 1 | `Docs/orchestration/gre-mockups/W1/01-rough-gift-and-unknown-cost-holdings-count-in-total-value-owner-n1-but-never-in.html` | `Docs/orchestration/gre-mockups/W1/01-rough-gift-and-unknown-cost-holdings-count-in-total-value-owner-n1-but-never-in.png` | `Docs/orchestration/gre-mockups/W1/01-rough-gift-and-unknown-cost-holdings-count-in-total-value-owner-n1-but-never-in.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: `paths.gold()` = `/portfolio/gold` (from `frontend/src/shell/nav/paths.ts`; the plan's `/investments/gold` is not used). G1, G1b, G2 and W1 are full frames inside the existing shell; S8 is a narrow focus frame drawing the three non-ready states side by side. No route file, no wiring: you build the page component only. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY the content of the page area. Everything drawn outside it (sidebar, top bar, `Back`, `Investments` list, the `Family combined` / `Mrs X` selector, `Ask Mira`, `+ Add data`, the green `Live` pill on the sidebar Gold row) is the existing shell and is not built.

**Top to bottom of the ready page (G1 / W1), all in `GoldDashboardPage`:**
1. `PageLayout` with `title` = `goldCopy.title` (the `h1` `Gold`, the only heading named exactly `Gold`), `subtitle` = `<PriceSourceLine quote={data.price}/>` (drawn `Prices as on 30 Sep 2026 · Unifolio gold rate (999)`; **not rendered when `data.price` is null**: the test wants no `gx-price-source-line` then), `actions` = the green primary button `Add gold` (`goldCopy.add`, `onAddGold`). Exactly one button named `Add gold` on the ready page.
2. **W1 only, when `data.excluded_count > 0`:** `<ReturnsFootnote count={data.excluded_count} value={data.excluded_value} onAddCost={onAddCost}/>` (the blue info banner with the `Add a cost` action at the right). **Do not print the payload's `footnote` string**: it says `(₹31.9 L)`; the component prints what the formatter gives, `₹31.90 L`, and the test wants the formatter. Nothing is drawn when the count is 0.
3. `GoldTiles`: eight tiles in the drawn order (`goldCopy.tiles`). Tile 1 is the hero tile (green gradient look, no sparkline: MISSING 1). Each tile is a `div` with test id `gd-dashboard-tile` holding the label (`gd-dashboard-tile-label`, text exactly the `goldCopy.tiles` entry), the value (`gd-dashboard-tile-value`) and, where section 6 allows, a small sub-line in a sibling element. Values: 1 `formatCompactRupees(total_value)`; 2 `formatCompactRupees(invested)`; 3 `formatCompactRupees(profit_loss)` in the positive text colour (the drawn `pos`); 4 `formatPercent(xirr, { digits: 2 })`; 5 `formatGrams(gold_quantity)`; 6 `formatRupees(sgb_interest_received)`; 7 share of tracked wealth: when `null` a single en dash `–` with a non-empty `title` (the test requires `textContent` exactly `–` and a `title`); 8 next SGB maturity: `new Intl.DateTimeFormat("en-IN", { month: "short", year: "numeric", timeZone: "UTC" }).format(new Date(next_sgb_maturity))` (this is how the test builds it; drawn `Apr 2028`). **Any value that is `null` is the en dash `–` with a non-empty `title` (never 0, never an empty cell).** Money strings go through the formatters only; never `Number`, `parseFloat`, `toFixed` or arithmetic.
4. **Left panel, `GoldAllocationDonut`** (test id `gd-dashboard-allocation`): title `By gold type`, hint `current value`, a donut of the type split and a legend, one row per `type_split` entry: type name and `formatCompactRupees(value)` (the drawn small percent is MISSING 3). One segment element per entry with test id `gd-dashboard-allocation-segment` and `data-gold-type` equal to the entry's `gold_type`. **The right panel of the drawing ("Gold itself", the benchmark card) is NOT built here: card A-G6.** Keep the left panel at the width it has in the drawing. The drawn insight sentence under the donut (`63% of your gold is in paper form ...`) is **not rendered**: it needs a sum and no field carries it.
5. **The holdings panel:** heading `Holdings` (a real heading), then `GoldFilters` (test id `gd-dashboard-filters`): label `Type` and five chip buttons `All`, `SGB`, `ETF`, `Fund`, `Physical`, each a real `button` with `aria-pressed`, `All` pressed by default. Then `GoldHoldingsTable`. The drawn dropdowns `Held in`, `Sort`, `Owner` are **not built** (MISSING 5).
6. `GoldDisclaimer`: the paragraph `goldCopy.disclaimer`, one element, at the foot of the page (drawn small, muted).

**`GoldHoldingsTable`:** a real `table`. Eight columns are drawn: seven named `goldCopy.columns` (Holding, Owner, Qty, Invested, Value, Return, XIRR) plus an eighth with an **empty** header cell (`th` with no text; the test filters empty headers). One `tr` per holding with test id `gd-dashboard-holding`, and **eight `td` in the same order**. Cell 0: the holding name in bold inside a `button type="button"` (keyboard access; it has **no handler of its own**), with the type hint under it (`SGB`, `ETF`, `Fund`, `Physical`; for `entry_precision` `rough`: `Physical · rough entry`; for `cost_basis_kind` `gift_or_inheritance`: `Physical · gift`). Cell 1: the owner name(s) (`owners[].name`, each its own text). Cell 2 Qty: SGB and physical `formatGrams(quantity)`; ETF and fund the units with the drawn suffix ` u` (MISSING 7); a rough row shows `about ` + `formatGrams(quantity)` as **one** text node (`about 175 g`). Cell 3 Invested `formatCompactRupees`; cell 4 Value `formatCompactRupees` (bold); cell 5 Return `formatPercent(return_pct)` in the positive colour; cell 6 XIRR `formatPercent(xirr)`; cell 7: the status chip (`StatusChip kind="rough"` when `entry_precision` is `rough`, `kind="gift"` when `cost_basis_kind` is `gift_or_inheritance`; **never render the payload's `chip` string**; at most one chip per row). **Rules the tests force:** a `null` invested, return or xirr is exactly the en dash `–` (never 0, never a blank); a `null` value is `–` with `title="Price unavailable. Add your jeweller's quote."` (straight apostrophe). Clicking a row (`fireEvent.click` on the `tr`) calls `onOpenHolding(holding.id)` **once**: put the handler on the `tr` only (the name button's click bubbles up to it). The last row, **`Family total`**, appears only when `showFamilyTotal` is true: its first cell is the text `Family total`; cell 2 = `formatGrams(tiles.gold_quantity)` followed by the drawn word `fine`; cell 3 = `formatCompactRupees(tiles.invested)`; cell 4 = `formatCompactRupees(tiles.total_value)`; cell 5 left empty (MISSING 4); cell 6 = `formatPercent(tiles.xirr)`; it has **no** `gd-dashboard-holding` test id and also needs seven or more `td`.

**Filtering (`GoldDashboardPage` owns the filter state, `useState` only):** the type is `"all" | "sgb" | "etf" | "fund" | "physical"`. A chip click calls `onTypeChange` with the lowercase code and the page narrows **the rows and the donut segments** by `gold_type` (no money is recomputed: the donut shows the `type_split` entries whose `gold_type` equals the filter). With a filter other than `All`, `Family total` is not rendered. `showFamilyTotal` = type is `all` **and** `data.scope === "combined"` (decision: a member page must not say `Family total`; G1b draws no total, the unfiltered member state is not drawn). A holding's name must appear on the page **once** (the test uses `getByText(name)` and `queryByText(name)`), so do not repeat names in a legend, tooltip text or hidden label.

**Empty (G2), `GoldEmptyState`, shown by the page when `data.holdings.length === 0` and the status is not loading or error:** the header keeps `Add gold`; under it a badge `Nothing added yet` (one element), a centred block with the heading `Track every gram your family owns` (real heading) and the line under it, then **three cards**: (1) `Gold funds appear by themselves` + body + a button `Import a statement` (`onImportStatement`); (2) `Add it by hand` + body + a button named exactly `Add gold` (`onAddGold`); (3) `Upload a demat statement` + body + the pill `Coming soon`, the card's button `disabled`. Rendered alone, `GoldEmptyState` has **exactly one** `Add gold` button (the card's). No tiles, no table, no filters, no donut and no footnote on the empty page.

**Loading, partial, error (S8):** `status="loading"` with `data` null: a skeleton block with test id `gd-dashboard-loading` (use `Skeleton`; no tiles, no table, no invented text). `data.status === "unavailable"` (partial): the page renders normally; null tiles and null values follow the dash rule; `PriceSourceLine` is absent because `price` is null. `status="error"`: a block with test id `gd-dashboard-error` holding the sentence `We could not load your gold. Your data is safe.` and a button `Try again` (`onRetry`); no table. The page's `status` prop, when absent, means ready.

### G1 state 1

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
Gold
Prices as on 30 Sep 2026 · Unifolio gold rate (999)
Add gold
Total gold value
₹40.00 L
30 Sep 2026 · 6 holdings
Total invested
₹12.67 L
6 holdings
Profit / loss
₹27.33 L
215.7% return
Family gold XIRR
20.72%
all cash flows
Gold quantity
258.07 g
fine gold equivalent
SGB interest received
₹25,540
2 SGB holdings
Share of tracked wealth
4.5%
of ₹8.80 Cr tracked
Next SGB maturity
Apr 2028
Series I · 20 g
By gold type
current value
SGB
₹7.75 L
19.4%
Gold ETF
₹8.18 L
20.5%
Gold Fund
₹9.35 L
23.4%
Physical
₹14.72 L
36.8%
63% of your gold is in paper form (SGB, ETF, fund); 37% is physical.
Gold itself
benchmark
1 year
34.20%
3 years
38.93%
p.a.
5 years
27.39%
p.a.
10 years
17.46%
p.a.
Unifolio gold rate history · 30 Sep 2026 · illustrative figures
Holdings
Type
All
SGB
ETF
Fund
Physical
Held in: Any ▾
Sort: Value ▾
Owner: All ▾
Holding
Owner
Qty
Invested
Value
Return
XIRR
SGB 2020-21 Series I
SGB
Mr X
20 g
₹0.93 L
₹3.10 L
234.1%
22.3%
Early exit open
SGB 2023-24 Series III
SGB
Mrs X
30 g
₹1.86 L
₹4.65 L
150.0%
41.4%
Matures ’31
Nippon India ETF Gold BeES
ETF
Mr X
6,000 u
₹4.11 L
₹8.18 L
99.1%
31.2%
NAV price
SBI Gold Fund – Direct Growth
Fund
Mrs X
19,233 u
₹2.71 L
₹9.35 L
244.7%
23.5%
From MF statement
22K necklace set
Physical
Mrs X
60 g
₹1.72 L
₹8.52 L
395.3%
15.7%
22K · 54.96 g fine
24K coins
Physical
Mr X
40 g
₹1.34 L
₹6.20 L
362.7%
21.4%
24K · 40.00 g fine
Family total
258 g fine
₹12.67 L
₹40.00 L
215.7%
20.7%
Values use the price, source and date shown and may differ from what you receive on sale. Physical gold is valued on gold content only; jewellers may deduct further on resale. SGB interest is estimated from the issue schedule unless updated. Past gold returns do not indicate future returns.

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
h5 |
div.sub |
div | display:flex; gap:8px; align-items:center; flex-wrap:wrap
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
div.two.eq |
div.panel |
h6 |
span.hint |
div.donutwrap |
div | flex:1; min-width:150px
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
div.legrow |
span |
span |
small |
div.insight |
div.panel |
h6 |
span.badge.i |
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
tr |
td |
td | text-align:right
b |
div.hint |
div.panel |
h6 |
span | display:flex; gap:6px; align-items:center
span.hint |
div.chips |
span.on |
span |
span |
span |
span |
div | display:flex; gap:8px; margin:0 0 8px; flex-wrap:wrap
span.sel |
span.sel |
span.sel |
table.mt |
thead |
tr |
th |
th |
th.r | text-align:right
th | text-align:right
th | text-align:right
th | text-align:right
th | text-align:right
tbody |
tr |
td |
b |
div.hint |
td.m |
td | text-align:right
td | text-align:right
td | text-align:right
b |
td.pos | text-align:right
td | text-align:right
td |
span.badge.w |
tr |
td |
b |
div.hint |
td.m |
td | text-align:right
td | text-align:right
td | text-align:right
b |
td.pos | text-align:right
td | text-align:right
td |
span.badge |
tr |
td |
b |
div.hint |
td.m |
td | text-align:right
td | text-align:right
td | text-align:right
b |
td.pos | text-align:right
td | text-align:right
td |
span.badge.i |
tr |
td |
b |
div.hint |
td.m |
td | text-align:right
td | text-align:right
td | text-align:right
b |
td.pos | text-align:right
td | text-align:right
td |
span.badge.o |
tr |
td |
b |
div.hint |
td.m |
td | text-align:right
td | text-align:right
td | text-align:right
b |
td.pos | text-align:right
td | text-align:right
td |
span.badge |
tr |
td |
b |
div.hint |
td.m |
td | text-align:right
td | text-align:right
td | text-align:right
b |
td.pos | text-align:right
td | text-align:right
td |
span.badge |
tr.tot |
td |
td | text-align:right
td | text-align:right
td | text-align:right
td.pos | text-align:right
td | text-align:right
div.mini-disc |

Notes:
1. Sidebar: Gold row is live (was "Soon"). Same row style as the rest.
2. Tiles: the eight numbers from PDF section 08. Numbers use tabular figures and the lakh short form.
3. Share of tracked wealth replaces "of net worth" until Equity and Fixed Income exist (Q7).
4. Gold Fund row is read from the MF statement, tagged, and cannot be edited here (G12).
5. Benchmark card (v2): from our own derived gold-rate history back to 2007, so it ships in G1 (Q2 decided).
```

### G1b state 1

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
Mrs X ▾
Gold
Mrs X · SGB only · 30 Sep 2026
Add gold
Gold value
₹4.65 L
1 holding
Invested
₹1.86 L
Profit / loss
₹2.79 L
150.0% return
XIRR
41.39%
held 2.8 years
Holdings
All
SGB
ETF
Fund
Physical
Holding
Owner
Qty
Invested
Value
Return
XIRR
SGB 2023-24 Series III
SGB
Mrs X
30 g
₹1.86 L
₹4.65 L
150.0%
41.4%
Matures ’31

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
h5 |
div.sub |
div | display:flex; gap:8px; align-items:center; flex-wrap:wrap
span.mb.g |
div.tiles |
div.tile.hero |
div.l |
div.v |
div.s |
div.tile |
div.l |
div.v |
div.tile |
div.l |
div.v.pos |
div.s |
div.tile |
div.l |
div.v |
div.s |
div.panel |
h6 |
div.chips |
span |
span.on |
span |
span |
span |
table.mt |
thead |
tr |
th |
th |
th.r | text-align:right
th | text-align:right
th | text-align:right
th | text-align:right
th | text-align:right
tbody |
tr |
td |
b |
div.hint |
td.m |
td | text-align:right
td | text-align:right
td | text-align:right
b |
td.pos | text-align:right
td | text-align:right
td |
span.badge |

Notes:
1. Member banner and scope persistence come from the existing scope provider; no new code.
2. Family totals row is dropped when a filter hides rows to avoid a total that does not match the list.
```

### G2 state 1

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
Gold
Nothing added yet
Add gold
Track every gram your family owns
SGB, gold ETF, gold fund and jewellery in one place, valued daily.
Gold funds appear by themselves
If you imported a mutual fund statement, gold funds in it will show here with no typing.
Import a statement
Add it by hand
Under a minute. Pick the type, we fill in the rest.
Add gold
Upload a demat statement
Brings in ETFs and SGBs in one step.
Coming soon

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
div | margin-top:8px
span.mb.sm |
div |
b |
span.hint |
div | margin-top:8px
span.mb.sm.g |
div | opacity:.6
b |
span.hint |
div | margin-top:8px
span.badge.o |

Notes:
1. Uses the existing EmptyState component with a three-card variant.
2. Demat card is disabled until the Phase 3 spike passes.
```

### S8 state 1

```text
Strings:
Gold XIRR
–
Held under 1 year. Return % is shown instead.
Value
–
Price unavailable. Add your jeweller's quote.
We could not load your gold. Your data is safe.
Try again

Elements:
div.mock.narrow |
div.chrome |
span |
div.inner | padding:18px; min-width:0; display:grid; gap:12px
div.grid.g3 | gap:10px
div.tile |
div.l |
div.v |
div.s |
div.tile |
div.l |
div.v |
div.s |
div.banner.b | background:var(--bad-soft); color:var(--bad); border-color:transparent
span |
span.x |

Notes:
1. Never show 0 for unknown. Every dash has a tooltip that says what to add.
```

### W1 state 1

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
Gold
Prices as on 30 Sep 2026 · Unifolio gold rate (999)
Add gold
Total gold value
₹71.90 L
8 holdings · includes 2 without a cost
Invested
₹12.67 L
6 holdings with a cost
Profit / loss
₹27.33 L
215.7% · 6 holdings with a cost
Family gold XIRR
20.72%
6 holdings with a cost
Returns exclude 2 holdings without a cost (₹31.9 L).
They are in the total value. Add what you paid, or let us estimate it, to include them.
Add a cost
Holdings
Holding
Owner
Qty
Invested
Value
Return
XIRR
Nippon India ETF Gold BeES
ETF
Mr X
6,000 u
₹4.11 L
₹8.18 L
99.1%
31.2%
NAV price
22K necklace set
Physical
Mrs X
60 g
₹1.72 L
₹8.52 L
395.3%
15.7%
22K · 54.96 g fine
Locker gold
Physical · rough entry
Mrs X
about 175 g
–
₹24.8 L
–
–
Rough
Grandmother’s bangles
Physical · gift
Mrs X
48 g
–
₹7.1 L
–
–
Gift · since received
Values use the price, source and date shown and may differ from what you receive on sale. Physical gold is valued on gold content only; jewellers may deduct further on resale. SGB interest is estimated from the issue schedule unless updated. Past gold returns do not indicate future returns.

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
h5 |
div.sub |
div | display:flex; gap:8px; align-items:center; flex-wrap:wrap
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
div.banner.i |
span |
b |
span.x |
div.panel |
h6 |
table.mt |
thead |
tr |
th |
th |
th.r | text-align:right
th | text-align:right
th | text-align:right
th | text-align:right
th | text-align:right
tbody |
tr |
td |
b |
div.hint |
td.m |
td | text-align:right
td | text-align:right
td | text-align:right
b |
td.pos | text-align:right
td | text-align:right
td |
span.badge.i |
tr |
td |
b |
div.hint |
td.m |
td | text-align:right
td | text-align:right
td | text-align:right
b |
td.pos | text-align:right
td | text-align:right
td |
span.badge |
tr |
td |
b |
div.hint |
td.m |
td | text-align:right
td | text-align:right
td | text-align:right
b |
td.pos | text-align:right
td | text-align:right
td |
span.badge.o |
tr |
td |
b |
div.hint |
td.m |
td | text-align:right
td | text-align:right
td | text-align:right
b |
td.pos | text-align:right
td | text-align:right
td |
span.badge.o |
div.mini-disc |

Notes:
1. The footnote names the count and the rupee value left out, and links to the fix. New wording, needs owner approval before any packet.
2. Gift holdings show “since received” on their own row only. Rough and unknown rows show “–”, never 0.
3. Rule: spec 12.A.1. Same rule for “same money in gold” and for property appreciation and yield.
```

## 4. Every string, verbatim

**Rule (the owner's, 10 Dec): only strings drawn in these five mockups, plus the strings the red test itself asserts, are used, verbatim, through keys. A string you need that is not listed below goes under "strings flagged NEW" and stays out of the code, or is the exact `TODO(copy)` placeholder this packet names.** Names, numbers and dates drawn in the mockups are illustrative: they come from props, never from copy.

**Already keyed and reused (exact text, files read-only for you):** `goldCopy.title` (`Gold`), `goldCopy.add` (`Add gold`), `goldCopy.tiles`, `goldCopy.columns`, `goldCopy.disclaimer`, `goldCopy.rateSource`, `assetsSharedCopy.holding` / `.holdings`, `assetsSharedCopy.status.rough` (`Rough`) and `.gift` (`Gift · since received`), `assetsSharedCopy.addCost` (`Add a cost`), `assetsSharedCopy.todoCopy.returnsExclude` and `.returnsExplanation` (inside `ReturnsFootnote`).

**NEW copy keys, created by you in ONE new file `frontend/src/features/gold/goldDashboardCopy.ts`, exporting `export const goldDashboardCopy = { ... } as const;` (do NOT edit `goldCopy.ts`: cards A-G2 and A-G3 add their own files, so no two cards touch one file). Exactly these keys, nothing else; the bracket names the mockup:**
- `holdingsHeading`: `Holdings` [G1]
- `filters.label`: `Type`; `filters.all`: `All`; `filters.sgb`: `SGB`; `filters.etf`: `ETF`; `filters.fund`: `Fund`; `filters.physical`: `Physical` [G1] (the type hints under holding names use the same four words)
- `allocation.title`: `By gold type`; `allocation.hint`: `current value` [G1]
- `allocation.legend.sgb`: `SGB`; `.etf`: `Gold ETF`; `.fund`: `Gold Fund`; `.physical`: `Physical` [G1] (`goldCopy.types.fund` is `Gold fund` and `.physical` is `Physical gold`; the legend uses the drawn words: a named difference, report it)
- `familyTotal`: `Family total`; `fine`: `fine` (the `258 g fine` cell); `units`: `u` (`6,000 u`) [G1]; `about`: `about` [W1]
- `hint.physicalRough`: `Physical · rough entry`; `hint.physicalGift`: `Physical · gift` [W1]
- `tileSub.allCashFlows`: `all cash flows`; `tileSub.fineEquivalent`: `fine gold equivalent` [G1]
- `tileSub.includesWithoutCost`: `includes {count} without a cost`; `tileSub.withCost`: `with a cost` [W1]
- `empty.badge`: `Nothing added yet`; `empty.title`: `Track every gram your family owns`; `empty.subtitle`: `SGB, gold ETF, gold fund and jewellery in one place, valued daily.`; `empty.fundsTitle`: `Gold funds appear by themselves`; `empty.fundsBody`: `If you imported a mutual fund statement, gold funds in it will show here with no typing.`; `empty.import`: `Import a statement`; `empty.handTitle`: `Add it by hand`; `empty.handBody`: `Under a minute. Pick the type, we fill in the rest.`; `empty.dematTitle`: `Upload a demat statement`; `empty.dematBody`: `Brings in ETFs and SGBs in one step.`; `empty.comingSoon`: `Coming soon` [G2]
- `unavailable.price`: `Price unavailable. Add your jeweller's quote.` (straight apostrophe U+0027, as the test) [S8]
- `error.message`: `We could not load your gold. Your data is safe.`; `error.retry`: `Try again` [S8]
- `dash`: one en dash, U+2013 [S8, W1]
- `todo.noValueTitle`: `TODO(copy): wording`, the **placeholder** used as the `title` of a null tile that has no drawn tooltip (tiles 4 and 7; MISSING 2). It is not product copy; Claude gets real wording approved before merge.

**Drawn but NOT built in this card (add no keys):** the shell strings; the sidebar `Live` pill; the whole `Gold itself` card (`benchmark`, `1 year`, `3 years`, `5 years`, `10 years`, `p.a.`, `Unifolio gold rate history ...`); the insight sentence; `Held in: Any`, `Sort: Value`, `Owner: All`; the row hints `Early exit open`, `Matures ’31`, `NAV price`, `From MF statement`, `22K · 54.96 g fine`; the sub-lines `215.7% return`, `of ₹8.80 Cr tracked`, `Series I · 20 g`, `held 2.8 years`; G1b's `Mrs X · SGB only · 30 Sep 2026` and its labels `Gold value`, `Invested`, `XIRR`; S8's `Held under 1 year. Return % is shown instead.` (it describes a holding under a year, which the payload does not flag; MISSING 2); the mockup annotations (team notes, never UI).

**W1 wording is owner-approved; only mockup-drawn strings are used.** W1's banner text comes from `ReturnsFootnote` (already merged), the chips from `StatusChip`. `Grandmother's bangles` is fixture data.

## 5. DOM, test ids, buttons, roles

**Files, export names and props (fixed by `frontend/src/features/gold/GoldDashboardPage.test.tsx`; invent no other required prop):**

| File (all under `frontend/src/features/gold/`) | Export | Props the test passes |
|---|---|---|
| `GoldDashboardPage.tsx` | `GoldDashboardPage` | `data` (a `Dashboard` payload or `null`), `status?` (`"loading"`, `"ready"`, `"empty"`, `"unavailable"`, `"error"`; absent means ready; the foundation union is not merged: declare it locally, do not import `AssetResource`), `onAddGold`, `onImportStatement`, `onOpenHolding(id: string)`, `onAddCost`, `onRetry` |
| `GoldTiles.tsx` | `GoldTiles` | `tiles` (the payload's `tiles` object) |
| `GoldHoldingsTable.tsx` | `GoldHoldingsTable` | `holdings`, `tiles`, `showFamilyTotal: boolean`, `onOpenHolding(id)` |
| `GoldAllocationDonut.tsx` | `GoldAllocationDonut` | `typeSplit` (the payload's `type_split`: `{ gold_type, value, share }[]`) |
| `GoldEmptyState.tsx` | `GoldEmptyState` | `onAddGold`, `onImportStatement` |
| `GoldFilters.tsx` | `GoldFilters` | `type` (`"all"`, `"sgb"`, `"etf"`, `"fund"`, `"physical"`), `onTypeChange(type)` |
| `GoldDisclaimer.tsx` | `GoldDisclaimer` | none |
| `goldDashboardCopy.ts` | `goldDashboardCopy` | the NEW keys of section 4 |
| `goldDashboard.types.ts` | payload types | see below |

**Payload types:** no TypeScript type for the gold dashboard is merged (H-FE1b is not). Declare what you need in `goldDashboard.types.ts`, mirroring the fixture exactly: `Dashboard { as_of, scope, status, price: Price | null, tiles, type_split, holdings, excluded_count, excluded_value, footnote }`; `Price { price_per_g, as_of, method, label, low_confidence, stale_business_days, anchor_warning, label_blocked, inputs_count, spread_pct, description }`; `Tiles { total_value, invested, profit_loss, xirr, gold_quantity, sgb_interest_received, share_of_tracked_wealth, next_sgb_maturity, excluded_count, excluded_value }` (every money field `string | null`; `excluded_count` a number); `Holding { id, name, gold_type: "sgb" | "etf" | "fund" | "physical", owners: { member_id, name, share_pct }[], quantity, fine_grams, invested (string | null), value (string | null), gain, return_pct (string | null), xirr (string | null), status, as_of, source, cost_basis_kind, entry_precision, invested_label, return_label, chip }`. **Money is a decimal string end to end.** `PriceSourceLine` takes `quote` as typed in `frontend/src/features/assets-shared/PriceSourceLine.props.ts` (`price_per_g`, `as_of`, optional `inputs_count`, `spread_pct`, `low_confidence`).

**Test ids (exact):** `gd-dashboard-tile`, `gd-dashboard-tile-label`, `gd-dashboard-tile-value`, `gd-dashboard-allocation`, `gd-dashboard-allocation-segment` (with `data-gold-type`), `gd-dashboard-filters`, `gd-dashboard-holding`, `gd-dashboard-loading`, `gd-dashboard-error`; reused: `gx-price-source-line`, `gx-returns-footnote`, `gx-status-chip`. Add no other `data-testid`.

**Gotchas the test forces (read each against the test file):**
1. `getByRole("heading", { name: "Gold" })` must be unique: no other heading is named exactly `Gold`.
2. `getByRole("button", { name: "All" | "SGB" | "ETF" | "Fund" | "Physical" })` are exact-name matches and must be unique on the page: legend rows and type hints are not buttons; holding-name buttons have longer names.
3. `getByText("Family total")`, `getByText("Nothing added yet")` and `getByText("Coming soon")` each match **one** element. `getByText(copy.disclaimer)` matches one element. `getByText("about 175 g")` is an exact match on one element's own text: build it in one JSX expression, not two spans.
4. `within(row).getByText(owner.name)` and `getByText(holding.name)` need the name as the full text of one element.
5. Tile values are checked with `toHaveTextContent` and tile 7 with `textContent` exactly `–`: no extra text node inside `gd-dashboard-tile-value`. Put the sub-line in a sibling element.
6. The `columnheader` list with empty names dropped must equal `goldCopy.columns` in order: the eighth `th` is empty and has no `aria-label`.
7. In a rough or gift row `cells[3]`, `[5]` and `[6]` have `textContent` exactly `–`.
8. The filter test clicks the chips in turn on the **same** mounted page, then rerenders with the member payload: keep the filter in `useState` in `GoldDashboardPage`, not in the URL, and do not reset it when `data` changes.
9. `PriceSourceLine` is not rendered when `price` is null.
10. Components are imported by relative path (`./GoldTiles` etc.): the file names above are fixed.
11. `Add gold` is `Button variant="primary"` from `frontend/src/components/Button.tsx` (MISSING: no earlier Gold or Real Estate card names the green primary button; report which one you used). Never write the green gradient as a hex.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| ready, family | `gold_dashboard_family.json` | eight tiles, donut, table with `Family total`, disclaimer, price line | G1 |
| ready, filtered to one type | click `SGB` etc. | rows and donut narrowed, no `Family total` | G1b |
| ready, one member | `gold_dashboard_member.json` (`scope` is a member id) | same page, one holding, eight tiles (section 10, conflict a), no `Family total` | G1b |
| ready, excluded holdings | `gold_dashboard_rough.json` (`excluded_count` 2) | `ReturnsFootnote` banner, `Rough` chip, `Gift · since received` chip, `–` cells | W1 |
| empty | `gold_empty.json` (`holdings` empty) | header with `Add gold`, `Nothing added yet`, heading, three cards; no table, no tiles | G2 |
| loading | `data` null, `status="loading"` | `gd-dashboard-loading` skeleton only | S8 |
| partial | `gold_dashboard_unavailable.json` (`status` `unavailable`, `price` null) | tiles 1, 4, 5 are `–` with a title; physical rows' Value `–` with the price title; no price line | S8 |
| error | `data` null, `status="error"` | `gd-dashboard-error`, `Try again` | S8 |
| stale price | `gold_stale.json` (`status` `stale`, `stale_business_days` 4) | **MISSING: not drawn in these five states and no test; render exactly like ready. The override sheet and wording belong to cards A-G4 and A-G6** | none |
| low-confidence price | `price.low_confidence` true | **MISSING: not drawn here; render like ready** | none |
| flag off, consent missing | | not this component: the route guard, Claude's | none |
| negative profit or return | | **MISSING: the drawings show only positive values. Use the positive colour only when the string does not start with `-`, the negative text colour (`--neg-text`) otherwise, and report it** | none |
| next SGB maturity null | `gold_empty.json` tiles | `–` with the placeholder title | none |
| unit quantity (ETF, fund) | | **MISSING 7: no units formatter** | G1 |

**MISSING list, numbered as referenced above. Report each in your report; do not decide it:**
1. **Hero sparkline:** the plan says reuse `LineAreaChart`; the payload has no series. Not rendered. (History belongs to the benchmark card, A-G6.)
2. **Tooltip wording for null tiles:** the test needs a non-empty `title` on tiles 1, 4, 5 (unavailable fixture) and 7 (share). Drawn: only `Price unavailable. Add your jeweller's quote.`. Use it on tiles 1 and 5 (both depend on the price). Tiles 4 and 7 use the placeholder `goldDashboardCopy.todo.noValueTitle`. Claude gets real wording approved.
3. **Donut legend percent:** the drawing prints each type's share (`19.4%`); the payload gives a fraction string (`0.193749`) and turning it into a percent is arithmetic you may not do. The legend prints the compact rupee value only. Claude decides (a `share_pct` field from the backend, or a fraction formatter).
4. **Return cell of `Family total`** and the tile-3 sub-line `215.7% return`: no field.
5. **Dropdown filters** `Held in`, `Sort`, `Owner`: no props, no test, and holding rows carry no `held_in`. Not built.
6. **Row hints in cell 7** (`Early exit open`, `Matures ’31`, `NAV price`, `From MF statement`, `22K · 54.96 g fine`): no payload field. Not rendered; cell 7 holds only the two chips.
7. **Units formatter:** ETF and fund quantity (`6000`, `19233.333`) is drawn `6,000 u`, `19,233 u`; `formatGrams` would print `g` and no helper exists. Use a small private helper inside `GoldHoldingsTable.tsx` that takes the integer part of the string with string operations, formats it with `formatIndianInteger(BigInt(...))` (no `Number`) and appends ` ` + `goldDashboardCopy.units`; list it in your report so Claude can promote it to `lib/format.ts`.
8. **Sub-lines not supplied:** `of ₹8.80 Cr tracked`, `Series I · 20 g`, `held 2.8 years`, G1b's member name line.

**Tile sub-lines (built only from what the payload carries; the count is `holdings.length`, a count, not money):** tile 1: `{n} holdings`, plus ` · includes {excluded_count} without a cost` when `excluded_count > 0` (W1; the drawn date part of G1 is dropped because the price line already shows the date: a named difference); tile 2: `{n} holdings`, and when `excluded_count > 0` `{n - excluded_count} holdings with a cost`; tile 4: `all cash flows`, and when `excluded_count > 0` `{n - excluded_count} holdings with a cost`; tile 5: `fine gold equivalent`; tile 6: `{k} SGB holdings` with k the count of holdings whose `gold_type` is `sgb`; tiles 3, 7, 8: none. Use `assetsSharedCopy.holding` / `.holdings` for the word (`1 holding`).

## 7. Tokens

Map every value through `Docs/orchestration/gre-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px from the rendered trees (tables below). G1, G1b, G2 and W1 are drawn inside `div.inner` with a `zoom` of about 0.945 (a drawing artefact: read sizes as proportions). Roles, not pixels: **tiles** are a grid of four columns with a 12 px gap; the hero tile is the first cell with the green gradient background and white text (the drawn `tile hero`): use the existing green primary token pair, no hex, and report the difference; the other tiles are cards (`--ui-card`, border `--ui-border`), label 11 px muted, value 22 px bold with tabular figures, sub-line 11 px muted. **Panels** (`div.panel`): surface background, border `--line` (`--ui-divider`), radius 18 px (no token: the radius tokens are 8, 12 and 20 px; a named difference, add no token), padding about 18px 20px; panel headings `h6` 15 px bold with a muted `hint` at the right. **Donut:** 112 px outer, 64 px hole, drawn as a conic gradient; the four drawn colours are hex (`#D97706` SGB, `#FBBF24` ETF, `#22C55E` Fund, `#2563EB` Physical): use the live chart series tokens (`--c1` to `--c7`; `bucketColor` in `frontend/src/features/portfolio/portfolioCopy.ts` shows how Portfolio picks them) and report each difference. **Legend row:** type dot (9 px round), name, value, space-between. **Chips** (`div.chips span`): pill, 12 px; the selected one (`.on`) has the filled green tint (`--pos-bg` with `--pos-text`), the others a border only; real buttons. **Table** (`table.mt`): header cells 10 px bold uppercase, letter-spacing 0.08em, muted, bottom border; body cells padding 12px 10px, 13 px, bottom border `--line`; numeric columns right aligned; `Return` cells in the positive text colour; the `Family total` row (`tr.tot`) bold with a top border and no hover; the type hint under the name is 12 px muted; chips in cell 7 are the existing outlined `StatusChip`. **Footnote banner:** the existing `ReturnsFootnote`. **Header:** title `h1`, price line under it 12 px muted, `Add gold` the green primary button at the right. **Empty (G2):** the three cards are equal width in one row, 18 px radius, centred text; the demat card is faded (disabled). **Skeleton (S8):** the repo's `Skeleton` blocks; no shimmer you invent. Spacing uses `--space-*` where equal (4, 8, 12, 16, 24, 32); other values (5, 9, 11, 22 px) are named differences you list. Fonts: headings `--font-display` (DM Sans), body `--font-body` (Manrope).

### G1 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 1757 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 171 | 1408 | 1449 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 213 | 1002 | 1406 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 213 | 1002 | 1406 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 213 | 802 | 1406 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 965 | 752 | 565 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mt | 262 | 1056 | 713 | 456 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| side | 17 | 213 | 200 | 1406 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 1636 | 1408 | 193 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| tiles big | 242 | 365 | 752 | 314 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| two eq | 242 | 699 | 752 | 251 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 699 | 369 | 251 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| panel | 626 | 699 | 369 | 251 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile hero | 242 | 365 | 370 | 198 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 18px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mt | 646 | 745 | 329 | 170 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| hsp | 243 | 449 | 368 | 113 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| donutwrap | 262 | 745 | 329 | 119 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| tile  | 625 | 577 | 370 | 103 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| topbar | 242 | 230 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| bar | 242 | 298 | 752 | 48 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mini-disc | 242 | 1549 | 752 | 43 | 11px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| tot | 262 | 1470 | 713 | 42 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| tile  | 242 | 577 | 178 | 103 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile  | 433 | 577 | 178 | 103 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| insight | 262 | 875 | 329 | 54 | 12.5px 400 | rgb(75, 75, 75) | rgb(245, 245, 245) | 12px |

### G1b state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 736 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 171 | 1408 | 572 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 213 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 213 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 213 | 802 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 490 | 752 | 150 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| side | 17 | 213 | 200 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| tiles | 242 | 365 | 752 | 106 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 759 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mt | 262 | 543 | 713 | 79 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 230 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| bar | 242 | 298 | 752 | 48 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| tile hero | 242 | 365 | 238 | 106 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 18px |
| tile  | 493 | 365 | 158 | 106 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile  | 664 | 365 | 158 | 106 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile  | 836 | 365 | 158 | 106 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| hsp | 243 | 410 | 236 | 60 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| ask | 252 | 238 | 246 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |
| chips | 690 | 508 | 285 | 23 | 15px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| logo | 30 | 231 | 173 | 38 | 17px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| v  | 260 | 402 | 202 | 32 | 32px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| nv back | 30 | 272 | 173 | 35 | 13px 500 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv | 30 | 316 | 173 | 35 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv   | 30 | 354 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 392 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |

### G2 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 736 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 171 | 1408 | 572 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 213 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 213 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 213 | 802 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| empty | 242 | 365 | 752 | 286 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 22px |
| side | 17 | 213 | 200 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| opts | 268 | 474 | 701 | 141 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 759 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 230 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| bar | 242 | 298 | 752 | 48 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 284 | 512 | 186 | 54 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| ask | 252 | 238 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |
| logo | 30 | 231 | 173 | 38 | 17px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| hint | 760 | 512 | 181 | 34 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| nv back | 30 | 272 | 173 | 35 | 13px 500 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv | 30 | 316 | 173 | 35 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv   | 30 | 354 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 392 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 431 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv on  | 30 | 469 | 173 | 35 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv   | 30 | 507 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 545 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv | 30 | 653 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv | 30 | 691 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |

### S8 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 389 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 147 | 1408 | 248 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 189 | 1406 | 206 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| grid g3 | 35 | 207 | 1370 | 98 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 412 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| banner b | 35 | 317 | 1370 | 44 | 13px 400 | rgb(193, 39, 45) | rgb(253, 236, 236) | 14px |
| chrome | 17 | 148 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| tile | 35 | 207 | 450 | 98 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile | 495 | 207 | 450 | 98 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile | 955 | 207 | 450 | 98 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 23 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| ph-img | 54 | 246 | 371 | 26 | 11px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| v | 514 | 244 | 412 | 21 | 20px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| v | 974 | 244 | 412 | 21 | 20px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| s | 514 | 270 | 412 | 18 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| s | 974 | 270 | 412 | 18 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| x | 1333 | 329 | 57 | 20 | 13px 700 | rgb(193, 39, 45) | rgba(0, 0, 0, 0) | 0px |

### W1 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 1162 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 194 | 1408 | 932 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 236 | 1002 | 889 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 236 | 1002 | 889 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 236 | 802 | 889 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 697 | 752 | 339 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mt | 262 | 743 | 713 | 276 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| side | 17 | 236 | 200 | 889 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| tiles big | 242 | 389 | 752 | 215 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 1142 | 1408 | 92 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| tile hero | 242 | 389 | 370 | 215 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 18px |
| chrome | 17 | 195 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| banner i | 242 | 623 | 752 | 60 | 13px 400 | rgb(37, 99, 235) | rgb(232, 240, 254) | 14px |
| mocknote | 16 | 108 | 625 | 70 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hsp | 243 | 489 | 368 | 113 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 253 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| bar | 242 | 322 | 752 | 48 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| tile  | 625 | 512 | 370 | 92 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mini-disc | 242 | 1055 | 752 | 43 | 11px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| tile  | 816 | 389 | 178 | 109 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile  | 625 | 389 | 178 | 109 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| v  | 260 | 426 | 334 | 40 | 40px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| ask | 252 | 262 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |
| v  | 643 | 546 | 334 | 20 | 20px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| logo | 30 | 255 | 173 | 38 | 17px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| nv back | 30 | 296 | 173 | 35 | 13px 500 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv | 30 | 339 | 173 | 35 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |

## 9. Accessibility and keyboard

The page title is the one `h1` (from `PageLayout`); `Holdings`, `By gold type` and the empty-state heading are headings of the next level. Tiles are plain text blocks; a tile whose value is `–` carries the `title` on the value element and the same text as `aria-label` on that element so assistive technology reads it too. The table is a real `table` with `th scope="col"`; the holding name is a native `button` (Tab, Enter, Space) and the row click is a mouse convenience; the `Family total` row is not interactive. The filter chips are native buttons with `aria-pressed` and a visible focus ring (`--ui-focus`). The donut graphic is `aria-hidden`; the legend carries the information as text; each segment still has its test id and `data-gold-type`. Gain colour is not the only carrier of meaning: the number is printed. The loading block has `role="status"` and `aria-busy`; the error block has `role="alert"`. The disabled demat card button is a real `disabled` button (not focusable). `Add a cost` inside `ReturnsFootnote` is already a real button. All motion respects `prefers-reduced-motion`; none is required.

## 10. Red tests and fixtures

**Red tests: handoff H-RT1** (`Docs/orchestration/2026-12-10-gre-h-rt1-handoff.md`; the test file is merged on `batch/gre`; each test fails today only because the component files are missing). **Read the file before you build; it is the contract.**

| Test file | Test name (exact) | Components under test |
|---|---|---|
| `frontend/src/features/gold/GoldDashboardPage.test.tsx` | `gd-dashboard renders eight tiles in drawn order` | `GoldDashboardPage`, `GoldTiles`, `GoldDisclaimer` |
| same | `holdings table has columns Holding, Owner, Qty, Invested, Value, Return, XIRR` | `GoldHoldingsTable` |
| same | `returns footnote shown when excluded_count > 0 (W1)` | `GoldDashboardPage` with `ReturnsFootnote` |
| same | `rough row shows "about 175 g" and "–" in Invested, Return, XIRR` | `GoldHoldingsTable` rows |
| same | `empty state G2 shows add buttons and no table` | `GoldEmptyState`, `GoldDashboardPage` |
| same | `one member and one type filter (G1b) narrows the table` | `GoldFilters`, `GoldDashboardPage`, `GoldAllocationDonut` |
| same | `loading, partial, error states (S8)` | `GoldDashboardPage` |

**Fixtures (merged, read-only, `frontend/src/features/gold/fixtures/`):** `gold_dashboard_family.json` (golden: six holdings, `tiles.xirr` `20.72`, `share_of_tracked_wealth` null), `gold_dashboard_member.json` (golden: one SGB holding), `gold_empty.json` (golden: no holdings), `gold_stale.json` (golden; **no test reads it and no drawn state uses it**: render it like ready), `gold_error.json` (golden: `{ "detail": "Household member not found." }`; the error state is driven by `status="error"`, not by this payload), `gold_dashboard_rough.json` and `gold_dashboard_unavailable.json` (**hand-made** by Codex, shaped like `Dashboard`: two excluded holdings with `excluded_value` `3190000` and `total_value` `7190000`; and `status` `unavailable`, `price` null, three null tiles, two null physical values). Golden payloads: `backend/tests/fixtures/gre/payloads/gold_dashboard_family.json`, `gold_dashboard_member.json`, `gold_empty.json`, `gold_stale.json`, `gold_error.json`. A field you need that the fixture lacks: stop and report that field.

**Other tests that read names you touch (run them; they must stay green):** `frontend/src/features/gold/goldCopy.test.ts`, `frontend/src/features/assets-shared/assetsSharedCopy.test.ts`, `frontend/src/lib/format.test.ts`, `frontend/src/lib/dataDates.test.ts` (it fails on a hard-coded `as of` or `as on`: print no such words; the date line comes from `PriceSourceLine`). **Not yours, left red:** `AddGoldFlow.test.tsx` (card A-G2), `PhysicalGoldStep.test.tsx` and `QuickCapture.test.tsx` (card A-G3, a later packet). Show each of the seven tests failing for the stated reason, build until they pass, and add no test the packet does not name. If a test and the mockup disagree, the test wins: list it under "differences".

**Test-versus-mockup conflicts already found (the test wins; list them in your report, do not stop):** (a) G1b draws four member tiles labelled `Gold value`, `Invested`, `Profit / loss`, `XIRR`; the test renders the eight `goldCopy.tiles` for every payload. (b) The drawing prints `₹0.93 L` for an invested `92780`; `formatCompactRupees` prints `₹92,780` below one lakh, and `₹24.80 L` where W1 draws `₹24.8 L`; the footnote prints `₹31.90 L` where the drawing and the payload `footnote` say `₹31.9 L`. (c) The drawing prints `Family total ... 258 g fine`; `formatGrams("258.07")` prints `258.07 g`. (d) Legend words `Gold Fund` and `Physical` versus `goldCopy.types`. (e) The drawing's share-of-wealth tile is `4.5%`; the fixture has `null`, so the tile is `–`. (f) Row names come from the fixture (`SBI Gold Fund Direct Growth`, `Grandmother's bangles`), not the drawing's `SBI Gold Fund – Direct Growth`, `Grandmother’s bangles`.

## 11. Allowed and forbidden files

**Allowed to create (only these nine files), all under `frontend/src/features/gold/`:**
- `GoldDashboardPage.tsx`, `GoldTiles.tsx`, `GoldHoldingsTable.tsx`, `GoldAllocationDonut.tsx`, `GoldEmptyState.tsx`, `GoldFilters.tsx`, `GoldDisclaimer.tsx`
- `goldDashboardCopy.ts` (exactly the NEW keys of section 4, nothing more)
- `goldDashboard.types.ts` (the payload types of section 5, nothing else)

Styling uses the repo's Tailwind class pattern with token variables, as `StatusChip.tsx` and `PriceSourceLine.tsx` do; **no new stylesheet, no CSS module, no new colour token.** **Allowed to edit: none.**

**Forbidden (read and import only):** `backend/**`; `frontend/src/features/gold/goldCopy.ts`, `goldCopy.test.ts`, every `*.test.tsx` and every file in `frontend/src/features/gold/fixtures/`; `frontend/src/features/assets-shared/**` (`ReturnsFootnote`, `StatusChip`, `PriceSourceLine`, `assetsSharedCopy.ts` are imported, never edited); `frontend/src/lib/**` (a missing helper is reported, not added); `frontend/src/shell/**` (including `paths.ts`, `layout/PageLayout.tsx`, `routes/portfolio-gold.route.tsx`, the sidebar, the top bar); `frontend/src/components/**`; `frontend/src/features/portfolio/**`; `frontend/src/features/individual-fund/**`; `frontend/src/features/real-estate/**`; the files of cards A-G2 and A-G3 (`AddGoldFlow`, `GoldTypeStep`, `SgbStep`, `EtfStep`, `GoldPurchaseStep`, `GoldReviewStep`, `RoughEntryPrompt`, `PhysicalGoldStep`, `LockerList`, `QuickCapture`, `UnitSplitRow`); `package.json` and lockfiles (no new dependency); every existing screen. A file you need outside the list is reported, not edited.

## 12. Commands

Only `bash Docs/orchestration/wave-fe-check.sh ag-gre-g1 test src/features/gold/GoldDashboardPage.test.tsx src/features/gold/goldCopy.test.ts src/features/assets-shared/assetsSharedCopy.test.ts src/lib/format.test.ts src/lib/dataDates.test.ts`, then `... ag-gre-g1 types`, `... ag-gre-g1 lint src/features/gold`, and `... ag-gre-g1 build` at the end. **Do not pass the directory `src/features/gold` to the test command**: it would also run `AddGoldFlow.test.tsx`, `PhysicalGoldStep.test.tsx` and `QuickCapture.test.tsx`, which belong to other cards and stay red. No other command. They run in WSL on a mirror of your folder. You never run a git command that changes anything; read-only `git status`, `git diff`, `git log` are fine.

## 13. Report block

```
ANTIGRAVITY REPORT: A-G1
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Gold and Real Estate (Antigravity), card A-G1, the Gold dashboard with its empty, filtered, partial, loading and error states. Folder to open: C:\Users\Dell\ag-gre-g1. Branch: ag/gre-g1. This is a NEW folder and project, cut from batch/gre. Read, in order: 1. Docs/orchestration/ui-common-rules-antigravity.md  2. Docs/orchestration/wave-common-rules.md  3. Docs/orchestration/2026-12-10-gre-common-rules.md  4. this packet, top to bottom (Docs/orchestration/2026-12-10-gre-a-g1-packet.md), then the red test frontend/src/features/gold/GoldDashboardPage.test.tsx and the fixtures in frontend/src/features/gold/fixtures/. Show the seven tests failing (the component files are missing), build only the nine allowed files in section 11 until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13, and nothing else. The components are presentational: props in, callbacks out, no fetch, no hook, no router. Where a red test and the mockup differ the test wins (section 10 lists the known cases); otherwise the mockup wins over every sentence of this packet. If a field, string or file is missing (every item marked MISSING), report that item and finish the rest; do not invent it. Use only the strings of section 4, verbatim, through goldDashboardCopy and the existing keys; any other string goes under strings flagged NEW and stays out of the code. Money is a decimal string end to end: never toFixed, Number, parseFloat or arithmetic; show a null as the en dash, never 0. Do not build the benchmark card, the sparkline, the Held in, Sort and Owner dropdowns or the sidebar Live pill. No literal colours, sizes or radii: tokens only. Do not edit any file outside section 11. Never run a git command that changes anything. Do not touch backend/**, the shell, goldCopy.ts or the fixtures. Cards A-G2 and A-G3 are separate packets: leave AddGoldFlow.test.tsx, PhysicalGoldStep.test.tsx and QuickCapture.test.tsx red.
```

## Appendix A. Reference markup (verbatim, light)

### G1 state 1

```html
<div id="mk-gold" class="mkroot"><div class="mockhead"><span class="id">G1</span><h3>Gold dashboard, family combined</h3></div><p class="mocknote">Where "Gold" in the sidebar lands. Eight headline numbers, type split, benchmark card and the holding list. Every tile and row opens the next level (family → type → holding → transactions).</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup G1</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span><span class="new">Live</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><h5>Gold</h5><div class="sub">Prices as on 30 Sep 2026 · Unifolio gold rate (999)</div></div><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><span class="mb g"><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add gold</span></div></div><div class="tiles big">
<div class="tile hero"><div class="l">Total gold value</div><div class="v ">₹40.00 L</div><div class="s">30 Sep 2026 · 6 holdings</div><div class="hsp"><svg viewBox="0 0 300 90" preserveAspectRatio="none" aria-hidden="true"><polygon points="0,90 0.0,80.0 27.3,75.7 54.5,76.8 81.8,67.2 109.1,60.8 136.4,61.9 163.6,52.3 190.9,45.9 218.2,48.0 245.5,36.3 272.7,28.8 300.0,16.0 300,90" fill="var(--hue)" fill-opacity=".13"></polygon><polyline points="0.0,80.0 27.3,75.7 54.5,76.8 81.8,67.2 109.1,60.8 136.4,61.9 163.6,52.3 190.9,45.9 218.2,48.0 245.5,36.3 272.7,28.8 300.0,16.0" fill="none" stroke="var(--hue)" stroke-width="2.2" stroke-linejoin="round" vector-effect="non-scaling-stroke"></polyline></svg></div></div><div class="tile "><div class="l">Total invested</div><div class="v ">₹12.67 L</div><div class="s">6 holdings</div></div><div class="tile "><div class="l">Profit / loss</div><div class="v pos">₹27.33 L</div><div class="s">215.7% return</div></div>
<div class="tile "><div class="l">Family gold XIRR</div><div class="v ">20.72%</div><div class="s">all cash flows</div></div><div class="tile "><div class="l">Gold quantity</div><div class="v ">258.07 g</div><div class="s">fine gold equivalent</div></div><div class="tile "><div class="l">SGB interest received</div><div class="v ">₹25,540</div><div class="s">2 SGB holdings</div></div><div class="tile "><div class="l">Share of tracked wealth</div><div class="v ">4.5%</div><div class="s">of ₹8.80 Cr tracked</div></div><div class="tile "><div class="l">Next SGB maturity</div><div class="v ">Apr 2028</div><div class="s">Series I · 20 g</div></div></div><div class="two eq"><div class="panel"><h6>By gold type <span class="hint">current value</span></h6><div class="donutwrap"><div style="width:112px;height:112px;border-radius:50%;background:conic-gradient(#D97706 0% 19.38061938061938%,#FBBF24 19.38061938061938% 39.86013986013986%,#22C55E 39.86013986013986% 63.23676323676324%,#2563EB 63.23676323676324% 100%);display:grid;place-items:center;flex:none"><div style="width:64px;height:64px;border-radius:50%;background:var(--bg)"></div></div><div style="flex:1;min-width:150px"><div class="legrow"><span><span class="dotk" style="background:#D97706"></span>SGB</span><span>₹7.75 L <small>19.4%</small></span></div><div class="legrow"><span><span class="dotk" style="background:#FBBF24"></span>Gold ETF</span><span>₹8.18 L <small>20.5%</small></span></div><div class="legrow"><span><span class="dotk" style="background:#22C55E"></span>Gold Fund</span><span>₹9.35 L <small>23.4%</small></span></div><div class="legrow"><span><span class="dotk" style="background:#2563EB"></span>Physical</span><span>₹14.72 L <small>36.8%</small></span></div></div></div><div class="insight">63% of your gold is in paper form (SGB, ETF, fund); 37% is physical.</div></div><div class="panel"><h6>Gold itself <span class="badge i">benchmark</span></h6><table class="mt"><tbody><tr><td>1 year</td><td style="text-align:right"><b>34.20%</b></td></tr><tr><td>3 years</td><td style="text-align:right"><b>38.93%</b> p.a.</td></tr><tr><td>5 years</td><td style="text-align:right"><b>27.39%</b> p.a.</td></tr><tr><td>10 years</td><td style="text-align:right"><b>17.46%</b> p.a.</td></tr></tbody></table><div class="hint">Unifolio gold rate history · 30 Sep 2026 · illustrative figures</div></div></div><div class="panel"><h6>Holdings <span style="display:flex;gap:6px;align-items:center"><span class="hint">Type</span><div class="chips"><span class="on">All</span><span class="">SGB</span><span class="">ETF</span><span class="">Fund</span><span class="">Physical</span></div></span></h6><div style="display:flex;gap:8px;margin:0 0 8px;flex-wrap:wrap"><span class="sel">Held in: Any ▾</span><span class="sel">Sort: Value ▾</span><span class="sel">Owner: All ▾</span></div><table class="mt"><thead><tr><th>Holding</th><th>Owner</th><th class="r" style="text-align:right">Qty</th><th style="text-align:right">Invested</th><th style="text-align:right">Value</th><th style="text-align:right">Return</th><th style="text-align:right">XIRR</th><th></th></tr></thead><tbody><tr><td><b>SGB 2020-21 Series I</b><div class="hint">SGB</div></td><td class="m">Mr X</td><td style="text-align:right">20 g</td><td style="text-align:right">₹0.93 L</td><td style="text-align:right"><b>₹3.10 L</b></td><td style="text-align:right" class="pos">234.1%</td><td style="text-align:right">22.3%</td><td><span class="badge w">Early exit open</span></td></tr><tr><td><b>SGB 2023-24 Series III</b><div class="hint">SGB</div></td><td class="m">Mrs X</td><td style="text-align:right">30 g</td><td style="text-align:right">₹1.86 L</td><td style="text-align:right"><b>₹4.65 L</b></td><td style="text-align:right" class="pos">150.0%</td><td style="text-align:right">41.4%</td><td><span class="badge">Matures ’31</span></td></tr><tr><td><b>Nippon India ETF Gold BeES</b><div class="hint">ETF</div></td><td class="m">Mr X</td><td style="text-align:right">6,000 u</td><td style="text-align:right">₹4.11 L</td><td style="text-align:right"><b>₹8.18 L</b></td><td style="text-align:right" class="pos">99.1%</td><td style="text-align:right">31.2%</td><td><span class="badge i">NAV price</span></td></tr><tr><td><b>SBI Gold Fund – Direct Growth</b><div class="hint">Fund</div></td><td class="m">Mrs X</td><td style="text-align:right">19,233 u</td><td style="text-align:right">₹2.71 L</td><td style="text-align:right"><b>₹9.35 L</b></td><td style="text-align:right" class="pos">244.7%</td><td style="text-align:right">23.5%</td><td><span class="badge o">From MF statement</span></td></tr><tr><td><b>22K necklace set</b><div class="hint">Physical</div></td><td class="m">Mrs X</td><td style="text-align:right">60 g</td><td style="text-align:right">₹1.72 L</td><td style="text-align:right"><b>₹8.52 L</b></td><td style="text-align:right" class="pos">395.3%</td><td style="text-align:right">15.7%</td><td><span class="badge">22K · 54.96 g fine</span></td></tr><tr><td><b>24K coins</b><div class="hint">Physical</div></td><td class="m">Mr X</td><td style="text-align:right">40 g</td><td style="text-align:right">₹1.34 L</td><td style="text-align:right"><b>₹6.20 L</b></td><td style="text-align:right" class="pos">362.7%</td><td style="text-align:right">21.4%</td><td><span class="badge">24K · 40.00 g fine</span></td></tr><tr class="tot"><td>Family total</td><td></td><td style="text-align:right">258 g fine</td><td style="text-align:right">₹12.67 L</td><td style="text-align:right">₹40.00 L</td><td style="text-align:right" class="pos">215.7%</td><td style="text-align:right">20.7%</td><td></td></tr></tbody></table></div><div class="mini-disc">Values use the price, source and date shown and may differ from what you receive on sale. Physical gold is valued on gold content only; jewellers may deduct further on resale. SGB interest is estimated from the issue schedule unless updated. Past gold returns do not indicate future returns.</div></div></div></div></div><div class="mock-annot"><div><i>1</i><span><b>Sidebar:</b> Gold row is live (was "Soon"). Same row style as the rest.</span></div><div><i>2</i><span><b>Tiles:</b> the eight numbers from PDF section 08. Numbers use tabular figures and the lakh short form.</span></div><div><i>3</i><span><b>Share of tracked wealth</b> replaces "of net worth" until Equity and Fixed Income exist (Q7).</span></div><div><i>4</i><span><b>Gold Fund row</b> is read from the MF statement, tagged, and cannot be edited here (G12).</span></div><div><i>5</i><span><b>Benchmark card</b> (v2): from our own derived gold-rate history back to 2007, so it ships in G1 (Q2 decided).</span></div></div></div>
```

### G1b state 1

```html
<div id="mk-gold" class="mkroot"><div class="mockhead"><span class="id">G1b</span><h3>Gold dashboard, one member and one type selected</h3></div><p class="mocknote">The filter bar re-scopes every tile. Same screen, Mrs X, type SGB. The scope switcher is the existing family selector; the type chip filters the list and the donut.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup G1b</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span><span class="new">Live</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Mrs X ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><h5>Gold</h5><div class="sub">Mrs X · SGB only · 30 Sep 2026</div></div><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><span class="mb g"><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add gold</span></div></div><div class="tiles"><div class="tile hero"><div class="l">Gold value</div><div class="v ">₹4.65 L</div><div class="s">1 holding</div><div class="hsp"><svg viewBox="0 0 300 90" preserveAspectRatio="none" aria-hidden="true"><polygon points="0,90 0.0,80.0 27.3,75.7 54.5,76.8 81.8,67.2 109.1,60.8 136.4,61.9 163.6,52.3 190.9,45.9 218.2,48.0 245.5,36.3 272.7,28.8 300.0,16.0 300,90" fill="var(--hue)" fill-opacity=".13"></polygon><polyline points="0.0,80.0 27.3,75.7 54.5,76.8 81.8,67.2 109.1,60.8 136.4,61.9 163.6,52.3 190.9,45.9 218.2,48.0 245.5,36.3 272.7,28.8 300.0,16.0" fill="none" stroke="var(--hue)" stroke-width="2.2" stroke-linejoin="round" vector-effect="non-scaling-stroke"></polyline></svg></div></div><div class="tile "><div class="l">Invested</div><div class="v ">₹1.86 L</div><div class="s"></div></div><div class="tile "><div class="l">Profit / loss</div><div class="v pos">₹2.79 L</div><div class="s">150.0% return</div></div><div class="tile "><div class="l">XIRR</div><div class="v ">41.39%</div><div class="s">held 2.8 years</div></div></div><div class="panel"><h6>Holdings <div class="chips"><span class="">All</span><span class="on">SGB</span><span class="">ETF</span><span class="">Fund</span><span class="">Physical</span></div></h6><table class="mt"><thead><tr><th>Holding</th><th>Owner</th><th class="r" style="text-align:right">Qty</th><th style="text-align:right">Invested</th><th style="text-align:right">Value</th><th style="text-align:right">Return</th><th style="text-align:right">XIRR</th><th></th></tr></thead><tbody><tr><td><b>SGB 2023-24 Series III</b><div class="hint">SGB</div></td><td class="m">Mrs X</td><td style="text-align:right">30 g</td><td style="text-align:right">₹1.86 L</td><td style="text-align:right"><b>₹4.65 L</b></td><td style="text-align:right" class="pos">150.0%</td><td style="text-align:right">41.4%</td><td><span class="badge">Matures ’31</span></td></tr></tbody></table></div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>Member banner and scope persistence come from the existing scope provider; no new code.</span></div><div><i>2</i><span>Family totals row is dropped when a filter hides rows to avoid a total that does not match the list.</span></div></div></div>
```

### G2 state 1

```html
<div id="mk-gold" class="mkroot"><div class="mockhead"><span class="id">G2</span><h3>Empty state: no gold yet</h3></div><p class="mocknote">Shown on the Gold page and the Gold row on Investments. Three honest ways in, with the automatic one first.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup G2</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span><span class="new">Live</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><h5>Gold</h5><div class="sub">Nothing added yet</div></div><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><span class="mb g"><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add gold</span></div></div><div class="empty"><b>Track every gram your family owns</b>SGB, gold ETF, gold fund and jewellery in one place, valued daily.<div class="opts"><div><b>Gold funds appear by themselves</b><span class="hint">If you imported a mutual fund statement, gold funds in it will show here with no typing.</span><div style="margin-top:8px"><span class="mb sm">Import a statement</span></div></div><div><b>Add it by hand</b><span class="hint">Under a minute. Pick the type, we fill in the rest.</span><div style="margin-top:8px"><span class="mb sm g">Add gold</span></div></div><div style="opacity:.6"><b>Upload a demat statement</b><span class="hint">Brings in ETFs and SGBs in one step.</span><div style="margin-top:8px"><span class="badge o">Coming soon</span></div></div></div></div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>Uses the existing <code>EmptyState</code> component with a three-card variant.</span></div><div><i>2</i><span>Demat card is disabled until the Phase 3 spike passes.</span></div></div></div>
```

### S8 state 1

```html
<div id="mk-shared" class="mkroot"><div class="mockhead"><span class="id">S8</span><h3>Loading, partial and error states</h3></div><p class="mocknote">Same patterns as the existing pages: skeleton, dash with tooltip, retry.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup S8</span></div><div class="inner" style="padding:18px;min-width:0;display:grid;gap:12px"><div class="grid g3" style="gap:10px"><div class="tile"><div class="ph-img" style="min-height:14px;width:60%;margin-bottom:8px"></div><div class="ph-img" style="min-height:26px;width:90%"></div></div><div class="tile"><div class="l">Gold XIRR</div><div class="v">–</div><div class="s">Held under 1 year. Return % is shown instead.</div></div><div class="tile"><div class="l">Value</div><div class="v">–</div><div class="s">Price unavailable. Add your jeweller's quote.</div></div></div><div class="banner b" style="background:var(--bad-soft);color:var(--bad);border-color:transparent"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l10 18H2z"></path><path d="M12 10v5M12 18h.01"></path></svg><span>We could not load your gold. Your data is safe.</span><span class="x">Try again</span></div></div></div><div class="mock-annot"><div><i>1</i><span>Never show 0 for unknown. Every dash has a tooltip that says what to add.</span></div></div></div>
```

### W1 state 1

```html
<div id="mk-w" class="mkroot"><div class="mockhead"><span class="id">W1</span><h3>Gold dashboard: returns leave out holdings without a cost</h3></div><p class="mocknote">Rough, gift and unknown-cost holdings count in total value (owner N1) but never in profit, return or XIRR. The tiles say exactly what was left out, so the family number is never distorted by an “about 200 g” entry.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup W1</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span><span class="new">Live</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><h5>Gold</h5><div class="sub">Prices as on 30 Sep 2026 · Unifolio gold rate (999)</div></div><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><span class="mb g"><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add gold</span></div></div><div class="tiles big"><div class="tile hero"><div class="l">Total gold value</div><div class="v ">₹71.90 L</div><div class="s">8 holdings · includes 2 without a cost</div><div class="hsp"><svg viewBox="0 0 300 90" preserveAspectRatio="none" aria-hidden="true"><polygon points="0,90 0.0,80.0 27.3,75.7 54.5,76.8 81.8,67.2 109.1,60.8 136.4,61.9 163.6,52.3 190.9,45.9 218.2,48.0 245.5,36.3 272.7,28.8 300.0,16.0 300,90" fill="var(--hue)" fill-opacity=".13"></polygon><polyline points="0.0,80.0 27.3,75.7 54.5,76.8 81.8,67.2 109.1,60.8 136.4,61.9 163.6,52.3 190.9,45.9 218.2,48.0 245.5,36.3 272.7,28.8 300.0,16.0" fill="none" stroke="var(--hue)" stroke-width="2.2" stroke-linejoin="round" vector-effect="non-scaling-stroke"></polyline></svg></div></div><div class="tile "><div class="l">Invested</div><div class="v ">₹12.67 L</div><div class="s">6 holdings with a cost</div></div><div class="tile "><div class="l">Profit / loss</div><div class="v pos">₹27.33 L</div><div class="s">215.7% · 6 holdings with a cost</div></div><div class="tile "><div class="l">Family gold XIRR</div><div class="v ">20.72%</div><div class="s">6 holdings with a cost</div></div></div><div class="banner i"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M12 11v5M12 8h.01"></path></svg><span><b>Returns exclude 2 holdings without a cost (₹31.9 L).</b> They are in the total value. Add what you paid, or let us estimate it, to include them.</span><span class="x">Add a cost</span></div><div class="panel"><h6>Holdings</h6><table class="mt"><thead><tr><th>Holding</th><th>Owner</th><th class="r" style="text-align:right">Qty</th><th style="text-align:right">Invested</th><th style="text-align:right">Value</th><th style="text-align:right">Return</th><th style="text-align:right">XIRR</th><th></th></tr></thead><tbody><tr><td><b>Nippon India ETF Gold BeES</b><div class="hint">ETF</div></td><td class="m">Mr X</td><td style="text-align:right">6,000 u</td><td style="text-align:right">₹4.11 L</td><td style="text-align:right"><b>₹8.18 L</b></td><td style="text-align:right" class="pos">99.1%</td><td style="text-align:right">31.2%</td><td><span class="badge i">NAV price</span></td></tr><tr><td><b>22K necklace set</b><div class="hint">Physical</div></td><td class="m">Mrs X</td><td style="text-align:right">60 g</td><td style="text-align:right">₹1.72 L</td><td style="text-align:right"><b>₹8.52 L</b></td><td style="text-align:right" class="pos">395.3%</td><td style="text-align:right">15.7%</td><td><span class="badge">22K · 54.96 g fine</span></td></tr><tr><td><b>Locker gold</b><div class="hint">Physical · rough entry</div></td><td class="m">Mrs X</td><td style="text-align:right">about 175 g</td><td style="text-align:right">–</td><td style="text-align:right"><b>₹24.8 L</b></td><td style="text-align:right" class="pos">–</td><td style="text-align:right">–</td><td><span class="badge o">Rough</span></td></tr><tr><td><b>Grandmother’s bangles</b><div class="hint">Physical · gift</div></td><td class="m">Mrs X</td><td style="text-align:right">48 g</td><td style="text-align:right">–</td><td style="text-align:right"><b>₹7.1 L</b></td><td style="text-align:right" class="pos">–</td><td style="text-align:right">–</td><td><span class="badge o">Gift · since received</span></td></tr></tbody></table></div><div class="mini-disc">Values use the price, source and date shown and may differ from what you receive on sale. Physical gold is valued on gold content only; jewellers may deduct further on resale. SGB interest is estimated from the issue schedule unless updated. Past gold returns do not indicate future returns.</div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>The footnote names the count and the rupee value left out, and links to the fix. <b>New wording, needs owner approval before any packet.</b></span></div><div><i>2</i><span>Gift holdings show “since received” on their own row only. Rough and unknown rows show “–”, never 0.</span></div><div><i>3</i><span>Rule: spec 12.A.1. Same rule for “same money in gold” and for property appreciation and yield.</span></div></div></div>
```
