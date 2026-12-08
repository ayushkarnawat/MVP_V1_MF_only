# Antigravity packet X3-9b (compare rows): the two Compare rows `Top 10 weight` and `Manager, since` (S6 rows 8 and 9)

**READY** (8 Dec 2026). The red tests are merged on `batch/x4` (H3-RT3, Codex commit `159c513b`, merged into `batch/x3` as `5ceb1c4a` and into `batch/x4` as `298dcb05`); the backend card X3-2b (`top10_weight`, `manager_name`, `manager_since` on the compare answer) and the X3-9 compare page are merged there; the three copy keys `rowTop10`, `rowManager`, `managerNotAvailable` exist in `exploreCompareCopy`; `CompareFund` in `types.ts` already carries the three fields and `compareSchema` already checks them. Every decision is made (section 6); nothing is open. This is the small follow-up that X3-9's owner decision 1 promised: "after X3-2b merges a small follow-up (red tests first) un-hides them, with `Not available yet` for a missing manager". **Naming:** the file is named X3-9b by the orchestrator; it is the follow-up card the H3-RT3 handoff calls "X3-9b", not the plan's Claude integration gate X3-9b.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x3-comparerows`. Branch: `ag/x3-comparerows`. New folder and project. Cut from `batch/x4` (the red tests, the copy keys, the types and the built `CompareTable.tsx` are all there).

## 1. Status and parent
Parent packet: X3-9 `Docs/orchestration/2026-12-07-explore-x3-9-compare-packet.md` (section 3 "Hidden regions", section 4 "Left out on purpose": `Top 10 weight`, `Manager, since` and `Not available yet`; section 6 owner decision 1). Red tests: handoff H3-RT3 `Docs/orchestration/2026-12-08-explore-h3-rt3-compare-rows-tests-handoff.md` (its "Decisions already made" 1 to 9 are the rules of this card; section 6 repeats them). Backend: X3-2b, `backend/app/services/explore/compare.py` (`top10_weight`, the manager pick), golden `backend/tests/golden/explore/compare.json`. Test id prefix `ex-compare-`. Program rules: `Docs/orchestration/2026-12-07-explore-common-rules.md`.

**This card builds two table rows inside the existing `components/CompareTable.tsx` and nothing else.** The page, the add box, the tray strip, the toggle, the footnote and every other row are built (X3-9) and stay exactly as they are.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report. **The two rows are drawn in S6, not S23** (S23 is the tray strip, the watchlist, the report and the assistant; it draws no compare row: `packet_ref.py S23 1` has no `Top 10 weight` and no `Manager`). Use S6:

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S6 | 1 | `Docs/orchestration/explore-mockups/S6/01-three-funds.html` | `Docs/orchestration/explore-mockups/S6/01-three-funds.png` | `Docs/orchestration/explore-mockups/S6/01-three-funds.tree.json` |

Text dump: `python3 Docs/orchestration/explore-mockups/packet_ref.py S6 1` (run from `wt/docs`). The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet. Route: `/explore/compare` (unchanged). Themes: the mockup is light; dark is correct when every colour is a live token with a dark value. The shell is the existing one and is not rebuilt.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY: **S6 state 1, table rows 8 and 9:** between `Fund size` and `Overlap with each other`, the row `Top 10 weight` (one whole percent per fund: `46%`, `52%`, `41%` in the drawing) and the row `Manager, since` (`<manager name>, <year>` per fund, or `Not available yet`: `Example Manager, 2019`, `Not available yet`, `Demo Manager, 2021` in the drawing). Both rows are plain rows like `Fund size`: **not tinted** (only the two overlap rows are the drawing's `hl` rows), one cell per fund, the cell centred like the other figure cells.

Excerpt of the S6 strings, in order (full list in the X3-9 packet, section 3):

```text
Fund size
₹98,120 Cr
₹67,210 Cr
₹41,880 Cr
Top 10 weight
46%
52%
41%
Manager, since
Example Manager, 2019
Not available yet
Demo Manager, 2021
Overlap with each other
Meridian–Harbor 31% · Meridian–Cedar 22% · Harbor–Cedar 38%
```

Elements of the two rows (from the tree): each is a `tr` with a label `td` and three `td.c` (centred), exactly the shape of the `Fund size` row above them. In the built table the label cell is `th scope="row"` (X3-9 section 9); keep that.

**Hidden regions (unchanged from X3-9, never built):** from S23 `Watchlist and report`, `★ In your watchlist`, `↓ Download PDF report`, `Month: Oct 2026`, `Ask about this fund`, the sample question and answer, the numbered notes. The tests still assert `Download PDF report`, `Month`, `Ask about this fund`, `Watchlist and report` absent.

**Named differences, decided (not a conflict, do not stop on them):**
1. *The reason line under a missing Top 10 weight.* The drawing has no missing value. H3-RT3 decision 3: when `top10_weight` is null **and** the same fund's `holdings_as_of` is null, the cell is `—` with the existing `portfolioNoDisclosure` ("No holdings published") on a small line under it, built like the portfolio row's dash-plus-reason cell; when `holdings_as_of` is not null the cell is the dash alone. The tests pin both.
2. *The manager names and figures* in the drawing are illustrative; they come from the API (the golden reads `Example Manager A, 2019`, `Example Manager C`, `Not available yet`; Top 10 `100%`, `100%`, `— No holdings published`).

## 4. Every string, verbatim

All strings by key from `exploreCompareCopy` in `exploreCopy.ts` (read-only for you; the keys already exist, added and pinned by H3-RT3):

| Key | Text | Source |
|---|---|---|
| `rowTop10` | `Top 10 weight` | mockup S6 |
| `rowManager` | `Manager, since` | mockup S6 |
| `managerNotAvailable` | `Not available yet` | mockup S6 |
| `portfolioNoDisclosure` (reused) | `No holdings published` | existing, X3-9 |

**Strings flagged NEW:** none. No other string is written; the comma and space between the manager name and the year are punctuation joined in code (`, `), as the mockup shows. Names, percents and years come from the API.

**Left out on purpose:** every S23 string except the strip's (as in X3-9), and every string of the shell. `Not available yet` is **no longer** left out: it is built in this card.

## 5. DOM, test ids, buttons, roles

**File:** `frontend/src/features/explore/components/CompareTable.tsx` (named export `CompareTable`, props exactly `CompareTableProps` from `components/CompareTable.props.ts`, unchanged: the data already carries the fields). Add two `<tr>` between the `ex-compare-row-size` row and the `data.rows.length >= 2 &&` pairs row.

**Row order after this card** (the `tbody` rows, test E1 and N1): `plan`, `returns`, `bar`, `volatility`, `drawdown`, `cost`, `size`, **`top10`**, **`manager`**, `pairs` (only with two or more funds), `portfolio`, `held`. Both new rows are drawn for one, two and three funds.

| Row (test id) | Label cell | Cell for fund `f` (one `td` per fund, in `data.rows` order, never sorted) |
|---|---|---|
| `ex-compare-row-top10` | `<th scope="row">` with `copy.rowTop10`, the same `rowHeaderStyle` as the other rows | `f.top10_weight` not null: `formatPercent(f.top10_weight, { digits: 0 })` and nothing else (`"100.000000"` gives `100%`, `"46.5"` gives `47%`, a real `"0.000000"` gives `0%`, never a dash). Null with `f.holdings_as_of` null: `<span>—</span>`, a `" "` text node, then `<small>` with `copy.portfolioNoDisclosure` styled exactly like the portfolio row's reason `<small>` (block, caption size, `--ui-text-muted`), so the cell's text with whitespace collapsed is `— No holdings published`. Null with `f.holdings_as_of` not null: the text `—` alone (the cell's `textContent` is exactly `—`; no sentence is invented). Never `0` or `0%` for null. |
| `ex-compare-row-manager` | `<th scope="row">` with `copy.rowManager` | `f.manager_name` null: `copy.managerNotAvailable`, whatever `manager_since` holds. Name with `manager_since` null: the name alone (no comma). Name with a date: `` `${f.manager_name}, ${f.manager_since.slice(0, 4)}` ``. The year is the **first four characters of the ISO string**: never `new Date`, `formatDate`, `Number` or `parseInt` (`"2020-01-01"` must read `2020` in every timezone; the tests use the first and last day of a year to prove it). The cell's `textContent` is exactly that string (no extra spaces, no wrapper text). |

Both rows: `<tr data-testid="ex-compare-row-...">`, no row background (not tinted), figure cells use the existing `cellStyle` (the centred figure cell). `key={fund.scheme_id}` on each `td` like the other rows. No new test id, no new prop, no new component, no new helper file; if you want a helper (`top10Cell`, `managerText`) it is a private function inside `CompareTable.tsx`.

**`FundComparePage.tsx`:** no change expected. It already passes the whole answer to `CompareTable`; the page test P2 is satisfied by the table change. Edit it only if a test proves it must, and report why.

**API contract (unchanged, read-only):** each compare row has `top10_weight: string | null` (percent points, six decimals, `"100.000000"` is 100%; null when the latest holdings file has no equity lines or there is no file), `manager_name: string | null`, `manager_since: string | null` (ISO date; a name can have a null date). A field the packet names that is missing from `types.ts`: stop and report.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| three funds | `fixtures/compare.json` (golden) | Top 10: `100%`, `100%`, `—` + `No holdings published`; Manager: `Example Manager A, 2019`, `Example Manager C`, `Not available yet` | S6 |
| two funds | `fixtures/compare_two.json` | two cells per row; the pairs row follows `manager` | S6 |
| one fund | `fixtures/compare_one.json` | one cell per row; `portfolio` follows `manager` (no pairs row) | none |
| overlap fixture | `fixtures/compare_overlap.json` | rows present, same order | S6 |
| rounding | `top10_weight` `"46.4"` / `"46.5"` | `46%` / `47%` (through `formatPercent`) | S6 |
| true zero | `top10_weight` `"0.000000"` | `0%`, not `—` | none |
| no equity lines | `top10_weight` null, `holdings_as_of` `"2026-10-31"` | `—` alone | none |
| no holdings file | `top10_weight` null, `holdings_as_of` null | `—` and `No holdings published` | none |
| manager, no date | name, `manager_since` null | the name alone | S6 |
| manager year | `manager_since` `"2019-04-01"`, `"2020-01-01"`, `"2019-12-31"` | `, 2019` / `, 2020` / `, 2019` | S6 |
| no manager | `manager_name` null (with or without a date) | `Not available yet` | S6 |
| reversed rows | `rows` reversed | cells follow the API order | none |

**Decisions (made; nothing is open for this card):**
1. Labels and placement exactly as S6: `Top 10 weight`, `Manager, since`, after `Fund size`, before `Overlap with each other` (H3-RT3 decision 1; X3-9 owner decision 1).
2. Top 10 cell: `formatPercent(value, { digits: 0 })`, no float maths, no rounding of your own (H3-RT3 decision 2).
3. Top 10 null: dash, plus `portfolioNoDisclosure` only when `holdings_as_of` is also null (H3-RT3 decision 3; section 3 named difference 1).
4. Manager: name plus `, ` plus the ISO string's first four characters; name alone without a date; `managerNotAvailable` without a name (H3-RT3 decision 4).
5. API order kept (H3-RT3 decision 6); `CompareTableProps` unchanged (decision 7); the page unchanged and still never touches the tray (decision 8); S23 stays out (decision 9).

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md`. The two rows reuse the existing `rowHeaderStyle`, `cellStyle` and the portfolio row's reason `<small>` style already in `CompareTable.tsx` (all tokens: `--type-caption-size`, `--ui-text-muted`, and the table's existing tokens). No new colour, size, radius or spacing; hex only in token CSS. A value with no token is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

