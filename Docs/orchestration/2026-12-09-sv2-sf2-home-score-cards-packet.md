# Antigravity packet SV2-SF-2: Home: score chip, weak-fund card and band-drop card

**DRAFT** (9 Dec 2026). **DRAFT until the red tests of lane `batch/sv2-rt-sf12` (Codex-10) are merged into `batch/sv2`; Claude then cuts the folder and says READY.** The backend (SB-11) is merged: Home cards now come from the monthly score. **The two headlines are `TODO(copy)`: the owner has not approved them; build them from `worthCopy.ts` exactly as Codex wrote them.**

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-sv2-fs-home`. Branch: `ag/sv2-fs-home`. New folder and project (cloned by Claude from the lane, then the mockup pictures copied in). Cut from `batch/sv2 (merge 50a604f6 or later: the route, goldens, the 3 Dec card wording and the red tests are all there); also needs the red-test lane `batch/sv2-rt-sf12` merged (Claude does this before cloning)`.

## 1. Status and parent
Plan card SF-2 (`Docs/superpowers/plans/2026-12-09-scorer-v2-frontend-packets-plan.md`). Backend SB-11 (merged): card kinds `weak_fund` (with `evidence.band`, `score`, `reason_line`) and the new `band_drop` (`evidence.band`, `previous_band`, `score`, `drop_line`); examples `backend/tests/fixtures/home/worth_weak_v2.json`, `worth_band_drop.json`. Red tests and contracts: Codex-10 (handoff `Docs/orchestration/2026-12-09-sv2-codex10-rt-sf1-sf2-handoff.md`). **This card changes `home/sections/WorthALook.tsx` only (the chip, the weak-fund card and the new band-drop card). Nothing else.**

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| SV2 | 1 | `Docs/orchestration/explore-mockups/SV2/01-chip.html` | `Docs/orchestration/explore-mockups/SV2/01-chip.png` | `Docs/orchestration/explore-mockups/SV2/01-chip.tree.json` |
| SV2 | 2 | `Docs/orchestration/explore-mockups/SV2/02-weak-fund-card.html` | `Docs/orchestration/explore-mockups/SV2/02-weak-fund-card.png` | `Docs/orchestration/explore-mockups/SV2/02-weak-fund-card.tree.json` |
| SV2 | 3 | `Docs/orchestration/explore-mockups/SV2/03-band-drop-card.html` | `Docs/orchestration/explore-mockups/SV2/03-band-drop-card.png` | `Docs/orchestration/explore-mockups/SV2/03-band-drop-card.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: `/home` (the "Worth a look" section). Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

The Home page frame and every other Home section are existing and untouched. Build ONLY inside `Worth a look`:

| Part | Taken from | Rule |
|---|---|---|
| Score chip (SV2 state 1) | `scoreChip(card)` from `worthCopy.ts` (now `Score: {evidence.band}`) | the existing chip look and position on a card; uses Explore's `ScoreChip` look where the card already does |
| Weak-fund card (state 2) | headline `weakHeadline(name)`, a `Weak` band chip, the reason line `evidence.reason_line`, an `Open fund` link | the existing card frame, spacing and link style |
| Band-drop card (state 3) | headline `bandDropHeadline(name)`, two band chips `evidence.previous_band` → `evidence.band` with the arrow, the line `evidence.drop_line`, an `Open fund` link | same frame as the weak-fund card |

Card order, the card cap and the empty state are unchanged (existing rules in the component); a `band_drop` card sorts where the backend sends it.

### SV2 state 1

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
Home
Worth a look
Harbor Large Cap Fund
Score: Good

Elements:
div.m-wrap |
div.m-app.h780 |
div | display:flex; gap:10px; min-width:0
div.m-side |
span.on.nw |
span |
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
h1 | font-size:16px; margin-bottom:8px
div.m-card |
div.m-ch |
h3 |
div | display:flex; gap:8px; align-items:center; margin-bottom:8px
b | font-size:11px
span.m-pill |

Notes:
```

### SV2 state 2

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
Home
Worth a look
Zenith Value Fund scores Weak
Weak
Weak: trailed the Nifty 500 in most rolling 3-year periods
Open fund

Elements:
div.m-wrap |
div.m-app.h780 |
div | display:flex; gap:10px; min-width:0
div.m-side |
span.on.nw |
span |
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
h1 | font-size:16px; margin-bottom:8px
div.m-card |
div.m-ch |
h3 |
div.m-card | background:var(--a-card); margin-bottom:8px
b.sv-todo | font-size:11.5px
span.sv-band.sv-wk | margin-left:8px
p.m-note.sv-todo | margin-top:4px
a.m-note | color:var(--a-postext); font-weight:700

Notes:
```

### SV2 state 3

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
Home
Worth a look
Summit Mid Cap Fund moved down a band
Good
→
Average
Moved from Good to Average this month
Open fund

