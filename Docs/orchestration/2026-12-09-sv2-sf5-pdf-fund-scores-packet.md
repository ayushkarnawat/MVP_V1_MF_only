# Antigravity packet SV2-SF-5: PDF "Fund scores" section

**DRAFT** (9 Dec 2026). READY once Claude has cloned `batch/sv2` and copied the SV5 picture in. Red tests, contract (`FundScoresPage.props.ts`), the shared module and the optional `fund_scores` field on the export payload type are on the branch. **The backend part that fills `fund_scores` in the export payload is a later task (SB-13): until then the payload field is absent, so this section is omitted from every PDF; that is correct.**

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-sv2-fs-print`. Branch: `ag/sv2-fs-print`. New folder and project (cloned by Claude from the lane, then the mockup picture copied in). Cut from `batch/sv2 (merge 50a604f6 or later: the route, goldens, the 3 Dec card wording and the red tests are all there)`.

## 1. Status and parent
Plan card SF-5 (`Docs/superpowers/plans/2026-12-09-scorer-v2-frontend-packets-plan.md`). The M4 PDF export renderer lives in `frontend/src/print/`. **This card builds one new component, `print/FundScoresPage.tsx`, registers it as the LAST section in `Contents.tsx` and mounts it in `PrintReport.tsx`. Existing pages must stay identical** (the existing print image-comparison tests are the proof; run them and report them unchanged).

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| SV5 | 1 | `Docs/orchestration/explore-mockups/SV5/01-pdf-page.html` | `Docs/orchestration/explore-mockups/SV5/01-pdf-page.png` | `Docs/orchestration/explore-mockups/SV5/01-pdf-page.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: no route: the last section of the print route's report (A4 portrait, 794 px page width in the drawing; page 12 in the drawing is only an example number). Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY the section body: the heading `Fund scores`, the count line and the table. The running header (`Portfolio report`, `Page 12`) is the existing one (`RunningHeader.tsx`) and is not rebuilt.

| Part | Taken from | Rule |
|---|---|---|
| Heading | `fundScoresCopy.groupTitle` | use the existing `SectionHeading`/`TabHeading` pattern the other sections use, with its marker (`[[sec:fund-scores]]`, same convention as `[[sec:notes]]`) |
| Count line | `countLine(data.counts)` | muted |
| Table | the same seven columns and rules as SF-3 (`fundScoresColumns`, payload order, helpers) | print styling: flat colours from the print palette, no animation, no buttons (the fund name is plain text), `thead` repeats on every page, `tr` never splits across pages |
| Band | the same flat band **pill** (`data-testid="score-band-pill"`) in the print palette | a not-scored row shows the reason, no pill |
| Flags | `flagChips(row)` | flat chips |

No total, no portfolio number.

### SV5 state 1

```text
Strings:
Portfolio report
Page 12
Fund scores
7 of 9 funds scored; 2 not scored yet
Fund
Member
Band
Score
Rank
Change
Flags
Meridian Flexi Cap Fund
Asha
Excellent
84.2
1 of 23
+0.4
Harbor Large Cap Fund
Asha
Good
77.7
2 of 25
+1.2
Orbit ELSS Tax Saver
Asha
Good
69.0
9 of 30
+2.3
Summit Mid Cap Fund
Vikram
Average
58.3
11 of 19
−0.8
Pinnacle Multi Cap Fund
Vikram
Average
55.4
4 of 8
—
SMALL PEER GROUP
Crest Small Cap Fund
Vikram
Below Average
41.9
14 of 18
−6.1
DATA INCOMPLETE: IR
Zenith Value Fund
Asha
Weak
22.6
12 of 12
−4.4
Lotus Balanced Advantage Fund
Asha
Not scored yet: our score covers diversified equity funds for now
—
—
Nimbus Corporate Bond Fund
Vikram
Not scored yet: our score covers diversified equity funds for now
—
—

Elements:
div.m-wrap | max-width:794px
div.m-app | background:#fff; color:#111; padding:36px; min-height:900px; --a-page:#fff; --a-card:#f5f5f5; --a-elev:#fff
div | display:flex; justify-content:space-between; font-size:9px; color:#717171; margin-bottom:14px
span |
span |
div.m-card |
div.m-ch |
h3 |
p.m-note | margin-bottom:6px
table.sv-tbl |
tr |
th |
th |
th |
th |
th |
th |
th |
tr |
td |
b |
td |
td |
span.sv-band.sv-ex |
td |
td |
td |
tr |
td |
b |
td |
td |
span.sv-band.sv-gd |
td |
td |
td |
tr |
td |
b |
td |
td |
span.sv-band.sv-gd |
td |
td |
td |
tr |
td |
b |
td |
td |
span.sv-band.sv-av |
td |
td |
td |
tr |
td |
b |
td |
td |
span.sv-band.sv-av |
td |
td |
td |
td |
span.sv-chip |
tr |
td |
b |
td |
td |
span.sv-band.sv-bl |
td |
td |
td |
td |
span.sv-chip |
tr |
td |
b |
td |
td |
span.sv-band.sv-wk |
td |
td |
td |
tr |
td |
b |
td |
td.m-note |
td |
td |
tr |
td |
b |
td |
td.m-note |
td |
td |

Notes:
```

