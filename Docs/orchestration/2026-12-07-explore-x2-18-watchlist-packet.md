# Antigravity packet X2-18: Watchlist page and the watchlist star (S27; S23 star only)

**READY** (8 Dec 2026). The owner approved the S27 composition (OD-5) and every open point on 8 Dec (section 6). The red tests of H2-RT2 are committed on `batch/x2-rt2` (commit 622c0442, merged with `batch/x2`); X2-14 (route, `getWatchlist`, `putWatchlist`, `deleteWatchlist`, `WatchlistRow` type), the X1 cards it uses and the backend `held` flag (gap 1) are merged. Send after **Claude has changed the text of the copy key `exploreWatchlistCopy.footnote`** (open point 2; the builder never edits copy or tests).

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x2-watchlist`. Branch: `ag/x2-watchlist`. New folder and project. Cut from `batch/x2 once X2-14, the X1 cards this card depends on and the red tests of H2-RT2 are merged`.

## 1. Status and parent
Plan card X2-18, test id prefix `ex-watch-`. Backend merged on `batch/x2`: `backend/app/api/explore_watchlist.py` and `backend/app/services/explore/watchlist.py`, golden `backend/tests/golden/explore/watchlist.json`. **Out of this card (packet standard):** "Report" and "Ask about this fund" from S23 (a PDF report and an assistant that do not exist), the month picker (X4) and the compare tray (see open point 4). S27's `Compare selected (0 of 3)` button belongs to compare (X3) and is not built.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S27 | 1 | `Docs/orchestration/explore-mockups/S27/01-watchlist-with-alerts.html` | `Docs/orchestration/explore-mockups/S27/01-watchlist-with-alerts.png` | `Docs/orchestration/explore-mockups/S27/01-watchlist-with-alerts.tree.json` |
| S23 | 1 | `Docs/orchestration/explore-mockups/S23/01-watchlist-compare-tray-month-picker-report-a.html` | `Docs/orchestration/explore-mockups/S23/01-watchlist-compare-tray-month-picker-report-a.png` | `Docs/orchestration/explore-mockups/S23/01-watchlist-compare-tray-month-picker-report-a.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: `/explore/watchlist` (the shell route placeholder from X2-14; Claude flips it live after review). The star is mounted by Claude in the integration step X2-22 into the `star` slot of the fund page header (`FundHeaderProps.star`), the search result rows and the category and fund-house list rows, because those files belong to other cards. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY: **S27, the whole page body below the shell:** breadcrumb `Explore › Watchlist`, the title `Your watchlist` with its sub-line `<n> funds · prices as of <date>`, one card holding a table with the columns FUND, NAV, 1Y, 3Y, COST, WHAT CHANGED THIS MONTH, ALERTS (one row per fund: logo, name, short category, the held badge when the family holds it), and the small note under the card. **S23, ONLY the pill `★ In your watchlist`** (the star button) and its un-starred counterpart. **Do NOT build from S23:** `Compare tray` and its chips and button, `Download PDF report`, `Month: Oct 2026`, `Ask about this fund`, the sample question and answer, the numbered notes 1 to 3. They are in the markup in Appendix A only because the pill sits inside that drawing. **Do NOT build from S27:** the `Compare selected (0 of 3)` button, the `✎ Note` control. **Behaviour the mockup does not draw (decided 8 Dec, open point 3):** the `On` / `Off` text in the ALERTS column is a switch that calls `PUT /explore/watchlist/{id}` with `{ alerts }`; each row has a `Remove` control calling `DELETE`; the star toggles add (PUT without a body flag) and remove (DELETE).

