# Antigravity packet SV2-SF-4: Mobile "Your funds’ scores"

**DRAFT** (9 Dec 2026). READY once Claude has cloned `batch/sv2` and copied the SV4 pictures in. Red tests, contract (`MobileFundScores.props.ts`), shared module and the route are on the branch. The owner approved SV4 and the wording on 9 Dec.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-sv2-fs-mobile`. Branch: `ag/sv2-fs-mobile`. New folder and project (cloned by Claude from the lane, then the mockup pictures copied in). Cut from `batch/sv2 (merge 50a604f6 or later: the route, goldens, the 3 Dec card wording and the red tests are all there)`.

## 1. Status and parent
Plan card SF-4 (`Docs/superpowers/plans/2026-12-09-scorer-v2-frontend-packets-plan.md`). Same payload, helpers and chip as SF-3 (a separate card, built in parallel by another folder: do not touch `FundScoresGroup.tsx`; the contract type `MobileFundScoresProps` equals `FundScoresGroupProps`). **This card builds one new component, `mobile/features/analytics/MobileFundScores.tsx`, and mounts it in `MobileAnalyticsView.tsx` in place of the V1 scorer section. Nothing else.**

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| SV4 | 1 | `Docs/orchestration/explore-mockups/SV4/01-list.html` | `Docs/orchestration/explore-mockups/SV4/01-list.png` | `Docs/orchestration/explore-mockups/SV4/01-list.tree.json` |
| SV4 | 2 | `Docs/orchestration/explore-mockups/SV4/02-not-scored-only.html` | `Docs/orchestration/explore-mockups/SV4/02-not-scored-only.png` | `Docs/orchestration/explore-mockups/SV4/02-not-scored-only.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: the mobile Analytics view (375 px wide; the existing mobile analytics route). Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY the card with the heading `Your funds’ scores` (everything below the `Analytics` page title in the drawing).

| Part | Taken from | Rule |
|---|---|---|
| Heading | `fundScoresCopy.mobileHeading` | card title |
| Count line | `countLine(data.counts)` | muted note under the heading |
| One list item per `data.rows` entry | sorted immutably as in SF-3: score descending, no-score rows last, ties by `fund_name` then `scheme_id` (copy first, never mutate the prop) | a semantic `<ul>`/`<li>` |
| Left: fund name | `row.fund_name` as a button | bold, small, truncates with `title`; under it `mobileRankText(row)` (`Rank 1 of 23`) as a note; for an IDCW row `exploreScoreCardCopy.growthTwin` |
| Right: band and score | the band **pill** (`data-testid="score-band-pill"`, the word only), then `row.score` bold | a not-scored row shows `notScoredLine(row.text_key)` and **no pill** and no score |

No total, no portfolio number, no flags column (flags are desktop and PDF only).

### SV4 state 1

