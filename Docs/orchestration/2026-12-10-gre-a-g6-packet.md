# Antigravity packet A-G6: Price source sheet, gold benchmark card, same money in gold (V5, V6)

**DRAFT** (10 Dec 2026). **Status: READY once Claude confirms the points in section 6.** Gates (checked 10 Dec 2026 on `batch/gre`): (1) the red tests are merged (H-RT3: `frontend/src/features/gold/PriceSourceSheet.test.tsx`); (2) the fixtures are merged in `frontend/src/features/gold/fixtures/` (`gold_price_source.json`, `gold_benchmark.json`; both hand-made, shaped by the tests); (3) the foundation is merged (`formatRupees`, `formatPercent`, `formatDataDate`, `goldCopy.ts` with `rateTitle`, `rateExplanation`, `rateMethod`, `etfsUsed`, `spread`, `lastCheck`, `within`, `purity22k`, `PriceSourceLine`, `PriceSourceQuote`, `StatusChip`, `Modal`); (4) the manifest is built; (5) **wording**: V5 uses only the approved rate sentence already in `goldCopy.rateExplanation` and never names the source of the rate; V6's wording is owner-approved mockup wording except the excluded-holdings line (not drawn, placeholder, section 4). This card imports no component of another card. Before sending: Claude cuts `C:\Users\Dell\ag-gre-g6` from `batch/gre`, copies the git-ignored `.png` and `.tree.json` files named in section 2 into it, and answers the open points in section 6.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-gre-g6`. Branch: `ag/gre-g6`. New folder and project. Cut from `batch/gre`.

## 1. Status and parent
Plan card A-G6 (`Docs/superpowers/plans/2026-12-10-gold-real-estate-frontend-packets-plan.md`, "Card A-G6" and the packet standard "Task FM-3"). Standing rules: `Docs/orchestration/ui-common-rules-antigravity.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-10-gre-common-rules.md` (this packet adds to them; the program file wins where they differ). The red tests are the contract: they fix component names, files, props, test ids and strings. **What this card creates (three components and one copy file):** `PriceSourceSheet`, `GoldBenchmarkCard`, `SameMoneyInGoldCard`, `goldBenchmarkCopy.ts`. **Presentational only:** props in, callbacks out. **No merged route** returns the benchmark returns, the same-money figures, the this-month line or the price-source extras (`inputs_count`, `spread_pct`, `last_check`, `price_22k_per_g`): MISSING (Claude). Hooks, fetching, mounting the sheet from every price line and placing the two V6 panels on the dashboard are **not built here**. **Out of this card:** the shell, the dashboard (A-G1), `PriceSourceLine` itself (merged, forbidden), holding detail (A-G4), past holdings and reminders (A-G5), any backend file.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| V5 | 1 | `Docs/orchestration/gre-mockups/V5/01-every-price-line-opens-this-card-it-explains-the-in-house-rate-in-plain-words-an.html` | `Docs/orchestration/gre-mockups/V5/01-every-price-line-opens-this-card-it-explains-the-in-house-rate-in-plain-words-an.png` | `Docs/orchestration/gre-mockups/V5/01-every-price-line-opens-this-card-it-explains-the-in-house-rate-in-plain-words-an.tree.json` |
| V6 | 1 | `Docs/orchestration/gre-mockups/V6/01-the-benchmark-card-ships-in-g1-because-the-history-is-ours-the-second-line-answe.html` | `Docs/orchestration/gre-mockups/V6/01-the-benchmark-card-ships-in-g1-because-the-history-is-ours-the-second-line-answe.png` | `Docs/orchestration/gre-mockups/V6/01-the-benchmark-card-ships-in-g1-because-the-history-is-ours-the-second-line-answe.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: no route of its own. V5 draws the sheet opened from any gold price line (`PriceSourceLine` opens it today with its own inline copy; how the dashboard and holding pages open this one is not drawn: MISSING, Claude). V6 draws the gold dashboard with the benchmark panel on the left and the same-money stack on the right (`paths.gold()` from the code's `paths.ts`; the grid is the page's). Build the components as content that fills the width given.. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY the three components below. Everything else in the frames (shell, the gold page heading and `Add gold`, the page behind the V5 sheet, the mini disclaimer) is not built.

**(1) `PriceSourceSheet`, from V5:** the sheet `Unifolio gold rate · 999`: the price `₹15,500 / g`, the line `30 Sep 2026 · indicative`, the blue method box (`We work this out every morning from the public prices (NAVs) of 14 gold ETFs. ...`), the four rows `ETFs used today`, `Spread between them`, `Last RBI check (label)`, `22K (× 0.916)`, the approved rate sentence, and the button `Close`.

**(2) `GoldBenchmarkCard`, from V6 (left):** the panel `Gold itself` with the badge `benchmark`, four rows `1 year`, `3 years`, `5 years`, `10 years` with the percentage right-aligned and the muted `a year` beside the last three, and the muted note under the rows. The drawn line chart is **not drawn in V6** (the frame has no chart): build none.

**(3) `SameMoneyInGoldCard`, from V6 (right):** the panel `Your gold vs plain 24K gold` with two tiles (`Your family gold XIRR`, `Same rupees in 24K gold`), then the panel `This month` with the sentence about the gain and the rate change; the excluded-holdings line when some holdings are excluded (undrawn placeholder). The drawn insight sentence about SGB interest is **not built** (no field).

### V5 state 1

```text
Strings:
Unifolio gold rate · 999
₹15,500 / g
30 Sep 2026 · indicative
We work this out every morning from the public prices (NAVs) of
14 gold ETFs
. Each one holds physical gold and, since April 2026, values it at India's exchange spot price. Each month we check how much gold each ETF says it holds.
ETFs used today
14
Spread between them
0.21%
Last RBI check (SGB 2020-21 XII redemption, 9 Sep 2026)
within 0.3%
22K (× 0.916)
₹14,198 / g
Unifolio’s estimate of the 24K (999) gold price, before GST and making charges. Usually within 0.5% of the market benchmark. Jewellers’ buy and sell prices differ.
Close

