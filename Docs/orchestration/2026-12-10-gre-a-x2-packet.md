# Antigravity packet A-X2: Home donut dialog by source, share of wealth tiles, data sources page (S3, S5, W8)

**DRAFT** (10 Dec 2026). **Status: DRAFT until Claude confirms the points in section 6.** Gates (checked 10 Dec 2026 on `batch/gre`): (1) the red tests are merged: `frontend/src/features/home/components/AllocationClassDialog.gre.test.tsx`, `frontend/src/features/home/components/ShareOfWealthTiles.test.tsx`, `frontend/src/features/home/fixtures/fixtures.test.ts` and `frontend/src/features/assets-shared/DataSourcesPage.test.tsx`; (2) the fixtures are merged: `frontend/src/features/home/fixtures/home_allocation_gre.json` and `frontend/src/features/assets-shared/data_sources.json` (read-only); (3) the foundation is merged (`formatRupees` and `formatCompactRupees` through `home/homeFormat.ts`, `formatLegendPercent` in `home/allocationCopy.ts`); (4) the manifest is built; (5) **wording**: S3, S5 and W8 wording is the mockup wording; W8's page wording is marked in the mockup as new and needing owner approval (its note 1): Claude confirms the approval before sending. This card imports no component of another GRE card. Before sending: Claude cuts `C:\Users\Dell\ag-gre-x2` from `batch/gre`, copies the git-ignored `.png` and `.tree.json` files named in section 2 into it, and answers the open points in section 6.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-gre-x2`. Branch: `ag/gre-x2`. New folder and project. Cut from `batch/gre`.