### S27 state 1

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
Explore ›
Watchlist
Your watchlist
4 funds · prices as of 20 Nov 2026
Compare selected (0 of 3)
Fund
NAV
1Y
3Y
Cost
What changed this month
Alerts
Banyan Flexi Cap
Flexi Cap
₹64.10
17.2%
19.6%
0.71%
+3 stocks, same manager
On
Oakridge Mid Cap
Mid Cap
₹112.40
24.8%
22.1%
0.55%
New fund manager from 1 Nov
On
Pine Short Duration
Short Duration
₹31.02
7.4%
6.9%
0.32%
Exit load removed
Off
Meridian Flexi Cap
Flexi Cap
You hold
₹84.21
16.2%
21.4%
0.63%
No changes
On
Alerts (manager change, cost or exit-load change, big portfolio change) arrive through the notification bell and, if you choose, the monthly email. Each row has ✎ Note and Remove.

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
div |
h1 | font-size:16px
div.m-note |
div | display:flex; gap:6px
span.m-btn.ol |
div.m-card.nw |
table.m-t |
tr |
th |
th.r |
th.r |
th.r |
th.r |
th |
th.r |
tr |
td |
b |
div | font-size:9.5px; color:var(--a-mut)
td.r |
td.r.m-pos |
td.r.m-pos |
td.r |
td |
td.r |
tr |
td |
b |
div | font-size:9.5px; color:var(--a-mut)
td.r |
td.r.m-pos |
td.r.m-pos |
td.r |
td |
b | color:var(--a-negtext)
td.r |
tr |
td |
b |
div | font-size:9.5px; color:var(--a-mut)
td.r |
td.r.m-pos |
td.r.m-pos |
td.r |
td |
td.r |
tr |
td |
b |
div | font-size:9.5px; color:var(--a-mut)
span.m-pill | background:var(--a-posbg); color:var(--a-postext)
td.r |
td.r.m-pos |
td.r.m-pos |
td.r |
td |
td.r |
p.m-note | margin-top:8px

Notes:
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

## 4. Every string, verbatim

All strings by key in `exploreCopy.ts` (read-only for you); the red-test handoff adds the mockup strings and the proposed NEW strings with exact-match tests. Mockup strings: `Explore`, `Watchlist`, `Your watchlist`, `<n> funds · prices as of <date>`, the seven column headings, `On`, `Off`, `No changes`, `★ In your watchlist`, and the held badge (key `heldBadge`, `You hold this`; S27 draws `You hold`: named difference). The fund names, prices, percentages and change lines in S27 are illustrative; the change lines are API strings (`what_changed`), rendered as given. **NEW, approved by the owner 8 Dec** (H2-RT2 added them, with the mockup strings, in a NEW exported object **`exploreWatchlistCopy`**: `explore`, `watchlist`, `title`, `subtitle`, `fundSingular`, `fund`, `nav`, `return1y`, `return3y`, `cost`, `changed`, `alerts`, `on`, `off`, `noChanges`, `inWatchlist`, `add`, `addLabel`, `removeLabel`, `remove`, `alertsLabel`, `emptyTitle`, `emptyDescription`, `error`, `asOf`, `section`, `footnote`): `<n> fund` (singular); `☆ Add to watchlist` (the un-starred pill; S23 draws only the starred one); the icon star's `aria-label`s `Add <fund> to watchlist` and `Remove <fund> from watchlist`; `Remove`; `Alerts for <fund>` (switch name); the empty state (`Your watchlist is empty` with `Tap the star on a fund to follow it here.`); the error line when a star or switch change fails (`Could not update your watchlist. Try again.`); the per-row stale caption `as of <date>`; the section label `watchlist`; and **the footnote under the table** (`ex-watch-note`, key `exploreWatchlistCopy.footnote`): decided 8 Dec (open point 2), S27's sentence promising `✎ Note` and the alert kinds is dropped. **The text of that key is changed by Claude, not by you:** render `ex-watch-note` with whatever `exploreWatchlistCopy.footnote` holds on your branch and never edit the key, even if its text looks wrong; the test reads the key, so it passes whatever the text.

## 5. DOM, test ids, buttons, roles