Elements:
div.m-wrap |
div.m-app.h780 |
div | display:flex; gap:10px; min-width:0
div.m-side |
span.on.nw |
span |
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
h1 | font-size:16px; margin-bottom:8px
div.m-card |
div.m-ch |
h3 |
div.m-card | background:var(--a-card); margin-bottom:8px
b.sv-todo | font-size:11.5px
span.sv-band.sv-gd | margin-left:8px
span.sv-band.sv-av |
p.m-note.sv-todo | margin-top:4px
a.m-note | color:var(--a-postext); font-weight:700

Notes:
```

## 4. Every string, verbatim

Visible strings: the two headlines and the chip word from `worthCopy.ts` (marked `TODO(copy)` by Codex), the existing `Open fund` text, and the payload's own lines (`reason_line`, `drop_line`, band words, fund name). **Never type a sentence in the component.** If the mockup shows anything else, stop and report. New sentences: the two headlines and the `band_drop` chip word (all `TODO(copy)`).

## 5. DOM, test ids, buttons, roles

Edit `frontend/src/features/home/sections/WorthALook.tsx` only. Use the contract `WorthScoreCards.props.ts` for the exact markup hooks (`worth-card-<kind>`, `worth-card-reason`, `worth-card-drop-line`, `worth-card-band-from`, `worth-card-band-to`, `worth-card-open-fund`). The weak-fund card reuses the current weak card's frame and `Open fund` link; the band-drop card is the same frame with the two chips and the arrow (`→` as text with `aria-hidden`, and a visually hidden `from {previous} to {band}` is NOT allowed because it is new copy: instead put the previous and current band words inside the two chips and give the pair `role="group"` with `aria-label` built from the payload words joined by the arrow glyph only). The card text switch (`worthCopy.ts` around line 44) already handles the kinds (Codex wrote it); you only render. Unknown kinds keep the existing fallback.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| chip | a card with the band in evidence | `Score: Good` chip | SV2 state 1 |
| weak fund | `fixtures/worth_weak_v2.json` | headline, `Weak` chip, reason line, link | SV2 state 2 |
| band drop | `fixtures/worth_band_drop.json` | headline, `Good` → `Average` chips, drop line, link | SV2 state 3 |
| none or hidden | `fixtures/worth_none.json` | the existing empty behaviour (no card) | none |

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Same card frame, padding, radius and typography tokens as the existing Worth a look cards (read `WorthALook.tsx` and reuse its classes: do not invent). The two chips in the band-drop card sit on one line with a small arrow between them. Measured proportions are in the boxes below.

### SV2 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 175 | 142 | 1232 | 82 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-side | 33 | 59 | 132 | 254 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 156 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 68 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| on nw | 33 | 59 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 261 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 288 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| m-sel | 1258 | 69 | 106 | 24 | 10px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 8px |
| m-btn ol | 1177 | 68 | 74 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| m-pill | 319 | 179 | 76 | 23 | 9.5px 700 | rgb(113, 113, 113) | rgb(255, 255, 255) | 99px |

### SV2 state 2: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 175 | 142 | 1232 | 137 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card | 191 | 179 | 1200 | 78 | 11.5px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 18px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-side | 33 | 59 | 132 | 254 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 156 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 68 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| on nw | 33 | 59 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 261 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 288 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| m-sel | 1258 | 69 | 106 | 24 | 10px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 8px |
| sv-todo | 207 | 193 | 167 | 15 | 11.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-btn ol | 1177 | 68 | 74 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| sv-band sv-wk | 382 | 193 | 43 | 17 | 9.5px 700 | rgb(229, 72, 77) | color(srgb 0.985726 0.899529 0.902274) | 99px |

### SV2 state 3: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 175 | 142 | 1232 | 139 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card | 191 | 179 | 1200 | 80 | 11.5px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 18px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-side | 33 | 59 | 132 | 254 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 156 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 68 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| sv-todo | 207 | 194 | 234 | 15 | 11.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| on nw | 33 | 59 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 261 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 288 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| m-sel | 1258 | 69 | 106 | 24 | 10px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 8px |
| m-btn ol | 1177 | 68 | 74 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| sv-band sv-av | 508 | 193 | 57 | 19 | 9.5px 700 | rgb(75, 75, 75) | rgb(245, 245, 245) | 99px |
| sv-band sv-gd | 449 | 194 | 43 | 17 | 9.5px 700 | rgb(21, 128, 61) | rgb(234, 251, 240) | 99px |

## 9. Accessibility and keyboard

The cards keep their current semantics (list, links); `Open fund` is a real link with the focus ring; band is a word inside each chip; the arrow is decorative (`aria-hidden`).

## 10. Red tests and fixtures

Red tests (Codex-10, to be merged): `frontend/src/features/home/sections/WorthALook.scorev2.test.tsx` (`weak_card_shows_headline_reason_and_open_fund_link`, `band_drop_card_shows_previous_and_current_band_and_drop_line`, `chip_shows_score_band_word`, `no_card_when_hidden_or_none`, `band_drop_and_weak_cards_keep_existing_order_and_cap`); green and unchanged: `WorthALook.test.tsx`, `worthCopy.test.ts` and the other Home section tests. Fixtures in `home/fixtures/` (never edit).

## 11. Allowed and forbidden files

Allowed to edit: `frontend/src/features/home/sections/WorthALook.tsx`. Nothing else.

Forbidden: every test file (`*.test.*`), every `*.props.ts`, every fixture, `features/fund-scores/**`, `features/explore/**` (import from it, never edit it: especially `exploreCopy.ts`, `ScoreChip.tsx`), the V1 score files (`ScorerGroup.tsx`, `ScorerSection.tsx`, `FundScoreCard.tsx`, `SHOW_FUND_QUALITY_SCORES` stays declared; they are removed in a later task), `frontend/src/components/**`, `frontend/src/shell/**`, `frontend/src/lib/**`, `frontend/src/styles/**`, `frontend/package.json`, `backend/**`. A file you need outside the list is reported, not edited. **One exception to the test rule:** an EXISTING test that asserts the old V1 scorer section you replace (for example the line in `MobileAnalyticsView.test.tsx` that expects `Fund Quality Scorer & Composite Ratings`, or an `OtherAnalyticsPage` test that counts the hidden scorer group) may be edited ONLY to remove or redirect that one assertion; list each in your report. New red tests and contracts stay untouchable. **If `wsl.exe` cannot run from your sandbox, do not stop:** finish the build, state `tests: not run (WSL unavailable)` in the report and Claude runs them against your folder. Also forbidden: `worthCopy.ts`, `types.ts` and the Home fixtures (Codex wrote them), every other file under `features/home`.

## 12. Commands

Only these (Ubuntu shell):
- `wsl.exe -d Ubuntu -- env UNIFOLIO_AG_ROOT=/mnt/c/Users/Dell bash "/mnt/c/Users/Dell/ag-sv2-fs-home/Docs/orchestration/wave-fe-check.sh" ag-sv2-fs-home test src/features/home/sections/WorthALook.scorev2.test.tsx` (first red, then green);
- the same with `test src/features/home` (everything else in Home stays green);
- the same with `types`, `lint src/features/home`, and `build` at the end.
No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: SV2-SF-2
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio (Antigravity). Open the folder C:\Users\Dell\ag-sv2-fs-home (branch ag/sv2-fs-home, cloned from batch/sv2). Read this packet top to bottom (Docs/orchestration/2026-12-09-sv2-sf2-home-score-cards-packet.md), then frontend/src/features/home/WorthScoreCards.props.ts (if it is elsewhere, the packet's section 5 says where) and WorthALook.scorev2.test.tsx (on your branch; never edit tests, *.props.ts, fixtures, worthCopy.ts, types.ts or exploreCopy.ts). Show the new tests failing, then change WorthALook.tsx until they pass: the chip, the weak-fund card and the band-drop card. The mockup (SV2 states 1 to 3) wins over every sentence here; if it and a decision disagree or a string is missing, stop and report. Tokens only; no new copy. Run only the commands in section 12 and end with the ANTIGRAVITY REPORT block from section 13 with status "done".
```

## Appendix A. Reference markup (verbatim, light)

### SV2 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="on nw">Home</span><span>Portfolio</span><span>Explore</span><span>Liabilities</span><span>Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px">Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><h1 style="font-size:16px;margin-bottom:8px">Home</h1><div class="m-card"><div class="m-ch"><h3>Worth a look</h3></div><div style="display:flex;gap:8px;align-items:center;margin-bottom:8px"><b style="font-size:11px">Harbor Large Cap Fund</b><span class="m-pill">Score: Good</span></div></div></div></div></div></div></div>
```

### SV2 state 2

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="on nw">Home</span><span>Portfolio</span><span>Explore</span><span>Liabilities</span><span>Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px">Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><h1 style="font-size:16px;margin-bottom:8px">Home</h1><div class="m-card"><div class="m-ch"><h3>Worth a look</h3></div><div class="m-card" style="background:var(--a-card);margin-bottom:8px"><b style="font-size:11.5px" class="sv-todo">Zenith Value Fund scores Weak</b><span class="sv-band sv-wk" style="margin-left:8px">Weak</span><p class="m-note sv-todo" style="margin-top:4px">Weak: trailed the Nifty 500 in most rolling 3-year periods</p><a class="m-note" style="color:var(--a-postext);font-weight:700">Open fund</a></div></div></div></div></div></div></div>
```

### SV2 state 3

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="on nw">Home</span><span>Portfolio</span><span>Explore</span><span>Liabilities</span><span>Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px">Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><h1 style="font-size:16px;margin-bottom:8px">Home</h1><div class="m-card"><div class="m-ch"><h3>Worth a look</h3></div><div class="m-card" style="background:var(--a-card);margin-bottom:8px"><b style="font-size:11.5px" class="sv-todo">Summit Mid Cap Fund moved down a band</b><span class="sv-band sv-gd" style="margin-left:8px">Good</span> &rarr; <span class="sv-band sv-av">Average</span><p class="m-note sv-todo" style="margin-top:4px">Moved from Good to Average this month</p><a class="m-note" style="color:var(--a-postext);font-weight:700">Open fund</a></div></div></div></div></div></div></div>
```
