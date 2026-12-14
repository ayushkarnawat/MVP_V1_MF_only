# Antigravity packet H4-17b (glance tiles): the four missing "Fund at a glance" tiles and the NAV-price note (S25)

> Precondition met: the six NEW strings were approved by the owner on 8 Dec (decisions.md item 15). The TODO(copy) comment in exploreCopy.ts is stale; leave it, Claude removes it at merge.

**READY** (8 Dec 2026). The red tests, the backend `glance` field, the types, the fixtures and the copy are on `batch/h4-17` (H4-17, Codex, reviewed and committed by Claude as `8cb8adbe`). `OverviewResult` in `types.ts` already carries `glance: OverviewGlance` and `overviewSchema` already checks it; `exploreGlanceCopy` exists in `exploreCopy.ts`; `FundFactsBand.props.ts` already declares the optional `glance` prop. Every decision is made (section 6); nothing is open for this card. **One precondition, Claude's, not yours:** the six NEW strings (section 4) need the owner's approval before this packet is pasted (handoff H4-17, "Before dispatch" step (e)); `exploreCopy.ts` still carries their `TODO(copy)` line, and you never edit it either way. **Naming:** H4-17 is the Codex card (backend plus red tests); this file is its Antigravity follow-up, H4-17b.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-h417`. Branch: `ag/h4-17`. New folder and project. Cloned by Claude from the lane `C:\Users\Dell\lanes\unifolio-explore-h4-17`, branch `batch/h4-17` at `8cb8adbe` (the red tests, the props contract, the fixtures, the copy keys and the types are all there), before this packet is pasted.

## 1. Status and parent
Parent: owner decision 14 of 8 Dec (`decisions.md`, "8 Dec 2026, evening (owner: recommendations accepted for all)", item 14: build the four missing Fund at a glance tiles, Category rank behind the rank switch, Riskometer, Min SIP, benchmark "beats it by", plus the NAV-price note). Red tests and backend: handoff H4-17 `Docs/orchestration/2026-12-08-explore-h4-17-glance-tiles-handoff.md` (its "Decisions already made" are the rules of this card; section 6 repeats them). Backend: `backend/app/services/explore/glance.py` (read-only), golden `backend/tests/golden/explore/overview.json` (its `glance` value). The built band: X4-16 `Docs/orchestration/2026-12-08-explore-x4-16-overview-packet.md`. Test id prefix `ex-fund-`. Program rules: `Docs/orchestration/2026-12-07-explore-common-rules.md`.

**This card adds four tiles and one note inside the existing `components/FundFactsBand.tsx`, adopts its props contract, and passes one prop from `components/OverviewTab.tsx`. Nothing else.** The heading, the five existing tiles (NAV, Fund size, Expense ratio, 3 year return, 52W high / low), the too-new note and the whole Overview layout stay exactly as they are.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report. The tiles and the note are drawn in S25 state 1:

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S25 | 1 | `Docs/orchestration/explore-mockups/S25/01-overview-layered-instead-of-switched.html` | `Docs/orchestration/explore-mockups/S25/01-overview-layered-instead-of-switched.png` | `Docs/orchestration/explore-mockups/S25/01-overview-layered-instead-of-switched.tree.json` |

Text dump: `python3 Docs/orchestration/explore-mockups/packet_ref.py S25 1` (run from `wt/docs`). The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet. Route: `/explore/funds/:schemeId` (Overview tab, unchanged). Themes: the mockup is light; dark is correct when every colour is a live token with a dark value. The shell is the existing one and is not rebuilt.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY, inside the "Fund at a glance" card of S25 state 1:
1. **The NAV-price note**, a tinted caption line between the card heading row (`Fund at a glance` / the as-of date) and the tile grid: `ⓘ A NAV of ₹84 isn’t cheaper or dearer than one of ₹840: it is just the price of one unit. Compare returns, not NAVs.`
2. **Four new tiles**, slotted into the existing tile grid in S25's order with the existing tiles kept: `nav`, `size`, `cost`, **`rank`**, `return3y`, **`riskometer`**, `range`, **`min_sip`**, **`benchmark`**. Each new tile has the same shape as the existing ones: a caption label, a value, and (when there is one) a caption sub-line.

Excerpt of the S25 strings this card builds, in order:

```text
ⓘ A NAV of ₹84 isn’t cheaper or dearer than one of ₹840: it is just the price of one unit. Compare returns, not NAVs.
Category rank
1 of 44
3Y return
Riskometer
Very High
Oct 2026
Min SIP
₹100
Lumpsum ₹500
Benchmark
Nifty 500 TRI
beats it by 3.1% (3Y)
```

Elements (from the tree): the note is `p.m-note.nw` (caption, muted, `--a-card` background, `6px 8px` padding, `8px` radius); each tile is `div.m-tile` with `small` (label), `b` (value), `small` (sub). In the built band a tile is the existing tile `div` with three `span`s; keep that.

**Hidden regions (S25 draws them, this card never builds them):** the NAV moved into the heading (`₹84.21`, `▲ 0.84% today`, `NAV i`), `In simple words.` and its paragraph, the size tile's `Oct 2026` sub-line, the expense tile's `Direct plan` sub-line, the range tile's `5% below high` sub-line, the calculator tile (`₹5,000 a month since launch`, `₹22.6 L`, `invested ₹8.3 L · open calculator`), and everything outside the glance card (report card, fit, what changed: built by X4-16).

**Named differences, decided (not a conflict, do not stop on them):**
1. *The benchmark name.* S25 draws `Nifty 500 TRI`; the tile shows the API's `label` (`BENCHMARK_LABELS`, decision 8: the official index name we hold), which is `Nifty 500` in the fixture.
2. *The NAV figures in the note.* S25's `₹84` and `₹840` are placeholders filled from `facts.nav`: `formatRupees` rounds to whole rupees, so `"84.2100"` reads `₹84` and ten times it reads `₹840`.
3. *The grid.* S25 draws eight tiles (with the calculator tile and without NAV, 52W in its own place); the built band keeps its existing grid classes (`grid-cols-2 sm:grid-cols-3 lg:grid-cols-5`) and its existing tile style, so nine tiles wrap as 5 + 4 at desktop. Do not restyle the existing tiles.
4. *The missing states.* S25 draws only the ready state; the dash-plus-reason states, the hidden rank and the generic note come from the tests (section 6).

## 4. Every string, verbatim

All strings by key (`exploreCopy.ts` is read-only for you; every key below exists, `exploreGlanceCopy` is pinned by `exploreCopy.test.ts`):

| Key | Text | Source |
|---|---|---|
| `exploreCopy.fund.rank` (existing) | `Category rank` | mockup S25 |
| `exploreCopy.fund.riskometer` (existing) | `Riskometer` | mockup S25 |
| `exploreCopy.fund.minimumSip` (existing) | `Min SIP` | mockup S25 |
| `exploreGlanceCopy.rankValue` | `{rank} of {peers}` | mockup S25 |
| `exploreGlanceCopy.rankBasis` | `3Y return` | mockup S25 |
| `exploreGlanceCopy.rankReasons.not_ranked` | `Not ranked` | NEW |
| `exploreGlanceCopy.rankReasons.history_under_3_years` | `Needs 3 years of prices` | NEW |
| `exploreGlanceCopy.minSipLumpsum` | `Lumpsum {amount}` | mockup S25 |
| `exploreGlanceCopy.benchmarkLabel` | `Benchmark` | mockup S25 |
| `exploreGlanceCopy.beatsBy` | `beats it by {pct} (3Y)` | mockup S25 |
| `exploreGlanceCopy.trailsBy` | `trails it by {pct} (3Y)` | NEW |
| `exploreGlanceCopy.levelWith` | `level with it (3Y)` | NEW |
| `exploreGlanceCopy.benchmarkReasons.history_under_3_years` | `Needs 3 years of prices` | NEW |
| `explorePerformanceCopy.benchmarkReasons.no_category_benchmark` (existing) | `No benchmark for this category.` | X4 |
| `explorePerformanceCopy.benchmarkReasons.benchmark_history_short` (existing) | `The benchmark's history is too short.` | X4 |
| `explorePerformanceCopy.unavailable.no_prices` (existing) | `No price history for this fund yet.` | X4 |
| `exploreGlanceCopy.navPriceNote` | `A NAV of {nav} isn’t cheaper or dearer than one of {tenTimes}: it is just the price of one unit. Compare returns, not NAVs.` | mockup S25 |
| `exploreGlanceCopy.navPriceNoteGeneric` | `A fund’s NAV isn’t cheap or dear: it is just the price of one unit. Compare returns, not NAVs.` | NEW |

