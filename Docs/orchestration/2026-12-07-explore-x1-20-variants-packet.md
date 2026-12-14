# Antigravity packet X1-20: Variant switch (plan and option) on the fund page header

**READY** (7 Dec 2026). The API field is merged (H1-12: `variants` on the summary, FE type `FundVariant`), the red tests of H1-RT4 are merged into `batch/x1`, and the owner accepted the open points on 7 Dec 2026. Labels "Bonus" and "Other" are not in S10: they are pinned in `exploreCopy.variant` by the red tests; build them as given.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x1-variant`. Branch: `ag/x1-variant`. New folder and project. Cut from `batch/explore-candidate after X1 is merged (until then `batch/x1`)`.

## 1. Status and parent
Plan card X1-20 (`Docs/superpowers/plans/2026-12-07-explore-x1-search-fund-page-plan.md`), test id prefix `ex-variant-`. Data: the funds' `family_key` and `option_kind` columns (X1-1). **No endpoint returns the sibling variants of a fund yet.**

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S10 | 1 | `Docs/orchestration/explore-mockups/S10/01-variant-switch-and-an-expanded-list-row.html` | `Docs/orchestration/explore-mockups/S10/01-variant-switch-and-an-expanded-list-row.png` | `Docs/orchestration/explore-mockups/S10/01-variant-switch-and-an-expanded-list-row.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: the fund page header on `/explore/funds/:schemeId` (the list-row variants are X2). Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY the top half of S10: the "Choose a variant" control with the Plan switch (Direct, Regular), the Option switch (Growth, IDCW payout, IDCW reinvest), the "You hold the Regular plan" line when one variant is held, and the note that payout and bonus options use the unit price and are not ranked. **Do not build** the "in a list: one row per fund" half (X2).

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

All strings by key in `exploreCopy.ts` (read-only for you). The numbers, names and dates in the mockup are illustrative: they come from props or the API, never from copy. A string the mockup shows that has no key is reported under "strings flagged NEW" and left out of the code; the red-test handoff adds approved keys.

## 5. DOM, test ids, buttons, roles

Files and props (under `frontend/src/features/explore/`): `components/VariantSwitch.tsx` `{ variants: Variant[]; current: string; onSelect: (schemeId: string) => void }` where `Variant = { scheme_id: string; plan: "direct" | "regular" | null; option: "growth" | "idcw_payout" | "idcw_reinvest" | "bonus" | "other"; held: boolean }` (field names confirmed against the merged backend field `variants` on the fund page summary; `plan` is null for a scheme whose plan is unknown: show it under neither plan switch value and never guess). Test ids: `ex-variant-switch`, `ex-variant-plan`, `ex-variant-option`, `ex-variant-held-note`, `ex-variant-unranked-note`.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| four variants | all four combinations | both switches, current selected | S10 |
| only one plan | a fund with Direct only | the Plan switch is disabled with the one choice shown | S10 |
| a variant held | `held: true` on one | the held line names the held plan | S10 |
| IDCW selected | current option is IDCW | the unranked note appears | S10 |

Open points for the owner: (1) the API field is built (`variants` on the summary; see the status line). (2) Release 1 shows variants of one family only; a fund with a null family shows no switch.

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

A single card under the header with the two switches side by side and the note below. Read the exact boxes below.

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

Every control is a real button or link with a visible label or `aria-label`; focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. A region whose data is `unavailable` renders its state component, never an empty box. Each switch is a `radiogroup` with `radio` roles; a disabled choice has `aria-disabled` and a visible reason; selecting calls `onSelect` and moves focus nowhere surprising.

## 10. Red tests and fixtures