## 4. Every string, verbatim

**Every visible string** comes from one of three places, never typed in a component: (1) `fundScoresCopy` and `fundScoresColumns` in `frontend/src/features/fund-scores/fundScoresLogic.ts` (group title, mobile heading, the seven column labels); (2) the helpers in the same file (`countLine`, `rankText`, `mobileRankText`, `changeText`, `notScoredLine`, `flagChips`); (3) the payload itself (fund names, member names, band words, scores) and `exploreScoreCardCopy` from `features/explore/exploreCopy.ts` for the not-scored reasons and the line `Scored on the Growth plan of this fund`. The approved 3 Dec wording is already there. **If the mockup shows a sentence that none of these produces, stop and report; never type it.** Money and ratios are decimal strings from the payload; do not `Number()` them (the only allowed `Number()` is none: this card draws no chart).

New sentences in this card: **none**.

## 5. DOM, test ids, buttons, roles

Files: new `frontend/src/print/FundScoresPage.tsx` exporting `FundScoresPage({ data })` as `FundScoresPage.props.ts` says (it lists every `data-testid`): `print-fund-scores`, `print-fund-scores-count`, `print-fund-scores-table`, per row `print-fund-scores-{row,name,member,band,score,rank,change,flags,growth}-<scheme_id>`. `data` of `null`, `undefined` or a non-ready payload renders nothing and no marker. A semantic table with `th scope="col"`.

**Contents** (`Contents.tsx`): add the optional `fund_scores` prop and one **final** entry titled `Fund scores` (after Notes) only when the payload is ready; null, omitted or hidden leaves the entries exactly as today (the new test `fund_scores_entry_is_last_and_conditional` pins this; read how the other entries are registered first and copy the pattern). **Mount** (`PrintReport.tsx`): after the Notes block, render `<FundScoresPage data={payload.fund_scores} />` when `payload.fund_scores` is ready, wrapped in the same `data-print-*` wrapper and `[[sec:...]]` marker convention the Notes block uses, and pass `fund_scores` to the Contents call. **Print palette:** reuse the `--print-*` tokens listed in the contract; add the section's few styles to `print.css`-equivalent file the other pages use (find it; new rules only, never edit existing ones).

## 6. States table

| State | Trigger | What shows | Reference |
|---|---|---|---|
| ready | `fund_scores.json` as `data` | heading, count line, the nine-row table | SV5 state 1 |
| omitted | `null`, `undefined` or the hidden payload | nothing, and no Contents entry | none |
| long table | more rows than one page | rows never split; the header row repeats on the next page | print rule |

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured from SV5 state 1 (page width 794 px, 36 px page padding): the table spans the content width; same column order as the desktop table; numbers right-aligned; font sizes from the print type scale used by `NotesPage.tsx` and the other print tables (copy their table CSS, do not invent). The drawing is light only: print has no dark mode.