## 1. Status and parent
Plan card A-X2 (`Docs/superpowers/plans/2026-12-10-gold-real-estate-frontend-packets-plan.md`, "Card A-X2" and the packet standard "Task FM-3"). Standing rules: `Docs/orchestration/ui-common-rules-antigravity.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-10-gre-common-rules.md` (this packet adds to them; the program file wins where they differ). The red tests are the contract: they fix component names, files, props, test ids and strings. **What this card builds:** (1) a **new optional prop `bySource?: Record<string, string>`** on the existing `AllocationClassDialog` (this EDITS an existing file) and the one-line forward in the existing `Allocation.tsx` (this EDITS an existing file): `data.by_source[selectedClassKey]`; (2) the new `ShareOfWealthTiles`; (3) the new `DataSourcesPage`; (4) two new copy files and one new props file. **Presentational only:** props in, callbacks out; no fetch, no hook that fetches (Claude wires data). **Out of this card:** mounting `ShareOfWealthTiles` on Home, the route and host of `DataSourcesPage` (spec 12.F.9; Claude decides and says so), the S3 panel badge `includes manual assets` and caption `Illustrative figures.` (drawn context, not built), the shell, every other GRE card, any backend file. **Known payload gaps (do not fill them):** the Home payload has no explicit net or gross share fields beyond what `home_allocation_gre.json` shows (`classes[].percentage`, `by_source`, `tracked_wealth`, `performance_value`, `performance_excluded_value`); and the frontend allocation copy (`allocationCopy.ts`) has no wording for the backend's `not_counted` field (the optional type `Envelope.not_counted?` exists in `home/types.ts`, but no mockup draws it and no string exists): it is **MISSING**, report it, build nothing for it.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S3 | 1 | `Docs/orchestration/gre-mockups/S3/01-the-donut-keeps-its-five-classes-gold-and-real-estate-now-include-the-modules-th.html` | `Docs/orchestration/gre-mockups/S3/01-the-donut-keeps-its-five-classes-gold-and-real-estate-now-include-the-modules-th.png` | `Docs/orchestration/gre-mockups/S3/01-the-donut-keeps-its-five-classes-gold-and-real-estate-now-include-the-modules-th.tree.json` |
| S5 | 1 | `Docs/orchestration/gre-mockups/S5/01-until-equity-and-fixed-income-are-live-net-worth-would-be-wrong-the-tile-says-wh.html` | `Docs/orchestration/gre-mockups/S5/01-until-equity-and-fixed-income-are-live-net-worth-would-be-wrong-the-tile-says-wh.png` | `Docs/orchestration/gre-mockups/S5/01-until-equity-and-fixed-income-are-live-net-worth-would-be-wrong-the-tile-says-wh.tree.json` |
| W8 | 1 | `Docs/orchestration/gre-mockups/W8/01-every-number-says-where-it-came-from-this-page-lists-the-sources-behind-gold-and.html` | `Docs/orchestration/gre-mockups/W8/01-every-number-says-where-it-came-from-this-page-lists-the-sources-behind-gold-and.png` | `Docs/orchestration/gre-mockups/W8/01-every-number-says-where-it-came-from-this-page-lists-the-sources-behind-gold-and.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: no route of its own for S3 and S5: S3 is the dialog that opens from the Home donut legend (the Home page and `Allocation.tsx` already exist); S5 is a tile row, **where it mounts on Home is not drawn: MISSING (Claude)**. W8 is drawn as `Profile › Data sources`; **the route and host (Profile or the Explore methodology route) are not built here: MISSING (Claude decides at wiring time)**. Build the page as content that fills the width given (the drawing centres it at 820 px max width).. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY the pieces below. Everything else in the three frames (shell, `Back`, the S3 Allocation panel, donut and legend, the `Illustrative figures.` caption, the `includes manual assets` badge) is not built.

**(1) S3: `AllocationClassDialog` with a `By source` view.** The dialog stays the existing Radix dialog (title = the class label, description line unchanged: the drawn `Gold · ₹0.44 Cr` title is a named difference, the red tests name the dialog by its label only). When `bySource` is passed and has at least one key, the body shows two tabs `By source` and `By holding` (the drawn `tabsm`; `By source` selected first), and `By source` lists one row per key of `bySource`, in the payload's key order, as label then amount (`formatRupees`, masked with the same `••••••` when `hideValues` is true). `By holding` shows the dialog's existing content unchanged (the fund table, the empty line, the remainder line). When `bySource` is absent or empty, the dialog renders exactly as today with no tabs (the existing `AllocationClassDialog.test.tsx` stays green). Under the source rows, two hints, each shown only with its key: `Gold Fund is counted once. It is not also in Mutual Funds here.` shows when the key `mf_folios` is present; `Look-through is approximate and updates monthly with fund disclosures.` shows when the key `gold_inside_other_funds` is present (drawn: the first as the plain hint, the second in the blue banner).

**(2) S5: `ShareOfWealthTiles`.** A three-tile row (`grid-template-columns: repeat(3, minmax(0, 1fr))`): tile 1 label `Gold`, value = the Gold class share, caption `of tracked wealth · {compact gold value} of {compact tracked wealth}`; tile 2 label `Real Estate`, value = the Real Estate class share, caption `of tracked wealth · net of loans`; tile 3 label `Not yet tracked`, value line `Equity, FDs`, caption `add later to complete net worth`. Under the row the blue banner with the footnote `Tracked wealth is the sum of what you have added so far. It becomes net worth once every asset class is live.`, shown **only while `footnotes` is non-empty**. And the server's rough-entry note (the payload's own `includes N rough entry` text) shown **only while `rough_entry_count` is positive**.

**(3) W8: `DataSourcesPage`.** The hint line `Profile › Data sources` (drawn, plain text, not a link), the page heading `Where gold and property numbers come from` (the only heading), a panel with a table of four columns `Data`, `Source`, `Used for`, `Updated`, one row per source, and the mini disclaimer under the panel. The India Post attribution (from the payload) must be on the page as plain text (section 5, gotcha 10).

### S3 state 1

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
Others
Soon
Profile
Help
Ask Mira
Add data
Family combined ▾
Home
Family combined
Allocation
includes manual assets
Equity
₹1.2 Cr
30%
Debt
₹0.4 Cr
10%
Gold
₹0.44 Cr
14%
Real Estate
₹6.9 Cr
40%
Others
₹0.2 Cr
6%
Illustrative figures.
Gold · ₹0.44 Cr
✕
By source
By holding
Gold module (SGB, ETF, physical)
₹30.65 L
Gold Fund, from MF statement
₹9.35 L
Gold inside other funds (look-through)
₹3.9 L
Gold Fund is counted once. It is not also in Mutual Funds here.
Look-through is approximate and updates monthly with fund disclosures.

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
div.nv.on |
span |
div.nv.dis |
span |
span.soon |
div.nv.dis |
span |
span.soon |
div.nv |
span |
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
div.two |
div.panel |
h6 |
span.badge.i |
div.donutwrap |
div | flex:1; min-width:170px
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
div.legrow |
span |
span |
small |
div.hint | margin-top:6px
div.panel | box-shadow:0 8px 24px rgba(0,0,0,.12)
h6 |
span.m |
div.tabsm |
span.on |
span |
div.kv |
b |
div.kv |
b |
div.kv |
b |
div.hint | margin-top:6px
div.banner | margin-top:8px
span |

Notes:
1. Reuses AllocationClassDialog with a new "By source" tab.
2. Look-through gold stays flagged "approximate", as today.
3. Q3 and Q4 decide whether this merge happens.
```

### S5 state 1

```text
Strings:
Gold
4.5%
of tracked wealth · ₹0.40 Cr of ₹8.80 Cr
Real Estate
72.7%
of tracked wealth · net of loans
Not yet tracked
Equity, FDs
add later to complete net worth
Tracked wealth is the sum of what you have added so far. It becomes net worth once every asset class is live.

Elements:
div.mock.narrow |
div.chrome |
span |
div.inner | padding:18px; min-width:0
div.tiles | grid-template-columns:repeat(3,minmax(0,1fr))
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
div.banner.i |
span |

Notes:
1. Pure copy decision (Q7). The PDFs' 3.3% and 53.1% appear when the full example family exists.
```

### W8 state 1

