# Antigravity packet X4-16: Overview extras: fund report card, key numbers against similar funds, what changed this month, in simple words (S25; S11 where S25 is silent)

**READY** (8 Dec 2026). The red tests are merged on `batch/x4` (H4-RT1, `ReportCard.test.tsx`, `ContextNumber.test.tsx`, `WhatChangedStrip.test.tsx`, `InSimpleWords.test.tsx`, mount cases M1 and M2 of `ExploreFundPage.x4rt1.mount.test.tsx`), the copy object `exploreOverviewExtrasCopy` exists, and the owner approved every NEW string on 8 Dec. **One block of this card is composed (OD-5): S25 has no "numbers with context" block; it is built from the S25 tile style as the owner decided (decision Q3, 8 Dec: one row under the report card, titled "Key numbers against similar funds").** `InSimpleWords` is built and tested here but **not mounted by this card** (its data sources need a wiring decision, see Open points 2 and the owner question); Claude mounts it. Read the Open points at the end of section 6 before you start.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x4-overview`. Branch: `ag/x4-overview`. New folder and project. Cut from `batch/x4` (H4-RT1 red tests, the X4-15 foundation and `fixtures/overview_report_ready.json` are merged there; it needs no other card and can be sent now, in parallel with X4-19 and X4-22).

## 1. Status and parent
Plan card X4-16 (`Docs/superpowers/plans/2026-12-07-explore-x4-research-depth-plan.md`, "Antigravity packet cards"), test id prefix `ex-ov-`. Red-test handoff `Docs/orchestration/2026-12-08-explore-h4-rt1-overview-performance-expenses-tests-handoff.md` (its per-card tables are the spec behind the tests). Backend merged on `batch/x4`: X4-8 (`report_card`, `numbers_with_context`, `what_changed` inside `GET /explore/funds/{id}/overview`). Foundation (read-only): types `OverviewResult`, `ReportCard`, `ReportUnavailable`, `LevelTag`, `ConsistencyTag`, `RiskometerTag`, `ManagerTag`, `MissingTag`, `Pool`, `NumbersWithContext`, `ContextItem`, `WhatChanged` and its line types in `types.ts`; fixture `fixtures/overview_report_ready.json` (ready) and `fixtures/overview.json` (all three sections `not_computed_yet`); formatters `formatRatio` (`exploreFormat.ts`), `formatPercent` (`@/lib/format`); `monthLabel` from `components/MonthPicker.tsx`. **The three blocks take their data from the overview payload that `ExploreFundPage` already loads and `OverviewTab` already receives (`overview.report_card`, `overview.numbers_with_context`, `overview.what_changed`): no new fetch.**

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S25 | 1 | `Docs/orchestration/explore-mockups/S25/01-overview-layered-instead-of-switched.html` | `Docs/orchestration/explore-mockups/S25/01-overview-layered-instead-of-switched.png` | `Docs/orchestration/explore-mockups/S25/01-overview-layered-instead-of-switched.tree.json` |
| S11 | 1 | `Docs/orchestration/explore-mockups/S11/01-fund-research-page-overview.html` | `Docs/orchestration/explore-mockups/S11/01-fund-research-page-overview.png` | `Docs/orchestration/explore-mockups/S11/01-fund-research-page-overview.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: the Overview panel of `/explore/funds/:schemeId` (no route of its own; mounted inside `components/OverviewTab.tsx`). Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY the four blocks below. S25 state 1 is the reference; S11 state 1 only where S25 is silent. Everything else in the drawings (the shell, the fund header and tabs, "Fund at a glance" with its NAV note and the tiles, the benchmark and calculator tiles, "Fit with your portfolio", the "Show all" note, the Simple/Detailed switch) belongs to the foundation or to other cards and is **not built**.

