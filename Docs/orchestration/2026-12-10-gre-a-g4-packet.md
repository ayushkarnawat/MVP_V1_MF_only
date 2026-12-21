# Antigravity packet A-G4: Holding detail: SGB, physical gold, stale price override, Gold Fund link (G9, G10, G11, G12)

**DRAFT** (10 Dec 2026). **Status: READY once Claude confirms the points in section 6.** Gates (checked 10 Dec 2026 on `batch/gre`): (1) the red tests are merged (H-RT3: `frontend/src/features/gold/GoldHoldingDetail.test.tsx`); (2) the fixtures are merged in `frontend/src/features/gold/fixtures/` (`gold_holding_sgb.json`, `gold_holding_physical.json`, `gold_holding_fund_link.json`, `gold_stale.json`; byte-identical copies of the backend goldens); (3) the foundation is merged (`formatRupees`, `formatCompactRupees`, `formatGrams`, `formatPercent`, `formatDate`, `goldCopy.ts`, `goldDashboardCopy.ts`, `PriceSourceLine`, `StatusChip`, `SourceBadge`, `Modal`); (4) the manifest is built; (5) **wording**: every drawn string of G9 to G12 is the owner-approved mockup wording; the G11 banner wording keeps the approved sentence and takes `{n}` and `{date}` from the payload. This card imports no component of A-G1 to A-G3, A-G5 or A-G6. Before sending: Claude cuts `C:\Users\Dell\ag-gre-g4` from `batch/gre`, copies the git-ignored `.png` and `.tree.json` files named in section 2 into it, and answers the open points in section 6.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-gre-g4`. Branch: `ag/gre-g4`. New folder and project. Cut from `batch/gre`.

## 1. Status and parent
Plan card A-G4 (`Docs/superpowers/plans/2026-12-10-gold-real-estate-frontend-packets-plan.md`, "Card A-G4" and the packet standard "Task FM-3"). Standing rules: `Docs/orchestration/ui-common-rules-antigravity.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-10-gre-common-rules.md` (this packet adds to them; the program file wins where they differ). The red tests are the contract: they fix component names, files, props, test ids and strings. **What this card creates (five components and one copy file):** `GoldHoldingHeader`, `SgbDetail`, `PhysicalDetail`, `StalePriceSheet`, `GoldFundLinkCard`, `goldDetailCopy.ts`. **Presentational only:** props in, callbacks out. Merged routes exist for `GET /gold/holdings/{id}`, `POST /gold/holdings/{id}/price-override` and `PATCH /gold/holdings/{id}` (`pledged`), but hooks, fetching, the detail page that composes header, tabs and panels, the pledge's loan row (no route creates it) and the early-exit opt-in are **not built here** (wiring is Claude's: MISSING). **Out of this card:** the shell, the dashboard and its table (A-G1), the add flow (A-G2, A-G3), past holdings and reminders (A-G5), the price source sheet and benchmark (A-G6), any backend file.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| G9 | 1 | `Docs/orchestration/gre-mockups/G9/01-all-twelve-attributes-from-the-brief-adapted-to-type-with-the-interest-schedule.html` | `Docs/orchestration/gre-mockups/G9/01-all-twelve-attributes-from-the-brief-adapted-to-type-with-the-interest-schedule.png` | `Docs/orchestration/gre-mockups/G9/01-all-twelve-attributes-from-the-brief-adapted-to-type-with-the-interest-schedule.tree.json` |
| G10 | 1 | `Docs/orchestration/gre-mockups/G10/01-jewellery-bought-last-month-shows-a-loss-because-making-charges-and-gst-are-not.html` | `Docs/orchestration/gre-mockups/G10/01-jewellery-bought-last-month-shows-a-loss-because-making-charges-and-gst-are-not.png` | `Docs/orchestration/gre-mockups/G10/01-jewellery-bought-last-month-shows-a-loss-because-making-charges-and-gst-are-not.tree.json` |
| G11 | 1 | `Docs/orchestration/gre-mockups/G11/01-if-the-newest-rate-is-older-than-three-business-days-say-so-for-physical-gold-a.html` | `Docs/orchestration/gre-mockups/G11/01-if-the-newest-rate-is-older-than-three-business-days-say-so-for-physical-gold-a.png` | `Docs/orchestration/gre-mockups/G11/01-if-the-newest-rate-is-older-than-three-business-days-say-so-for-physical-gold-a.tree.json` |
| G12 | 1 | `Docs/orchestration/gre-mockups/G12/01-no-typing-and-no-double-entry-the-row-is-read-live-from-the-mf-tables-and-tagged.html` | `Docs/orchestration/gre-mockups/G12/01-no-typing-and-no-double-entry-the-row-is-read-live-from-the-mf-tables-and-tagged.png` | `Docs/orchestration/gre-mockups/G12/01-no-typing-and-no-double-entry-the-row-is-read-live-from-the-mf-tables-and-tagged.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: no route of its own. G9, G10 and G12 draw the gold holding detail page under `paths.gold()` (the path comes from the code's `paths.ts`; the id segment and **how the page composes these components, the tab strip and the hooks are not drawn or built: MISSING (Claude)**). G11 draws the dashboard with the Override price sheet open over it; this card builds only the sheet and the stale banner that opens it. Build the components as content that fills the width given.. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY the five components below. Everything else in the four frames (shell, `Back`, page title and sub line beyond the header, the action buttons, the tab strip, the holdings table of G11, the mini disclaimer) is not built.

**(1) `GoldHoldingHeader`, from G9 and G10:** breadcrumb `Gold › SGB` (or `Gold › Physical`), the name as the page heading, the owner name(s) (`gd-detail-owner`), and the badges: `Early exit open` (SGB, when the window is open) and `Pledged` (physical, when pledged). The drawn sub line text after the owner (`Held in ...`, `Locker / home · 60 g · 22K`) is **not built** (no field). The action buttons `Add purchase`, `Record sale`, `Edit` are **not built** (no callback in the contract).

**(2) `SgbDetail`, from G9:** the panel `The twelve attributes` (a two-column key/value grid) built **only for the attributes the payload supplies**: `Gold type` (`SGB`, from `holding.gold_type` through `goldDashboardCopy.filters`), `Investment name`, `Current value` (`formatRupees(holding.value)`), `Owner`, `Profit / loss` (`formatRupees(holding.gain)`, positive tone), `Return %` (`formatPercent(return_pct, { digits: 2 })`), `Investment amount` (`formatRupees(invested)`), `Quantity` (`formatGrams(quantity)`), `XIRR` (`formatPercent(xirr, { digits: 2 })`); the other drawn attributes are **not built** (section 6). Beside it the panel `Interest` with `Maturity` (`gd-detail-maturity`), the line `Estimated from the issue schedule.` and the underlined action `Correct a payment`; and the panel with the table `Interest dates | Amount | Source` (every schedule row).

**(3) `PhysicalDetail`, from G10 (and the banner of G11):** a four-tile row (`Value today` hero, `Invested`, `Profit / loss`, `XIRR`); the panel `Why this number` (the blue insight text, then the `Price source` row and `Add a jeweller quote`); the panel `Pledged for a loan` (switch; when pledged `Lender`, `Outstanding`, the note). When the price is stale, the warning banner with `Override price` above the tiles.

**(4) `StalePriceSheet`, from G11:** the sheet `Override price · {name}` with the fields `Price per gram of fine gold *`, `As on *`, `Note`, the hint, `Cancel` and `Save override`.

**(5) `GoldFundLinkCard`, from G12:** the one-row table, the tag `From MF statement` and the blue banner with `View in Mutual Funds`; no edit actions.

### G9 state 1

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
Gold › SGB
SGB 2020-21 Series I
Mr X · Held in RBI Retail Direct / bank
Early exit open
Add purchase
Record sale
Edit
Overview
Transactions
Interest
Price history
The twelve attributes
Gold type
SGB
Current price
₹15,500 / g · Unifolio gold rate 999 · 30 Sep 2026
Investment name
SGB 2020-21 Series I
Current value
₹3,10,000
Owner
Mr X
Profit / loss
₹2,17,220
Investment date
28 Apr 2020
Return %
234.12%
Investment amount
₹92,780
With interest
249.12%
Quantity
20 g
XIRR
22.28% · 20.65% price only
Purchase price
₹4,639 / g
Maturity
28 Apr 2028
Interest
Per payment
₹1,159.75
Payments so far
12 · ₹13,917
Next interest
28 Oct 2026
Estimated from the issue schedule.
Correct a payment
Price, last 12 months
Unifolio gold rate 999 per 10 g, in thousands · illustrative
Interest dates
Amount
Source
28 Oct 2020
₹1,159.75
schedule
28 Apr 2021
₹1,159.75
schedule
28 Apr 2026
₹1,159.75
you edited
9 more payments · show all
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
div.hint |
h5 |
div.sub |
div | display:flex; gap:6px; align-items:center
span.badge.w |
span.mb |
span.mb |
span.mb |
div.tabsm |
span.on |
span |
span |
span |
div.two |
div.panel |
h6 |
div.fgrid | gap:0 24px
div.kv |
b |
div.kv |
b |
div.kv |
b |
div.kv |
b |
div.kv |
b |
div.kv |
b.pos |
div.kv |
b |
div.kv |
b.pos |
div.kv |
b |
div.kv |
b.pos |
div.kv |
b |
div.kv |
b |
div.kv |
b |
div.kv |
b |
div | display:grid; gap:12px; align-content:start
div.panel |
h6 |
div.kv |
b |
div.kv |
b |
div.kv |
b |
div.hint |
u |
div.panel |
h6 |
div.hint |
table.mt |
thead |
tr |
th |
th | text-align:right
th |
tbody |
tr |
td |
td | text-align:right
td |
span.badge.ok |
tr |
td |
td | text-align:right
td |
span.badge.ok |
tr |
td |
td | text-align:right
td |
span.badge |
tr |
td.m |
div.mini-disc |

Notes:
1. Card rows adapt to type: SGB shows interest and maturity; physical shows purity and fine grams; ETF and fund show units and price date.
2. The 12 attributes are a two-column definition list so the page reads like a sheet, not a form.
3. Interest rows are generated, then overridable one by one (source = schedule or manual).
```

### G10 state 1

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
Gold › Physical
22K necklace set
Mrs X · Locker / home · 60 g · 22K
Pledged
Edit
Value today
₹8,51,880
54.96 g × ₹15,500
Invested
₹1,72,000
bill incl. making and GST
Profit / loss
₹6,79,880
395.28%
XIRR
15.72%
since 18 Oct 2015
Why this number
Valued on gold content only: fine gold × Unifolio gold rate (999). Making charges and GST are not added back. A piece bought recently often shows roughly 10 to 20 percent below what you paid; that is expected.
Price source
Unifolio gold rate 999 · 30 Sep 2026
Resale deduction
None applied
Add a jeweller quote
Pledged for a loan
Yes
No
Lender
Local bank
Outstanding
₹2,00,000
Reduces net gold value once. Not shown again under Liabilities.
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
div.hint |
h5 |
div.sub |
div | display:flex; gap:6px; align-items:center
span.badge |
span.mb |
div.tiles |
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
div.two |
div.panel |
h6 |
div.insight | margin:0
div.kv | margin-top:8px
b |
div.kv |
b |
u |
div.panel |
h6 |
div.chips | margin-bottom:8px
span.on |
span |
div.fgrid |
div.field |
label |
div.in |
span |
div.field |
label |
div.in |
span |
div.hint | margin-top:6px
div.mini-disc |

Notes:
1. Optional pledge toggle follows PDF section 10. Stored as one asset_liabilities row.
2. Only physical gold allows a manual price; the source then reads "Manual".
```

### G11 state 1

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
Price as on 25 Sep · feed delayed
Add gold
Gold rate has not updated for 3 business days. Values use the last price (25 Sep). We are retrying.
Details
Holdings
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
Price delayed
22K necklace set
Physical
Mrs X
60 g
₹1.72 L
₹8.52 L
395.3%
15.7%
22K · 54.96 g fine
Override price · 22K necklace set
Price per gram of fine gold *
₹15,200
As on *
30 Sep 2026
Note
For example, jeweller buy-back quote
The source will show “Manual”. Remove the override any time to go back to the feed.
Cancel
Save override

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
div.banner.w |
span |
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
div.scrim |
div.sheet |
h5 | margin:0 0 8px; font-family:var(--font-head); color:var(--text)
div.fgrid |
div.field |
label |
div.in |
span |
div.field |
label |
div.in |
span |
div.field | margin-top:8px
label |
div.in.ph |
div.hint | margin-top:8px
div | display:flex; justify-content:flex-end; gap:8px; margin-top:12px
span.mb |
span.mb.g |

Notes:
1. A feed failure is also emailed to the team through the existing job-failure alert.
2. Override is stored as an asset_valuations row with source manual_override.
```

### G12 state 1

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
Holdings
Holding
Owner
Qty
Invested
Value
Return
XIRR
SBI Gold Fund – Direct Growth
Fund
Mrs X
19,233 u
₹2.71 L
₹9.35 L
244.7%
23.5%
From MF statement
SBI Gold Fund
comes from your mutual fund statement, so it is counted here once and kept out of Mutual Funds in net worth. Update it by importing a newer statement.
View in Mutual Funds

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
span.badge.o |
div.banner.i | margin-top:10px
span |
b |
span.x |

Notes:
1. Indicative grams: fund value ÷ 24K price per gram (PDF section 02). Marked as indicative in the fine-gold total.
2. The Mutual Funds screens still show this fund exactly as today (Q3).
```

## 4. Every string, verbatim

**Rule (the owner's, 10 Dec): only strings drawn in these four mockups, plus the strings the red tests pin, may be used, verbatim, through keys. A string you need that is not listed below is reported under "strings flagged NEW" and left out of the code.** Names, numbers and dates drawn in the mockups are illustrative: they come from props or the payload, never from copy.

**Already keyed and reused (exact text, read-only):** `goldCopy.title` (`Gold`), `goldCopy.disclaimer` (shown by the page, not by you), `goldCopy.rateSource`, `goldCopy.perGram` (`/ g`), `goldDashboardCopy.filters.sgb` (`SGB`) and `.physical` (`Physical`) for the breadcrumb, `goldDashboardCopy.filters.fund` (`Fund`) for the row hint, `goldDashboardCopy.units` (`u`), `assetsSharedCopy.close`. `PriceSourceLine` (merged, assets-shared) is imported for the `Price source` row of the physical page.

**NEW copy keys, in ONE new file `frontend/src/features/gold/goldDetailCopy.ts`, exporting `export const goldDetailCopy = { ... } as const;`, exactly these keys and text (mockup in brackets; nothing else goes in the file):**
- `header.earlyExit`: `Early exit open` [G9]; `header.pledged`: `Pledged` [G10, the badge; also the pledge switch's accessible name, the test pins `Pledged`]; `header.breadcrumbSep`: `›` [G9, G10]
- `sgb.interestHeading`: `Interest` [G9]; `sgb.scheduleName`: `Interest schedule` [the test's table name; **not drawn**: the accessible name only, never visible text]; `sgb.columns`: `["Interest dates", "Amount", "Source"]` [G9]; `sgb.sourceSchedule`: `schedule`, `sgb.sourceManual`: `you edited` [G9]
- `sgb.estimatedNote`: `Estimated from the issue schedule.` [G9]; `sgb.correct`: `Correct a payment` [G9]; `sgb.maturity`: `Maturity` [G9]
- `sgb.attrHeading`: `The twelve attributes` [G9]; `sgb.goldType`: `Gold type`; `sgb.investmentName`: `Investment name`; `sgb.currentValue`: `Current value`; `sgb.owner`: `Owner`; `sgb.profitLoss`: `Profit / loss`; `sgb.returnPct`: `Return %`; `sgb.investmentAmount`: `Investment amount`; `sgb.quantity`: `Quantity`; `sgb.xirr`: `XIRR` [all G9]
- `physical.valueToday`: `Value today`; `physical.invested`: `Invested`; `physical.profitLoss`: `Profit / loss`; `physical.xirr`: `XIRR` [G10]
- `physical.whyHeading`: `Why this number` [G10]; `physical.whyBody`: `Valued on gold content only: fine gold × Unifolio gold rate (999). Making charges and GST are not added back. A piece bought recently often shows roughly 10 to 20 percent below what you paid; that is expected.` [G10, the × is U+00D7]
- `physical.priceSource`: `Price source` [G10]; `physical.addQuote`: `Add a jeweller quote` [G10]
- `physical.pledgeHeading`: `Pledged for a loan` [G10]; `physical.lender`: `Lender` [G10]; `physical.outstanding`: `Outstanding` [G10]; `physical.pledgeNote`: `Reduces net gold value once. Not shown again under Liabilities.` [G10]
- `stale.banner`: `Gold rate has not updated for {n} business days. Values use the last price ({date}). We are retrying.` [G11, `3` and `25 Sep` are drawn examples; the test pins `{n} business days`]; `stale.override`: `Override price` [G11, the sheet title stem; the test pins the button name `Override price`]
- `sheet.title`: `Override price · {name}` [G11, the middle dot U+00B7; the test pins the dialog name `Override price · 22K necklace set`]; `sheet.price`: `Price per gram of fine gold *`; `sheet.asOn`: `As on *`; `sheet.note`: `Note` (exactly, the test pins `getByLabelText("Note")`); `sheet.notePlaceholder`: `For example, jeweller buy-back quote`; `sheet.hint`: `The source will show “Manual”. Remove the override any time to go back to the feed.` (curly quotes U+201C and U+201D as drawn); `sheet.cancel`: `Cancel`; `sheet.save`: `Save override` [all G11]
- `fund.tag`: `From MF statement` [G12]; `fund.body`: `comes from your mutual fund statement, so it is counted here once and kept out of Mutual Funds in net worth. Update it by importing a newer statement.` [G12; rendered after the holding name in one paragraph, see section 5 gotcha 8]; `fund.view`: `View in Mutual Funds` [G12]
- `fund.columns`: not keyed again: the row uses `goldCopy.columns` (`Holding, Owner, Qty, Invested, Value, Return, XIRR`) exactly as the mockup draws them.

**Drawn but NOT built (do not add keys):** the shell and sidebar; `Back`; the breadcrumb page chrome beyond `Gold › SGB`; the sub line `Held in RBI Retail Direct / bank` and `Locker / home · 60 g · 22K` (no field, section 6); `Add purchase`, `Record sale`, `Edit`; the tab strip `Overview, Transactions, Interest, Price history`; `Current price`, `Investment date`, `With interest`, `Purchase price`, the XIRR `price only` figure, `Per payment`, `Payments so far`, `Next interest` and the line `9 more payments · show all` (no field or no client arithmetic allowed); `Price, last 12 months` and its chart (no series); `Resale deduction` / `None applied`; the sub lines `since 18 Oct 2015` and `bill incl. making and GST` (see section 6); G11's page chrome (`Price as on 25 Sep · feed delayed`, `Add gold`, `Details`, the holdings table and its `Price delayed` and `22K · 54.96 g fine` badges: the dashboard's, not this card's); the `Yes` / `No` chips of the pledge (the red test requires a switch); the mini disclaimer (the page mounts `GoldDisclaimer` once); the mockup annotations (team notes, never UI).

## 5. DOM, test ids, buttons, roles

**Files, export names and props (fixed by the red tests and the Codex RT3 contract; invent no other prop; types are yours, import `GoldHoldingDetail` and `GoldPriceView` from `./types` and `GoldHoldingView` from `./types`):**

| File | Export | Props |
|---|---|---|
| `features/gold/GoldHoldingHeader.tsx` | `GoldHoldingHeader` | `data: GoldHoldingDetail`, `asOf: string` (ISO date) |
| `features/gold/SgbDetail.tsx` | `SgbDetail` | `data: GoldHoldingDetail`, `onCorrectPayment()` |
| `features/gold/PhysicalDetail.tsx` | `PhysicalDetail` | `data: GoldHoldingDetail`, `price: GoldPriceView`, `onTogglePledge(next: boolean)`, `onAddJewellerQuote()`, `onOverridePrice()`, `lender?: string`, `outstanding?: string` |
| `features/gold/StalePriceSheet.tsx` | `StalePriceSheet` | `open: boolean`, `holding: GoldHoldingView`, `onSave({ price_per_g: string; as_of: string; note: string })`, `onClose()` |
| `features/gold/GoldFundLinkCard.tsx` | `GoldFundLinkCard` | `data: GoldHoldingDetail`, `onOpenFund(id: string)` |
| `features/gold/goldDetailCopy.ts` | `goldDetailCopy` | none |

Decimals are strings: never `Number`, `parseFloat`, `toFixed`. Test ids (the only ones allowed): `gd-detail-owner`, `gd-detail-maturity`, `gd-physical-honest-number`, `gd-physical-calculation`, `gd-physical-outstanding`, `gd-stale-banner`.

**Gotchas the tests force (read each against `GoldHoldingDetail.test.tsx`):**
1. **`GoldHoldingHeader`**: the holding name is the only `heading` (an `h1`; the test finds it by role and name, so no second heading may carry the same name). `gd-detail-owner` holds the owner name(s): render `data.holding.owners` names in order joined with `, ` (the test reads `owners[0].name`; shares are not drawn). The badge `Early exit open` shows only when `data.early_exit_date` is not null and `asOf >= data.early_exit_date` (compare the two ISO strings as text; the test flips `asOf` to `2025-04-27`, the day before `2025-04-28`, and the badge must vanish). When `data.pledged` is true a second badge `Pledged` shows (G10). Breadcrumb `Gold › SGB` or `Gold › Physical` is plain text (no route prop: MISSING, Claude wires the link).
2. **`SgbDetail`**: a `table` named `Interest schedule` (`aria-label`, not visible), columns exactly `Interest dates`, `Amount`, `Source` (the three `columnheader` texts, nothing appended), **one body row per `data.schedule` entry, all of them** (the test counts rows: the drawn `9 more payments · show all` collapse is **not built**, the test wins). Row text: `formatDate(date)`, `formatRupees(amount)` (the test builds its expectation with the same formatter; never `toFixed`), and the source text. The source cell shows the payload's `source` string for `schedule` (`schedule`, tone `ok` when `received` is true) and `you edited` for `manual` (neutral tone); any other value is shown as given and reported. `gd-detail-maturity` contains `formatDate(data.maturity_date)` and sits next to the label `Maturity`. `Correct a payment` is a native `button` calling `onCorrectPayment()` once.
3. **`PhysicalDetail`**: the hero tile `Value today` shows `formatRupees(data.honest_number)` in `gd-physical-honest-number`; the sub line is `gd-physical-calculation`: `formatGrams(data.holding.fine_grams)`, then ` × `, then `formatRupees(price.price_per_g)` (`54.96 g × ₹15,500`). Tiles `Invested` (`formatRupees(holding.invested)`), `Profit / loss` (`formatRupees(holding.gain)`, sub `formatPercent(holding.return_pct, { digits: 2 })`), `XIRR` (`formatPercent(holding.xirr, { digits: 2 })`, no sub). The panel `Why this number` holds `whyBody`. The `Price source` row is the merged `PriceSourceLine` given `quote={price}` (it already formats `30 Sep 2026` and the rate source; the drawn text `Unifolio gold rate 999` differs from `goldCopy.rateSource` `Unifolio gold rate (999)`: named difference, the foundation wins). `Add a jeweller quote` is a native button calling `onAddJewellerQuote()`.
4. **Pledge**: `role="switch"` on a button with `aria-checked={data.pledged}` and the accessible name exactly `Pledged` (`aria-label`; the visible panel heading is `Pledged for a loan`). Click calls `onTogglePledge(!data.pledged)` (the test expects `true` from unpledged, `false` from pledged). It is a controlled switch: the parent re-renders with the new `data`. When `data.pledged` is true two more rows show: `Lender` (a read-only text input whose `aria-labelledby` is the visible label `Lender`, `value={lender ?? ""}`; the test uses `getByLabelText("Lender")` and `toHaveValue("Local bank")`) and `Outstanding` (`gd-physical-outstanding` contains `formatRupees(outstanding)`), then the `pledgeNote`. There is no callback to edit lender or outstanding: both are read-only (MISSING, section 6). The drawn `Yes` / `No` chips are not built.
5. **Stale price (inside `PhysicalDetail`)**: when `price.stale_business_days > 3` (the backend's rule, `backend/app/services/gold/valuation.py`) show `gd-stale-banner` (a `role="status"` region, the drawn warning banner style) with the `stale.banner` text, `{n}` is `String(price.stale_business_days)` (`4 business days` in the test), `{date}` is `formatDate(price.as_of)` (the drawing shows `25 Sep` without a year: named difference), and inside it a native button named exactly `Override price` calling `onOverridePrice()`. The test renders a stale price and clicks that button. Where else the link may sit is not drawn.
6. **`StalePriceSheet`**: `Modal` with `variant="sheet"`, `isOpen={open}`, `onClose={onClose}`, title `Override price · {holding.name}` (the dialog's accessible name; the test expects `Override price · 22K necklace set`). Three fields with real labels tied by `htmlFor` and `useId`: `Price per gram of fine gold *` (`type="text"` with `inputMode="decimal"`, string value), `As on *` (`type="date"`, the value is the ISO text the test sets), `Note` (label text exactly `Note`, placeholder `For example, jeweller buy-back quote`). Below, the `hint`. Footer: `Cancel` (calls `onClose()`) and the primary `Save override`. `Save override` calls `onSave({ price_per_g, as_of, note })` with exactly those three string keys (the test asserts the object is equal: add no other key). Initial values are empty strings (the drawn `₹15,200` and `30 Sep 2026` are examples). The Save button is disabled until `Price per gram of fine gold *` and `As on *` both have text (the stars mean required; a rule the mockup implies and does not draw: report it). When `open` is false nothing is rendered (the `Modal` does that).
7. **`GoldFundLinkCard`**: one table row as G12 draws it (columns `goldCopy.columns`): name with the hint `Fund` below it, owner, quantity as units (`19,233 u`: integer part through `formatIndianInteger` and `goldDashboardCopy.units`; copy the private `formatUnits` logic of `GoldHoldingsTable.tsx` into your file, do not import it), invested and value through `formatCompactRupees` (`₹2.71 L`, `₹9.35 L`), return through `formatPercent(return_pct)` (green), XIRR through `formatPercent(xirr)`, then the badge `From MF statement`. Below it the blue info banner and the button `View in Mutual Funds` (calls `onOpenFund(data.holding.id)`). **No `Edit`, `Add purchase`, `Record sale` or `Override price` button or link may exist** (the test checks all four by role).
8. **The holding name must appear exactly once as an element's own text** (`getByText(fund.holding.name)` fails on two matches). The drawn banner bolds the short name `SBI Gold Fund`; build the banner as one paragraph `{holding.name} {fund.body}` in a single text node with **no bold span** (named difference, section 6).
9. Every button is a native `button` with a visible focus ring (`--ui-focus`); the switch shows its state by text or position, not colour alone.

## 6. States table

| State | Trigger | What shows | Reference |
|---|---|---|---|
| SGB header, window open | `early_exit_date` not null and `asOf >= early_exit_date` | name, breadcrumb, owner, `Early exit open` | G9 |
| SGB header, window not open | `asOf` before `early_exit_date`, or the date is null | no badge | G9 (test) |
| SGB schedule | `gold_holding_sgb.json`, 12 rows | table, all rows, `Correct a payment`, maturity | G9 |
| Physical, not pledged | `data.pledged` false | tiles, `Why this number`, price source, switch off, `Add a jeweller quote` | G10 |
| Physical, pledged | `data.pledged` true | header badge `Pledged`, switch on, `Lender`, `Outstanding`, note | G10 |
| Physical, stale price | `price.stale_business_days > 3` | `gd-stale-banner` with `Override price` | G11 |
| Override sheet, open | `open` true | sheet with three fields, `Cancel`, `Save override` (disabled until the two starred fields have text) | G11 |
| Fund link | `gold_holding_fund_link.json` | row, tag, banner, `View in Mutual Funds` | G12 |
| Pledged but `lender` or `outstanding` absent | props missing | the rows show empty (not drawn: MISSING) | none |
| Holding with no owner, no price, loading, error | **MISSING: not drawn** | the page that mounts these decides | none |
| SGB detail for a holding with no schedule or no maturity | **MISSING: not drawn** | render the table body empty and omit `Maturity` | none |
| Pledge toggle in flight or failed | **MISSING: not drawn** | none | none |

**Open points for Claude (conflicts and MISSING). Antigravity reports, never decides:**
1. **Pledge control.** G10 draws `Yes` / `No` chips; the red test requires `role="switch"` named `Pledged`. The test wins (a named difference).
2. **Schedule length.** G9 draws three rows plus `9 more payments · show all`; the test needs every row. All rows are built; the collapse is not.
3. **Header sub line.** `Held in RBI Retail Direct / bank` (G9) and `Locker / home · 60 g · 22K` (G10) have no payload field: MISSING, not built. The twelve attributes without a field: `Current price` (no price prop on `SgbDetail`), `Investment date`, `With interest`, `XIRR price only`, `Purchase price` (invested / quantity would be client arithmetic), `Per payment`, `Payments so far` (a sum), `Next interest`: MISSING, not built. The price chart `Price, last 12 months`: no series, MISSING. The tiles' subs `since 18 Oct 2015` and `bill incl. making and GST`: no field, MISSING, not built.
4. **Actions and tabs.** `Add purchase`, `Record sale`, `Edit` (G9, G10) and the tab strip have no callback in the contract: MISSING (Claude wires them in the detail page shell, which no packet card builds).
5. **Lender and outstanding editing.** The contract has no callback: read-only fields; MISSING.
6. **`Resale deduction` / `None applied`** (G10): no field, MISSING, not built.
7. **Where the `Override price` link sits.** The plan says override link; G11 draws only the sheet. It is built inside the stale banner; confirm. The sheet's `onSave` shape (`price_per_g`) differs from the merged route (`PriceOverrideIn.value`): Claude maps it. Save-disabled rule and the empty initial values are undrawn.
8. **Banner date and bold name.** `25 Sep` (no year) is drawn, `formatDate` gives the year; `SBI Gold Fund` is drawn bold and short, the test forces the full name in plain text. Named differences.
9. **`PriceSourceLine`** already contains an inline sheet that A-G6's `PriceSourceSheet` duplicates; Claude decides whether to swap it later (not this card).
10. **Mounting**: the detail page, the tab strip, the hooks, `GoldDisclaimer` (once per page) and the route are Claude's wiring; none is built here.

## 7. Tokens

Map every value through `Docs/orchestration/gre-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (the tables below the generated sections). The frames are the plan's full app layout; build only the content of the main column. Readable from the markup: G9 is a two-column grid (`div.two`): left the panel `The twelve attributes` with a two-column key/value grid (`div.fgrid`, gap `0 24px`, rows `div.kv` with a bold value, gain and return values in the positive colour), right a stack (`display:grid; gap:12px`) of the panels `Interest` (key/value rows and a hint with the underlined `Correct a payment` link) and the schedule table (`table.mt`, amounts right-aligned, source in a badge). G10 is a tile row (`div.tiles`, the first tile `hero`) over a two-column grid: left `Why this number` as the blue insight box with two key/value rows beneath, right `Pledged for a loan` with chips, a two-field grid (`Lender`, `Outstanding`) and a hint. G11's sheet is `div.sheet` over a scrim: heading, a two-column field grid, a full-width `Note` field with margin-top 8px, a hint with margin-top 8px, footer buttons right-aligned with gap 8px and margin-top 12px. G12 is a panel with one table row and a blue banner with margin-top 10px; the badge is the orange `o` badge. Radii 18 px and 14 px have no token (tokens are 8, 12 and 20 px): named fidelity differences, do not add a token. Paddings of 5, 9, 11 and 22 px are named differences; use `--space-*` where equal (4, 8, 12, 16, 24). The primary green button is the repo's existing green primary button (the one the shipped A-G1 and A-X1 cards use; MISSING: Claude names it before sending); never write its gradient as hex. Plan colours map as in `token-map.md` (`--accent` is `--pos`, `--accent-ink` is `--pos-text`, `--info` has no exact live tint: use `--info-bg` and report).

### G9 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 1102 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 171 | 1408 | 895 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 213 | 1002 | 852 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 213 | 1002 | 852 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 213 | 802 | 852 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| two | 242 | 437 | 752 | 331 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| side | 17 | 213 | 200 | 852 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 437 | 448 | 331 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mt | 242 | 783 | 752 | 193 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 1082 | 1408 | 92 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| fgrid | 262 | 483 | 408 | 226 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| panel | 705 | 437 | 289 | 178 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| bar | 242 | 298 | 752 | 65 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 705 | 626 | 289 | 142 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 230 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| mini-disc | 242 | 995 | 752 | 43 | 11px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m | 242 | 934 | 752 | 42 | 13.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| tabsm | 242 | 382 | 363 | 38 | 13.5px 400 | rgb(75, 75, 75) | rgb(245, 245, 245) | 99px |
| kv | 262 | 483 | 193 | 45 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 477 | 483 | 193 | 45 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 262 | 528 | 193 | 45 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 477 | 528 | 193 | 45 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 725 | 564 | 249 | 33 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 725 | 717 | 249 | 33 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| ask | 252 | 238 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |

### G10 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 790 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 171 | 1408 | 627 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 213 | 1002 | 584 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 213 | 1002 | 584 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 213 | 802 | 584 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| two | 242 | 510 | 752 | 197 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| side | 17 | 213 | 200 | 584 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 510 | 448 | 197 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tiles | 242 | 382 | 752 | 109 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 813 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| panel | 705 | 510 | 289 | 197 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| bar | 242 | 298 | 752 | 65 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 230 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| mini-disc | 242 | 726 | 752 | 43 | 11px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| insight | 262 | 555 | 408 | 72 | 12.5px 400 | rgb(75, 75, 75) | rgb(245, 245, 245) | 12px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| tile hero | 242 | 382 | 238 | 109 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 18px |
| tile  | 493 | 382 | 158 | 109 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile  | 664 | 382 | 158 | 109 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile  | 836 | 382 | 158 | 109 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| fgrid | 725 | 590 | 249 | 58 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| hsp | 243 | 430 | 236 | 60 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| kv | 262 | 635 | 408 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 262 | 662 | 408 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 725 | 654 | 249 | 33 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| ask | 252 | 238 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |

### G11 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 943 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 171 | 1408 | 779 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 213 | 1002 | 736 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 213 | 1002 | 736 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 213 | 802 | 736 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| scrim | 217 | 623 | 802 | 326 | 13.5px 400 | rgb(75, 75, 75) | rgba(8, 16, 12, 0.34) | 0px |
| panel | 242 | 422 | 752 | 201 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| side | 17 | 213 | 200 | 736 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| sheet | 401 | 651 | 435 | 269 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 22px |
| mt | 262 | 467 | 713 | 138 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 966 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 230 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| bar | 242 | 298 | 752 | 48 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| banner w | 242 | 365 | 752 | 41 | 13px 400 | rgb(180, 83, 9) | rgb(254, 243, 226) | 14px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| fgrid | 423 | 693 | 391 | 58 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 423 | 758 | 391 | 58 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| in ph | 423 | 776 | 391 | 40 | 13.5px 400 | rgb(155, 155, 155) | rgb(255, 255, 255) | 12px |
| hint | 423 | 823 | 391 | 33 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| field | 423 | 693 | 186 | 58 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 628 | 693 | 186 | 58 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| ask | 252 | 238 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |
| in    | 423 | 710 | 186 | 40 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 628 | 710 | 186 | 40 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| logo | 30 | 231 | 173 | 38 | 17px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| nv back | 30 | 272 | 173 | 35 | 13px 500 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |

### G12 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 733 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 147 | 1408 | 572 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 189 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 189 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 189 | 802 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 275 | 752 | 226 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| side | 17 | 189 | 200 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 735 | 1408 | 70 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 148 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mt | 262 | 320 | 713 | 79 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| banner i | 262 | 408 | 713 | 60 | 13px 400 | rgb(37, 99, 235) | rgb(232, 240, 254) | 14px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 206 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| mocknote | 16 | 108 | 625 | 23 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| ask | 252 | 215 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |
| logo | 30 | 208 | 173 | 38 | 17px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| nv back | 30 | 249 | 173 | 35 | 13px 500 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv | 30 | 292 | 173 | 35 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv   | 30 | 331 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 369 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 407 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv on  | 30 | 445 | 173 | 35 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv   | 30 | 484 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 522 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv | 30 | 630 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv | 30 | 668 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| sel | 817 | 216 | 129 | 31 | 12.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 11px |
| pos | 727 | 340 | 63 | 59 | 13.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |

## 9. Accessibility and keyboard

`GoldHoldingHeader`: one `h1`; the breadcrumb is a `nav` with `aria-label` and the current item `aria-current="page"` (the label text is the key text, the `aria-label` is an accessible name and is reported as NEW if you need a string: use the drawn `Gold` only). `SgbDetail`: a real table with `th scope="col"`; the amount column right-aligned; the attributes are a `dl`. `PhysicalDetail`: the switch has `role="switch"` and `aria-checked`; the stale banner is a `role="status"` region (not colour alone: the text carries it); the `Lender` input is read-only but keyboard-focusable. `StalePriceSheet`: the `Modal` traps focus and closes on Escape (its own behaviour); required fields carry `aria-required`; each input has a real label. `GoldFundLinkCard`: the row is in a real table; the banner is a `role="note"` region; `View in Mutual Funds` is a native button with a visible focus ring (`--ui-focus`). No motion is drawn; respect `prefers-reduced-motion` for any you add.

## 10. Red tests and fixtures

**Red tests: handoff H-RT3** (`Docs/orchestration/2026-12-10-gre-h-rt3-handoff.md`; merged on `batch/gre`; read each file before you build, they are the contract).

| Test file | Test name (exact) | Component under test | Status when you start |
|---|---|---|---|
| `frontend/src/features/gold/GoldHoldingDetail.test.tsx` | `SGB detail shows early-exit badge and interest schedule` | `GoldHoldingHeader`, `SgbDetail` | red: module missing |
| `frontend/src/features/gold/GoldHoldingDetail.test.tsx` | `physical detail shows honest number and pledge` | `PhysicalDetail` | red: module missing |
| `frontend/src/features/gold/GoldHoldingDetail.test.tsx` | `stale price shows override link and sheet saves a manual price (G11)` | `PhysicalDetail`, `StalePriceSheet` | red: module missing |
| `frontend/src/features/gold/GoldHoldingDetail.test.tsx` | `Gold Fund link opens fund page (G12)` | `GoldFundLinkCard` | red: module missing |

The four tests share one file that imports all five components, so the file fails to load until all five exist: build all five before the first green run, and show the failing run first (the failure reason is the missing module).

**Fixtures (merged, beside the tests, read-only):** `frontend/src/features/gold/fixtures/gold_holding_sgb.json`, `gold_holding_physical.json`, `gold_holding_fund_link.json` (byte-identical backend goldens), `gold_stale.json` (backend golden; `price.stale_business_days` is `4`), `gold_dashboard_family.json` (`as_of` `2026-09-30`, `price.stale_business_days` `0`).

**Test-versus-mockup differences you keep (the test wins):** the pledge switch (G10 draws `Yes` / `No`); every schedule row rendered (G9 collapses to three); the `Interest schedule` table name (not drawn); the full holding name in plain text in the fund banner (G12 draws a short bold name); the empty-by-default override sheet; `4 business days` wording from the payload (G11 draws `3`).

If a test and the mockup disagree, build to the test and list the difference in your report; do not edit a test.

## 11. Allowed and forbidden files

**Allowed to create (only these), all under `frontend/src/features/gold/`:** `GoldHoldingHeader.tsx`, `SgbDetail.tsx`, `PhysicalDetail.tsx`, `StalePriceSheet.tsx`, `GoldFundLinkCard.tsx`, `goldDetailCopy.ts` (exactly the NEW keys of section 4). A `<Component>.props.ts` beside a component only if you need a shared type file (list it in the report). Styling uses the repo's Tailwind class pattern with token variables, as `StatusChip.tsx` and `SourceBadge.tsx` do; **no new stylesheet and no CSS module.** **Allowed to edit: none.**

**Imported, never created or edited:** `types.ts` (gold API types), `goldCopy.ts`, `goldDashboardCopy.ts`, `assets-shared/PriceSourceLine.tsx`, `assets-shared/StatusChip.tsx`, `assets-shared/SourceBadge.tsx`, `components/Modal.tsx`, `components/Button.tsx` (or the existing primary button the earlier cards use).

**Forbidden (read and import only):** `backend/**`; `frontend/src/shell/**`; `frontend/src/lib/**` (`format.ts`, `dataDates.ts`, `featureFlags.ts`); `frontend/src/components/**` (`Modal`, `Button`); `frontend/src/features/assets-shared/**` (`SourceBadge`, `StatusChip`, `PriceSourceLine`, the copy files); `goldCopy.ts`, `goldDashboardCopy.ts`, `goldPhysicalCopy.ts` (imported, never edited); every red-test file and fixture; `package.json` and lockfiles (no new dependency); every existing screen. A file you need outside the list is reported, not edited. Also forbidden: every gold component of the other cards (`frontend/src/features/gold/{AddGoldFlow,GoldTypeStep,SgbStep,EtfStep,GoldPurchaseStep,GoldReviewStep,RoughEntryPrompt,PhysicalGoldStep,LockerList,QuickCapture,UnitSplitRow,GoldDashboardPage,GoldHoldingsTable,GoldTiles,GoldFilters,GoldAllocationDonut,GoldEmptyState,GoldDisclaimer}.*` and the files of the two other cards below). Files of cards A-G5 and A-G6: `PastHoldingsTab.*`, `GoldRemindersPanel.*`, `goldPastCopy.ts`, `PriceSourceSheet.*`, `GoldBenchmarkCard.*`, `SameMoneyInGoldCard.*`, `goldBenchmarkCopy.ts`.

## 12. Commands

Only `bash Docs/orchestration/wave-fe-check.sh ag-gre-g4 test src/features/gold/GoldHoldingDetail.test.tsx src/features/gold/goldCopy.test.ts`, then `... ag-gre-g4 types`, `... ag-gre-g4 lint src/features/gold`, and `... ag-gre-g4 build` at the end. Do not pass the directory `src/features/gold` to the test command (it would run other cards' tests). No other command. They run in WSL on a mirror of your folder. You never run a git command that changes anything; read-only `git status`, `git diff`, `git log` are fine.

## 13. Report block

```
ANTIGRAVITY REPORT: A-G4
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Gold and Real Estate (Antigravity), card A-G4. Folder to open: C:\Users\Dell\ag-gre-g4. Branch: ag/gre-g4. This is a NEW folder and project, cut from batch/gre. Read, in order: 1. Docs/orchestration/ui-common-rules-antigravity.md  2. Docs/orchestration/wave-common-rules.md  3. Docs/orchestration/2026-12-10-gre-common-rules.md  4. this packet, top to bottom (Docs/orchestration/2026-12-10-gre-a-g4-packet.md), then the red tests listed in section 10 and their fixtures. Show the tests failing for the stated reason, build only the files allowed in section 11 until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13, and nothing else. Build only the components named in section 3: GoldHoldingHeader, SgbDetail, PhysicalDetail, StalePriceSheet, GoldFundLinkCard, plus goldDetailCopy.ts. . Where the pledge control, the schedule length or the fund banner differ between the mockup and GoldHoldingDetail.test.tsx, the test wins. The mockup wins over every sentence in the packet, except where a red test and the mockup disagree: then the test wins and you report the difference; never edit a test. If a field, string or file is missing (every item marked MISSING), stop and report that item and finish the rest; do not invent it. Use only the strings of section 4, verbatim, through the new copy file and the existing keys; any other string goes under strings flagged NEW and stays out of the code. Components are presentational: props in, callbacks out, no fetch, no hooks that fetch (Claude wires them). Money is a decimal string end to end: never toFixed, Number or float arithmetic. No literal colours, sizes, radii or spacing: tokens only. Never write the word IBJA anywhere. Do not edit any file outside section 11. Never run a git command that changes anything. Do not touch backend/** or the shell.
```

## Appendix A. Reference markup (verbatim, light)

### G9 state 1

```html
<div id="mk-gold" class="mkroot"><div class="mockhead"><span class="id">G9</span><h3>Holding detail: SGB</h3></div><p class="mocknote">All twelve attributes from the brief, adapted to type, with the interest schedule and price history. Status chip shows the one thing worth noticing.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup G9</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span><span class="new">Live</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><div class="hint">Gold › SGB</div><h5>SGB 2020-21 Series I</h5><div class="sub">Mr X · Held in RBI Retail Direct / bank</div></div><div style="display:flex;gap:6px;align-items:center"><span class="badge w">Early exit open</span><span class="mb">Add purchase</span><span class="mb">Record sale</span><span class="mb">Edit</span></div></div>
  <div class="tabsm"><span class="on">Overview</span><span>Transactions</span><span>Interest</span><span>Price history</span></div>
  <div class="two"><div class="panel"><h6>The twelve attributes</h6><div class="fgrid" style="gap:0 24px"><div class="kv">Gold type<b>SGB</b></div><div class="kv">Current price<b>₹15,500 / g · Unifolio gold rate 999 · 30 Sep 2026</b></div><div class="kv">Investment name<b>SGB 2020-21 Series I</b></div><div class="kv">Current value<b>₹3,10,000</b></div><div class="kv">Owner<b>Mr X</b></div><div class="kv">Profit / loss<b class="pos">₹2,17,220</b></div><div class="kv">Investment date<b>28 Apr 2020</b></div><div class="kv">Return %<b class="pos">234.12%</b></div><div class="kv">Investment amount<b>₹92,780</b></div><div class="kv">With interest<b class="pos">249.12%</b></div><div class="kv">Quantity<b>20 g</b></div><div class="kv">XIRR<b>22.28% · 20.65% price only</b></div><div class="kv">Purchase price<b>₹4,639 / g</b></div><div class="kv">Maturity<b>28 Apr 2028</b></div></div></div>
  <div style="display:grid;gap:12px;align-content:start"><div class="panel"><h6>Interest</h6><div class="kv">Per payment<b>₹1,159.75</b></div><div class="kv">Payments so far<b>12 · ₹13,917</b></div><div class="kv">Next interest<b>28 Oct 2026</b></div><div class="hint">Estimated from the issue schedule. <u>Correct a payment</u></div></div><div class="panel"><h6>Price, last 12 months</h6><svg viewBox="0 0 220 44" width="100%" height="44" preserveAspectRatio="none" aria-hidden="true"><polyline points="0.0,40.0 20.0,37.3 40.0,34.6 60.0,28.3 80.0,25.6 100.0,22.0 120.0,17.5 140.0,15.7 160.0,12.1 180.0,8.5 200.0,6.7 220.0,4.0" fill="none" stroke="var(--accent)" stroke-width="2" stroke-linejoin="round"></polyline></svg><div class="hint">Unifolio gold rate 999 per 10 g, in thousands · illustrative</div></div></div></div>
  <table class="mt"><thead><tr><th>Interest dates</th><th style="text-align:right">Amount</th><th>Source</th></tr></thead><tbody><tr><td>28 Oct 2020</td><td style="text-align:right">₹1,159.75</td><td><span class="badge ok">schedule</span></td></tr><tr><td>28 Apr 2021</td><td style="text-align:right">₹1,159.75</td><td><span class="badge ok">schedule</span></td></tr><tr><td>28 Apr 2026</td><td style="text-align:right">₹1,159.75</td><td><span class="badge">you edited</span></td></tr><tr><td class="m" colspan="3">9 more payments · show all</td></tr></tbody></table><div class="mini-disc">Values use the price, source and date shown and may differ from what you receive on sale. Physical gold is valued on gold content only; jewellers may deduct further on resale. SGB interest is estimated from the issue schedule unless updated. Past gold returns do not indicate future returns.</div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>Card rows adapt to type: SGB shows interest and maturity; physical shows purity and fine grams; ETF and fund show units and price date.</span></div><div><i>2</i><span>The 12 attributes are a two-column definition list so the page reads like a sheet, not a form.</span></div><div><i>3</i><span>Interest rows are generated, then overridable one by one (<code>source = schedule</code> or <code>manual</code>).</span></div></div></div>
```

### G10 state 1

```html
<div id="mk-gold" class="mkroot"><div class="mockhead"><span class="id">G10</span><h3>Holding detail: physical gold, with the honest number and a pledge</h3></div><p class="mocknote">Jewellery bought last month shows a loss because making charges and GST are not gold. The page explains it in one line instead of hiding it.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup G10</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span><span class="new">Live</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><div class="hint">Gold › Physical</div><h5>22K necklace set</h5><div class="sub">Mrs X · Locker / home · 60 g · 22K</div></div><div style="display:flex;gap:6px;align-items:center"><span class="badge">Pledged</span><span class="mb">Edit</span></div></div>
  <div class="tiles"><div class="tile hero"><div class="l">Value today</div><div class="v ">₹8,51,880</div><div class="s">54.96 g × ₹15,500</div><div class="hsp"><svg viewBox="0 0 300 90" preserveAspectRatio="none" aria-hidden="true"><polygon points="0,90 0.0,80.0 27.3,75.7 54.5,76.8 81.8,67.2 109.1,60.8 136.4,61.9 163.6,52.3 190.9,45.9 218.2,48.0 245.5,36.3 272.7,28.8 300.0,16.0 300,90" fill="var(--hue)" fill-opacity=".13"></polygon><polyline points="0.0,80.0 27.3,75.7 54.5,76.8 81.8,67.2 109.1,60.8 136.4,61.9 163.6,52.3 190.9,45.9 218.2,48.0 245.5,36.3 272.7,28.8 300.0,16.0" fill="none" stroke="var(--hue)" stroke-width="2.2" stroke-linejoin="round" vector-effect="non-scaling-stroke"></polyline></svg></div></div><div class="tile "><div class="l">Invested</div><div class="v ">₹1,72,000</div><div class="s">bill incl. making and GST</div></div><div class="tile "><div class="l">Profit / loss</div><div class="v pos">₹6,79,880</div><div class="s">395.28%</div></div><div class="tile "><div class="l">XIRR</div><div class="v ">15.72%</div><div class="s">since 18 Oct 2015</div></div></div>
  <div class="two"><div class="panel"><h6>Why this number</h6><div class="insight" style="margin:0">Valued on gold content only: fine gold × Unifolio gold rate (999). Making charges and GST are not added back. A piece bought recently often shows roughly 10 to 20 percent below what you paid; that is expected.</div><div class="kv" style="margin-top:8px">Price source<b>Unifolio gold rate 999 · 30 Sep 2026</b></div><div class="kv">Resale deduction<b>None applied <u>Add a jeweller quote</u></b></div></div>
  <div class="panel"><h6>Pledged for a loan</h6><div class="chips" style="margin-bottom:8px"><span class="on">Yes</span><span>No</span></div><div class="fgrid"><div class="field"><label>Lender</label><div class="in   "><span>Local bank</span></div></div><div class="field"><label>Outstanding</label><div class="in   "><span>₹2,00,000</span></div></div></div><div class="hint" style="margin-top:6px">Reduces net gold value once. Not shown again under Liabilities.</div></div></div><div class="mini-disc">Values use the price, source and date shown and may differ from what you receive on sale. Physical gold is valued on gold content only; jewellers may deduct further on resale. SGB interest is estimated from the issue schedule unless updated. Past gold returns do not indicate future returns.</div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>Optional pledge toggle follows PDF section 10. Stored as one <code>asset_liabilities</code> row.</span></div><div><i>2</i><span>Only physical gold allows a manual price; the source then reads "Manual".</span></div></div></div>
```

### G11 state 1

```html
<div id="mk-gold" class="mkroot"><div class="mockhead"><span class="id">G11</span><h3>Stale price and manual price override</h3></div><p class="mocknote">If the newest rate is older than three business days, say so. For physical gold a jeweller's buy-back quote can replace the feed.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup G11</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span><span class="new">Live</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><h5>Gold</h5><div class="sub">Price as on 25 Sep · feed delayed</div></div><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><span class="mb g"><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add gold</span></div></div><div class="banner w"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l10 18H2z"></path><path d="M12 10v5M12 18h.01"></path></svg><span>Gold rate has not updated for 3 business days. Values use the last price (25 Sep). We are retrying.</span><span class="x">Details</span></div><div class="panel"><h6>Holdings</h6><table class="mt"><thead><tr><th>Holding</th><th>Owner</th><th class="r" style="text-align:right">Qty</th><th style="text-align:right">Invested</th><th style="text-align:right">Value</th><th style="text-align:right">Return</th><th style="text-align:right">XIRR</th><th></th></tr></thead><tbody><tr><td><b>SGB 2020-21 Series I</b><div class="hint">SGB</div></td><td class="m">Mr X</td><td style="text-align:right">20 g</td><td style="text-align:right">₹0.93 L</td><td style="text-align:right"><b>₹3.10 L</b></td><td style="text-align:right" class="pos">234.1%</td><td style="text-align:right">22.3%</td><td><span class="badge w">Price delayed</span></td></tr><tr><td><b>22K necklace set</b><div class="hint">Physical</div></td><td class="m">Mrs X</td><td style="text-align:right">60 g</td><td style="text-align:right">₹1.72 L</td><td style="text-align:right"><b>₹8.52 L</b></td><td style="text-align:right" class="pos">395.3%</td><td style="text-align:right">15.7%</td><td><span class="badge">22K · 54.96 g fine</span></td></tr></tbody></table></div><div class="scrim"><div class="sheet"><h5 style="margin:0 0 8px;font-family:var(--font-head);color:var(--text)">Override price · 22K necklace set</h5><div class="fgrid"><div class="field"><label>Price per gram of fine gold *</label><div class="in   "><span>₹15,200</span></div></div><div class="field"><label>As on *</label><div class="in   "><span>30 Sep 2026</span></div></div></div><div class="field" style="margin-top:8px"><label>Note</label><div class="in ph">For example, jeweller buy-back quote</div></div><div class="hint" style="margin-top:8px">The source will show “Manual”. Remove the override any time to go back to the feed.</div><div style="display:flex;justify-content:flex-end;gap:8px;margin-top:12px"><span class="mb">Cancel</span><span class="mb g">Save override</span></div></div></div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>A feed failure is also emailed to the team through the existing job-failure alert.</span></div><div><i>2</i><span>Override is stored as an <code>asset_valuations</code> row with source <code>manual_override</code>.</span></div></div></div>
```

### G12 state 1

```html
<div id="mk-gold" class="mkroot"><div class="mockhead"><span class="id">G12</span><h3>Gold Fund linked from the mutual fund statement</h3></div><p class="mocknote">No typing and no double entry. The row is read live from the MF tables and tagged.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup G12</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span><span class="new">Live</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="panel"><h6>Holdings</h6><table class="mt"><thead><tr><th>Holding</th><th>Owner</th><th class="r" style="text-align:right">Qty</th><th style="text-align:right">Invested</th><th style="text-align:right">Value</th><th style="text-align:right">Return</th><th style="text-align:right">XIRR</th><th></th></tr></thead><tbody><tr><td><b>SBI Gold Fund – Direct Growth</b><div class="hint">Fund</div></td><td class="m">Mrs X</td><td style="text-align:right">19,233 u</td><td style="text-align:right">₹2.71 L</td><td style="text-align:right"><b>₹9.35 L</b></td><td style="text-align:right" class="pos">244.7%</td><td style="text-align:right">23.5%</td><td><span class="badge o">From MF statement</span></td></tr></tbody></table><div class="banner i" style="margin-top:10px"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M12 11v5M12 8h.01"></path></svg><span><b>SBI Gold Fund</b> comes from your mutual fund statement, so it is counted here once and kept out of Mutual Funds in net worth. Update it by importing a newer statement.</span><span class="x">View in Mutual Funds</span></div></div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>Indicative grams: fund value ÷ 24K price per gram (PDF section 02). Marked as indicative in the fine-gold total.</span></div><div><i>2</i><span>The Mutual Funds screens still show this fund exactly as today (Q3).</span></div></div></div>
```
