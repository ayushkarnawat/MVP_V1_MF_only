# Antigravity packet X2-21: Stale and limited-data states in lists, and the empty filter result (S8 b, e, a)

**READY** (8 Dec 2026). X2-14 and X1-21 (`StaleNotice`, `LimitedDataTip`, on `batch/x2` since X1-21 merged) are merged; the red tests of H2-RT2 (which also add the missing strings to `exploreCopy.ts`: you cannot) are committed on `batch/x2-rt2` (commit 622c0442); the owner accepted every open point on 8 Dec (section 6). Nothing blocks sending. **No composed screen:** all three states are drawn in S8.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x2-liststates`. Branch: `ag/x2-liststates`. New folder and project. Cut from `batch/x2 once X2-14, the X1 cards this card depends on and the red tests of H2-RT2 are merged`.

## 1. Status and parent
Plan card X2-21, test id prefix `ex-state-`. **Uses the X1 state components from card X1-21** and adds only the list glue and the one state X1 left out: X1-21 said S8 a (empty filter result) "belongs to X3"; the X2 plan card X2-21 names it, so it is built here (flagged for Claude). Data: the list envelope fields `stale`, `as_of`, `total` and each row's `data_flags` from `GET /explore/categories/{key}/funds` and `/amcs/{key}/funds` (`backend/app/services/explore/lists.py`). S8 c, d and f are X1-21's and are not built here.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S8 | 2 | `Docs/orchestration/explore-mockups/S8/02-b-prices-are-stale.html` | `Docs/orchestration/explore-mockups/S8/02-b-prices-are-stale.png` | `Docs/orchestration/explore-mockups/S8/02-b-prices-are-stale.tree.json` |
| S8 | 5 | `Docs/orchestration/explore-mockups/S8/05-e-limited-data-tooltip.html` | `Docs/orchestration/explore-mockups/S8/05-e-limited-data-tooltip.png` | `Docs/orchestration/explore-mockups/S8/05-e-limited-data-tooltip.tree.json` |
| S8 | 1 | `Docs/orchestration/explore-mockups/S8/01-a-empty-filter-result.html` | `Docs/orchestration/explore-mockups/S8/01-a-empty-filter-result.png` | `Docs/orchestration/explore-mockups/S8/01-a-empty-filter-result.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: any list page: `/explore/categories/:categoryKey`, `/explore/amcs/:amcKey` (mounted by Claude in X2-22; the host files belong to X2-15 and X2-16). Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY three pieces. **(1) The stale list notice (S8 b):** on a list whose envelope says `stale`, the X1 `StaleNotice` above the table, with the scope label `<Category> funds` (S8 b's heading is the category's name followed by `funds`). **(2) The limited-data chip on a row (S8 e):** on a list row whose `data_flags` include a code with a sentence (table in section 5), the X1 `LimitedDataTip` (the chip `Limited data` and its dark tooltip) built from the sentences of those codes. **(3) The empty filter result (S8 a):** when filters leave no fund, a block with the heading `0 funds match`, the line `No funds match these filters.`, the hint `Loosen cost or size, or reset the filters.` and the button `Reset filters`. Nothing else in S8.

### S8 state 2

```text
Strings:
Prices as of 4 Nov 2026. Today’s update has not arrived yet.
Why?
Flexi Cap funds
Lists stay usable. Every figure keeps its own “as of” date.

Elements:
div.m-wrap |
div.m-app.h300 |
div.m-banner |
span | text-decoration:underline
div.m-card |
div.m-ch |
h3 |
p.m-note |

Notes:
```

### S8 state 5

```text
Strings:
SU
Summit Flexi Cap Fund
Summit Mutual Fund
Limited data
Expense ratio not available. Manager details not available yet. Holdings as of 31 Aug.

Elements:
div.m-wrap |
div.m-app.h300 |
div.m-card |
div.m-fund |
i.lg | background:#C1272D
span |
b |
small |
span.m-warn |
div | margin:8px 0 0 28px; background:#2A2A2A; color:#fff; border-radius:8px; padding:6px 9px; font-size:9.5px; max-width:200px

Notes:
```

