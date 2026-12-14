# Antigravity packet X1-15: Explore search (the dropdown on every Explore page)

**READY** (7 Dec 2026). Foundation (X1-13 a and b), the red tests of H1-RT1, the search API and golden (X1-5, with `variants` and the fit/held work) are merged into `batch/x1`. The owner closed the three open points on 7 Dec (section 6).

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x1-search`. Branch: `ag/x1-search`. New folder and project. Cut from `batch/explore-candidate after X1 is merged (until then `batch/x1`)`.

## 1. Status and parent
Plan `Docs/superpowers/plans/2026-12-07-explore-x1-search-fund-page-plan.md`, card X1-15, test id prefix `ex-search-`. Backend: Task X1-5 (`GET /explore/search`). Owner decisions: OD-1 to OD-7 in `decisions.md` (7 Dec). Manager and stock groups are off in the first release (the API returns them empty); the front end renders a group only when it has rows.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S2 | 1 | `Docs/orchestration/explore-mockups/S2/01-a-results-in-groups.html` | `Docs/orchestration/explore-mockups/S2/01-a-results-in-groups.png` | `Docs/orchestration/explore-mockups/S2/01-a-results-in-groups.tree.json` |
| S2 | 2 | `Docs/orchestration/explore-mockups/S2/02-b-no-results.html` | `Docs/orchestration/explore-mockups/S2/02-b-no-results.png` | `Docs/orchestration/explore-mockups/S2/02-b-no-results.tree.json` |
| S2 | 3 | `Docs/orchestration/explore-mockups/S2/03-c-only-fund-not-held.html` | `Docs/orchestration/explore-mockups/S2/03-c-only-fund-not-held.png` | `Docs/orchestration/explore-mockups/S2/03-c-only-fund-not-held.tree.json` |
| S22 | 1 | `Docs/orchestration/explore-mockups/S22/01-search-that-also-finds-managers-and-stocks.html` | `Docs/orchestration/explore-mockups/S22/01-search-that-also-finds-managers-and-stocks.png` | `Docs/orchestration/explore-mockups/S22/01-search-that-also-finds-managers-and-stocks.tree.json` |
| S9 | 1 | `Docs/orchestration/explore-mockups/S9/01-a-explore-home-typing-flexi.html` | `Docs/orchestration/explore-mockups/S9/01-a-explore-home-typing-flexi.png` | `Docs/orchestration/explore-mockups/S9/01-a-explore-home-typing-flexi.tree.json` |
| S9 | 5 | `Docs/orchestration/explore-mockups/S9/05-e-focused-nothing-typed.html` | `Docs/orchestration/explore-mockups/S9/05-e-focused-nothing-typed.png` | `Docs/orchestration/explore-mockups/S9/05-e-focused-nothing-typed.tree.json` |
| S9 | 6 | `Docs/orchestration/explore-mockups/S9/06-f-short-empty-and-error.html` | `Docs/orchestration/explore-mockups/S9/06-f-short-empty-and-error.png` | `Docs/orchestration/explore-mockups/S9/06-f-short-empty-and-error.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: the dropdown under the search box on every Explore page (`/explore`, `/explore/funds/:schemeId`, `/explore/search`); choosing a fund opens `/explore/funds/:schemeId` (`paths.explore.fund(id)`). Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

The mockup notes below each state are the region list: they are copied verbatim by the generator in the block for each state. Build only the dropdown, the search box states and their copy; the page around them belongs to other cards.

### S2 state 1

```text
Strings:
meri
×
Your funds
ME
Meridian Flexi Cap Fund
Direct · Flexi Cap · held by Ravi
You hold this
All funds
ME
Meridian Large Cap Fund
Direct · Large Cap · Meridian Mutual Fund
open
ME
Meridian Midcap Opportunities
Direct · Mid Cap · Meridian Mutual Fund
open
ME
Meridian Tax Saver (ELSS)
Direct · ELSS · Meridian Mutual Fund
open
⌄
See all 9 results
expand
Ask
M
Ask Mira about “meri”
soon
↑↓ move
Enter open
Esc close

Elements:
div.m-wrap |
div.m-app.h420 |
div.m-sbox.focus.nw | min-width:100%; padding:8px 11px; font-size:11px; position:relative
span.m-sic |
span.st |
span.m-car |
span.m-x |
div.m-dd.left | width:100%
div.g |
div.r.sel |
i.lg | background:#2563EB
span.l |
small |
span.t.go |
div.g |
div.r |
i.lg | background:#2563EB
span.l |
small |
span.t |
div.r |
i.lg | background:#2563EB
span.l |
small |
span.t |
div.r |
i.lg | background:#2563EB
span.l |
small |
span.t |
div.r |
span.ic.o |
span.l |
span.t |
div.g |
div.r |
span.ic.o |
span.l |
span.t |
div.foot |
span |
span |
span |

Notes:
```

### S2 state 2

