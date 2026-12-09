# Antigravity packet SV2-SF-1: Fund page score card: mount Explore's card and add Risk diagnostics

**DRAFT** (9 Dec 2026). **DRAFT until the red tests of lane `batch/sv2-rt-sf12` (Codex-10) are merged into `batch/sv2`; Claude then cuts the folder and says READY.** The card itself already exists and is tested: Explore's `components/ScoreCard.tsx` (rings, peer strip, seven bars, weights line, chips, every state, the 3 Dec wording). **Your job is small: mount it on the portfolio fund page in place of the V1 card, and build the one new piece, the closed `Risk diagnostics` block under it.** You do not redraw the card.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-sv2-fs-card`. Branch: `ag/sv2-fs-card`. New folder and project (cloned by Claude from the lane, then the mockup pictures copied in). Cut from `batch/sv2 (merge 50a604f6 or later: the route, goldens, the 3 Dec card wording and the red tests are all there); also needs the red-test lane `batch/sv2-rt-sf12` merged (Claude does this before cloning)`.

## 1. Status and parent
Plan card SF-1 (`Docs/superpowers/plans/2026-12-09-scorer-v2-frontend-packets-plan.md`). Backend: the existing Explore score route `GET /explore/funds/{id}/score` (`display_only` holds the eight diagnostics). Red tests and contracts: SB-17 for SF-1, Codex-10 (handoff `Docs/orchestration/2026-12-09-sv2-codex10-rt-sf1-sf2-handoff.md`). **This card creates `individual-fund/overview/FundScoreSection.tsx` and `RiskDiagnostics.tsx`, and changes one mount line in `StatBand.tsx`. Nothing else.**

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| SV1 | 1 | `Docs/orchestration/explore-mockups/SV1/01-ready.html` | `Docs/orchestration/explore-mockups/SV1/01-ready.png` | `Docs/orchestration/explore-mockups/SV1/01-ready.tree.json` |
| SV1 | 9 | `Docs/orchestration/explore-mockups/SV1/09-risk-diagnostics-open.html` | `Docs/orchestration/explore-mockups/SV1/09-risk-diagnostics-open.png` | `Docs/orchestration/explore-mockups/SV1/09-risk-diagnostics-open.tree.json` |
| SV1 | 2 | `Docs/orchestration/explore-mockups/SV1/02-provisional.html` | `Docs/orchestration/explore-mockups/SV1/02-provisional.png` | `Docs/orchestration/explore-mockups/SV1/02-provisional.tree.json` |
| SV1 | 5 | `Docs/orchestration/explore-mockups/SV1/05-held.html` | `Docs/orchestration/explore-mockups/SV1/05-held.png` | `Docs/orchestration/explore-mockups/SV1/05-held.tree.json` |
| SV1 | 8 | `Docs/orchestration/explore-mockups/SV1/08-idcw-growth-twin.html` | `Docs/orchestration/explore-mockups/SV1/08-idcw-growth-twin.png` | `Docs/orchestration/explore-mockups/SV1/08-idcw-growth-twin.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: `/portfolio/mutual-funds/:schemeId` (the portfolio fund page, Overview tab). Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

In every SV1 drawing the page frame (breadcrumb, fund header, tabs Overview / Performance / Risk, the `Existing Overview content (unchanged)` strip) is the existing page and is **not rebuilt**. Build ONLY what sits under that strip:

| Part | Taken from | Rule |
|---|---|---|
| The score card (ring, title, rank line, change line, peer strip, seven bars, weights line, `How is this calculated`, chips, state lines) | Explore's `ScoreCard` | **not drawn by you**: render `<ScoreCard schemeId={schemeId} />` unchanged; compare your running page with SV1 states 1, 2, 5 and 8 and report any difference you cannot remove (do NOT edit the card) |
| `Risk diagnostics` block | `riskDiagnosticsCopy.title`, `RiskDiagnostics` | a closed disclosure directly under the card; opened it lists eight rows (SV1 state 9) |
| Rows | `riskDiagnosticsCopy.labels` and `formatDiagnostic(key, value)` | label left, value right; `—` for null |

Which states you must see on the page: ready (state 1), provisional (2), held / `Being reviewed` (5), IDCW Growth twin (8), diagnostics open (9). The not-scored lines and the other states are the card's own and already tested.

### SV1 state 1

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
Portfolio › Mutual Funds ›
Harbor Large Cap Fund
HA
Harbor Large Cap Fund
Regular
Growth
Large Cap
Overview
Performance
Risk
Existing Overview content (unchanged)
Unifolio Fund Score
vs similar Large Cap funds
77.7
Good
Rank 2 of 25 · Large Cap, Regular plans · as of 30 Nov 2026
▲ 1.2 since 31 Oct 2026
Each mark is one fund in the same category and plan. The highlighted mark is this fund.
Rolling returns
91.7
Beats benchmark
95.8
Market capture
73.9
Captured 85% of the benchmark’s up months and 87% of its down months.
TODO(copy)
Information ratio
65.2
Sortino
37.5
Valuation
100
Cost
87.5
Weights 20 · 15 · 25 · 10 · 15 · 10 · 5
How is this calculated
▸
Risk diagnostics
(closed)

Elements:
div.m-wrap |
div.m-app.h780 |
div | display:flex; gap:10px; min-width:0
div.m-side |
span |
span.on.nw |
span |
span |
span |
span.off |
span.off |
div | flex:1; min-width:0
div.m-topbar |
span.m-in.sp | flex:1; max-width:240px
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
div.m-tabs |
div.m-tl |
span.m-tp.on |
span.m-tp |
span.m-tp |
div.m-two | grid-template-columns:minmax(0,1.5fr) minmax(0,1fr)
div |
div.m-note |
div |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div | display:flex; gap:12px; align-items:center
span.m-ring.lgr | --p:77.7
span |
div |
span.sv-band.sv-gd |
div | font-size:11px; margin-top:4px
b |
div.m-note |
div.m-note |
div | margin-top:8px
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.m-note.nw | margin:-2px 0 4px 126px
span.sv-todo |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.m-note | margin-top:4px
div | margin-top:6px
a.m-note | color:var(--a-postext); font-weight:700
div.m-note | margin-top:8px; border-top:1px solid var(--a-div); padding-top:6px
span.sv-todo |

Notes:
```

