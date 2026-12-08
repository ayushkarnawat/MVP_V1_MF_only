# Antigravity packet X4-17: Holdings tracker (Portfolio tab): stock holdings, month picker and monthly change tracker (S12; S23 month picker; S8 d)

**READY** (8 Dec 2026). Red tests, props contracts and the three copy objects are merged on `batch/x4` (handoff H4-RT2 `Docs/orchestration/2026-12-08-explore-h4-rt2-holdings-sectors-aum-tests-handoff.md`, commit `4bee4985`, merge `312098ae`), the owner approved every NEW string on 8 Dec (`decisions.md`, "8 Dec 2026 (owner: recommendations accepted for all)"), and the owner's open questions are decided in the handoff's "Decisions already made" and copied below. **No composed screen:** every region is drawn in the mockups named in section 2. Send it in parallel with X4-18 and X4-21; **two of the three mount proofs cannot go green in this lane alone** (section 10), which is expected. Nothing else blocks it.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x4-holdings`. Branch: `ag/x4-holdings`. New folder and project. Cut from `batch/x4 (H4-RT2 red tests merged there, 312098ae)`.

## 1. Status and parent
Plan card X4-17 (`Docs/superpowers/plans/2026-12-07-explore-x4-research-depth-plan.md`, "Antigravity packet cards"), test id prefix `ex-track-`. Backend merged on `batch/x4`: X4-4, `GET /explore/funds/{id}/months` and `GET /explore/funds/{id}/holdings-changes?month=` (`backend/app/api/explore_holdings_changes.py`, `backend/app/services/explore/holdings_changes.py`; goldens `holdings_months.json` and `holdings_changes.json`). Foundation (X4-15, merged): `getHoldingsMonths(schemeId, signal?)`, `getHoldingsChanges(schemeId, month?, signal?)`, the types `HoldingsMonths`, `HoldingsChanges`, `HoldingChangeRow`, `HoldingsUnavailable`, `MonthRef`, the schemas `holdingsMonthsSchema` and `holdingsChangesSchema`, the fixtures `fixtures/holdings_months.json` and `fixtures/holdings_changes.json`, the formatters `formatPoints` and `formatCompactCount` in `exploreFormat.ts`, `components/MonthPicker.tsx` (`MonthPicker`, `monthLabel`), and the copy objects `exploreHoldingsTrackerCopy` and `exploreMonthPickerCopy`. Sibling cards in the same tab: X4-18 (allocation and sectors, the card below this one) and, in the AUM tab, X4-21. **Out of this card (packet standard):** from S23 everything except the month picker (the compare tray, the watchlist star, `Download PDF report` and `Ask about this fund` are other cards or out of the release); the S12 numbered notes; making the Portfolio tab visible (`fundTabs.ts` is Claude's flip).

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S12 | 1 | `Docs/orchestration/explore-mockups/S12/01-portfolio-tab-stock-holdings-and-monthly-cha.html` | `Docs/orchestration/explore-mockups/S12/01-portfolio-tab-stock-holdings-and-monthly-cha.png` | `Docs/orchestration/explore-mockups/S12/01-portfolio-tab-stock-holdings-and-monthly-cha.tree.json` |
| S23 | 1 | `Docs/orchestration/explore-mockups/S23/01-watchlist-compare-tray-month-picker-report-a.html` | `Docs/orchestration/explore-mockups/S23/01-watchlist-compare-tray-month-picker-report-a.png` | `Docs/orchestration/explore-mockups/S23/01-watchlist-compare-tray-month-picker-report-a.tree.json` |
| S8 | 4 | `Docs/orchestration/explore-mockups/S8/04-d-a-section-that-cannot-load.html` | `Docs/orchestration/explore-mockups/S8/04-d-a-section-that-cannot-load.png` | `Docs/orchestration/explore-mockups/S8/04-d-a-section-that-cannot-load.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: no route of its own: a card inside the Portfolio tab (`#ex-fund-panel-portfolio`) of `/explore/funds/:schemeId`, **above** the allocation card of X4-18. The tab is hidden in the live app until Claude flips `ready` at integration. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY: **S12 state 1, everything below the tab bar:** (a) one row above the card: the **change-count chips** on the left (`New 3`, `Exited 2`, `Increased 14`, `Decreased 11`, `Unchanged 32`) and the **month control** on the right; (b) one card titled `Stock holdings` with the sub-line `disclosure as of 31 Oct 2026` and a seven-column table (`Stock`, `Sector`, `Weight`, `Prev.`, `Change`, `Shares`, `Status`) whose last column is a coloured status badge; (c) under the card, **four summary tiles** (`Top 5 weight`, `Top 10 weight`, `Number of stocks`, `Biggest increase` with the stock name and `+2.05 pts` under it). **S23, ONLY the month picker:** the drawing's `Month: Oct 2026 ▾` control is the picker; it is built by the existing `MonthPicker` (a labelled native select), not redrawn. **S8 state 4 ("a section that cannot load"):** the card's state when the fund has no holdings at all: the title, the bold line `Holdings not available yet` and the grey sentence under it (`SectionUnavailable`).

**Composed from the tests, no drawing (owner-approved NEW wording, 8 Dec):** the comparison line next to the month control (`vs Sep 2026`), the `History from {month}` line, the `From our stored history of past disclosures.` line, the visible `Big move` word on highlighted rows, the `Show all {n} stocks` button, and the plain sentences for a month we do not hold, a fund with no stocks and a first month with nothing to compare. **Not built (the drawing has them, the data or the owner decision says no):** see "Open points" at the end of section 6.