```text
Strings:
zzq
×
No funds match “zzq”.
Try the fund house name, the fund name, or an ISIN such as INF…
Ask
M
Ask Mira about “zzq”
soon

Elements:
div.m-wrap |
div.m-app.h300 |
div.m-sbox.focus.nw | min-width:100%; padding:8px 11px; font-size:11px; position:relative
span.m-sic |
span.st |
span.m-car |
span.m-x |
div.m-dd.left | width:100%
div.msg |
b |
div.g |
div.r |
span.ic.o |
span.l |
span.t |

Notes:
```

### S2 state 3

```text
Strings:
nw flexi
×
Your funds
You do not hold any funds matching “nw flexi”.
All funds
NW
Northwind Flexi Cap Fund
Direct · Flexi Cap · Northwind Mutual Fund
open
NW
Northwind Flexi Cap Fund
Regular · Flexi Cap · Northwind Mutual Fund
open
One row per fund. The plan is chosen on the fund page.

Elements:
div.m-wrap |
div.m-app.h300 |
div.m-sbox.focus.nw | min-width:100%; padding:8px 11px; font-size:11px; position:relative
span.m-sic |
span.st |
span.m-car |
span.m-x |
div.m-dd.left | width:100%
div.g |
div.msg | color:var(--a-mut)
div.g |
div.r.sel |
i.lg | background:#8B5CF6
span.l |
small |
span.t |
div.r |
i.lg | background:#8B5CF6
span.l |
small |
span.t |
div.msg | font-size:9.5px; color:var(--a-mut)

Notes:
```

### S22 state 1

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
sample×
FUNDS
ME
Meridian Flexi Cap Fund
Direct · Flexi Cap · ₹98,120 Cr · 3Y 22.1%
HA
Harbor Flexi Cap Fund
Direct · Flexi Cap · ₹67,210 Cr · 3Y 20.4%
FUND MANAGERS
EM
Example Manager
Manages 3 schemes
STOCKS
SB
Sample Bank Ltd
Held by 214 funds · among funds with published holdings
FUND HOUSES
ME
Meridian Mutual Fund
38 funds
1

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
div.m-hero |
div.m-sbox.focus | max-width:440px; width:100%
span.m-sic |
div.m-dd | max-width:440px; margin-top:4px
b.m-t | font-size:9px
div.m-fund |
i.lg | background:#2563EB
span |
small |
div.m-fund |
i.lg | background:#0D9488
span |
small |
b.m-t | font-size:9px
div.m-fund |
i.lg | background:#7C3AED
span |
small |
b.m-t | font-size:9px
div.m-fund |
i.lg | background:#9B9B9B
span |
small |
b.m-t | font-size:9px
div.m-fund |
i.lg | background:#2563EB
span |
small |
i.mn |

Notes:
1. Two new groups. A manager row opens the manager tab of their first fund (until a manager page exists); a stock row opens the list of funds that hold it. Manager names need a clean list (no master table today); stocks use the stock master. Phase and data limits in section 7 and Q18, Q19.
```

### S9 state 1

```text
Strings:
Explore
Find funds, see how they work.
flexi
×
Funds
ME
Meridian Flexi Cap Fund
Direct · Flexi Cap · Meridian Mutual Fund
You hold this
HA
Harbor Flexi Cap Fund
Direct · Flexi Cap · Harbor Mutual Fund
open
CE
Cedar Flexi Cap Fund
Direct · Flexi Cap · Cedar Mutual Fund
open
⌄
See all 14 funds
expand
Categories
▦
Flexi Cap
44 funds with a recent price
browse
Learn
?
What is a Flexi Cap fund?
Category guide
read
Ask
M
Ask Mira about “flexi”
soon
↑↓ move
Enter open
Esc close

Elements:
div.m-wrap |
div.m-app.h480 |
div.m-hd | margin-bottom:8px
div |
h1 |
p |
div.m-sbox.focus.nw | min-width:100%; padding:8px 11px; font-size:11px; position:relative
span.m-sic |
span.st |
span.m-car |
span.m-x |
div.m-dd.left | width:100%
div.g |
div.r.sel |
i.lg | background:#2563EB
span.l |
small |
span.t.go |
div.r |
i.lg | background:#0F766E
span.l |
small |
span.t |
div.r |
i.lg | background:#B45309
span.l |
small |
span.t |
div.r |
span.ic.o |
span.l |
span.t |
div.g |
div.r |
span.ic.o |
span.l |
small |
span.t |
div.g |
div.r |
span.ic.o |
span.l |
small |
span.t |
div.g |
div.r |
span.ic.o |
span.l |
span.t |
div.foot |
span |
span |
span |

Notes:
```

### S9 state 5

```text
Strings:
Explore
Find funds, see how they work.
Search a fund, fund house or ISIN…
Recently opened
HA
Harbor Flexi Cap Fund
Opened today
open
NW
Northwind Flexi Cap Fund
Opened Mon
open
Try
▦
Browse all categories
go
▦
Browse fund houses
go
?
What is an expense ratio?
read
↑↓ move
Enter open
Esc close

