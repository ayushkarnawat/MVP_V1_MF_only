# Antigravity packet SV2-SF-7: Admin: Scorer review page (held scores)

**DRAFT** (9 Dec 2026). **READY: the red tests and the contract (`ScorerReviewPage.props.ts`) are merged into `batch/sv2` (merge 2d504446 or later).** The owner approved the SV6 mockups and their wording on 9 Dec. **ISOLATION RULE (owner): the manager is editing the Admin site in parallel. Create files ONLY under `frontend/src/admin/features/scorer-review/` and edit NO existing file at all.** Claude adds the route and the sidebar entry later, after the manager's work is merged.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-sv2-fs-admin`. Branch: `ag/sv2-fs-admin`. New folder and project (cloned by Claude from the lane, then the mockup pictures copied in). Cut from `batch/sv2 (merge 50a604f6 or later: the route, goldens, the 3 Dec card wording and the red tests are all there)`.

## 1. Status and parent
Plan card SF-7 (`Docs/superpowers/plans/2026-12-09-scorer-v2-frontend-packets-plan.md`). Backend SB-9 (`/admin/api/scorer-v2/held`, `/publish`, `/keep`; owner only, permission `scorer.review`). Red tests, copy, logic, api and fixtures: SB-17, Codex-13 (merged; handoff `Docs/orchestration/2026-12-09-sv2-codex13-rt-sf7-handoff.md`). **This card builds one component, `ScorerReviewPage.tsx` (and its css) in the folder above. The api, types, copy, logic and fixtures already exist there: import them.**

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| SV6 | 1 | `Docs/orchestration/explore-mockups/SV6/01-held-list.html` | `Docs/orchestration/explore-mockups/SV6/01-held-list.png` | `Docs/orchestration/explore-mockups/SV6/01-held-list.tree.json` |
| SV6 | 2 | `Docs/orchestration/explore-mockups/SV6/02-confirm.html` | `Docs/orchestration/explore-mockups/SV6/02-confirm.png` | `Docs/orchestration/explore-mockups/SV6/02-confirm.tree.json` |
| SV6 | 3 | `Docs/orchestration/explore-mockups/SV6/03-empty.html` | `Docs/orchestration/explore-mockups/SV6/03-empty.png` | `Docs/orchestration/explore-mockups/SV6/03-empty.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: the Admin site, a new page `scorer-review` (Claude wires the route); drawn inside the Admin shell (sidebar, top bar) which is existing and not rebuilt. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY the page body under the top bar: the page title, the subline, the card, its table and buttons, and the confirm box.

| Part | Taken from | Rule |
|---|---|---|
| Page title and subline | `scorerReviewCopy` | `h1` and a muted note |
| Card title | `scorerReviewCopy` count function (`3 scores waiting for your review`) and `as of {date}` | use the same card, header and `KpiTiles`/card styling the Quality page uses (read `features/quality/QualityPage.tsx` and its css; reuse `ui/DataTable`, `ui/ReasonField`, `ui/Banner` as it does; **import them, never edit them**) |
| Table | `HeldPayload.rows` in the order sent | columns: a select checkbox, Fund, Plan, Last published (band word + score), New score (band word + score), Move, Why held; all rows selected by default |
| Buttons | `Keep old scores`, `Publish selected` | right-aligned under the table; disabled when nothing is selected; hidden when the signed-in admin lacks `scorer.review` |
| Confirm box (state 2) | `Publish {n} scores` / the Keep title, the body line, `Reason` box, `Cancel`, `Publish` or `Keep` | opens under the table like the mockup, or as the Quality page's dialog if that is how the existing Admin does it (the Quality page's pattern wins over the exact position; report which you used); the reason is required |
| Empty (state 3) | `scorerReviewCopy` empty text | a card with that one line |

The band words are plain text with the same pill look as the product's band pills (small rounded, band colour); use Admin's existing `Chip` (`admin/components/Chip.tsx`) if it fits, otherwise a small local class in your css file.

### SV6 state 1

```text
Strings:
Today
Jobs
Results
Imports
Sources
Scorer review
Settings
Audit
Admins
Owner
Scorer review
Funds whose new score moved more than 15 points from the last published one. The old score keeps showing until you decide.
3 scores waiting for your review
as of 30 Nov 2026
Fund
Plan
Last published
New score
Move
Why held
Summit Mid Cap Fund
Regular
Good
77.0
Average
58.3
−18.7
Moved more than 15 points
Crest Small Cap Fund
Direct
Good
60.1
Below Average
41.9
−18.2
Moved more than 15 points
Orbit ELSS Tax Saver
Direct
Average
52.0
Good
69.0
+17.0
Moved more than 15 points
Keep old scores
Publish selected