**Named differences, decided:** the mockup's single pill `Month: Oct 2026 vs Sep 2026 ▾` is two parts in the app: `MonthPicker` (label `Month` and a select) and the separate line `ex-track-compare`; the formatter prints a negative with a hyphen-minus (`-0.75`) where the drawing uses a true minus sign (`−0.75`); numbers, names (`Sample Bank Ltd`) and dates in the drawing are illustrative and come from the API; a highlighted row gets the visible words `Big move` (S12 draws no marker; colour may not carry it alone).

### S12 state 1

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
New 3
Exited 2
Increased 14
Decreased 11
Unchanged 32
Month: Oct 2026 vs Sep 2026 ▾
1
Stock holdings
disclosure as of 31 Oct 2026
Stock
Sector
Weight
Prev.
Change
Shares
Status
Sample Bank Ltd
Banking
8.42%
7.90%
+0.52
1.21 Cr
▲ Added
Example Software Ltd
IT
6.10%
6.85%
−0.75
84.2 L
▼ Trimmed
Demo Motors Ltd
Auto
2.05%
—
+2.05
22.6 L
New
Sample Foods Ltd
FMCG
3.30%
3.28%
+0.02
40.1 L
No change
Sample Metals Ltd
Metals
—
1.40%
−1.40
—
Exited
Sample Pharma Ltd
Healthcare
4.76%
4.10%
+0.66
55.0 L
▲ Added
2
Top 5 weight
29.8%
Top 10 weight
47.1%
Number of stocks
62
Biggest increase
Demo Motors Ltd
+2.05 pts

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
span.m-tp |
span.m-tp.on |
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
div.m-cap2 | display:flex; justify-content:space-between; align-items:center; margin-bottom:8px
div | display:flex; gap:6px
span.m-fchip |
span.m-fchip | background:var(--a-negbg); color:var(--a-negtext)
span.m-fchip |
span.m-fchip | background:var(--a-negbg); color:var(--a-negtext)
span.m-fchip | background:var(--a-card); color:var(--a-mut)
span.m-sel |
i.mn |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div.m-tw |
table.m-t |
tr |
th |
th |
th.r |
th.r |
th.r |
th.r |
th.r |
tr |
td |
td |
td.r |
td.r |
td.r |
b.m-pos |
td.r |
td.r |
span.m-fchip |
tr |
td |
td |
td.r |
td.r |
td.r |
b.m-neg |
td.r |
td.r |
span.m-fchip | background:var(--a-negbg); color:var(--a-negtext)
tr |
td |
td |
td.r |
td.r |
td.r |
b.m-pos |
td.r |
td.r |
span.m-fchip |
tr |
td |
td |
td.r |
td.r |
td.r |
td.r |
td.r |
span.m-fchip | background:var(--a-card); color:var(--a-mut)
tr |
td |
td |
td.r |
td.r |
td.r |
b.m-neg |
td.r |
td.r |
span.m-fchip | background:var(--a-negbg); color:var(--a-negtext)
tr |
td |
td |
td.r |
td.r |
td.r |
b.m-pos |
td.r |
td.r |
span.m-fchip |
i.mn |
div.m-tiles4 | margin-top:8px
div.m-tile |
small |
b |
div.m-tile |
small |
b |
div.m-tile |
small |
b |
div.m-tile |
small |
b |
small |

Notes:
1. Month picker and change counts. Any month we have a disclosure for. Green is added or increased, red is exited or decreased, grey is no change, always with a sign or arrow as well.
2. Table. Weight, previous month, change, shares, status. Click a stock for its detail and for which funds hold it (E10). Holdings history is capped at 6 months today; the brief needs more (Q18).
```

### S23 state 1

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
Compare tray
3 of 5
Meridian Flexi Cap ×
Harbor Flexi Cap ×
Cedar Flexi Cap ×
Compare side by side →
1
Watchlist and report
★ In your watchlist
↓ Download PDF report
Month: Oct 2026 ▾
The report carries the standard risk disclaimer, the date of every figure and the same numbers as the page.
2
Ask about this fund
facts only, with sources
Has small-cap exposure increased?
WHAT THE DATA SHOWS
Small cap rose from 10% (May) to 14% (Oct 2026). Source: monthly portfolios, as of 31 Oct 2026.
HOW TO READ IT
A larger share in smaller companies can make the fund’s price move more. Not a suggestion.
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
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div | display:flex; gap:6px; flex-wrap:wrap
span.m-pill.on |
span.m-pill.on |
span.m-pill.on |
span.m-btn |
i.mn |
div.m-two | grid-template-columns:1fr 1fr; margin-top:10px
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div | display:flex; gap:6px; flex-wrap:wrap
span.m-btn.ol |
span.m-btn.ol |
span.m-sel |
p.m-note | margin-top:6px
i.mn |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div.m-in | margin-bottom:6px
div.m-warn | background:var(--a-posbg); color:var(--a-ink)
b | font-size:9px; color:var(--a-postext)
b | font-size:9px; color:var(--a-mut)
i.mn |

Notes:
1. Compare tray. The brief asks for up to five funds; the app’s only compare today takes two and is an overlap view (Q25).
2. Watchlist is the first user-owned data Explore would store (Q23); the PDF has no existing generator; the month picker needs history (Q18).
3. Ask about this fund. No assistant exists today. Answers split fact from interpretation as the brief asks, and need legal review before launch (section 15).
```

### S8 state 4

```text
Strings:
Top 10 holdings
Holdings not available yet
This fund house’s holdings file is not available to us yet. Other sections on this page are not affected.

Elements:
div.m-wrap |
div.m-app.h300 |
div.m-card |
div.m-ch |
h3 |
div | text-align:center; padding:12px 8px
b |
p.m-note | margin-top:4px

Notes:
```

## 4. Every string, verbatim