### SV1 state 9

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
Portfolio › Mutual Funds ›
Harbor Large Cap Fund
HA
Harbor Large Cap Fund
Regular
Growth
Large Cap
Overview
Performance
Risk
Existing Overview content (unchanged)
Unifolio Fund Score
vs similar Large Cap funds
77.7
Good
Rank 2 of 25 · Large Cap, Regular plans · as of 30 Nov 2026
▲ 1.2 since 31 Oct 2026
Each mark is one fund in the same category and plan. The highlighted mark is this fund.
Rolling returns
91.7
Beats benchmark
95.8
Market capture
73.9
Information ratio
65.2
Sortino
37.5
Valuation
100
Cost
87.5
Weights 20 · 15 · 25 · 10 · 15 · 10 · 5
How is this calculated
Risk diagnostics (TODO(copy))
Max drawdown
-14.2%
Upside capture
96.8
Downside capture
89.4
Alpha
2.1%
Beta
0.94
R-squared
0.97
Tracking error
3.4%
Expense ratio vs same-plan median
-18 bps

Elements:
div.m-wrap |
div.m-app.h780 |
div | display:flex; gap:10px; min-width:0
div.m-side |
span |
span.on.nw |
span |
span |
span |
span.off |
span.off |
div | flex:1; min-width:0
div.m-topbar |
span.m-in.sp | flex:1; max-width:240px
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
div.m-tabs |
div.m-tl |
span.m-tp.on |
span.m-tp |
span.m-tp |
div.m-two | grid-template-columns:minmax(0,1.5fr) minmax(0,1fr)
div |
div.m-note |
div |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div | display:flex; gap:12px; align-items:center
span.m-ring.lgr | --p:77.7
span |
div |
span.sv-band.sv-gd |
div | font-size:11px; margin-top:4px
b |
div.m-note |
div.m-note |
div | margin-top:8px
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.m-note | margin-top:4px
div | margin-top:6px
a.m-note | color:var(--a-postext); font-weight:700
div | border-top:1px solid var(--a-div); margin-top:10px; padding-top:8px
b.sv-todo | font-size:11px
div.m-tiles4 | margin-top:6px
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

Notes:
```

### SV1 state 2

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
Portfolio › Mutual Funds ›
Harbor Large Cap Fund
HA
Harbor Large Cap Fund
Regular
Growth
Large Cap
Overview
Performance
Risk
Existing Overview content (unchanged)
Unifolio Fund Score
vs similar Large Cap funds
64.1
Good
Provisional: under 7 years of history, scored on 3 years
PROVISIONAL
Each mark is one fund in the same category and plan. The highlighted mark is this fund.
Rolling returns
91.7
Beats benchmark
95.8
Market capture
73.9
Information ratio
65.2
Sortino
37.5
Valuation
100
Cost
87.5
Weights 20 · 15 · 25 · 10 · 15 · 10 · 5
How is this calculated
▸
Risk diagnostics
(closed)

Elements:
div.m-wrap |
div.m-app.h780 |
div | display:flex; gap:10px; min-width:0
div.m-side |
span |
span.on.nw |
span |
span |
span |
span.off |
span.off |
div | flex:1; min-width:0
div.m-topbar |
span.m-in.sp | flex:1; max-width:240px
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
div.m-tabs |
div.m-tl |
span.m-tp.on |
span.m-tp |
span.m-tp |
div.m-two | grid-template-columns:minmax(0,1.5fr) minmax(0,1fr)
div |
div.m-note |
div |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div | display:flex; gap:12px; align-items:center
span.m-ring.lgr | --p:64.1
span |
div |
span.sv-band.sv-gd |
p.m-note.nw | background:var(--a-card); padding:6px 8px; border-radius:8px; margin:8px 0 0
div | margin-top:8px
span.sv-chip |
div.m-note |
div | margin-top:8px
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.m-note | margin-top:4px
div | margin-top:6px
a.m-note | color:var(--a-postext); font-weight:700
div.m-note | margin-top:8px; border-top:1px solid var(--a-div); padding-top:6px
span.sv-todo |

Notes:
```

### SV1 state 5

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
Portfolio › Mutual Funds ›
Harbor Large Cap Fund
HA
Harbor Large Cap Fund
Regular
Growth
Large Cap
Overview
Performance
Risk
Existing Overview content (unchanged)
Unifolio Fund Score
vs similar Large Cap funds
77.7
Good
Rank 2 of 25 · Large Cap, Regular plans · as of 30 Nov 2026
▲ 1.2 since 31 Oct 2026
Being reviewed
Each mark is one fund in the same category and plan. The highlighted mark is this fund.
Rolling returns
91.7
Beats benchmark
95.8
Market capture
73.9
Information ratio
65.2
Sortino
37.5
Valuation
100
Cost
87.5
Weights 20 · 15 · 25 · 10 · 15 · 10 · 5
How is this calculated
▸
Risk diagnostics
(closed)

