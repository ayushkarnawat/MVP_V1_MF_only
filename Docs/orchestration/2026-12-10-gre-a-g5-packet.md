# Antigravity packet A-G5: Past holdings tab and reminders panel (G13, G14)

**DRAFT** (10 Dec 2026). **Status: READY once Claude confirms the points in section 6.** Gates (checked 10 Dec 2026 on `batch/gre`): (1) the red tests are merged (H-RT3: `frontend/src/features/gold/PastHoldingsTab.test.tsx`); (2) the fixtures are merged in `frontend/src/features/gold/fixtures/` (`gold_past.json`, `gold_reminders.json` backend goldens; `gold_reminders_three.json` hand-made); (3) the foundation is merged (`formatRupees`, `formatPercent`, `formatDate`, `goldCopy.ts`, `StatusChip`, `Badge`); (4) the manifest is built; (5) **wording**: G13 and G14 wording is owner-approved mockup wording; the plan notes neutral wording for the early-redemption reminder (`Early redemption window opens <date>`), which arrives in the payload's `message`. This card imports no component of any other card. Before sending: Claude cuts `C:\Users\Dell\ag-gre-g5` from `batch/gre`, copies the git-ignored `.png` and `.tree.json` files named in section 2 into it, and answers the open points in section 6.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-gre-g5`. Branch: `ag/gre-g5`. New folder and project. Cut from `batch/gre`.

## 1. Status and parent
Plan card A-G5 (`Docs/superpowers/plans/2026-12-10-gold-real-estate-frontend-packets-plan.md`, "Card A-G5" and the packet standard "Task FM-3"). Standing rules: `Docs/orchestration/ui-common-rules-antigravity.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-10-gre-common-rules.md` (this packet adds to them; the program file wins where they differ). The red tests are the contract: they fix component names, files, props, test ids and strings. **What this card creates (two components and one copy file):** `PastHoldingsTab`, `GoldRemindersPanel`, `goldPastCopy.ts`. **Presentational only:** props in, callbacks out. Merged routes: `GET /gold/past` and `GET /gold/holdings/{id}/reminders`; the early-exit opt-in has **no merged route: MISSING**. Hooks, fetching, the dashboard's `Current | Past holdings` tabs and where the reminders panel mounts are **not built here** (wiring is Claude's: MISSING). **Out of this card:** the shell, the dashboard (A-G1), holding detail (A-G4), price source and benchmark (A-G6), any backend file.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| G13 | 1 | `Docs/orchestration/gre-mockups/G13/01-a-fully-sold-holding-moves-here-with-realised-profit-so-history-is-kept.html` | `Docs/orchestration/gre-mockups/G13/01-a-fully-sold-holding-moves-here-with-realised-profit-so-history-is-kept.png` | `Docs/orchestration/gre-mockups/G13/01-a-fully-sold-holding-moves-here-with-realised-profit-so-history-is-kept.tree.json` |
| G14 | 1 | `Docs/orchestration/gre-mockups/G14/01-60-days-before-maturity-and-before-each-early-redemption-window-so-the-family-ca.html` | `Docs/orchestration/gre-mockups/G14/01-60-days-before-maturity-and-before-each-early-redemption-window-so-the-family-ca.png` | `Docs/orchestration/gre-mockups/G14/01-60-days-before-maturity-and-before-each-early-redemption-window-so-the-family-ca.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: no route of its own. G13 draws the Past holdings tab of the gold dashboard (`paths.gold()` from the code's `paths.ts`; the tab strip is the dashboard's). G14 draws the reminders panel on its own (where it mounts, the dashboard or a holding page, is not drawn: MISSING, Claude). Build the two components as content that fills the width given.. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY the two components below. Everything else in the frames (shell, page heading and sub line, the `Current | Past holdings` tab strip) is not built.

**(1) `PastHoldingsTab`, from G13:** one panel holding the table `Holding | Owner | Sold on | Invested | Sale proceeds | Realised | XIRR`. Per `data.holdings` entry: the name in bold, the first owner's name, a dash in `Sold on`, `formatRupees(invested)`, a dash in `Sale proceeds`, `formatRupees(gain)` (positive tone), `formatPercent(xirr)`. The drawn sale date, proceeds and the hint line are **not built** (section 6).

**(2) `GoldRemindersPanel`, from G14:** one panel titled `Coming up` with the hint `next 12 months` on the right of the title row, then one row per reminder: a date badge (`formatDate(date)`, tone by kind), the reminder's `message` as the bold title, and, only for `opt_in_required`, the pill button `Remind me` at the right of the row. The drawn second lines are **not built** (no field).

### G13 state 1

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
Past holdings
Current
Past holdings
Holding
Owner
Sold on
Invested
Sale proceeds
Realised
XIRR
Gold ETF (Mr X)
Mr X
14 Aug 2026
₹2,00,000
₹3,10,000
₹1,10,000
18.2%
Example row, not from the PDFs.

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
div.tabsm |
span |
span.on |
div.panel |
table.mt |
thead |
tr |
th |
th |
th |
th | text-align:right
th | text-align:right
th | text-align:right
th | text-align:right
tbody |
tr |
td |
b |
td.m |
td |
td | text-align:right
td | text-align:right
td.pos | text-align:right
td | text-align:right
div.hint | margin-top:8px

Notes:
1. Phase G2. A sale is a transaction; realised gain stays in history.
```