**Strings flagged NEW:** the six marked NEW above (`rankReasons.*`, `trailsBy`, `levelWith`, `benchmarkReasons.history_under_3_years`, `navPriceNoteGeneric`): drafted by Claude, approval is Claude's precondition (header). You add no string. The only literal characters you write are the dash `—` (the existing missing-value dash), the decorative `ⓘ` icon (the mockup's glyph, `aria-hidden`), and the placeholders filled in code (`{rank}`, `{peers}`, `{amount}`, `{pct}`, `{nav}`, `{tenTimes}`). Fill placeholders with a private `fill` helper inside `FundFactsBand.tsx` (`template.replace(/\{(\w+)\}/g, ...)`, as the test does); no shared helper is added.

**Left out on purpose:** every hidden-region string of section 3.

## 5. DOM, test ids, buttons, roles

**Files:** `frontend/src/features/explore/components/FundFactsBand.tsx` (named export `FundFactsBand`) and `components/OverviewTab.tsx` (one prop).

**Adopt the props contract.** Delete the local `FundFactsBandProps` interface in `FundFactsBand.tsx` and `import type { FundFactsBandProps } from "./FundFactsBand.props"` (unchanged: `{ facts: OverviewResult["facts"]; asOf: string; glance?: OverviewGlance }`). Keep the `OverviewFacts` type export. The signature becomes `FundFactsBand({ facts, asOf, glance }: FundFactsBandProps)`. `glance` is optional: without it the band draws only the five existing tiles and the NAV note (T15; the X1 test `FundFactsBand.test.tsx` passes no `glance` and must stay green).