Elements:
div.m-wrap |
div.m-app.h780 |
div | display:flex; gap:10px; min-width:0
div.m-side |
span |
span.on.nw |
span |
span |
span |
span.off |
span.off |
div | flex:1; min-width:0
div.m-topbar |
span.m-in.sp | flex:1; max-width:240px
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
div.m-tabs |
div.m-tl |
span.m-tp.on |
span.m-tp |
span.m-tp |
div.m-two | grid-template-columns:minmax(0,1.5fr) minmax(0,1fr)
div |
div.m-note |
div |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div | display:flex; gap:12px; align-items:center
span.m-ring.lgr | --p:77.7
span |
div |
span.sv-band.sv-gd |
div | font-size:11px; margin-top:4px
b |
div.m-note |
p.m-note.nw | background:var(--a-card); padding:6px 8px; border-radius:8px; margin:8px 0 0
div.m-note |
div | margin-top:8px
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.m-note | margin-top:4px
div | margin-top:6px
a.m-note | color:var(--a-postext); font-weight:700
div.m-note | margin-top:8px; border-top:1px solid var(--a-div); padding-top:6px
span.sv-todo |

Notes:
```

### SV1 state 8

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
Portfolio › Mutual Funds ›
Harbor Large Cap Fund
HA
Harbor Large Cap Fund
Regular
Growth
Large Cap
Overview
Performance
Risk
Existing Overview content (unchanged)
Unifolio Fund Score
vs similar Large Cap funds
77.7
Good
Rank 2 of 25 · Large Cap, Regular plans · as of 30 Nov 2026
▲ 1.2 since 31 Oct 2026
Scored on the Growth plan of this fund
Each mark is one fund in the same category and plan. The highlighted mark is this fund.
Rolling returns
91.7
Beats benchmark
95.8
Market capture
73.9
Information ratio
65.2
Sortino
37.5
Valuation
100
Cost
87.5
Weights 20 · 15 · 25 · 10 · 15 · 10 · 5
How is this calculated
▸
Risk diagnostics
(closed)

Elements:
div.m-wrap |
div.m-app.h780 |
div | display:flex; gap:10px; min-width:0
div.m-side |
span |
span.on.nw |
span |
span |
span |
span.off |
span.off |
div | flex:1; min-width:0
div.m-topbar |
span.m-in.sp | flex:1; max-width:240px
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
div.m-tabs |
div.m-tl |
span.m-tp.on |
span.m-tp |
span.m-tp |
div.m-two | grid-template-columns:minmax(0,1.5fr) minmax(0,1fr)
div |
div.m-note |
div |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div | display:flex; gap:12px; align-items:center
span.m-ring.lgr | --p:77.7
span |
div |
span.sv-band.sv-gd |
div | font-size:11px; margin-top:4px
b |
div.m-note |
p.m-note.nw | background:var(--a-card); padding:6px 8px; border-radius:8px; margin:8px 0 0
div.m-note |
div | margin-top:8px
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.sv-row |
span |
div.m-bar |
b |
div.m-note | margin-top:4px
div | margin-top:6px
a.m-note | color:var(--a-postext); font-weight:700
div.m-note | margin-top:8px; border-top:1px solid var(--a-div); padding-top:6px
span.sv-todo |

Notes:
```

## 4. Every string, verbatim

**Every visible string** is produced by existing code: the Explore card's own copy (`exploreScoreCardCopy`, 3 Dec wording, merged), the new `riskDiagnosticsCopy.ts` and the payload. **If the mockup shows a sentence that none of these produces, stop and report; never type it.** Strings marked `TODO(copy)` in the mockup or in a copy file are owner-approval items: build them exactly as the copy file holds them and list each under `strings flagged NEW`.

New sentences in this card: the title and eight labels in `riskDiagnosticsCopy.ts` (all `TODO(copy)`, owner approval pending).

## 5. DOM, test ids, buttons, roles

Files: new `frontend/src/features/individual-fund/overview/FundScoreSection.tsx` exporting `FundScoreSection({ schemeId })` as `FundScoreSection.props.ts` says (read it: it is the contract and lists the test ids `fund-score-section`, `risk-diagnostics`, `risk-diagnostics-toggle`, `risk-diagnostics-row-<key>`); new `RiskDiagnostics.tsx` exporting `RiskDiagnostics({ displayOnly })` as its props file says: a real `<button type="button" aria-expanded>` toggle labelled with the title, the panel closed by default, a definition-list or two-column table of the eight rows in key order. `displayOnly` empty or missing: render nothing. Unavailable payload: `FundScoreSection` renders nothing at all (not even the diagnostics).

**Mount** (`StatBand.tsx`, the only edit there): replace `{mode === "portfolio" && <ScoreCard score={score} />}` (line ~326) with `{mode === "portfolio" && <FundScoreSection schemeId={...} />}` using the scheme id StatBand already has access to (the props file says where it comes from). Do not remove the V1 `ScoreCard.tsx` file or its import elsewhere; just stop using it at this mount. Keep StatBand's geometry: the card sits where the V1 card sat.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| ready + diagnostics | `fixtures/score_ready_with_diagnostics.json` | the card, then `Risk diagnostics` closed | SV1 state 1 |
| diagnostics open | click the toggle | eight rows | SV1 state 9 |
| provisional, held, IDCW twin | the card's own states | as the card draws them | SV1 states 2, 5, 8 |
| a diagnostic is null | `display_only` value null | `—` in that row | none |
| unavailable | `fixtures/score_unavailable.json` | nothing | none |

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

The card's geometry is Explore's (do not touch). The diagnostics block: full card width, the same card background and radius tokens as the score card, a header row (title left, chevron right, `▸` closed / `▾` open drawn with the icon the other disclosures on the page use), rows with a hairline between them, value right-aligned with tabular figures. Measured proportions are in the boxes below (state 9).