Red tests (Codex, handoff H1-RT3): `VariantSwitch.test.tsx`. Fixtures hand-written until the backend field exists.

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/explore/components/VariantSwitch.tsx`. Allowed: only the files named in this section. Forbidden: everything else, in particular `backend/**`, `frontend/src/shell/**` (Claude flips the route live after review), `frontend/src/features/individual-fund/**` (read it, import from it, never edit it), `exploreCopy.ts` and the other Codex foundation files (read-only: a string or helper you need and cannot find is reported, not added), the red-test files, and any existing screen. A file you need outside the list is reported, not edited.

## 12. Commands

Only `wave-fe-check.sh ag-explore-x1-variant test src/features/explore`, `types`, `lint src/features/explore`, and `build` at the end. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X1-20
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x1-variant (branch ag/x1-variant). Read this packet top to bottom, then the red tests listed in section 10. Show the tests failing, build only the allowed files until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. Build only the regions named in section 3; the mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only.
```

## Appendix A. Reference markup (verbatim, light)

### S10 state 1

```html
<div class="m-wrap"><div class="m-app h600"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; Flexi Cap &rsaquo; <b>Meridian Flexi Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">ME</i><div><h1 style="font-size:17px">Meridian Flexi Cap Fund</h1><div class="m-tags"><span class="m-pill">Direct Growth</span><span class="m-pill">Flexi Cap</span></div></div></div></div><div class="m-card nw"><div class="m-ch"><h3>Choose a variant</h3><span class="m-sub">4 variants of this fund</span></div><div style="display:flex;gap:18px;flex-wrap:wrap;align-items:flex-start"><div><div class="m-sub" style="margin-bottom:4px">Plan</div><span class="m-seg"><span class="on">Direct</span><span>Regular</span></span> <span class="m-fchip" style="margin-left:6px">You hold the Regular plan</span></div><div><div class="m-sub" style="margin-bottom:4px">Option</div><span class="m-seg"><span class="on">Growth</span><span>IDCW payout</span><span>IDCW reinvest</span></span></div></div><p class="m-note" style="margin-top:8px">Payout (IDCW) and bonus options use the unit price, which does not include payouts. Their returns are shown with this note and they are not ranked.</p></div><div class="m-card nw"><div class="m-ch"><h3>In a list: one row per fund</h3><span class="m-sub">Flexi Cap, Direct Growth shown first</span></div><div class="m-tw"><table class="m-t"><tr><th>Fund</th><th class="r">1Y</th><th class="r">3Y</th><th class="c">Rank</th></tr><tr><td ><div class="m-fund"><i class="lg" style="background:#2563EB">ME</i><span><b>Meridian Flexi Cap Fund</b><small>Direct Growth</small></span> <span class="m-pill pos">4 variants &#9662;</span> <span class="m-fchip">You hold Regular</span></div></td><td class="r">21.4%</td><td class="r">22.1%</td><td class="c"><span class="m-rank t">1</span></td></tr><tr><td style="padding-left:26px"><div class="m-fund"><i class="lg" style="background:#2563EB">ME</i><span><b>Regular Growth</b><small>Meridian Mutual Fund</small></span></div></td><td class="r">20.6%</td><td class="r">21.3%</td><td class="c"><span class="m-rank n">of Regular</span></td></tr><tr><td style="padding-left:26px"><div class="m-fund"><i class="lg" style="background:#2563EB">ME</i><span><b>Direct IDCW payout</b><small>Meridian Mutual Fund</small></span> <span class="m-pill">Excludes payouts</span></div></td><td class="r">17.2%</td><td class="r">18.0%</td><td class="c"><span class="m-rank n">&ndash;</span></td></tr><tr><td style="padding-left:26px"><div class="m-fund"><i class="lg" style="background:#2563EB">ME</i><span><b>Regular IDCW payout</b><small>Meridian Mutual Fund</small></span> <span class="m-pill">Excludes payouts</span></div></td><td class="r">16.4%</td><td class="r">17.3%</td><td class="c"><span class="m-rank n">&ndash;</span></td></tr><tr><td ><div class="m-fund"><i class="lg" style="background:#D97706">HA</i><span><b>Harbor Flexi Cap Fund</b><small>Direct Growth</small></span> <span class="m-pill pos">3 variants &#9662;</span></div></td><td class="r">18.9%</td><td class="r">20.4%</td><td class="c"><span class="m-rank t">2</span></td></tr></table></div></div></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p><ol class="steps"><li><i class="mn">1</i><span><b>Plan and option switches</b> at the top of the fund page. Each combination is its own page, <code>/explore/funds/:schemeId</code>; the switch only moves between sibling ids that share a family key. A tag says which plan the family holds.</span></li><li><i class="mn">2</i><span><b>Rank rules.</b> Growth-like variants are ranked within their category and plan. IDCW and bonus variants are shown with returns and a &ldquo;Excludes payouts&rdquo; note and are not ranked (my proposal, sub-decision V1).</span></li><li><i class="mn">3</i><span><b>Expanded row.</b> The chip reveals the other variants in place. Regular next to Direct must not read as a nudge, so no &ldquo;cheaper&rdquo; or &ldquo;better&rdquo; wording appears here (section 15).</span></li></ol>
```