### SV5 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 794 | 900 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app | 16 | 42 | 794 | 900 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 22px |
| m-card | 53 | 106 | 720 | 444 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| sv-tbl | 69 | 162 | 700 | 374 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-note | 289 | 451 | 240 | 44 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 69 | 120 | 688 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-note | 289 | 495 | 240 | 41 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| sv-chip | 646 | 371 | 111 | 26 | 8.5px 700 | rgb(75, 75, 75) | rgb(245, 245, 245) | 6px |
| sv-chip | 646 | 337 | 108 | 16 | 8.5px 700 | rgb(75, 75, 75) | rgb(245, 245, 245) | 6px |
| sv-band sv-bl | 297 | 376 | 85 | 17 | 9.5px 700 | rgb(217, 119, 6) | color(srgb 0.973176 0.904 0.824235) | 99px |
| sv-band sv-av | 297 | 296 | 57 | 19 | 9.5px 700 | rgb(75, 75, 75) | rgb(245, 245, 245) | 99px |
| sv-band sv-av | 297 | 335 | 57 | 19 | 9.5px 700 | rgb(75, 75, 75) | rgb(245, 245, 245) | 99px |
| sv-band sv-ex | 297 | 195 | 60 | 17 | 9.5px 700 | rgb(255, 255, 255) | rgb(34, 197, 94) | 99px |
| sv-band sv-gd | 297 | 227 | 43 | 17 | 9.5px 700 | rgb(21, 128, 61) | rgb(234, 251, 240) | 99px |
| sv-band sv-gd | 297 | 259 | 43 | 17 | 9.5px 700 | rgb(21, 128, 61) | rgb(234, 251, 240) | 99px |
| sv-band sv-wk | 297 | 420 | 43 | 17 | 9.5px 700 | rgb(229, 72, 77) | color(srgb 0.985726 0.899529 0.902274) | 99px |

## 9. Accessibility and keyboard

Semantic table with column headers (the PDF is tagged by the renderer); no interactive controls; band is a word beside the flat chip; colour is never the only carrier (signed change, words).

## 10. Red tests and fixtures

Red tests (Codex-9, merged): `frontend/src/print/FundScoresPage.test.tsx` (table rows and count line; omitted when null) and `frontend/src/print/Contents.test.tsx` (`fund_scores_entry_is_last_and_conditional`). Existing print tests that must stay green and **unchanged**: every other `print/*.test.tsx`, including the image-comparison (assembly) tests; report their result. Contract: `FundScoresPage.props.ts`.