**`OverviewTab.tsx`:** `<FundFactsBand facts={overview.facts} asOf={overview.as_of} glance={overview.glance} />`. That is the only wiring the mount tests M1 and M2 need (`ExploreFundPage` already passes the whole `overview` to `OverviewTab`). No other change to `OverviewTab.tsx`, `OverviewTab.props.ts` or `ExploreFundPage.tsx`; if a mount test proves more is needed, stop and report it.

**Test ids (every tile, old and new):**
- Each tile `div`: `data-testid="ex-fund-tile"` and `data-key="<key>"`, keys in this order: `nav`, `size`, `cost`, `rank`, `return3y`, `riskometer`, `range`, `min_sip`, `benchmark`. A tile absent by the rules below is skipped (not rendered, not an empty `div`).
- Inside a tile: the value `span` gets `data-testid="ex-fund-tile-value"`; the sub-line `span` gets `data-testid="ex-fund-tile-sub"` and is rendered **only** when the sub is non-empty (the existing `{tile.sub && ...}` already does this). The label `span` has no test id; its text is exactly the label key (the tests find it with `getByText`).
- The note: the element with `data-testid="ex-fund-nav-note"` holds **only** the filled sentence (its `textContent` equals the filled template exactly). The `ⓘ` sits in its own `<span aria-hidden="true">ⓘ</span>` **outside** that element, e.g. `<p style={noteStyle}><span aria-hidden="true">ⓘ</span>{" "}<span data-testid="ex-fund-nav-note">{noteText}</span></p>`. The note is inside `ex-fund-facts`, between the heading row and the tile grid.
- **No `data-tone` attribute** anywhere on or inside the benchmark tile (T16). The existing `return3y` tile keeps its colour exactly as now (it uses a style, not `data-tone`; do not add one).