Elements:
div.m-wrap |
div.m-app.h780 |
div | display:flex; gap:10px; min-width:0
div.m-side |
span |
span |
span |
span |
span |
span.on.nw |
span |
span |
span |
div | flex:1; min-width:0
div.m-topbar |
span.m-btn.ol |
div | margin-top:12px
h1 | font-size:16px; margin:8px 0
p.m-note | margin-bottom:8px
div.m-card |
div.m-ch |
h3 |
span.m-sub |
table.sv-tbl |
tr |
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
span.sv-band.sv-gd |
td |
span.sv-band.sv-av |
td |
td |
tr |
td |
b |
td |
td |
span.sv-band.sv-gd |
td |
span.sv-band.sv-bl |
td |
td |
tr |
td |
b |
td |
td |
span.sv-band.sv-av |
td |
span.sv-band.sv-gd |
td |
td |
div | display:flex; gap:8px; margin-top:10px; justify-content:flex-end
span.m-btn.ol |
span.m-btn |

Notes:
```

### SV6 state 2

```text
Strings:
Today
Jobs
Results
Imports
Sources
Scorer review
Settings
Audit
Admins
Owner
Scorer review
Funds whose new score moved more than 15 points from the last published one. The old score keeps showing until you decide.
3 scores waiting for your review
as of 30 Nov 2026
Fund
Plan
Last published
New score
Move
Why held
Summit Mid Cap Fund
Regular
Good
77.0
Average
58.3
−18.7
Moved more than 15 points
Crest Small Cap Fund
Direct
Good
60.1
Below Average
41.9
−18.2
Moved more than 15 points
Orbit ELSS Tax Saver
Direct
Average
52.0
Good
69.0
+17.0
Moved more than 15 points
Keep old scores
Publish selected
Publish 3 scores
The new scores replace the last published ones for everyone.
Reason
Cancel
Publish

Elements:
div.m-wrap |
div.m-app.h780 |
div | display:flex; gap:10px; min-width:0
div.m-side |
span |
span |
span |
span |
span |
span.on.nw |
span |
span |
span |
div | flex:1; min-width:0
div.m-topbar |
span.m-btn.ol |
div | margin-top:12px
h1 | font-size:16px; margin:8px 0
p.m-note | margin-bottom:8px
div.m-card |
div.m-ch |
h3 |
span.m-sub |
table.sv-tbl |
tr |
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
span.sv-band.sv-gd |
td |
span.sv-band.sv-av |
td |
td |
tr |
td |
b |
td |
td |
span.sv-band.sv-gd |
td |
span.sv-band.sv-bl |
td |
td |
tr |
td |
b |
td |
td |
span.sv-band.sv-av |
td |
span.sv-band.sv-gd |
td |
td |
div | display:flex; gap:8px; margin-top:10px; justify-content:flex-end
span.m-btn.ol |
span.m-btn |
div.m-card | border-color:var(--a-ink); margin-top:10px
div.m-ch |
h3 |
p.m-note |
p.m-note | margin:8px 0 2px
div.m-in | height:46px
div | display:flex; gap:8px; margin-top:10px; justify-content:flex-end
span.m-btn.ol |
span.m-btn |

Notes:
```

### SV6 state 3

```text
Strings:
Today
Jobs
Results
Imports
Sources
Scorer review
Settings
Audit
Admins
Owner
Scorer review
Nothing is waiting for your review.

Elements:
div.m-wrap |
div.m-app.h780 |
div | display:flex; gap:10px; min-width:0
div.m-side |
span |
span |
span |
span |
span |
span.on.nw |
span |
span |
span |
div | flex:1; min-width:0
div.m-topbar |
span.m-btn.ol |
div | margin-top:12px
h1 | font-size:16px; margin:8px 0
div.m-card |
p.m-note |

