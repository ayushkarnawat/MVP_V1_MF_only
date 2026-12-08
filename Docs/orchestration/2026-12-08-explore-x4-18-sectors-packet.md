# Antigravity packet X4-18: Allocation and sectors (Portfolio tab): asset mix, market-cap split, how the mix changed, sector weights vs category, sector rotation (S13; S8 d)

**READY** (8 Dec 2026). Red tests, props contracts and the three copy objects are merged on `batch/x4` (handoff H4-RT2 `Docs/orchestration/2026-12-08-explore-h4-rt2-holdings-sectors-aum-tests-handoff.md`, commit `4bee4985`, merge `312098ae`), the owner approved every NEW string on 8 Dec (`decisions.md`, "8 Dec 2026 (owner: recommendations accepted for all)"), and the owner's open questions are decided in the handoff's "Decisions already made" and copied below. **No composed screen:** every region is drawn in the mockups named in section 2. Send it in parallel with X4-17 and X4-21; **all three mount proofs need a sibling card, so none can go green in this lane alone** (section 10), which is expected. Nothing else blocks it.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x4-sectors`. Branch: `ag/x4-sectors`. New folder and project. Cut from `batch/x4 (H4-RT2 red tests merged there, 312098ae)`.

## 1. Status and parent
Plan card X4-18 (`Docs/superpowers/plans/2026-12-07-explore-x4-research-depth-plan.md`, "Antigravity packet cards"), test id prefix `ex-sector-`. Backend merged on `batch/x4`: X4-5, `GET /explore/funds/{id}/sectors?months=12|24|36` (`backend/app/api/explore_sector_history.py`, `backend/app/services/explore/sector_history.py`; golden `sector_history.json`). Foundation (X4-15 and its sectors follow-up X4-15b, merged): `getFundSectors(schemeId, months, signal?)`, the types `SectorHistory`, `SectorHistoryUnavailable`, `SectorMonths` (`12 | 24 | 36`), `MonthAllocation`, `SectorRotation` (the data type) and parts, the schema `sectorHistorySchema`, `fixtures/sector_history.json`, the formatter `formatPoints` in `exploreFormat.ts`, `monthLabel` from `components/MonthPicker.tsx`, and the copy object `exploreAllocationCopy`. Sibling cards: X4-17 (the holdings tracker, **above** this card in the same tab) and, in the AUM tab, X4-21. **Out of this card (packet standard):** the S13 numbered notes; making the Portfolio tab visible (`fundTabs.ts` is Claude's flip). **Naming:** the component `SectorRotation` (a React component) shares its name with the data type `SectorRotation` in `types.ts`: import the type as `import type { SectorRotation as SectorRotationData } from "../types"` if you need it (the props contract already types the prop as `SectorHistory["rotation"]`).

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S13 | 1 | `Docs/orchestration/explore-mockups/S13/01-portfolio-tab-allocation-sectors-and-rotatio.html` | `Docs/orchestration/explore-mockups/S13/01-portfolio-tab-allocation-sectors-and-rotatio.png` | `Docs/orchestration/explore-mockups/S13/01-portfolio-tab-allocation-sectors-and-rotatio.tree.json` |
| S8 | 4 | `Docs/orchestration/explore-mockups/S8/04-d-a-section-that-cannot-load.html` | `Docs/orchestration/explore-mockups/S8/04-d-a-section-that-cannot-load.png` | `Docs/orchestration/explore-mockups/S8/04-d-a-section-that-cannot-load.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: no route of its own: a card group inside the Portfolio tab (`#ex-fund-panel-portfolio`) of `/explore/funds/:schemeId`, **below** the holdings tracker of X4-17. The tab is hidden in the live app until Claude flips `ready` at integration. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY: **S13 state 1, everything below the tab bar, four cards in two rows:** row 1 (two equal columns): (a) one card `Asset allocation` (sub-line = the latest month) holding a stacked bar and its legend (`Equity 94%`, `Debt 2%`, `Cash 4%`), then the small heading `Market-cap split` and a second stacked bar with its legend (`Large 58%`, `Mid 24%`, `Small 14%`, `Other 4%`); (b) one card `How the mix changed` with the sub-line `last 6 months (more needs stored history)`, a bar chart of the large-cap share month by month, and its one-line note; row 2 (columns 1 : 1.3): (c) one card `Sector weights vs category` with the sub-line `| = category average` and one row per sector (name, a bar with a tick for the category average, the fund's weight); (d) one card `Sector rotation` with the sub-line `12 months, weight change in points` and a grid (one column per month headed by its initial, one row per sector, a signed whole number per cell). **S8 state 4 ("a section that cannot load"):** the state of the whole group when the fund has no holdings at all: the title, the bold line `Holdings not available yet` and the grey sentence (`SectionUnavailable`).

**Composed from the tests, no drawing (owner-approved NEW wording, 8 Dec):** the `12 months / 24 months / 36 months` choice (three buttons in the rotation card; S13 draws only the sub-line `12 months`), the `History from {month}` line, `{pts} pts vs category` beside each sector weight, the plain-words captions of the three charts, and the sentences for a category comparison we cannot make. **Not built (hidden):** see "Open points" at the end of section 6.

**Named differences, decided:** the drawing's rotation grid shows an empty grey cell for no change; the red test needs the text `0`, so a zero cell shows `0` in muted text on the grey tint; the drawing abbreviates sector names (`Banking & Fin.`, `Health`), the app shows the names the API sends; the drawing's mix caption reads `May to Oct`, the app reads full month labels with the year (`Large-cap share, Jul 2026 to Oct 2026. Month by month.`); numbers, names and dates in the drawing are illustrative; the formatter prints a negative with a hyphen-minus (`-1`) where the drawing may use a true minus.

### S13 state 1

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
Asset allocation
Oct 2026
Equity 94%
Debt 2%
Cash 4%
Market-cap split
Large 58%
Mid 24%
Small 14%
Other 4%
How the mix changed
last 6 months (more needs stored history)
Large-cap share, May to Oct. Month by month.
1
Sector weights vs category
| = category average
Banking & Fin.
31%
IT
12%
Healthcare
9%
Auto
8%
FMCG
7%
Capital Goods
6%
2
Sector rotation
12 months, weight change in points
N
D
J
F
M
A
M
J
J
A
S
O
Banking
+1
+1
+1
+1
+1
+1
+1
+1
IT
-1
-1
-1
-1
-1
-1
-1
Health
+1
+1
+1
+1
Auto
+1
+1
+1
+2
+1
+1
FMCG
-1
-1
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
div.m-two | grid-template-columns:1fr 1fr; margin-bottom:10px
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div.m-stack |
div.m-stackl |
span |
span |
span |
b | font-size:10px
div.m-stack | margin-top:4px
div.m-stackl |
span |
span |
span |
span |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
svg.m-chart |
p.m-note |
i.mn |
div.m-two | grid-template-columns:1fr 1.3fr
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div | display:grid; grid-template-columns:80px 1fr 34px; gap:6px; align-items:center; font-size:9.5px; margin:4px 0
span |
div.m-bar | position:relative; margin:0
b | text-align:right
div | display:grid; grid-template-columns:80px 1fr 34px; gap:6px; align-items:center; font-size:9.5px; margin:4px 0
span |
div.m-bar | position:relative; margin:0
b | text-align:right
div | display:grid; grid-template-columns:80px 1fr 34px; gap:6px; align-items:center; font-size:9.5px; margin:4px 0
span |
div.m-bar | position:relative; margin:0
b | text-align:right
div | display:grid; grid-template-columns:80px 1fr 34px; gap:6px; align-items:center; font-size:9.5px; margin:4px 0
span |
div.m-bar | position:relative; margin:0
b | text-align:right
div | display:grid; grid-template-columns:80px 1fr 34px; gap:6px; align-items:center; font-size:9.5px; margin:4px 0
span |
div.m-bar | position:relative; margin:0
b | text-align:right
div | display:grid; grid-template-columns:80px 1fr 34px; gap:6px; align-items:center; font-size:9.5px; margin:4px 0
span |
div.m-bar | position:relative; margin:0
b | text-align:right
i.mn |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div.m-heat | grid-template-columns:54px repeat(12,1fr)
span | text-align:center
span | text-align:center
span | text-align:center
span | text-align:center
span | text-align:center
span | text-align:center
span | text-align:center
span | text-align:center
span | text-align:center
span | text-align:center
span | text-align:center
span | text-align:center
span |
i | background:rgba(34,197,94,0.40); color:#fff
i | background:rgba(34,197,94,0.40); color:#fff
i | background:rgba(34,197,94,0.40); color:#fff
i | background:rgba(34,197,94,0.40); color:#fff
i | background:rgba(34,197,94,0.40); color:#fff
i | background:rgba(34,197,94,0.40); color:#fff
i | background:rgba(34,197,94,0.40); color:#fff
i | background:rgba(34,197,94,0.40); color:#fff
span |
i | background:rgba(229,72,77,0.40); color:#fff
i | background:rgba(229,72,77,0.40); color:#fff
i | background:rgba(229,72,77,0.40); color:#fff
i | background:rgba(229,72,77,0.40); color:#fff
i | background:rgba(229,72,77,0.40); color:#fff
i | background:rgba(229,72,77,0.40); color:#fff
i | background:rgba(229,72,77,0.40); color:#fff
span |
i | background:rgba(34,197,94,0.40); color:#fff
i | background:rgba(34,197,94,0.40); color:#fff
i | background:rgba(34,197,94,0.40); color:#fff
i | background:rgba(34,197,94,0.40); color:#fff
span |
i | background:rgba(34,197,94,0.40); color:#fff
i | background:rgba(34,197,94,0.40); color:#fff
i | background:rgba(34,197,94,0.40); color:#fff
i | background:rgba(34,197,94,0.60); color:#fff
i | background:rgba(34,197,94,0.40); color:#fff
i | background:rgba(34,197,94,0.40); color:#fff
span |
i | background:rgba(229,72,77,0.40); color:#fff
i | background:rgba(229,72,77,0.40); color:#fff
i.mn |

Notes:
1. Asset and market-cap split, with how the mix moved month by month. Only as far back as stored history allows.
2. Sector weights against the category average (the tick). Category average is computed from the same month’s holdings.
3. Rotation grid. Added, increased, reduced or exited sectors by month; 12, 24 and 36 month views need 36 months of stored holdings (Q18).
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

All strings by key in `exploreCopy.ts` (read-only for you). The numbers, names and dates in the mockup are illustrative: they come from the API, never from copy. A string the mockup shows that has no key is reported under "strings flagged NEW" and left out of the code. H4-RT2 added every key below, each pinned by an exact-match test, in the exported object `exploreAllocationCopy` at the end of `exploreCopy.ts` (not a namespace of `exploreCopy`); the owner approved all NEW wording on 8 Dec.

**Mockup strings (S13), by key:** `assetTitle` "Asset allocation"; `assetLabels` `{ equity: "Equity {pct}", debt: "Debt {pct}", cash: "Cash {pct}", other: "Other {pct}" }`; `capTitle` "Market-cap split"; `capLabels` `{ large: "Large {pct}", mid: "Mid {pct}", small: "Small {pct}", other: "Other {pct}" }`; `mixTitle` "How the mix changed"; `mixSubLimited` "last {n} months (more needs stored history)"; `mixCaption` "Large-cap share, {from} to {to}. Month by month." (the drawing's note, with full month labels); `vsTitle` "Sector weights vs category"; `vsLegend` "| = category average"; `rotationTitle` "Sector rotation"; `rotationSub` "{n} months, weight change in points". From S8 d: `exploreCopy.states.holdingsUnavailable` and `exploreCopy.states.sectionUnavailable`.

**NEW keys already in `exploreAllocationCopy` (read the file for the exact text):** `mixSub`, `mixChartName`, `historyFrom`, `vsDifference` "{pts} pts vs category", `vsChartName`, `vsCaption`, `vsReasons` (`pool_under_minimum`, `no_equity_holdings`, `metrics_not_ready`), `monthsOptions` (`12`, `24`, `36`), `rotationChartName`, `rotationCaption`.

**Formatters (never hand-format a figure):** shares in the stacked bars, the mix and the sector weights `formatPercent(v, { digits: 0 })` from `@/lib/format`; the difference `formatPoints(v, { digits: 1 })` and the rotation cell `formatPoints(v, { digits: 0 })` from `../exploreFormat`; months `monthLabel` from `./MonthPicker`. A zero share has **no item** (decision, tests A2 and A3).

**Copy-key requests: none.** The `SectionState` label is `exploreAllocationCopy.assetTitle` (the nearest approved title; a better label such as "Allocation and sectors" would be a NEW key, not requested); the unavailable state's title is the same key.

## 5. DOM, test ids, buttons, roles

**Files** (under `frontend/src/features/explore/`): new `components/AllocationCard.tsx` (named export `AllocationCard`, props exactly `AllocationCardProps` from the read-only `components/AllocationCard.props.ts`: `{ schemeId: string }`); new `components/SectorRotation.tsx` (named export `SectorRotation`, props exactly `SectorRotationProps` from `components/SectorRotation.props.ts`: `{ rotation: SectorHistory["rotation"]; months: SectorMonths; onMonths: (months: SectorMonths) => void }`). Edit `ExploreFundPage.tsx` for the mount only (below).

**How the data reaches the card.** The card fetches by itself: it calls the `api.ts` function named in section 5 directly (never through `useExploreSection`, never `fetch`), with its own `AbortController` per `schemeId`; a new `schemeId` aborts the old call and refetches; an aborted call is never shown as a failure; Retry calls again. The tests spy on the `api` module (`vi.spyOn(api, "<name>")`), so import the function by name from `../api` and call it as `<name>(...)`. **Loading and failure** use the shared `SectionState` (`@/features/individual-fund/components/SectionState`, import only) wrapped in an element that carries the card's `-loading` or `-error` test id, inside the card root, so a sibling element on the page is never affected; failure shows a button named `Retry` (it is `SectionState`'s own). **Colour is never the only cue.** Set a `data-tone` attribute (`pos`, `neg`) **only** on an element whose own text contains one of `+ - ▲ ▼ = ≠` (the closing test of each card fails otherwise); choose the tone from the **displayed** text (a value that rounds to `0` or `0.0` is neutral and gets no `data-tone`). Words such as New, Exited, No change and a dash carry no `data-tone`: colour them from the element's `data-kind` instead. **No score and no rank** anywhere in the card (no text matching `rank` or `score`, no `ex-score-` element).

**Data flow (AllocationCard).** The card owns the choice `months` (state, starts at `12`). It calls `getFundSectors(schemeId, months, signal)` on mount and **again each time `months` changes** (the first call is `(schemeId, 12, signal)`, the next after choosing 24 is `(schemeId, 24, signal)`). **Choosing a window is optimistic:** the pressed button changes at once and the previous result stays on screen while the new call runs (the test presses the button and checks `aria-pressed` before the response arrives); the skeleton `ex-sector-loading` appears only on the **first** load and for a new `schemeId` (which resets `months` to 12 and refetches). A rejected call shows `ex-sector-error` in place of the content (Retry repeats the call for the current `months`). A new `schemeId` aborts the old call and refetches.

**Payload (`SectorHistory`; golden `sector_history.json`; wire names):** `requested_months, months_returned, limited, history_from (nullable), months[] { month, source, asset_mix { equity, debt, cash, other }, market_cap { large, mid, small, other }, sectors[] { sector, weight } }` (**oldest first**), `rotation { months[] (oldest first), sectors[] { sector, changes[] (one per rotation month) } }`, `vs_category`: `{ status: "ready", as_of_month, pool_size, sectors[] { sector, weight, category_average, difference } }` or `{ status: "unavailable", reason, pool_size }`. Unavailable (whole payload): `{ status: "unavailable", reason: "no_holdings" }`. A field this packet names that is missing from the payload: stop and report.

**Root:** `ex-sector-card` (rendered in every state; it holds the loading, error and unavailable regions too). Inside it, ready: four cards in two rows as in section 3. The **latest month** is the **last** entry of `months`.

**Asset allocation and market-cap split (card a):** `h3` `assetTitle` with, beside it, the latest month as `monthLabel(month)` in **its own element with nothing else in it** (the test finds it by exact text). One stacked bar for `asset_mix`, then a legend of `ex-sector-asset-item` elements (`data-key` = `equity`, `debt`, `cash`, `other`, in that order) whose **entire text is exactly** `assetLabels[key]` with `{pct}` = `formatPercent(value, { digits: 0 })` (a colour swatch is an element with no text). **A key whose share is zero has no segment and no item.** Then the small heading `capTitle` and the same pattern for `market_cap` with `ex-sector-cap-item` (`large`, `mid`, `small`, `other`; text `capLabels[key]`). Segment widths are the shares. The two stacked bars need no `role="img"` (the legend items carry the numbers as text, and the bars are decorative: `aria-hidden`).

**How the mix changed (card b):** a `figure` `ex-sector-mix` holding the `h3` `mixTitle`, the sub-line (`mixSubLimited` with `{n}` when `limited` is true, otherwise `mixSub` with `{n}`; `{n}` is the **number of points drawn**), one descendant with `role="img"` and `aria-label` = `mixChartName` containing the bars, and one `figcaption` whose text is exactly `mixCaption` with `{from}` and `{to}` = `monthLabel` of the first and last point drawn. **Only the last six entries of `months` are drawn** (fewer when there are fewer); one bar per month, `data-testid="ex-sector-mix-point"`, `data-month` = the month, bar height = that month's `market_cap.large` on a fixed 0 to 100 percent axis (an honest axis; no value labels, the drawing has none). Beside it, `ex-sector-history-from` (`historyFrom` with `monthLabel(history_from)`) **only when `limited` is true and `history_from` is not null**; absent otherwise.

**Sector weights vs category (card c):** a `figure` `ex-sector-vs` with the `h3` `vsTitle`, the legend text `vsLegend`, one `role="img"` element (`aria-label` = `vsChartName`) holding the rows, and one `figcaption` exactly `vsCaption`. When `vs_category.status` is `ready`: one `ex-sector-vs-row` per `vs_category.sectors` entry **in API order** (`data-sector` = the sector), each showing the sector name (as sent), a track with a fill (the fund's `weight`) and a tick (the `category_average`) on one shared scale, the weight as `formatPercent(weight, { digits: 0 })`, and `vsDifference` with `{pts}` = `formatPoints(difference, { digits: 1 })`. The scale is not drawn in the mockup: **decision** use one scale for all rows, the full track = the largest `weight` or `category_average` among the rows rounded up to the next multiple of 5 points. When it is `unavailable`: **no figure**; a single paragraph `ex-sector-vs-unavailable` whose text is exactly `vsReasons[reason]` (the other three cards still render).

**Sector rotation (card d, the component `SectorRotation`):** a `figure` `ex-sector-rotation` holding the `h3` `rotationTitle`, the sub-line `rotationSub` with `{n}` = the `months` prop, a `div` `ex-sector-rotation-months` with `role="group"` (labelled by the heading) holding **three buttons** named exactly `monthsOptions[12]`, `[24]`, `[36]`, each with `aria-pressed` = whether it equals the `months` prop (controlled: the component keeps no state of its own); clicking one calls `onMonths(12 | 24 | 36)` once. Then one descendant with `role="img"` and `aria-label` = `rotationChartName` holding the grid, and one `figcaption` exactly `rotationCaption`. The grid: one head per `rotation.months` entry in order, `data-testid="ex-sector-rotation-head"`, `aria-label` = `monthLabel(month)`, visible text **only the first letter** of `monthLabel(month)`; one row per `rotation.sectors` entry in API order, `ex-sector-rotation-row` (`data-sector`), the sector name, then one cell per month `ex-sector-rotation-cell` (`data-month` = the month, text exactly `formatPoints(value, { digits: 0 })`). Cell tint from the **displayed** text: starts with `+` is `--pos-bg` with `--pos-text`, starts with `-` is `--neg-bg` with `--neg-text` (both with `data-tone`), anything else (`0`) is `--ui-card` with `--ui-text-muted` and **no** `data-tone`. One fixed tint per sign (the drawing does not scale the colour by size).

**Whole-group unavailable (`no_holdings`):** `ex-sector-unavailable` wraps `SectionUnavailable` (`./SectionUnavailable`, import only) with `title` = `assetTitle` (decision) and the default headline and sentence; **none of the four cards is rendered** (test A10: no `ex-sector-mix`).

**The mount (this card, `ExploreFundPage.tsx`).** In the tab-panel loop add one block: the panel whose `tab.key` is `"portfolio"` renders `<AllocationCard schemeId={schemeId} />` **after** X4-17's `<HoldingsTracker />` block (the mount test checks the order: tracker first). One import and one line; `schemeId` already exists in the component. Do not edit `fundTabs.ts`, the Overview branch, the tab bar or `READY_TABS`. **Parallel edits of `ExploreFundPage.tsx`:** other X4 cards (RT1, RT3, RT4 groups) add their own one-line blocks to the same tab-panel loop. Add only your own block, as a separate sibling line, and touch nothing else in the file; Claude resolves the textual merge conflicts in the integration step.

## 6. States table

| State | Trigger (test input) | What shows | Reference |
|---|---|---|---|
| ready, default | golden `sector_history.json` (4 months, `limited: true`, three sectors, rotation over 3 months) | the four cards: `Oct 2026`, `Equity 90%`, `Debt 6%`, `Cash 4%`, `Large 76%`, `Mid 14%`, `Other 10%`; four mix bars; `History from Jul 2026`; three weight rows; three rotation rows | S13 |
| the call | mount | `getFundSectors(ID, 12, AbortSignal)` | none |
| zero share | `other` 0 in asset mix, `small` 0 in market cap | no item, no segment | S13 |
| short mix history | `limited: true`, 4 months | sub-line `last 4 months (more needs stored history)`; four points; caption `Large-cap share, Jul 2026 to Oct 2026. Month by month.` | S13 |
| long mix history | 9 months, `limited: false` | only the last six points; `last 6 months`; no history line | S13 |
| sectors vs category | golden `vs_category` (Banking, IT, FMCG) | three rows in API order: name, `43%`, `+19.2 pts vs category`; IT `33%`, `+2.5 pts vs category`; FMCG `14%`, `-21.7 pts vs category` | S13 |
| category comparison unavailable | `pool_under_minimum`, `no_equity_holdings`, `metrics_not_ready` | the matching `vsReasons` sentence in `ex-sector-vs-unavailable`; the other three cards stay | none |
| rotation | golden `rotation` (3 months: Aug, Sep, Oct 2026) | heads `A`, `S`, `O` (accessible names `Aug 2026` and so on), rows Banking `+1 +1 +1`, IT `+1 +1 +1`, FMCG `-2 -2 -2` | S13 |
| choose a window | press `24 months` | `onMonths(24)`; in the card the second call is `getFundSectors(ID, 24, AbortSignal)` and that button is pressed at once; the old result stays meanwhile | none |
| no holdings | whole payload `unavailable`, `no_holdings` | `SectionUnavailable` in `ex-sector-unavailable`; no card | S8 d |
| loading | first call pending | skeleton in `ex-sector-loading`; no figure; a sibling element stays | none |
| failed | the call rejects | `SectionState` error with Retry in `ex-sector-error`; Retry calls again | none |
| new scheme | rerender with another `schemeId` | `getFundSectors(NEW_ID, 12, AbortSignal)` | none |
| no score, no rank | golden | no text `rank` or `score`, no `ex-score-` element, every `data-tone` text carries a sign | none |

### Open points (hidden or decided here; nothing else is hidden)
1. **The window buttons.** S13 draws no 12/24/36 control, only the sub-line `12 months` (note 3 says the longer views need 36 months of stored holdings). The three buttons come from test A9 and the approved `monthsOptions`; they are always shown, and a short history is stated by the sub-line (`mixSubLimited`) and `History from {month}`, never by hiding a button.
2. **Zero cells.** The drawing shows an empty grey cell for no change; the test needs `0`. Built as `0` in muted text.
3. **Sector names are the API's** (the drawing's `Banking & Fin.` and `Health` are illustrative). Long names wrap inside their column; no truncation.
4. **All rows the API sends.** The drawing shows six sector-weight rows and eight rotation rows; the app shows every row of `vs_category.sectors` and `rotation.sectors` in API order (the API decides how many and which).
5. **The vs-category scale is not drawn.** Decided above (shared scale, next multiple of 5 points); report it under differences.
6. **`vs_category.as_of_month` and `pool_size` are not shown.** No drawing or string uses them.
7. **Series colours.** Per `token-map.md`: asset mix equity `--pos`, debt `--c3`, cash and other: the drawing's grey `#9B9B9B` has no exact token, so use `--ui-text-muted` at 0.8 opacity for cash and `--c5` for `other`; market cap large `--c2` (the drawing's teal), mid `--c3`, small `--c6` (the nearest to the drawing's amber `#F59E0B`; **named difference**), other `--ui-text-muted` at 0.8 opacity; the large-cap bars `--c2`; the vs-category fill `--pos` and tick `--ui-text` as drawn. List every one of these under "tokens escalated" so the owner accepts them once.
8. **Where `role="img"` sits.** The three drawn areas are inside a `role="img"` element (the tests need it), so their cell texts are not read one by one by a screen reader; the figcaption states the meaning in plain words and the legend items of the stacked bars are ordinary text. Test ids and attributes stay on the real elements.
9. **Pending window change.** The previous result stays on screen while the new call runs (decision from test A9); a failed window change replaces the content with the error and Retry.
10. **Spacing.** The card root sets `margin-top: var(--space-4)` (it always follows the tracker in the panel); inside, rows are separated by `--space-3`. Claude may replace this with a panel gap at integration.
11. **The three mount proofs** (section 10) cannot pass in this lane alone.

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (boxes below; the content column is 1232 px). Row 1 is two equal columns with a `--space-3` gap (the drawing's `m-two`: cards 611 px wide); row 2 is columns in the ratio 1 : 1.3 (vs-category left, rotation right), same gap, `--space-3` between the rows. Each card: radius `--radius-lg`, padding `--space-4`, heading row (h3 left, sub-line right in muted caption role). Stacked bars: 10 px high pills (full width of the card, `999px` radius as the app's other pills), segments with a 2 px gap; the legend below them is caption role in `--ui-text-muted` with a 10 px (`--space-3`) gap between items; the market-cap block sits under the asset block with the small bold heading between (caption role, weight 600). The mix chart is about 160 px high at 1440; six bars of equal width with small gaps and a 2 px radius, baseline a hairline in `--ui-divider`. The vs-category rows are a three-column grid (name 80 px wide in the drawing and allowed to grow to the longest name up to 40 percent, track flexible with a 7 px high pill in `--ui-divider`, the weight right-aligned in 34 px); the tick is 2 px wide and taller than the track (`--ui-text`). The rotation grid is `54 px` label column plus one equal column per month with 2 px gaps; cells are square-ish (about 22 px high in the drawing), text in the caption role centred; the head letters are caption role in `--ui-text-muted`. The window buttons sit on the right of the rotation heading row (secondary small buttons; the pressed one uses the app's selected style, for example `--ui-card` background with `--ui-text`). Desktop only; at narrower widths the rows stack into one column and the rotation grid scrolls horizontally.

### S13 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 839 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 839 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-two | 175 | 507 | 1232 | 358 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-two | 175 | 244 | 1232 | 237 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 796 | 244 | 611 | 227 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-side | 33 | 59 | 132 | 805 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-chart | 812 | 281 | 579 | 163 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 175 | 682 | 531 | 173 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card | 175 | 244 | 611 | 146 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card | 175 | 507 | 531 | 155 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-heat | 191 | 719 | 499 | 122 | 8.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-tabs | 175 | 194 | 1232 | 38 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 16px |
| m-disc | 18 | 887 | 518 | 56 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 346 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tl | 182 | 201 | 601 | 24 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 258 | 579 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 812 | 258 | 579 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 342 | 17 | 416 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 521 | 499 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 696 | 499 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tags | 221 | 160 | 300 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 69 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| on nw | 33 | 115 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 812 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 840 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |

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

Every control is a real button, link or native form control with a visible label or `aria-label`; focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. A region whose data is unavailable renders its state, never an empty box. Colour never carries meaning alone: every signed or directional figure carries `+`, `-`, `▲` or `▼` in its text. Each chart is a `<figure>` holding exactly one descendant with `role="img"` and the `aria-label` named in section 5 (the drawn bars or grid sit inside it) and exactly one `<figcaption>` whose text equals the caption key; titles, controls and legends sit inside the figure but outside the `role="img"` element. Skeleton and loading regions are `role="status"`, failure is `role="alert"` (both are `SectionState`'s). The window choice is a `role="group"` of toggle buttons with `aria-pressed` (not tabs, not radios); the buttons are keyboard-operable and the focus ring is `--ui-focus`; the rotation heads keep the full month as `aria-label`; the stacked bars' numbers are in the legend text, so nothing depends on colour or on the `role="img"` element; `ex-sector-vs-unavailable` is a normal paragraph.

## 10. Red tests and fixtures

Red tests (Codex, handoff H4-RT2, **merged on `batch/x4`**: commit `4bee4985`, merge `312098ae`; all under `frontend/src/features/explore/`): `components/AllocationCard.test.tsx` (A1 to A11 and a closing test: no score or rank text, every tone has a sign), `components/SectorRotation.test.tsx` (A8 and A9 for the component alone), the `exploreAllocationCopy` case of `exploreCopy.test.ts`, and the mount test `ExploreFundPage.x4rt2.mount.test.tsx` (M1 to M3, shared with X4-17 and X4-21). Contracts (read-only): `components/AllocationCard.props.ts`, `components/SectorRotation.props.ts`. Fixture: only the golden `fixtures/sector_history.json`; every variant is built inside the test from `structuredClone` and checked with `sectorHistorySchema`.

Named proofs to read before building: **A2/A3** the legend items' whole text equals the label with the percent and a zero share has no item; **A4** `ex-sector-mix` is a `FIGURE` with a `role="img"` descendant named `mixChartName`, a `figcaption` whose text is the caption, the title and sub in its text, and a 9-month variant draws only the last six points; **A5** the history line appears only when `limited`; **A6** `ex-sector-vs` rows in API order with name, weight and the difference sentence; **A7** the three unavailable reasons give the sentence and keep the other cards; **A8** the rotation figure (heads with first letter and `aria-label`, rows and cells in API order, cell text `formatPoints(v, { digits: 0 })`); **A9** three buttons, the click calls `onMonths(24)`, `aria-pressed` follows the prop, and in the card the second api call is `(ID, 24, AbortSignal)` **and the button is pressed immediately after the call, before the data swap** (do not show the skeleton on a window change); **A10** the whole-group unavailable state; **A11** loading, failure, retry and a new `schemeId` (`(OTHER_ID, 12, AbortSignal)`); **the closing test** forbids `rank` and `score` text and any `data-tone` element without a sign character.

**What can and cannot go green in your lane:** the mount test M1 needs the tracker (X4-17), M2 needs the AUM card (X4-21), and M3 needs both. **In this lane M1, M2 and M3 stay red until the siblings are merged.** Do not stub, copy or fake them; run the mount test, report M1 to M3 with the one-line failure of each, and name the missing sibling. Tests of other X4 cards also exist on your branch and fail for their missing components; ignore them and run only the files named in section 12.

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/explore/components/AllocationCard.tsx` and `frontend/src/features/explore/components/SectorRotation.tsx`. Allowed to edit: `frontend/src/features/explore/ExploreFundPage.tsx` (the mount only, section 5: one import and one panel block). Allowed to import, read-only: `components/MonthPicker.tsx` (`monthLabel` only), `components/SectionUnavailable.tsx`, `@/features/individual-fund/components/SectionState`, `exploreFormat.ts`, `@/lib/format`, `api.ts`, `types.ts`, `exploreCopy.ts`. Allowed: only the files named in this section. Forbidden: everything else, in particular **every test file and every `*.props.ts` contract** (`components/*.test.tsx`, `ExploreFundPage.x4rt*.mount.test.tsx`, `exploreCopy.test.ts`, `components/*.props.ts`), `exploreCopy.ts`, `types.ts`, `api.ts`, `exploreFormat.ts`, `exploreTerms.ts`, `fundTabs.ts` (the tabs' `ready` flags are Claude's flip at integration; the mount test mocks them), `components/SortableTable.tsx`, `components/MonthPicker.tsx` (import only), the fixtures, `frontend/src/shell/**`, `frontend/src/features/individual-fund/**` (read it, import from it, never edit it; this includes `SectionState` and `FundPageFrame`), `backend/**`, `components/OverviewTab.tsx` and any existing screen. A string, type, helper or file you need and cannot find is reported, not added. A file you need outside the list is reported, not edited.

## 12. Commands

Only these (the lane name resolves to `C:\Users\Dell\ag-explore-x4-sectors`, through the `ag-explore-*` rule of the script): `wave-fe-check.sh ag-explore-x4-sectors test src/features/explore/components/AllocationCard.test.tsx src/features/explore/components/SectorRotation.test.tsx src/features/explore/ExploreFundPage.x4rt2.mount.test.tsx src/features/explore/exploreCopy.test.ts`, `wave-fe-check.sh ag-explore-x4-sectors types` (errors `TS2307` for other cards' missing components are expected; any other error is yours), `wave-fe-check.sh ag-explore-x4-sectors lint src/features/explore/components/AllocationCard.tsx src/features/explore/components/SectorRotation.tsx src/features/explore/ExploreFundPage.tsx`, and `wave-fe-check.sh ag-explore-x4-sectors build` at the end. No other command, and no `git` command.

## 13. Report block

```
ANTIGRAVITY REPORT: X4-18
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x4-sectors (branch ag/x4-sectors, cut from batch/x4). Read this packet top to bottom, then the red tests listed in section 10 (they are already on your branch; never edit them, any *.props.ts file, exploreCopy.ts or any file outside section 11). Show AllocationCard.test.tsx and SectorRotation.test.tsx failing, build only the allowed files (SectorRotation.tsx first, then AllocationCard.tsx, then the one-line mount in ExploreFundPage.tsx, after the holdings tracker's line if it is there) until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. The mount proofs M1 to M3 need the sibling cards X4-17 and X4-21 and stay red in your lane: report them, never fake the siblings. Build only the regions named in section 3; the mockup wins over every sentence in the packet, but a red test wins over the mockup (the packet names where); if the mockup and a decision disagree, or a field or string is missing, stop and report. No literal colours, sizes, radii or spacing: tokens only. Every visible string comes from exploreAllocationCopy or exploreCopy.states by key: never type a string literal into a component; a string with no key is left out and reported. Never compute a number on the client except the bar and tick positions: show what the API sends through the formatters in section 4.
```

## Appendix A. Reference markup (verbatim, light)

### S13 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; Flexi Cap &rsaquo; <b>Meridian Flexi Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">ME</i><div><h1 style="font-size:16px">Meridian Flexi Cap Fund</h1><div class="m-tags"><span class="m-pill">Direct</span><span class="m-pill">Growth</span><span class="m-pill">Flexi Cap</span><span class="m-pill">Meridian Mutual Fund</span></div></div></div><div style="display:flex;gap:6px"><span class="m-btn ol">&#9734; Add to watchlist</span><span class="m-btn ol">+ Add to compare</span></div></div><div class="m-tabs"><div class="m-tl"><span class="m-tp">Overview</span><span class="m-tp on">Portfolio</span><span class="m-tp">Performance</span><span class="m-tp">Risk</span><span class="m-tp">AUM &amp; Flows</span><span class="m-tp">Fund Manager</span><span class="m-tp">Expenses</span><span class="m-tp">News</span><span class="m-tp">Scheme Details</span></div><span class="m-seg"><span class="on">Simple</span><span>Detailed</span></span></div><div class="m-two" style="grid-template-columns:1fr 1fr;margin-bottom:10px"><div class="m-card" ><div class="m-ch"><h3>Asset allocation</h3><span class="m-sub">Oct 2026</span></div><div class="m-stack"><i style="width:94%;background:var(--a-pos)"></i><i style="width:2%;background:#2563EB"></i><i style="width:4%;background:#9B9B9B"></i></div><div class="m-stackl"><span>Equity 94%</span><span>Debt 2%</span><span>Cash 4%</span></div><b style="font-size:10px">Market-cap split</b><div class="m-stack" style="margin-top:4px"><i style="width:58%;background:#0D9488"></i><i style="width:24%;background:#2563EB"></i><i style="width:14%;background:#F59E0B"></i><i style="width:4%;background:#9B9B9B"></i></div><div class="m-stackl"><span>Large 58%</span><span>Mid 24%</span><span>Small 14%</span><span>Other 4%</span></div></div><div class="m-card" ><div class="m-ch"><h3>How the mix changed</h3><span class="m-sub">last 6 months (more needs stored history)</span></div><svg class="m-chart" viewBox="0 0 320 90" role="img" aria-label="Illustrative chart"><line x1="10" y1="80" x2="316" y2="80" stroke="var(--a-div)"/><rect x="12.0" y="40.0" width="46.0" height="40.0" rx="2" fill="#0D9488"/><rect x="62.0" y="38.0" width="46.0" height="42.0" rx="2" fill="#0D9488"/><rect x="112.0" y="35.0" width="46.0" height="45.0" rx="2" fill="#0D9488"/><rect x="162.0" y="30.0" width="46.0" height="50.0" rx="2" fill="#0D9488"/><rect x="212.0" y="28.0" width="46.0" height="52.0" rx="2" fill="#0D9488"/><rect x="262.0" y="24.0" width="46.0" height="56.0" rx="2" fill="#0D9488"/></svg><p class="m-note">Large-cap share, May to Oct. Month by month.</p></div></div><i class="mn">1</i><div class="m-two" style="grid-template-columns:1fr 1.3fr"><div class="m-card" ><div class="m-ch"><h3>Sector weights vs category</h3><span class="m-sub">| = category average</span></div><div style="display:grid;grid-template-columns:80px 1fr 34px;gap:6px;align-items:center;font-size:9.5px;margin:4px 0"><span>Banking &amp; Fin.</span><div class="m-bar" style="position:relative;margin:0"><i style="width:62%;background:var(--a-pos)"></i><u style="position:absolute;left:58%;top:-2px;bottom:-2px;width:2px;background:var(--a-ink)"></u></div><b style="text-align:right">31%</b></div><div style="display:grid;grid-template-columns:80px 1fr 34px;gap:6px;align-items:center;font-size:9.5px;margin:4px 0"><span>IT</span><div class="m-bar" style="position:relative;margin:0"><i style="width:24%;background:var(--a-pos)"></i><u style="position:absolute;left:30%;top:-2px;bottom:-2px;width:2px;background:var(--a-ink)"></u></div><b style="text-align:right">12%</b></div><div style="display:grid;grid-template-columns:80px 1fr 34px;gap:6px;align-items:center;font-size:9.5px;margin:4px 0"><span>Healthcare</span><div class="m-bar" style="position:relative;margin:0"><i style="width:18%;background:var(--a-pos)"></i><u style="position:absolute;left:14%;top:-2px;bottom:-2px;width:2px;background:var(--a-ink)"></u></div><b style="text-align:right">9%</b></div><div style="display:grid;grid-template-columns:80px 1fr 34px;gap:6px;align-items:center;font-size:9.5px;margin:4px 0"><span>Auto</span><div class="m-bar" style="position:relative;margin:0"><i style="width:16%;background:var(--a-pos)"></i><u style="position:absolute;left:10%;top:-2px;bottom:-2px;width:2px;background:var(--a-ink)"></u></div><b style="text-align:right">8%</b></div><div style="display:grid;grid-template-columns:80px 1fr 34px;gap:6px;align-items:center;font-size:9.5px;margin:4px 0"><span>FMCG</span><div class="m-bar" style="position:relative;margin:0"><i style="width:14%;background:var(--a-pos)"></i><u style="position:absolute;left:12%;top:-2px;bottom:-2px;width:2px;background:var(--a-ink)"></u></div><b style="text-align:right">7%</b></div><div style="display:grid;grid-template-columns:80px 1fr 34px;gap:6px;align-items:center;font-size:9.5px;margin:4px 0"><span>Capital Goods</span><div class="m-bar" style="position:relative;margin:0"><i style="width:12%;background:var(--a-pos)"></i><u style="position:absolute;left:9%;top:-2px;bottom:-2px;width:2px;background:var(--a-ink)"></u></div><b style="text-align:right">6%</b></div></div><i class="mn">2</i><div class="m-card" ><div class="m-ch"><h3>Sector rotation</h3><span class="m-sub">12 months, weight change in points</span></div><div class="m-heat" style="grid-template-columns:54px repeat(12,1fr)"><span></span><span style="text-align:center">N</span><span style="text-align:center">D</span><span style="text-align:center">J</span><span style="text-align:center">F</span><span style="text-align:center">M</span><span style="text-align:center">A</span><span style="text-align:center">M</span><span style="text-align:center">J</span><span style="text-align:center">J</span><span style="text-align:center">A</span><span style="text-align:center">S</span><span style="text-align:center">O</span><span>Banking</span><i style="background:#C9C9C9;color:#fff"></i><i style="background:rgba(34,197,94,0.40);color:#fff">+1</i><i style="background:rgba(34,197,94,0.40);color:#fff">+1</i><i style="background:#C9C9C9;color:#fff"></i><i style="background:rgba(34,197,94,0.40);color:#fff">+1</i><i style="background:rgba(34,197,94,0.40);color:#fff">+1</i><i style="background:#C9C9C9;color:#fff"></i><i style="background:rgba(34,197,94,0.40);color:#fff">+1</i><i style="background:rgba(34,197,94,0.40);color:#fff">+1</i><i style="background:rgba(34,197,94,0.40);color:#fff">+1</i><i style="background:#C9C9C9;color:#fff"></i><i style="background:rgba(34,197,94,0.40);color:#fff">+1</i><span>IT</span><i style="background:#C9C9C9;color:#fff"></i><i style="background:rgba(229,72,77,0.40);color:#fff">-1</i><i style="background:#C9C9C9;color:#fff"></i><i style="background:rgba(229,72,77,0.40);color:#fff">-1</i><i style="background:#C9C9C9;color:#fff"></i><i style="background:rgba(229,72,77,0.40);color:#fff">-1</i><i style="background:rgba(229,72,77,0.40);color:#fff">-1</i><i style="background:#C9C9C9;color:#fff"></i><i style="background:rgba(229,72,77,0.40);color:#fff">-1</i><i style="background:#C9C9C9;color:#fff"></i><i style="background:rgba(229,72,77,0.40);color:#fff">-1</i><i style="background:rgba(229,72,77,0.40);color:#fff">-1</i><span>Health</span><i style="background:#C9C9C9;color:#fff"></i><i style="background:#C9C9C9;color:#fff"></i><i style="background:rgba(34,197,94,0.40);color:#fff">+1</i><i style="background:#C9C9C9;color:#fff"></i><i style="background:#C9C9C9;color:#fff"></i><i style="background:rgba(34,197,94,0.40);color:#fff">+1</i><i style="background:#C9C9C9;color:#fff"></i><i style="background:#C9C9C9;color:#fff"></i><i style="background:#C9C9C9;color:#fff"></i><i style="background:rgba(34,197,94,0.40);color:#fff">+1</i><i style="background:rgba(34,197,94,0.40);color:#fff">+1</i><i style="background:#C9C9C9;color:#fff"></i><span>Auto</span><i style="background:#C9C9C9;color:#fff"></i><i style="background:#C9C9C9;color:#fff"></i><i style="background:#C9C9C9;color:#fff"></i><i style="background:#C9C9C9;color:#fff"></i><i style="background:rgba(34,197,94,0.40);color:#fff">+1</i><i style="background:#C9C9C9;color:#fff"></i><i style="background:rgba(34,197,94,0.40);color:#fff">+1</i><i style="background:rgba(34,197,94,0.40);color:#fff">+1</i><i style="background:#C9C9C9;color:#fff"></i><i style="background:rgba(34,197,94,0.60);color:#fff">+2</i><i style="background:rgba(34,197,94,0.40);color:#fff">+1</i><i style="background:rgba(34,197,94,0.40);color:#fff">+1</i><span>FMCG</span><i style="background:#C9C9C9;color:#fff"></i><i style="background:#C9C9C9;color:#fff"></i><i style="background:rgba(229,72,77,0.40);color:#fff">-1</i><i style="background:#C9C9C9;color:#fff"></i><i style="background:#C9C9C9;color:#fff"></i><i style="background:#C9C9C9;color:#fff"></i><i style="background:#C9C9C9;color:#fff"></i><i style="background:rgba(229,72,77,0.40);color:#fff">-1</i><i style="background:#C9C9C9;color:#fff"></i><i style="background:#C9C9C9;color:#fff"></i><i style="background:#C9C9C9;color:#fff"></i><i style="background:#C9C9C9;color:#fff"></i></div></div><i class="mn">3</i></div></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo (existing SchemeLogo) instead of these initials; the logos cannot be used in this document. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p><ol><li>Asset and market-cap split, with how the mix moved month by month. Only as far back as stored history allows.</li><li>Sector weights against the category average (the tick). Category average is computed from the same month&rsquo;s holdings.</li><li>Rotation grid. Added, increased, reduced or exited sectors by month; 12, 24 and 36 month views need 36 months of stored holdings (Q18).</li></ol>
```

### S8 state 4

```html
<div class="m-wrap"><div class="m-app h300"><div class="m-card"><div class="m-ch"><h3>Top 10 holdings</h3></div><div style="text-align:center;padding:12px 8px"><b>Holdings not available yet</b><p class="m-note" style="margin-top:4px">This fund house&rsquo;s holdings file is not available to us yet. Other sections on this page are not affected.</p></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p></div><div>
```