### SV1 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-two | 175 | 244 | 1232 | 384 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 918 | 244 | 489 | 374 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-side | 33 | 59 | 132 | 568 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-tabs | 175 | 194 | 1232 | 38 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 16px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-note | 934 | 583 | 457 | 20 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-note nw | 1060 | 448 | 331 | 27 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| sv-peer | 934 | 351 | 457 | 16 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 934 | 258 | 457 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 391 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 410 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 430 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 479 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 499 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 519 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 538 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 68 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| m-tags | 221 | 160 | 186 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tl | 182 | 201 | 179 | 24 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ring lgr | 934 | 283 | 58 | 58 | 16px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 50% |
| on nw | 33 | 87 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 575 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 603 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |

### SV1 state 9: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-two | 175 | 244 | 1232 | 483 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 918 | 244 | 489 | 473 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-side | 33 | 59 | 132 | 668 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-tiles4 | 934 | 587 | 457 | 116 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tabs | 175 | 194 | 1232 | 38 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 16px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-peer | 934 | 351 | 457 | 16 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 934 | 258 | 457 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 391 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 410 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 430 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 450 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 469 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 489 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 509 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tile | 1050 | 642 | 108 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 1167 | 642 | 108 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 1283 | 642 | 108 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 934 | 642 | 108 | 60 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-in sp | 186 | 68 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| m-tile | 1050 | 587 | 108 | 48 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 1167 | 587 | 108 | 48 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 1283 | 587 | 108 | 48 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |

### SV1 state 2: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-two | 175 | 244 | 1232 | 408 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 918 | 244 | 489 | 398 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-side | 33 | 59 | 132 | 592 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-tabs | 175 | 194 | 1232 | 38 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 16px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-note nw | 934 | 346 | 410 | 25 | 9.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 8px |
| m-note | 934 | 607 | 457 | 20 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| sv-peer | 934 | 405 | 457 | 16 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 934 | 258 | 457 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 444 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 464 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 483 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 503 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 523 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 542 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 562 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 68 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| m-tags | 221 | 160 | 186 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tl | 182 | 201 | 179 | 24 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ring lgr | 934 | 280 | 58 | 58 | 16px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 50% |
| on nw | 33 | 87 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 599 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 627 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |

### SV1 state 5: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-two | 175 | 244 | 1232 | 388 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 918 | 244 | 489 | 378 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-side | 33 | 59 | 132 | 572 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-tabs | 175 | 194 | 1232 | 38 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 16px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-note nw | 934 | 351 | 410 | 25 | 9.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 8px |
| m-note | 934 | 587 | 457 | 20 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| sv-peer | 934 | 385 | 457 | 16 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 934 | 258 | 457 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 424 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 444 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 463 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 483 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 503 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 522 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 542 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 68 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| m-tags | 221 | 160 | 186 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tl | 182 | 201 | 179 | 24 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ring lgr | 934 | 283 | 58 | 58 | 16px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 50% |
| on nw | 33 | 87 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 579 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 607 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |

### SV1 state 8: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-two | 175 | 244 | 1232 | 388 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 918 | 244 | 489 | 378 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-side | 33 | 59 | 132 | 572 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-tabs | 175 | 194 | 1232 | 38 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 16px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-note nw | 934 | 351 | 410 | 25 | 9.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 8px |
| m-note | 934 | 587 | 457 | 20 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| sv-peer | 934 | 385 | 457 | 16 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 934 | 258 | 457 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 424 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 444 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 463 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 483 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 503 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 522 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| sv-row | 934 | 542 | 457 | 15 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 68 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| m-tags | 221 | 160 | 186 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tl | 182 | 201 | 179 | 24 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ring lgr | 934 | 283 | 58 | 58 | 16px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 50% |
| on nw | 33 | 87 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 579 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 607 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |

## 9. Accessibility and keyboard

The toggle is a real button with `aria-expanded` and `aria-controls`; the focus ring is `--ui-focus`; the closed panel is not in the tab order or accessibility tree; values are text; reduced motion removes the open/close transition.

## 10. Red tests and fixtures