### S8 state 1

```text
Strings:
0 funds match
No funds match these filters.
Loosen cost or size, or reset the filters.
Reset filters

Elements:
div.m-wrap |
div.m-app.h300 |
div.m-card |
div.m-ch |
h3 |
div | text-align:center; padding:14px 8px
b |
p.m-note | margin-top:4px
p | margin-top:8px
span.m-btn.ol |

Notes:
```

## 4. Every string, verbatim

All strings by key in `exploreCopy.ts` (read-only for you); H2-RT2 added the S8 a strings in `exploreCopy.states` (`emptyFilterTitle` "0 funds match", `emptyFilterDescription` "No funds match these filters.", `emptyFilterHint` "Loosen cost or size, or reset the filters.", `resetFilters` "Reset filters") with exact-match tests; the S8 b and e strings already exist (`states.staleNotice`, `states.why`, `states.staleHelp`, `states.limitedData`, `states.expenseMissing`, `states.managerMissing`, `states.holdingsAsOf`). Dates, names and the scope label in the drawing are illustrative. **Decided 8 Dec:** sentences for the data codes that have none (`aum`, `ret_3y`, `risk`, `nav`) are **not** proposed here: they are left unmapped and reported (open point 2). The stale scope label `<Category> funds` is composed by the host page (it passes `scopeLabel`); the lower-case word `funds` after the category name is the NEW key `states.fundsSuffix` (approved 8 Dec), because the existing `funds` key is the upper-case group heading `FUNDS`.

## 5. DOM, test ids, buttons, roles

**Files** (under `frontend/src/features/explore/components/`; prop contracts `ListStaleNotice.props.ts`, `RowLimitedData.props.ts`, `EmptyFilterResult.props.ts`, read-only): new `ListStaleNotice.tsx` `{ stale: boolean; asOf: string | null; scopeLabel?: string }` (renders X1's `StaleNotice` when `stale` and `asOf` are set, otherwise nothing); new `RowLimitedData.tsx` `{ flags: ReadonlyArray<string> }` (maps the codes below to sentences and renders X1's `LimitedDataTip` with them; nothing when no code maps), exporting `limitedDataMessages(flags: ReadonlyArray<string>): string[]` for the tests; new `EmptyFilterResult.tsx` `{ onReset: () => void }` (built on the foundation `EmptyState`: heading `0 funds match`, description the two lines, action `Reset filters`; decided 8 Dec: the short "no funds match" message with a reset button, exactly as the red test builds it; the button only calls `onReset`, the parent moves focus).

**Code to sentence table** (the codes are the J2 `missing_inputs` labels and flags that `data_flags` carries in the list rows): `ter` -> `states.expenseMissing`; `manager` -> `states.managerMissing`; `holdings` -> `states.holdingsUnavailable`; every other code (`nav`, `ret_3y`, `risk`, `aum`, `pe`, `pb`, `plan_unknown`, `side_pocket`, anything new) is **ignored and reported**, never turned into a sentence. The order of the sentences follows the table. `states.holdingsAsOf` (`Holdings as of <date>.`, drawn in S8 e) needs a `holdings_as_of` date the list rows do not carry (gap 1): the backend has since added `holdings_as_of` to list rows (typed as optional in `types.ts`), but the wrapper's contract takes only `flags`, so the `holdings` code uses `holdingsUnavailable` in this card (decided 8 Dec, open point 3; the dated sentence is an `it.todo` for a follow-up).