| Block | Component | Taken from | How |
|---|---|---|---|
| Fund report card | `ReportCard` | S25: `div.m-card` > `div.m-ch` (`h3` "Fund report card" + `span.m-sub` "vs similar funds") > `table.m-t` of six rows (`td` label, `td` description, `td.r` > `b` bold word) > `p.m-note` "Neutral descriptions from comparison with similar funds, not advice." followed by the green bold link "How tags are set" | a card with a header row, a six-row table in payload order, the disclaimer line, and the "How tags are set" disclosure button beside it |
| Key numbers against similar funds | `ContextNumber` | **composed (decision Q3, 8 Dec).** S25 has no such block. Built from the S25 tile style (`div.m-tiles4` > `div.m-tile`: small muted label, bold value, small muted sub-line) with the placement wording of S15 ("Better than 75% of similar funds") | a card titled `contextTitle`, five tiles in payload order |
| What changed this month | `WhatChangedStrip` | S25: bottom `div.m-card` > `div.m-ch` (`h3` "What changed this month" + `span.m-sub` "Oct 2026 vs Sep 2026") and a wrapping row of `span.m-fchip` pills | a card with the month comparison on the right of the header and one pill per line |
| In simple words | `InSimpleWords` | S25: the run-in `<b>In simple words.</b>` plus the plain sentence inside the glance card; S11: the second sentence (the scheme's own aim) and the source line | one text block: bold lead-in, the category sentence, the objective sentence, the source line. **No card chrome**: it is a text block that the parent places inside or under the glance card |

**Order on the page (decided by the red mount test M1, not by the drawing):** report card, then the key-numbers row immediately under it, then everything else (Fund at a glance, fit, what changed, calculator). S25 draws the report card in a right-hand column beside "Fund at a glance"; the mount test requires `ex-ov-report` and `ex-ov-context` to come before `ex-fund-facts` in document order, so the live page is **one column in that order** (Open point 1).

Where an unavailable payload says "renders nothing", the component returns `null`: its container has no element at all (the tests assert `container` is empty). The report card is the one block that explains an undersized pool.


### S25 state 1

```text
Strings:
Home
Portfolio
Explore
Liabilities
Planning
Profile
Help & Support
Ask Mira
+ Add data
Family Combined ▾
☾
Explore › Flexi Cap ›
Meridian Flexi Cap Fund
ME
Meridian Flexi Cap Fund
Direct
Growth
Flexi Cap
Meridian Mutual Fund
✓ You already hold this fund
★ In watchlist
+ Compare (1 of 3)
✎ Note
Overview
Portfolio
Performance
Risk
AUM & Flows
Fund Manager
Expenses
News
Scheme Details
Fund at a glance
as of 20 Nov 2026
₹84.21
▲ 0.84% today
NAV
i
In simple words.
Invests in companies of any size across India, with no fixed split between large, mid and small. Its returns move with the stock market, so values can fall a lot in some years.
ⓘ A NAV of ₹84 isn’t cheaper or dearer than one of ₹840: it is just the price of one unit. Compare returns, not NAVs.
Fund size
₹98,120 Cr
Oct 2026
Expense ratio
0.63%
Direct plan
Category rank
1 of 44
3Y return
Riskometer
Very High
Oct 2026
52W high / low
88.9 / 71.4
5% below high
Min SIP
₹100
Lumpsum ₹500
₹5,000 a month since launch
₹22.6 L
invested ₹8.3 L · open calculator
Benchmark
Nifty 500 TRI
beats it by 3.1% (3Y)
Fund report card
vs similar funds
Returns
Better than 82% of flexi cap funds (3Y)
Above avg
Consistency
Beat its benchmark in 7 of 10 rolling 3Y periods
High
Risk
Very High on the SEBI riskometer
Very High
Cost
Cheaper than 61% of similar funds
Average
Fund size
Among the largest in its category
Large
Manager
Managing this fund for 7 years
7 yrs
Neutral descriptions from comparison with similar funds, not advice.
How tags are set
Fit with your portfolio
Family Combined
You already hold this fund (Rahul, Priya).
18%
of its stocks overlap with the rest of your funds.
What changed this month
Oct 2026 vs Sep 2026
+ 3 new stocks
− 2 stocks exited
▲ Banking exposure up
▼ IT exposure down
= Same fund manager
= Expense ratio unchanged
Every tab follows the same order: the plain answer first, then charts, then full tables behind “Show all”. No Simple/Detailed switch.

Elements:
div.m-wrap |
div.m-app.h780 |
div | display:flex; gap:10px; min-width:0
div.m-side |
span |
span |
span.on.nw |
span |
span |
span.off |
span.off |
div | flex:1; min-width:0
div.m-topbar |
span.m-in.sp | flex:1; max-width:240px; display:flex; gap:6px; align-items:center
span.m-sic |
span.m-btn.ol |
span.m-sel |
span.m-ico |
div | margin-top:12px
div.m-crumb |
b |
div.m-title |
div.l |
i.lg.xl | background:#2563EB
div |
h1 | font-size:16px
div.m-tags |
span.m-pill |
span.m-pill |
span.m-pill |
span.m-pill |
span.m-pill.nw | background:var(--a-posbg); color:var(--a-postext)
div | display:flex; gap:6px
span.m-btn.ol.nw |
span.m-btn.ol |
span.m-btn.ol.nw |
div.m-tabs |
div.m-tl |
span.m-tp.on |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
div.m-two | grid-template-columns:minmax(0,1.5fr) minmax(0,1fr); margin-bottom:10px
div |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div | display:flex; gap:14px; align-items:baseline
div | font:700 24px 'DM Sans'
b.m-pos | font-size:11px
span.m-note |
span.m-ico |
p | font-size:10.5px; margin:6px 0
b |
p.m-note.nw | background:var(--a-card); padding:6px 8px; border-radius:8px
div.m-tiles4 | margin-top:8px
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
small |
div.m-tile.nw |
small |
b.m-pos |
small |
div.m-tile |
small |
b |
small |
div |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
table.m-t |
tr |
td |
td |
td.r |
b |
tr |
td |
td |
td.r |
b |
tr |
td |
td |
td.r |
b |
tr |
td |
td |
td.r |
b |
tr |
td |
td |
td.r |
b |
tr |
td |
td |
td.r |
b |
p.m-note | margin-top:6px
a | color:var(--a-postext); font-weight:700
div.m-card.nw | margin-top:8px
div.m-ch |
h3 |
span.m-sub |
p | font-size:10.5px; margin:0
b |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div | display:flex; gap:6px; flex-wrap:wrap
span.m-fchip |
span.m-fchip | background:var(--a-negbg); color:var(--a-negtext)
span.m-fchip |
span.m-fchip | background:var(--a-negbg); color:var(--a-negtext)
span.m-fchip | background:var(--a-card); color:var(--a-mut)
span.m-fchip | background:var(--a-card); color:var(--a-mut)
p.m-note | margin-top:8px

Notes:
```

### S11 state 1

```text
Strings:
Home
Portfolio
Explore
Liabilities
Planning
Profile
Help & Support
Ask Mira
+ Add data
Ask Mira
Family Combined ▾
☾
Explore › Flexi Cap ›
Meridian Flexi Cap Fund
ME
Meridian Flexi Cap Fund
Direct
Growth
Flexi Cap
Meridian Mutual Fund
☆ Add to watchlist
+ Add to compare
Overview
Portfolio
Performance
Risk
AUM & Flows
Fund Manager
Expenses
News
Scheme Details
Simple
Detailed
Fund at a glance
as of 20 Nov 2026
₹84.21
▲ 0.84% today
NAV as of 20 Nov 2026
In simple words.
Invests in companies of any size across India, with no fixed split between large, mid and small. The scheme’s own product label says it seeks long-term capital growth.
Source: scheme documents, product label. Not a suggestion of who should invest.
1
Fund size
₹98,120 Cr
Sep 2026 average
Expense ratio
0.63%
Direct plan
Category rank
1 of 44
3Y return
Riskometer
High
Oct 2026
52W high / low
88.9 / 71.4
NAV
Min SIP
₹100
Lumpsum ₹500
Inception
01 Jan 2013
Benchmark
Nifty 500 TRI
Fund report card
vs similar funds
Returns
Above category average (3Y)
Above avg
Consistency
Beat benchmark in 7 of 10 rolling 3Y windows
High
Risk
High on the SEBI riskometer
High
Cost
Close to the category average
Average
Fund size
Above the category median
Large
Manager
Managing this fund for 7 years
7 yrs
Neutral descriptions from comparison with similar funds. Not advice.
How tags are set
2
What changed this month
Oct 2026 vs Sep 2026
+ 3 new stocks
− 2 stocks exited
Banking exposure up
IT exposure down
Same fund manager
Expense ratio unchanged
3

Elements:
div.m-wrap |
div.m-app.h780 |
div | display:flex; gap:10px; min-width:0
div.m-side |
span |
span |
span.on.nw |
span |
span |
span.off |
span.off |
div | flex:1; min-width:0
div.m-topbar |
span.m-in.sp | flex:1; max-width:240px; display:flex; gap:6px; align-items:center
span.m-sic |
span.m-btn.ol |
span.m-btn.ol |
span.m-sel |
span.m-ico |
div | margin-top:12px
div.m-crumb |
b |
div.m-title |
div.l |
i.lg.xl | background:#2563EB
div |
h1 | font-size:16px
div.m-tags |
span.m-pill |
span.m-pill |
span.m-pill |
span.m-pill |
div | display:flex; gap:6px
span.m-btn.ol |
span.m-btn.ol |
div.m-tabs |
div.m-tl |
span.m-tp.on |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-seg |
span.on |
span |
div.m-two | grid-template-columns:minmax(0,1.5fr) minmax(0,1fr); margin-bottom:10px
div |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div | display:flex; gap:14px; align-items:baseline
div | font:700 24px 'DM Sans'
b.m-pos | font-size:11px
span.m-note |
p | font-size:10.5px; margin:6px 0
b |
p.m-note |
i.mn |
div.m-tiles4 | margin-top:8px
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
div.m-tile |
small |
b |
div |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
table.m-t |
tr |
td |
td |
td.r |
b |
tr |
td |
td |
td.r |
b |
tr |
td |
td |
td.r |
b |
tr |
td |
td |
td.r |
b |
tr |
td |
td |
td.r |
b |
tr |
td |
td |
td.r |
b |
p.m-note | margin-top:6px
a | color:var(--a-postext); font-weight:700
i.mn |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div | display:flex; gap:6px; flex-wrap:wrap
span.m-fchip |
span.m-fchip | background:var(--a-negbg); color:var(--a-negtext)
span.m-fchip |
span.m-fchip | background:var(--a-negbg); color:var(--a-negtext)
span.m-fchip | background:var(--a-card); color:var(--a-mut)
span.m-fchip | background:var(--a-card); color:var(--a-mut)
i.mn |

Notes:
1. Tab strip and view switch. Nine tabs from the brief. Simple (default) shows this page; Detailed adds every table and ratio. Each tab appears when its data is ready (Q17).
2. Fund at a glance. Price, size, cost, rank, riskometer, 52-week range, minimum SIP, inception and benchmark. A figure we do not have shows “Data unavailable”. The one-line summary comes from a per-category template and the scheme’s own product label (Q22).
3. Report card and change strip. Six neutral tags set by percentile bands against similar funds; chips from the monthly holdings and manager data.
```

## 4. Every string, verbatim

All strings by key in `exploreCopy.ts` (read-only for you; **never type a string literal into a component**). The numbers, names and dates in the mockups are illustrative: they come from props or the payload, never from copy. A placeholder is a brace name (`{pct}`, `{peers}`) that you fill with `.replace("{pct}", value)` the way `CalcTile.tsx` does. The keys below already exist (H4-RT1 merged them, each pinned by an exact-match test):

**Existing keys in `exploreCopy.fund` (import `exploreCopy`):** `reportCard` "Fund report card" (the report card heading and the table's name), `whatChanged` "What changed this month" (the strip heading), `simpleWords` "In simple words." (the block heading).

**`exploreOverviewExtrasCopy` (import as `copy`):**
- Report card: `reportSub` "vs similar funds"; `tagLabels` (keys `returns`, `consistency`, `risk`, `cost`, `fund_size`, `manager`); `returnsLine` (`{pct}`, `{category}`); `consistencyLine` (`{wins}`, `{total}`); `riskometerLine` (`{word}`); `riskLevelLine` (`{pct}`); `costLine` (`{pct}`); `sizeLine` (`{pct}`); `managerLine` (`{years}`); `managerValue` (`{years}`); `disclaimer`; `howTagsSet`; `howTagsBody` (`{peers}`); `smallPeerGroup` (`{peers}`); `poolUnderMinimum`; `missing` (keys `history_under_3_years`, `history_under_48_months`, `no_category_benchmark`, `no_risk_data`, `no_cost_data`, `no_size_data`, `no_manager_rows`, `pool_under_minimum`).
- Key numbers: `contextTitle`; `contextLabels` (keys `ret_3y`, `sharpe_3y`, `volatility_3y`, `max_drawdown_3y`, `ter`); `contextBetter` (`{pct}`); `contextNoPlacement`.
- What changed: `compare` (`{month}`, `{previous}`); `newStocks` (`{n}`), `newStock`; `exitedStocks` (`{n}`), `exitedStock`; `sectorUp` (`{sector}`), `sectorDown` (`{sector}`); `managerSame`; `managerChanged`, `managerJoined` (`{names}`), `managerLeft` (`{names}`); `costSame`; `costUp` (`{from}`, `{to}`), `costDown` (`{from}`, `{to}`); `noPreviousMonth`.
- In simple words: `objectiveLine` (`{objective}`); `sourceLine`.

**Mockup text versus the live copy (the copy wins; the tests pin it):** S25's "Among the largest in its category" is the percentile sentence `sizeLine`; S25's "Beat its benchmark in 7 of 10 rolling 3Y periods" keeps its wording with the payload's `wins` and `total`; S25's "Managing this fund for 7 years" keeps the payload's one decimal (`7.6`); S25's "Better than 82% of flexi cap funds (3Y)" uses the category label lower-cased (`returnsLine`'s `{category}` is `categoryLabel.toLowerCase()`); S11's source line "Source: scheme documents, product label. Not a suggestion of who should invest." is `sourceLine` without "product label".

**NEW keys requested (none is built; the block that needs it renders nothing until the owner approves wording):** `growthTwin`, one sentence for a report card whose payload has `idcw_growth_twin: true` (the tags were worked out on the Growth option; the score card has such a sentence in `exploreScoreCardCopy`, the report card has none). Report it under "strings flagged NEW" and leave it out of the code.


## 5. DOM, test ids, buttons, roles

Files (under `frontend/src/features/explore/`): new `components/ReportCard.tsx`, `components/ContextNumber.tsx`, `components/WhatChangedStrip.tsx`, `components/InSimpleWords.tsx`, each a **named export** with props exactly as the read-only `*.props.ts` next to it (`ReportCardProps = { card: ReportCardData | ReportUnavailable; categoryLabel: string }`, `ContextNumberProps = { data: NumbersWithContext | ReportUnavailable }`, `WhatChangedStripProps = { data: WhatChanged | ReportUnavailable }`, `InSimpleWordsProps = { invests: string | null; objective: string | null }`). Import the data type as `import type { ReportCard as ReportCardData }`: the component has the same name. None of them fetches.

**Shared card frame** (copy the inline-style pattern of `components/FundFactsBand.tsx`, read it, do not edit it): a `section` with `aria-label` equal to the heading, `background: var(--ui-elevated)`, `1px solid var(--ui-border)`, `--radius-lg`, padding `--space-4`, `display: grid`, gap `--space-3`, an `h2` heading (`--type-body-size`, `--type-h2-weight`, `--ui-text`, margin 0) on the left of a header row and the muted caption (`--type-caption-size`, `--ui-text-muted`) on the right.

### ReportCard (`data-testid="ex-ov-report"` on the section)
- Returns `null` when `card.status === "unavailable"` and the reason is `not_computed_yet` or `no_previous_month`.
- Reason `pool_under_minimum`: the card and its heading, then `<p data-testid="ex-ov-report-unavailable">` with exactly `copy.poolUnderMinimum`; no table.
- Ready: header row `h2` = `exploreCopy.fund.reportCard`, caption `copy.reportSub` (its own element: the test finds it by its exact text). If `card.pool.flag === "small_peer_group"`: `<p data-testid="ex-ov-report-small-group">` with exactly `copy.smallPeerGroup` filled with `card.pool.size` (decided by the **pool** flag, not by a tag's own `small_peer_group`). Then a real `table` (`aria-label` = `exploreCopy.fund.reportCard`), one `<tr data-testid="ex-ov-report-tag" data-key="{tag.key}">` per tag **in payload order**, cells: `<th scope="row">` = `copy.tagLabels[tag.key]` (its own element, exact text), a `<td data-testid="ex-ov-report-line">` whose **entire text** is the sentence below, and a right-aligned `<td>` holding `<b data-testid="ex-ov-report-word">` (omitted for a missing tag).
- Sentence and word per tag (everything through `.replace`, figures through `formatPercent` from `@/lib/format`):
  - `returns`: line `returnsLine` with `{pct}` = `formatPercent(tag.pct, { digits: 0 })` and `{category}` = `categoryLabel.toLowerCase()`; word = `tag.word`.
  - `consistency`: line `consistencyLine` with `{wins}`, `{total}` from the tag; word = `tag.word`. (If a consistency tag arrives without `wins` or `total`, render no line text and keep the word.)
  - `risk`: if `tag.basis === "riskometer"`, line `riskometerLine` with `{word}` = `tag.word`; otherwise line `riskLevelLine` with `{pct}` = `formatPercent(tag.pct, { digits: 0 })`; word = `tag.word`.
  - `cost`: line `costLine` with `{pct}` = the **complement** of the payload's level percentile: `formatPercent((100 - Number(tag.pct)).toFixed(1), { digits: 0 })` (the backend sends where the fund's cost sits as a level, 39.0; "cheaper than" is 100 minus that, 61%). Keep a one-line comment saying so. Word = `tag.word`.
  - `fund_size`: line `sizeLine` with `{pct}` = `formatPercent(tag.pct, { digits: 0 })` (not the complement); word = `tag.word`.
  - `manager`: line `managerLine` with `{years}` = `tag.tenure_years` as sent (`"7.6"`, never rounded to a whole number); word = `managerValue` with the same `{years}`.
  - **Any tag with `status: "unavailable"`:** line = `copy.missing[tag.reason]`, **no word element at all**, and no `%` anywhere in the row.
- Under the table, a flex row (the mockup's `p.m-note`): `<p data-testid="ex-ov-report-disclaimer">` whose **whole text is exactly `copy.disclaimer`**, and **beside it, not inside it**, the disclosure `<button type="button" data-testid="ex-ov-report-how" aria-expanded aria-controls>` named exactly `copy.howTagsSet` (green bold link style: `--pos-text`, weight `--type-body-medium-weight`, no border). Closed by default: **do not render the body at all** (a conditional render, not CSS-hidden: the neutral-words test reads the whole card text and the body says "good or bad"). Open: `<p data-testid="ex-ov-report-how-body" id>` with `copy.howTagsBody` filled with `{peers}` = `card.pool.size`; `aria-expanded` follows the state.
- No `data-tone` anywhere in this card: the words are neutral and uncoloured (S25 draws them plain bold).
- Left out on purpose: any score, rank, band colour, medal or arrow; the payload's `bands` and `idcw_growth_twin` (see "NEW keys requested").

### ContextNumber (`data-testid="ex-ov-context"` on the section)
- Returns `null` for any unavailable payload (the report card states the reason).
- Ready: header `h2` = `copy.contextTitle`; a grid of tiles, one `<div data-testid="ex-ov-context-item" data-key="{item.key}">` per item **in payload order**: label (own element, `copy.contextLabels[item.key]`), value `<b data-testid="ex-ov-context-value">`, placement line.
- Value text exactly: `item.unit === "ratio"` gives `formatRatio(item.value)` (from `../exploreFormat`; `"1.1200"` is `1.12`); `"percent"` gives `formatPercent(item.value, { digits: 1 })` (a negative drawdown keeps its `-`). A null value shows `—`, never `0`.
- Placement: if `item.placement` is present, `<span data-testid="ex-ov-context-placement">` with exactly `copy.contextBetter` filled with `formatPercent(item.placement.pct, { digits: 0 })`; else if `item.placement_reason === "pool_under_minimum"`, the same test id with exactly `copy.contextNoPlacement`; else (reason `no_value`) **no placement element at all**.
- `item.better` ("higher" or "lower") is not shown (no copy key for a hint; Open point 4). No `data-tone`.

### WhatChangedStrip (`data-testid="ex-ov-changed"` on the section)
- Returns `null` for `not_computed_yet` and `pool_under_minimum`. For `no_previous_month`: the card, its heading, and `<p data-testid="ex-ov-changed-unavailable">` with exactly `copy.noPreviousMonth`.
- Ready: header `h2` = `exploreCopy.fund.whatChanged`; on the right `<span data-testid="ex-ov-changed-compare">` with exactly `copy.compare` filled with `monthLabel(data.month)` and `monthLabel(data.previous_month)` (from `./MonthPicker`); **omitted when either month is null** (the lines still show). A wrapping row of pills: `<span data-testid="ex-ov-changed-line" data-key="{line.key}" data-direction="{line.direction}">` per line **in payload order**; the text of each pill is **exactly**:
  - `new_stocks`: `count === 1` gives `copy.newStock`, else `copy.newStocks` with `{n}`; `exited_stocks`: `copy.exitedStock` or `copy.exitedStocks` with `{n}`.
  - `sector`: `copy.sectorUp` or `copy.sectorDown` (by `direction`) with `{sector}`. The `delta_pct` is not shown (no copy; Open point 4).
  - `manager` `same`: `copy.managerSame`. `manager` `changed`: `copy.managerChanged`, then, separated by a single space, `copy.managerJoined` with `{names}` = `names_added.join(", ")` if the list is not empty, then `copy.managerLeft` with `{names}` = `names_removed.join(", ")` if that list is not empty (an empty list leaves its sentence out entirely; added comes before removed).
  - `cost`: `same` gives `copy.costSame` (even though `from` and `to` are present); `up` gives `copy.costUp`, `down` gives `copy.costDown`, each with `{from}` = `formatPercent(line.from, { digits: 2 })` and `{to}` = `formatPercent(line.to, { digits: 2 })`.
- Every pill's text starts with its sign or arrow character (the copy already does; add no icon, no extra text, no visually hidden text before it).
- Tone, with `data-tone` set on the pill: stock and sector lines `up` is `pos` (`--pos-bg`, `--pos-text`), `down` is `neg` (`--neg-bg`, `--neg-text`) as S25 draws them; `manager` and `cost` lines (all directions) are `neutral` (`--ui-card`, `--ui-text-muted`; S25 draws "same" this way and draws no cost or manager change; Open point 3). The sign or arrow is in the text, so colour is never alone.
- A ready payload with `lines: []` renders nothing (no empty card).

### InSimpleWords (`data-testid="ex-ov-simple"` on the root)
- Returns `null` when both `invests` and `objective` are null (an empty string counts as null).
- Otherwise a root `div` with `<h3>` = `exploreCopy.simpleWords` (bold lead-in; it may be `display: inline` to keep the S25 run-in look), then **each present sentence in its own `<p>`**: `invests` as given; `objective` as `copy.objectiveLine` filled with `{objective}`; then always `<p>` = `copy.sourceLine`. No other words, no "best", "should", "suitable", "recommended".

### Mount (this card edits `components/OverviewTab.tsx`, nothing else outside the four new files)
In `OverviewTab`, inside the existing grid and **before** `<FundFactsBand ...>` (after the held `StatBand` if it renders): `<ReportCard card={overview.report_card} categoryLabel={summary.scheme.category} />` then `<ContextNumber data={overview.numbers_with_context} />`. After the fit slot `div` and before the calculator slot `div`: `<WhatChangedStrip data={overview.what_changed} />`. Three imports and three elements; do not change `OverviewTabProps`, the existing children, their order relative to each other, or add wrapper elements (a component that returns `null` adds no grid item, which is what keeps the page unchanged while the sections are not computed, mount case M2). `InSimpleWords` is not mounted.

**Test ids (all):** `ex-ov-report`, `ex-ov-report-tag`, `ex-ov-report-word`, `ex-ov-report-line`, `ex-ov-report-small-group`, `ex-ov-report-disclaimer`, `ex-ov-report-how`, `ex-ov-report-how-body`, `ex-ov-report-unavailable`, `ex-ov-context`, `ex-ov-context-item`, `ex-ov-context-value`, `ex-ov-context-placement`, `ex-ov-changed`, `ex-ov-changed-compare`, `ex-ov-changed-line`, `ex-ov-changed-unavailable`, `ex-ov-simple`.


## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| ready, default | `fixtures/overview_report_ready.json` (44 funds, `flag: "none"`, six tags, five context items, six change lines), `categoryLabel="Flexi Cap"` | report card with six rows and disclaimer; key-numbers row; what-changed pills | S25 |
| returns, consistency, risk, cost, size, manager lines | the ready fixture | "Better than 82% of flexi cap funds (3Y)" with word Above avg; "Beat its benchmark in 31 of 37 rolling 3Y periods" High; "Very High on the SEBI riskometer" Very High; "Cheaper than 61% of similar funds" Average; "Larger than 70% of similar funds" Large; "Managing this fund for 7.6 years" "7.6 yrs" | S25 table |
| risk from volatility | variant: risk tag `LevelTag`, basis `volatility_3y`, pct 70.0 | `riskLevelLine` with 70% | NEW wording |
| a tag cannot be worked out | variant: `{ key: "returns", status: "unavailable", reason }` for each of the eight reasons | the reason sentence, no word, no percent | S8 style |
| small peer group | variant `pool.flag: "small_peer_group"`, size 7 | the `smallPeerGroup` line above the table | NEW wording |
| how tags are set | the ready fixture, press the button | body with "44" appears, `aria-expanded` true | S25 link |
| report not computed | `fixtures/overview.json` `report_card` | nothing rendered | decision OD-2 |
| pool too small | `{ status: "unavailable", reason: "pool_under_minimum" }` | heading and the sentence, no table | NEW wording |
| key numbers, ready | the ready fixture | five tiles; "18.4%", "1.12", "13.2%", "-24.8%", dash | composed |
| placement | tiles 1 and 2 | "Better than 82% ..." and "Better than 75% ..." | S15 |
| placement missing | tile 4 (`pool_under_minimum`), tile 5 (`no_value`, value null) | tile 4 `contextNoPlacement`; tile 5 value dash and no placement line | composed |
| key numbers unavailable | `not_computed_yet`, `pool_under_minimum` | nothing rendered | composed |
| what changed, ready | the ready fixture | "Oct 2026 vs Sep 2026" and six pills in order | S25 |
| singular counts | variant counts 1 | "+ 1 new stock", "− 1 stock exited" | NEW wording |
| manager changed | variants with added and removed names, one list empty | `managerChanged` plus the non-empty sentences, added first | NEW wording |
| cost up or down | variants | "▲ Expense ratio up from 0.63% to 0.70%", "▼ ... down from 0.63% to 0.54%" | NEW wording |
| no previous month | `{ status: "unavailable", reason: "no_previous_month" }` | heading and `noPreviousMonth` | NEW wording |
| facts only | variant `month: null`, `previous_month: null`, two fact lines | no comparison text, two pills | composed |
| in simple words | `invests`, `objective` both, either alone, neither | both sentences and source; one sentence and source; nothing | S25, S11 |
| page, sections not computed | mount case M2 (`fixtures/overview.json`) | none of the three blocks; "Fund at a glance" still shows | decision OD-2 |
| stale, no disclosure, month not held | not applicable to these blocks (the overview carries no such signal for them) | none | none |

**Open points for the owner (the mockup and the payload or the tests disagree, or a region has no data; each is built the safe way and listed here):**
1. **Order on the page.** S25 draws the report card in a right-hand column beside "Fund at a glance". The red mount test M1 requires the report card and the key-numbers row to come before `ex-fund-facts` in document order, so they are built as one column above the glance card. To follow S25, the owner relaxes that test and Claude re-orders at integration.
2. **"In simple words" has no mount.** Its two sentences come from two other endpoints (the category explainer's `invests` and the scheme's `objective` from `scheme-details`), and no red test names a mount. The component is built and tested; Claude wires it (owner question 1).
3. **Cost and manager pills are neutral.** S25 colours stock and sector lines (green up, red down) and draws "same" lines grey, but draws no manager change or cost change. They are built grey so that a cost rise is not painted as good or bad; the owner may choose a colour.
4. **Hidden for lack of copy:** the sector change size (`delta_pct`), the "higher or lower is better" hint of each key number (`better`), the payload's `bands`, and the `idcw_growth_twin` sentence (NEW key `growthTwin`, section 4). None is built.
5. **`pool.flag: "not_ranked"`** has no wording; it shows nothing.


## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured from the S25 and S11 renders at 1440 px (largest boxes below; the page-level boxes are the whole drawings). What you build: S25's `m-card` "Fund report card" (in the drawing a right-hand column about 488 px wide; live it is full width of the tab), S25's bottom `m-card` "What changed this month" (full width), and the composed tile row. **Live layout is one column; the existing grid in `OverviewTab` already puts `--space-4` between blocks: add no margin of your own.**

- Card: background `--ui-elevated` (drawing `--a-elev`), border `--ui-border`, radius `--radius-lg` (drawing 18 px), padding `--space-4`.
- Header row: `h2` as in `FundFactsBand`; the sub-line (`reportSub`, `compare`) in the caption role, `--ui-text-muted`, aligned right.
- Report table: full width, three columns (label about 15 percent, description the free width, word right-aligned and `--type-body-medium-weight`); row dividers `--ui-divider`; cell padding `--space-2` and `--space-3`. Labels `--ui-text`, descriptions `--ui-text-muted`.
- Disclaimer row: caption role, `--ui-text-muted`; the button beside it in `--pos-text`; the row wraps on narrow widths.
- Key-number tiles (composed from S25's `m-tile`): a grid of five at 1024 px and wider, two columns below; tile background `--ui-card`, border `--ui-divider`, radius `--radius-md` (drawing 14 px), padding `--space-3`; label caption `--ui-text-muted`; value `--type-data-large-size` weight 600 in `--font-display`; placement sub-line caption `--ui-text-muted`.
- Pills (S25 `m-fchip`): radius `999px`, padding `--space-1` and `--space-2`, caption size, weight `--type-body-medium-weight`; `pos` and `neg` use `--pos-bg`/`--pos-text` and `--neg-bg`/`--neg-text`; neutral uses `--ui-card` and `--ui-text-muted`. Gap `--space-2`, wrapping.
- In simple words: body size, `--ui-text`; the lead-in bold; the objective and source lines in the caption role and `--ui-text-muted`.

Fonts could not load when the drawings were rendered; trust sizes, boxes and colours, not line breaks. Desktop only.


### S25 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-two | 175 | 244 | 1232 | 336 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tiles4 | 175 | 413 | 733 | 166 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 175 | 244 | 733 | 160 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card | 918 | 244 | 489 | 219 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-t | 934 | 281 | 700 | 149 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 175 | 590 | 1232 | 68 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-side | 33 | 59 | 132 | 635 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-tabs | 175 | 194 | 1232 | 38 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 16px |
| m-card nw | 918 | 473 | 489 | 66 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 499 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 838 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 604 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-note nw | 191 | 351 | 410 | 39 | 9.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 8px |
| m-tl | 182 | 201 | 600 | 24 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-note | 175 | 668 | 410 | 27 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-tags | 221 | 160 | 453 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 258 | 701 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tile | 281 | 413 | 98 | 85 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 493 | 413 | 98 | 85 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 704 | 413 | 98 | 85 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 175 | 413 | 98 | 85 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 387 | 413 | 98 | 85 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 599 | 413 | 98 | 85 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |

### S11 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-two | 175 | 244 | 1232 | 283 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 918 | 244 | 489 | 219 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-t | 934 | 281 | 700 | 149 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 175 | 244 | 733 | 133 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-tiles4 | 175 | 410 | 733 | 116 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 175 | 536 | 1232 | 68 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-side | 33 | 59 | 132 | 571 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-tabs | 175 | 194 | 1232 | 38 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 16px |
| m-disc | 18 | 838 | 518 | 56 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 550 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 346 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tl | 182 | 201 | 600 | 24 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 258 | 701 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tags | 221 | 160 | 300 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 934 | 258 | 457 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 251 | 17 | 335 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 69 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| m-tile | 281 | 410 | 98 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 493 | 410 | 98 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 704 | 410 | 98 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 175 | 410 | 98 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 387 | 410 | 98 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 599 | 410 | 98 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |

## 9. Accessibility and keyboard

Every control is a real button or link with a visible label; focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. A section whose data is `unavailable` or failed renders its own sentence or the shared `SectionState`, never an empty box. Colour is never the only carrier of meaning: every signed or directional figure carries its sign or arrow in its text, and any element you give a `data-tone` attribute must contain one of `+ - − ▲ ▼ = ≠` in its text (the tests check it). A dash is real text (`—`), not an empty cell. A chart is a `figure` with exactly one `role="img"` element that has the accessible name named in section 5 and a `figcaption` with the caption copy. Specific to this card: the report table is a real `table` with `th scope="row"`; the disclosure button is a real `button` with `aria-expanded` and `aria-controls`; the pills are plain text elements (not links); a block that renders nothing leaves no empty landmark behind.

## 10. Red tests and fixtures

Red tests (Codex, handoff H4-RT1, **merged on `batch/x4`**; read-only for you): `components/ReportCard.test.tsx` (16 cases), `components/ContextNumber.test.tsx` (6), `components/WhatChangedStrip.test.tsx` (10), `components/InSimpleWords.test.tsx` (5), and cases M1 and M2 of `ExploreFundPage.x4rt1.mount.test.tsx`; fixture tests `fixtures/x4Rt1Fixtures.test.ts` and the copy tests `exploreCopy.test.ts` already pass. Fixtures (read-only): `fixtures/overview_report_ready.json`, `fixtures/overview.json`.

Named proofs: six tags in payload order with labels; each tag sentence with the filled figure (the cost sentence uses 100 minus the level percentile); manager tenure keeps its decimal; a missing tag has no word and no `%`; every missing reason has its sentence; the small-peer line only when the pool flag says so; the disclosure is closed by default and opens with the filled body; nothing renders before the report is computed; the undersized pool shows its sentence and no tag; neutral words (none of best, worst, buy, sell, avoid, recommend, good, bad in the visible card text); no rank or score text and no `ex-score-` element; every `data-tone` element carries a sign or arrow; five context items with formatted values and the two placement forms; nothing for an unavailable context; the strip's month comparison, the six line texts, singular counts, the manager sentences in order, cost up and down, the no-previous-month sentence, nothing before it is computed, fact lines without months, every line starting with a sign or arrow; the simple-words sentences, one sentence alone, nothing when both are missing, no advice words; mount M1 (the three blocks inside `#ex-fund-panel-overview`, the key numbers after the report card and before every other section) and M2 (with `overview.json` none of the three exists and "Fund at a glance" still shows).

**In your branch only M1 and M2 can pass.** M3 and M4 of the same mount file need the Performance and Expenses cards (X4-19, X4-22) and stay red here; the red tests of the other X4 cards (risk, holdings, news, score and so on) are on your branch too and fail because their components do not exist: ignore them, never fix them. The existing `components/OverviewTab.test.tsx` (three cases) and `ExploreFundPage.test.tsx` must stay green after your mount edit.


## 11. Allowed and forbidden files

Allowed to create (under `frontend/src/features/explore/components/`): `ReportCard.tsx`, `ContextNumber.tsx`, `WhatChangedStrip.tsx`, `InSimpleWords.tsx`. Allowed to edit: `frontend/src/features/explore/components/OverviewTab.tsx` (the mount only, section 5: three imports and three elements). Allowed: only the files named in this section. Forbidden: everything else, in particular **every red-test file and every `*.props.ts` contract** (`components/ReportCard.test.tsx`, `ContextNumber.test.tsx`, `WhatChangedStrip.test.tsx`, `InSimpleWords.test.tsx`, `ExploreFundPage.x4rt1.mount.test.tsx`, `fixtures/**`, `exploreCopy.test.ts`, the four `*.props.ts` files, `components/OverviewTab.props.ts` and `OverviewTab.test.tsx`), `exploreCopy.ts`, `types.ts`, `api.ts`, `exploreFormat.ts`, `exploreTerms.ts`, `fundTabs.ts`, `components/SortableTable.tsx`, `ExploreFundPage.tsx` (this card does not touch it), `components/FundFactsBand.tsx`, `components/FundHeader.tsx`, `components/MonthPicker.tsx` (import `monthLabel` only), `frontend/src/shell/**`, `frontend/src/features/individual-fund/**` (import only), every other card's component, `backend/**`, and any existing screen. A string, type, helper or file you need and cannot find is reported, not added; a file you need outside the list is reported, not edited.

## 12. Commands

Only these, in the lane `ag-explore-x4-overview`: `wave-fe-check.sh ag-explore-x4-overview test src/features/explore/components/ReportCard.test.tsx src/features/explore/components/ContextNumber.test.tsx src/features/explore/components/WhatChangedStrip.test.tsx src/features/explore/components/InSimpleWords.test.tsx src/features/explore/components/OverviewTab.test.tsx src/features/explore/ExploreFundPage.x4rt1.mount.test.tsx src/features/explore/ExploreFundPage.test.tsx` (first run it before you write code to show the red tests; expected at the end: green except mount cases M3 and M4); `wave-fe-check.sh ag-explore-x4-overview types` (the only errors allowed are TS2307 "cannot find module" in test files of **other** cards; none in your files); `wave-fe-check.sh ag-explore-x4-overview lint src/features/explore/components/ReportCard.tsx src/features/explore/components/ContextNumber.tsx src/features/explore/components/WhatChangedStrip.tsx src/features/explore/components/InSimpleWords.tsx src/features/explore/components/OverviewTab.tsx`; and `wave-fe-check.sh ag-explore-x4-overview build` at the end. Do not run the whole `src/features/explore` folder: your branch holds the other cards' red tests. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X4-16
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x4-overview (branch ag/x4-overview, cut from batch/x4). Read this packet top to bottom, then the red tests listed in section 10 (they are already on your branch; never edit them or any *.props.ts file). Show the tests failing, build only the allowed files until they pass (ReportCard.tsx, ContextNumber.tsx, WhatChangedStrip.tsx, InSimpleWords.tsx, and in OverviewTab.tsx only the mount in section 5; never touch ExploreFundPage.tsx or fundTabs.ts, and do not mount InSimpleWords), run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. Build only the regions named in section 3; the mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only (map every value through token-map.md). Every visible string comes from exploreCopy.ts by key (exploreOverviewExtrasCopy and exploreCopy.fund): never type a string literal into a component; a string with no key is left out and reported. Render the disclosure body only when it is open, keep the disclaimer sentence alone in its own element, and render nothing (return null) where section 5 says so.
```

## Appendix A. Reference markup (verbatim, light)

### S25 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; Flexi Cap &rsaquo; <b>Meridian Flexi Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">ME</i><div><h1 style="font-size:16px">Meridian Flexi Cap Fund</h1><div class="m-tags"><span class="m-pill">Direct</span><span class="m-pill">Growth</span><span class="m-pill">Flexi Cap</span><span class="m-pill">Meridian Mutual Fund</span><span class="m-pill nw" style="background:var(--a-posbg);color:var(--a-postext)">&#10003; You already hold this fund</span></div></div></div><div style="display:flex;gap:6px"><span class="m-btn ol nw">&#9733; In watchlist</span><span class="m-btn ol">+ Compare (1 of 3)</span><span class="m-btn ol nw">&#9998; Note</span></div></div><div class="m-tabs"><div class="m-tl"><span class="m-tp on">Overview</span><span class="m-tp">Portfolio</span><span class="m-tp">Performance</span><span class="m-tp">Risk</span><span class="m-tp">AUM &amp; Flows</span><span class="m-tp">Fund Manager</span><span class="m-tp">Expenses</span><span class="m-tp">News</span><span class="m-tp">Scheme Details</span></div></div>
<div class="m-two" style="grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);margin-bottom:10px"><div>
<div class="m-card"><div class="m-ch"><h3>Fund at a glance</h3><span class="m-sub">as of 20 Nov 2026</span></div>
<div style="display:flex;gap:14px;align-items:baseline"><div style="font:700 24px 'DM Sans'">&#8377;84.21</div><b class="m-pos" style="font-size:11px">&#9650; 0.84% today</b><span class="m-note">NAV <span class="m-ico" title="info">i</span></span></div>
<p style="font-size:10.5px;margin:6px 0"><b>In simple words.</b> Invests in companies of any size across India, with no fixed split between large, mid and small. Its returns move with the stock market, so values can fall a lot in some years.</p>
<p class="m-note nw" style="background:var(--a-card);padding:6px 8px;border-radius:8px">&#9432; A NAV of &#8377;84 isn&rsquo;t cheaper or dearer than one of &#8377;840: it is just the price of one unit. Compare returns, not NAVs.</p></div>
<div class="m-tiles4" style="margin-top:8px"><div class="m-tile"><small>Fund size</small><b>&#8377;98,120 Cr</b><small>Oct 2026</small></div><div class="m-tile"><small>Expense ratio</small><b>0.63%</b><small>Direct plan</small></div><div class="m-tile"><small>Category rank</small><b>1 of 44</b><small>3Y return</small></div><div class="m-tile"><small>Riskometer</small><b>Very High</b><small>Oct 2026</small></div><div class="m-tile"><small>52W high / low</small><b>88.9 / 71.4</b><small>5% below high</small></div><div class="m-tile"><small>Min SIP</small><b>&#8377;100</b><small>Lumpsum &#8377;500</small></div><div class="m-tile nw"><small>&#8377;5,000 a month since launch</small><b class="m-pos">&#8377;22.6 L</b><small>invested &#8377;8.3 L &middot; open calculator</small></div><div class="m-tile"><small>Benchmark</small><b>Nifty 500 TRI</b><small>beats it by 3.1% (3Y)</small></div></div></div>
<div><div class="m-card"><div class="m-ch"><h3>Fund report card</h3><span class="m-sub">vs similar funds</span></div><table class="m-t">
<tr><td>Returns</td><td>Better than 82% of flexi cap funds (3Y)</td><td class="r"><b>Above avg</b></td></tr><tr><td>Consistency</td><td>Beat its benchmark in 7 of 10 rolling 3Y periods</td><td class="r"><b>High</b></td></tr><tr><td>Risk</td><td>Very High on the SEBI riskometer</td><td class="r"><b>Very High</b></td></tr><tr><td>Cost</td><td>Cheaper than 61% of similar funds</td><td class="r"><b>Average</b></td></tr><tr><td>Fund size</td><td>Among the largest in its category</td><td class="r"><b>Large</b></td></tr><tr><td>Manager</td><td>Managing this fund for 7 years</td><td class="r"><b>7 yrs</b></td></tr></table>
<p class="m-note" style="margin-top:6px">Neutral descriptions from comparison with similar funds, not advice. <a style="color:var(--a-postext);font-weight:700">How tags are set</a></p></div>
<div class="m-card nw" style="margin-top:8px"><div class="m-ch"><h3>Fit with your portfolio</h3><span class="m-sub">Family Combined</span></div><p style="font-size:10.5px;margin:0">You already hold this fund (Rahul, Priya). <b>18%</b> of its stocks overlap with the rest of your funds.</p></div></div></div>
<div class="m-card"><div class="m-ch"><h3>What changed this month</h3><span class="m-sub">Oct 2026 vs Sep 2026</span></div><div style="display:flex;gap:6px;flex-wrap:wrap"><span class="m-fchip">+ 3 new stocks</span><span class="m-fchip" style="background:var(--a-negbg);color:var(--a-negtext)">&minus; 2 stocks exited</span><span class="m-fchip">&#9650; Banking exposure up</span><span class="m-fchip" style="background:var(--a-negbg);color:var(--a-negtext)">&#9660; IT exposure down</span><span class="m-fchip" style="background:var(--a-card);color:var(--a-mut)">= Same fund manager</span><span class="m-fchip" style="background:var(--a-card);color:var(--a-mut)">= Expense ratio unchanged</span></div></div>
<p class="m-note" style="margin-top:8px">Every tab follows the same order: the plain answer first, then charts, then full tables behind &ldquo;Show all&rdquo;. No Simple/Detailed switch.</p></div></div></div></div></div><p class="m-disc">Fund names and prices are made up. In the app each fund house shows its official logo. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p>
```

### S11 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; Flexi Cap &rsaquo; <b>Meridian Flexi Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">ME</i><div><h1 style="font-size:16px">Meridian Flexi Cap Fund</h1><div class="m-tags"><span class="m-pill">Direct</span><span class="m-pill">Growth</span><span class="m-pill">Flexi Cap</span><span class="m-pill">Meridian Mutual Fund</span></div></div></div><div style="display:flex;gap:6px"><span class="m-btn ol">&#9734; Add to watchlist</span><span class="m-btn ol">+ Add to compare</span></div></div><div class="m-tabs"><div class="m-tl"><span class="m-tp on">Overview</span><span class="m-tp">Portfolio</span><span class="m-tp">Performance</span><span class="m-tp">Risk</span><span class="m-tp">AUM &amp; Flows</span><span class="m-tp">Fund Manager</span><span class="m-tp">Expenses</span><span class="m-tp">News</span><span class="m-tp">Scheme Details</span></div><span class="m-seg"><span class="on">Simple</span><span>Detailed</span></span></div><div class="m-two" style="grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);margin-bottom:10px"><div><div class="m-card" ><div class="m-ch"><h3>Fund at a glance</h3><span class="m-sub">as of 20 Nov 2026</span></div><div style="display:flex;gap:14px;align-items:baseline"><div style="font:700 24px 'DM Sans'">&#8377;84.21</div><b class="m-pos" style="font-size:11px">&#9650; 0.84% today</b><span class="m-note">NAV as of 20 Nov 2026</span></div><p style="font-size:10.5px;margin:6px 0"><b>In simple words.</b> Invests in companies of any size across India, with no fixed split between large, mid and small. The scheme&rsquo;s own product label says it seeks long-term capital growth.</p><p class="m-note">Source: scheme documents, product label. Not a suggestion of who should invest.</p></div><i class="mn">1</i><div class="m-tiles4" style="margin-top:8px"><div class="m-tile"><small>Fund size</small><b class="">&#8377;98,120 Cr</b><small>Sep 2026 average</small></div><div class="m-tile"><small>Expense ratio</small><b class="">0.63%</b><small>Direct plan</small></div><div class="m-tile"><small>Category rank</small><b class="">1 of 44</b><small>3Y return</small></div><div class="m-tile"><small>Riskometer</small><b class="">High</b><small>Oct 2026</small></div><div class="m-tile"><small>52W high / low</small><b class="">88.9 / 71.4</b><small>NAV</small></div><div class="m-tile"><small>Min SIP</small><b class="">&#8377;100</b><small>Lumpsum &#8377;500</small></div><div class="m-tile"><small>Inception</small><b class="">01 Jan 2013</b><small></small></div><div class="m-tile"><small>Benchmark</small><b class="">Nifty 500 TRI</b><small></small></div></div></div><div><div class="m-card" ><div class="m-ch"><h3>Fund report card</h3><span class="m-sub">vs similar funds</span></div><table class="m-t"><tr><td>Returns</td><td>Above category average (3Y)</td><td class="r"><b>Above avg</b></td></tr><tr><td>Consistency</td><td>Beat benchmark in 7 of 10 rolling 3Y windows</td><td class="r"><b>High</b></td></tr><tr><td>Risk</td><td>High on the SEBI riskometer</td><td class="r"><b>High</b></td></tr><tr><td>Cost</td><td>Close to the category average</td><td class="r"><b>Average</b></td></tr><tr><td>Fund size</td><td>Above the category median</td><td class="r"><b>Large</b></td></tr><tr><td>Manager</td><td>Managing this fund for 7 years</td><td class="r"><b>7 yrs</b></td></tr></table><p class="m-note" style="margin-top:6px">Neutral descriptions from comparison with similar funds. Not advice. <a style="color:var(--a-postext);font-weight:700">How tags are set</a></p></div><i class="mn">2</i></div></div><div class="m-card" ><div class="m-ch"><h3>What changed this month</h3><span class="m-sub">Oct 2026 vs Sep 2026</span></div><div style="display:flex;gap:6px;flex-wrap:wrap"><span class="m-fchip">+ 3 new stocks</span><span class="m-fchip" style="background:var(--a-negbg);color:var(--a-negtext)">&minus; 2 stocks exited</span><span class="m-fchip">Banking exposure up</span><span class="m-fchip" style="background:var(--a-negbg);color:var(--a-negtext)">IT exposure down</span><span class="m-fchip" style="background:var(--a-card);color:var(--a-mut)">Same fund manager</span><span class="m-fchip" style="background:var(--a-card);color:var(--a-mut)">Expense ratio unchanged</span></div></div><i class="mn">3</i></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo (existing SchemeLogo) instead of these initials; the logos cannot be used in this document. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p><ol><li>Tab strip and view switch. Nine tabs from the brief. Simple (default) shows this page; Detailed adds every table and ratio. Each tab appears when its data is ready (Q17).</li><li>Fund at a glance. Price, size, cost, rank, riskometer, 52-week range, minimum SIP, inception and benchmark. A figure we do not have shows &ldquo;Data unavailable&rdquo;. The one-line summary comes from a per-category template and the scheme&rsquo;s own product label (Q22).</li><li>Report card and change strip. Six neutral tags set by percentile bands against similar funds; chips from the monthly holdings and manager data.</li></ol>
```