Elements:
div.m-wrap |
div.m-app.h420 |
div.m-hd | margin-bottom:8px
div |
h1 |
p |
div.m-sbox.focus.nw | min-width:100%; padding:8px 11px; font-size:11px; position:relative
span.m-sic |
span.st.ph |
div.m-dd.left | width:100%
div.g |
div.r |
i.lg | background:#0F766E
span.l |
small |
span.t |
div.r |
i.lg | background:#7C3AED
span.l |
small |
span.t |
div.g |
div.r |
span.ic.o |
span.l |
span.t |
div.r |
span.ic.o |
span.l |
span.t |
div.r |
span.ic.o |
span.l |
span.t |
div.foot |
span |
span |
span |

Notes:
```

### S9 state 6

```text
Strings:
m
Type at least 2 letters, or paste an ISIN such as INF…
zzq
No funds match “zzq”.
Try the fund house name, the fund name, or an ISIN.
flexi
Search is unavailable.
Try again. You can keep typing.

Elements:
div.m-wrap |
div.m-app.h420 |
div.m-sbox.focus.nw | min-width:100%; padding:8px 11px; font-size:11px; position:relative
span.m-sic |
span.st |
span.m-car |
div.m-dd.left | width:100%
div.msg |
div.m-sbox.nw | min-width:100%; padding:8px 11px; font-size:11px; position:relative; margin-top:120px
span.m-sic |
span.st |
div.m-dd.left | width:100%
div.msg |
b |
div.m-sbox.nw | min-width:100%; padding:8px 11px; font-size:11px; position:relative; margin-top:96px
span.m-sic |
span.st |
div.m-dd.left | width:100%
div.msg |
b |