**API contract.** Envelope: `stale: boolean` (the stored metrics are older than 36 hours or absent), `as_of: string | null` (the oldest price date among the list's rows), `total: number`; row `data_flags: string[]`. **A missing field: stop and report.** **Gap 1 (field merged, not used here):** `holdings_as_of` now exists on list rows; S8 e's `Holdings as of 31 Aug.` sentence is a follow-up that widens the `RowLimitedData` contract. **Nuance for Claude:** X1's `StaleNotice` rule is "prices older than 4 days", the list's is "stored table older than 36 hours"; the list notice follows the list's own `stale` flag and its `as_of` date, and its text (`Prices as of <date>. Today’s update has not arrived yet.`) stays as drawn.

**Test ids:** reuse X1-21's `ex-state-stale` (inside `StaleNotice`) and `ex-state-limited` (inside `LimitedDataTip`); new `ex-state-empty-filter` (the block) and `ex-state-reset` (its button). The wrappers add no id of their own, so no duplicate ids on a page; a list with many rows has many `ex-state-limited`.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| list stale | `stale: true`, `as_of: "2026-11-04"` | `StaleNotice` with `Prices as of 4 Nov 2026. ...`, the `Why?` inert link and the scope label | S8 b |
| list fresh | `stale: false` | nothing | none |
| stale without a date | `stale: true`, `as_of: null` | nothing (the list shows its own empty or unavailable state) | none |
| limited data | `data_flags: ["ter", "manager"]` | chip `Limited data`; on focus and hover the tooltip `Expense ratio not available. Manager details not available yet.` | S8 e |
| limited data, holdings | `data_flags: ["holdings"]` | tooltip with `Holdings not available yet` | S8 e (wording differs, gap 1) |
| no mappable code | `data_flags: ["pe", "plan_unknown"]` | nothing | none |
| no flags | `data_flags: []` | nothing | none |
| empty filter result | filters active, `total: 0` | `0 funds match`, the two lines and the `Reset filters` button; the button calls `onReset` | S8 a |

**Owner decisions of 8 Dec** (all of Claude's recommendations accepted; the red tests assume exactly these): (1) **S8 a.** Decided 8 Dec: built here, as the short "no funds match" message with a `Reset filters` button (`ex-state-empty-filter`, `ex-state-reset`). (2) **Codes without a sentence.** Decided 8 Dec: `aum`, `ret_3y`, `risk`, `nav` (and every other unmapped code) stay unmapped and render nothing (tested). (3) **`Holdings as of <date>`.** Decided 8 Dec: `Holdings not available yet` for a `holdings` code in this card; the dated sentence is a follow-up. (4) **The empty filter block with no filter active** is not this state; the page's own empty state shows.

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Each piece takes the width of its container. The stale notice is a banner across the top of the list card (the drawing's `m-banner`); the limited-data chip sits in the name cell after the fund house line and the tooltip is anchored to the row, dark background, 8 px radius, 200 px wide at most, and flips to stay on screen (X1-21 builds that behaviour; this card only mounts it); the empty block is centred inside the list card with the button under the hint. Read the exact boxes below.

### S8 state 2: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 300 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h300 | 16 | 42 | 1408 | 300 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 33 | 97 | 1374 | 64 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-banner | 33 | 59 | 1374 | 28 | 10px 600 | rgb(180, 83, 9) | rgb(254, 243, 226) | 12px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 49 | 111 | 1342 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 348 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |

### S8 state 5: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 300 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h300 | 16 | 42 | 1408 | 300 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 33 | 59 | 1374 | 117 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-fund | 49 | 73 | 1342 | 29 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 348 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-warn | 201 | 79 | 72 | 17 | 9.5px 700 | rgb(180, 83, 9) | rgb(254, 243, 226) | 99px |

### S8 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 300 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h300 | 16 | 42 | 1408 | 300 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 33 | 59 | 1374 | 147 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 49 | 73 | 1342 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 348 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-btn ol | 265 | 151 | 80 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |

## 9. Accessibility and keyboard

Every control is a real button or link with a visible label or `aria-label`; focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. A region whose data is `unavailable` renders its state component, never an empty box. The stale notice is `role="status"` (from X1-21); the chip is focusable and opens its tooltip on focus and hover and closes it on Esc (from X1-21; `aria-describedby` points at the tooltip); `Reset filters` is a real button; when it is pressed focus moves to the first filter control of the page (the parent supplies it through `onReset`; this component does not move focus itself).

## 10. Red tests and fixtures

Red tests (Codex, handoff H2-RT2, branch `batch/x2-rt2`, under `frontend/src/features/explore/`): `components/ListStaleNotice.test.tsx`, `components/RowLimitedData.test.tsx`, `components/EmptyFilterResult.test.tsx`, and the `states.emptyFilter*`, `states.resetFilters` and `states.fundsSuffix` checks of `exploreCopy.test.ts`. Prop contracts (read-only): `components/ListStaleNotice.props.ts`, `components/RowLimitedData.props.ts`, `components/EmptyFilterResult.props.ts`. Fixtures: inline envelopes and `data_flags` lists; no new fixture file. The wrapper tests render X1-21's `StaleNotice` and `LimitedDataTip` side by side and require identical text, so wrap them, never restyle them.

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/explore/components/ListStaleNotice.tsx`, `RowLimitedData.tsx`, `EmptyFilterResult.tsx`. Allowed: only the files named in this section. Forbidden: everything else, in particular `backend/**`, `frontend/src/shell/**` (Claude flips the route live after review and, in the integration step X2-22, mounts the pieces that live inside other cards' files), `frontend/src/features/individual-fund/**` (read it, import from it, never edit it), `exploreCopy.ts`, `types.ts`, `api.ts`, `exploreFormat.ts`, `useExploreSection.ts` and the other Codex foundation files (read-only: a string, type, api method or helper you need and cannot find is reported, not added), the components of X2-14 (`SortableTable`, `Pagination`, `FilterChips`: import them, never edit them), the red-test files and the `*.props.ts` contracts, and any existing screen. A file you need outside the list is reported, not edited. Also forbidden: `StaleNotice.tsx`, `LimitedDataTip.tsx`, `SectionUnavailable.tsx`, `FundTooNewNote.tsx` and `EmptyState.tsx` (import only), and any list or table file.

## 12. Commands

Only `wave-fe-check.sh ag-explore-x2-liststates test src/features/explore`, `types`, `lint src/features/explore`, and `build` at the end. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X2-21
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x2-liststates (branch ag/x2-liststates). Read this packet top to bottom, then the red tests listed in section 10. Show the tests failing, build only the allowed files until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. Build only the regions named in section 3; the mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only. Money is never added on the client. Mobile is not touched.
```

## Appendix A. Reference markup (verbatim, light)

### S8 state 2

```html
<div class="m-wrap"><div class="m-app h300"><div class="m-banner">Prices as of 4 Nov 2026. Today&rsquo;s update has not arrived yet.<span style="text-decoration:underline">Why?</span></div><div class="m-card"><div class="m-ch"><h3>Flexi Cap funds</h3></div><p class="m-note">Lists stay usable. Every figure keeps its own &ldquo;as of&rdquo; date.</p></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p></div><div>
```

### S8 state 5

```html
<div class="m-wrap"><div class="m-app h300"><div class="m-card"><div class="m-fund"><i class="lg " style="background:#C1272D">SU</i><span><b>Summit Flexi Cap Fund</b><small>Summit Mutual Fund</small></span> <span class="m-warn">Limited data</span></div><div style="margin:8px 0 0 28px;background:#2A2A2A;color:#fff;border-radius:8px;padding:6px 9px;font-size:9.5px;max-width:200px">Expense ratio not available. Manager details not available yet. Holdings as of 31 Aug.</div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p></div><div>
```

### S8 state 1

```html
<div class="m-wrap"><div class="m-app h300"><div class="m-card"><div class="m-ch"><h3>0 funds match</h3></div><div style="text-align:center;padding:14px 8px"><b>No funds match these filters.</b><p class="m-note" style="margin-top:4px">Loosen cost or size, or reset the filters.</p><p style="margin-top:8px"><span class="m-btn ol">Reset filters</span></p></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p></div><div>
```