```text
Strings:
Profile › Data sources
Where gold and property numbers come from
Data
Source
Used for
Updated
Gold ETF and fund prices
AMFI NAV
ETF and fund value; the Unifolio gold rate
daily
SGB series, issue and redemption prices
Reserve Bank of India press releases
SGB schedule; checking our gold rate
as RBI publishes
City property index
NHB RESIDEX
Index estimates
quarterly
PIN, locality, district, state
India Post directory, licensed under GODL-India
Filling the address
monthly
Stamp duty rules
State notifications (Maharashtra, Delhi)
Estimated stamp duty
yearly
Ready Reckoner
Delhi: 2014 notification, keyed by us. Others: the state’s own site, you type the rate
Reference value
yearly
The Unifolio gold rate and index estimates are our own estimates from the public sources above. They are not valuations and are not for tax, loan, legal or sale purposes.

Elements:
div.mock.narrow |
div.chrome |
span |
div.inner | padding:22px; max-width:820px; margin:0 auto
div.hint |
h5 | font:700 22px var(--font-head); color:var(--text); margin:2px 0 12px
div.panel |
table.mt |
thead |
tr |
th |
th |
th |
th |
tbody |
tr |
td |
b |
td |
td |
td.m |
tr |
td |
b |
td |
td |
td.m |
tr |
td |
b |
td |
td |
td.m |
tr |
td |
b |
td |
td |
td.m |
tr |
td |
b |
td |
td |
td.m |
tr |
td |
b |
td |
td |
td.m |
div.mini-disc |

Notes:
1. Needed for the GODL-India attribution and a good habit for every other source. New wording, needs owner approval before any packet.
2. No page like this exists yet; the Explore methodology route could host it (spec 12.F.9).
```

## 4. Every string, verbatim