Notes:
```

## 4. Every string, verbatim

Every visible string comes from `scorerReviewCopy.ts` (already merged and tested against the mockup text) or from the payload (fund names, band words, scores, the why line). **Never type a sentence in the component.** If the mockup shows a sentence `scorerReviewCopy` does not hold, stop and report. New sentences in this card: none (the owner approved the mockup wording; Codex's few extra lines, the Keep title and body, the saved and error lines, are listed in its report and approved with the page).

## 5. DOM, test ids, buttons, roles

File: new `frontend/src/admin/features/scorer-review/ScorerReviewPage.tsx` exporting `ScorerReviewPage({ initialData, me })` exactly as `ScorerReviewPage.props.ts` says (read it: it is the contract and lists every `data-testid`: `scorer-review-page`, `-count`, `-table`, `-row-<id>`, `-select-<id>`, `-publish`, `-keep`, `-dialog`, `-reason`, `-confirm`, `-cancel`, `-empty`, `-error`), plus `scorerReviewPage.css` in the same folder if you need styles (Admin tokens only; model it on `qualityPage.css`). Behaviour: fetch with `fetchHeld()` unless `initialData` is given; selection from `selectionState`; Publish or Keep opens the confirm box; Confirm posts `bodyFor(action, rows, selected, asOf, reason)` through `publishHeld` or `keepHeld`, then refetches; a failed post keeps the box open and shows the error line; the Admin permission check is `me?.permissions.includes("scorer.review")` as in `QualityPage`. **Do not edit `AdminApp.tsx`, the sidebar, any existing Admin file, types, ui or css.** Your page is rendered by the tests directly.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| list | `fixtures.ts` three rows | count title, table with all rows selected, two buttons | SV6 state 1 |
| confirm | click `Publish selected` | the box with the reason field; Publish disabled until a reason is typed | SV6 state 2 |
| empty | empty payload | the empty card | SV6 state 3 |
| no permission | `me.permissions` without `scorer.review` | the table, no buttons | none |
| error | the post rejects | the error line, box stays open | none |

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Match the Quality page's spacing, card, table and button styling (read its css first; reuse its tokens and classes by writing your own equivalent rules in your own css file). The drawing is light; Admin has its own dark mode through tokens. Measured proportions are in the boxes below.

### SV6 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 175 | 177 | 1232 | 217 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| sv-tbl | 191 | 214 | 1200 | 129 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-side | 33 | 59 | 132 | 344 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 191 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-note | 175 | 142 | 410 | 27 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| on nw | 33 | 198 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| m-btn | 1286 | 353 | 105 | 27 | 10.5px 700 | rgb(255, 255, 255) | rgba(0, 0, 0, 0) | 99px |
| m-btn ol | 1177 | 353 | 101 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| sv-band sv-bl | 810 | 283 | 85 | 17 | 9.5px 700 | rgb(217, 119, 6) | color(srgb 0.973176 0.904 0.824235) | 99px |
| m-btn ol | 186 | 68 | 53 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| sv-band sv-av | 810 | 247 | 57 | 19 | 9.5px 700 | rgb(75, 75, 75) | rgb(245, 245, 245) | 99px |
| sv-band sv-av | 602 | 316 | 57 | 19 | 9.5px 700 | rgb(75, 75, 75) | rgb(245, 245, 245) | 99px |
| sv-band sv-gd | 602 | 248 | 43 | 17 | 9.5px 700 | rgb(21, 128, 61) | rgb(234, 251, 240) | 99px |
| sv-band sv-gd | 602 | 283 | 43 | 17 | 9.5px 700 | rgb(21, 128, 61) | rgb(234, 251, 240) | 99px |
| sv-band sv-gd | 810 | 317 | 43 | 17 | 9.5px 700 | rgb(21, 128, 61) | rgb(234, 251, 240) | 99px |

### SV6 state 2: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 175 | 177 | 1232 | 217 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card | 175 | 404 | 1232 | 174 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| sv-tbl | 191 | 214 | 1200 | 129 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-side | 33 | 59 | 132 | 529 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 191 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 418 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-note | 175 | 142 | 410 | 27 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-in | 191 | 477 | 150 | 46 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| on nw | 33 | 198 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| m-btn | 1286 | 353 | 105 | 27 | 10.5px 700 | rgb(255, 255, 255) | rgba(0, 0, 0, 0) | 99px |
| m-btn ol | 1177 | 353 | 101 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| m-btn | 1331 | 537 | 60 | 27 | 10.5px 700 | rgb(255, 255, 255) | rgba(0, 0, 0, 0) | 99px |
| m-btn ol | 1269 | 537 | 54 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| sv-band sv-bl | 810 | 283 | 85 | 17 | 9.5px 700 | rgb(217, 119, 6) | color(srgb 0.973176 0.904 0.824235) | 99px |
| m-btn ol | 186 | 68 | 53 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| sv-band sv-av | 810 | 247 | 57 | 19 | 9.5px 700 | rgb(75, 75, 75) | rgb(245, 245, 245) | 99px |
| sv-band sv-av | 602 | 316 | 57 | 19 | 9.5px 700 | rgb(75, 75, 75) | rgb(245, 245, 245) | 99px |
| sv-band sv-gd | 602 | 248 | 43 | 17 | 9.5px 700 | rgb(21, 128, 61) | rgb(234, 251, 240) | 99px |
| sv-band sv-gd | 602 | 283 | 43 | 17 | 9.5px 700 | rgb(21, 128, 61) | rgb(234, 251, 240) | 99px |
| sv-band sv-gd | 810 | 317 | 43 | 17 | 9.5px 700 | rgb(21, 128, 61) | rgb(234, 251, 240) | 99px |

### SV6 state 3: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-card | 175 | 142 | 1232 | 41 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-side | 33 | 59 | 132 | 246 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| on nw | 33 | 198 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| m-btn ol | 186 | 68 | 53 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |

## 9. Accessibility and keyboard

A real `<table>` with `th scope="col"`; each select is a labelled checkbox (label = the fund name); the buttons are real buttons; the confirm box follows the Quality dialog's focus handling (focus into the box, Escape closes, focus returns to the trigger); the error line is `role="alert"`; band is a word, never colour alone.

## 10. Red tests and fixtures

Red tests (Codex-13, merged): `frontend/src/admin/features/scorer-review/ScorerReviewPage.test.tsx` (`lists_held_rows_with_old_and_new_band_and_move`, `rows_selected_by_default_and_toggle_updates_buttons`, `publish_opens_dialog_and_requires_reason`, `confirm_posts_publish_with_selected_ids_and_reason_then_refetches`, `keep_posts_keep`, `empty_state_when_no_rows`, `buttons_hidden_without_scorer_review_permission`, `error_shows_error_line_and_keeps_dialog_open`). Green and unchanged in the same folder: the api, copy and logic tests.

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/admin/features/scorer-review/ScorerReviewPage.tsx` and `scorerReviewPage.css`. **Allowed to edit: nothing.** Forbidden: every other file; in particular every existing file under `frontend/src/admin/` (`AdminApp.tsx`, `shell/**`, `ui/**`, `lib/**`, `components/**`, every other feature folder), the tests, the props file, fixtures, copy, logic and api files in your folder, the whole product front end, `frontend/package.json` and `backend/**`. A file you need outside the list is reported, not edited. **If `wsl.exe` cannot run from your sandbox, do not stop:** finish the build, state `tests: not run (WSL unavailable)` in the report and Claude runs them against your folder.