**Files** (under `frontend/src/features/explore/`): new `WatchlistPage.tsx` (default export, contract `WatchlistPage.props.ts`, no props; the page, `SectionState` for loading, error and unavailable, `EmptyState` for no rows, `StaleNotice` above the table when any row has `stale_price`, with `asOf` the oldest `nav_date` among rows); new `components/WatchlistRow.tsx` (named export `WatchlistRow`, contract `components/WatchlistRow.props.ts`) `{ row: WatchlistRowData; onAlerts: (schemeId: string, alerts: boolean) => void; onRemove: (schemeId: string) => void; busy?: boolean }` (renders one `<tr>`); new `components/WatchStar.tsx` (contract `components/WatchStar.props.ts`) `{ schemeId: string; fundName: string; variant?: "pill" | "icon" }` (default `pill`, the S23 look; `icon` is the same star without the border, for table rows, composed and flagged); new `useWatchlist.ts` (result type `UseWatchlistResult` in the contract `useWatchlist.props.ts`) `useWatchlist(): { status: "loading" | "ready" | "error" | "unavailable"; rows: WatchlistRowData[]; has: (schemeId: string) => boolean; add: (schemeId: string, alerts?: boolean) => Promise<void>; remove: (schemeId: string) => Promise<void>; setAlerts: (schemeId: string, alerts: boolean) => Promise<void>; error: string | null; retry: () => void }` — one shared store per page load so every star on a page agrees; writes go through the X2-14 api methods and the list is re-read after each write (the api methods must call `invalidateApiCache()` like `postFitConsent` does; if they do not, report it). `WatchlistRowData` is the alias the contract gives to `WatchlistRow` from `types.ts` (`import type { WatchlistRow as WatchlistRowData }`; there is no type named `WatchlistRowData`): `{ scheme_id, added_at, alerts: boolean, held: boolean, name, amc_name, category: string | null, plan: "direct" | "regular" | null, nav: string | null, nav_date: string | null, return_1y_pct: string | null, return_3y_pct: string | null, cost: string | null, what_changed: string[], data_flags: string[] }`. Reuse: `SchemeLogo`, `HeldBadge`, `StaleNotice`, `EmptyState`, `SectionState`, `shortCategory` and `planPill` from `individual-fund/fundFormat`, `formatNav`, `formatPercent`, `formatDate`. The table is a plain semantic `<table>` styled from tokens, **not** `SortableTable`: S27 draws no sort affordance and the endpoint has no sort (open point 5).

**API contract.** `GET /explore/watchlist` returns `{ as_of, computed_at, rows }` (rows newest added first; `as_of` is today's date, **not** a price date: the sub-line's `prices as of` is the newest `nav_date` among the rows). `PUT /explore/watchlist/{scheme_id}` body `{ alerts?: boolean }` (omitted means "not said": a repeat star never switches alerts off) returns `{ scheme_id, added_at, alerts }`. `DELETE` returns 204, 404 when the row is not the caller's. `nav`, `cost`, `return_*_pct` are decimal strings in percent units; `data_flags` is `missing_price` or `stale_price` (older than 3 days). **A missing field: stop and report.** **Gap 1 (closed):** `held: boolean` is merged on every watchlist row and required in the type; a held fund shows `HeldBadge` after its category. **Gap 2:** `what_changed` carries no kind, so S27's red emphasis on `New fund manager from 1 Nov` cannot be applied without matching text; all lines are drawn in body text. Proposal: `what_changed` as `{ kind, text }`. The real lines today are only `Fund manager changed.` and `A new fund month was published.`