Shared tests that are already green and must stay green: `frontend/src/features/fund-scores/fundScoresLogic.test.ts`, `fundScoresCopy.test.ts`, `api.test.ts`. Fixtures (byte copies of the backend goldens; never edit): `features/fund-scores/fixtures/fund_scores.json` (7 of 9 scored), `fund_scores_hidden.json`, and the hand-built `fund_scores_long_names.json`. Types: `features/fund-scores/types.ts` (read-only).

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/print/FundScoresPage.tsx` (and one new CSS file or new rules in the print stylesheet the other pages use). Allowed to edit: `frontend/src/print/Contents.tsx` (the optional prop and the last entry), `frontend/src/print/PrintReport.tsx` (the one mount after Notes and passing the prop). Nothing else.

Forbidden: every test file (`*.test.*`), every `*.props.ts`, every fixture, `features/fund-scores/**`, `features/explore/**` (import from it, never edit it: especially `exploreCopy.ts`, `ScoreChip.tsx`), the V1 score files (`ScorerGroup.tsx`, `ScorerSection.tsx`, `FundScoreCard.tsx`, `SHOW_FUND_QUALITY_SCORES` stays declared; they are removed in a later task), `frontend/src/components/**`, `frontend/src/shell/**`, `frontend/src/lib/**`, `frontend/src/styles/**`, `frontend/package.json`, `backend/**`. A file you need outside the list is reported, not edited. **One exception to the test rule:** an EXISTING test that asserts the old V1 scorer section you replace (for example the line in `MobileAnalyticsView.test.tsx` that expects `Fund Quality Scorer & Composite Ratings`, or an `OtherAnalyticsPage` test that counts the hidden scorer group) may be edited ONLY to remove or redirect that one assertion; list each in your report. New red tests and contracts stay untouchable. **If `wsl.exe` cannot run from your sandbox, do not stop:** finish the build, state `tests: not run (WSL unavailable)` in the report and Claude runs them against your folder. Also forbidden: every other `print/*` component and stylesheet rule that exists today.

## 12. Commands

Only these (Ubuntu shell):
- `wsl.exe -d Ubuntu -- env UNIFOLIO_AG_ROOT=/mnt/c/Users/Dell bash "/mnt/c/Users/Dell/ag-sv2-fs-print/Docs/orchestration/wave-fe-check.sh" ag-sv2-fs-print test src/print/FundScoresPage.test.tsx src/print/Contents.test.tsx` (first red, then green);
- the same with `test src/print src/features/fund-scores` (all existing print tests stay green and unchanged);
- the same with `types`, `lint src/print`, and `build` at the end.
No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: SV2-SF-5
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio (Antigravity). Open the folder C:\Users\Dell\ag-sv2-fs-print (branch ag/sv2-fs-print, cloned from batch/sv2). Read this packet top to bottom (Docs/orchestration/2026-12-09-sv2-sf5-pdf-fund-scores-packet.md), then frontend/src/print/FundScoresPage.props.ts, FundScoresPage.test.tsx, the new case in Contents.test.tsx and the shared module frontend/src/features/fund-scores (on your branch; never edit tests, *.props.ts, fixtures, the fund-scores folder or exploreCopy.ts). Show the tests failing, then create FundScoresPage.tsx, register it last in Contents.tsx and mount it in PrintReport.tsx as section 5 says, until they pass, with every existing print test still green and unchanged. The mockup (SV5 state 1) wins over every sentence here; if it and a decision disagree or a string is missing, stop and report. Print tokens only; no new copy. Run only the commands in section 12 and end with the ANTIGRAVITY REPORT block from section 13 with status "done".
```

## Appendix A. Reference markup (verbatim, light)

### SV5 state 1

```html
<div class="m-wrap" style="max-width:794px"><div class="m-app" style="background:#fff;color:#111;padding:36px;min-height:900px;--a-page:#fff;--a-card:#f5f5f5;--a-elev:#fff"><div style="display:flex;justify-content:space-between;font-size:9px;color:#717171;margin-bottom:14px"><span>Portfolio report</span><span>Page 12</span></div><div class="m-card"><div class="m-ch"><h3>Fund scores</h3></div><p class="m-note" style="margin-bottom:6px">7 of 9 funds scored; 2 not scored yet</p><table class="sv-tbl"><tr><th>Fund</th><th>Member</th><th>Band</th><th>Score</th><th>Rank</th><th>Change</th><th>Flags</th></tr><tr><td><b>Meridian Flexi Cap Fund</b></td><td>Asha</td><td><span class="sv-band sv-ex">Excellent</span></td><td>84.2</td><td>1 of 23</td><td>+0.4</td><td></td></tr><tr><td><b>Harbor Large Cap Fund</b></td><td>Asha</td><td><span class="sv-band sv-gd">Good</span></td><td>77.7</td><td>2 of 25</td><td>+1.2</td><td></td></tr><tr><td><b>Orbit ELSS Tax Saver</b></td><td>Asha</td><td><span class="sv-band sv-gd">Good</span></td><td>69.0</td><td>9 of 30</td><td>+2.3</td><td></td></tr><tr><td><b>Summit Mid Cap Fund</b></td><td>Vikram</td><td><span class="sv-band sv-av">Average</span></td><td>58.3</td><td>11 of 19</td><td>&minus;0.8</td><td></td></tr><tr><td><b>Pinnacle Multi Cap Fund</b></td><td>Vikram</td><td><span class="sv-band sv-av">Average</span></td><td>55.4</td><td>4 of 8</td><td>&mdash;</td><td><span class=sv-chip>SMALL PEER GROUP</span></td></tr><tr><td><b>Crest Small Cap Fund</b></td><td>Vikram</td><td><span class="sv-band sv-bl">Below Average</span></td><td>41.9</td><td>14 of 18</td><td>&minus;6.1</td><td><span class=sv-chip>DATA INCOMPLETE: IR</span></td></tr><tr><td><b>Zenith Value Fund</b></td><td>Asha</td><td><span class="sv-band sv-wk">Weak</span></td><td>22.6</td><td>12 of 12</td><td>&minus;4.4</td><td></td></tr><tr><td><b>Lotus Balanced Advantage Fund</b></td><td>Asha</td><td colspan="2" class="m-note">Not scored yet: our score covers diversified equity funds for now</td><td>&mdash;</td><td>&mdash;</td><td></td></tr><tr><td><b>Nimbus Corporate Bond Fund</b></td><td>Vikram</td><td colspan="2" class="m-note">Not scored yet: our score covers diversified equity funds for now</td><td>&mdash;</td><td>&mdash;</td><td></td></tr></table></div></div></div>
```