### G14 state 1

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
Coming up
next 12 months
28 Oct 2026
Early redemption window opens
SGB 2020-21 Series I · Mr X · 20 g · value ₹3,10,000
Remind me
Interest 28 Oct
Half-yearly interest
Both SGBs · estimated ₹3,484 total
28 Apr 2028
Matures
SGB 2020-21 Series I · reminder 60 days before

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
span.hint |
table.mt |
tbody |
tr |
td |
span.badge.w |
td |
b |
div.hint |
td | text-align:right
span.mb.sm |
tr |
td |
span.badge |
td |
b |
div.hint |
tr |
td |
span.badge.i |
td |
b |
div.hint |

Notes:
1. Reminder timing is configurable (app_settings). Email delivery reuses the existing email provider; in-app list first.
```

## 4. Every string, verbatim

**Rule (the owner's, 10 Dec): only strings drawn in these two mockups, plus the strings the red tests pin, may be used, verbatim, through keys. A string you need that is not listed below is reported under "strings flagged NEW" and left out of the code.** Names, numbers and dates drawn in the mockups are illustrative: they come from props or the payload, never from copy. The reminder text (`Early redemption window opens 28 Oct`, `Next interest on 28 Oct`, `SGB maturity on 28 Apr 2028`) is the payload's `message`: it is **never** a copy key.

**Already keyed and reused (exact text, read-only):** `goldCopy.pastHoldings` (`Past holdings`, the table's accessible name), `goldCopy.columns` is **not** reused (it is the dashboard's), `goldDashboardCopy.dash` is an en dash and is **not** reused for the empty cells (the test requires an em dash).

**NEW copy keys, in ONE new file `frontend/src/features/gold/goldPastCopy.ts`, exporting `export const goldPastCopy = { ... } as const;`, exactly these keys and text (mockup in brackets; nothing else goes in the file):**
- `past.columns`: `["Holding", "Owner", "Sold on", "Invested", "Sale proceeds", "Realised", "XIRR"]` [G13]
- `past.noValue`: one em dash, U+2014 [the test pins `/^—$/` for the `Sold on` and `Sale proceeds` cells; G13 draws dates and rupee amounts there, section 6]
- `reminders.title`: `Coming up` [G14]; `reminders.hint`: `next 12 months` [G14]
- `reminders.remindMe`: `Remind me` [G14]

**Drawn but NOT built (do not add keys):** the shell; the page heading and sub line; the tab strip `Current | Past holdings` (the dashboard owns it; `goldCopy.current` and `goldCopy.pastHoldings` exist for it); G13's sale date `14 Aug 2026` and proceeds `₹3,10,000` (the payload has neither: the test requires dashes); the hint `Example row, not from the PDFs.` (a team note); G14's second lines (`SGB 2020-21 Series I · Mr X · 20 g · value ₹3,10,000`, `Both SGBs · estimated ₹3,484 total`, `SGB 2020-21 Series I · reminder 60 days before`), the words `Interest` and `Matures` and `Half-yearly interest` as separate titles (the payload's `message` replaces them); the mockup annotations (team notes, never UI).

## 5. DOM, test ids, buttons, roles

**Files, export names and props (fixed by the red tests and the Codex RT3 contract; invent no other prop):**

| File | Export | Props |
|---|---|---|
| `features/gold/PastHoldingsTab.tsx` | `PastHoldingsTab` | `data: GoldPastResponse` (from `./types`: `holdings: GoldHoldingView[]`) |
| `features/gold/GoldRemindersPanel.tsx` | `GoldRemindersPanel` | `data: GoldRemindersResponse` (`holding_id`, `reminders: GoldReminder[]`), `onRemindMe({ holding_id: string; kind: string; date: string })` |
| `features/gold/goldPastCopy.ts` | `goldPastCopy` | none |

Decimals are strings: never `Number`, `parseFloat`, `toFixed`. Test ids (the only ones allowed): `gd-reminders-sgb_early_exit`, `gd-reminders-sgb_interest`, `gd-reminders-sgb_maturity` (the pattern is `gd-reminders-` plus the reminder's `kind`, on each row).

**Gotchas the tests force (read each against `PastHoldingsTab.test.tsx`):**
1. **`PastHoldingsTab`**: role `table` with the accessible name `Past holdings` (`aria-label` from `goldCopy.pastHoldings`); the seven `columnheader` texts are exactly `past.columns` and nothing else (no sort icon text, no sr-only text inside the `th`). One body row per `data.holdings` entry, in order, each with seven `cell`s (so every cell is a `td`; the holding name is a `td`, not a `th scope="row"`, or `getAllByRole("cell")` loses it).
2. **Cells**: 0 = the holding name (bold; `toHaveTextContent` only needs it to be contained); 1 = `owners[0].name` (several owners: join the names with `, `; the test reads the first); 2 = **exactly** `—` (em dash, U+2014); 3 = `formatRupees(holding.invested)`; 4 = **exactly** `—`; 5 = `formatRupees(holding.gain)` (positive tone as G13 draws; a negative gain is not drawn: MISSING); 6 = `formatPercent(holding.xirr)`. The `Sold on` and `Sale proceeds` cells must show the dash even though G13 draws values: the response has no sale date and its `value` is `"0"`; **never show `holding.value` as proceeds** (the test comment says so).
3. **`GoldRemindersPanel`**: a panel whose title contains `Coming up` (`getByText(/Coming up/)` must match **one** element: the hint `next 12 months` is its own element and no other text may contain `Coming up`), the hint beside it, then one row per reminder in payload order. Each row is `data-testid={"gd-reminders-" + reminder.kind}` and contains, as separate elements: a date badge whose entire text is `formatDate(reminder.date)` (the drawn `Interest 28 Oct` is replaced by the date only: the test needs the exact date text, section 6) and the reminder's `message` as the title, exact text (`row.getByText(message)`).
4. **`Remind me`**: only on reminders with `opt_in_required === true` (a native `button`). The test has three reminders and **one** button; `onRemindMe` is **not** called on render. A click calls `onRemindMe({ holding_id: data.holding_id, kind: reminder.kind, date: reminder.date })` with the raw ISO date (`2026-10-28`), exactly those three keys. What the row shows after the click is not drawn (MISSING; the parent decides).
5. The badge tone follows the kind as G14 draws: `sgb_early_exit` the warning (orange) badge, `sgb_interest` the neutral badge, `sgb_maturity` the info (blue) badge. The tone is not the only signal: the `message` text says what each is.

## 6. States table

| State | Trigger | What shows | Reference |
|---|---|---|---|
| past holdings, two rows | `gold_past.json` | table, seven columns, dashes in `Sold on` and `Sale proceeds` | G13 |
| past holdings, a negative gain or XIRR | **MISSING: not drawn** | `formatRupees` and `formatPercent` render the sign; no tone is drawn | none |
| past holdings, empty, loading, error | **MISSING: not drawn** | the page that mounts it decides | none |
| reminders, three kinds | `gold_reminders_three.json` | three rows, one `Remind me` (the opt-in one) | G14 |
| reminders, two kinds | `gold_reminders.json` | two rows, no button | G14 (test fixture, unused) |
| reminders, after `Remind me` | click | `onRemindMe` fires; the confirmed state is **MISSING: not drawn** | none |
| reminders, empty list | `reminders: []` | **MISSING: not drawn**; render nothing | none |

**Open points for Claude (conflicts and MISSING). Antigravity reports, never decides:**
1. **Sold on and Sale proceeds.** G13 draws `14 Aug 2026` and `₹3,10,000`; the red test (and the payload) require a dash. The test wins. MISSING: a sale date and proceeds field in the past response (a backend or mapper question, not this card).
2. **Reminder badge.** G14 draws `Interest 28 Oct` for the interest row; the test requires an element whose text is exactly the formatted date. The test wins (`28 Oct 2026`). The drawn second lines (holding name, owner, grams, value, estimated total) have no payload field: MISSING, not built.
3. **Maturity date.** The fixture's maturity reminder is dated `2028-02-28` (60 days before) while the message says `28 Apr 2028`; the badge shows the reminder date. Confirm that the badge is meant to show the reminder date and not the maturity date.
4. **`Remind me` state after the click**, the empty reminders list, a loading and an error state, an empty past-holdings list: MISSING (not drawn).
5. **Wiring**: the opt-in route (none merged), the Past holdings tab placement on the dashboard and the hooks are Claude's.

## 7. Tokens

Map every value through `Docs/orchestration/gre-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (the tables below the generated sections). Both frames are the plan's full app layout; build only the panel content. Readable from the markup: G13 is a single panel holding `table.mt` (seven columns, the last four right-aligned, the realised value in the positive colour); the dashboard's tab strip above it is not built. G14 is a panel with the title `Coming up` and the hint `next 12 months` on the right of the same row (`h6` with `justify-content: space-between`), then `table.mt` with rows made of a date badge cell, a title cell (bold title, hint below it) and, in the first row only, a right-aligned `Remind me` pill button. Radii 18 px and 14 px have no token (tokens are 8, 12 and 20 px): named fidelity differences, do not add a token. Paddings of 5, 9, 11 and 22 px are named differences; use `--space-*` where equal (4, 8, 12, 16, 24). Badge tones follow `token-map.md` (warning, neutral, info). Plan colours map as in `token-map.md` (`--accent` is `--pos`, `--accent-ink` is `--pos-text`, `--info` has no exact live tint: use `--info-bg` and report).