```text
Strings:
Analytics
Your funds’ scores
7 of 9 funds scored; 2 not scored yet
Meridian Flexi Cap Fund
Rank 1 of 23
Excellent
84.2
Harbor Large Cap Fund
Rank 2 of 25
Good
77.7
Orbit ELSS Tax Saver
Rank 9 of 30
Good
69.0
Summit Mid Cap Fund
Rank 11 of 19
Average
58.3
Pinnacle Multi Cap Fund
Rank 4 of 8
Average
55.4
Crest Small Cap Fund
Rank 14 of 18
Below Average
41.9
Zenith Value Fund
Rank 12 of 12
Weak
22.6
Lotus Balanced Advantage Fund
Not scored yet: our score covers diversified equity funds for now
Nimbus Corporate Bond Fund
Not scored yet: our score covers diversified equity funds for now

Elements:
div.m-wrap | max-width:375px
div.m-app | padding:14px; min-height:560px
h1 | font-size:15px; margin-bottom:8px
div.m-card |
div.m-ch |
h3 |
p.m-note |
div | display:flex; justify-content:space-between; align-items:center; padding:9px 0; border-bottom:1px solid var(--a-div)
div |
b | font-size:11px
div.m-note |
div | text-align:right
span.sv-band.sv-ex |
div |
b |
div | display:flex; justify-content:space-between; align-items:center; padding:9px 0; border-bottom:1px solid var(--a-div)
div |
b | font-size:11px
div.m-note |
div | text-align:right
span.sv-band.sv-gd |
div |
b |
div | display:flex; justify-content:space-between; align-items:center; padding:9px 0; border-bottom:1px solid var(--a-div)
div |
b | font-size:11px
div.m-note |
div | text-align:right
span.sv-band.sv-gd |
div |
b |
div | display:flex; justify-content:space-between; align-items:center; padding:9px 0; border-bottom:1px solid var(--a-div)
div |
b | font-size:11px
div.m-note |
div | text-align:right
span.sv-band.sv-av |
div |
b |
div | display:flex; justify-content:space-between; align-items:center; padding:9px 0; border-bottom:1px solid var(--a-div)
div |
b | font-size:11px
div.m-note |
div | text-align:right
span.sv-band.sv-av |
div |
b |
div | display:flex; justify-content:space-between; align-items:center; padding:9px 0; border-bottom:1px solid var(--a-div)
div |
b | font-size:11px
div.m-note |
div | text-align:right
span.sv-band.sv-bl |
div |
b |
div | display:flex; justify-content:space-between; align-items:center; padding:9px 0; border-bottom:1px solid var(--a-div)
div |
b | font-size:11px
div.m-note |
div | text-align:right
span.sv-band.sv-wk |
div |
b |
div | padding:9px 0; border-bottom:1px solid var(--a-div)
b | font-size:11px
div.m-note |
div | padding:9px 0; border-bottom:1px solid var(--a-div)
b | font-size:11px
div.m-note |

Notes:
```

### SV4 state 2

```text
Strings:
Analytics
Your funds’ scores
0 of 2 funds scored; 2 not scored yet
Lotus Balanced Advantage Fund
Not scored yet: our score covers diversified equity funds for now
Nimbus Corporate Bond Fund
Not scored yet: our score covers diversified equity funds for now

Elements:
div.m-wrap | max-width:375px
div.m-app | padding:14px; min-height:560px
h1 | font-size:15px; margin-bottom:8px
div.m-card |
div.m-ch |
h3 |
p.m-note |
div | padding:9px 0; border-bottom:1px solid var(--a-div)
b | font-size:11px
div.m-note |
div | padding:9px 0; border-bottom:1px solid var(--a-div)
b | font-size:11px
div.m-note |

Notes:
```

## 4. Every string, verbatim

**Every visible string** comes from one of three places, never typed in a component: (1) `fundScoresCopy` and `fundScoresColumns` in `frontend/src/features/fund-scores/fundScoresLogic.ts` (group title, mobile heading, the seven column labels); (2) the helpers in the same file (`countLine`, `rankText`, `mobileRankText`, `changeText`, `notScoredLine`, `flagChips`); (3) the payload itself (fund names, member names, band words, scores) and `exploreScoreCardCopy` from `features/explore/exploreCopy.ts` for the not-scored reasons and the line `Scored on the Growth plan of this fund`. The approved 3 Dec wording is already there. **If the mockup shows a sentence that none of these produces, stop and report; never type it.** Money and ratios are decimal strings from the payload; do not `Number()` them (the only allowed `Number()` is none: this card draws no chart).

New sentences in this card: **none**.

## 5. DOM, test ids, buttons, roles

Files: new `frontend/src/mobile/features/analytics/MobileFundScores.tsx` exporting `MobileFundScores({ data, onOpenFund })` exactly as `MobileFundScores.props.ts` says (it lists every `data-testid`). Test ids: `mobile-fund-scores` (root, a `section` with `aria-labelledby`), `mobile-fund-scores-count`, `mobile-fund-scores-list`; per item `mobile-fund-scores-row-<scheme_id>`, `-name-`, `-band-`, `-score-`, `-rank-`, `-growth-`. The name is a real `<button>` calling `onOpenFund(row.scheme_id)`; the whole row's tap area is at least the same height as the neighbouring mobile rows. Non-ready payload: render nothing (`null`).