Notes:
```

## 4. Every string, verbatim

Every string is in `frontend/src/features/explore/exploreCopy.ts` (Codex, X1-13 part a), by key. The packet lists no new copy. A string you see in the mockup that has no key there is flagged NEW in your report and left out; you never type a literal in a component. Group headings: Your funds, All funds, Fund houses, Fund managers, Stocks. Row right-hand tags: "You hold this" and "open".

## 5. DOM, test ids, buttons, roles

Files and props (all under `frontend/src/features/explore/components/`): `FundSearchBox.tsx` `{ initialQuery?: string; autoFocus?: boolean; onNavigate?: (path: string) => void }` (wraps Combobox, `useDebouncedValue(q, 250)`, calls `searchFunds(q)` from `api.ts`); `SearchGroups.tsx` `{ groups: SearchResponse; onSelectFund: (id: string) => void }`; `FundResultRow.tsx` `{ row: FundRow; selected: boolean }` (uses `SchemeLogo`, `planPill`, `shortCategory`); `HeldBadge.tsx` `{ held: boolean }`. Test ids: `ex-search-box`, `ex-search-clear`, `ex-search-dropdown`, `ex-search-group-<key>`, `ex-search-row`, `ex-search-empty`, `ex-search-hint`, `ex-search-error`, `ex-held-badge`. Roles: `combobox` on the input, `listbox` on the dropdown, `option` on rows, `aria-activedescendant`, `aria-expanded`.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| results in groups | `search.json` with your_funds and all_funds rows | Your funds group, All funds group, held badge on held rows | S2 state 1 |
| no results | response with all groups empty and total_matches 0 | the empty text, no rows | S2 state 2 |
| only a fund not held | your_funds empty, one all_funds row | no Your funds heading | S2 state 3 |
| managers and stocks | response with manager and stock rows (flag-on fixture) | two extra groups | S22 state 1 |
| focused, nothing typed | input focused, empty | the focus ring and placeholder only | S9 state 5 |
| short, empty, error | q shorter than 2 (hint `type_more`), empty, and a failed request | the hint, the empty text, the error text with a retry | S9 state 6 |
| typing on the home | typing "flexi" | same dropdown under the home banner | S9 state 1 |

Decided by the owner on 7 Dec 2026 (decisions.md): (1) Fund house, manager and stock rows have no destination page in release 1: they render but are inert (`aria-disabled`) until X2 and X3. (2) Enter with no row selected goes to the hidden `/explore/search?q=` placeholder page. (3) The held badge says "You hold this" only; there is no `held_by` field, so the member-specific "held by <member>" text in the mockup is NOT built (drop it, report it as a named difference). (4) The hint text is `exploreCopy.typeMore` ("Type at least 2 letters to search."), not the mockup's longer sentence; the mockup's ISIN wording is not built.

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Container and dropdown widths come from the boxes below at 1440. The dropdown is as wide as the search box and sits directly under it (the mockup's `m-dd left` with `width:100%`); it scrolls inside, never the page; it is not sticky. At 1280 and 1536 the box keeps its width rule (fills its banner column) and the dropdown follows it.

### S2 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 420 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h420 | 16 | 42 | 1408 | 420 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-dd left | 34 | 98 | 1372 | 315 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 14px |
| r sel | 35 | 122 | 1370 | 39 | 11px 400 | rgb(17, 17, 17) | rgb(234, 251, 240) | 0px |
| r | 35 | 184 | 1370 | 39 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 35 | 223 | 1370 | 39 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 35 | 262 | 1370 | 39 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-sbox focus nw | 33 | 59 | 1374 | 33 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| r | 35 | 300 | 1370 | 30 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 35 | 354 | 1370 | 30 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 189 | 1274 | 29 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 228 | 1274 | 29 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 267 | 1274 | 29 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 127 | 1243 | 29 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| g | 35 | 99 | 1370 | 24 | 9px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| g | 35 | 161 | 1370 | 24 | 9px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| g | 35 | 330 | 1370 | 24 | 9px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| foot | 35 | 388 | 1370 | 24 | 9px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| st | 62 | 68 | 1319 | 15 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 361 | 1275 | 15 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 308 | 1265 | 15 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 468 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| t go | 1326 | 133 | 67 | 17 | 9px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 99px |
| t | 1348 | 307 | 45 | 17 | 9px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 99px |

### S2 state 2: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 300 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h300 | 16 | 42 | 1408 | 300 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-dd left | 34 | 98 | 1372 | 105 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 14px |
| msg | 35 | 99 | 1370 | 49 | 10.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| m-sbox focus nw | 33 | 59 | 1374 | 33 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| r | 35 | 172 | 1370 | 30 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| g | 35 | 148 | 1370 | 24 | 9px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| st | 62 | 68 | 1319 | 15 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 179 | 1275 | 15 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 348 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |

### S2 state 3: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 300 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h300 | 16 | 42 | 1408 | 300 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-dd left | 34 | 98 | 1372 | 195 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 14px |
| r sel | 35 | 180 | 1370 | 39 | 11px 400 | rgb(17, 17, 17) | rgb(234, 251, 240) | 0px |
| r | 35 | 219 | 1370 | 39 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| msg | 35 | 122 | 1370 | 35 | 10.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-sbox focus nw | 33 | 59 | 1374 | 33 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| msg | 35 | 258 | 1370 | 33 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 185 | 1274 | 29 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 224 | 1274 | 29 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| g | 35 | 99 | 1370 | 24 | 9px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| g | 35 | 157 | 1370 | 24 | 9px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| st | 62 | 68 | 1319 | 15 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 348 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |

### S22 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-hero | 175 | 116 | 1232 | 81 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 18px |
| m-dd | 1066 | 206 | 340 | 210 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 14px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-sbox focus | 194 | 147 | 1194 | 35 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| m-side | 33 | 59 | 132 | 254 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 838 | 518 | 56 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 1067 | 224 | 338 | 29 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 1067 | 252 | 338 | 29 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 1067 | 297 | 338 | 29 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 1067 | 342 | 338 | 29 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 1067 | 387 | 338 | 29 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 355 | 17 | 426 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 69 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| on nw | 33 | 115 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 261 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 288 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| m-sel | 1258 | 70 | 106 | 24 | 10px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 8px |
| m-btn ol | 1105 | 68 | 74 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| m-btn ol | 1187 | 68 | 64 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| tag open | 16 | 19 | 61 | 17 | 11px 500 | rgb(168, 97, 10) | rgb(251, 239, 217) | 99px |

### S9 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 480 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h480 | 16 | 42 | 1408 | 480 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-dd left | 34 | 143 | 1372 | 377 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 14px |
| r sel | 35 | 168 | 1370 | 39 | 11px 400 | rgb(17, 17, 17) | rgb(234, 251, 240) | 0px |
| r | 35 | 206 | 1370 | 39 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 35 | 245 | 1370 | 39 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 35 | 337 | 1370 | 39 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 35 | 400 | 1370 | 39 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-hd | 33 | 59 | 1374 | 37 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-sbox focus nw | 33 | 105 | 1374 | 33 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| r | 35 | 284 | 1370 | 30 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 35 | 462 | 1370 | 30 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 405 | 1276 | 29 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 211 | 1274 | 29 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 250 | 1274 | 29 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 342 | 1265 | 29 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 173 | 1243 | 29 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| g | 35 | 144 | 1370 | 24 | 9px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| g | 35 | 314 | 1370 | 24 | 9px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| g | 35 | 376 | 1370 | 24 | 9px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| g | 35 | 438 | 1370 | 24 | 9px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| foot | 35 | 496 | 1370 | 24 | 9px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| st | 62 | 114 | 1319 | 15 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 469 | 1275 | 15 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 291 | 1265 | 15 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 528 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| c | 255 | 17 | 258 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |

### S9 state 5: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 420 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h420 | 16 | 42 | 1408 | 420 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-dd left | 34 | 143 | 1372 | 244 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 14px |
| r | 35 | 168 | 1370 | 39 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 35 | 206 | 1370 | 39 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-hd | 33 | 59 | 1374 | 37 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-sbox focus nw | 33 | 105 | 1374 | 33 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| r | 35 | 269 | 1370 | 30 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 35 | 299 | 1370 | 30 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 35 | 329 | 1370 | 30 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 173 | 1274 | 29 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 211 | 1274 | 29 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| g | 35 | 144 | 1370 | 24 | 9px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| g | 35 | 245 | 1370 | 24 | 9px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| foot | 35 | 363 | 1370 | 24 | 9px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| st ph | 62 | 114 | 1333 | 15 | 11px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 276 | 1283 | 15 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 306 | 1283 | 15 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 75 | 336 | 1276 | 15 | 11px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 468 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| c | 225 | 17 | 340 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |

### S9 state 6: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 420 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h420 | 16 | 42 | 1408 | 420 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| scroll | 16 | 1385 | 1408 | 295 | 15px 400 | rgb(22, 33, 26) | rgb(255, 255, 255) | 10px |
| scroll | 16 | 656 | 1408 | 273 | 15px 400 | rgb(22, 33, 26) | rgb(255, 255, 255) | 10px |
| m-dd left | 34 | 251 | 1372 | 51 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 14px |
| reply | 16 | 535 | 634 | 109 | 14px 400 | rgb(22, 33, 26) | rgb(225, 243, 232) | 10px |
| warn | 16 | 1693 | 634 | 109 | 14px 400 | rgb(22, 33, 26) | rgb(251, 239, 217) | 10px |
| msg | 35 | 252 | 1370 | 49 | 10.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| m-dd left | 34 | 98 | 1372 | 37 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 14px |
| m-dd left | 34 | 381 | 1372 | 37 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 14px |
| msg | 35 | 99 | 1370 | 35 | 10.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| msg | 35 | 382 | 1370 | 35 | 10.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| m-sbox focus nw | 33 | 59 | 1374 | 33 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| m-sbox nw | 33 | 213 | 1374 | 33 | 11px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 12px |
| m-sbox nw | 33 | 342 | 1374 | 33 | 11px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 12px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| st | 62 | 68 | 1333 | 15 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| st | 62 | 222 | 1333 | 15 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| st | 62 | 351 | 1333 | 15 | 11px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 468 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| k | 17 | 1418 | 195 | 61 | 13.5px 700 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| k | 17 | 1559 | 195 | 61 | 13.5px 700 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| k | 17 | 1619 | 195 | 60 | 13.5px 700 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| k | 17 | 1479 | 195 | 40 | 13.5px 700 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| k | 17 | 1519 | 195 | 40 | 13.5px 700 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| k | 17 | 688 | 134 | 40 | 13.5px 700 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| k | 17 | 728 | 134 | 40 | 13.5px 700 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| k | 17 | 768 | 134 | 40 | 13.5px 700 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |

## 9. Accessibility and keyboard

Arrow Up and Down move the selected row (wraps), Enter opens the selected fund, Esc closes and keeps the text, Home and End go to the first and last row, Tab leaves the control; selected row is announced through `aria-activedescendant`; the count of results is in a polite live region. Focus ring is the live token `--ui-focus`; Esc closes the dropdown and keeps the typed text; reduced motion removes any transition; contrast comes from the tokens.

## 10. Red tests and fixtures

Red tests (Codex, handoff H1-RT1, branch `batch/x1-rt1`): `FundSearchBox.test.tsx`, `SearchGroups.test.tsx`, `FundResultRow.test.tsx`, `HeldBadge.test.tsx` under `frontend/src/features/explore/components/` (paths to be confirmed when committed). Fixtures: `frontend/src/features/explore/fixtures/search.json` (copied by Codex from the backend golden) plus one empty-response fixture. You show the tests failing, never edit them, then build until they pass.

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/explore/components/FundSearchBox.tsx`, `SearchGroups.tsx`, `FundResultRow.tsx`, `HeldBadge.tsx`, and one style file `FundSearchBox.css` if the repo's features use per-feature CSS (follow the individual-fund feature). Allowed: only the files named in this section. Forbidden: everything else, in particular `backend/**`, `frontend/src/shell/**`, `frontend/src/features/individual-fund/**` (another card owns it), `exploreCopy.ts` and the other Codex foundation files (read-only for you: a string or helper you need and cannot find is reported, not added), the red-test files, and any existing screen. A file you need outside the list is reported, not edited.

