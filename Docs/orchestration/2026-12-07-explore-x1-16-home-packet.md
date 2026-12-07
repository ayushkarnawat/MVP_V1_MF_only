# Antigravity packet X1-16: Explore home, with and without a portfolio (release 1 regions)

**DRAFT** (7 Dec 2026). Not ready to send. Merged: the foundation, the red tests of H1-RT2 and `GET /explore/home` (fund houses, categories, latest price date: the counters). Still needed: (1) the search card X1-15 merged (the home banner embeds `FundSearchBox`), (2) backend task H1-13 (`GET /explore/home/portfolio`: the numbers inside "Your portfolio, for context") and the red-test updates it carries, (3) the owner's yes on the learn-links point in section 6.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x1-home`. Branch: `ag/x1-home`. New folder and project. Cut from `batch/explore-candidate after X1 is merged (until then `batch/x1`)`.

## 1. Status and parent
Plan card X1-16 (`...x1-search-fund-page-plan.md`), test id prefix `ex-home-`. X2 replaces this page with S26 (category tiles), so build only the regions listed here and keep them as separate components. S1b (no portfolio yet) is the same page with the statement prompt first under the search.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S1 | 1 | `Docs/orchestration/explore-mockups/S1/01-explore-home.html` | `Docs/orchestration/explore-mockups/S1/01-explore-home.png` | `Docs/orchestration/explore-mockups/S1/01-explore-home.tree.json` |
| S1b | 1 | `Docs/orchestration/explore-mockups/S1b/01-explore-home-no-portfolio-yet.html` | `Docs/orchestration/explore-mockups/S1b/01-explore-home-no-portfolio-yet.png` | `Docs/orchestration/explore-mockups/S1b/01-explore-home-no-portfolio-yet.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: `/explore` (the placeholder route from X1-12 is replaced by this page's lazy import). Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY: note 1 (search banner with the headline, sub-line and `FundSearchBox`), the three counters under it (fund houses, SEBI categories, daily prices as of <date>), note 5 (Your portfolio, for context) and note 4 (Learn links). **Do not build** notes 2 and 3 (category tiles, fund houses and quick lists): they arrive with X2 and S26. S1b: the same banner, with the statement prompt ("ONE STEP TO UNLOCK") in the place of the portfolio section.

### S1 state 1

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
Browse by category
Equity (13)
Debt (17)
Hybrid (7)
Other (2)
Large Cap
62 funds
You hold 4
Mid Cap
38 funds
Small Cap
41 funds
You hold 2
Flexi Cap
44 funds
You hold 3
Multi Cap
19 funds
Large & Mid Cap
27 funds
You hold 1
ELSS
38 funds
You hold 2
Focused
24 funds
2
Counts are funds with a recent price. A chip shows how many of them your family holds.
Browse by fund house
55 fund houses
ME
Meridian
HA
Harbor
CE
Cedar
NW
Northwind
SU
Summit
OL
Olive
+ 49 more
Quick lists
New funds, last 90 days
Largest by size
Lowest cost in category
Highest score in category
Shown only after legal review
3
Learn
What is a Flexi Cap fund?
Category guide
How to read the expense ratio
Glossary
What overlap means
Glossary
4
Your portfolio, for context
Family Combined
Funds held
46
Categories
9
Largest category
Flexi Cap · 24%
Flexi Cap 24%
Large Cap 18%
ELSS 12%
Index 11%
Hybrid 10%
Other 25%
Categories you do not hold yet:
Mid Cap →
Multi Cap →
Gold →
Corporate Bond →
5
Prices as of 6 Nov 2026. Past performance may not be indicative of future results. Not investment advice.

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
div.m-card.nw | margin-top:12px
div.m-ch |
h3 |
span.m-seg |
span.on |
span |
span |
span |
div.m-cat |
div.m-tile |
i.m-tb |
b |
small |
span.m-fchip | margin-top:5px
div.m-tile |
i.m-tb |
b |
small |
span.m-note | display:block; margin-top:5px
div.m-tile |
i.m-tb |
b |
small |
span.m-fchip | margin-top:5px
div.m-tile |
i.m-tb |
b |
small |
span.m-fchip | margin-top:5px
div.m-tile |
i.m-tb |
b |
small |
span.m-note | display:block; margin-top:5px
div.m-tile |
i.m-tb |
b |
small |
span.m-fchip | margin-top:5px
div.m-tile |
i.m-tb |
b |
small |
span.m-fchip | margin-top:5px
div.m-tile |
i.m-tb |
b |
small |
span.m-note | display:block; margin-top:5px
i.mn |
p.m-note | margin-top:7px
div.m-grid2 | margin-top:12px
div.m-card.nw |
div.m-ch |
h3 |
span.m-sub |
div | display:flex; gap:5px; flex-wrap:wrap
span.m-pill |
i.lg | background:#2563EB
span.m-pill |
i.lg | background:#D97706
span.m-pill |
i.lg | background:#0D9488
span.m-pill |
i.lg | background:#7C3AED
span.m-pill |
i.lg | background:#E11D48
span.m-pill |
i.lg | background:#65A30D
span.m-pill |
div.m-card.nw |
div.m-ch |
h3 |
div | display:flex; gap:5px; flex-wrap:wrap
span.m-pill |
span.m-pill |
span.m-pill |
span.m-pill |
span.m-fchip.w | align-self:center
i.mn |
div.m-card.nw.m-learn |
div.m-ch |
h3 |
div.m-grid5 | grid-template-columns:repeat(3,minmax(0,1fr))
div.m-tile |
b |
small |
div.m-tile |
b |
small |
div.m-tile |
b |
small |
i.mn |
div.m-card.m-port.nw | margin-top:12px
div.m-ch |
h3 |
span.m-sub |
div.m-stat3 |
div |
small |
b |
div |
small |
b |
div |
small |
b |
div.m-stack |
div.m-stackl |
span | --c:#22C55E
span | --c:#6366F1
span | --c:#F59E0B
span | --c:#0EA5E9
span | --c:#7C3AED
span | --c:#CBD5E1
div.m-gap |
span.m-sub |
a |
a |
a |
a |
i.mn |
p.m-note |

Notes:
1. Search box. In the banner at the top. The market-wide search, the “All funds” search the search plan does not cover. Opens the dropdown in S2.
2. Category tiles. The SEBI categories in four groups, with the number of funds that have a recent price. A “You hold N” chip shows where the family already has funds.
3. Fund houses and quick lists. Fund house, new funds, largest by size, lowest cost. “Highest score in category” appears only after legal sign-off (Q4 answered C).
4. Learn. Category guides and a glossary (Q7). Later this is also the place for a short “other ways to invest” section (section 2).
5. Your portfolio, for context. Permanent since 12 Nov (it was optional before). Reads stored sections, no recompute (E6, E7). With no holdings it becomes the bold prompt in S1b.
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

All strings by key in `exploreCopy.ts`. Strings in the mockup that belong to notes 2 and 3 are not built and need no key. The numbers in the mockup (55, 40, 6 Nov 2026, the fund names and values) are illustrative: they come from props or the API, never from copy.

## 5. DOM, test ids, buttons, roles

Files (under `frontend/src/features/explore/`): `ExplorePage.tsx` (page, uses `PageLayout`; chooses PortfolioSection or StatementPrompt by `hasPortfolio`), `components/PortfolioSection.tsx` `{ portfolio: HomePortfolio }`, `components/StatementPrompt.tsx` `{ onUpload: () => void }` (opens the existing import flow through the existing hook; do not build a new upload). Test ids: `ex-home-page`, `ex-home-banner`, `ex-home-counters`, `ex-home-portfolio`, `ex-home-prompt`, `ex-home-learn-link`.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| with portfolio | `hasPortfolio: true`, a portfolio summary fixture | banner, counters, portfolio section, learn links | S1 |
| no portfolio yet | `hasPortfolio: false` | banner, counters, the statement prompt first under the search, learn links | S1b |
| loading and error | the section's data pending or failed | `SectionState` loading and error for the portfolio section only; the banner always shows | S8 shared states (build with the screen) |

Decided 7 Dec 2026: (1) The counters read `GET /explore/home` (built and merged; hook `useExploreSection`, type `HomeFacts`). The portfolio section reads `GET /explore/home/portfolio` (task H1-13: funds held, categories, largest category, allocation bars, categories not held; statuses `ready`, `no_portfolio`, `not_ready`); `PortfolioSection` takes `{ portfolio: HomePortfolio }` (ready only) and the page shows `StatementPrompt` for `no_portfolio` and the "still being analysed" line for `not_ready`. The prop in section 5 below that says `summary: PortfolioSummary` is replaced by this. (2) The learn links (category guides, glossary) have no destination pages yet: they render as inert links (`aria-disabled`) until the guides exist (no mockup for them).

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Banner full width of the content column; the three counters sit under the search box in a row; the portfolio section is a card below. Read the exact boxes below at 1440; at 1280 and 1536 the content column flexes and the banner text wraps, the cards keep their gaps.

### S1 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 1106 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 1106 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card nw | 175 | 378 | 1232 | 248 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-hero nw | 175 | 116 | 1232 | 234 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 18px |
| m-card m-port nw | 175 | 910 | 1232 | 169 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 18px |
| m-cat | 191 | 423 | 1200 | 153 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-grid2 | 175 | 638 | 1232 | 132 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| steps | 16 | 1198 | 582 | 273 | 13.5px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-side | 33 | 59 | 132 | 1072 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card nw m-learn | 175 | 770 | 1232 | 102 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-grid5 | 191 | 807 | 1200 | 51 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card nw | 175 | 638 | 611 | 97 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card nw | 796 | 638 | 611 | 97 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-stat3 | 191 | 947 | 1200 | 49 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-sbox focus | 194 | 255 | 1194 | 35 | 11px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| m-hstats | 194 | 303 | 1194 | 32 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 392 | 1200 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-gap | 191 | 1043 | 1200 | 22 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tile | 191 | 423 | 294 | 72 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 493 | 423 | 294 | 72 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 795 | 423 | 294 | 72 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 1097 | 423 | 294 | 72 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 191 | 503 | 294 | 72 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 493 | 503 | 294 | 72 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 795 | 503 | 294 | 72 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 1097 | 503 | 294 | 72 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |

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

The search box is the first focus stop on the page; the portfolio section is a labelled region (`aria-labelledby` its heading); the statement prompt is a button. Focus ring is the live token `--ui-focus`; Esc closes the dropdown and keeps the typed text; reduced motion removes any transition; contrast comes from the tokens.

## 10. Red tests and fixtures

Red tests (Codex, handoff H1-RT2, branch `batch/x1-rt2`): `ExplorePage.test.tsx`, `PortfolioSection.test.tsx`, `StatementPrompt.test.tsx` (paths to be confirmed). Fixtures: `portfolio_summary.json` and the home facts fixture, copied from the backend goldens by Codex.

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/explore/ExplorePage.tsx`, `components/PortfolioSection.tsx`, `components/StatementPrompt.tsx`, and the one edit of the lazy import in `frontend/src/shell/routes/explore.route.tsx` is **not** yours: Claude changes the route after review. Allowed: only the files named in this section. Forbidden: everything else, in particular `backend/**`, `frontend/src/shell/**`, `frontend/src/features/individual-fund/**` (another card owns it), `exploreCopy.ts` and the other Codex foundation files (read-only for you: a string or helper you need and cannot find is reported, not added), the red-test files, and any existing screen. A file you need outside the list is reported, not edited.