**Mount** (`MobileAnalyticsView.tsx`, the only edit there): replace the `Section 4: Scorer` block (`<ScorerSection ... />`, near line 185) with `<MobileFundScores data={...} onOpenFund={...} />` fed by `fetchFundScores(scope)` from `@/features/fund-scores/api` with the same scope, loading and error pattern as the sections around it. `onOpenFund` navigates to `/explore/funds/${schemeId}`. Remove only the now-unused scorer state and handlers **in that file** (`scoreSummary`, `scoreLoading`, `handleOpenScoreModal` and their imports) if nothing else in the file uses them; if something does, leave it and report. Do not delete any other file.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| ready, mixed | `fund_scores.json` | count line, seven scored rows then two not-scored rows | SV4 state 1 |
| none scored | a payload with 0 of 2 | count line `0 of 2 funds scored; 2 not scored yet`, two reason rows, no chips | SV4 state 2 |
| IDCW | `idcw_growth_twin: true` | growth line under the name | text from the helper |
| hidden | `fund_scores_hidden.json` | nothing at all (the section is absent) | none |
| loading, error | as the neighbouring sections | as the neighbours | none |

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 375 px from SV4 state 1: the card has the same inner padding as the other mobile analytics cards; each item is a flex row (`justify-content:space-between`, vertical centre, a hairline divider between items); the left block takes the free width with `min-width:0` and truncates the name; the right block is content-width and right-aligned. **No horizontal scroll at 375 px**; check a 40-character fund name (`fund_scores_long_names.json`). Copy the row spacing and divider tokens from the neighbouring mobile list sections, do not invent CSS.

### SV4 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 375 | 595 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app | 16 | 42 | 375 | 595 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 31 | 82 | 345 | 530 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 47 | 96 | 313 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-band sv-bl | 275 | 406 | 85 | 17 | 9.5px 700 | rgb(217, 119, 6) | color(srgb 0.973176 0.904 0.824235) | 99px |
| sv-band sv-av | 303 | 298 | 57 | 19 | 9.5px 700 | rgb(75, 75, 75) | rgb(245, 245, 245) | 99px |
| sv-band sv-av | 303 | 352 | 57 | 19 | 9.5px 700 | rgb(75, 75, 75) | rgb(245, 245, 245) | 99px |
| sv-band sv-ex | 300 | 142 | 60 | 17 | 9.5px 700 | rgb(255, 255, 255) | rgb(34, 197, 94) | 99px |
| sv-band sv-gd | 317 | 194 | 43 | 17 | 9.5px 700 | rgb(21, 128, 61) | rgb(234, 251, 240) | 99px |
| sv-band sv-gd | 317 | 246 | 43 | 17 | 9.5px 700 | rgb(21, 128, 61) | rgb(234, 251, 240) | 99px |
| sv-band sv-wk | 317 | 458 | 43 | 17 | 9.5px 700 | rgb(229, 72, 77) | color(srgb 0.985726 0.899529 0.902274) | 99px |

### SV4 state 2: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 375 | 560 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app | 16 | 42 | 375 | 560 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 31 | 82 | 345 | 161 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 47 | 96 | 313 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |

## 9. Accessibility and keyboard

Semantic list; the fund name is a real button with the `--ui-focus` ring; band is a word beside the chip; reduced motion removes transitions; the section has an accessible name from its heading; truncated names keep the full text in `title`.

## 10. Red tests and fixtures

Red tests (Codex-9, merged): `frontend/src/mobile/features/analytics/MobileFundScores.test.tsx` (count line, order, not-scored row, tap target, unavailable renders nothing, and the shared-logic cases). Contract: `MobileFundScores.props.ts`.