### G13 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 712 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 147 | 1408 | 572 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 189 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 189 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 189 | 802 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| side | 17 | 189 | 200 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 397 | 752 | 122 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mock-annot | 16 | 735 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 148 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mt | 262 | 415 | 713 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 206 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| bar | 242 | 275 | 752 | 48 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 23 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 262 | 485 | 713 | 16 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| ask | 252 | 215 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |
| tabsm | 242 | 342 | 184 | 38 | 13.5px 400 | rgb(75, 75, 75) | rgb(245, 245, 245) | 99px |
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

### G14 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 736 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 171 | 1408 | 572 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 213 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 213 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 213 | 802 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 298 | 752 | 240 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mt | 262 | 344 | 713 | 177 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| side | 17 | 213 | 200 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 759 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 230 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| ask | 252 | 238 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |
| logo | 30 | 231 | 173 | 38 | 17px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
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
| hint | 468 | 375 | 358 | 16 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 468 | 434 | 358 | 16 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 468 | 493 | 358 | 16 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |

## 9. Accessibility and keyboard

`PastHoldingsTab`: a real table with `th scope="col"`; the money and XIRR columns right-aligned; the dash cells are the em dash text itself (do not hide it from assistive technology). `GoldRemindersPanel`: the title is a heading of the level the page's panels use; the rows are a real table or a list (your choice, one only; rows are not clickable); `Remind me` is a native button with a visible focus ring (`--ui-focus`) and an accessible name that identifies the reminder if more than one could appear: the test pins the exact name `Remind me`, so use `aria-describedby` pointing at the row's message instead of changing the name. No motion is drawn; respect `prefers-reduced-motion` for any you add.