**Formatters:** `formatRupees` and `formatPercent` from `@/lib/format` (the tests import these; `exploreFormat`'s `formatRupees` is the same re-export, so the existing size tile is unchanged), `formatPoints` from `../exploreFormat`, `monthLabel` from `./MonthPicker`. No `Number()`, `parseFloat` or float maths on any new value; decimals stay strings.

**Each new tile (glance present):**

| Tile (`data-key`) | Shown when | Label | Value | Sub-line |
|---|---|---|---|---|
| `rank` | `glance.category_rank` not null (null means the rank switch `explore.rank_visible.fund_page` is off: **no tile at all**, and the band text must not contain `Category rank`) | `exploreCopy.fund.rank` | ready: `fill(rankValue, { rank, peers })` (`1 of 44`); unavailable: `—` | ready: `rankBasis` (`3Y return`); unavailable: `rankReasons[reason]` (`not_ranked` gives `Not ranked`, `history_under_3_years` gives `Needs 3 years of prices`) |
| `riskometer` | always (with glance) | `exploreCopy.fund.riskometer` | `glance.riskometer` as given (`Very High`), or `—` when null | `monthLabel(glance.riskometer_as_of)` (`Oct 2026`) when both `riskometer` and `riskometer_as_of` are not null; otherwise no sub-line |
| `min_sip` | always (with glance) | `exploreCopy.fund.minimumSip` | `formatRupees(min_sip)` (`₹100`), or `—` when null | `fill(minSipLumpsum, { amount: formatRupees(min_lumpsum) })` (`Lumpsum ₹500`) when `min_lumpsum` is not null; otherwise no sub-line (whatever `min_sip` holds) |
| `benchmark` | always (with glance) | `exploreGlanceCopy.benchmarkLabel` | ready: `benchmark.label` (`Nifty 500`); unavailable: `—` | ready: see the direction rule below; unavailable: the reason line below |

**Benchmark direction rule (ready).** Let `p = formatPoints(difference_pts, { digits: 1 })` (signed by default). `p` starts with `+`: `fill(beatsBy, { pct: formatPercent(difference_pts, { digits: 1 }) })` (`beats it by 3.1% (3Y)`). `p` starts with `-`: `fill(trailsBy, { pct: formatPercent(difference_pts without its leading "-", { digits: 1 }) })` (`"-1.2000"` gives `trails it by 1.2% (3Y)`: the sign moves into the verb, strip it with a string slice, never `Math.abs`). Otherwise (rounds to zero, e.g. `"0.0400"`): `levelWith`. Direction is carried by the verb only: no colour, no tone, no arrow.

**Benchmark reasons (unavailable).** `no_category_benchmark`: `explorePerformanceCopy.benchmarkReasons.no_category_benchmark`; `benchmark_history_short`: `explorePerformanceCopy.benchmarkReasons.benchmark_history_short`; `history_under_3_years`: `exploreGlanceCopy.benchmarkReasons.history_under_3_years`; `no_prices`: `explorePerformanceCopy.unavailable.no_prices`.

**The NAV note (always, with or without glance).** `whole = formatRupees(facts.nav)`. If `facts.nav` is null or `whole` is `₹0` (any NAV under ₹0.50, e.g. `"0.4000"`) or `—`: `navPriceNoteGeneric`. Otherwise `fill(navPriceNote, { nav: whole, tenTimes })` where `tenTimes` is **string arithmetic**: take the digits of `whole` (drop `₹` and the grouping commas), append `"0"`, and format that again with `formatRupees` (`"84.2100"`: `₹84`, digits `84`, `"840"`, `₹840`; `"8421.5"`: `₹8,422`, `84220`, `₹84,220`). Never `Number()`, never `* 10`. Write a one-line comment saying so above the builder.

No new test id beyond these, no new prop, no new component file, no new helper file; private helpers (`fill`, `rankTile`, `benchmarkSub`, `navNote`) live inside `FundFactsBand.tsx`. Nothing new is focusable; no button.

**API contract (unchanged, read-only):** `OverviewGlance` in `types.ts` (`category_rank: GlanceRank | GlanceRankUnavailable | null`, `riskometer: RiskometerWord | null`, `riskometer_as_of: string | null`, `min_sip: string | null`, `min_lumpsum: string | null`, `benchmark: GlanceBenchmark | GlanceBenchmarkUnavailable`). A field the packet names that is missing from `types.ts`: stop and report.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| ready, order | `fixtures/overview_glance_ready.json` | nine tiles in the order of section 5 | S25 |
| rank ready | fixture (`1` of `44`) | `Category rank` / `1 of 44` / `3Y return` | S25 |
| rank switch off | `category_rank: null` (also the golden `overview.json`) | no `rank` tile; no `Category rank` anywhere in the band | none |
| rank unavailable | `not_ranked`, `history_under_3_years` | `—` / `Not ranked` or `Needs 3 years of prices` | none |
| riskometer | fixture (`Very High`, `2026-10-31`) | `Riskometer` / `Very High` / `Oct 2026` | S25 |
| riskometer missing | both null | `—`, no sub-line | none |
| min SIP | fixture (`100.00`, `500.00`) | `Min SIP` / `₹100` / `Lumpsum ₹500` | S25 |
| min SIP missing | `min_sip` null, `min_lumpsum` null | `—`, no sub-line | none |
| lumpsum missing | `min_sip` `100.00`, `min_lumpsum` null | `₹100`, no sub-line | none |
| benchmark ahead | fixture (difference `3.1000`) | `Benchmark` / `Nifty 500` / `beats it by 3.1% (3Y)` | S25 |
| benchmark behind | difference `-1.2000` | `trails it by 1.2% (3Y)` | none |
| benchmark level | difference `0.0400` | `level with it (3Y)` | none |
| benchmark unavailable | the four reasons | `—` / the reason line of section 5 | none |
| golden (mount M2) | `fixtures/overview.json` | no `rank` tile; `benchmark` tile `—` / `No benchmark for this category.`; `riskometer` and `min_sip` tiles `—` | none |
| NAV note | fixture (`84.2100`) | `A NAV of ₹84 isn’t cheaper or dearer than one of ₹840: …`, the `ⓘ` outside the note text | S25 |
| NAV note, small or missing | `nav` `"0.4000"` or null | `navPriceNoteGeneric` | none |
| no glance prop | golden facts, no `glance` | the five existing tiles only, NAV note still shows (`₹20` / `₹200`) | none |

**Decisions (made; nothing is open for this card):**
1. Category rank sits behind the rank switch like every rank: the backend sends `null` when the switch is off and the tile is not drawn (decision 14; H4-17 "Decisions" 1 and 2). The rank shown is the stored 3-year-return rank (`rank_3y` of `rank_3y_total`), not a score; no score appears anywhere (T17).
2. The benchmark is the Explore category benchmark (the same key as rolling stats and the Returns table), labelled with `BENCHMARK_LABELS` (H4-17 "Which benchmark"; section 3 named difference 1).
3. The existing five tiles stay; the new ones slot in S25's order. NAV into the heading, the size/expense/range sub-lines and the calculator tile are not part of this card (H4-17 "The existing tiles stay").
4. Mockup versus payload: the mockup wins on words, the payload on what exists; `formatRupees` rounds to whole rupees (H4-17 "Mockup versus payload").
5. Direction is words, never colour (T16); neutral words only (T18).
6. Decimal strings throughout; no float on any value (CLAUDE.md, H4-17 "No migration").

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md`. The four tiles reuse the existing tile `div` and its three `span` styles in `FundFactsBand.tsx` (`--ui-card`, `--radius-md`, `--space-3`, `--space-1`, `--type-caption-size`, `--type-caption-line-height`, `--ui-text-muted`, `--type-data-large-*`, `--type-display-weight`, `--ui-text`); the value colour is always `--ui-text` for the new tiles (no `--pos-text` / `--neg-text`). The note: `--ui-card` background (`--a-card`), padding `var(--space-2) var(--space-3)` (drawing `6px 8px`, scaled), `--radius-sm` (drawing 8 px), `--type-caption-size`, `--ui-text-muted` (`--a-mut`), `margin: 0` (the existing too-new note's style is the model). No new colour, size, radius or spacing; hex only in token CSS. A value with no token is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

| element | class | x | y | w | h | font | colour | background | radius | padding |
|---|---|---|---|---|---|---|---|---|---|---|
| NAV-price note | `p.m-note.nw` | 191 | 351 | 410 | 39 | 9.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) (`--ui-card`) | 8px | 6px 8px |
| tile grid | `div.m-tiles4` | 175 | 413 | 733 | 166 | 11.5px 400 | rgb(17, 17, 17) | none | 0 | gap 8px |
| one tile (row 1) | `div.m-tile` | 175 | 413 | 98 | 85 | 11.5px 400 | rgb(17, 17, 17) | none | 14px | 8px |
| one tile (row 2) | `div.m-tile` | 175 | 507 | 98 | 73 | 11.5px 400 | rgb(17, 17, 17) | none | 14px | 8px |

The note spans the band's width above the grid, wrapping to two lines at desktop. The new tiles are the same size as the existing ones in the same grid (named difference 3); a long benchmark name or reason wraps inside its tile, never truncated.

## 9. Accessibility and keyboard

The band stays a `section` with `aria-label` `Fund at a glance`. The `ⓘ` is decorative (`aria-hidden="true"`) and outside the note text, so a screen reader reads the sentence once. Colour is never the only signal: benchmark direction is the verb (`beats` / `trails` / `level`), a missing value is `—` with a reason in words. Nothing new is focusable.

## 10. Red tests and fixtures

Red tests (Codex, handoff **H4-17** `Docs/orchestration/2026-12-08-explore-h4-17-glance-tiles-handoff.md`; committed on `batch/h4-17` as `8cb8adbe`), all under `frontend/src/features/explore/`. **Red today, green after this card: 17 tests** (names verbatim):

`components/FundFactsBand.glance.test.tsx` (15 red)
- **T1** `keeps all nine tiles in S25 order`
- **T2** `shows the stored category rank with its three year basis`
- **T4** `explains both unavailable rank reasons`
- **T5** `shows the riskometer word and source month`
- **T6** `keeps a missing riskometer as a dash without a subline`
- **T7** `shows the minimum SIP and lumpsum in rupees`
- **T8** `omits the lumpsum subline when missing and keeps a missing SIP as a dash`
- **T9** `says beats for a positive benchmark difference`
- **T10** `moves a negative benchmark sign into trails`
- **T11** `says level when the rounded difference has no sign`
- **T12** `explains every unavailable benchmark reason`
- **T13** `explains NAV prices with a separate decorative information icon`
- **T14** `uses the generic NAV note for a small or missing price`
- **T15** `keeps the NAV note but adds no glance tiles without the optional prop`
- **T16** `carries benchmark direction in words without a colour tone`

`ExploreFundPage.h417.mount.test.tsx` (2 red)
- **M1** `passes glance through OverviewTab to the fund facts band`
- **M2** `hides the switched-off rank and explains the golden benchmark reason`

**Guards, green before and after (must stay green):** T3 `hides rank when the switch is off`, T17 `shows no score`, T18 `keeps the glance words neutral` (same file; green today only because no tile exists, they must stay green with the tiles); `components/FundFactsBand.test.tsx` (X1, no `glance` prop); `components/OverviewTab.test.tsx`; `ExploreFundPage.x4rt1.mount.test.tsx`; `fixtures/h417Fixtures.test.ts`, `fixtures/fixtures.test.ts` (golden byte copy), `fixtures/x4Rt1Fixtures.test.ts`; `exploreCopy.test.ts` (pins `exploreGlanceCopy`).

Fixtures (read-only): `fixtures/overview_glance_ready.json` (hand-written: golden with `facts.nav` `"84.2100"` and the ready glance: rank 1 of 44, `Very High` as of `2026-10-31`, `100.00` / `500.00`, `Nifty 500` with `18.4000` / `15.3000` / `3.1000`), `fixtures/overview.json` (byte copy of the golden: `category_rank` null, riskometer and minimums null, benchmark unavailable `no_category_benchmark`, `facts.nav` `"20.0000"`), `fixtures/overview_report_ready.json`. The tests build every other case with `structuredClone` and pass it through `overviewSchema.check`.

## 11. Allowed and forbidden files

Allowed to edit: `frontend/src/features/explore/components/FundFactsBand.tsx`, `frontend/src/features/explore/components/OverviewTab.tsx` (only the `glance={overview.glance}` prop). Nothing else.

Forbidden: every test file (`components/FundFactsBand.glance.test.tsx`, `ExploreFundPage.h417.mount.test.tsx`, `components/FundFactsBand.test.tsx`, `components/OverviewTab.test.tsx`, `fixtures/*.test.ts`, `exploreCopy.test.ts`, and every other `*.test.*`), every `*.props.ts` contract (`components/FundFactsBand.props.ts`, `components/OverviewTab.props.ts`, all others), every fixture, `exploreCopy.ts`, `types.ts`, `api.ts`, `exploreFormat.ts`, `exploreTerms.ts`, `components/MonthPicker.tsx`, `ExploreFundPage.tsx`, `fundTabs.ts`, `frontend/src/shell/**`, `frontend/src/lib/**`, `frontend/src/features/individual-fund/**`, `frontend/src/features/mutual-funds/**`, `backend/**`. A file you need outside the list is reported, not edited.

## 12. Commands

Only these (run from the Ubuntu shell, `wave-fe-check.sh` in `wt/docs/Docs/orchestration/`; the lane name `ag-explore-h417` resolves through the existing `ag-explore-*` rule):
- `wave-fe-check.sh ag-explore-h417 test src/features/explore/components/FundFactsBand.glance.test.tsx src/features/explore/ExploreFundPage.h417.mount.test.tsx` (first to show the 17 tests of section 10 failing, then green; T3, T17, T18 green throughout),
- `wave-fe-check.sh ag-explore-h417 test src/features/explore/components/FundFactsBand.test.tsx src/features/explore/components/OverviewTab.test.tsx src/features/explore/ExploreFundPage.x4rt1.mount.test.tsx src/features/explore/fixtures/h417Fixtures.test.ts src/features/explore/exploreCopy.test.ts` (green before and after),
- `wave-fe-check.sh ag-explore-h417 types`, `lint src/features/explore`, and `build` at the end.
No other command; no full suite run.

## 13. Report block

```
ANTIGRAVITY REPORT: H4-17b (glance tiles)
status: done | partial | blocked
files changed:
tests shown failing, then passing (paths and names; expected 17: T1, T2, T4 to T16, M1, M2):
guards still green (paths):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-h417 (branch ag/h4-17, cloned from batch/h4-17). Read this packet top to bottom (Docs/orchestration/2026-12-08-explore-h4-17b-glance-tiles-packet.md), then the red tests listed in section 10 (they are already on your branch; never edit them, any *.props.ts file, any fixture, exploreCopy.ts, types.ts, api.ts or exploreFormat.ts). Show the 17 tests failing, then make components/FundFactsBand.tsx adopt FundFactsBand.props.ts and draw the four glance tiles (Category rank, Riskometer, Min SIP, Benchmark) and the NAV-price note, and pass glance={overview.glance} from components/OverviewTab.tsx, until they pass; run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13 with status "done" and the 17 tests turned green. The tiles and the note are drawn in mockup S25 state 1; the mockup wins over every sentence in the packet; if it and a decision disagree, or a field or string is missing, stop and report. No literal colours, sizes, radii or spacing: tokens only. Every visible string comes from exploreCopy.ts by key (exploreCopy.fund, exploreGlanceCopy, explorePerformanceCopy). Decimals stay strings: rupees through formatRupees, percents through formatPercent, the benchmark direction from formatPoints's sign, the ten-times NAV by appending "0" to the whole-rupee digits, never Number, Math or float. Benchmark direction is words only, never a colour or data-tone. Mobile is not touched.
```

## Appendix A. Reference markup (verbatim, light)

### S25 state 1

The glance card, verbatim from the drawing (the NAV heading row and `In simple words.` are hidden regions; the note `p.m-note.nw` and the `m-tiles4` grid are what this card builds into the existing band):

```html
<div class="m-card"><div class="m-ch"><h3>Fund at a glance</h3><span class="m-sub">as of 20 Nov 2026</span></div>
<div style="display:flex;gap:14px;align-items:baseline"><div style="font:700 24px 'DM Sans'">&#8377;84.21</div><b class="m-pos" style="font-size:11px">&#9650; 0.84% today</b><span class="m-note">NAV <span class="m-ico" title="info">i</span></span></div>
<p style="font-size:10.5px;margin:6px 0"><b>In simple words.</b> Invests in companies of any size across India, with no fixed split between large, mid and small. Its returns move with the stock market, so values can fall a lot in some years.</p>
<p class="m-note nw" style="background:var(--a-card);padding:6px 8px;border-radius:8px">&#9432; A NAV of &#8377;84 isn&rsquo;t cheaper or dearer than one of &#8377;840: it is just the price of one unit. Compare returns, not NAVs.</p></div>
<div class="m-tiles4" style="margin-top:8px"><div class="m-tile"><small>Fund size</small><b>&#8377;98,120 Cr</b><small>Oct 2026</small></div><div class="m-tile"><small>Expense ratio</small><b>0.63%</b><small>Direct plan</small></div><div class="m-tile"><small>Category rank</small><b>1 of 44</b><small>3Y return</small></div><div class="m-tile"><small>Riskometer</small><b>Very High</b><small>Oct 2026</small></div><div class="m-tile"><small>52W high / low</small><b>88.9 / 71.4</b><small>5% below high</small></div><div class="m-tile"><small>Min SIP</small><b>&#8377;100</b><small>Lumpsum &#8377;500</small></div><div class="m-tile nw"><small>&#8377;5,000 a month since launch</small><b class="m-pos">&#8377;22.6 L</b><small>invested &#8377;8.3 L &middot; open calculator</small></div><div class="m-tile"><small>Benchmark</small><b>Nifty 500 TRI</b><small>beats it by 3.1% (3Y)</small></div></div></div>
```

The mockup CSS for these classes (`_plan.css`, for proportions only; build with tokens):

```css
.m-tile{border:1px solid var(--a-div);border-radius:12px;padding:8px;min-width:0}
.m-tile small{display:block;color:var(--a-mut);font-size:9px}
.m-tile b{font-size:12px}
.m-note{font-size:9.5px;color:var(--a-mut)}
.m-tiles4{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
```