Elements:
div.mock.narrow |
div.chrome |
span |
div.scrim |
div.sheet |
h5 | font:700 18px var(--font-head); color:var(--text); margin:0 0 6px
div | font:700 26px var(--font-head); color:var(--text)
div.hint |
div.insight |
b |
table.mt | margin-top:10px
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
div.hint | margin-top:10px
div | display:flex; justify-content:flex-end; margin-top:12px
span.mb |

Notes:
1. Figures illustrative. The spread and the RBI check come from metal_rates.spread_pct and the tracking-error log against metal_rate_anchors.
2. Product copy never names IBJA (spec 12.B.8). If a licence is ever signed, only the source line changes.
```

### V6 state 1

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
Gold itself
benchmark
1 year
34.20%
3 years
38.93%
a year
5 years
27.39%
a year
10 years
17.46%
a year
Unifolio gold rate history, derived from gold ETF NAVs since 2007 · illustrative
Your gold vs plain 24K gold
Your family gold XIRR
20.72%
all cash flows
Same rupees in 24K gold
19.9%
same dates, illustrative
Your SGB interest added more than your jewellery's making charges cost you.
This month
Your gold is up
₹62,400
this month. The gold rate rose 1.6%.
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
div.two.eq |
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
div.tiles |
div.tile |
div.l |
div.v |
div.s |
div.tile |
div.l |
div.v |
div.s |
div.insight |
div.panel |
h6 |
div.insight | margin:0
b |
div.mini-disc |

Notes:
1. "Same rupees in 24K gold": the family's own dated outflows re-priced in 999 grams, valued today, through the same xirr().
2. The 19.9% is illustrative, not computed from the X family.
```

## 4. Every string, verbatim