## 10. Red tests and fixtures

**Red tests: handoff H-RT3** (`Docs/orchestration/2026-12-10-gre-h-rt3-handoff.md`; merged on `batch/gre`; read the file before you build, it is the contract).

| Test file | Test name (exact) | Component under test | Status when you start |
|---|---|---|---|
| `frontend/src/features/gold/PastHoldingsTab.test.tsx` | `Past holdings tab lists sold and redeemed (G13)` | `PastHoldingsTab` | red: module missing |
| `frontend/src/features/gold/PastHoldingsTab.test.tsx` | `reminders panel shows three kinds and "Remind me" (G14)` | `GoldRemindersPanel` | red: module missing |

The file imports both components, so it fails to load until both exist: show the failing run first (the failure reason is the missing module).

**Fixtures (merged, beside the tests, read-only):** `frontend/src/features/gold/fixtures/gold_past.json` (backend golden: two holdings, `status` `past`, `value` `"0"`), `gold_reminders_three.json` (**hand-made**, shaped like the reminders response: kinds `sgb_early_exit` with `opt_in_required` true, `sgb_interest`, `sgb_maturity`; `holding_id` `00000000-0000-0000-0000-00000000012d`), `gold_reminders.json` (backend golden, two kinds, unused by the test).

**Test-versus-mockup differences you keep (the test wins):** dashes in `Sold on` and `Sale proceeds` (G13 draws values); a date-only badge in every reminder row (G14 draws `Interest 28 Oct` for one); the payload's `message` as the row title (G14 draws shorter titles and a second line).