## 12. Commands

Only `wave-fe-check.sh ag-explore-x1-home test src/features/explore`, `types`, `lint src/features/explore`, and `build` at the end. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X1-16
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x1-home (branch ag/x1-home). Read this packet top to bottom, then the red tests listed in section 10. Show the tests failing, build only the allowed files until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. Build only the regions named in section 3; the mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only.
```

## Appendix A. Reference markup (verbatim, light)

### S1 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-hero nw"><span class="m-eyebrow">EXPLORE</span><h1>See the whole market, <em>not just your own funds.</em></h1><p>Search any mutual fund, browse by category or fund house, and see how each one fits what you already own.</p><div class="m-sbox focus"><span class="m-sic"></span><span class="st ph">Search a fund, fund house or ISIN&hellip;</span><span class="m-kb">/</span></div><div class="m-hstats"><div><b>55</b><small>fund houses</small></div><div><b>40</b><small>SEBI categories</small></div><div><b>Daily</b><small>prices, as of 6 Nov 2026</small></div></div></div><i class="mn">1</i><div class="m-card nw" style="margin-top:12px"><div class="m-ch"><h3>Browse by category</h3><span class="m-seg"><span class="on">Equity (13)</span><span>Debt (17)</span><span>Hybrid (7)</span><span>Other (2)</span></span></div><div class="m-cat"><div class="m-tile"><i class="m-tb"><s></s><s></s><s></s></i><b>Large Cap</b><small>62 funds</small><span class="m-fchip" style="margin-top:5px">You hold 4</span></div><div class="m-tile"><i class="m-tb"><s></s><s></s><s></s></i><b>Mid Cap</b><small>38 funds</small><span class="m-note" style="display:block;margin-top:5px">&nbsp;</span></div><div class="m-tile"><i class="m-tb"><s></s><s></s><s></s></i><b>Small Cap</b><small>41 funds</small><span class="m-fchip" style="margin-top:5px">You hold 2</span></div><div class="m-tile"><i class="m-tb"><s></s><s></s><s></s></i><b>Flexi Cap</b><small>44 funds</small><span class="m-fchip" style="margin-top:5px">You hold 3</span></div><div class="m-tile"><i class="m-tb"><s></s><s></s><s></s></i><b>Multi Cap</b><small>19 funds</small><span class="m-note" style="display:block;margin-top:5px">&nbsp;</span></div><div class="m-tile"><i class="m-tb"><s></s><s></s><s></s></i><b>Large &amp; Mid Cap</b><small>27 funds</small><span class="m-fchip" style="margin-top:5px">You hold 1</span></div><div class="m-tile"><i class="m-tb"><s></s><s></s><s></s></i><b>ELSS</b><small>38 funds</small><span class="m-fchip" style="margin-top:5px">You hold 2</span></div><div class="m-tile"><i class="m-tb"><s></s><s></s><s></s></i><b>Focused</b><small>24 funds</small><span class="m-note" style="display:block;margin-top:5px">&nbsp;</span></div></div><i class="mn">2</i><p class="m-note" style="margin-top:7px">Counts are funds with a recent price. A chip shows how many of them your family holds.</p></div><div class="m-grid2" style="margin-top:12px"><div class="m-card nw"><div class="m-ch"><h3>Browse by fund house</h3><span class="m-sub">55 fund houses</span></div><div style="display:flex;gap:5px;flex-wrap:wrap"><span class="m-pill"><i class="lg" style="background:#2563EB">ME</i>Meridian</span><span class="m-pill"><i class="lg" style="background:#D97706">HA</i>Harbor</span><span class="m-pill"><i class="lg" style="background:#0D9488">CE</i>Cedar</span><span class="m-pill"><i class="lg" style="background:#7C3AED">NW</i>Northwind</span><span class="m-pill"><i class="lg" style="background:#E11D48">SU</i>Summit</span><span class="m-pill"><i class="lg" style="background:#65A30D">OL</i>Olive</span><span class="m-pill">+ 49 more</span></div></div><div class="m-card nw"><div class="m-ch"><h3>Quick lists</h3></div><div style="display:flex;gap:5px;flex-wrap:wrap"><span class="m-pill">New funds, last 90 days</span><span class="m-pill">Largest by size</span><span class="m-pill">Lowest cost in category</span><span class="m-pill">Highest score in category</span><span class="m-fchip w" style="align-self:center">Shown only after legal review</span></div></div><i class="mn">3</i></div><div class="m-card nw m-learn"><div class="m-ch"><h3>Learn</h3></div><div class="m-grid5" style="grid-template-columns:repeat(3,minmax(0,1fr))"><div class="m-tile"><b>What is a Flexi Cap fund?</b><small>Category guide</small></div><div class="m-tile"><b>How to read the expense ratio</b><small>Glossary</small></div><div class="m-tile"><b>What overlap means</b><small>Glossary</small></div></div></div><i class="mn">4</i><div class="m-card m-port nw" style="margin-top:12px"><div class="m-ch"><h3>Your portfolio, for context</h3><span class="m-sub">Family Combined</span></div><div class="m-stat3"><div><small>Funds held</small><b>46</b></div><div><small>Categories</small><b>9</b></div><div><small>Largest category</small><b>Flexi Cap &middot; 24%</b></div></div><div class="m-stack"><i style="width:24%;background:#22C55E"></i><i style="width:18%;background:#6366F1"></i><i style="width:12%;background:#F59E0B"></i><i style="width:11%;background:#0EA5E9"></i><i style="width:10%;background:#7C3AED"></i><i style="width:25%;background:#CBD5E1"></i></div><div class="m-stackl"><span style="--c:#22C55E">Flexi Cap 24%</span><span style="--c:#6366F1">Large Cap 18%</span><span style="--c:#F59E0B">ELSS 12%</span><span style="--c:#0EA5E9">Index 11%</span><span style="--c:#7C3AED">Hybrid 10%</span><span style="--c:#CBD5E1">Other 25%</span></div><div class="m-gap"><span class="m-sub">Categories you do not hold yet:</span><a>Mid Cap &rarr;</a><a>Multi Cap &rarr;</a><a>Gold &rarr;</a><a>Corporate Bond &rarr;</a></div></div><i class="mn">5</i><p class="m-note">Prices as of 6 Nov 2026. Past performance may not be indicative of future results. Not investment advice.</p></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p><ol class="steps"><li><i class="mn">1</i><span><b>Search box.</b> In the banner at the top. The market-wide search, the &ldquo;All funds&rdquo; search the search plan does not cover. Opens the dropdown in S2.</span></li><li><i class="mn">2</i><span><b>Category tiles.</b> The SEBI categories in four groups, with the number of funds that have a recent price. A &ldquo;You hold N&rdquo; chip shows where the family already has funds.</span></li><li><i class="mn">3</i><span><b>Fund houses and quick lists.</b> Fund house, new funds, largest by size, lowest cost. &ldquo;Highest score in category&rdquo; appears only after legal sign-off (Q4 answered C).</span></li><li><i class="mn">4</i><span><b>Learn.</b> Category guides and a glossary (Q7). Later this is also the place for a short &ldquo;other ways to invest&rdquo; section (section 2).</span></li><li><i class="mn">5</i><span><b>Your portfolio, for context.</b> Permanent since 12 Nov (it was optional before). Reads stored sections, no recompute (E6, E7). With no holdings it becomes the bold prompt in S1b.</span></li></ol>
```

### S1b state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-hero nw"><span class="m-eyebrow">EXPLORE</span><h1>See the whole market, <em>not just your own funds.</em></h1><p>Search any mutual fund, browse by category or fund house, and see how each one fits what you already own.</p><div class="m-sbox focus"><span class="m-sic"></span><span class="st ph">Search a fund, fund house or ISIN&hellip;</span><span class="m-kb">/</span></div><div class="m-hstats"><div><b>55</b><small>fund houses</small></div><div><b>40</b><small>SEBI categories</small></div><div><b>Daily</b><small>prices, as of 6 Nov 2026</small></div></div></div><i class="mn">1</i><div style="margin-top:12px"><div class="m-cta nw"><div><span class="m-eyebrow">ONE STEP TO UNLOCK</span>
```