All strings by key in `exploreCopy.ts` (read-only for you). The numbers, names and dates in the mockup are illustrative: they come from the API, never from copy. A string the mockup shows that has no key is reported under "strings flagged NEW" and left out of the code. H4-RT2 added every key below, each pinned by an exact-match test, in the exported object `exploreHoldingsTrackerCopy` at the end of `exploreCopy.ts` (not a namespace of `exploreCopy`); the owner approved all NEW wording on 8 Dec.

**Mockup strings (S12), by key:** `tableTitle` "Stock holdings"; `asOf` "disclosure as of {date}"; `columns` `{ stock: "Stock", sector: "Sector", weight: "Weight", previous: "Prev.", change: "Change", shares: "Shares", status: "Status" }`; `countLabels` `new` "New {n}", `exited` "Exited {n}", `increased` "Increased {n}", `decreased` "Decreased {n}", `unchanged` "Unchanged {n}"; `compare` "vs {previous}"; `badge.increased` "▲ Added", `badge.decreased` "▼ Trimmed", `badge.new` "New", `badge.unchanged` "No change", `badge.exited` "Exited"; `summary` `top5` "Top 5 weight", `top10` "Top 10 weight", `count` "Number of stocks", `biggest` "Biggest increase"; `biggestDelta` "{delta} pts". From S23: the control label `exploreMonthPickerCopy.label` "Month" (inside `MonthPicker`). From S8 d: `exploreCopy.states.holdingsUnavailable` "Holdings not available yet" and `exploreCopy.states.sectionUnavailable` (the grey sentence).

**NEW keys already in `exploreHoldingsTrackerCopy` (read the file for the exact text):** `compareGap`, `historyFrom`, `historySource`, `countLabels.renamed`, `noComparison`, `badge.renamed`, `badge.demerger`, `badge.no_comparison`, `badgeRenamed` "Renamed, was {was}", `bigMove` "Big move", `showAll` "Show all {n} stocks", `monthNotHeld`, `notHeldReasons` (`before_history_start`, `not_disclosed`), `noEquity`. The month picker's `notHeld(month, reason)` sentence is `exploreMonthPickerCopy.notHeld` (used by `MonthPicker` itself and inside `monthNotHeld`).

**Formatters (never hand-format a figure):** weight and previous `formatPercent(v, { digits: 2 })` from `@/lib/format`; change `formatPoints(v, { digits: 2 })`; shares `formatCompactCount(v)`; top-5 and top-10 `formatPercent(v, { digits: 1 })`; the delta `formatPoints(v, { digits: 2 })`; dates `formatDate`; months `monthLabel` from `./MonthPicker`. A null figure is `—` (the formatters return it); never `0`.

**Copy-key requests: none.** The `SectionState` label is `exploreHoldingsTrackerCopy.tableTitle`; the unavailable card's title is the same key.

## 5. DOM, test ids, buttons, roles

**Files** (under `frontend/src/features/explore/`): new `components/HoldingsTracker.tsx` (named export `HoldingsTracker`, props exactly `HoldingsTrackerProps` from the read-only `components/HoldingsTracker.props.ts`: `{ schemeId: string }`); new `components/ChangeBadge.tsx` (named export `ChangeBadge`, props exactly `ChangeBadgeProps` from `components/ChangeBadge.props.ts`: `{ kind: HoldingChangeRow["kind"]; wasName: string | null }`). Edit `ExploreFundPage.tsx` for the mount only (below).

**How the data reaches the card.** The card fetches by itself: it calls the `api.ts` function named in section 5 directly (never through `useExploreSection`, never `fetch`), with its own `AbortController` per `schemeId`; a new `schemeId` aborts the old call and refetches; an aborted call is never shown as a failure; Retry calls again. The tests spy on the `api` module (`vi.spyOn(api, "<name>")`), so import the function by name from `../api` and call it as `<name>(...)`. **Loading and failure** use the shared `SectionState` (`@/features/individual-fund/components/SectionState`, import only) wrapped in an element that carries the card's `-loading` or `-error` test id, inside the card root, so a sibling element on the page is never affected; failure shows a button named `Retry` (it is `SectionState`'s own). **Colour is never the only cue.** Set a `data-tone` attribute (`pos`, `neg`) **only** on an element whose own text contains one of `+ - ▲ ▼ = ≠` (the closing test of each card fails otherwise); choose the tone from the **displayed** text (a value that rounds to `0` or `0.0` is neutral and gets no `data-tone`). Words such as New, Exited, No change and a dash carry no `data-tone`: colour them from the element's `data-kind` instead. **No score and no rank** anywhere in the card (no text matching `rank` or `score`, no `ex-score-` element).

**Data flow (HoldingsTracker).** On mount, and again on Retry, start **both** calls together: `getHoldingsMonths(schemeId, signal)` and `getHoldingsChanges(schemeId, undefined, signal)` (the latest month: `month` is `undefined`, not a string). The chosen month starts as `months.latest_month` and is the value of the picker. Choosing a month in `MonthPicker` (`onChange`) calls `getHoldingsChanges(schemeId, month, signal)` and shows the skeleton in the table region only while it runs; the picker and the count row stay. A disabled month cannot be chosen, so no call is made for one. While either call of the first load is pending show `ex-track-loading`; if either call rejects show `ex-track-error` (Retry starts both calls again). If only a later month-change call rejects, show `ex-track-error` in the table region and let Retry repeat that month's call only (decision, not tested).

**Payload (`HoldingsMonths`, `HoldingsChanges`; goldens `holdings_months.json`, `holdings_changes.json`; field names are the wire names):** months: `latest_month, history_from, held_count, months[] { month, held, source, reason }` (newest first, 36 entries). Changes: `month, source ("main" | "history"), disclosure_as_of, comparison { previous_month, gap_months } | null, thresholds, counts { new, exited, increased, decreased, renamed, unchanged } (each number | null), summary { stock_count, top5_weight, top10_weight, biggest_increase { name, delta } | null }, rows[] { key, isin, name, sector, weight, previous, change, shares, kind, highlighted, was_name }`. Unavailable: `{ status: "unavailable", reason: "no_holdings" | "before_history_start" | "not_disclosed" | "no_equity_holdings", month? }`. A field this packet names that is missing from the payload: stop and report.