**Rule (the owner's, 10 Dec): only strings drawn in S3, S5 and W8, plus the strings the red tests pin, may be used, verbatim, through keys. A string you need that is not listed below is reported under "strings flagged NEW" and left out of the code.** Names, numbers and dates drawn in the mockups are illustrative: they come from props or the payload, never from copy.

**Already keyed and reused (read-only):** money through `formatRupees` and `formatCompactRupees` from `frontend/src/features/home/homeFormat.ts`; percent through `formatLegendPercent` from `frontend/src/features/home/allocationCopy.ts` (one digit: `19.38` shows `19.4%`).

**NEW copy keys, in ONE new file `frontend/src/features/home/allocationGreCopy.ts`, exporting `export const allocationGreCopy = { ... } as const;`, exactly these keys and text (mockup in brackets; nothing else goes in the file):**
- `source.tabSource`: `By source` [S3]; `source.tabHolding`: `By holding` [S3]
- `source.labels.manual`: `Gold module (SGB, ETF, physical)` [S3]; `source.labels.mf_folios`: `Gold Fund, from MF statement` [S3]; `source.labels.gold_inside_other_funds`: `Gold inside other funds (look-through)` [S3]
- `source.mfCountedOnce`: `Gold Fund is counted once. It is not also in Mutual Funds here.` [S3]; `source.lookThroughApproximate`: `Look-through is approximate and updates monthly with fund disclosures.` [S3]
- `tiles.gold`: `Gold` [S5]; `tiles.realEstate`: `Real Estate` [S5; **not** the payload's long label `Real Estate (REITs and InvITs)`: the test and the mockup both say `Real Estate`]
- `tiles.trackedWealth`: `of tracked wealth · {value} of {total}` [S5]; `tiles.netOfLoans`: `of tracked wealth · net of loans` [S5]
- `tiles.notTracked`: `Not yet tracked` [S5]; `tiles.notTrackedClasses`: `Equity, FDs` [S5]; `tiles.notTrackedHint`: `add later to complete net worth` [S5]
- `tiles.footnote`: `Tracked wealth is the sum of what you have added so far. It becomes net worth once every asset class is live.` [S5]

**NEW copy keys, in ONE new file `frontend/src/features/assets-shared/dataSourcesCopy.ts`, exporting `export const dataSourcesCopy = { ... } as const;`, exactly these keys and text:**
- `breadcrumb`: `Profile › Data sources` [W8]; `heading`: `Where gold and property numbers come from` [W8]
- `columns`: `["Data", "Source", "Used for", "Updated"]` [W8]
- `disclaimer`: `The Unifolio gold rate and index estimates are our own estimates from the public sources above. They are not valuations and are not for tax, loan, legal or sale purposes.` [W8]

**Drawn in the mockups and NOT keyed (the payload or the test replaces them; do not copy):** the six W8 rows' text (`Gold ETF and fund prices`, `AMFI NAV`, `ETF and fund value; the Unifolio gold rate`, `daily`, and the other rows): the rows are `data_sources.json`, and the test needs the payload strings (`AMFI`, `Mutual fund NAVs used in gold estimates`, `Daily`, ...). The `Illustrative figures.` caption and the drawn amounts and percentages (`4.5%`, `72.7%`, `₹0.40 Cr`, `₹8.80 Cr`, `₹30.65 L`, ...) are illustrative.

## 5. DOM, test ids, buttons, roles

**Files, export names and props (fixed by the red tests; invent no other prop):**

| File | Export | Props |
|---|---|---|
| `features/home/components/AllocationClassDialog.tsx` (EDIT) | `AllocationClassDialog` | the existing `open`, `onClose`, `row`, `hideValues?`, `returnFocusRef?` plus NEW `bySource?: Record<string, string>` |
| `features/home/sections/Allocation.tsx` (EDIT, one line) | `Allocation` | unchanged; passes `bySource` (`data.by_source?.[selectedRow.key]`) to the dialog |
| `features/home/components/ShareOfWealthTiles.tsx` | `ShareOfWealthTiles` | `data: AllocationGre` |
| `features/home/components/ShareOfWealthTiles.props.ts` | type `AllocationGre` | `AllocationResponse & { by_source: Record<string, Record<string, string>>; tracked_wealth: string; footnotes: string[]; rough_entry_count: number; performance_value: string; performance_excluded_value: string }` (do **not** edit `home/types.ts`; the type lives here and `Allocation.tsx` reads `by_source` through it with an optional access) |
| `features/home/allocationGreCopy.ts` | `allocationGreCopy` | none |
| `features/assets-shared/DataSourcesPage.tsx` | `DataSourcesPage` | `sources: { key: string; name: string; used_for: string; update_cadence: string; attribution: string \| null }[]` |
| `features/assets-shared/dataSourcesCopy.ts` | `dataSourcesCopy` | none |

Decimals are strings: never `Number`, `parseFloat`, `toFixed` (the existing text-based `paise` helper in the dialog is the one allowed path). No test id is pinned by the new tests; the existing ones stay; **add none**.

**Gotchas the tests force (read each against its test file):**
1. **Dialog, `By source` visible with no click.** The test reads `By source` and `By holding` and the three amounts straight after the legend click: `By source` is the selected tab on open; `By holding` is a second tab (the existing `components/ui/tabs.tsx` or two native buttons with `role="tab"`); both texts appear exactly once (`getByText` is exact and unique: do not repeat either text as a heading or panel title).
2. **Amounts are unique text nodes.** `getByText(formatRupees("600.00"))` must match one element: put each amount in its own element, alone (no `₹600.00 · 59%`). The existing description line reads `₹1,010.00 · 19.4% of your portfolio` in one element: leave it.
3. **Real Estate dialog.** For `real_estate` the payload is `{ manual: "100.00" }`: the dialog shows `By source`, the amount `formatRupees("100.00")` once, and must **not** contain `Gold inside other funds (look-through)`. The label for `manual` of a non-gold class is **not drawn: MISSING** (section 6): the gold label for `manual` must not appear on a Real Estate dialog by accident, so the label table applies for the class `gold` only; for any other class or key render the amount with no label text and report it.
4. **`bySource` prop test.** The dialog is rendered without `Allocation`, so it reads only its own props (`row`, `bySource`), never `data.by_source` or any context.
5. **Tiles: the percent comes from the payload.** Gold `19.4%` from the `gold` row's `percentage` (`19.38`) via `formatLegendPercent`; Real Estate `0.0%` from `0.00`; the member case `7.25` shows `7.3%`. Do no percent arithmetic. `19.4%` and `0.0%` each appear once.
6. **Tiles: the Gold caption** is built from the gold row's `value` and `data.tracked_wealth` with `formatCompactRupees`: exactly `of tracked wealth · ${formatCompactRupees(value)} of ${formatCompactRupees(tracked)}` (the test builds the same string). The Real Estate caption is the fixed `net of loans` text whatever its value.
7. **Tiles: footnotes.** The mockup footnote shows when `footnotes.length > 0`, hides when it is `[]`. The rough-entry note shows the payload's own string (the entry of `footnotes` that starts with `includes`) when `rough_entry_count > 0`; with `rough_entry_count: 0` and `footnotes: []` neither appears. **Render each text once** (`getByText` is unique). If no `includes ...` entry is present while the count is positive, render nothing and report it (MISSING: the plural wording is not drawn).
8. **Tiles: data replaced.** The component reads only `data` (family, then member on rerender): no memo keyed on the first render, no module state.
9. **Data sources: exactly 7 rows** (one header row plus six; every source is one row; the attribution is **not** a table row). The row's accessible name must contain the source `name` (a plain `tr` does). `getByText(source.name)` must be unique inside the row: print the name once per row. `used_for` and `update_cadence` print as their own elements, verbatim (`Daily`, not `daily`).
10. **Data sources: attribution.** `getByText(attribution)` is page-wide and unique: render each non-null attribution once, as plain text under the table (a `p`), not inside a row cell. W8 draws no attribution at all (its note 1 says one is needed): the placement is a named difference.
11. **The `Data` column** has no field in the payload (`key`, `name`, `used_for`, `update_cadence`, `attribution` only). The mockup's `Data` cell (`Gold ETF and fund prices`, ...) is **MISSING**: render the `Data` column header as drawn, leave the `Data` cell empty and report it. `Source` holds `name`, `Used for` holds `used_for`, `Updated` holds `update_cadence`.
12. One `h1` with the heading text, no second heading with that name. The `Profile › Data sources` line is not a heading.

## 6. States table

| State | Trigger | What shows | Reference |
|---|---|---|---|
| Dialog, no source data | `bySource` undefined or `{}` | today's dialog, no tabs | existing tests |
| Dialog, gold | keys `manual`, `mf_folios`, `gold_inside_other_funds` | tabs, three labelled amounts, both hints | S3 |
| Dialog, real estate | key `manual` only | tabs, one amount, no gold hint | test |
| Dialog, hidden values | `hideValues` true | amounts masked `••••••` | existing pattern |
| Dialog, `By holding` selected | tab click | the existing fund table or the empty line | S3 (tab) |
| Tiles, family | `home_allocation_gre.json` | Gold `19.4%`, Real Estate `0.0%`, not-yet-tracked tile, footnote, rough note | S5 |
| Tiles, member | payload replaced (`tracked_wealth` `2000.00`) | Gold `7.3%` and the new caption | test |
| Tiles, no footnotes | `footnotes` `[]` | no footnote text | test |
| Tiles, no rough entries | `rough_entry_count` 0 | no rough note | test |
| Data sources | `data_sources.json` (6) | 6 rows, attribution line, disclaimer | W8 |
| Tiles with `tracked_wealth` `0.00`, a class row missing, a dialog with an unknown key, data sources with `[]`, loading, error | **MISSING: not drawn** | the page that mounts these decides; render nothing for a missing class row and report | none |

**Open points for Claude (conflicts and MISSING). Antigravity reports, never decides:**
1. **`Equity, FDs` as not yet tracked.** S5 draws equity as not tracked; `home_allocation_gre.json` has equity live (`2200.00`, inside `tracked_wealth`). The test pins the literal `Equity, FDs`. The test wins; the drawn text is fixed copy. Claude decides at wiring whether the tile is still true.
2. **Real Estate share, net of loans.** The caption says `net of loans`, the payload has no net or gross field: the value is the class `percentage` as given. MISSING: no net-of-loans field.
3. **Gold caption versus Real Estate caption.** S5 draws amounts on the Gold tile and `net of loans` on the Real Estate tile; the rule is not stated. Built as drawn and pinned by the tests.
4. **S3 dialog title.** Drawn `Gold · ₹0.44 Cr`; the test names the dialog `Gold` and the existing description line carries the value. Existing behaviour kept.
5. **S3 `includes manual assets` badge, legend percentages, `Illustrative figures.`** Not built.
6. **Labels for `mutual_funds` and for `manual` on Real Estate.** Not drawn. MISSING: render the amount with no label; do not invent a label.
7. **`By source` for classes with `{}` (others).** No tabs, as today.
8. **`performance_value` and `performance_excluded_value`** are on the props type (the fixture test pins them) but no frame draws them. MISSING (Claude).
9. **`not_counted`.** The backend sends it in the Home envelope; the frontend has the optional type and no wording or frame. MISSING.
10. **W8 `Data` cell, W8 attribution placement, W8 breadcrumb as a link, W8 route.** See gotchas 10 and 11; the owner's approval of the new W8 wording is Claude's to confirm before this packet is sent.
11. **Mockup versus payload strings on W8.** The mockup's rows (`AMFI NAV`, `daily`, `Delhi: 2014 notification, keyed by us...`) differ from `data_sources.json` (`AMFI`, `Daily`, `Circle rate reference table`, ...); the test wins and the payload is the text. List the difference.

## 7. Tokens

Map every value through `Docs/orchestration/gre-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (the tables below the generated sections). The frames are the plan's full app layout; build only the content named in section 3. S3: the dialog panel is a card with a soft shadow (use the existing dialog's shadow, never the drawn literal), a heading with a close mark (the existing dialog's), a segmented tab strip (`tabsm`, the selected `span.on`), key/value rows (`div.kv`, label left, bold amount right), a hint (`margin-top:6px`) and a blue banner (`margin-top:8px`). S5: `div.tiles` is a three-column grid with `minmax(0, 1fr)`; each tile has a label (`div.l`), a value (`div.v`, the percent or `Equity, FDs`) and a caption (`div.s`); the banner is the blue info banner (`--info-bg`) under the row; the frame is narrow with padding 18 px. W8: `div.inner` has padding 22 px and `max-width: 820px; margin: 0 auto`; the heading is 22 px bold in the head font (use the page heading token, not the literal); the table is `table.mt` in a panel; the last column is muted (`td.m`); the mini disclaimer sits under the panel. Radii of 14 px and 18 px and paddings of 18 and 22 px have no token: named fidelity differences, do not add a token; use `--space-*` where equal. Plan colours map as in `token-map.md`; `--info` has no exact live tint: use `--info-bg` and report. The Home files use `--ui-*` variables (`--ui-text`, `--ui-text-muted`, `--ui-divider`, `--ui-bg`) as the existing dialog does: follow that file's pattern in the dialog and tiles; `DataSourcesPage` follows the `assets-shared` pattern (`ReturnsFootnote.tsx`).

### S3 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 743 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 171 | 1408 | 580 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 213 | 1002 | 537 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 213 | 1002 | 537 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 213 | 802 | 537 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| two | 242 | 365 | 752 | 342 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 365 | 448 | 342 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| side | 17 | 213 | 200 | 537 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 705 | 365 | 289 | 342 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mock-annot | 16 | 766 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| donutwrap | 262 | 411 | 408 | 149 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 230 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| bar | 242 | 298 | 752 | 48 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| banner | 725 | 597 | 249 | 78 | 13px 400 | rgb(75, 75, 75) | rgb(245, 245, 245) | 14px |
| legrow | 394 | 411 | 276 | 30 | 13px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| legrow | 394 | 441 | 276 | 30 | 13px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| legrow | 394 | 471 | 276 | 30 | 13px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| legrow | 394 | 501 | 276 | 30 | 13px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| legrow | 394 | 530 | 276 | 30 | 13px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| hint | 725 | 556 | 249 | 33 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| ask | 252 | 238 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |
| tabsm | 725 | 414 | 181 | 38 | 13.5px 400 | rgb(75, 75, 75) | rgb(245, 245, 245) | 99px |
| kv | 725 | 469 | 249 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 725 | 496 | 249 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 725 | 524 | 249 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |

### S5 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 420 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 171 | 1408 | 256 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 213 | 1406 | 214 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| tiles | 35 | 231 | 1370 | 98 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 443 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| banner i | 35 | 349 | 1370 | 44 | 13px 400 | rgb(37, 99, 235) | rgb(232, 240, 254) | 14px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| tile  | 958 | 231 | 447 | 98 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile  | 35 | 231 | 447 | 98 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile  | 496 | 231 | 447 | 98 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| v  | 977 | 268 | 409 | 21 | 20px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| v  | 54 | 268 | 409 | 21 | 20px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| v  | 515 | 268 | 409 | 21 | 20px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| s | 977 | 294 | 409 | 18 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| s | 54 | 294 | 409 | 18 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| s | 515 | 294 | 409 | 18 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |

### W8 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 809 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 171 | 1408 | 625 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 310 | 213 | 820 | 582 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mt | 353 | 315 | 1043 | 372 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 332 | 296 | 776 | 410 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mock-annot | 16 | 811 | 1408 | 70 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mini-disc | 332 | 726 | 776 | 46 | 11px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 332 | 235 | 776 | 17 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m | 1280 | 401 | 116 | 86 | 13.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m | 1280 | 335 | 116 | 66 | 13.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m | 1280 | 532 | 116 | 66 | 13.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m | 1280 | 487 | 116 | 45 | 13.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m | 1280 | 597 | 116 | 45 | 13.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m | 1280 | 643 | 116 | 45 | 13.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| id | 16 | 74 | 44 | 24 | 12px 500 | rgb(217, 119, 6) | rgb(254, 243, 226) | 99px |

## 9. Accessibility and keyboard

Dialog: the Radix dialog keeps its own focus trap and Escape; the tabs are a `role="tablist"` with `role="tab"` and `aria-selected` (or the repo's `ui/tabs.tsx`, which does this); the source rows are a `dl` or a table, not bare divs. `ShareOfWealthTiles`: a list or region of three tiles; the percent is text, not colour alone; the banner is `role="note"`. `DataSourcesPage`: one `h1`; a real `table` with `th scope="col"` for the four headers; the attribution and disclaimer are plain paragraphs. Visible focus ring `--ui-focus` on the tab buttons. No motion is drawn; respect `prefers-reduced-motion` for any you add.

## 10. Red tests and fixtures

**Red tests: the merged GRE tests for the Home allocation and the data sources page** (read each file before you build; they are the contract).

| Test file | Test name (exact) | Component under test | Status when you start |
|---|---|---|---|
| `frontend/src/features/home/components/AllocationClassDialog.gre.test.tsx` | `opens Gold from Home, keeps five classes and passes the payload's source amounts` | `AllocationClassDialog` through `Allocation` | red: no `By source` |
| `frontend/src/features/home/components/AllocationClassDialog.gre.test.tsx` | `reads the new bySource prop instead of hard-coding the mockup amounts` | `AllocationClassDialog` | red: prop missing |
| `frontend/src/features/home/components/AllocationClassDialog.gre.test.tsx` | `opens Real Estate from Home and forwards its own source breakdown` | `Allocation`, `AllocationClassDialog` | red: no forward |
| `frontend/src/features/home/components/ShareOfWealthTiles.test.tsx` | the four tests of the file (family shares, replaced member data, footnote, rough-entry note) | `ShareOfWealthTiles` | red: module missing |
| `frontend/src/features/home/fixtures/fixtures.test.ts` | the whole file (the GRE fixture's fields) | none (fixture contract) | expected green already; run it to prove the fixture is untouched |
| `frontend/src/features/assets-shared/DataSourcesPage.test.tsx` | `data sources page lists AMFI, RBI, NHB RESIDEX, India Post (GODL-India), states (W8)` | `DataSourcesPage` | red: module missing |

Also run, as a regression guard (must stay green, never edited): `frontend/src/features/home/components/AllocationClassDialog.test.tsx` and `frontend/src/features/home/sections/Allocation.test.tsx`.

**Fixtures (merged, read-only):** `frontend/src/features/home/fixtures/home_allocation_gre.json` (family: tracked wealth `5212.00`, gold `1010.00`; by_source gold `manual 600.00`, `mf_folios 310.00`, `gold_inside_other_funds 100.00`), `frontend/src/features/assets-shared/data_sources.json` (six sources).

**Test-versus-mockup differences you keep (the test wins):** `Real Estate` tile label while the payload label is the long one; `Equity, FDs` fixed copy while equity is live in the payload; `19.4%` and `0.0%` from the payload where the mockup draws `4.5%` and `72.7%`; the dialog title stays the class label; `data_sources.json` strings instead of the mockup row strings (`AMFI` for `AMFI NAV`, `Daily` for `daily`); the attribution as a line under the table.

If a test and the mockup disagree, build to the test and list the difference in your report; do not edit a test.

## 11. Allowed and forbidden files

**Allowed to create (only these):** `frontend/src/features/home/components/ShareOfWealthTiles.tsx`, `frontend/src/features/home/components/ShareOfWealthTiles.props.ts`, `frontend/src/features/home/allocationGreCopy.ts` (exactly the NEW keys of section 4), `frontend/src/features/assets-shared/DataSourcesPage.tsx`, `frontend/src/features/assets-shared/dataSourcesCopy.ts` (exactly the NEW keys of section 4). Styling uses the repo's Tailwind class pattern with token variables, as `AllocationClassDialog.tsx` and `ReturnsFootnote.tsx` do; **no new stylesheet and no CSS module.**

**Allowed to EDIT (this card edits existing files; only these two, and only as stated):**
1. `frontend/src/features/home/components/AllocationClassDialog.tsx`: add the optional prop `bySource?: Record<string, string>`, the tabs and the `By source` view (section 3); import `allocationGreCopy`. Without `bySource` the rendered output stays as it is today.
2. `frontend/src/features/home/sections/Allocation.tsx`: forward `bySource` at the `<AllocationClassDialog ... />` call (read `by_source` through the `AllocationGre` type with an optional access; add the type import). No other change.

**Imported, never created or edited:** `home/homeFormat.ts`, `home/allocationCopy.ts` (`formatLegendPercent`), `home/types.ts`, `components/ui/*` (dialog, tabs, table), the fixtures.

**Forbidden (read and import only):** `backend/**`; `frontend/src/shell/**`; `frontend/src/lib/**`; `frontend/src/components/**`; `frontend/src/features/home/types.ts`; every other file of `frontend/src/features/home/**` and `frontend/src/features/assets-shared/**` not listed above (including `assetsSharedCopy.ts`, `AssetConsentScreen.*`, `SourceBadge.*`, `StatusChip.*`, `PriceSourceLine.*`, `ReturnsFootnote.*`); every red-test file and fixture; `package.json` and lockfiles (no new dependency); every gold and real-estate component of the other cards. A file you need outside the list is reported, not edited.

## 12. Commands

Only `bash Docs/orchestration/wave-fe-check.sh ag-gre-x2 test src/features/home/components/AllocationClassDialog.gre.test.tsx src/features/home/components/AllocationClassDialog.test.tsx src/features/home/components/ShareOfWealthTiles.test.tsx src/features/home/sections/Allocation.test.tsx src/features/home/fixtures/fixtures.test.ts src/features/assets-shared/DataSourcesPage.test.tsx`, then `... ag-gre-x2 types`, `... ag-gre-x2 lint src/features/home src/features/assets-shared`, and `... ag-gre-x2 build` at the end. Do not pass the directories `src/features/home` or `src/features/assets-shared` to the test command (they would run other cards' tests). No other command. They run in WSL on a mirror of your folder. You never run a git command that changes anything; read-only `git status`, `git diff`, `git log` are fine.

## 13. Report block

```
ANTIGRAVITY REPORT: A-X2
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Gold and Real Estate (Antigravity), card A-X2, the Home donut dialog by source, the share of wealth tiles and the data sources page. Folder to open: C:\Users\Dell\ag-gre-x2. Branch: ag/gre-x2. This is a NEW folder and project, cut from batch/gre. Read, in order: 1. Docs/orchestration/ui-common-rules-antigravity.md  2. Docs/orchestration/wave-common-rules.md  3. Docs/orchestration/2026-12-10-gre-common-rules.md  4. this packet, top to bottom (Docs/orchestration/2026-12-10-gre-a-x2-packet.md), then the red tests listed in section 10 and their fixtures. Show the tests failing for the stated reason, build only the files allowed in section 11 until they pass (two existing files may be edited: AllocationClassDialog.tsx and Allocation.tsx, as stated there; every other existing file is read-only), run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13, and nothing else. Build only what section 3 names: the bySource support in AllocationClassDialog (and its forward in Allocation.tsx), ShareOfWealthTiles, DataSourcesPage, plus allocationGreCopy.ts, dataSourcesCopy.ts and ShareOfWealthTiles.props.ts. The mockup wins over every sentence in the packet, except where a red test and the mockup disagree: then the test wins and you report the difference; never edit a test. If a field, string or file is missing (every item marked MISSING), stop and report that item and finish the rest; do not invent it. Use only the strings of section 4, verbatim, through the two new copy files and the existing keys; any other string goes under strings flagged NEW and stays out of the code. Components are presentational: props in, callbacks out, no fetch, no hooks that fetch (Claude wires them). Money and percentages are decimal strings end to end: never toFixed, Number or float arithmetic. No literal colours, sizes, radii or spacing: tokens only. Never write the word IBJA anywhere. Do not edit any file outside section 11. Never run a git command that changes anything. Do not touch backend/** or the shell.
```

## Appendix A. Reference markup (verbatim, light)

### S3 state 1

```html
<div id="mk-shared" class="mkroot"><div class="mockhead"><span class="id">S3</span><h3>Home allocation donut and the class dialog</h3></div><p class="mocknote">The donut keeps its five classes. Gold and Real Estate now include the modules. The dialog says where each rupee comes from, so the user can trust the slice.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup S3</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><h5>Home</h5><div class="sub">Family combined</div></div><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"></div></div><div class="two"><div class="panel"><h6>Allocation <span class="badge i">includes manual assets</span></h6><div class="donutwrap"><div style="width:120px;height:120px;border-radius:50%;background:conic-gradient(#22C55E 0% 30%,#2563EB 30% 40%,#FBBF24 40% 54%,#D97706 54% 94%,#9B9B9B 94% 100%);display:grid;place-items:center;flex:none"><div style="width:70px;height:70px;border-radius:50%;background:var(--bg)"></div></div><div style="flex:1;min-width:170px"><div class="legrow"><span><span class="dotk" style="background:#22C55E"></span>Equity</span><span>₹1.2 Cr <small>30%</small></span></div><div class="legrow"><span><span class="dotk" style="background:#2563EB"></span>Debt</span><span>₹0.4 Cr <small>10%</small></span></div><div class="legrow"><span><span class="dotk" style="background:#FBBF24"></span>Gold</span><span>₹0.44 Cr <small>14%</small></span></div><div class="legrow"><span><span class="dotk" style="background:#D97706"></span>Real Estate</span><span>₹6.9 Cr <small>40%</small></span></div><div class="legrow"><span><span class="dotk" style="background:#9B9B9B"></span>Others</span><span>₹0.2 Cr <small>6%</small></span></div></div></div><div class="hint" style="margin-top:6px">Illustrative figures.</div></div>
  <div class="panel" style="box-shadow:0 8px 24px rgba(0,0,0,.12)"><h6>Gold · ₹0.44 Cr <span class="m">✕</span></h6><div class="tabsm"><span class="on">By source</span><span>By holding</span></div><div class="kv">Gold module (SGB, ETF, physical)<b>₹30.65 L</b></div><div class="kv">Gold Fund, from MF statement<b>₹9.35 L</b></div><div class="kv">Gold inside other funds (look-through)<b>₹3.9 L</b></div><div class="hint" style="margin-top:6px">Gold Fund is counted once. It is not also in Mutual Funds here.</div><div class="banner" style="margin-top:8px"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M12 11v5M12 8h.01"></path></svg><span>Look-through is approximate and updates monthly with fund disclosures.</span></div></div></div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>Reuses <code>AllocationClassDialog</code> with a new "By source" tab.</span></div><div><i>2</i><span>Look-through gold stays flagged "approximate", as today.</span></div><div><i>3</i><span>Q3 and Q4 decide whether this merge happens.</span></div></div></div>
```

### S5 state 1

```html
<div id="mk-shared" class="mkroot"><div class="mockhead"><span class="id">S5</span><h3>Share-of-wealth tiles and the "tracked wealth" wording</h3></div><p class="mocknote">Until Equity and Fixed Income are live, "net worth" would be wrong. The tile says what it is measuring and why.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup S5</span></div><div class="inner" style="padding:18px;min-width:0"><div class="tiles" style="grid-template-columns:repeat(3,minmax(0,1fr))"><div class="tile "><div class="l">Gold</div><div class="v ">4.5%</div><div class="s">of tracked wealth · ₹0.40 Cr of ₹8.80 Cr</div></div><div class="tile "><div class="l">Real Estate</div><div class="v ">72.7%</div><div class="s">of tracked wealth · net of loans</div></div><div class="tile "><div class="l">Not yet tracked</div><div class="v ">Equity, FDs</div><div class="s">add later to complete net worth</div></div></div><div class="banner i"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M12 11v5M12 8h.01"></path></svg><span>Tracked wealth is the sum of what you have added so far. It becomes net worth once every asset class is live.</span></div></div></div><div class="mock-annot"><div><i>1</i><span>Pure copy decision (Q7). The PDFs' 3.3% and 53.1% appear when the full example family exists.</span></div></div></div>
```

### W8 state 1

```html
<div id="mk-w" class="mkroot"><div class="mockhead"><span class="id">W8</span><h3>Data sources and attribution</h3></div><p class="mocknote">Every number says where it came from; this page lists the sources behind gold and property, with the credit the licences ask for.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup W8</span></div><div class="inner" style="padding:22px;max-width:820px;margin:0 auto"><div class="hint">Profile › Data sources</div><h5 style="font:700 22px var(--font-head);color:var(--text);margin:2px 0 12px">Where gold and property numbers come from</h5><div class="panel"><table class="mt"><thead><tr><th>Data</th><th>Source</th><th>Used for</th><th>Updated</th></tr></thead><tbody><tr><td><b>Gold ETF and fund prices</b></td><td>AMFI NAV</td><td>ETF and fund value; the Unifolio gold rate</td><td class="m">daily</td></tr><tr><td><b>SGB series, issue and redemption prices</b></td><td>Reserve Bank of India press releases</td><td>SGB schedule; checking our gold rate</td><td class="m">as RBI publishes</td></tr><tr><td><b>City property index</b></td><td>NHB RESIDEX</td><td>Index estimates</td><td class="m">quarterly</td></tr><tr><td><b>PIN, locality, district, state</b></td><td>India Post directory, licensed under GODL-India</td><td>Filling the address</td><td class="m">monthly</td></tr><tr><td><b>Stamp duty rules</b></td><td>State notifications (Maharashtra, Delhi)</td><td>Estimated stamp duty</td><td class="m">yearly</td></tr><tr><td><b>Ready Reckoner</b></td><td>Delhi: 2014 notification, keyed by us. Others: the state’s own site, you type the rate</td><td>Reference value</td><td class="m">yearly</td></tr></tbody></table></div>
  <div class="mini-disc">The Unifolio gold rate and index estimates are our own estimates from the public sources above. They are not valuations and are not for tax, loan, legal or sale purposes.</div></div></div><div class="mock-annot"><div><i>1</i><span>Needed for the GODL-India attribution and a good habit for every other source. <b>New wording, needs owner approval before any packet.</b></span></div><div><i>2</i><span>No page like this exists yet; the Explore methodology route could host it (spec 12.F.9).</span></div></div></div>
```