Red tests (Codex-10, to be merged): `FundScoreSection.test.tsx`, `RiskDiagnostics.test.tsx`, `StatBand.scorev2.test.tsx`; green and unchanged: `riskDiagnosticsLogic.test.ts`, `riskDiagnosticsCopy.test.ts`, Explore's `components/ScoreCard.test.tsx`, `StatBand.test.tsx`, `StatBand.explore.test.tsx`, `StatBand.debt.test.tsx`. Fixtures are in `individual-fund/overview/fixtures/` (never edit).

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/individual-fund/overview/FundScoreSection.tsx`, `RiskDiagnostics.tsx`. Allowed to edit: `frontend/src/features/individual-fund/overview/StatBand.tsx` (the one mount line and its import). Nothing else.

Forbidden: every test file (`*.test.*`), every `*.props.ts`, every fixture, `features/fund-scores/**`, `features/explore/**` (import from it, never edit it: especially `ScoreCard.tsx`, `ScoreChip.tsx`, `exploreCopy.ts`), the V1 score files (`ScorerGroup.tsx`, `ScorerSection.tsx`, `FundScoreCard.tsx`, `SHOW_FUND_QUALITY_SCORES` stays declared; they are removed in a later task), `frontend/src/components/**`, `frontend/src/shell/**`, `frontend/src/lib/**`, `frontend/src/styles/**`, `frontend/package.json`, `backend/**`. A file you need outside the list is reported, not edited. **One exception to the test rule:** an EXISTING test that asserts the old V1 scorer section you replace (for example the line in `MobileAnalyticsView.test.tsx` that expects `Fund Quality Scorer & Composite Ratings`, or an `OtherAnalyticsPage` test that counts the hidden scorer group) may be edited ONLY to remove or redirect that one assertion; list each in your report. New red tests and contracts stay untouchable. **If `wsl.exe` cannot run from your sandbox, do not stop:** finish the build, state `tests: not run (WSL unavailable)` in the report and Claude runs them against your folder. Also forbidden: `riskDiagnosticsLogic.ts`, `riskDiagnosticsCopy.ts` (Codex wrote them; import them).

## 12. Commands

Only these (Ubuntu shell):
- `wsl.exe -d Ubuntu -- env UNIFOLIO_AG_ROOT=/mnt/c/Users/Dell bash "/mnt/c/Users/Dell/ag-sv2-fs-card/Docs/orchestration/wave-fe-check.sh" ag-sv2-fs-card test src/features/individual-fund/overview/FundScoreSection.test.tsx src/features/individual-fund/overview/RiskDiagnostics.test.tsx src/features/individual-fund/overview/StatBand.scorev2.test.tsx` (first red, then green);
- the same with `test src/features/individual-fund/overview src/features/explore/components/ScoreCard.test.tsx` (existing tests stay green);
- the same with `types`, `lint src/features/individual-fund/overview`, and `build` at the end.
No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: SV2-SF-1
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio (Antigravity). Open the folder C:\Users\Dell\ag-sv2-fs-card (branch ag/sv2-fs-card, cloned from batch/sv2). Read this packet top to bottom (Docs/orchestration/2026-12-09-sv2-sf1-fund-page-score-card-packet.md), then FundScoreSection.props.ts, RiskDiagnostics.props.ts and their tests in frontend/src/features/individual-fund/overview (on your branch; never edit tests, *.props.ts, fixtures, riskDiagnosticsLogic.ts, riskDiagnosticsCopy.ts, any file under features/explore or exploreCopy.ts). Show the new tests failing, then create FundScoreSection.tsx and RiskDiagnostics.tsx and change the one mount in StatBand.tsx until they pass. Explore's ScoreCard is reused unchanged: do not redraw it. The mockup (SV1 states 1, 2, 5, 8 and 9) wins over every sentence here; if it and a decision disagree or a string is missing, stop and report. Tokens only; no new copy. Run only the commands in section 12 and end with the ANTIGRAVITY REPORT block from section 13 with status "done".
```

## Appendix A. Reference markup (verbatim, light)

### SV1 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span>Home</span><span class="on nw">Portfolio</span><span>Explore</span><span>Liabilities</span><span>Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px">Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Portfolio &rsaquo; Mutual Funds &rsaquo; <b>Harbor Large Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">HA</i><div><h1 style="font-size:16px">Harbor Large Cap Fund</h1><div class="m-tags"><span class="m-pill">Regular</span><span class="m-pill">Growth</span><span class="m-pill">Large Cap</span></div></div></div></div><div class="m-tabs"><div class="m-tl"><span class="m-tp on">Overview</span><span class="m-tp">Performance</span><span class="m-tp">Risk</span></div></div><div class="m-two" style="grid-template-columns:minmax(0,1.5fr) minmax(0,1fr)"><div><div class="m-note">Existing Overview content (unchanged)</div></div><div><div class="m-card"><div class="m-ch"><h3>Unifolio Fund Score</h3><span class="m-sub">vs similar Large Cap funds</span></div><div style="display:flex;gap:12px;align-items:center"><span class="m-ring lgr" style="--p:77.7"><span>77.7</span></span><div><span class="sv-band sv-gd">Good</span><div style="font-size:11px;margin-top:4px"><b>Rank 2 of 25 &middot; Large Cap, Regular plans &middot; as of 30 Nov 2026</b></div><div class="m-note">&#9650; 1.2 since 31 Oct 2026</div></div></div><div class="sv-peer" title="Scores of the 25 funds in Large Cap, this fund marked"><i class="" style="left:12%"></i><i class="" style="left:19%"></i><i class="" style="left:24%"></i><i class="" style="left:27%"></i><i class="" style="left:31%"></i><i class="" style="left:36%"></i><i class="" style="left:40%"></i><i class="" style="left:44%"></i><i class="" style="left:48%"></i><i class="" style="left:52%"></i><i class="" style="left:55%"></i><i class="" style="left:58%"></i><i class="" style="left:61%"></i><i class="" style="left:64%"></i><i class="" style="left:66%"></i><i class="" style="left:68%"></i><i class="" style="left:71%"></i><i class="" style="left:73%"></i><i class="" style="left:75%"></i><i class="" style="left:78%"></i><i class="" style="left:82%"></i><i class="" style="left:84%"></i><i class="" style="left:86%"></i><i class="" style="left:90%"></i><i class="me" style="left:77.7%"></i></div><div class="m-note">Each mark is one fund in the same category and plan. The highlighted mark is this fund.</div><div style="margin-top:8px"><div class="sv-row"><span>Rolling returns</span><div class="m-bar"><i style="width:91.7%"></i></div><b>91.7</b></div><div class="sv-row"><span>Beats benchmark</span><div class="m-bar"><i style="width:95.8%"></i></div><b>95.8</b></div><div class="sv-row"><span>Market capture</span><div class="m-bar"><i style="width:73.9%"></i></div><b>73.9</b></div><div class="m-note nw" style="margin:-2px 0 4px 126px">Captured 85% of the benchmark&rsquo;s up months and 87% of its down months. <span class="sv-todo">TODO(copy)</span></div><div class="sv-row"><span>Information ratio</span><div class="m-bar"><i style="width:65.2%"></i></div><b>65.2</b></div><div class="sv-row"><span>Sortino</span><div class="m-bar"><i style="width:37.5%"></i></div><b>37.5</b></div><div class="sv-row"><span>Valuation</span><div class="m-bar"><i style="width:100%"></i></div><b>100</b></div><div class="sv-row"><span>Cost</span><div class="m-bar"><i style="width:87.5%"></i></div><b>87.5</b></div></div><div class="m-note" style="margin-top:4px">Weights 20 &middot; 15 &middot; 25 &middot; 10 &middot; 15 &middot; 10 &middot; 5</div><div style="margin-top:6px"><a class="m-note" style="color:var(--a-postext);font-weight:700">How is this calculated</a></div><div class="m-note" style="margin-top:8px;border-top:1px solid var(--a-div);padding-top:6px">&#9656; <span class="sv-todo">Risk diagnostics</span> (closed)</div></div></div></div></div></div></div></div></div>
```

### SV1 state 9

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span>Home</span><span class="on nw">Portfolio</span><span>Explore</span><span>Liabilities</span><span>Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px">Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Portfolio &rsaquo; Mutual Funds &rsaquo; <b>Harbor Large Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">HA</i><div><h1 style="font-size:16px">Harbor Large Cap Fund</h1><div class="m-tags"><span class="m-pill">Regular</span><span class="m-pill">Growth</span><span class="m-pill">Large Cap</span></div></div></div></div><div class="m-tabs"><div class="m-tl"><span class="m-tp on">Overview</span><span class="m-tp">Performance</span><span class="m-tp">Risk</span></div></div><div class="m-two" style="grid-template-columns:minmax(0,1.5fr) minmax(0,1fr)"><div><div class="m-note">Existing Overview content (unchanged)</div></div><div><div class="m-card"><div class="m-ch"><h3>Unifolio Fund Score</h3><span class="m-sub">vs similar Large Cap funds</span></div><div style="display:flex;gap:12px;align-items:center"><span class="m-ring lgr" style="--p:77.7"><span>77.7</span></span><div><span class="sv-band sv-gd">Good</span><div style="font-size:11px;margin-top:4px"><b>Rank 2 of 25 &middot; Large Cap, Regular plans &middot; as of 30 Nov 2026</b></div><div class="m-note">&#9650; 1.2 since 31 Oct 2026</div></div></div><div class="sv-peer" title="Scores of the 25 funds in Large Cap, this fund marked"><i class="" style="left:12%"></i><i class="" style="left:19%"></i><i class="" style="left:24%"></i><i class="" style="left:27%"></i><i class="" style="left:31%"></i><i class="" style="left:36%"></i><i class="" style="left:40%"></i><i class="" style="left:44%"></i><i class="" style="left:48%"></i><i class="" style="left:52%"></i><i class="" style="left:55%"></i><i class="" style="left:58%"></i><i class="" style="left:61%"></i><i class="" style="left:64%"></i><i class="" style="left:66%"></i><i class="" style="left:68%"></i><i class="" style="left:71%"></i><i class="" style="left:73%"></i><i class="" style="left:75%"></i><i class="" style="left:78%"></i><i class="" style="left:82%"></i><i class="" style="left:84%"></i><i class="" style="left:86%"></i><i class="" style="left:90%"></i><i class="me" style="left:77.7%"></i></div><div class="m-note">Each mark is one fund in the same category and plan. The highlighted mark is this fund.</div><div style="margin-top:8px"><div class="sv-row"><span>Rolling returns</span><div class="m-bar"><i style="width:91.7%"></i></div><b>91.7</b></div><div class="sv-row"><span>Beats benchmark</span><div class="m-bar"><i style="width:95.8%"></i></div><b>95.8</b></div><div class="sv-row"><span>Market capture</span><div class="m-bar"><i style="width:73.9%"></i></div><b>73.9</b></div><div class="sv-row"><span>Information ratio</span><div class="m-bar"><i style="width:65.2%"></i></div><b>65.2</b></div><div class="sv-row"><span>Sortino</span><div class="m-bar"><i style="width:37.5%"></i></div><b>37.5</b></div><div class="sv-row"><span>Valuation</span><div class="m-bar"><i style="width:100%"></i></div><b>100</b></div><div class="sv-row"><span>Cost</span><div class="m-bar"><i style="width:87.5%"></i></div><b>87.5</b></div></div><div class="m-note" style="margin-top:4px">Weights 20 &middot; 15 &middot; 25 &middot; 10 &middot; 15 &middot; 10 &middot; 5</div><div style="margin-top:6px"><a class="m-note" style="color:var(--a-postext);font-weight:700">How is this calculated</a></div><div style="border-top:1px solid var(--a-div);margin-top:10px;padding-top:8px"><b style="font-size:11px" class="sv-todo">Risk diagnostics (TODO(copy))</b><div class="m-tiles4" style="margin-top:6px"><div class="m-tile"><small>Max drawdown</small><b>-14.2%</b></div><div class="m-tile"><small>Upside capture</small><b>96.8</b></div><div class="m-tile"><small>Downside capture</small><b>89.4</b></div><div class="m-tile"><small>Alpha</small><b>2.1%</b></div><div class="m-tile"><small>Beta</small><b>0.94</b></div><div class="m-tile"><small>R-squared</small><b>0.97</b></div><div class="m-tile"><small>Tracking error</small><b>3.4%</b></div><div class="m-tile"><small>Expense ratio vs same-plan median</small><b>-18 bps</b></div></div></div></div></div></div></div></div></div></div></div>
```

### SV1 state 2

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span>Home</span><span class="on nw">Portfolio</span><span>Explore</span><span>Liabilities</span><span>Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px">Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Portfolio &rsaquo; Mutual Funds &rsaquo; <b>Harbor Large Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">HA</i><div><h1 style="font-size:16px">Harbor Large Cap Fund</h1><div class="m-tags"><span class="m-pill">Regular</span><span class="m-pill">Growth</span><span class="m-pill">Large Cap</span></div></div></div></div><div class="m-tabs"><div class="m-tl"><span class="m-tp on">Overview</span><span class="m-tp">Performance</span><span class="m-tp">Risk</span></div></div><div class="m-two" style="grid-template-columns:minmax(0,1.5fr) minmax(0,1fr)"><div><div class="m-note">Existing Overview content (unchanged)</div></div><div><div class="m-card"><div class="m-ch"><h3>Unifolio Fund Score</h3><span class="m-sub">vs similar Large Cap funds</span></div><div style="display:flex;gap:12px;align-items:center"><span class="m-ring lgr" style="--p:64.1"><span>64.1</span></span><div><span class="sv-band sv-gd">Good</span></div></div><p class="m-note nw" style="background:var(--a-card);padding:6px 8px;border-radius:8px;margin:8px 0 0">Provisional: under 7 years of history, scored on 3 years</p><div style="margin-top:8px"><span class="sv-chip">PROVISIONAL</span></div><div class="sv-peer" title="Scores of the 25 funds in Large Cap, this fund marked"><i class="" style="left:12%"></i><i class="" style="left:19%"></i><i class="" style="left:24%"></i><i class="" style="left:27%"></i><i class="" style="left:31%"></i><i class="" style="left:36%"></i><i class="" style="left:40%"></i><i class="" style="left:44%"></i><i class="" style="left:48%"></i><i class="" style="left:52%"></i><i class="" style="left:55%"></i><i class="" style="left:58%"></i><i class="" style="left:61%"></i><i class="" style="left:64%"></i><i class="" style="left:66%"></i><i class="" style="left:68%"></i><i class="" style="left:71%"></i><i class="" style="left:73%"></i><i class="" style="left:75%"></i><i class="" style="left:78%"></i><i class="" style="left:82%"></i><i class="" style="left:84%"></i><i class="" style="left:86%"></i><i class="" style="left:90%"></i><i class="me" style="left:77.7%"></i></div><div class="m-note">Each mark is one fund in the same category and plan. The highlighted mark is this fund.</div><div style="margin-top:8px"><div class="sv-row"><span>Rolling returns</span><div class="m-bar"><i style="width:91.7%"></i></div><b>91.7</b></div><div class="sv-row"><span>Beats benchmark</span><div class="m-bar"><i style="width:95.8%"></i></div><b>95.8</b></div><div class="sv-row"><span>Market capture</span><div class="m-bar"><i style="width:73.9%"></i></div><b>73.9</b></div><div class="sv-row"><span>Information ratio</span><div class="m-bar"><i style="width:65.2%"></i></div><b>65.2</b></div><div class="sv-row"><span>Sortino</span><div class="m-bar"><i style="width:37.5%"></i></div><b>37.5</b></div><div class="sv-row"><span>Valuation</span><div class="m-bar"><i style="width:100%"></i></div><b>100</b></div><div class="sv-row"><span>Cost</span><div class="m-bar"><i style="width:87.5%"></i></div><b>87.5</b></div></div><div class="m-note" style="margin-top:4px">Weights 20 &middot; 15 &middot; 25 &middot; 10 &middot; 15 &middot; 10 &middot; 5</div><div style="margin-top:6px"><a class="m-note" style="color:var(--a-postext);font-weight:700">How is this calculated</a></div><div class="m-note" style="margin-top:8px;border-top:1px solid var(--a-div);padding-top:6px">&#9656; <span class="sv-todo">Risk diagnostics</span> (closed)</div></div></div></div></div></div></div></div></div>
```

### SV1 state 5

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span>Home</span><span class="on nw">Portfolio</span><span>Explore</span><span>Liabilities</span><span>Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px">Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Portfolio &rsaquo; Mutual Funds &rsaquo; <b>Harbor Large Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">HA</i><div><h1 style="font-size:16px">Harbor Large Cap Fund</h1><div class="m-tags"><span class="m-pill">Regular</span><span class="m-pill">Growth</span><span class="m-pill">Large Cap</span></div></div></div></div><div class="m-tabs"><div class="m-tl"><span class="m-tp on">Overview</span><span class="m-tp">Performance</span><span class="m-tp">Risk</span></div></div><div class="m-two" style="grid-template-columns:minmax(0,1.5fr) minmax(0,1fr)"><div><div class="m-note">Existing Overview content (unchanged)</div></div><div><div class="m-card"><div class="m-ch"><h3>Unifolio Fund Score</h3><span class="m-sub">vs similar Large Cap funds</span></div><div style="display:flex;gap:12px;align-items:center"><span class="m-ring lgr" style="--p:77.7"><span>77.7</span></span><div><span class="sv-band sv-gd">Good</span><div style="font-size:11px;margin-top:4px"><b>Rank 2 of 25 &middot; Large Cap, Regular plans &middot; as of 30 Nov 2026</b></div><div class="m-note">&#9650; 1.2 since 31 Oct 2026</div></div></div><p class="m-note nw" style="background:var(--a-card);padding:6px 8px;border-radius:8px;margin:8px 0 0">Being reviewed</p><div class="sv-peer" title="Scores of the 25 funds in Large Cap, this fund marked"><i class="" style="left:12%"></i><i class="" style="left:19%"></i><i class="" style="left:24%"></i><i class="" style="left:27%"></i><i class="" style="left:31%"></i><i class="" style="left:36%"></i><i class="" style="left:40%"></i><i class="" style="left:44%"></i><i class="" style="left:48%"></i><i class="" style="left:52%"></i><i class="" style="left:55%"></i><i class="" style="left:58%"></i><i class="" style="left:61%"></i><i class="" style="left:64%"></i><i class="" style="left:66%"></i><i class="" style="left:68%"></i><i class="" style="left:71%"></i><i class="" style="left:73%"></i><i class="" style="left:75%"></i><i class="" style="left:78%"></i><i class="" style="left:82%"></i><i class="" style="left:84%"></i><i class="" style="left:86%"></i><i class="" style="left:90%"></i><i class="me" style="left:77.7%"></i></div><div class="m-note">Each mark is one fund in the same category and plan. The highlighted mark is this fund.</div><div style="margin-top:8px"><div class="sv-row"><span>Rolling returns</span><div class="m-bar"><i style="width:91.7%"></i></div><b>91.7</b></div><div class="sv-row"><span>Beats benchmark</span><div class="m-bar"><i style="width:95.8%"></i></div><b>95.8</b></div><div class="sv-row"><span>Market capture</span><div class="m-bar"><i style="width:73.9%"></i></div><b>73.9</b></div><div class="sv-row"><span>Information ratio</span><div class="m-bar"><i style="width:65.2%"></i></div><b>65.2</b></div><div class="sv-row"><span>Sortino</span><div class="m-bar"><i style="width:37.5%"></i></div><b>37.5</b></div><div class="sv-row"><span>Valuation</span><div class="m-bar"><i style="width:100%"></i></div><b>100</b></div><div class="sv-row"><span>Cost</span><div class="m-bar"><i style="width:87.5%"></i></div><b>87.5</b></div></div><div class="m-note" style="margin-top:4px">Weights 20 &middot; 15 &middot; 25 &middot; 10 &middot; 15 &middot; 10 &middot; 5</div><div style="margin-top:6px"><a class="m-note" style="color:var(--a-postext);font-weight:700">How is this calculated</a></div><div class="m-note" style="margin-top:8px;border-top:1px solid var(--a-div);padding-top:6px">&#9656; <span class="sv-todo">Risk diagnostics</span> (closed)</div></div></div></div></div></div></div></div></div>
```

### SV1 state 8

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span>Home</span><span class="on nw">Portfolio</span><span>Explore</span><span>Liabilities</span><span>Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px">Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Portfolio &rsaquo; Mutual Funds &rsaquo; <b>Harbor Large Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">HA</i><div><h1 style="font-size:16px">Harbor Large Cap Fund</h1><div class="m-tags"><span class="m-pill">Regular</span><span class="m-pill">Growth</span><span class="m-pill">Large Cap</span></div></div></div></div><div class="m-tabs"><div class="m-tl"><span class="m-tp on">Overview</span><span class="m-tp">Performance</span><span class="m-tp">Risk</span></div></div><div class="m-two" style="grid-template-columns:minmax(0,1.5fr) minmax(0,1fr)"><div><div class="m-note">Existing Overview content (unchanged)</div></div><div><div class="m-card"><div class="m-ch"><h3>Unifolio Fund Score</h3><span class="m-sub">vs similar Large Cap funds</span></div><div style="display:flex;gap:12px;align-items:center"><span class="m-ring lgr" style="--p:77.7"><span>77.7</span></span><div><span class="sv-band sv-gd">Good</span><div style="font-size:11px;margin-top:4px"><b>Rank 2 of 25 &middot; Large Cap, Regular plans &middot; as of 30 Nov 2026</b></div><div class="m-note">&#9650; 1.2 since 31 Oct 2026</div></div></div><p class="m-note nw" style="background:var(--a-card);padding:6px 8px;border-radius:8px;margin:8px 0 0">Scored on the Growth plan of this fund</p><div class="sv-peer" title="Scores of the 25 funds in Large Cap, this fund marked"><i class="" style="left:12%"></i><i class="" style="left:19%"></i><i class="" style="left:24%"></i><i class="" style="left:27%"></i><i class="" style="left:31%"></i><i class="" style="left:36%"></i><i class="" style="left:40%"></i><i class="" style="left:44%"></i><i class="" style="left:48%"></i><i class="" style="left:52%"></i><i class="" style="left:55%"></i><i class="" style="left:58%"></i><i class="" style="left:61%"></i><i class="" style="left:64%"></i><i class="" style="left:66%"></i><i class="" style="left:68%"></i><i class="" style="left:71%"></i><i class="" style="left:73%"></i><i class="" style="left:75%"></i><i class="" style="left:78%"></i><i class="" style="left:82%"></i><i class="" style="left:84%"></i><i class="" style="left:86%"></i><i class="" style="left:90%"></i><i class="me" style="left:77.7%"></i></div><div class="m-note">Each mark is one fund in the same category and plan. The highlighted mark is this fund.</div><div style="margin-top:8px"><div class="sv-row"><span>Rolling returns</span><div class="m-bar"><i style="width:91.7%"></i></div><b>91.7</b></div><div class="sv-row"><span>Beats benchmark</span><div class="m-bar"><i style="width:95.8%"></i></div><b>95.8</b></div><div class="sv-row"><span>Market capture</span><div class="m-bar"><i style="width:73.9%"></i></div><b>73.9</b></div><div class="sv-row"><span>Information ratio</span><div class="m-bar"><i style="width:65.2%"></i></div><b>65.2</b></div><div class="sv-row"><span>Sortino</span><div class="m-bar"><i style="width:37.5%"></i></div><b>37.5</b></div><div class="sv-row"><span>Valuation</span><div class="m-bar"><i style="width:100%"></i></div><b>100</b></div><div class="sv-row"><span>Cost</span><div class="m-bar"><i style="width:87.5%"></i></div><b>87.5</b></div></div><div class="m-note" style="margin-top:4px">Weights 20 &middot; 15 &middot; 25 &middot; 10 &middot; 15 &middot; 10 &middot; 5</div><div style="margin-top:6px"><a class="m-note" style="color:var(--a-postext);font-weight:700">How is this calculated</a></div><div class="m-note" style="margin-top:8px;border-top:1px solid var(--a-div);padding-top:6px">&#9656; <span class="sv-todo">Risk diagnostics</span> (closed)</div></div></div></div></div></div></div></div></div>
```