Shared tests that are already green and must stay green: `frontend/src/features/fund-scores/fundScoresLogic.test.ts`, `fundScoresCopy.test.ts`, `api.test.ts`. Fixtures (byte copies of the backend goldens; never edit): `features/fund-scores/fixtures/fund_scores.json` (7 of 9 scored), `fund_scores_hidden.json`, and the hand-built `fund_scores_long_names.json`. Types: `features/fund-scores/types.ts` (read-only).

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/mobile/features/analytics/MobileFundScores.tsx`. Allowed to edit: `frontend/src/mobile/features/analytics/MobileAnalyticsView.tsx` (the scorer block and the scorer-only state it needs). Nothing else.

Forbidden: every test file (`*.test.*`), every `*.props.ts`, every fixture, `features/fund-scores/**`, `features/explore/**` (import from it, never edit it: especially `exploreCopy.ts`, `ScoreChip.tsx`), the V1 score files (`ScorerGroup.tsx`, `ScorerSection.tsx`, `FundScoreCard.tsx`, `SHOW_FUND_QUALITY_SCORES` stays declared; they are removed in a later task), `frontend/src/components/**`, `frontend/src/shell/**`, `frontend/src/lib/**`, `frontend/src/styles/**`, `frontend/package.json`, `backend/**`. A file you need outside the list is reported, not edited. **One exception to the test rule:** an EXISTING test that asserts the old V1 scorer section you replace (for example the line in `MobileAnalyticsView.test.tsx` that expects `Fund Quality Scorer & Composite Ratings`, or an `OtherAnalyticsPage` test that counts the hidden scorer group) may be edited ONLY to remove or redirect that one assertion; list each in your report. New red tests and contracts stay untouchable. **If `wsl.exe` cannot run from your sandbox, do not stop:** finish the build, state `tests: not run (WSL unavailable)` in the report and Claude runs them against your folder. Also forbidden: `FundScoresGroup.tsx` and `OtherAnalyticsPage.tsx` (SF-3's files).

## 12. Commands

Only these (Ubuntu shell):
- `wsl.exe -d Ubuntu -- env UNIFOLIO_AG_ROOT=/mnt/c/Users/Dell bash "/mnt/c/Users/Dell/ag-sv2-fs-mobile/Docs/orchestration/wave-fe-check.sh" ag-sv2-fs-mobile test src/mobile/features/analytics/MobileFundScores.test.tsx` (first red, then green);
- the same with `test src/mobile/features/analytics src/features/fund-scores` (existing mobile analytics tests stay green);
- the same with `types`, `lint src/mobile/features/analytics`, and `build` at the end.
No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: SV2-SF-4
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio (Antigravity). Open the folder C:\Users\Dell\ag-sv2-fs-mobile (branch ag/sv2-fs-mobile, cloned from batch/sv2). Read this packet top to bottom (Docs/orchestration/2026-12-09-sv2-sf4-mobile-fund-scores-packet.md), then frontend/src/mobile/features/analytics/MobileFundScores.props.ts and MobileFundScores.test.tsx and the shared module frontend/src/features/fund-scores (on your branch; never edit tests, *.props.ts, fixtures, the fund-scores folder or exploreCopy.ts). Show the tests failing, then create MobileFundScores.tsx and mount it in MobileAnalyticsView.tsx as section 5 says, until they pass. The mockup (SV4 states 1 and 2) wins over every sentence here; if it and a decision disagree or a string is missing, stop and report. Tokens only; no new copy; no horizontal scroll at 375 px. Run only the commands in section 12 and end with the ANTIGRAVITY REPORT block from section 13 with status "done".
```

## Appendix A. Reference markup (verbatim, light)

### SV4 state 1

```html
<div class="m-wrap" style="max-width:375px"><div class="m-app" style="padding:14px;min-height:560px"><h1 style="font-size:15px;margin-bottom:8px">Analytics</h1><div class="m-card"><div class="m-ch"><h3>Your funds&rsquo; scores</h3></div><p class="m-note">7 of 9 funds scored; 2 not scored yet</p><div style="display:flex;justify-content:space-between;align-items:center;padding:9px 0;border-bottom:1px solid var(--a-div)"><div><b style="font-size:11px">Meridian Flexi Cap Fund</b><div class="m-note">Rank 1 of 23</div></div><div style="text-align:right"><span class="sv-band sv-ex">Excellent</span><div><b>84.2</b></div></div></div><div style="display:flex;justify-content:space-between;align-items:center;padding:9px 0;border-bottom:1px solid var(--a-div)"><div><b style="font-size:11px">Harbor Large Cap Fund</b><div class="m-note">Rank 2 of 25</div></div><div style="text-align:right"><span class="sv-band sv-gd">Good</span><div><b>77.7</b></div></div></div><div style="display:flex;justify-content:space-between;align-items:center;padding:9px 0;border-bottom:1px solid var(--a-div)"><div><b style="font-size:11px">Orbit ELSS Tax Saver</b><div class="m-note">Rank 9 of 30</div></div><div style="text-align:right"><span class="sv-band sv-gd">Good</span><div><b>69.0</b></div></div></div><div style="display:flex;justify-content:space-between;align-items:center;padding:9px 0;border-bottom:1px solid var(--a-div)"><div><b style="font-size:11px">Summit Mid Cap Fund</b><div class="m-note">Rank 11 of 19</div></div><div style="text-align:right"><span class="sv-band sv-av">Average</span><div><b>58.3</b></div></div></div><div style="display:flex;justify-content:space-between;align-items:center;padding:9px 0;border-bottom:1px solid var(--a-div)"><div><b style="font-size:11px">Pinnacle Multi Cap Fund</b><div class="m-note">Rank 4 of 8</div></div><div style="text-align:right"><span class="sv-band sv-av">Average</span><div><b>55.4</b></div></div></div><div style="display:flex;justify-content:space-between;align-items:center;padding:9px 0;border-bottom:1px solid var(--a-div)"><div><b style="font-size:11px">Crest Small Cap Fund</b><div class="m-note">Rank 14 of 18</div></div><div style="text-align:right"><span class="sv-band sv-bl">Below Average</span><div><b>41.9</b></div></div></div><div style="display:flex;justify-content:space-between;align-items:center;padding:9px 0;border-bottom:1px solid var(--a-div)"><div><b style="font-size:11px">Zenith Value Fund</b><div class="m-note">Rank 12 of 12</div></div><div style="text-align:right"><span class="sv-band sv-wk">Weak</span><div><b>22.6</b></div></div></div><div style="padding:9px 0;border-bottom:1px solid var(--a-div)"><b style="font-size:11px">Lotus Balanced Advantage Fund</b><div class="m-note">Not scored yet: our score covers diversified equity funds for now</div></div><div style="padding:9px 0;border-bottom:1px solid var(--a-div)"><b style="font-size:11px">Nimbus Corporate Bond Fund</b><div class="m-note">Not scored yet: our score covers diversified equity funds for now</div></div></div></div></div>
```

### SV4 state 2

```html
<div class="m-wrap" style="max-width:375px"><div class="m-app" style="padding:14px;min-height:560px"><h1 style="font-size:15px;margin-bottom:8px">Analytics</h1><div class="m-card"><div class="m-ch"><h3>Your funds&rsquo; scores</h3></div><p class="m-note">0 of 2 funds scored; 2 not scored yet</p><div style="padding:9px 0;border-bottom:1px solid var(--a-div)"><b style="font-size:11px">Lotus Balanced Advantage Fund</b><div class="m-note">Not scored yet: our score covers diversified equity funds for now</div></div><div style="padding:9px 0;border-bottom:1px solid var(--a-div)"><b style="font-size:11px">Nimbus Corporate Bond Fund</b><div class="m-note">Not scored yet: our score covers diversified equity funds for now</div></div></div></div></div>
```
