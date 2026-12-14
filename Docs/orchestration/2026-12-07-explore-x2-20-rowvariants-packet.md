# Antigravity packet X2-20: List-row variants: one row per fund, the other variants expand in place (S10, list half)

**READY** (8 Dec 2026). The API field of gap 1 is merged (backend H2-10: `variants: Variant[]` on every list row, golden `backend/tests/golden/explore/category_funds_variants.json`, copied unchanged to `frontend/src/features/explore/fixtures/category_funds_variants.json`); the red tests of H2-RT2 are committed on `batch/x2-rt2` (commit 622c0442); the owner accepted every open point on 8 Dec (section 6). Send after X2-19 (`RankCell`) is merged; X2-15 mounts these pieces later (Claude wires them in X2-22).

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x2-rowvariants`. Branch: `ag/x2-rowvariants`. New folder and project. Cut from `batch/x2 once X2-14, the X1 cards this card depends on and the red tests of H2-RT2 are merged`.

## 1. Status and parent
Plan card X2-20, test id prefix `ex-variant-`. **Card X1-20 builds the top half of S10 (the "Choose a variant" switch on the fund page, test ids `ex-variant-switch`, `-plan`, `-option`, `-held-note`, `-unranked-note`); this card builds only the bottom half, "In a list: one row per fund".** Data: the funds' `family_key` and `option_kind` columns (X1-1); the list envelope of `GET /explore/categories/{key}/funds` and `/amcs/{key}/funds` (`backend/app/services/explore/lists.py`, goldens `category_funds.json`, `amc_funds.json`).

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S10 | 1 | `Docs/orchestration/explore-mockups/S10/01-variant-switch-and-an-expanded-list-row.html` | `Docs/orchestration/explore-mockups/S10/01-variant-switch-and-an-expanded-list-row.png` | `Docs/orchestration/explore-mockups/S10/01-variant-switch-and-an-expanded-list-row.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: list rows on `/explore/categories/:categoryKey` and `/explore/amcs/:amcKey` (mounted by Claude in the integration step X2-22; the host table files belong to X2-15 and X2-16). Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY the lower card of S10 (note 3, "Expanded row", and note 2, "Rank rules"): **(1)** on the listed row, after the fund name and plan line, the chip `<n> variants ▾` (n counts the listed row too: Meridian's 4 are the Direct Growth row plus three below it); **(2)** on the same row, the tag `You hold Regular` when another plan of the same fund is held (the plan's name is the held variant's plan); **(3)** below the row, when the chip is open, one indented row per other variant: fund logo (indented 26 px in the drawing), the label (`Regular Growth`, `Direct IDCW payout`, `Regular IDCW payout`: the plan then the option), the fund house under it, the chip `Excludes payouts` on payout and bonus options, then 1Y and 3Y; **(4)** the rank cell of a variant row, **only while ranks are visible**: `of Regular` for a growth variant of the other plan, `–` for IDCW and bonus. Wording rule from note 3: no `cheaper` or `better` anywhere. **Do not build** the top half of S10 (variant switch, X1-20), the `Rank` column header or the rank badges of the listed row (X2-19 `RankCell`), the `FUND / 1Y / 3Y / RANK` table frame (X2-15), or the sentence `Flexi Cap, Direct Growth shown first` (a drawing caption).

### S10 state 1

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
Direct Growth
Flexi Cap
Choose a variant
4 variants of this fund
Plan
Direct
Regular
You hold the Regular plan
Option
Growth
IDCW payout
IDCW reinvest
Payout (IDCW) and bonus options use the unit price, which does not include payouts. Their returns are shown with this note and they are not ranked.
In a list: one row per fund
Flexi Cap, Direct Growth shown first
Fund
1Y
3Y
Rank
ME
Meridian Flexi Cap Fund
Direct Growth
4 variants ▾
You hold Regular
21.4%
22.1%
1
ME
Regular Growth
Meridian Mutual Fund
20.6%
21.3%
of Regular
ME
Direct IDCW payout
Meridian Mutual Fund
Excludes payouts
17.2%
18.0%
–
ME
Regular IDCW payout
Meridian Mutual Fund
Excludes payouts
16.4%
17.3%
–
HA
Harbor Flexi Cap Fund
Direct Growth
3 variants ▾
18.9%
20.4%
2

Elements:
div.m-wrap |
div.m-app.h600 |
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
h1 | font-size:17px
div.m-tags |
span.m-pill |
span.m-pill |
div.m-card.nw |
div.m-ch |
h3 |
span.m-sub |
div | display:flex; gap:18px; flex-wrap:wrap; align-items:flex-start
div |
div.m-sub | margin-bottom:4px
span.m-seg |
span.on |
span |
span.m-fchip | margin-left:6px
div |
div.m-sub | margin-bottom:4px
span.m-seg |
span.on |
span |
span |
p.m-note | margin-top:8px
div.m-card.nw |
div.m-ch |
h3 |
span.m-sub |
div.m-tw |
table.m-t |
tr |
th |
th.r |
th.r |
th.c |
tr |
td |
div.m-fund |
i.lg | background:#2563EB
span |
b |
small |
span.m-pill.pos |
span.m-fchip |
td.r |
td.r |
td.c |
span.m-rank.t |
tr |
td | padding-left:26px
div.m-fund |
i.lg | background:#2563EB
span |
b |
small |
td.r |
td.r |
td.c |
span.m-rank.n |
tr |
td | padding-left:26px
div.m-fund |
i.lg | background:#2563EB
span |
b |
small |
span.m-pill |
td.r |
td.r |
td.c |
span.m-rank.n |
tr |
td | padding-left:26px
div.m-fund |
i.lg | background:#2563EB
span |
b |
small |
span.m-pill |
td.r |
td.r |
td.c |
span.m-rank.n |
tr |
td |
div.m-fund |
i.lg | background:#D97706
span |
b |
small |
span.m-pill.pos |
td.r |
td.r |
td.c |
span.m-rank.t |

Notes:
1. Plan and option switches at the top of the fund page. Each combination is its own page, /explore/funds/:schemeId; the switch only moves between sibling ids that share a family key. A tag says which plan the family holds.
2. Rank rules. Growth-like variants are ranked within their category and plan. IDCW and bonus variants are shown with returns and a “Excludes payouts” note and are not ranked (my proposal, sub-decision V1).
3. Expanded row. The chip reveals the other variants in place. Regular next to Direct must not read as a nudge, so no “cheaper” or “better” wording appears here (section 15).
```

## 4. Every string, verbatim

All strings by key in `exploreCopy.ts` (read-only for you); the red-test handoff adds the mockup strings with exact-match tests: `<n> variants`, `You hold <plan>` (plan `Regular` / `Direct`), `Excludes payouts`, `of Regular` (`of <plan>`), `–`, and the labels `Direct`, `Regular`, `Growth`, `IDCW payout`, `IDCW reinvest`. H2-RT2 added them in a NEW exported object **`exploreVariantCopy`** (`count`, `held`, `excludes`, `ofPlan`, `unranked`, `direct`, `regular`, `growth`, `idcwPayout`, `idcwReinvest`, `bonus`, `other`, `show`, `hide`). **NEW, approved by the owner 8 Dec:** `1 variant` is never shown (a fund with no other variant has no chip), `Bonus` and `Other` as option labels, the chip's `aria-label` (`Show <n> variants of <fund>` / `Hide variants of <fund>`). Names, returns and the fund house in the drawing are illustrative; they come from the API.

## 5. DOM, test ids, buttons, roles

**Files** (under `frontend/src/features/explore/components/`): new `VariantRows.tsx` exporting three components (props contracts in `components/VariantRows.props.ts`, re-exported by `VariantToggle.props.ts` and `HeldVariantTag.props.ts`; read-only). `VariantToggle` `{ count: number; expanded: boolean; onToggle: () => void; controlsId: string; fundName: string }` (a button, `aria-expanded`, `aria-controls`); `HeldVariantTag` `{ plan: "direct" | "regular" }`; `VariantRows` `{ id: string; variants: ListVariant[]; columns: ReadonlyArray<string>; showRank: boolean }` where `columns` is the parent table's column keys in order (the parent passes its own list; the component renders the cells it knows, `fund`, `ret_1y`, `ret_3y`, `rank`, and an empty `<td>` for any other key, never a guessed figure) and it returns one `<tr>` per variant. `ListVariant = { scheme_id: string; name: string; amc_name: string; plan: "direct" | "regular" | null; option: OptionKind | null; ret_1y: string | null; ret_3y: string | null; held: boolean; rank_scope: "this_list" | "other_plan" | "not_ranked" }` is declared in `VariantRows.props.ts` (the frontend `types.ts` has not adopted the backend field yet; the backend `Variant` in `backend/app/services/explore/lists.py` has the same fields, with `option` never null: decided 8 Dec, build against the contract, Claude reconciles the type in X2-22). `OptionKind` is in `types.ts`. Reuse: `SchemeLogo` (`size="sm"`), `formatPercent`, `planPill`. Each variant row's name is a link to `/explore/funds/:scheme_id`.

**API contract (gap 1 closed, backend H2-10):** each list row carries `variants`, the other sibling schemes of the same `family_key` (every other plan and option), each with `ret_1y`, `ret_3y`, `held` and `rank_scope`, sorted growth first, then Direct before Regular. Returns arrive as percent strings (the fund page's unit). **A missing field: stop and report.**

**Test ids:** `ex-variant-toggle` (the chip), `ex-variant-row` (each expanded row), `ex-variant-excludes` (the `Excludes payouts` chip), `ex-variant-held` (the `You hold <plan>` tag on the listed row), `ex-variant-rank` (the rank cell). **Clash check:** X1-20 owns `ex-variant-switch`, `ex-variant-plan`, `ex-variant-option`, `ex-variant-held-note`, `ex-variant-unranked-note`; none of mine repeats them (`ex-variant-held` is the tag on a list row, `ex-variant-held-note` is the line on the fund page).

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| collapsed | listed row with 3 other variants | the chip `4 variants ▾`, no variant rows | S10 |
| expanded | click the chip | three indented rows, `aria-expanded=true`; click again collapses | S10 |
| held other plan | a variant with `held: true` and a plan different from the listed row | `You hold Regular` on the listed row | S10 |
| held the listed fund | the listed row's own `held: true` | no `HeldVariantTag` (the `HeldBadge` of the table covers it) | none |
| payout and bonus | `option: idcw_payout` or `bonus` | `Excludes payouts` chip on that row | S10 |
| rank hidden | `showRank: false` (the default fixture) | no rank cell and no `of Regular` text anywhere in the DOM | S10, note 2, plus the flag rule |
| rank visible | `showRank: true` and the named flag-on fixture | `of Regular` for `other_plan`, `–` for `not_ranked` | S10 |
| single variant | `variants: []` | no chip, no tag | none |
| held by another member | `held_by_other_members` | not shown (no mockup) | none |

**Owner decisions of 8 Dec** (all of Claude's recommendations accepted; the red tests assume exactly these): (1) **The API field.** Decided 8 Dec: closed by the merged backend field `variants` (H2-10); build against `VariantRows.props.ts`. (2) **Which options carry `Excludes payouts`.** Decided 8 Dec: payout, reinvest and bonus carry it; `other` does not (tested). (3) **`of Regular`.** Decided 8 Dec: kept verbatim, shown only with ranks on. (4) **The `Rank` column and its badges** belong to X2-19; with ranks hidden this card draws no rank cell at all. (Not this card: the fund-page `VariantSwitch` option "other" of X1-20 is not yet put to the owner.)

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px: the table is 1200 px wide inside a card; a variant row is about 38 px high, its name cell indented 26 px (`--space-6` by role) from the listed row's logo, the logo smaller than the listed row's; the chip `<n> variants` is a pill 23 px high with a caret, sitting after the name block; `Excludes payouts` is a 17 px high outline chip after the fund house line; 1Y and 3Y are right-aligned under the same headings as the listed row; the rank cell is centred. Read the exact boxes below.

### S10 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 600 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h600 | 16 | 42 | 1408 | 600 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card nw | 175 | 332 | 1232 | 257 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-tw | 191 | 369 | 1200 | 206 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-t | 191 | 369 | 1200 | 206 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card nw | 175 | 195 | 1232 | 127 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| steps | 16 | 692 | 582 | 203 | 13.5px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-side | 33 | 59 | 132 | 539 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 47 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 197 | 393 | 797 | 27 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 197 | 543 | 797 | 27 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 217 | 430 | 777 | 27 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 217 | 468 | 777 | 27 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-fund | 217 | 505 | 777 | 27 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 648 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 209 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 346 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 233 | 47 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-note | 191 | 281 | 410 | 27 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| c | 1191 | 387 | 200 | 38 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 1191 | 425 | 200 | 38 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 1191 | 462 | 200 | 38 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 1191 | 500 | 200 | 38 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 1191 | 538 | 200 | 37 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 311 | 17 | 366 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 69 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |

## 9. Accessibility and keyboard

Every control is a real button or link with a visible label or `aria-label`; focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. A region whose data is `unavailable` renders its state component, never an empty box. The chip is a real button with `aria-expanded` and `aria-controls` the id of the variant rows (`VariantRows` gives its rows the ids `<id>-0`, `<id>-1` and so on, and the chip lists them in `aria-controls`; `controlsId` is that prefix); expanding does not move focus; Esc is not needed; the variant rows are in the tab order only through their links; a variant row's accessible name is its label plus the fund name (`Regular Growth, Meridian Flexi Cap Fund`).

## 10. Red tests and fixtures

Red tests (Codex, handoff H2-RT2, branch `batch/x2-rt2`, under `frontend/src/features/explore/`): `components/VariantRows.test.tsx` and the `exploreVariantCopy` block of `exploreCopy.test.ts`. Prop contracts (read-only): `components/VariantRows.props.ts`, `components/VariantToggle.props.ts`, `components/HeldVariantTag.props.ts`. Fixtures: `fixtures/category_funds_variants.json` (identical to the backend golden) and `fixtures/category_funds_variants_flags_on.json` (hand-written to the contract shape, ranks on). One `it` per row of section 6; the no-literal test that the strings `cheaper`, `better`, `recommended` never appear and that no X1-20 switch id is used. (Note for Claude: `fixtures/category_funds_variants.README.md` still says "Owner decision pending" and "needs reconciliation"; update it when the type is adopted.)

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/explore/components/VariantRows.tsx`. Allowed: only the file named in this section. Forbidden: everything else, in particular `backend/**`, `frontend/src/shell/**` (Claude flips the route live after review and, in the integration step X2-22, mounts the pieces that live inside other cards' files), `frontend/src/features/individual-fund/**` (read it, import from it, never edit it), `exploreCopy.ts`, `types.ts`, `api.ts`, `exploreFormat.ts`, `useExploreSection.ts` and the other Codex foundation files (read-only: a string, type, api method or helper you need and cannot find is reported, not added), the components of X2-14 (`SortableTable`, `Pagination`, `FilterChips`: import them, never edit them), the red-test files and the `*.props.ts` contracts, and any existing screen. A file you need outside the list is reported, not edited. Also forbidden: `VariantSwitch.tsx` (card X1-20), `RankedFundTable.tsx`, `RankCell.tsx` and `ScoreChip.tsx` (cards X2-15 and X2-19).

## 12. Commands

Only `wave-fe-check.sh ag-explore-x2-rowvariants test src/features/explore`, `types`, `lint src/features/explore`, and `build` at the end. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X2-20
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x2-rowvariants (branch ag/x2-rowvariants). Read this packet top to bottom, then the red tests listed in section 10. Show the tests failing, build only the allowed files until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. Build only the regions named in section 3; the mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only. Money is never added on the client. Mobile is not touched.
```

## Appendix A. Reference markup (verbatim, light)

### S10 state 1

```html
<div class="m-wrap"><div class="m-app h600"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; Flexi Cap &rsaquo; <b>Meridian Flexi Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">ME</i><div><h1 style="font-size:17px">Meridian Flexi Cap Fund</h1><div class="m-tags"><span class="m-pill">Direct Growth</span><span class="m-pill">Flexi Cap</span></div></div></div></div><div class="m-card nw"><div class="m-ch"><h3>Choose a variant</h3><span class="m-sub">4 variants of this fund</span></div><div style="display:flex;gap:18px;flex-wrap:wrap;align-items:flex-start"><div><div class="m-sub" style="margin-bottom:4px">Plan</div><span class="m-seg"><span class="on">Direct</span><span>Regular</span></span> <span class="m-fchip" style="margin-left:6px">You hold the Regular plan</span></div><div><div class="m-sub" style="margin-bottom:4px">Option</div><span class="m-seg"><span class="on">Growth</span><span>IDCW payout</span><span>IDCW reinvest</span></span></div></div><p class="m-note" style="margin-top:8px">Payout (IDCW) and bonus options use the unit price, which does not include payouts. Their returns are shown with this note and they are not ranked.</p></div><div class="m-card nw"><div class="m-ch"><h3>In a list: one row per fund</h3><span class="m-sub">Flexi Cap, Direct Growth shown first</span></div><div class="m-tw"><table class="m-t"><tr><th>Fund</th><th class="r">1Y</th><th class="r">3Y</th><th class="c">Rank</th></tr><tr><td ><div class="m-fund"><i class="lg" style="background:#2563EB">ME</i><span><b>Meridian Flexi Cap Fund</b><small>Direct Growth</small></span> <span class="m-pill pos">4 variants &#9662;</span> <span class="m-fchip">You hold Regular</span></div></td><td class="r">21.4%</td><td class="r">22.1%</td><td class="c"><span class="m-rank t">1</span></td></tr><tr><td style="padding-left:26px"><div class="m-fund"><i class="lg" style="background:#2563EB">ME</i><span><b>Regular Growth</b><small>Meridian Mutual Fund</small></span></div></td><td class="r">20.6%</td><td class="r">21.3%</td><td class="c"><span class="m-rank n">of Regular</span></td></tr><tr><td style="padding-left:26px"><div class="m-fund"><i class="lg" style="background:#2563EB">ME</i><span><b>Direct IDCW payout</b><small>Meridian Mutual Fund</small></span> <span class="m-pill">Excludes payouts</span></div></td><td class="r">17.2%</td><td class="r">18.0%</td><td class="c"><span class="m-rank n">&ndash;</span></td></tr><tr><td style="padding-left:26px"><div class="m-fund"><i class="lg" style="background:#2563EB">ME</i><span><b>Regular IDCW payout</b><small>Meridian Mutual Fund</small></span> <span class="m-pill">Excludes payouts</span></div></td><td class="r">16.4%</td><td class="r">17.3%</td><td class="c"><span class="m-rank n">&ndash;</span></td></tr><tr><td ><div class="m-fund"><i class="lg" style="background:#D97706">HA</i><span><b>Harbor Flexi Cap Fund</b><small>Direct Growth</small></span> <span class="m-pill pos">3 variants &#9662;</span></div></td><td class="r">18.9%</td><td class="r">20.4%</td><td class="c"><span class="m-rank t">2</span></td></tr></table></div></div></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p><ol class="steps"><li><i class="mn">1</i><span><b>Plan and option switches</b> at the top of the fund page. Each combination is its own page, <code>/explore/funds/:schemeId</code>; the switch only moves between sibling ids that share a family key. A tag says which plan the family holds.</span></li><li><i class="mn">2</i><span><b>Rank rules.</b> Growth-like variants are ranked within their category and plan. IDCW and bonus variants are shown with returns and a &ldquo;Excludes payouts&rdquo; note and are not ranked (my proposal, sub-decision V1).</span></li><li><i class="mn">3</i><span><b>Expanded row.</b> The chip reveals the other variants in place. Regular next to Direct must not read as a nudge, so no &ldquo;cheaper&rdquo; or &ldquo;better&rdquo; wording appears here (section 15).</span></li></ol>
```