The two rows are ordinary 25 px table rows in the same card, same column widths as every other row, figure cells centred, label left-aligned, no tint. Boxes of S6 state 1 (from the X3-9 packet's measured table; the first fund column):

| row | class | x | y | w | h | font | colour | background |
|---|---|---|---|---|---|---|---|---|
| Fund size | c | 477 | 411 | 326 | 25 | 10px 400 | rgb(17, 17, 17) | none |
| **Top 10 weight** | c | 477 | 436 | 326 | 25 | 10px 400 | rgb(17, 17, 17) | none |
| **Manager, since** | c | 477 | 461 | 326 | 25 | 10px 400 | rgb(17, 17, 17) | none |
| Overlap with each other | hl / c (colspan 3) | 477 | 486 | 914 | 25 | 10px 400 | rgb(17, 17, 17) | rgb(234, 251, 240) (`--pos-bg`) |

The dash-plus-reason Top 10 cell may grow taller than 25 px (the reason is a block line), exactly as the portfolio row's cells do; that is expected. A long manager name wraps inside its cell; never truncate it.

## 9. Accessibility and keyboard

The label cells are `th scope="row"` (the tests find them with `getByRole("rowheader", { name })`); the figure cells are `td` (`role="cell"`). Nothing new is focusable. Colour is never the only signal (the reason is text). The table stays a real `table` inside the existing horizontally scrollable wrapper.

## 10. Red tests and fixtures

Red tests (Codex, handoff **H3-RT3** `Docs/orchestration/2026-12-08-explore-h3-rt3-compare-rows-tests-handoff.md`; merged on `batch/x4`, commit `159c513b`, merge `298dcb05`), all under `frontend/src/features/explore/`. **Red today, green after this card** (names verbatim):

`components/CompareTable.test.tsx`
- **E1** `renders three fund columns and the exact row order from the API` (the rowheader list now includes `rowTop10`, `rowManager` after `rowSize`).
- **N1** `draws the Top 10 weight and Manager rows between Fund size and the overlap rows for every fixture` (`it.each` over golden, two, one, overlap: four cases).
- **N2** `shows the Top 10 weight as a whole percent of the given string`.
- **N3** `shows a dash, never a zero, when Top 10 weight is missing`.
- **N4** `shows the manager name with the start year, the name alone, or Not available yet`.
- **N5** `takes the manager year from the date text without a Date object` (`it.each`: `2019-04-01`, `2020-01-01`, `2019-12-31`).
- **N6** `shows Not available yet when there is no manager even if a start date exists`.
- **N7** `keeps the API order in the Top 10 and Manager rows`.

`FundComparePage.test.tsx`
- **P2** `shows the Top 10 weight and Manager rows with the values of the answer`.

**Guards, green before and after (must stay green):** E2 `omits every S23 region except the strip` (CompareTable, `it.each` over four fixtures); P1 `shows three funds the shared header pair entries and portfolio reasons` (page); F1 `the compare fixtures carry the two new fields on every row` (`fixtures/compareVariants.test.ts`, proves the golden shape the row tests rely on); C1, the `exploreCompareCopy` pin in `exploreCopy.test.ts`; every other X3-9 test in the two files.

Fixtures (read-only, byte copies of the backend golden or schema-checked variants): `fixtures/compare.json`, `compare_two.json`, `compare_one.json`, `compare_overlap.json`, `categories.json`. The tests build every other case with `structuredClone` and pass it through `compareSchema.check`.

## 11. Allowed and forbidden files

Allowed to edit: `frontend/src/features/explore/components/CompareTable.tsx`. Allowed **only if a red test cannot pass otherwise** (report the test and the reason): `frontend/src/features/explore/FundComparePage.tsx`. Nothing else.

Forbidden: every test file (`components/CompareTable.test.tsx`, `FundComparePage.test.tsx`, `fixtures/compareVariants.test.ts`, `exploreCopy.test.ts`, and every other `*.test.*`), every `*.props.ts` contract (`components/CompareTable.props.ts`, `FundComparePage.props.ts`, all others), every fixture, `exploreCopy.ts`, `types.ts`, `api.ts`, `exploreFormat.ts` (no shared helper is added there; the year slice and the cell logic stay private inside `CompareTable.tsx`), `components/SortableTable.tsx`, `frontend/src/shell/**`, `frontend/src/lib/**`, `components/CompareAddFund.tsx`, `CompareTray.tsx`, `CompareToggle.tsx`, `useCompareTray.ts`, `compareIds.ts`, `frontend/src/features/individual-fund/**`, `frontend/src/features/mutual-funds/**`, `backend/**`. A file you need outside the list is reported, not edited.

## 12. Commands

Only these (run from the Ubuntu shell, `wave-fe-check.sh` in `wt/docs/Docs/orchestration/`; the lane name `ag-explore-x3-comparerows` resolves through the existing `ag-explore-*` rule):
- `wave-fe-check.sh ag-explore-x3-comparerows test src/features/explore/components/CompareTable.test.tsx src/features/explore/FundComparePage.test.tsx` (first to show E1, N1 to N7 and P2 failing, then green; every other test in the two files green throughout),
- `wave-fe-check.sh ag-explore-x3-comparerows test src/features/explore/fixtures/compareVariants.test.ts src/features/explore/exploreCopy.test.ts` (green before and after),
- `wave-fe-check.sh ag-explore-x3-comparerows types`, `lint src/features/explore`, and `build` at the end.
No other command; no full suite run.

## 13. Report block

```
ANTIGRAVITY REPORT: X3-9b (compare rows)
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x3-comparerows (branch ag/x3-comparerows, cut from batch/x4). Read this packet top to bottom (Docs/orchestration/2026-12-08-explore-x3-12-compare-rows-packet.md), then the red tests listed in section 10 (they are already on your branch; never edit them, any *.props.ts file, exploreCopy.ts, types.ts, api.ts, exploreFormat.ts or SortableTable). Show the tests failing, then add only the two rows Top 10 weight and Manager, since to components/CompareTable.tsx (FundComparePage.tsx only if a test proves it must) until they pass; run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. The rows are drawn in mockup S6 (rows 8 and 9); the mockup wins over every sentence in the packet; if it and a decision disagree, or a field or string is missing, stop and report. No literal colours, sizes, radii or spacing: tokens only. Every visible string comes from exploreCompareCopy by key. Decimals stay strings: the Top 10 figure goes through formatPercent, the manager year is the first four characters of the ISO date, never a Date, Number or float. Mobile is not touched.
```

## Appendix A. Reference markup (verbatim, light)

### S6 state 1

The two rows, verbatim from the drawing (with the `Fund size` row before and the first overlap row after, for placement):

```html
<tr><td>Fund size</td><td class="c">&#8377;98,120 Cr</td><td class="c">&#8377;67,210 Cr</td><td class="c">&#8377;41,880 Cr</td></tr><tr><td>Top 10 weight</td><td class="c">46%</td><td class="c">52%</td><td class="c">41%</td></tr><tr><td>Manager, since</td><td class="c">Example Manager, 2019</td><td class="c">Not available yet</td><td class="c">Demo Manager, 2021</td></tr><tr class="hl"><td>Overlap with each other</td><td class="c" colspan="3">Meridian&ndash;Harbor 31% &middot; Meridian&ndash;Cedar 22% &middot; Harbor&ndash;Cedar 38%</td></tr>
```

The whole page, verbatim:

```html
<div class="m-wrap"><div class="m-app h600"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-hd"><div><h1>Compare funds</h1><p>Up to three funds, side by side. The funds are in the address, so you can share it.</p></div><span class="m-btn ol">+ Add a fund</span></div><div class="m-card nw"><div class="m-tw"><table class="m-t" style="min-width:420px"><tr><th></th><th class="c"><div style="display:flex;flex-direction:column;align-items:center;gap:3px"><i class="lg " style="background:#2563EB">ME</i><b style="font-size:10px">Meridian Flexi Cap Fund</b><small style="color:var(--a-mut);font-weight:500">Meridian Mutual Fund</small><span class="m-note">&times; remove</span></div></th><th class="c"><div style="display:flex;flex-direction:column;align-items:center;gap:3px"><i class="lg " style="background:#D97706">HA</i><b style="font-size:10px">Harbor Flexi Cap Fund</b><small style="color:var(--a-mut);font-weight:500">Harbor Mutual Fund</small><span class="m-note">&times; remove</span></div></th><th class="c"><div style="display:flex;flex-direction:column;align-items:center;gap:3px"><i class="lg " style="background:#0D9488">CE</i><b style="font-size:10px">Cedar Flexi Cap Fund</b><small style="color:var(--a-mut);font-weight:500">Cedar Mutual Fund</small><span class="m-note">&times; remove</span></div></th></tr><tr><td>Plan, category</td><td class="c">Direct, Flexi Cap</td><td class="c">Direct, Flexi Cap</td><td class="c">Direct, Flexi Cap</td></tr><tr><td>1Y / 3Y / 5Y</td><td class="c">21.4 / 22.1 / 24.0%</td><td class="c">18.9 / 20.4 / 22.3%</td><td class="c">17.5 / 19.8 / 21.0%</td></tr><tr><td>3Y return</td><td><div class="m-bar"><i style="width:88%"></i></div></td><td><div class="m-bar"><i style="width:81%"></i></div></td><td><div class="m-bar"><i style="width:79%"></i></div></td></tr><tr><td>Volatility, 3Y</td><td class="c">13.1%</td><td class="c">14.8%</td><td class="c">15.2%</td></tr><tr><td>Max drawdown, 3Y</td><td class="c">&minus;14.2%</td><td class="c">&minus;18.0%</td><td class="c">&minus;19.1%</td></tr><tr><td>Expense ratio</td><td class="c">0.63%</td><td class="c">0.77%</td><td class="c">0.71%</td></tr><tr><td>Fund size</td><td class="c">&#8377;98,120 Cr</td><td class="c">&#8377;67,210 Cr</td><td class="c">&#8377;41,880 Cr</td></tr><tr><td>Top 10 weight</td><td class="c">46%</td><td class="c">52%</td><td class="c">41%</td></tr><tr><td>Manager, since</td><td class="c">Example Manager, 2019</td><td class="c">Not available yet</td><td class="c">Demo Manager, 2021</td></tr><tr class="hl"><td>Overlap with each other</td><td class="c" colspan="3">Meridian&ndash;Harbor 31% &middot; Meridian&ndash;Cedar 22% &middot; Harbor&ndash;Cedar 38%</td></tr><tr class="hl"><td>Overlap with your portfolio</td><td class="c">18%</td><td class="c">41%</td><td class="c">12%</td></tr><tr><td>You hold</td><td class="c"><span class="m-fchip">Yes</span></td><td class="c">No</td><td class="c">No</td></tr></table></div><p class="m-note" style="margin-top:6px">Direct plans, to 6 Nov 2026. Past performance may not be indicative of future results. Overlap is by stock, from holdings files as of 30 Sep and 31 Oct 2026.</p></div><i class="mn">1</i></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo instead of these initials; the logos cannot be used in this document.</p>
<ol class="steps"><li><i class="mn">1</i><span><b>The rows that matter to Q1.</b> Overlap between the chosen funds, overlap with the family&rsquo;s portfolio, and whether the family holds each one. The last two need phase 2.</span></li></ol>
```