If a test and the mockup disagree, build to the test and list the difference in your report; do not edit a test.

## 11. Allowed and forbidden files

**Allowed to create (only these), all under `frontend/src/features/gold/`:** `PastHoldingsTab.tsx`, `GoldRemindersPanel.tsx`, `goldPastCopy.ts` (exactly the NEW keys of section 4). A `<Component>.props.ts` beside a component only if you need a shared type file (list it in the report). Styling uses the repo's Tailwind class pattern with token variables, as `StatusChip.tsx` and `SourceBadge.tsx` do; **no new stylesheet and no CSS module.** **Allowed to edit: none.**

**Imported, never created or edited:** `types.ts` (`GoldPastResponse`, `GoldRemindersResponse`, `GoldReminder`), `goldCopy.ts`, `assets-shared/StatusChip.tsx` (only if a badge tone needs it), `components/Badge.tsx` (if its tones fit), `components/Button.tsx`.

**Forbidden (read and import only):** `backend/**`; `frontend/src/shell/**`; `frontend/src/lib/**` (`format.ts`, `dataDates.ts`, `featureFlags.ts`); `frontend/src/components/**` (`Modal`, `Button`); `frontend/src/features/assets-shared/**` (`SourceBadge`, `StatusChip`, `PriceSourceLine`, the copy files); `goldCopy.ts`, `goldDashboardCopy.ts`, `goldPhysicalCopy.ts` (imported, never edited); every red-test file and fixture; `package.json` and lockfiles (no new dependency); every existing screen. A file you need outside the list is reported, not edited. Also forbidden: every gold component of the other cards (`frontend/src/features/gold/{AddGoldFlow,GoldTypeStep,SgbStep,EtfStep,GoldPurchaseStep,GoldReviewStep,RoughEntryPrompt,PhysicalGoldStep,LockerList,QuickCapture,UnitSplitRow,GoldDashboardPage,GoldHoldingsTable,GoldTiles,GoldFilters,GoldAllocationDonut,GoldEmptyState,GoldDisclaimer}.*` and the files of the two other cards below). Files of cards A-G4 and A-G6: `GoldHoldingHeader.*`, `SgbDetail.*`, `PhysicalDetail.*`, `StalePriceSheet.*`, `GoldFundLinkCard.*`, `goldDetailCopy.ts`, `PriceSourceSheet.*`, `GoldBenchmarkCard.*`, `SameMoneyInGoldCard.*`, `goldBenchmarkCopy.ts`.

## 12. Commands