## 12. Commands

Only `wave-fe-check.sh ag-explore-x1-search test src/features/explore/components`, then the same with `types`, `lint src/features/explore`, and `build` at the end. No other command. (On the owner's laptop the script needs `export UNIFOLIO_AG_ROOT=/mnt/c/Users/Dell`.) Claude runs the backend and API tests.

## 13. Report block

```
ANTIGRAVITY REPORT: X1-15
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x1-search (branch ag/x1-search). Read this packet top to bottom, then the red tests listed in section 10. Show the tests failing, build only the allowed files until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. The mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only.
```

## Appendix A. Reference markup (verbatim, light)

### S2 state 1

```html
<div class="m-wrap"><div class="m-app h420"><div class="m-sbox focus nw" style="min-width:100%;padding:8px 11px;font-size:11px;position:relative"><span class="m-sic"></span><span class="st">meri<span class="m-car"></span></span><span class="m-x">&times;</span><div class="m-dd left" style="width:100%"><div class="g">Your funds</div><div class="r sel"><i class="lg " style="background:#2563EB">ME</i><span class="l">Meridian Flexi Cap Fund<small>Direct &middot; Flexi Cap &middot; held by Ravi</small></span><span class="t go">You hold this</span></div><div class="g">All funds</div><div class="r"><i class="lg " style="background:#2563EB">ME</i><span class="l">Meridian Large Cap Fund<small>Direct &middot; Large Cap &middot; Meridian Mutual Fund</small></span><span class="t ">open</span></div><div class="r"><i class="lg " style="background:#2563EB">ME</i><span class="l">Meridian Midcap Opportunities<small>Direct &middot; Mid Cap &middot; Meridian Mutual Fund</small></span><span class="t ">open</span></div><div class="r"><i class="lg " style="background:#2563EB">ME</i><span class="l">Meridian Tax Saver (ELSS)<small>Direct &middot; ELSS &middot; Meridian Mutual Fund</small></span><span class="t ">open</span></div><div class="r"><span class="ic o">&#8964;</span><span class="l">See all 9 results</span><span class="t">expand</span></div><div class="g">Ask</div><div class="r"><span class="ic o">M</span><span class="l">Ask Mira about &ldquo;meri&rdquo;</span><span class="t">soon</span></div><div class="foot"><span>&uarr;&darr; move</span><span>Enter open</span><span>Esc close</span></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p></div>
<div>
```

### S2 state 2

```html
<div class="m-wrap"><div class="m-app h300"><div class="m-sbox focus nw" style="min-width:100%;padding:8px 11px;font-size:11px;position:relative"><span class="m-sic"></span><span class="st">zzq<span class="m-car"></span></span><span class="m-x">&times;</span><div class="m-dd left" style="width:100%"><div class="msg"><b>No funds match &ldquo;zzq&rdquo;.</b><br>Try the fund house name, the fund name, or an ISIN such as INF&hellip;</div><div class="g">Ask</div><div class="r"><span class="ic o">M</span><span class="l">Ask Mira about &ldquo;zzq&rdquo;</span><span class="t">soon</span></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p></div>
<div>
```

### S2 state 3

```html
<div class="m-wrap"><div class="m-app h300"><div class="m-sbox focus nw" style="min-width:100%;padding:8px 11px;font-size:11px;position:relative"><span class="m-sic"></span><span class="st">nw flexi<span class="m-car"></span></span><span class="m-x">&times;</span><div class="m-dd left" style="width:100%"><div class="g">Your funds</div><div class="msg" style="color:var(--a-mut)">You do not hold any funds matching &ldquo;nw flexi&rdquo;.</div><div class="g">All funds</div><div class="r sel"><i class="lg " style="background:#8B5CF6">NW</i><span class="l">Northwind Flexi Cap Fund<small>Direct &middot; Flexi Cap &middot; Northwind Mutual Fund</small></span><span class="t ">open</span></div><div class="r"><i class="lg " style="background:#8B5CF6">NW</i><span class="l">Northwind Flexi Cap Fund<small>Regular &middot; Flexi Cap &middot; Northwind Mutual Fund</small></span><span class="t ">open</span></div><div class="msg" style="font-size:9.5px;color:var(--a-mut)">One row per fund. The plan is chosen on the fund page.</div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p></div>
  </div>
```

### S22 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-hero"><div class="m-sbox focus" style="max-width:440px;width:100%"><span class="m-sic"></span>sample&times;</div><div class="m-dd" style="max-width:440px;margin-top:4px"><b class="m-t" style="font-size:9px">FUNDS</b><div class="m-fund"><i class="lg" style="background:#2563EB">ME</i><span>Meridian Flexi Cap Fund<small>Direct &middot; Flexi Cap &middot; &#8377;98,120 Cr &middot; 3Y 22.1%</small></span></div><div class="m-fund"><i class="lg" style="background:#0D9488">HA</i><span>Harbor Flexi Cap Fund<small>Direct &middot; Flexi Cap &middot; &#8377;67,210 Cr &middot; 3Y 20.4%</small></span></div><b class="m-t" style="font-size:9px">FUND MANAGERS</b><div class="m-fund"><i class="lg" style="background:#7C3AED">EM</i><span>Example Manager<small>Manages 3 schemes</small></span></div><b class="m-t" style="font-size:9px">STOCKS</b><div class="m-fund"><i class="lg" style="background:#9B9B9B">SB</i><span>Sample Bank Ltd<small>Held by 214 funds &middot; among funds with published holdings</small></span></div><b class="m-t" style="font-size:9px">FUND HOUSES</b><div class="m-fund"><i class="lg" style="background:#2563EB">ME</i><span>Meridian Mutual Fund<small>38 funds</small></span></div></div></div><i class="mn">1</i></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo (existing SchemeLogo) instead of these initials; the logos cannot be used in this document. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p><ol><li>Two new groups. A manager row opens the manager tab of their first fund (until a manager page exists); a stock row opens the list of funds that hold it. Manager names need a clean list (no master table today); stocks use the stock master. Phase and data limits in section 7 and Q18, Q19.</li></ol>
```

### S9 state 1

```html
<div class="m-wrap"><div class="m-app h480"><div class="m-hd" style="margin-bottom:8px"><div><h1>Explore</h1><p>Find funds, see how they work.</p></div></div><div class="m-sbox focus nw" style="min-width:100%;padding:8px 11px;font-size:11px;position:relative"><span class="m-sic"></span><span class="st">flexi<span class="m-car"></span></span><span class="m-x">&times;</span><div class="m-dd left" style="width:100%"><div class="g">Funds</div><div class="r sel"><i class="lg " style="background:#2563EB">ME</i><span class="l">Meridian Flexi Cap Fund<small>Direct &middot; Flexi Cap &middot; Meridian Mutual Fund</small></span><span class="t go">You hold this</span></div><div class="r"><i class="lg " style="background:#0F766E">HA</i><span class="l">Harbor Flexi Cap Fund<small>Direct &middot; Flexi Cap &middot; Harbor Mutual Fund</small></span><span class="t ">open</span></div><div class="r"><i class="lg " style="background:#B45309">CE</i><span class="l">Cedar Flexi Cap Fund<small>Direct &middot; Flexi Cap &middot; Cedar Mutual Fund</small></span><span class="t ">open</span></div><div class="r"><span class="ic o">&#8964;</span><span class="l">See all 14 funds</span><span class="t">expand</span></div><div class="g">Categories</div><div class="r"><span class="ic o">&#9638;</span><span class="l">Flexi Cap<small>44 funds with a recent price</small></span><span class="t">browse</span></div><div class="g">Learn</div><div class="r"><span class="ic o">?</span><span class="l">What is a Flexi Cap fund?<small>Category guide</small></span><span class="t">read</span></div><div class="g">Ask</div><div class="r"><span class="ic o">M</span><span class="l">Ask Mira about &ldquo;flexi&rdquo;</span><span class="t">soon</span></div><div class="foot"><span>&uarr;&darr; move</span><span>Enter open</span><span>Esc close</span></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p></div>
<div>
```

### S9 state 5

```html
<div class="m-wrap"><div class="m-app h420"><div class="m-hd" style="margin-bottom:8px"><div><h1>Explore</h1><p>Find funds, see how they work.</p></div></div><div class="m-sbox focus nw" style="min-width:100%;padding:8px 11px;font-size:11px;position:relative"><span class="m-sic"></span><span class="st ph">Search a fund, fund house or ISIN&hellip;</span><div class="m-dd left" style="width:100%"><div class="g">Recently opened</div><div class="r"><i class="lg " style="background:#0F766E">HA</i><span class="l">Harbor Flexi Cap Fund<small>Opened today</small></span><span class="t ">open</span></div><div class="r"><i class="lg " style="background:#7C3AED">NW</i><span class="l">Northwind Flexi Cap Fund<small>Opened Mon</small></span><span class="t ">open</span></div><div class="g">Try</div><div class="r"><span class="ic o">&#9638;</span><span class="l">Browse all categories</span><span class="t">go</span></div><div class="r"><span class="ic o">&#9638;</span><span class="l">Browse fund houses</span><span class="t">go</span></div><div class="r"><span class="ic o">?</span><span class="l">What is an expense ratio?</span><span class="t">read</span></div><div class="foot"><span>&uarr;&darr; move</span><span>Enter open</span><span>Esc close</span></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p></div>
<div>
```

### S9 state 6

```html
<div class="m-wrap"><div class="m-app h420"><div class="m-sbox focus nw" style="min-width:100%;padding:8px 11px;font-size:11px;position:relative"><span class="m-sic"></span><span class="st">m<span class="m-car"></span></span><div class="m-dd left" style="width:100%"><div class="msg">Type at least 2 letters, or paste an ISIN such as INF&hellip;</div></div></div><div class="m-sbox nw" style="min-width:100%;padding:8px 11px;font-size:11px;position:relative;margin-top:120px"><span class="m-sic"></span><span class="st">zzq</span><div class="m-dd left" style="width:100%"><div class="msg"><b>No funds match &ldquo;zzq&rdquo;.</b><br>Try the fund house name, the fund name, or an ISIN.</div></div></div><div class="m-sbox nw" style="min-width:100%;padding:8px 11px;font-size:11px;position:relative;margin-top:96px"><span class="m-sic"></span><span class="st">flexi</span><div class="m-dd left" style="width:100%"><div class="msg"><b>Search is unavailable.</b> Try again. You can keep typing.</div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p></div></div>
  <h4>How the Explore search bar works</h4>
  <div class="reply"><b class="t">Plain words.</b> Every Explore page has a search box at the top. On a list page (a category, a fund house, the screener) typing narrows the list you are looking at, and the dropdown also offers funds from the whole market. On the home page and on a fund page it searches the whole market. Pressing Enter on a list page keeps the filter in the address, so Back and reload keep it.</div>
  <div class="scroll"><table>
    <thead><tr><th>Page</th><th>Placeholder</th><th>&ldquo;On this page&rdquo; does</th><th>Other groups</th><th>Phase</th></tr></thead>
    <tbody>
      <tr><td class="k">Explore home</td><td>Search a fund, fund house or ISIN&hellip;</td><td>Nothing to filter, so the first group is Funds.</td><td>Funds, Categories, Fund houses, Learn, Ask Mira</td><td>1 (funds only); categories and houses in 2</td></tr>
      <tr><td class="k">Fund page</td><td>Search another fund&hellip;</td><td>Jumps to another fund and keeps the breadcrumb.</td><td>Funds, Fund houses; &ldquo;Add to compare&rdquo; as a row action</td><td>1</td></tr>
      <tr><td class="k">Category page</td><td>Search in Flexi Cap&hellip;</td><td>Filters the list by name and fund house; shows &ldquo;1 of 44 match&rdquo;.</td><td>Other funds, Fund houses</td><td>2</td></tr>
      <tr><td class="k">Fund house page</td><td>Search in Harbor funds&hellip;</td><td>Filters that house&rsquo;s list.</td><td>Other funds</td><td>2</td></tr>
      <tr><td class="k">Screener</td><td>Search within these results&hellip;</td><td>Filters the result list on top of the chosen filters.</td><td>Other funds</td><td>3</td></tr>
      <tr><td class="k">Compare</td><td>Add a fund&hellip;</td><td>Not a filter: picking a row adds it (up to three).</td><td>Funds only</td><td>3</td></tr>
    </tbody>
  </table></div>
  <h4>Rules and behaviour</h4>
  <ul>
    <li><b>One row per fund family</b>, never one per plan and option (E2). Direct and Regular, Growth and IDCW are chosen on the fund page.</li>
    <li><b>Matching:</b> every typed word must start a word of the stored search key; ISIN (<code>INF</code> plus 9 characters) and AMFI code are exact shortcuts. Order: exact name, prefix, word match, then similarity if the Postgres trigram index is added (Q15 sub-choice).</li>
    <li><b>Typing:</b> a 200 ms pause before a request and at least 2 characters (my proposal, to confirm in the spec). The frontend has no debounce today, so a small hook is part of Phase 1. <b>Keys:</b> <code>/</code> focuses the box, up and down move, Enter opens, Esc closes.</li>
    <li><b>Held funds</b> carry the &ldquo;You hold this&rdquo; tag (Q5), shown the same way as the badge on a fund page. No &ldquo;best&rdquo;, &ldquo;top&rdquo; or &ldquo;recommended&rdquo; anywhere in results.</li>
    <li><b>Logos:</b> every fund and fund house row uses <code>SchemeLogo</code>, as the notes under each drawing say.</li>
    <li><b>What a click does is named by the tag on the right</b> (open, browse, read, Add, You hold this), as in the Search Plan.</li>
    <li><b>States:</b> too short, no match, search unavailable, and a focused empty box with recent funds (drawings d to f). Typing keeps working when the service fails.</li>
  </ul>
  <h4>Build plan</h4>
  <div class="scroll"><table>
    <thead><tr><th>Piece</th><th>What it is</th><th>Lane</th></tr></thead>
    <tbody>
      <tr><td class="k">Shared component and normaliser</td><td>One search bar component and one matcher module, written for the Search Plan and reused here (Q15 B). If the Search Plan has not built them by the time Explore starts, Explore builds them in the shape that plan describes, and the search session reuses them.</td><td>Antigravity (frontend)</td></tr>
      <tr><td class="k"><code>GET /explore/search</code></td><td>Already in section 7: grouped results, held flag, ISIN and AMFI code shortcuts. Phase 1 reads the scheme table directly; Phase 2 reads the stored search key.</td><td>Codex (backend)</td></tr>
      <tr><td class="k"><code>q</code> on list endpoints</td><td>The category, fund house and screener endpoints accept <code>q</code> and filter on the same stored key. A category is at most 290 rows, so this is one indexed read.</td><td>Codex (backend)</td></tr>
      <tr><td class="k">Page wiring</td><td>A small config per page: placeholder, what &ldquo;On this page&rdquo; does, which groups, and whether the query lives in the address.</td><td>Antigravity (frontend)</td></tr>
      <tr><td class="k">Tests</td><td>Fake-timer test for the debounce, keyboard test for the dropdown, one test per page config, the copy test, a fixture for each state, and a check that no result contains the banned advice words.</td><td>Both</td></tr>
    </tbody>
  </table></div>
  <div class="warn"><b class="t">Dependencies and open points.</b> This relies on Q15 (shared endpoint and normaliser) and on the Search Plan&rsquo;s component, which is still being planned. The 200 ms and 2-character values are my proposals, not measured. Whether the address keeps the query on every page, or only on list pages as drawn in c, is for you to confirm when you review these mockups.</div>
```