## 12. Commands

Only these (Ubuntu shell):
- `wsl.exe -d Ubuntu -- env UNIFOLIO_AG_ROOT=/mnt/c/Users/Dell bash "/mnt/c/Users/Dell/ag-sv2-fs-admin/Docs/orchestration/wave-fe-check.sh" ag-sv2-fs-admin test src/admin/features/scorer-review` (first red, then green);
- the same with `types`, `lint src/admin/features/scorer-review`, and `build` at the end.
No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: SV2-SF-7
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio (Antigravity). Open the folder C:\Users\Dell\ag-sv2-fs-admin (branch ag/sv2-fs-admin, cloned from batch/sv2). Read this packet top to bottom (Docs/orchestration/2026-12-09-sv2-sf7-admin-scorer-review-packet.md), then everything in frontend/src/admin/features/scorer-review (ScorerReviewPage.props.ts and ScorerReviewPage.test.tsx are the contract and the red test; the api, copy, logic, types and fixtures files are finished: import them, never edit them) and the model page frontend/src/admin/features/quality/QualityPage.tsx. ISOLATION RULE: the manager is editing the Admin site in parallel, so you create ONLY ScorerReviewPage.tsx and scorerReviewPage.css in frontend/src/admin/features/scorer-review and edit NO existing file. Show the page test failing, then build the page until it passes. The mockup (SV6 states 1 to 3) wins over every sentence here; if it and a decision disagree or a string is missing, stop and report. Admin tokens only; no new copy. Run only the commands in section 12 and end with the ANTIGRAVITY REPORT block from section 13 with status "done".
```

## Appendix A. Reference markup (verbatim, light)

### SV6 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Today</span><span class="">Jobs</span><span class="">Results</span><span class="">Imports</span><span class="">Sources</span><span class="on nw">Scorer review</span><span class="">Settings</span><span class="">Audit</span><span class="">Admins</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-btn ol">Owner</span></div><div style="margin-top:12px"><h1 style="font-size:16px;margin:8px 0">Scorer review</h1><p class="m-note" style="margin-bottom:8px">Funds whose new score moved more than 15 points from the last published one. The old score keeps showing until you decide.</p><div class="m-card"><div class="m-ch"><h3>3 scores waiting for your review</h3><span class="m-sub">as of 30 Nov 2026</span></div><table class="sv-tbl"><tr><th></th><th>Fund</th><th>Plan</th><th>Last published</th><th>New score</th><th>Move</th><th>Why held</th></tr><tr><td><input type="checkbox" checked></td><td><b>Summit Mid Cap Fund</b></td><td>Regular</td><td><span class="sv-band sv-gd">Good</span> 77.0</td><td><span class="sv-band sv-av">Average</span> 58.3</td><td>&minus;18.7</td><td>Moved more than 15 points</td></tr><tr><td><input type="checkbox" checked></td><td><b>Crest Small Cap Fund</b></td><td>Direct</td><td><span class="sv-band sv-gd">Good</span> 60.1</td><td><span class="sv-band sv-bl">Below Average</span> 41.9</td><td>&minus;18.2</td><td>Moved more than 15 points</td></tr><tr><td><input type="checkbox" checked></td><td><b>Orbit ELSS Tax Saver</b></td><td>Direct</td><td><span class="sv-band sv-av">Average</span> 52.0</td><td><span class="sv-band sv-gd">Good</span> 69.0</td><td>+17.0</td><td>Moved more than 15 points</td></tr></table><div style="display:flex;gap:8px;margin-top:10px;justify-content:flex-end"><span class="m-btn ol">Keep old scores</span><span class="m-btn">Publish selected</span></div></div></div></div></div></div></div>
```

