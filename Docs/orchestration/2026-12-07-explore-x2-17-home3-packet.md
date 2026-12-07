# Antigravity packet X2-17: Explore home v3: seven groups, category cards, Top 5 by return, watchlist button (S26)

**DRAFT** (7 Dec 2026). Not ready to send. It needs (1) X2-14 merged (`FilterChips`, the shell routes, the api methods and types for `GET /explore/categories`, names to be confirmed from Codex's X2-14 report), (2) the X1 cards this page builds on merged: X1-15 (`FundSearchBox`), X1-16 (`ExplorePage.tsx`, `PortfolioSection`, `StatementPrompt`) and X1-21 (`StaleNotice`), (3) the red tests of H2-RT2, (4) the backend gap in section 5 (the per-category "You hold N" count), and (5) the owner's yes on the open points in section 6. **No owner approval is needed for a composed screen: S26 is a drawn mockup.** The open points are about where S26 differs from the X1 home or from approved copy.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x2-home3`. Branch: `ag/x2-home3`. New folder and project. Cut from `batch/x2 once X2-14, the X1 cards this card depends on and the red tests of H2-RT2 are merged`.

## 1. Status and parent
Plan card X2-17 (`Docs/superpowers/plans/2026-12-07-explore-x2-metrics-categories-plan.md`, "Antigravity packet cards"), test id prefix `ex-home-`. **This card edits the page that card X1-16 builds** (`ExplorePage.tsx`) and replaces its middle: S26 replaces S1 and S21; S1b (no portfolio yet) stays. Data: the merged backend route `GET /explore/categories` (`backend/app/api/explore_lists.py`, golden `backend/tests/golden/explore/categories.json`), `GET /explore/watchlist` (count only) and the existing home summary hook that X1-16 already uses. **Test id clash with card X1-16 (flagged for Claude):** both use the prefix `ex-home-`; the table in section 5 says which X1 ids are kept, removed and added.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S26 | 1 | `Docs/orchestration/explore-mockups/S26/01-explore-home.html` | `Docs/orchestration/explore-mockups/S26/01-explore-home.png` | `Docs/orchestration/explore-mockups/S26/01-explore-home.tree.json` |
| S1b | 1 | `Docs/orchestration/explore-mockups/S1b/01-explore-home-no-portfolio-yet.html` | `Docs/orchestration/explore-mockups/S1b/01-explore-home-no-portfolio-yet.png` | `Docs/orchestration/explore-mockups/S1b/01-explore-home-no-portfolio-yet.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: `/explore` (the lazy import already points at X1-16's `ExplorePage`; this card edits that file, so no route change). Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

S26 has no numbered notes, so this list is the region list. Build, top to bottom: **(1) Banner, with a portfolio:** the `EXPLORE` eyebrow, the two-line headline, the search box (`FundSearchBox` from X1-15, unchanged) and nothing else: no sub-line, no counters (S26). **Banner, with no portfolio yet (S1b stays):** exactly X1-16's banner, which keeps the sub-line and the three counters, and the statement prompt `ONE STEP TO UNLOCK` first under it (open point 1). **(2) One row:** seven group chips (Equity selected; Hybrid, Debt, Index & ETFs, International, Gold & Silver, Fund of Funds; the names come from the API `groups`) and, pushed to the right, the button `★ Watchlist (4)`. **(3) Left, a 4-column grid of category cards** for the selected group: category name, `<N> schemes · AUM ₹<x> L Cr`, `Cat. avg 3Y <x>%` (`—` when the average is null, as on Sectoral / Thematic) and, only when the family holds funds in that category, the line `You hold <N>` (a card with that line is taller: 78 px against 65 px in the drawing). **(4) Right, the Top 5 card** for the selected category: heading `<Category>: top 5 by 3-year return`, a segmented control `3Y / 1Y / 5Y / Risk-adj.`, five numbered rows (position, fund logo and name, the held badge, the figure for the chosen measure) and the footnote. **(5) Bottom, the card `Your portfolio, for context`** with the scope label at its right and one sentence (only with a portfolio; with none, the S1b statement prompt sits first under the search instead and this card is not drawn). With no portfolio, regions (2) to (4) still follow the prompt: no drawing combines them, so that order is composed (open point 1). **Not drawn in S26 and therefore not built here:** the Learn links (drawn in X1's S1, in neither S26 nor S1b), and, with a portfolio, the three counters and the sub-line under the headline (open point 1). **Behaviour the mockup cannot show (proposed, open point 4):** a click on a category card selects it and the Top 5 card follows; the category name inside the Top 5 heading is a link to `/explore/categories/:key`.

### S26 state 1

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
EXPLORE
See the whole market, not just your own funds.
Search funds, fund houses, fund managers, stocks or ISIN…
Equity
Hybrid
Debt
Index & ETFs
International
Gold & Silver
Fund of Funds
★ Watchlist (4)
Large Cap
31 schemes · AUM ₹4.1 L Cr
Cat. avg 3Y
14.2%
You hold 2
Mid Cap
29 schemes · AUM ₹3.2 L Cr
Cat. avg 3Y
19.8%
Small Cap
27 schemes · AUM ₹2.6 L Cr
Cat. avg 3Y
21.5%
You hold 1
Flexi Cap
39 schemes · AUM ₹4.4 L Cr
Cat. avg 3Y
16.1%
You hold 1
ELSS
40 schemes · AUM ₹2.4 L Cr
Cat. avg 3Y
15.6%
Focused
28 schemes · AUM ₹0.9 L Cr
Cat. avg 3Y
15.0%
Value
22 schemes · AUM ₹1.1 L Cr
Cat. avg 3Y
17.9%
Sectoral / Thematic
64 schemes · AUM ₹2.0 L Cr
Cat. avg 3Y
—
Flexi Cap: top 5 by 3-year return
3Y
1Y
5Y
Risk-adj.
1
Meridian Flexi Cap
You hold
21.4%
2
Banyan Flexi Cap
19.6%
3
Cedar Flexi Cap
18.9%
4
Delta Flexi Cap
18.1%
5
Ember Flexi Cap
17.7%
Direct Growth plans with 3 years of prices, ranked by 3-year return as of 20 Nov 2026. A ranking of past returns, not a recommendation. Category average 16.1%.
Your portfolio, for context
Family Combined
You hold 9 funds in 6 categories. Funds you hold carry a “You hold” badge everywhere in Explore.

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
div.m-hero |
div.m-eyebrow |
h1 | font-size:18px
div.m-sbox.focus | margin-top:6px; max-width:420px; width:100%
span.m-sic |
div | display:flex; gap:6px; margin:10px 0; flex-wrap:wrap; align-items:center
span.m-pill.on |
span.m-pill |
span.m-pill |
span.m-pill |
span.m-pill |
span.m-pill |
span.m-pill |
span.m-btn.ol.nw | margin-left:auto
div.m-two | grid-template-columns:minmax(0,1.6fr) minmax(0,1fr); gap:10px
div.m-cat |
div.m-tile |
b |
small |
small |
b.m-pos | display:inline
small.nw | color:var(--a-postext); font-weight:700
div.m-tile |
b |
small |
small |
b.m-pos | display:inline
div.m-tile |
b |
small |
small |
b.m-pos | display:inline
small.nw | color:var(--a-postext); font-weight:700
div.m-tile |
b |
small |
small |
b.m-pos | display:inline
small.nw | color:var(--a-postext); font-weight:700
div.m-tile |
b |
small |
small |
b.m-pos | display:inline
div.m-tile |
b |
small |
small |
b.m-pos | display:inline
div.m-tile |
b |
small |
small |
b.m-pos | display:inline
div.m-tile |
b |
small |
small |
b.m-pos | display:inline
div.m-card.nw |
div.m-ch |
h3 |
span.m-seg |
span.on |
span |
span |
span |
table.m-t |
tr |
td |
td |
b |
span.m-pill | background:var(--a-posbg); color:var(--a-postext)
td.r.m-pos |
tr |
td |
td |
td.r.m-pos |
tr |
td |
td |
td.r.m-pos |
tr |
td |
td |
td.r.m-pos |
tr |
td |
td |
td.r.m-pos |
p.m-note | margin-top:6px
div.m-card | margin-top:10px
div.m-ch |
h3 |
span.m-sub |
p | font-size:10.5px; margin:0

Notes:
```

### S1b state 1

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
EXPLORE
See the whole market,
not just your own funds.
Search any mutual fund, browse by category or fund house, and see how each one fits what you already own.
Search a fund, fund house or ISIN…
/
55
fund houses
40
SEBI categories
Daily
prices, as of 6 Nov 2026
1
ONE STEP TO UNLOCK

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
div.m-hero.nw |
span.m-eyebrow |
h1 |
em |
p |
div.m-sbox.focus |
span.m-sic |
span.st.ph |
span.m-kb |
div.m-hstats |
div |
b |
small |
div |
b |
small |
div |
b |
small |
i.mn |
div | margin-top:12px
div.m-cta.nw |
div |
span.m-eyebrow |

Notes:
```

## 4. Every string, verbatim

All strings by key in `exploreCopy.ts` (read-only for you); the red-test handoff adds every string shown by S26 and the proposed NEW strings below, with exact-match tests. The fund names, counts, AUM, percentages and dates in the mockup are illustrative: they come from the API, never from copy. Mockup strings the tests cover: the eyebrow, headline, `★ Watchlist (n)`, `<n> schemes`, `AUM`, `Cat. avg 3Y`, `You hold <n>`, `<Category>: top 5 by 3-year return`, `3Y`, `1Y`, `5Y`, `Risk-adj.`, the footnote (`Direct Growth plans with 3 years of prices, ranked by 3-year return as of <date>. A ranking of past returns, not a recommendation. Category average <x>.`), `Your portfolio, for context`, `Family Combined` and the portfolio sentence. **NEW, owner to approve (not in any mockup):** `Category groups` (the chips' `aria-label`); the heading criterion for the other measures (`1-year return`, `5-year return`, `risk-adjusted return`) and the matching footnote years; `1 scheme` (singular); `Index funds are not ranked here.` (shown when `notes` contains `index_fund`); `No funds in this group yet` with `Funds appear here once their prices and figures are stored.`; `No fund in this category has <years> of prices yet.`; the SectionState label `categories`. **Named differences from approved copy:** the S26 search placeholder is `Search funds, fund houses, fund managers, stocks or ISIN…`, X1's approved key is `Search a fund, fund house or ISIN…` (S22 added managers and stocks); the badge is `You hold this` (key `heldBadge`) while S26 draws `You hold`. Default: keep the keys, report both as named differences (open point 5).

## 5. DOM, test ids, buttons, roles

**Files** (under `frontend/src/features/explore/`): `ExplorePage.tsx` (**edit**; chooses PortfolioSection or StatementPrompt by `hasPortfolio` exactly as X1-16 does; reads the categories with `useExploreSection` on `/explore/categories?plan=direct&measure=<measure>`, one call, the measure in the path); new `components/CategoryGroupTabs.tsx` `{ groups: ReadonlyArray<{ key: string; name: string }>; value: string; onChange: (key: string) => void }` (wraps `FilterChips` from X2-14 so the chips are `aria-pressed`; use its real option shape if it differs from `{ value, label }`); new `components/CategoryCard.tsx` `{ category: CategorySummary; selected: boolean; onSelect: (key: string) => void; heldCount?: number }` (a button, `aria-pressed`); new `components/TopFiveList.tsx` `{ category: CategorySummary; measure: Measure; onMeasure: (measure: Measure) => void; asOf: string | null }` (the measure control is the existing `Segmented` from `individual-fund/components/Segmented.tsx` with `optionTestId`; rows use `SchemeLogo` from `@/components/SchemeLogo` and `HeldBadge` from X1-15); new `categoryFormat.ts` exporting `formatCategoryAum(value: string | null): string` (rupees to `₹4.1 L Cr`; the unit of `aum` is open point 6). `CategorySummary`, `Measure` and the list row type come from X2-14's `types.ts`; until then read the shape in the golden: `CategorySummary = { key, name, fund_count, average_ret_3y: string | null, total_aum: string | null, data_flags: string[], group, criterion: Measure, top_funds: Row[], notes: ("young_fund" | "index_fund")[] }`, `Row = { scheme_id, name, amc_name, category_key, plan_type, option_kind, nav, nav_date, ret_1y, ret_3y, ret_5y, aum, ter, sharpe_3y, rank, score, held, held_by_other_members, data_flags }` (decimals are strings), `Measure = "ret_3y" | "ret_1y" | "ret_5y" | "risk_adjusted"`.

**API contract.** `GET /explore/categories?plan=direct&measure=<m>&scope=family` returns `{ as_of, computed_at, plan, stale, rows: CategorySummary[], groups: { key, name, categories }[], unknown_categories }`. `groups` is the seven OD-4 groups in order; a row belongs to the group named by its `group`; rows with group `other` are not shown. Each `top_funds` already has at most 5 Direct Growth rows, young and index funds excluded, held flag set, `rank` and `score` null while the flags are off. Percent-like fields (`ret_*`, `average_ret_3y`) are percent values as strings (the fund page's unit); format with `formatPercent` (`lib/format`), never multiply. **A missing field: stop and report.** **Gap 1 (needs a backend card before this packet goes out):** the payload has **no per-category count of funds the family holds**, so `You hold <N>` on a card cannot be drawn; `heldCount` is a prop that is undefined today and the line is omitted. Proposal: `held_count: int` on each `CategorySummary`, computed after the cached read (rule E4). **Gap 2:** `average_ret_3y` exists only for 3 years, so `Category average` in the footnote is shown for the 3Y measure only. The watchlist count comes from `GET /explore/watchlist` (`rows.length`) through `useExploreSection`; if it fails the button shows `★ Watchlist` with no count and still works.

**Test ids.** Kept from X1-16: `ex-home-page`, `ex-home-banner` (headline only, the sub-line goes), `ex-home-portfolio` (moves to the bottom), `ex-home-prompt` (S1b, still first under the search). **Removed** (S26 draws neither; open point 1): `ex-home-learn-link` always; `ex-home-counters` and the sub-line only with a portfolio (they stay in the no-portfolio state, as S1b draws them). **Added:** `ex-home-groups` (the chip row), `ex-home-watchlist` (the button), `ex-home-tiles` (the grid), `ex-home-tile` (each card), `ex-home-tile-held` (the `You hold <N>` line), `ex-home-top5` (the card), `ex-home-top5-heading`, `ex-home-top5-link` (the category name in the heading), `ex-home-measure` (each segmented button), `ex-home-top5-row`, `ex-home-top5-note` (footnote), `ex-home-empty` (empty group or empty category). **Clash for Claude:** the X1-16 red test `ExplorePage.test.tsx` (branch `batch/x1-rt2`) asserts `ex-home-counters`, `ex-home-learn-link` and the sub-line for a family with holdings; H2-RT2 writes the replacement as `ExplorePageV3.test.tsx` and Claude deletes the old file in the merge that lands this card.

**Position numbers.** The `1` to `5` at the left of each Top 5 row are the row's place in this list, not the stored `rank`; they show whatever `explore.rank_visible.home` says. The component reads neither `rank` nor `score` (open point 3).

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| ready with a portfolio | `categories.json` (several groups) plus the family summary fixture | banner without sub-line or counters; chips with the first group selected; its cards; the Top 5 of the first card; the portfolio card last | S26 |
| no portfolio yet | the empty summary fixture (`hasPortfolio: false`) | banner with sub-line and counters; the statement prompt first under it; then chips, cards, Top 5 (composed order); no portfolio card | S1b, S26 |
| group switch | click `Debt` | the Debt cards; the Top 5 of its first card | S26 |
| card select | click a card | the card `aria-pressed`; the Top 5 heading and rows change | S26 |
| measure switch | click `1Y` | refetch with `measure=ret_1y`; heading `... top 5 by 1-year return` (NEW); the previous rows stay visible, `aria-busy`, until it arrives | S26 |
| held fund | a row with `held: true` | `HeldBadge` after the name; absent otherwise | S26 |
| held count | `heldCount` 2 | `You hold 2` on the card; absent for 0 or undefined | S26 |
| no average | `average_ret_3y: null` | `Cat. avg 3Y —` | S26 (Sectoral / Thematic) |
| fewer than five | `top_funds` with 3 rows | 3 rows, no padding | none |
| notes | `notes: ["index_fund"]` | the extra sentence under the footnote (NEW) | none |
| prices stale | `stale: true` | `StaleNotice` (X1-21) above the chips | S8 b |
| loading | section pending | banner always shows; `SectionState` loading for the categories section only | S8 shared states |
| error / unavailable | section failed or reports `unavailable` | `SectionState` error with retry / unavailable text; banner and prompt unaffected | S8 d |
| empty group | a group with no rows | `EmptyState` with NEW copy, in `ex-home-empty` | none |
| score off, rank hidden | the default fixture | position numbers only; no `rank`, `score`, `ex-score-` or `ex-rank-` element in the DOM | S26 |

**Open points for the owner** (the packet goes out only after a yes on each; the default in brackets is what the red tests assume):

1. **Banner, counters, sub-line, Learn links, and the no-portfolio page.** S1 (the X1 home) draws a sub-line, three counters and Learn links; S26, which replaces S1, draws none of them; S1b (stays) draws the sub-line and the counters but no categories. [With a portfolio follow S26 (no sub-line, no counters); with none keep X1-16's banner and prompt and put S26's groups, cards and Top 5 below the prompt; Learn links are dropped in both.] The alternative is one S26 banner in both states, which drops the counters for new users. Say which.
2. **"You hold N" per category.** Needs the backend count (gap 1). [Omit the line until the field exists.]
3. **Position numbers 1 to 5 while ranks are hidden.** S3's caption says ranks stay hidden until legal sign-off; S26 draws 1 to 5 beside each Top 5 row and the footnote says it is "a ranking of past returns, not a recommendation". [Show the positions; they are not the stored rank.]
4. **Which category the Top 5 shows and how a card is selected.** S26 shows Flexi Cap's Top 5 with no card marked selected, and no link to the category page. [The first card of the group is selected by default; a click selects; the category name in the Top 5 heading links to the category page.]
5. **Search placeholder and badge wording** differ from the approved keys (strings note). [Keep the keys.]
6. **Unit of `aum`.** The payload does not say rupees or crores (AMFI's AAUM sheets are, to my knowledge, in lakh of rupees, not verified in the code; the overview fixture has `1200.00`). `AUM ₹4.1 L Cr` cannot be formatted until Claude confirms. [Treat as rupees; Claude confirms against J2 before the packet goes out.]
7. **The portfolio card.** S26 draws one sentence (`You hold 9 funds in 6 categories. Funds you hold carry a “You hold” badge everywhere in Explore.`); X1's `PortfolioSection` is the richer S1 version. [Keep X1's component unchanged and report the difference; the tests pin only `ex-home-portfolio`, its heading and the scope label.] If the owner wants the S26 sentence, `components/PortfolioSection.tsx` joins the allowed edits.

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (the largest boxes follow): the banner is the full content column (1232 px); the group chips are pills 23 px high with 6 px gaps and the watchlist button sits at the far right of the same row; below, a two-column grid at 1.6fr to 1fr with a 10 px gap (752 px and 470 px); the cards are four per row, 182 px wide with 8 px gaps, 78 px high with the `You hold` line and 65 px without; the Top 5 card is 225 px high with its segmented control at the top right and its footnote 9.5 px (caption token); the portfolio card spans the full width below. At 1280 and 1536 px the column flexes, the cards keep their gaps and the footnote wraps. The mockup page is 780 px tall at 1440 px: with fewer rows the page simply ends; nothing is pinned to the bottom.

### S26 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-two | 175 | 305 | 1232 | 235 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-hero | 175 | 116 | 1232 | 143 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 18px |
| m-cat | 175 | 305 | 752 | 151 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card nw | 937 | 305 | 470 | 225 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-t | 953 | 351 | 700 | 133 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 175 | 551 | 1232 | 66 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-side | 33 | 59 | 132 | 567 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-sbox focus | 194 | 208 | 1194 | 35 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 838 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 565 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tile | 175 | 305 | 182 | 78 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 365 | 305 | 182 | 78 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 555 | 305 | 182 | 78 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 745 | 305 | 182 | 78 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 175 | 391 | 182 | 65 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 365 | 391 | 182 | 65 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 555 | 391 | 182 | 65 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 745 | 391 | 182 | 65 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-note | 953 | 490 | 410 | 27 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 953 | 319 | 438 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 69 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| c | 177 | 17 | 281 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| r m-pos | 1530 | 351 | 123 | 34 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-seg | 1248 | 319 | 143 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 99px |

### S1b state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-hero nw | 175 | 116 | 1232 | 234 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 18px |
| m-cta nw | 175 | 378 | 1232 | 68 | 11.5px 400 | rgb(255, 255, 255) | rgba(0, 0, 0, 0) | 22px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-side | 33 | 59 | 132 | 386 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-sbox focus | 194 | 255 | 1194 | 35 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| m-hstats | 194 | 303 | 1194 | 32 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| st ph | 224 | 265 | 1130 | 15 | 11px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| c | 255 | 17 | 663 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 69 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| on nw | 33 | 115 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 393 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 421 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| m-sel | 1258 | 70 | 106 | 24 | 10px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 8px |
| m-btn ol | 1105 | 68 | 74 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| m-btn ol | 1187 | 68 | 64 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |

## 9. Accessibility and keyboard

Every control is a real button or link with a visible label or `aria-label`; focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. A region whose data is `unavailable` renders its state component, never an empty box. The group chips are `aria-pressed` buttons in a labelled group (`Category groups`, NEW); the cards are buttons with `aria-pressed` whose accessible name is the card's text; the Top 5 card is a labelled region (`aria-labelledby` its heading) and is `aria-busy` while a new measure loads; each Top 5 row is a link to `/explore/funds/:schemeId` whose accessible name is the fund name (the held badge text is read after it); tab order: search box, group chips, watchlist button, cards, measure buttons, Top 5 links, portfolio card. Colours of the figures are tokens (`--pos-text` positive, `--neg-text` negative), never the only signal: the sign is in the text.

## 10. Red tests and fixtures

Red tests (Codex, handoff H2-RT2, branch `batch/x2-rt2`): `ExplorePageV3.test.tsx`, `components/CategoryGroupTabs.test.tsx`, `components/CategoryCard.test.tsx`, `components/TopFiveList.test.tsx`, `categoryFormat.test.ts` (paths to be confirmed). Fixtures: `fixtures/categories.json` (copy of the backend golden) and `fixtures/categories_groups.json` (hand-written, same shape, three groups with a held row, a null average and an `index_fund` note); `fixtures/watchlist.json` for the button count. One `it` per row of section 6. The default fixture contains no `rank` or `score` value; a named flag-on fixture proves the component still ignores them.

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/explore/components/CategoryGroupTabs.tsx`, `CategoryCard.tsx`, `TopFiveList.tsx`, `frontend/src/features/explore/categoryFormat.ts`. Allowed to edit: `frontend/src/features/explore/ExplorePage.tsx` only. Forbidden: everything else, in particular `backend/**`, `frontend/src/shell/**` (Claude flips the route live after review and, in the integration step X2-22, mounts the pieces that live inside other cards' files), `frontend/src/features/individual-fund/**` (read it, import from it, never edit it), `exploreCopy.ts`, `types.ts`, `api.ts`, `exploreFormat.ts`, `useExploreSection.ts` and the other Codex foundation files (read-only: a string, type, api method or helper you need and cannot find is reported, not added), the components of X2-14 (`SortableTable`, `Pagination`, `FilterChips`: import them, never edit them), the red-test files, and any existing screen. A file you need outside the list is reported, not edited. Also forbidden: `components/PortfolioSection.tsx`, `StatementPrompt.tsx` and `FundSearchBox.tsx` (X1 cards; import only).

## 12. Commands

Only `wave-fe-check.sh ag-explore-x2-home3 test src/features/explore`, `types`, `lint src/features/explore`, and `build` at the end. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X2-17
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x2-home3 (branch ag/x2-home3). Read this packet top to bottom, then the red tests listed in section 10. Show the tests failing, build only the allowed files until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. Build only the regions named in section 3; the mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only. Money is never added on the client. Mobile is not touched.
```

## Appendix A. Reference markup (verbatim, light)

### S26 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-hero"><div class="m-eyebrow">EXPLORE</div><h1 style="font-size:18px">See the whole market, not just your own funds.</h1><div class="m-sbox focus" style="margin-top:6px;max-width:420px;width:100%"><span class="m-sic"></span>Search funds, fund houses, fund managers, stocks or ISIN&hellip;</div></div>
<div style="display:flex;gap:6px;margin:10px 0;flex-wrap:wrap;align-items:center"><span class="m-pill on">Equity</span><span class="m-pill">Hybrid</span><span class="m-pill">Debt</span><span class="m-pill">Index &amp; ETFs</span><span class="m-pill">International</span><span class="m-pill">Gold &amp; Silver</span><span class="m-pill">Fund of Funds</span><span style="margin-left:auto" class="m-btn ol nw">&#9733; Watchlist (4)</span></div>
<div class="m-two" style="grid-template-columns:minmax(0,1.6fr) minmax(0,1fr);gap:10px"><div class="m-cat"><div class="m-tile"><b>Large Cap</b><small>31 schemes &middot; AUM &#8377;4.1 L Cr</small><small>Cat. avg 3Y <b class="m-pos" style="display:inline">14.2%</b></small><small class="nw" style="color:var(--a-postext);font-weight:700">You hold 2</small></div><div class="m-tile"><b>Mid Cap</b><small>29 schemes &middot; AUM &#8377;3.2 L Cr</small><small>Cat. avg 3Y <b class="m-pos" style="display:inline">19.8%</b></small></div><div class="m-tile"><b>Small Cap</b><small>27 schemes &middot; AUM &#8377;2.6 L Cr</small><small>Cat. avg 3Y <b class="m-pos" style="display:inline">21.5%</b></small><small class="nw" style="color:var(--a-postext);font-weight:700">You hold 1</small></div><div class="m-tile"><b>Flexi Cap</b><small>39 schemes &middot; AUM &#8377;4.4 L Cr</small><small>Cat. avg 3Y <b class="m-pos" style="display:inline">16.1%</b></small><small class="nw" style="color:var(--a-postext);font-weight:700">You hold 1</small></div><div class="m-tile"><b>ELSS</b><small>40 schemes &middot; AUM &#8377;2.4 L Cr</small><small>Cat. avg 3Y <b class="m-pos" style="display:inline">15.6%</b></small></div><div class="m-tile"><b>Focused</b><small>28 schemes &middot; AUM &#8377;0.9 L Cr</small><small>Cat. avg 3Y <b class="m-pos" style="display:inline">15.0%</b></small></div><div class="m-tile"><b>Value</b><small>22 schemes &middot; AUM &#8377;1.1 L Cr</small><small>Cat. avg 3Y <b class="m-pos" style="display:inline">17.9%</b></small></div><div class="m-tile"><b>Sectoral / Thematic</b><small>64 schemes &middot; AUM &#8377;2.0 L Cr</small><small>Cat. avg 3Y <b class="m-pos" style="display:inline">&mdash;</b></small></div></div>
<div class="m-card nw"><div class="m-ch"><h3>Flexi Cap: top 5 by 3-year return</h3><span class="m-seg"><span class="on">3Y</span><span>1Y</span><span>5Y</span><span>Risk-adj.</span></span></div><table class="m-t">
<tr><td>1</td><td><b>Meridian Flexi Cap</b> <span class="m-pill" style="background:var(--a-posbg);color:var(--a-postext)">You hold</span></td><td class="r m-pos">21.4%</td></tr><tr><td>2</td><td>Banyan Flexi Cap</td><td class="r m-pos">19.6%</td></tr><tr><td>3</td><td>Cedar Flexi Cap</td><td class="r m-pos">18.9%</td></tr><tr><td>4</td><td>Delta Flexi Cap</td><td class="r m-pos">18.1%</td></tr><tr><td>5</td><td>Ember Flexi Cap</td><td class="r m-pos">17.7%</td></tr></table>
<p class="m-note" style="margin-top:6px">Direct Growth plans with 3 years of prices, ranked by 3-year return as of 20 Nov 2026. A ranking of past returns, not a recommendation. Category average 16.1%.</p></div></div>
<div class="m-card" style="margin-top:10px"><div class="m-ch"><h3>Your portfolio, for context</h3><span class="m-sub">Family Combined</span></div><p style="font-size:10.5px;margin:0">You hold 9 funds in 6 categories. Funds you hold carry a &ldquo;You hold&rdquo; badge everywhere in Explore.</p></div></div></div></div></div></div><p class="m-disc">Fund names and prices are made up. In the app each fund house shows its official logo. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p>
```

### S1b state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-hero nw"><span class="m-eyebrow">EXPLORE</span><h1>See the whole market, <em>not just your own funds.</em></h1><p>Search any mutual fund, browse by category or fund house, and see how each one fits what you already own.</p><div class="m-sbox focus"><span class="m-sic"></span><span class="st ph">Search a fund, fund house or ISIN&hellip;</span><span class="m-kb">/</span></div><div class="m-hstats"><div><b>55</b><small>fund houses</small></div><div><b>40</b><small>SEBI categories</small></div><div><b>Daily</b><small>prices, as of 6 Nov 2026</small></div></div></div><i class="mn">1</i><div style="margin-top:12px"><div class="m-cta nw"><div><span class="m-eyebrow">ONE STEP TO UNLOCK</span>
```