**Root and parts (test ids):** root `ex-track-card` (rendered in every state, holds the loading, error and unavailable regions too). Count row: `ex-track-count` per chip, `data-kind` = the count's key; chips in the order new, exited, increased, decreased, unchanged, then renamed **only when it is above zero**; a chip is rendered only for a count that is not `null`; chip text exactly `countLabels[key]` with `{n}`. The month control: `<MonthPicker months={months.months} value={chosen} onChange={...} />` (it brings `ex-month-picker`); next to it `ex-track-compare`: `compare` with `{previous}` = `monthLabel(comparison.previous_month)` when `gap_months` is 0, `compareGap` when it is above 0; **absent** when `comparison` is `null`, and then `ex-track-no-comparison` shows `noComparison` instead. `ex-track-history-from` (`historyFrom` with `monthLabel(months.history_from)`) is shown when at least one entry of `months.months` has `reason: "before_history_start"` (decision: that is what "short stored history" means), otherwise absent. `ex-track-source` (`historySource`) only when `source === "history"`; nothing for `main`.

**The card of the table:** an `h3` with exactly `tableTitle` (one element, nothing else in it), the sub-line `ex-track-asof` (`asOf` with `{date}` = `formatDate(disclosure_as_of)`), then a real `table` `ex-track-table` with one `th scope="col"` per key of `columns`, **in that order and with exactly that text and nothing else in the header cells** (no sort buttons, no icons; the table is not sortable). One `tr` per row, `data-testid="ex-track-row"`, `data-kind` = the row's `kind`, `data-highlighted="true"` **only** when `highlighted` (omit the attribute otherwise). **All seven cells of a body row are plain `td`** (the tests read them as `role="cell"` by index: do not use `th` for the stock name). Cell 1 stock name (`name`; the visible words `Big move`, `bigMove`, as `ex-track-big-move`, sit in this cell under the name, only in a highlighted row); cell 2 `sector` (cell text exactly the sector); cell 3 weight; cell 4 previous; cell 5 change; cell 6 shares; cell 7 `<ChangeBadge kind={row.kind} wasName={row.was_name} />`. Rows keep the API's order; no sorting, no grouping. Only the first 10 rows are rendered; when there are more, a button `ex-track-show-all` below the table named exactly `showAll` with `{n}` = the total number of rows; pressing it renders all rows and removes the button.