### SV6 state 2

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Today</span><span class="">Jobs</span><span class="">Results</span><span class="">Imports</span><span class="">Sources</span><span class="on nw">Scorer review</span><span class="">Settings</span><span class="">Audit</span><span class="">Admins</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-btn ol">Owner</span></div><div style="margin-top:12px"><h1 style="font-size:16px;margin:8px 0">Scorer review</h1><p class="m-note" style="margin-bottom:8px">Funds whose new score moved more than 15 points from the last published one. The old score keeps showing until you decide.</p><div class="m-card"><div class="m-ch"><h3>3 scores waiting for your review</h3><span class="m-sub">as of 30 Nov 2026</span></div><table class="sv-tbl"><tr><th></th><th>Fund</th><th>Plan</th><th>Last published</th><th>New score</th><th>Move</th><th>Why held</th></tr><tr><td><input type="checkbox" checked></td><td><b>Summit Mid Cap Fund</b></td><td>Regular</td><td><span class="sv-band sv-gd">Good</span> 77.0</td><td><span class="sv-band sv-av">Average</span> 58.3</td><td>&minus;18.7</td><td>Moved more than 15 points</td></tr><tr><td><input type="checkbox" checked></td><td><b>Crest Small Cap Fund</b></td><td>Direct</td><td><span class="sv-band sv-gd">Good</span> 60.1</td><td><span class="sv-band sv-bl">Below Average</span> 41.9</td><td>&minus;18.2</td><td>Moved more than 15 points</td></tr><tr><td><input type="checkbox" checked></td><td><b>Orbit ELSS Tax Saver</b></td><td>Direct</td><td><span class="sv-band sv-av">Average</span> 52.0</td><td><span class="sv-band sv-gd">Good</span> 69.0</td><td>+17.0</td><td>Moved more than 15 points</td></tr></table><div style="display:flex;gap:8px;margin-top:10px;justify-content:flex-end"><span class="m-btn ol">Keep old scores</span><span class="m-btn">Publish selected</span></div></div><div class="m-card" style="border-color:var(--a-ink);margin-top:10px"><div class="m-ch"><h3>Publish 3 scores</h3></div><p class="m-note">The new scores replace the last published ones for everyone.</p><p class="m-note" style="margin:8px 0 2px">Reason</p><div class="m-in" style="height:46px"></div><div style="display:flex;gap:8px;margin-top:10px;justify-content:flex-end"><span class="m-btn ol">Cancel</span><span class="m-btn">Publish</span></div></div></div></div></div></div></div>
```

### SV6 state 3

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Today</span><span class="">Jobs</span><span class="">Results</span><span class="">Imports</span><span class="">Sources</span><span class="on nw">Scorer review</span><span class="">Settings</span><span class="">Audit</span><span class="">Admins</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-btn ol">Owner</span></div><div style="margin-top:12px"><h1 style="font-size:16px;margin:8px 0">Scorer review</h1><div class="m-card"><p class="m-note">Nothing is waiting for your review.</p></div></div></div></div></div></div>
```