Only `bash Docs/orchestration/wave-fe-check.sh ag-gre-g5 test src/features/gold/PastHoldingsTab.test.tsx src/features/gold/goldCopy.test.ts`, then `... ag-gre-g5 types`, `... ag-gre-g5 lint src/features/gold`, and `... ag-gre-g5 build` at the end. Do not pass the directory `src/features/gold` to the test command (it would run other cards' tests). No other command. They run in WSL on a mirror of your folder. You never run a git command that changes anything; read-only `git status`, `git diff`, `git log` are fine.

## 13. Report block

```
ANTIGRAVITY REPORT: A-G5
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Gold and Real Estate (Antigravity), card A-G5. Folder to open: C:\Users\Dell\ag-gre-g5. Branch: ag/gre-g5. This is a NEW folder and project, cut from batch/gre. Read, in order: 1. Docs/orchestration/ui-common-rules-antigravity.md  2. Docs/orchestration/wave-common-rules.md  3. Docs/orchestration/2026-12-10-gre-common-rules.md  4. this packet, top to bottom (Docs/orchestration/2026-12-10-gre-a-g5-packet.md), then the red tests listed in section 10 and their fixtures. Show the tests failing for the stated reason, build only the files allowed in section 11 until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13, and nothing else. Build only the components named in section 3: PastHoldingsTab, GoldRemindersPanel, plus goldPastCopy.ts. . Where G13 or G14 draw values the red test forbids (sale date, proceeds, the `Interest 28 Oct` badge), the test wins. The mockup wins over every sentence in the packet, except where a red test and the mockup disagree: then the test wins and you report the difference; never edit a test. If a field, string or file is missing (every item marked MISSING), stop and report that item and finish the rest; do not invent it. Use only the strings of section 4, verbatim, through the new copy file and the existing keys; any other string goes under strings flagged NEW and stays out of the code. Components are presentational: props in, callbacks out, no fetch, no hooks that fetch (Claude wires them). Money is a decimal string end to end: never toFixed, Number or float arithmetic. No literal colours, sizes, radii or spacing: tokens only. Never write the word IBJA anywhere. Do not edit any file outside section 11. Never run a git command that changes anything. Do not touch backend/** or the shell.
```

## Appendix A. Reference markup (verbatim, light)

### G13 state 1

```html
<div id="mk-gold" class="mkroot"><div class="mockhead"><span class="id">G13</span><h3>Past holdings tab</h3></div><p class="mocknote">A fully sold holding moves here with realised profit, so history is kept.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup G13</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span><span class="new">Live</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><h5>Gold</h5><div class="sub">Past holdings</div></div><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"></div></div><div class="tabsm"><span>Current</span><span class="on">Past holdings</span></div><div class="panel"><table class="mt"><thead><tr><th>Holding</th><th>Owner</th><th>Sold on</th><th style="text-align:right">Invested</th><th style="text-align:right">Sale proceeds</th><th style="text-align:right">Realised</th><th style="text-align:right">XIRR</th></tr></thead><tbody><tr><td><b>Gold ETF (Mr X)</b></td><td class="m">Mr X</td><td>14 Aug 2026</td><td style="text-align:right">₹2,00,000</td><td style="text-align:right">₹3,10,000</td><td style="text-align:right" class="pos">₹1,10,000</td><td style="text-align:right">18.2%</td></tr></tbody></table><div class="hint" style="margin-top:8px">Example row, not from the PDFs.</div></div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>Phase G2. A sale is a transaction; realised gain stays in history.</span></div></div></div>
```

### G14 state 1

```html
<div id="mk-gold" class="mkroot"><div class="mockhead"><span class="id">G14</span><h3>Reminders panel</h3></div><p class="mocknote">60 days before maturity and before each early-redemption window, so the family can decide in time.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup G14</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span><span class="new">Live</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="panel"><h6>Coming up <span class="hint">next 12 months</span></h6><table class="mt"><tbody><tr><td><span class="badge w">28 Oct 2026</span></td><td><b>Early redemption window opens</b><div class="hint">SGB 2020-21 Series I · Mr X · 20 g · value ₹3,10,000</div></td><td style="text-align:right"><span class="mb sm">Remind me</span></td></tr><tr><td><span class="badge">Interest 28 Oct</span></td><td><b>Half-yearly interest</b><div class="hint">Both SGBs · estimated ₹3,484 total</div></td><td></td></tr><tr><td><span class="badge i">28 Apr 2028</span></td><td><b>Matures</b><div class="hint">SGB 2020-21 Series I · reminder 60 days before</div></td><td></td></tr></tbody></table></div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>Reminder timing is configurable (<code>app_settings</code>). Email delivery reuses the existing email provider; in-app list first.</span></div></div></div>
```