**Summary:** four `ex-track-summary-item`, `data-key` `top5`, `top10`, `count`, `biggest`, in that order: the label from `summary[key]` and the value (`top5`, `top10` with one digit; `count` is `String(stock_count)`; `biggest` is the stock's `name` with `biggestDelta` under it, or **just `—` (no name, no delta)** when `biggest_increase` is `null`).

**ChangeBadge:** root element `ex-track-badge` with `data-kind` = `kind`; its text is **exactly** `badge[kind]` (so `▲ Added`, `▼ Trimmed`, `New`, `No change`, `Exited`, `Renamed`, `Demerger`, `Not compared`), except `renamed` with a non-null `wasName`, which reads `badgeRenamed` with `{was}`. Colours come from `kind`: increased and new on `--pos-bg` with `--pos-text`; decreased and exited on `--neg-bg` with `--neg-text`; unchanged, renamed, demerger and no_comparison on `--ui-card` with `--ui-text-muted`. `data-tone` only on `increased` (`pos`) and `decreased` (`neg`), whose text starts with the arrow.

**Unavailable states (all inside the card):** (a) months `unavailable` (any reason), or changes `unavailable` with reason `no_holdings`: `ex-track-unavailable` wraps `SectionUnavailable` (`./SectionUnavailable`, import only) with `title` = `tableTitle` (decision) and the default headline and sentence (`Holdings not available yet` plus the section sentence); **no picker, no table, no counts**. (b) changes `unavailable` with reason `no_equity_holdings`: `ex-track-unavailable` is a single paragraph whose text is **exactly** `noEquity`; the picker stays. (c) changes `unavailable` with reason `not_disclosed` or `before_history_start`: `ex-track-unavailable` is a single paragraph; with `month` in the payload its text is `monthNotHeld` with `{month}` = `exploreMonthPickerCopy.notHeld(monthLabel(month), reason)`; without `month` it is `notHeldReasons[reason]`; the picker stays and no table is rendered.

**The mount (this card, `ExploreFundPage.tsx`).** In the tab-panel loop add one block: the panel whose `tab.key` is `"portfolio"` renders `<HoldingsTracker schemeId={schemeId} />` (one import and one line; `schemeId` already exists in the component). The mount test requires it to come **before** X4-18's card in `#ex-fund-panel-portfolio`; X4-18 adds its block after this one. Do not edit `fundTabs.ts`, the Overview branch, the tab bar or `READY_TABS`. **Parallel edits of `ExploreFundPage.tsx`:** other X4 cards (RT1, RT3, RT4 groups) add their own one-line blocks to the same tab-panel loop. Add only your own block, as a separate sibling line, and touch nothing else in the file; Claude resolves the textual merge conflicts in the integration step.

## 6. States table

| State | Trigger (test input) | What shows | Reference |
|---|---|---|---|
| ready, default | goldens `holdings_months.json` (36 months, 4 held) and `holdings_changes.json` (6 rows plus one exited) | count chips, picker on `2026-10-01` with 36 options, `vs Sep 2026`, `History from Jun 2026`, the card, seven rows in API order, four summary items | S12 |
| the calls | mount | `getHoldingsMonths(ID, AbortSignal)` and `getHoldingsChanges(ID, undefined, AbortSignal)` | none |
| months we do not hold | options `2026-07-01` (`not_disclosed`) and `2026-05-01` (`before_history_start`) | disabled, labelled by `exploreMonthPickerCopy.notHeld(...)` (done by `MonthPicker`) | S23 |
| choose a month | change the select to `2026-09-01` | `getHoldingsChanges(ID, "2026-09-01", AbortSignal)`; never a call for a disabled month | S23 |
| counts | golden counts 1, 1, 2, 1, 2 and `renamed` 0 | five chips in order; none for `renamed`; with `renamed: 2` a sixth chip `Renamed 2` | S12 |
| the table | golden | title, `disclosure as of 31 Oct 2026`, seven headers, seven rows; Sample Metals: weight and shares `—`; Demo Motors: previous `—` | S12 |
| badges | each row's `kind` | `ex-track-badge` with the same `data-kind` | S12 |
| big moves | Demo Motors and Sample Metals (`highlighted`) | `data-highlighted="true"` and the words `Big move`; no other row has either | none |
| show all | 12 rows | 10 rows and `Show all 12 stocks`; press: 12 rows, button gone | none |
| summary | golden | `24.6%`, `26.1%`, `6`, `Demo Motors` with `+2.05 pts`; with `biggest_increase: null`: `—` and no name | S12 |
| from stored history | `source: "history"` | `ex-track-source` with `historySource`; absent for `main` | none |
| first month, nothing earlier | `comparison: null`, counts null, previous and change null, kinds `no_comparison` | no chips, no `ex-track-compare`; `noComparison`; previous and change `—` | none |
| gap to an earlier month | `comparison: { previous_month: "2026-08-01", gap_months: 1 }` | `vs Aug 2026, the nearest earlier month we hold` | none |
| month not held (payload) | changes `unavailable`, `not_disclosed`, `month: "2026-07-01"`; and the same without `month` | `No holdings for Jul 2026, not published by the fund house.`; without `month`: `The fund house did not publish this month.`; the picker stays; no table | S23 |
| no holdings at all | months `unavailable`, `no_holdings` | `SectionUnavailable` in `ex-track-unavailable`; no picker, no table | S8 d |
| no stocks | changes `unavailable`, `no_equity_holdings` | the `noEquity` sentence only | none |
| loading | months call pending | skeleton in `ex-track-loading`; no table; a sibling element stays | none |
| failed | either call rejects | `SectionState` error with Retry in `ex-track-error`; Retry calls both again | none |
| new scheme | rerender with another `schemeId` | both calls again with the new id | none |
| no score, no rank | golden | no text `rank` or `score`, no `ex-score-` element, every `data-tone` text carries a sign | none |

### Open points (hidden or decided here; nothing else is hidden)
1. **Stock detail link (S12 note 2).** The drawing says a stock opens its detail page and "which funds hold it". **Hidden in this card:** no test asks for it and whether the stock page route is live is decided at integration. The row carries `isin` (nullable) and the shell has `paths.explore.stock(isin)`; Claude can wrap the name later in a one-line change. **Owner question in the summary.**
2. **The month control is two parts.** The pill `Month: Oct 2026 vs Sep 2026 ▾` is rebuilt as `MonthPicker` plus `ex-track-compare` (tests T2, T14); the pill look is not copied.
3. **Minus sign and digits.** Formatter output wins: `-0.75` (the drawing prints `−0.75`), `1.21 Cr` for shares as drawn.
4. **Thresholds not shown.** The payload carries `thresholds` (the 0.25 and 1.00 percent-point cut-offs); no drawing or string shows them, so they are not rendered.
5. **S12 note 2 ("history is capped at 6 months today").** Design commentary, not built; the real statement is `History from {month}` when the stored history is short.
6. **The picker's pending state.** While a chosen month loads, only the table region shows the skeleton (decision, not tested).
7. **`data-tone` placement.** Only the change cell (when its text starts with `+` or `-`) and the increased and decreased badges carry it; New, Exited, No change and the count chips are coloured from `data-kind`, because their text has no sign and the closing test forbids a tone without one.
8. **Highlighted rows have no tint.** The drawing shows no highlight; the words `Big move` are the only marker.
9. **Spacing to the next card.** The tracker root sets no outer margin; the X4-18 card adds the gap below it (its open point 10).

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (boxes below). The content column is 1232 px wide. Above the card one row (24 px high in the drawing) holds the count chips on the left (pills, caption role, 9.5 px bold in the drawing = `--type-caption-size` weight 600) and the month control on the right; the card (radius `--radius-lg`, padding `--space-4`) holds the heading row (title left, sub-line right), then the table; the table text is the caption/body role, numeric columns (`Weight`, `Prev.`, `Change`, `Shares`, `Status`) right-aligned, `Stock` and `Sector` left-aligned, row height from the drawing (about 28 px). Under the card, with a gap of `--space-3`, four equal summary tiles in one row with `--space-2` gaps (the drawing's `m-tiles4`: 302 px wide, 60 px high, radius 14 px = `--radius-md`): label in the caption role, value in the data-large role weight 600, the second line (`+2.05 pts`) in caption role. Chip colours: green chip = `--pos-bg` with `--pos-text`; red chip = `--neg-bg` with `--neg-text`; grey = `--ui-card` with `--ui-text-muted`. The history line, the source line and the `Show all` button are caption-role text and a secondary button inside the card (below the table); the compare line sits beside the picker in muted caption text. Use `--space-3` between the count row and the card. Desktop only; at narrower widths the table sits in a horizontally scrollable wrapper.

### S12 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 175 | 292 | 1232 | 239 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-tw | 191 | 329 | 1200 | 188 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-t | 191 | 329 | 1200 | 188 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-side | 33 | 59 | 132 | 566 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tiles4 | 175 | 565 | 1232 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-tabs | 175 | 194 | 1232 | 38 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 16px |
| m-cap2 | 175 | 244 | 1232 | 24 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 838 | 518 | 56 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-tile | 175 | 565 | 302 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 485 | 565 | 302 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 795 | 565 | 302 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 1105 | 565 | 302 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-ch | 191 | 306 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 346 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tl | 182 | 201 | 601 | 24 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tags | 221 | 160 | 300 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 1167 | 347 | 224 | 28 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 1167 | 376 | 224 | 28 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 1167 | 404 | 224 | 28 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 1167 | 432 | 224 | 28 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 1167 | 460 | 224 | 28 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 69 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| r | 1167 | 489 | 224 | 28 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |

### S23 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-two | 175 | 230 | 1232 | 280 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 175 | 116 | 1232 | 78 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card | 175 | 360 | 611 | 140 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card | 175 | 230 | 611 | 110 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-side | 33 | 59 | 132 | 451 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-disc | 18 | 838 | 518 | 56 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-warn | 191 | 429 | 449 | 57 | 9.5px 700 | rgb(17, 17, 17) | rgb(234, 251, 240) | 99px |
| m-ch | 191 | 130 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-note | 191 | 299 | 410 | 27 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 244 | 579 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 374 | 579 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 397 | 17 | 419 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 69 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| m-in | 191 | 397 | 174 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| m-btn | 529 | 153 | 144 | 27 | 10.5px 700 | rgb(255, 255, 255) | rgba(0, 0, 0, 0) | 99px |
| m-btn ol | 312 | 267 | 136 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| on nw | 33 | 115 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 458 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 485 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| m-btn ol | 191 | 267 | 115 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| m-pill on | 191 | 153 | 114 | 27 | 9.5px 700 | rgb(252, 252, 252) | rgb(17, 17, 17) | 99px |
| m-pill on | 311 | 153 | 106 | 27 | 9.5px 700 | rgb(252, 252, 252) | rgb(17, 17, 17) | 99px |
| m-sel | 453 | 267 | 104 | 27 | 10px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 8px |
| m-pill on | 423 | 153 | 100 | 27 | 9.5px 700 | rgb(252, 252, 252) | rgb(17, 17, 17) | 99px |

### S8 state 4: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 300 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h300 | 16 | 42 | 1408 | 300 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 33 | 59 | 1374 | 122 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 49 | 73 | 1342 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 348 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-note | 57 | 128 | 410 | 27 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |

## 9. Accessibility and keyboard

Every control is a real button, link or native form control with a visible label or `aria-label`; focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. A region whose data is unavailable renders its state, never an empty box. Colour never carries meaning alone: every signed or directional figure carries `+`, `-`, `▲` or `▼` in its text. Each chart is a `<figure>` holding exactly one descendant with `role="img"` and the `aria-label` named in section 5 (the drawn bars or grid sit inside it) and exactly one `<figcaption>` whose text equals the caption key; titles, controls and legends sit inside the figure but outside the `role="img"` element. Skeleton and loading regions are `role="status"`, failure is `role="alert"` (both are `SectionState`'s). The month control is the native select of `MonthPicker` (its label is its accessible name); the table is a real `table` with `th scope="col"` and an `aria-label` equal to `tableTitle`; the `Show all` button is a real button; the count chips are plain text elements (not buttons, not links); the badge text is the accessible text (the arrow is part of it); `ex-track-unavailable` is a normal paragraph or `SectionUnavailable` (no live-region role needed).

## 10. Red tests and fixtures

Red tests (Codex, handoff H4-RT2, **merged on `batch/x4`**: commit `4bee4985`, merge `312098ae`; all under `frontend/src/features/explore/`): `components/HoldingsTracker.test.tsx` (T1 to T18 and a closing test: no score or rank text, every tone has a sign), `components/ChangeBadge.test.tsx` (B1, B2), the `exploreHoldingsTrackerCopy` case of `exploreCopy.test.ts`, and the mount test `ExploreFundPage.x4rt2.mount.test.tsx` (M1 to M3, shared with X4-18 and X4-21). Contracts (read-only): `components/HoldingsTracker.props.ts`, `components/ChangeBadge.props.ts`. Fixtures: only the goldens `fixtures/holdings_months.json` and `fixtures/holdings_changes.json`; every variant is built inside the test from `structuredClone` and checked with `holdingsMonthsSchema` or `holdingsChangesSchema`.

Named proofs to read before building: **T2** the picker is found by `role="combobox"` named `Month` and has 36 options with value `2026-10-01`; **T6** the five chips in order and `renamed` only above zero; **T7** the table title is found by exact text, the header cells' text equals the seven column labels, the **cells are `td`** with cell 2 exactly the sector and cells 3 to 6 equal the formatter outputs (a null is `—`); **T10** ten rows then all twelve; **T11** the four summary items and the dash form; **T13** no chips and no compare line for a first month and `—` in the previous and change cells; **T15 to T17** the three unavailable shapes; **T18** the sibling element survives loading and either failure, Retry calls both api functions again, and a new `schemeId` calls both with the new id; **the closing test** forbids `rank` and `score` text and any `data-tone` element without a sign character.

**What can and cannot go green in your lane:** the mount test mounts the Portfolio panel and waits for both `ex-track-card` and `ex-sector-card` (M1), and M3 also waits for `ex-sector-card` and `ex-aum-flows`. **In this lane M1 and M3 stay red until X4-18 and X4-21 are merged** (the sibling cards do not exist on your branch); M2 needs X4-21 too. Do not stub, copy or fake the sibling cards; run the mount test, report M1 to M3 with the one-line failure of each, and say which sibling is missing. Tests of other X4 cards also exist on your branch and fail for their missing components; ignore them and run only the files named in section 12.

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/explore/components/HoldingsTracker.tsx` and `frontend/src/features/explore/components/ChangeBadge.tsx`. Allowed to edit: `frontend/src/features/explore/ExploreFundPage.tsx` (the mount only, section 5: one import and one panel block). Allowed to import, read-only: `components/MonthPicker.tsx` (`MonthPicker`, `monthLabel`), `components/SectionUnavailable.tsx`, `@/features/individual-fund/components/SectionState`, `exploreFormat.ts`, `@/lib/format`, `api.ts`, `types.ts`, `exploreCopy.ts`. Allowed: only the files named in this section. Forbidden: everything else, in particular **every test file and every `*.props.ts` contract** (`components/*.test.tsx`, `ExploreFundPage.x4rt*.mount.test.tsx`, `exploreCopy.test.ts`, `components/*.props.ts`), `exploreCopy.ts`, `types.ts`, `api.ts`, `exploreFormat.ts`, `exploreTerms.ts`, `fundTabs.ts` (the tabs' `ready` flags are Claude's flip at integration; the mount test mocks them), `components/SortableTable.tsx`, `components/MonthPicker.tsx` (import only), the fixtures, `frontend/src/shell/**`, `frontend/src/features/individual-fund/**` (read it, import from it, never edit it; this includes `SectionState` and `FundPageFrame`), `backend/**`, `components/OverviewTab.tsx` and any existing screen. A string, type, helper or file you need and cannot find is reported, not added. A file you need outside the list is reported, not edited.

## 12. Commands

Only these (the lane name resolves to `C:\Users\Dell\ag-explore-x4-holdings`, through the `ag-explore-*` rule of the script): `wave-fe-check.sh ag-explore-x4-holdings test src/features/explore/components/HoldingsTracker.test.tsx src/features/explore/components/ChangeBadge.test.tsx src/features/explore/ExploreFundPage.x4rt2.mount.test.tsx src/features/explore/exploreCopy.test.ts`, `wave-fe-check.sh ag-explore-x4-holdings types` (errors `TS2307` for other cards' missing components are expected; any other error is yours), `wave-fe-check.sh ag-explore-x4-holdings lint src/features/explore/components/HoldingsTracker.tsx src/features/explore/components/ChangeBadge.tsx src/features/explore/ExploreFundPage.tsx`, and `wave-fe-check.sh ag-explore-x4-holdings build` at the end. No other command, and no `git` command.

## 13. Report block

```
ANTIGRAVITY REPORT: X4-17
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x4-holdings (branch ag/x4-holdings, cut from batch/x4). Read this packet top to bottom, then the red tests listed in section 10 (they are already on your branch; never edit them, any *.props.ts file, exploreCopy.ts or any file outside section 11). Show HoldingsTracker.test.tsx and ChangeBadge.test.tsx failing, build only the allowed files (ChangeBadge.tsx first, then HoldingsTracker.tsx, then the one-line mount in ExploreFundPage.tsx) until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. The mount proofs M1 to M3 need the sibling cards X4-18 and X4-21 and stay red in your lane: report them, never fake the siblings. Build only the regions named in section 3; the mockup wins over every sentence in the packet, but a red test wins over the mockup (the packet names where); if the mockup and a decision disagree, or a field or string is missing, stop and report. No literal colours, sizes, radii or spacing: tokens only. Every visible string comes from exploreHoldingsTrackerCopy, exploreMonthPickerCopy or exploreCopy.states by key: never type a string literal into a component; a string with no key is left out and reported. Never compute a number on the client: show what the API sends through the formatters in section 4.
```

## Appendix A. Reference markup (verbatim, light)

### S12 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; Flexi Cap &rsaquo; <b>Meridian Flexi Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">ME</i><div><h1 style="font-size:16px">Meridian Flexi Cap Fund</h1><div class="m-tags"><span class="m-pill">Direct</span><span class="m-pill">Growth</span><span class="m-pill">Flexi Cap</span><span class="m-pill">Meridian Mutual Fund</span></div></div></div><div style="display:flex;gap:6px"><span class="m-btn ol">&#9734; Add to watchlist</span><span class="m-btn ol">+ Add to compare</span></div></div><div class="m-tabs"><div class="m-tl"><span class="m-tp">Overview</span><span class="m-tp on">Portfolio</span><span class="m-tp">Performance</span><span class="m-tp">Risk</span><span class="m-tp">AUM &amp; Flows</span><span class="m-tp">Fund Manager</span><span class="m-tp">Expenses</span><span class="m-tp">News</span><span class="m-tp">Scheme Details</span></div><span class="m-seg"><span class="on">Simple</span><span>Detailed</span></span></div><div class="m-cap2" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px"><div style="display:flex;gap:6px"><span class="m-fchip">New 3</span><span class="m-fchip" style="background:var(--a-negbg);color:var(--a-negtext)">Exited 2</span><span class="m-fchip">Increased 14</span><span class="m-fchip" style="background:var(--a-negbg);color:var(--a-negtext)">Decreased 11</span><span class="m-fchip" style="background:var(--a-card);color:var(--a-mut)">Unchanged 32</span></div><span class="m-sel">Month: Oct 2026 vs Sep 2026 &#9662;</span></div><i class="mn">1</i><div class="m-card" ><div class="m-ch"><h3>Stock holdings</h3><span class="m-sub">disclosure as of 31 Oct 2026</span></div><div class="m-tw"><table class="m-t"><tr><th>Stock</th><th>Sector</th><th class="r">Weight</th><th class="r">Prev.</th><th class="r">Change</th><th class="r">Shares</th><th class="r">Status</th></tr><tr><td>Sample Bank Ltd</td><td>Banking</td><td class="r">8.42%</td><td class="r">7.90%</td><td class="r"><b class="m-pos">+0.52</b></td><td class="r">1.21 Cr</td><td class="r"><span class="m-fchip">&#9650; Added</span></td></tr><tr><td>Example Software Ltd</td><td>IT</td><td class="r">6.10%</td><td class="r">6.85%</td><td class="r"><b class="m-neg">&minus;0.75</b></td><td class="r">84.2 L</td><td class="r"><span class="m-fchip" style="background:var(--a-negbg);color:var(--a-negtext)">&#9660; Trimmed</span></td></tr><tr><td>Demo Motors Ltd</td><td>Auto</td><td class="r">2.05%</td><td class="r">&mdash;</td><td class="r"><b class="m-pos">+2.05</b></td><td class="r">22.6 L</td><td class="r"><span class="m-fchip">New</span></td></tr><tr><td>Sample Foods Ltd</td><td>FMCG</td><td class="r">3.30%</td><td class="r">3.28%</td><td class="r">+0.02</td><td class="r">40.1 L</td><td class="r"><span class="m-fchip" style="background:var(--a-card);color:var(--a-mut)">No change</span></td></tr><tr><td>Sample Metals Ltd</td><td>Metals</td><td class="r">&mdash;</td><td class="r">1.40%</td><td class="r"><b class="m-neg">&minus;1.40</b></td><td class="r">&mdash;</td><td class="r"><span class="m-fchip" style="background:var(--a-negbg);color:var(--a-negtext)">Exited</span></td></tr><tr><td>Sample Pharma Ltd</td><td>Healthcare</td><td class="r">4.76%</td><td class="r">4.10%</td><td class="r"><b class="m-pos">+0.66</b></td><td class="r">55.0 L</td><td class="r"><span class="m-fchip">&#9650; Added</span></td></tr></table></div></div><i class="mn">2</i><div class="m-tiles4" style="margin-top:8px"><div class="m-tile"><small>Top 5 weight</small><b class="">29.8%</b><small></small></div><div class="m-tile"><small>Top 10 weight</small><b class="">47.1%</b><small></small></div><div class="m-tile"><small>Number of stocks</small><b class="">62</b><small></small></div><div class="m-tile"><small>Biggest increase</small><b class="">Demo Motors Ltd</b><small>+2.05 pts</small></div></div></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo (existing SchemeLogo) instead of these initials; the logos cannot be used in this document. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p><ol><li>Month picker and change counts. Any month we have a disclosure for. Green is added or increased, red is exited or decreased, grey is no change, always with a sign or arrow as well.</li><li>Table. Weight, previous month, change, shares, status. Click a stock for its detail and for which funds hold it (E10). Holdings history is capped at 6 months today; the brief needs more (Q18).</li></ol>
```

### S23 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-card"><div class="m-ch"><h3>Compare tray</h3><span class="m-sub">3 of 5</span></div><div style="display:flex;gap:6px;flex-wrap:wrap"><span class="m-pill on">Meridian Flexi Cap &times;</span><span class="m-pill on">Harbor Flexi Cap &times;</span><span class="m-pill on">Cedar Flexi Cap &times;</span><span class="m-btn">Compare side by side &rarr;</span></div></div><i class="mn">1</i><div class="m-two" style="grid-template-columns:1fr 1fr;margin-top:10px"><div class="m-card" ><div class="m-ch"><h3>Watchlist and report</h3><span class="m-sub"></span></div><div style="display:flex;gap:6px;flex-wrap:wrap"><span class="m-btn ol">&#9733; In your watchlist</span><span class="m-btn ol">&#8595; Download PDF report</span><span class="m-sel">Month: Oct 2026 &#9662;</span></div><p class="m-note" style="margin-top:6px">The report carries the standard risk disclaimer, the date of every figure and the same numbers as the page.</p></div><i class="mn">2</i><div class="m-card" ><div class="m-ch"><h3>Ask about this fund</h3><span class="m-sub">facts only, with sources</span></div><div class="m-in" style="margin-bottom:6px">Has small-cap exposure increased?</div><div class="m-warn" style="background:var(--a-posbg);color:var(--a-ink)"><b style="font-size:9px;color:var(--a-postext)">WHAT THE DATA SHOWS</b><br>Small cap rose from 10% (May) to 14% (Oct 2026). Source: monthly portfolios, as of 31 Oct 2026.<br><b style="font-size:9px;color:var(--a-mut)">HOW TO READ IT</b><br>A larger share in smaller companies can make the fund&rsquo;s price move more. Not a suggestion.</div></div><i class="mn">3</i></div></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo (existing SchemeLogo) instead of these initials; the logos cannot be used in this document. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p><ol><li>Compare tray. The brief asks for up to five funds; the app&rsquo;s only compare today takes two and is an overlap view (Q25).</li><li>Watchlist is the first user-owned data Explore would store (Q23); the PDF has no existing generator; the month picker needs history (Q18).</li><li>Ask about this fund. No assistant exists today. Answers split fact from interpretation as the brief asks, and need legal review before launch (section 15).</li></ol></div></section>

<section id="flows">
```

### S8 state 4

```html
<div class="m-wrap"><div class="m-app h300"><div class="m-card"><div class="m-ch"><h3>Top 10 holdings</h3></div><div style="text-align:center;padding:12px 8px"><b>Holdings not available yet</b><p class="m-note" style="margin-top:4px">This fund house&rsquo;s holdings file is not available to us yet. Other sections on this page are not affected.</p></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p></div><div>
```