**Test ids:** `ex-watch-page`, `ex-watch-crumb`, `ex-watch-title`, `ex-watch-subtitle`, `ex-watch-table`, `ex-watch-row` (each `<tr>`), `ex-watch-changed` (the change cell), `ex-watch-alerts` (the switch), `ex-watch-remove`, `ex-watch-note` (the footnote), `ex-watch-empty`, `ex-watch-error`, `ex-watch-star` (the star, both variants). No clash with `ex-home-*`; `ex-state-stale` comes from X1-21's `StaleNotice`.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| four funds | `watchlist.json` style fixture with four rows | title, sub-line `4 funds · prices as of <newest nav_date>`, four rows, the note | S27 |
| held fund | row `held: true` | `HeldBadge` after the category; none for `held: false` | S27 |
| no change this month | `what_changed: []` | `No changes` | S27 |
| a change line | `what_changed: ["Fund manager changed."]` | the line as given | S27 |
| alerts on / off | `alerts: true` / `false` | `On` / `Off`, a switch (`aria-checked`) | S27 |
| switch changed | click the switch | `PUT` with `{ alerts }`, text flips, list re-read; on failure the text flips back and `ex-watch-error` shows (NEW) | none |
| remove | click `Remove` | `DELETE`, the row disappears, focus moves to the next row's switch (or the title if none) | none |
| missing price | `data_flags: ["missing_price"]` | NAV, 1Y, 3Y show `—`; the row stays | none |
| stale price | `data_flags: ["stale_price"]` | the NAV shows its own `as of <date>` (NEW) and `StaleNotice` shows above the table | S8 b |
| empty | `rows: []` | `EmptyState` with NEW copy in `ex-watch-empty`; no table | none |
| loading / error / unavailable | section pending / failed / unavailable | `SectionState` states; title always shows | S8 shared states |
| star, not in list | `has(id)` false | pill `☆ Add to watchlist` (NEW), `aria-pressed=false` | none (S23 draws only the starred one) |
| star, in list | `has(id)` true | pill `★ In your watchlist`, `aria-pressed=true` | S23 |
| star clicked | click | add or remove, optimistic, reverts with an inline status on failure | none |
| icon star | `variant="icon"` | the star glyph only, `aria-label` NEW | none |