**Rule (the owner's, 10 Dec): only strings drawn in these two mockups, plus the strings the red tests pin, may be used, verbatim, through keys. A string you need that is not listed below is reported under "strings flagged NEW" and left out of the code.** Names, numbers and dates drawn in the mockups are illustrative: they come from props or the payload, never from copy. **The approved rate sentence is `goldCopy.rateExplanation`, used as is. Never write the word IBJA anywhere, in code, comments, copy or test ids** (the test asserts the whole dialog has no match for `/IBJA/i`; the V5 note says product copy never names the source).

**Already keyed and reused (exact text, read-only; import `goldCopy`):** `goldCopy.rateTitle` (`Unifolio gold rate · 999`, the sheet title and the dialog's accessible name), `goldCopy.perGram` (`/ g`), `goldCopy.rateExplanation` (the approved sentence), `goldCopy.rateMethod` (`... of {count} gold ETFs. ...`, replace `{count}` with `String(quote.inputs_count)`), `goldCopy.etfsUsed`, `goldCopy.spread`, `goldCopy.lastCheck` (`Last RBI check`), `goldCopy.within`, `goldCopy.purity22k` (`22K (× 0.916)`), `assetsSharedCopy.close` (`Close`), `goldDashboardCopy.tileSub.allCashFlows` (`all cash flows`, the first tile's sub line in V6).

**NEW copy keys, in ONE new file `frontend/src/features/gold/goldBenchmarkCopy.ts`, exporting `export const goldBenchmarkCopy = { ... } as const;`, exactly these keys and text (mockup in brackets; nothing else goes in the file):**
- `benchmark.title`: `Gold itself` [V6]; `benchmark.badge`: `benchmark` [V6]
- `benchmark.rows`: `{ "1Y": "1 year", "3Y": "3 years", "5Y": "5 years", "10Y": "10 years" }` [V6]; `benchmark.perYear`: `a year` [V6, shown beside the 3, 5 and 10 year values, not the 1 year value]
- `benchmark.note`: `Unifolio gold rate history, derived from gold ETF NAVs since 2007` [V6; the drawn ` · illustrative` is a placeholder marker and is **left out**, section 6]
- `sameMoney.title`: `Your gold vs plain 24K gold` [V6]; `sameMoney.familyXirr`: `Your family gold XIRR` [V6]; `sameMoney.sameRupees`: `Same rupees in 24K gold` [V6]; `sameMoney.sameDates`: `same dates` [V6; the drawn `, illustrative` is left out]
- `month.title`: `This month` [V6]; `month.up`: `Your gold is up` [V6]; `month.mid`: `this month. The gold rate rose` [V6]
- `excluded.note`: `{count} holdings excluded from this comparison` [**NOT drawn**: the red test needs an element `gd-benchmark-excluded` that contains the count and matches `/exclud/i`; the wording is a placeholder, keep it under a `// TODO(copy): owner approval` comment and report it as NEW]

**Drawn but NOT built (do not add keys):** the shell and page heading (`Gold`, `Prices as on 30 Sep 2026 · Unifolio gold rate (999)`, `Add gold`); V6's insight `Your SGB interest added more than your jewellery's making charges cost you.` (no payload field, no test: MISSING); the mini disclaimer (the page mounts `GoldDisclaimer` once); V5's page behind the sheet and its team notes; the mockup annotations (team notes, never UI).

## 5. DOM, test ids, buttons, roles

**Files, export names and props (fixed by the red tests and the Codex RT3 contract; invent no other prop):**

| File | Export | Props |
|---|---|---|
| `features/gold/PriceSourceSheet.tsx` | `PriceSourceSheet` | `quote: PriceSourceQuote` (import the type from `../assets-shared/PriceSourceLine.props`), `open: boolean`, `onClose()` |
| `features/gold/GoldBenchmarkCard.tsx` | `GoldBenchmarkCard` | `returns: Partial<Record<"1Y" or "3Y" or "5Y" or "10Y", string>>` |
| `features/gold/SameMoneyInGoldCard.tsx` | `SameMoneyInGoldCard` | `data: { invested: string; fine_grams: string; value: string; xirr: string; excluded_count: number } or null`, `familyXirr: string or null`, `thisMonth: { gain: string; rate_change_pct: string } or null` |
| `features/gold/goldBenchmarkCopy.ts` | `goldBenchmarkCopy` | none |

Decimals are strings: never `Number`, `parseFloat`, `toFixed`. Test ids (the only ones allowed): `gd-source-inputs`, `gd-source-spread`, `gd-source-last-check`, `gd-source-22k`, `gd-benchmark-1Y`, `gd-benchmark-3Y`, `gd-benchmark-5Y`, `gd-benchmark-10Y` (the pattern is `gd-benchmark-` plus the key, on each row), `gd-benchmark-family-xirr`, `gd-benchmark-same-money-xirr`, `gd-benchmark-this-month`, `gd-benchmark-excluded`. The status chip's own test id `gx-status-chip` comes from `StatusChip`.

**Gotchas the tests force (read each against `PriceSourceSheet.test.tsx`):**
1. **`PriceSourceSheet`**: a `Modal` (`variant="sheet"`, `isOpen={open}`, `onClose={onClose}`, `title={goldCopy.rateTitle}`; the dialog's accessible name is that title; nothing renders when `open` is false). It is the sheet half of the merged `PriceSourceLine` (`features/assets-shared/PriceSourceLine.tsx`): **read that file and match its figures**, adding the test ids and the V5 row order. Top to bottom: the price `formatRupees(price_per_g) + " " + goldCopy.perGram` (`₹15,500 / g`, one text node so the dialog text contains `₹15,500 / g`); the hint line `formatDataDate("goldRate", as_of)`, a middle dot, then `<StatusChip kind="indicative" />` (the test finds `gx-status-chip` inside the dialog and reads `indicative`; always `indicative`, whatever `low_confidence` says: section 6); the blue insight box with `goldCopy.rateMethod` (count replaced; one string, no bold split); then the table: `goldCopy.etfsUsed` / `gd-source-inputs` (the count, `14`); `goldCopy.spread` / `gd-source-spread` (`formatPercent(spread_pct, { digits: 2 })`, `0.21%`); `goldCopy.lastCheck (label)` / `gd-source-last-check` (`goldCopy.within` then `formatPercent(within_pct)`: the cell text must contain `within 0.3%`; the label text `last_check.label` sits in the left cell, inside the parentheses, and must be in the dialog text); `goldCopy.purity22k` / `gd-source-22k` (`formatRupees(price_22k_per_g) + " / g"`); then the hint with `goldCopy.rateExplanation`; then the footer button `Close`.
2. Rows whose quote field is undefined are **left out** (`inputs_count`, `spread_pct`, `last_check`, `price_22k_per_g` are optional in the type), as `PriceSourceLine` does.
3. **`Close`**: a native button whose accessible name is exactly `Close` (the `Modal`'s own corner button is named `Close modal`, so `exact: true` does not clash); it calls `onClose()` once.
4. **`getByText(copy.etfsUsed)`, `getByText(copy.spread)`, `getByText(copy.purity22k)`** each must match exactly one element: put each label alone in its own cell (`Last RBI check` is combined with the label in one cell as drawn, so the test checks that text through the dialog's `textContent`, not `getByText`).
5. **`GoldBenchmarkCard`**: renders **nothing** when `returns` is `{}` (no `Gold itself`). Otherwise the title `Gold itself` with the badge `benchmark`, then one row per **present** key in the order `1Y, 3Y, 5Y, 10Y`, each `data-testid={"gd-benchmark-" + key}` and containing, as separate elements, the label (`1 year`, `3 years`, `5 years`, `10 years`) and the value `formatPercent(returns[key], { digits: 2 })` (`34.20%`; its own element, nothing else in it), and for 3Y, 5Y and 10Y the small muted `a year` in a third element. Under the rows the muted note.
6. **`SameMoneyInGoldCard`** renders **nothing** when `data`, `familyXirr` and `thisMonth` are all null (the test passes all three null and expects neither `Your gold vs plain 24K gold` nor `This month`). It is two stacked panels: (a) titled `Your gold vs plain 24K gold` (shown when `data` is not null), two tiles: `Your family gold XIRR` with `gd-benchmark-family-xirr` = `formatPercent(familyXirr, { digits: 2 })` (`20.72%`) and the sub `all cash flows`; `Same rupees in 24K gold` with `gd-benchmark-same-money-xirr` = `formatPercent(data.xirr)` (the default one digit: `19.9%`) and the sub `same dates`. The family tile is omitted when `familyXirr` is null (not drawn: MISSING). (b) titled `This month` (shown when `thisMonth` is not null): the sentence `gd-benchmark-this-month` = `Your gold is up` + bold `formatRupees(gain)` + `this month. The gold rate rose` + `formatPercent(rate_change_pct)` + `.` (the element's text contains both figures; `1.6%`). The title `This month` must be an element of its own whose text is exactly `This month` (the sentence's lowercase `this month.` is a different string).
7. **Excluded note**: when `data.excluded_count > 0` a muted line `gd-benchmark-excluded` shows (the test passes `2` and expects text containing `2` and matching `/exclud/i`); when `0` it is absent. Its wording is a placeholder (section 6).
8. Values are strings end to end. The green tone of positive gain and the tile styling follow the plan's `.tile` and `.insight` classes through tokens.

## 6. States table

| State | Trigger | What shows | Reference |
|---|---|---|---|
| price source sheet, full quote | `gold_price_source.json` | price, indicative chip, method, four rows, explanation, `Close` | V5 |
| price source sheet, optional fields missing | `inputs_count`, `spread_pct`, `last_check` or `price_22k_per_g` undefined | the matching row (and the method box) is left out | none (follows `PriceSourceLine`) |
| price source sheet, closed | `open` false | nothing | V5 |
| benchmark, four returns | `gold_benchmark.json` `returns` | title, badge, four rows, note | V6 |
| benchmark, partial returns | some keys absent | only the present rows (undrawn: MISSING) | none |
| benchmark, empty | `returns` `{}` | nothing | V6 (test) |
| same money, full | `same_money`, `family_xirr`, `this_month` set, `excluded_count` 0 | two tiles, then `This month` panel, no excluded line | V6 |
| same money, some holdings excluded | `excluded_count` above 0 | the excluded line (placeholder wording) | none |
| same money, `data` null | `data` null, `thisMonth` set | the `This month` panel only (undrawn: MISSING) | none |
| same money, a negative month | `thisMonth.gain` negative | **MISSING: not drawn** (`Your gold is up` would be wrong): report, do not invent | none |
| all three null | as the test | nothing | V6 (test) |

**Open points for Claude (conflicts and MISSING). Antigravity reports, never decides:**
1. **Overlap with `PriceSourceLine`.** The merged `PriceSourceLine` already contains an inline sheet with the same content. This card builds the controlled `PriceSourceSheet` beside it and does not touch it (forbidden file). Claude decides whether `PriceSourceLine` later renders `PriceSourceSheet`.
2. **Status chip.** The quote carries `low_confidence: true` in the fixture, yet V5 and the test show `indicative`. The chip is always `indicative`; the `lower_confidence` chip kind is not used (MISSING rule).
3. **Placeholder marker `illustrative`.** V6 draws `... since 2007 · illustrative` and `same dates, illustrative`; V5's and V6's notes say the figures are illustrative. The marker is not product copy, so it is left out of the two strings. Claude confirms.
4. **Excluded note wording** is not drawn (the plan names "excluded holdings note"); the test needs an element matching `/exclud/i`. A placeholder is built under `TODO(copy)` and reported as NEW.
5. **V6 insight sentence** (`Your SGB interest added more than your jewellery's making charges cost you.`): no payload field and no test: MISSING, not built. A negative month, a missing family XIRR with `data` present, and partial benchmark rows: not drawn (MISSING).
6. **`Last RBI check` wording**: V5 draws `Last RBI check (label)` as one cell; `goldCopy.lastCheck` plus the label reproduces it. The `RBI` in this line is the drawn, approved text; the source of the rate itself is never named.
7. **Layout of V6**: the two panels sit in an equal two-column grid (`div.two.eq`) on the page, with `This month` below the right-hand panel; the grid is the page's (Claude). `SameMoneyInGoldCard` renders the right-hand stack (two panels).
8. **Wiring**: no route returns the benchmark, same-money or this-month figures (MISSING), and the price-source extras (`inputs_count`, `spread_pct`, `last_check`, `price_22k_per_g`) have no merged route either; hooks, mapper and mounting are Claude's.

## 7. Tokens

Map every value through `Docs/orchestration/gre-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (the tables below the generated sections). V5 is a narrow frame (`div.mock.narrow`): a sheet over a scrim, sheet heading `font: 700 18px var(--font-head)` with `margin: 0 0 6px`, the price `font: 700 26px var(--font-head)`, the hint line, the blue insight box (`div.insight`), a table with `margin-top: 10px` (label left, bold value right), the explanation hint with `margin-top: 10px`, the footer right-aligned with `margin-top: 12px`. V6 is a full frame: `div.two.eq` (two equal columns). Left panel: the title row with the info badge `benchmark` on the right (`h6` with `justify-content: space-between`), `table.mt` of four rows (label left, bold value right, the muted `a year` beside the value), a hint under the table. Right: the panel `Your gold vs plain 24K gold` with a two-tile row (`div.tiles`: label `l`, value `v`, sub `s`) and a blue insight line; then the panel `This month` with an insight box (margin 0) holding the sentence with the bold amount. The V5 sheet reuses the `Modal` sheet variant: take its own width and padding. Radii 18 px and 14 px have no token (tokens are 8, 12 and 20 px): named fidelity differences, do not add a token. Paddings of 5, 9, 11 and 22 px are named differences; use `--space-*` where equal (4, 8, 12, 16, 24). Plan colours map as in `token-map.md` (`--accent` is `--pos`, `--accent-ink` is `--pos-text`, `--info` has no exact live tint: use `--info-bg` and report).

### V5 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 812 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| scrim | -9 | 213 | 1458 | 612 | 13.5px 400 | rgb(75, 75, 75) | rgba(8, 16, 12, 0.34) | 0px |
| mock narrow | 16 | 171 | 1408 | 627 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| sheet | 490 | 243 | 460 | 552 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 22px |
| mock-annot | 16 | 813 | 1408 | 71 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mt | 513 | 465 | 414 | 200 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| insight | 513 | 360 | 414 | 95 | 12.5px 400 | rgb(75, 75, 75) | rgb(245, 245, 245) | 12px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 513 | 675 | 414 | 52 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 513 | 331 | 414 | 17 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mb | 861 | 739 | 66 | 32 | 12.5px 700 | rgb(17, 17, 17) | rgb(255, 255, 255) | 11px |
| id | 16 | 74 | 40 | 24 | 12px 500 | rgb(217, 119, 6) | rgb(254, 243, 226) | 99px |

### V6 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 880 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 171 | 1408 | 696 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 213 | 1002 | 653 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 213 | 1002 | 653 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 213 | 802 | 653 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| two eq | 242 | 365 | 752 | 296 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| side | 17 | 213 | 200 | 653 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 365 | 369 | 296 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| panel | 626 | 365 | 369 | 296 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mock-annot | 16 | 882 | 1408 | 70 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 676 | 752 | 100 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mt | 262 | 411 | 329 | 170 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| tiles | 646 | 411 | 329 | 159 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 230 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| bar | 242 | 298 | 752 | 48 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mini-disc | 242 | 795 | 752 | 43 | 11px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| insight | 262 | 722 | 713 | 37 | 12.5px 400 | rgb(75, 75, 75) | rgb(245, 245, 245) | 12px |
| insight | 646 | 589 | 329 | 54 | 12.5px 400 | rgb(75, 75, 75) | rgb(245, 245, 245) | 12px |
| tile  | 646 | 411 | 72 | 159 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile  | 731 | 411 | 72 | 159 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| hint | 262 | 582 | 329 | 33 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| ask | 252 | 238 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |
| logo | 30 | 231 | 173 | 38 | 17px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| nv back | 30 | 272 | 173 | 35 | 13px 500 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv | 30 | 316 | 173 | 35 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |

## 9. Accessibility and keyboard

`PriceSourceSheet`: the `Modal` gives `role="dialog"` named by its title, focus trapping and Escape; the figures are a real table or a `dl` (one only) with a visible label for each value; the `Close` button is a native button with a visible focus ring (`--ui-focus`). `GoldBenchmarkCard`: the rows are a real table (`th scope="row"` is not allowed here: the test finds the label with `getByText`, so use plain `td`s) with an accessible caption through the visible title; the percentages are right-aligned. `SameMoneyInGoldCard`: each panel is a labelled region (its title); the sentence of `This month` is plain text (the bold amount is `strong`); the positive tone is not the only signal (the word `up` carries it). No motion is drawn; respect `prefers-reduced-motion` for any you add.

## 10. Red tests and fixtures

**Red tests: handoff H-RT3** (`Docs/orchestration/2026-12-10-gre-h-rt3-handoff.md`; merged on `batch/gre`; read the file before you build, it is the contract).

| Test file | Test name (exact) | Component under test | Status when you start |
|---|---|---|---|
| `frontend/src/features/gold/PriceSourceSheet.test.tsx` | `price source sheet shows approved rate sentence and never the word IBJA (V5)` | `PriceSourceSheet` | red: module missing |
| `frontend/src/features/gold/PriceSourceSheet.test.tsx` | `benchmark card shows 1, 3, 5, 10 year and "your gold vs plain 24K gold" (V6)` | `GoldBenchmarkCard`, `SameMoneyInGoldCard` | red: module missing |

The file imports all three components, so it fails to load until all three exist: show the failing run first (the failure reason is the missing module).

**Fixtures (merged, beside the tests, read-only):** `frontend/src/features/gold/fixtures/gold_price_source.json` (**hand-made**: `price_per_g` `"15500"`, `as_of` `2026-09-30`, `inputs_count` 14, `spread_pct` `"0.21"`, `low_confidence` true, `price_22k_per_g` `"14198"`, `last_check` `{ label, within_pct "0.3" }`), `gold_benchmark.json` (**hand-made**: `returns` keyed `1Y`, `3Y`, `5Y`, `10Y`, `same_money`, `family_xirr` `"20.72"`, `this_month` `{ gain "62400", rate_change_pct "1.6" }`). Both shapes are guesses of future API shapes (no route returns them: MISSING for Claude; a mapper may be needed).

**Test-versus-mockup differences you keep (the test wins):** the status chip is always `indicative`; the excluded line (not drawn) exists with a placeholder wording; the family XIRR shows two digits and the same-money XIRR one (the test's formatter options); `Last RBI check` text is checked through the whole dialog.

If a test and the mockup disagree, build to the test and list the difference in your report; do not edit a test.

## 11. Allowed and forbidden files

**Allowed to create (only these), all under `frontend/src/features/gold/`:** `PriceSourceSheet.tsx`, `GoldBenchmarkCard.tsx`, `SameMoneyInGoldCard.tsx`, `goldBenchmarkCopy.ts` (exactly the NEW keys of section 4). A `<Component>.props.ts` beside a component only if you need a shared type file (list it in the report). Styling uses the repo's Tailwind class pattern with token variables, as `StatusChip.tsx` and `SourceBadge.tsx` do; **no new stylesheet and no CSS module.** **Allowed to edit: none.**

**Imported, never created or edited:** `goldCopy.ts`, `goldDashboardCopy.ts`, `assets-shared/PriceSourceLine.props.ts` (the `PriceSourceQuote` type), `assets-shared/PriceSourceLine.tsx` (read to match its figures; not imported), `assets-shared/StatusChip.tsx`, `assets-shared/assetsSharedCopy.ts`, `components/Modal.tsx`, `lib/dataDates.ts` (`formatDataDate`).

**Forbidden (read and import only):** `backend/**`; `frontend/src/shell/**`; `frontend/src/lib/**` (`format.ts`, `dataDates.ts`, `featureFlags.ts`); `frontend/src/components/**` (`Modal`, `Button`); `frontend/src/features/assets-shared/**` (`SourceBadge`, `StatusChip`, `PriceSourceLine`, the copy files); `goldCopy.ts`, `goldDashboardCopy.ts`, `goldPhysicalCopy.ts` (imported, never edited); every red-test file and fixture; `package.json` and lockfiles (no new dependency); every existing screen. A file you need outside the list is reported, not edited. Also forbidden: every gold component of the other cards (`frontend/src/features/gold/{AddGoldFlow,GoldTypeStep,SgbStep,EtfStep,GoldPurchaseStep,GoldReviewStep,RoughEntryPrompt,PhysicalGoldStep,LockerList,QuickCapture,UnitSplitRow,GoldDashboardPage,GoldHoldingsTable,GoldTiles,GoldFilters,GoldAllocationDonut,GoldEmptyState,GoldDisclaimer}.*` and the files of the two other cards below). Files of cards A-G4 and A-G5: `GoldHoldingHeader.*`, `SgbDetail.*`, `PhysicalDetail.*`, `StalePriceSheet.*`, `GoldFundLinkCard.*`, `goldDetailCopy.ts`, `PastHoldingsTab.*`, `GoldRemindersPanel.*`, `goldPastCopy.ts`.

## 12. Commands

Only `bash Docs/orchestration/wave-fe-check.sh ag-gre-g6 test src/features/gold/PriceSourceSheet.test.tsx src/features/gold/goldCopy.test.ts`, then `... ag-gre-g6 types`, `... ag-gre-g6 lint src/features/gold`, and `... ag-gre-g6 build` at the end. Do not pass the directory `src/features/gold` to the test command (it would run other cards' tests). No other command. They run in WSL on a mirror of your folder. You never run a git command that changes anything; read-only `git status`, `git diff`, `git log` are fine.

## 13. Report block

```
ANTIGRAVITY REPORT: A-G6
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Gold and Real Estate (Antigravity), card A-G6. Folder to open: C:\Users\Dell\ag-gre-g6. Branch: ag/gre-g6. This is a NEW folder and project, cut from batch/gre. Read, in order: 1. Docs/orchestration/ui-common-rules-antigravity.md  2. Docs/orchestration/wave-common-rules.md  3. Docs/orchestration/2026-12-10-gre-common-rules.md  4. this packet, top to bottom (Docs/orchestration/2026-12-10-gre-a-g6-packet.md), then the red tests listed in section 10 and their fixtures. Show the tests failing for the stated reason, build only the files allowed in section 11 until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13, and nothing else. Build only the components named in section 3: PriceSourceSheet, GoldBenchmarkCard, SameMoneyInGoldCard, plus goldBenchmarkCopy.ts. . Use the approved rate sentence goldCopy.rateExplanation only and never write the word IBJA anywhere. The mockup wins over every sentence in the packet, except where a red test and the mockup disagree: then the test wins and you report the difference; never edit a test. If a field, string or file is missing (every item marked MISSING), stop and report that item and finish the rest; do not invent it. Use only the strings of section 4, verbatim, through the new copy file and the existing keys; any other string goes under strings flagged NEW and stays out of the code. Components are presentational: props in, callbacks out, no fetch, no hooks that fetch (Claude wires them). Money is a decimal string end to end: never toFixed, Number or float arithmetic. No literal colours, sizes, radii or spacing: tokens only. Never write the word IBJA anywhere. Do not edit any file outside section 11. Never run a git command that changes anything. Do not touch backend/** or the shell.
```

## Appendix A. Reference markup (verbatim, light)

### V5 state 1

```html
<div id="v2mocks" class="mkroot"><div class="mockhead"><span class="id">V5</span><h3>Where the gold price comes from (tap the price line)</h3></div><p class="mocknote">Every price line opens this card. It explains the in-house rate in plain words and shows how close it is to RBI's own prices.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup V5</span></div><div class="scrim"><div class="sheet"><h5 style="font:700 18px var(--font-head);color:var(--text);margin:0 0 6px">Unifolio gold rate · 999</h5><div style="font:700 26px var(--font-head);color:var(--text)">₹15,500 / g</div><div class="hint">30 Sep 2026 · indicative</div>
  <div class="insight">We work this out every morning from the public prices (NAVs) of <b>14 gold ETFs</b>. Each one holds physical gold and, since April 2026, values it at India's exchange spot price. Each month we check how much gold each ETF says it holds.</div>
  <table class="mt" style="margin-top:10px"><tbody><tr><td>ETFs used today</td><td style="text-align:right"><b>14</b></td></tr><tr><td>Spread between them</td><td style="text-align:right"><b>0.21%</b></td></tr><tr><td>Last RBI check (SGB 2020-21 XII redemption, 9 Sep 2026)</td><td style="text-align:right"><b>within 0.3%</b></td></tr><tr><td>22K (× 0.916)</td><td style="text-align:right">₹14,198 / g</td></tr></tbody></table>
  <div class="hint" style="margin-top:10px">Unifolio’s estimate of the 24K (999) gold price, before GST and making charges. Usually within 0.5% of the market benchmark. Jewellers’ buy and sell prices differ.</div><div style="display:flex;justify-content:flex-end;margin-top:12px"><span class="mb">Close</span></div></div></div></div><div class="mock-annot"><div><i>1</i><span>Figures illustrative. The spread and the RBI check come from <code>metal_rates.spread_pct</code> and the tracking-error log against <code>metal_rate_anchors</code>.</span></div><div><i>2</i><span>Product copy never names IBJA (spec 12.B.8). If a licence is ever signed, only the source line changes.</span></div></div></div>
```

### V6 state 1

```html
<div id="v2mocks" class="mkroot"><div class="mockhead"><span class="id">V6</span><h3>Gold itself, and the same money in gold</h3></div><p class="mocknote">The benchmark card ships in G1 because the history is ours. The second line answers "did my gold choices beat plain 24K gold?"</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup V6</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span><span class="new">Live</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><h5>Gold</h5><div class="sub">Prices as on 30 Sep 2026 · Unifolio gold rate (999)</div></div><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><span class="mb g"><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add gold</span></div></div><div class="two eq"><div class="panel"><h6>Gold itself <span class="badge i">benchmark</span></h6><table class="mt"><tbody><tr><td>1 year</td><td style="text-align:right"><b>34.20%</b></td></tr><tr><td>3 years</td><td style="text-align:right"><b>38.93%</b> a year</td></tr><tr><td>5 years</td><td style="text-align:right"><b>27.39%</b> a year</td></tr><tr><td>10 years</td><td style="text-align:right"><b>17.46%</b> a year</td></tr></tbody></table><div class="hint">Unifolio gold rate history, derived from gold ETF NAVs since 2007 · illustrative</div></div>
  <div class="panel"><h6>Your gold vs plain 24K gold</h6><div class="tiles"><div class="tile "><div class="l">Your family gold XIRR</div><div class="v ">20.72%</div><div class="s">all cash flows</div></div><div class="tile "><div class="l">Same rupees in 24K gold</div><div class="v ">19.9%</div><div class="s">same dates, illustrative</div></div></div><div class="insight">Your SGB interest added more than your jewellery's making charges cost you.</div></div></div><div class="panel"><h6>This month</h6><div class="insight" style="margin:0">Your gold is up <b>₹62,400</b> this month. The gold rate rose 1.6%.</div></div><div class="mini-disc">Values use the price, source and date shown and may differ from what you receive on sale. Physical gold is valued on gold content only; jewellers may deduct further on resale. SGB interest is estimated from the issue schedule unless updated. Past gold returns do not indicate future returns.</div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>"Same rupees in 24K gold": the family's own dated outflows re-priced in 999 grams, valued today, through the same <code>xirr()</code>.</span></div><div><i>2</i><span>The 19.9% is illustrative, not computed from the X family.</span></div></div></div>
```