**Owner decisions of 8 Dec** (all of Claude's recommendations accepted; the red tests on `batch/x2-rt2` assume exactly these):

1. **Composition (OD-5).** Decided 8 Dec: approved; the empty state, the un-starred pill and the icon star are composed from `EmptyState` and the S23 pill.
2. **The footnote under the table.** Decided 8 Dec: the sentence promising `✎ Note` and the alert kinds is dropped. Claude sets the text of `exploreWatchlistCopy.footnote` before sending; you render the key as it is and never edit it.
3. **`✎ Note` on a row.** Decided 8 Dec: not built (the tests assert no Note control). The alerts switch and `Remove` are built as proposed in section 3.
4. **The compare tray strip of S23.** Decided 8 Dec: only the star is built; the tray moves to X3 (S6).
5. **Sorting.** Decided 8 Dec: a plain table, not sortable, not paged.
6. **The held flag and the manager-change emphasis.** Decided 8 Dec: the held flag is merged (gap 1 closed) and the badge is built; the emphasis stays omitted (gap 2 open: change lines render exactly as given, tested).
7. **Where the star appears.** Decided 8 Dec: this card delivers and tests the component; Claude mounts it in X2-22.

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px: the content column is 1232 px; the title block is 32 px high with the title 16 px (`--type-h2-size` by role) and the sub-line in the caption token; one card (18 px radius token, `--radius-lg`) 209 px high for four rows holds a table 1200 px wide whose rows are about 38 px high, the header in small capitals-style caption; NAV, 1Y, 3Y, COST and ALERTS are right-aligned, FUND and WHAT CHANGED are left-aligned; the held badge sits after the category on the second line of the FUND cell; the footnote is 410 px wide in the caption token, 8 px under the card. The star pill is the S23 button: a bordered pill, 27 px high, text weight 600 (the same style as the other outline buttons of the shell).

### S27 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card nw | 175 | 180 | 1232 | 209 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-t | 191 | 194 | 1200 | 181 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-side | 33 | 59 | 132 | 366 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 32 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 838 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-note | 175 | 399 | 410 | 27 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| c | 192 | 17 | 381 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 69 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| r | 476 | 327 | 117 | 48 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 1283 | 327 | 108 | 48 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r m-pos | 593 | 327 | 97 | 48 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r m-pos | 689 | 327 | 97 | 48 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 786 | 327 | 97 | 48 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 141 | 32 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 476 | 212 | 117 | 38 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 476 | 251 | 117 | 38 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 476 | 289 | 117 | 38 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 1283 | 212 | 108 | 38 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 1283 | 251 | 108 | 38 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 1283 | 289 | 108 | 38 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-btn ol | 1259 | 141 | 148 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| r m-pos | 593 | 212 | 97 | 38 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r m-pos | 689 | 212 | 97 | 38 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 786 | 212 | 97 | 38 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |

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

## 9. Accessibility and keyboard

Every control is a real button or link with a visible label or `aria-label`; focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. A region whose data is `unavailable` renders its state component, never an empty box. The table has `<th scope="col">` headers; the alerts control is a `role="switch"` button with `aria-checked` and the name `Alerts for <fund>` (NEW); `Remove` has the accessible name `Remove <fund> from watchlist` (NEW); after a removal focus moves to the next row's switch, or to the page title when it was the last row; a failed change is announced through a `role="status"` line; the stale notice is `role="status"` (from X1-21); the star is a toggle button with `aria-pressed` and, in its icon variant, an `aria-label`; the star never navigates.

## 10. Red tests and fixtures

Red tests (Codex, handoff H2-RT2, branch `batch/x2-rt2`, all under `frontend/src/features/explore/`): `WatchlistPage.test.tsx`, `components/WatchlistRow.test.tsx`, `components/WatchStar.test.tsx`, `useWatchlist.test.ts`, and the `exploreWatchlistCopy` block of `exploreCopy.test.ts`. Prop contracts (read-only): `WatchlistPage.props.ts`, `components/WatchlistRow.props.ts`, `components/WatchStar.props.ts`, `useWatchlist.props.ts`. Fixtures: `fixtures/watchlist_four.json` (one held, one manager change, one alerts off, one empty `what_changed`; see its README), `fixtures/watchlist_empty.json`, `fixtures/watchlist_stale.json`, and the existing `fixtures/watchlist.json`. The page and star tests mock `useWatchlist`; `useWatchlist.test.ts` mocks `cachedFetch` and `invalidateApiCache` in `@/lib/apiClient` and proves the read count (once, then once after each write) and the optimistic revert.

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/explore/WatchlistPage.tsx`, `useWatchlist.ts`, `components/WatchlistRow.tsx`, `components/WatchStar.tsx`. Allowed: only the files named in this section. Forbidden: everything else, in particular `backend/**`, `frontend/src/shell/**` (Claude flips the route live after review and, in the integration step X2-22, mounts the pieces that live inside other cards' files), `frontend/src/features/individual-fund/**` (read it, import from it, never edit it), `exploreCopy.ts`, `types.ts`, `api.ts`, `exploreFormat.ts`, `useExploreSection.ts` and the other Codex foundation files (read-only: a string, type, api method or helper you need and cannot find is reported, not added), the components of X2-14 (`SortableTable`, `Pagination`, `FilterChips`: import them, never edit them), the red-test files and the `*.props.ts` contracts, and any existing screen. A file you need outside the list is reported, not edited. Also forbidden: any edit to `exploreWatchlistCopy.footnote` (Claude changes its text), and any edit that mounts the star into `FundHeader`, `FundResultRow`, the category or fund-house list files (Claude does that in X2-22).

## 12. Commands

Only `wave-fe-check.sh ag-explore-x2-watchlist test src/features/explore`, `types`, `lint src/features/explore`, and `build` at the end. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X2-18
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x2-watchlist (branch ag/x2-watchlist). Read this packet top to bottom, then the red tests listed in section 10. Show the tests failing, build only the allowed files until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. Build only the regions named in section 3; the mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only. Money is never added on the client. Mobile is not touched.
```

## Appendix A. Reference markup (verbatim, light)

### S27 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; <b>Watchlist</b></div><div class="m-title"><div class="l"><div><h1 style="font-size:16px">Your watchlist</h1><div class="m-note">4 funds &middot; prices as of 20 Nov 2026</div></div></div><div style="display:flex;gap:6px"><span class="m-btn ol">Compare selected (0 of 3)</span></div></div><div class="m-card nw"><table class="m-t"><tr><th>Fund</th><th class="r">NAV</th><th class="r">1Y</th><th class="r">3Y</th><th class="r">Cost</th><th>What changed this month</th><th class="r">Alerts</th></tr><tr><td><b>Banyan Flexi Cap</b><div style="font-size:9.5px;color:var(--a-mut)">Flexi Cap</div></td><td class="r">&#8377;64.10</td><td class="r m-pos">17.2%</td><td class="r m-pos">19.6%</td><td class="r">0.71%</td><td>+3 stocks, same manager</td><td class="r">On</td></tr><tr><td><b>Oakridge Mid Cap</b><div style="font-size:9.5px;color:var(--a-mut)">Mid Cap</div></td><td class="r">&#8377;112.40</td><td class="r m-pos">24.8%</td><td class="r m-pos">22.1%</td><td class="r">0.55%</td><td><b style="color:var(--a-negtext)">New fund manager from 1 Nov</b></td><td class="r">On</td></tr><tr><td><b>Pine Short Duration</b><div style="font-size:9.5px;color:var(--a-mut)">Short Duration</div></td><td class="r">&#8377;31.02</td><td class="r m-pos">7.4%</td><td class="r m-pos">6.9%</td><td class="r">0.32%</td><td>Exit load removed</td><td class="r">Off</td></tr><tr><td><b>Meridian Flexi Cap</b><div style="font-size:9.5px;color:var(--a-mut)">Flexi Cap <span class="m-pill" style="background:var(--a-posbg);color:var(--a-postext)">You hold</span></div></td><td class="r">&#8377;84.21</td><td class="r m-pos">16.2%</td><td class="r m-pos">21.4%</td><td class="r">0.63%</td><td>No changes</td><td class="r">On</td></tr></table></div><p class="m-note" style="margin-top:8px">Alerts (manager change, cost or exit-load change, big portfolio change) arrive through the notification bell and, if you choose, the monthly email. Each row has &#9998; Note and Remove.</p></div></div></div></div></div><p class="m-disc">Fund names and prices are made up. In the app each fund house shows its official logo. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p>
  </div>
</section>

<section id="v3-q">
```

### S23 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-card"><div class="m-ch"><h3>Compare tray</h3><span class="m-sub">3 of 5</span></div><div style="display:flex;gap:6px;flex-wrap:wrap"><span class="m-pill on">Meridian Flexi Cap &times;</span><span class="m-pill on">Harbor Flexi Cap &times;</span><span class="m-pill on">Cedar Flexi Cap &times;</span><span class="m-btn">Compare side by side &rarr;</span></div></div><i class="mn">1</i><div class="m-two" style="grid-template-columns:1fr 1fr;margin-top:10px"><div class="m-card" ><div class="m-ch"><h3>Watchlist and report</h3><span class="m-sub"></span></div><div style="display:flex;gap:6px;flex-wrap:wrap"><span class="m-btn ol">&#9733; In your watchlist</span><span class="m-btn ol">&#8595; Download PDF report</span><span class="m-sel">Month: Oct 2026 &#9662;</span></div><p class="m-note" style="margin-top:6px">The report carries the standard risk disclaimer, the date of every figure and the same numbers as the page.</p></div><i class="mn">2</i><div class="m-card" ><div class="m-ch"><h3>Ask about this fund</h3><span class="m-sub">facts only, with sources</span></div><div class="m-in" style="margin-bottom:6px">Has small-cap exposure increased?</div><div class="m-warn" style="background:var(--a-posbg);color:var(--a-ink)"><b style="font-size:9px;color:var(--a-postext)">WHAT THE DATA SHOWS</b><br>Small cap rose from 10% (May) to 14% (Oct 2026). Source: monthly portfolios, as of 31 Oct 2026.<br><b style="font-size:9px;color:var(--a-mut)">HOW TO READ IT</b><br>A larger share in smaller companies can make the fund&rsquo;s price move more. Not a suggestion.</div></div><i class="mn">3</i></div></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo (existing SchemeLogo) instead of these initials; the logos cannot be used in this document. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p><ol><li>Compare tray. The brief asks for up to five funds; the app&rsquo;s only compare today takes two and is an overlap view (Q25).</li><li>Watchlist is the first user-owned data Explore would store (Q23); the PDF has no existing generator; the month picker needs history (Q18).</li><li>Ask about this fund. No assistant exists today. Answers split fact from interpretation as the brief asks, and need legal review before launch (section 15).</li></ol></div></section>

<section id="flows">
```
