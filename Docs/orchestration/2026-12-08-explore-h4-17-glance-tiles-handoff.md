# Handoff: explore-h4-17-glance-tiles (H4-17: the four missing "Fund at a glance" tiles and the NAV-price note, backend fields plus red tests)
**Status:** READY (8 Dec 2026). **Parent:** owner decision 14 of 8 Dec (`decisions.md`, section "8 Dec 2026, evening (owner: recommendations accepted for all)", item 14: "Build now: the four missing Fund at a glance tiles (Category rank behind the rank switch, Riskometer, Min SIP, benchmark "beats it by") plus the NAV-price note (S25) ... Codex red tests (and backend fields if missing), then Antigravity cards"), mockup S25 (`python3 Docs/orchestration/explore-mockups/packet_ref.py S25 1`), program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide"). The layout of this file copies H4-RT1 (`Docs/orchestration/2026-12-08-explore-h4-rt1-overview-performance-expenses-tests-handoff.md`); read its "Rules for every test" once, they apply here unchanged.
**Work in:** lane `C:\Users\Dell\lanes\unifolio-explore-h4-17`, branch `batch/h4-17`, **New**, cut from `batch/x4`. Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude. **Later builder:** Antigravity (the glance tiles inside `FundFactsBand.tsx` and the `glance` prop through `OverviewTab.tsx`), who gets your tests and must make them pass without editing them.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, `Docs/orchestration/explore-mockups/token-map.md`, then your base:
- Backend: `backend/app/services/explore/overview.py` (`Facts`, `OverviewResult`, `overview`: it already calls `resolve(db, scheme_id)`), `peer_pool.py` (`Subject`, `resolve_subject`, `pool_for`), `report_card.py` (`RISKOMETER_WORDS`, `resolve`, the riskometer word at about line 246), `rolling_stats.py` (`_ten_year`, `BenchmarkReason`), `benchmarks.py` (`benchmark_for`), `metrics_job.py` (lines about 349 to 356: how `rank_3y` and `rank_3y_total` are written), `scheme_details.py` (`_fact`, `_facts`: which `scheme_facts` rows count), `backend/app/models/reference.py` (`ExploreFundMetrics.rank_3y`, `rank_3y_total`, `ret_3y`; `SchemeFacts.min_sip`, `min_lumpsum`, `riskometer`, `as_of`, `extraction_status`), `backend/app/services/explore/settings.py` (`rank_visible.fund_page`), `score_card.py` line about 130 (how the rank switch is read), `backend/tests/services/explore/test_overview.py`, `backend/tests/api/test_explore_overview.py`, `backend/tests/golden/explore/overview.json`.
- Front end: `frontend/src/features/explore/types.ts` (`OverviewResult`, `overviewSchema`, `BenchmarkReady`), `components/FundFactsBand.tsx` (tiles at about lines 43 to 55), `FundFactsBand.props.ts`, `FundFactsBand.test.tsx`, `components/OverviewTab.tsx`, `ExploreFundPage.x4rt1.mount.test.tsx` (copy its mock and mount), `fixtures/fixtures.test.ts` (the golden byte-copy check), `fixtures/x4Rt1Fixtures.test.ts`, `fixtures/overview_report_ready.json`, `exploreCopy.ts` (`exploreCopy.fund.rank`, `.riskometer`, `.minimumSip`; `explorePerformanceCopy.benchmarkReasons`, `.unavailable.no_prices`), `exploreCopy.test.ts`, `exploreFormat.ts` (`formatPoints`, `formatRupees`), `frontend/src/lib/format.ts` (`formatPercent`, `formatRupees`: rounds to whole rupees), `components/MonthPicker.tsx` (`monthLabel`), `frontend/src/shell/testing.tsx` (`renderInShell`).

## What the API carries today (checked on `batch/x4`)
| S25 tile | In the overview payload? | Where the data is | This card |
|---|---|---|---|
| Category rank "1 of 44", sub "3Y return" | **no** | `explore_fund_metrics.rank_3y` / `rank_3y_total`, written nightly by `metrics_job.py` (rank by 3-year return inside the category pool, `1 + count(peers with a higher ret_3y)`) | new field, read from the stored row; no new computation |
| Riskometer "Very High", sub "Oct 2026" | **no** (only inside the report card's risk tag, and in `/scheme-details`) | `scheme_facts.riskometer`, `scheme_facts.as_of` (extracted rows only) | new field |
| Min SIP "₹100", sub "Lumpsum ₹500" | **no** (only in `/scheme-details`) | `scheme_facts.min_sip`, `min_lumpsum` | new field |
| Benchmark "Nifty 500 TRI", sub "beats it by 3.1% (3Y)" | **no** | category benchmark (`benchmarks.benchmark_for`) TRI in `benchmark_index_history`; the same arithmetic as `rolling_stats._ten_year`, over 3 years | new field, computed with `Decimal` |
| NAV-price note | not data | `facts.nav` (exists) | front end only |

**No migration.** Every field reads columns that exist; nothing is stored.

## Your task queue
1. **Backend, red first.** Write the failing tests under "Backend tests", then the code under "Backend change", then regenerate the golden.
2. **Front-end types.** Add the types and schema under "Front-end types"; byte-copy the golden; patch the RT1 fixture.
3. **Copy.** Append `exploreGlanceCopy` to `exploreCopy.ts` and one `it` to `exploreCopy.test.ts` that pins it with `toEqual`.
4. **Red component tests:** `components/FundFactsBand.glance.test.tsx`, the prop contract, the fixture `fixtures/overview_glance_ready.json`, `fixtures/h417Fixtures.test.ts`, the mount test `ExploreFundPage.h417.mount.test.tsx`. You write **no component code** (`FundFactsBand.tsx` and `OverviewTab.tsx` stay untouched).

## Files you may create or edit (nothing else)
Backend: `backend/app/services/explore/glance.py` (new), `overview.py`, `rolling_stats.py` (only the refactor below), `report_card.py` (only the riskometer helper below), `backend/tests/services/explore/test_glance.py` (new), `test_overview.py` (append only), `backend/tests/golden/explore/overview.json`.
Front end, under `frontend/src/features/explore/`: `types.ts` (append one block at the end of the `// X4 research depth` area, plus the `glance` member in `OverviewResult` and `overviewSchema`), `fixtures/overview.json` (byte copy of the golden), `fixtures/overview_report_ready.json` (add the `glance` key only), `fixtures/overview_glance_ready.json` (new), `fixtures/h417Fixtures.test.ts` (new), `components/FundFactsBand.props.ts`, `components/FundFactsBand.glance.test.tsx` (new), `ExploreFundPage.h417.mount.test.tsx` (new), `exploreCopy.ts` and `exploreCopy.test.ts` (**append only**). Never edit another lane's test, `api.ts`, `exploreTerms.ts`, `exploreFormat.ts`, `FundFactsBand.test.tsx`, or another golden.

## Backend change
New module `backend/app/services/explore/glance.py`, called from `overview()` with the `resolved` it already has; the result goes in a **new top-level key `glance`** of `OverviewResult` (not inside `facts`: `test_missing_facts_are_null` asserts every `facts` value is null when data is missing, and the glance carries reasons).

```python
class GlanceRank(BaseModel):
    status: Literal["ready"] = "ready"
    rank: int
    peers: int
    basis: Literal["ret_3y"] = "ret_3y"

class GlanceRankUnavailable(BaseModel):
    status: Literal["unavailable"] = "unavailable"
    reason: Literal["not_ranked", "history_under_3_years"]

class GlanceBenchmark(BaseModel):
    status: Literal["ready"] = "ready"
    label: str
    fund_pct: str          # 3-year annualised, 4 places, as overview facts.return_3y_pct
    benchmark_pct: str
    difference_pts: str    # fund minus benchmark, subtracted before rounding (as _ten_year)

class GlanceBenchmarkUnavailable(BaseModel):
    status: Literal["unavailable"] = "unavailable"
    reason: Literal["no_prices", "history_under_3_years", "no_category_benchmark", "benchmark_history_short"]

class Glance(BaseModel):
    category_rank: GlanceRank | GlanceRankUnavailable | None   # None: the rank switch is off
    riskometer: Literal["Low", "Low to Moderate", "Moderate", "Moderately High", "High", "Very High"] | None
    riskometer_as_of: date | None
    min_sip: Decimal | None
    min_lumpsum: Decimal | None
    benchmark: GlanceBenchmark | GlanceBenchmarkUnavailable
```
Rules:
- **Rank (behind the switch).** `get_setting(db, "explore.rank_visible.fund_page", False, on=now.date())` false: `category_rank = None` (the backend never sends a hidden rank, as `score_card.py` and `lists.py`). True: `resolved is None` or `resolved.subject.via_twin` (IDCW or bonus page: options are "not ranked", `exploreCopy.variant.unranked`) gives `not_ranked`; basis `ret_3y is None` gives `history_under_3_years`; basis `rank_3y is None` gives `not_ranked`; else `GlanceRank(rank=basis.rank_3y, peers=basis.rank_3y_total)`. Read the stored columns; do not re-rank.
- **Riskometer and minimums.** From `db.get(SchemeFacts, scheme_id)` only when `extraction_status == "extracted"` (the `scheme_details._facts` and report-card rule). Move the report card's riskometer match (about line 246) into one helper `riskometer_word(facts: SchemeFacts | None) -> str | None` in `report_card.py`, used by both; an unrecognised riskometer text gives `None`. `riskometer_as_of` is `facts.as_of` when the word is known, else `None`. `min_sip`, `min_lumpsum`: the stored `Decimal`s (blank or missing gives `None`).
- **Benchmark "beats it by".** Refactor the body of `rolling_stats._ten_year` into `vs_benchmark(db, scheme_id, first, today, key, years)` returning the same three outcomes; `_ten_year` becomes `vs_benchmark(..., years=10)` and `backend/tests/golden/explore/rolling_stats.json` stays byte-identical (run `test_rolling_stats.py`). The glance calls it with `years=3` and the key `benchmark_for(canonical_category(scheme.sebi_category))` (the Explore category benchmark, as rolling stats; not the fund page's declared benchmark). Map: no price rows or `price_data_invalid` gives `no_prices`; the short-history outcome gives `history_under_3_years`; ready with `benchmark_reason` set gives that reason; ready with a benchmark gives `GlanceBenchmark(label=BENCHMARK_LABELS.get(key, key), ...)`. All arithmetic is `Decimal`; no `float` anywhere.

## Backend tests (`backend/tests/services/explore/test_glance.py`, red first; reuse `test_overview.py`'s `fund`, `SID`, `UID`, `NOW`, `payload`)
- G1 the switch off (default): `payload(fund)["glance"]["category_rank"] is None` even with `rank_3y` set on a metrics row.
- G2 switch on, ranked: an `ExploreFundMetrics` row for `SID` with `ret_3y`, `rank_3y=1`, `rank_3y_total=44` gives `{"status": "ready", "rank": 1, "peers": 44, "basis": "ret_3y"}`.
- G3 switch on, `ret_3y` null: `history_under_3_years`; G4 switch on, `rank_3y` null with `ret_3y` set: `not_ranked`; G5 switch on, IDCW page resolved through its growth twin: `not_ranked`; G6 switch on, no metrics row: `not_ranked`.
- G7 riskometer: an extracted `SchemeFacts` row with `riskometer=" very high "`, `as_of=2026-10-31`, `min_sip=100`, `min_lumpsum=500` gives `"Very High"`, `"2026-10-31"`, `"100.00"`, `"500.00"`; an unknown riskometer text gives `None` for both riskometer fields; a row with `extraction_status="no_source"` gives all four `None`.
- G8 benchmark ready: seed TRI rows for the fund's category benchmark covering 3 years; assert `fund_pct == payload["facts"]["return_3y_pct"]` and `difference_pts == plain(fund_raw - bench_raw, 4)` computed in the test with `Decimal` (the `_ten_year` formula).
- G9 each benchmark reason: fund under 3 years, a category with no benchmark, benchmark history starting after the 3-year start, no prices.
- G10 `report_card` still gives the same risk tag (the existing `test_report_card.py` passes unchanged) and `rolling_stats.json` is unchanged.
- Append to `test_overview.py` nothing but what the golden needs; `test_facts_for_not_held_fund` stays the golden check. Regenerate `overview.json` from `payload(fund)` (same 2-space indent and trailing newline as now) and list its new `glance` value in the report (expected: rank `null`, riskometer and minimums `null`, benchmark unavailable with the reason the fixture gives).

## Front-end types (append; field names exactly as the backend)
```ts
// H4-17 fund at a glance (decision 14, 8 Dec)
export type RiskometerWord = "Low" | "Low to Moderate" | "Moderate" | "Moderately High" | "High" | "Very High";
export interface GlanceRank { status: "ready"; rank: number; peers: number; basis: "ret_3y" }
export interface GlanceRankUnavailable { status: "unavailable"; reason: "not_ranked" | "history_under_3_years" }
export interface GlanceBenchmark { status: "ready"; label: string; fund_pct: string; benchmark_pct: string; difference_pts: string }
export interface GlanceBenchmarkUnavailable { status: "unavailable"; reason: "no_prices" | "history_under_3_years" | "no_category_benchmark" | "benchmark_history_short" }
export interface OverviewGlance {
  category_rank: GlanceRank | GlanceRankUnavailable | null;
  riskometer: RiskometerWord | null; riskometer_as_of: string | null;
  min_sip: string | null; min_lumpsum: string | null;
  benchmark: GlanceBenchmark | GlanceBenchmarkUnavailable;
}
export const glanceSchema = obj<OverviewGlance>({ ... });   // counts for rank/peers, decimal strings, nullable dates
```
Add `glance: OverviewGlance` to `OverviewResult` and `glance: glanceSchema` to `overviewSchema`. Then: byte-copy the new golden to `fixtures/overview.json`; add the same `glance` value to `fixtures/overview_report_ready.json` (RT1's fixture: add the key, change nothing else, so `x4Rt1Fixtures.test.ts` and the RT1 mount test keep passing). Search the explore folder for any other object typed `OverviewResult` built inline in a test (`grep -rn "return_3y_pct" frontend/src/features/explore --include=*.test.ts*`) and list each under drift; do not edit another lane's test (Claude fixes them at merge).

## Props (contract only)
`FundFactsBand.props.ts` becomes `export interface FundFactsBandProps { facts: OverviewResult["facts"]; asOf: string; glance?: OverviewGlance; }` (optional, so the X1 test `FundFactsBand.test.tsx`, which passes no `glance`, still compiles; without `glance` the band shows no new tile). `OverviewTab` passes `overview.glance` (proved by the mount test).

## Tests: `components/FundFactsBand.glance.test.tsx`
Test ids: every tile of the band gets `data-testid="ex-fund-tile"` and `data-key` in this order: `nav`, `size`, `cost`, `rank`, `return3y`, `riskometer`, `range`, `min_sip`, `benchmark` (S25's order with the existing tiles kept; a tile absent by the rules below is skipped); inside a tile `ex-fund-tile-value` and, when there is one, `ex-fund-tile-sub`; the note `ex-fund-nav-note`.
**Fixture** `fixtures/overview_glance_ready.json` (hand-written; schema-checked): the golden `overview.json` with `facts.nav` `"84.2100"` and `glance`: rank ready 1 of 44; riskometer `"Very High"`, as of `"2026-10-31"`; `min_sip` `"100.00"`, `min_lumpsum` `"500.00"`; benchmark ready, label `"Nifty 500"`, fund `"18.4000"`, benchmark `"15.3000"`, difference `"3.1000"`.

| # | State | Input | Expected |
|---|---|---|---|
| T1 | ready, order | fixture | the `ex-fund-tile` keys in the order above (all nine) |
| T2 | rank | fixture | label `exploreCopy.fund.rank`; value `fill(rankValue, { rank: 1, peers: 44 })`; sub `rankBasis` |
| T3 | rank hidden (switch off) | variant `category_rank: null` | no `data-key="rank"` tile; band text does not contain `exploreCopy.fund.rank` |
| T4 | rank reasons | variants `not_ranked`, `history_under_3_years` | value `—`; sub `rankReasons[reason]` |
| T5 | riskometer | fixture | label `exploreCopy.fund.riskometer`; value `Very High`; sub `monthLabel("2026-10-31")` |
| T6 | riskometer missing | variant both null | value `—`; no sub |
| T7 | min SIP | fixture | label `exploreCopy.fund.minimumSip`; value `formatRupees("100.00")`; sub `fill(minSipLumpsum, { amount: formatRupees("500.00") })` |
| T8 | min SIP missing | variant `min_sip: null`, `min_lumpsum: null` | value `—`; no sub; `min_lumpsum` alone null: no sub |
| T9 | benchmark ahead | fixture | label `benchmarkLabel`; value `Nifty 500`; sub `fill(beatsBy, { pct: formatPercent("3.1000", { digits: 1 }) })` |
| T10 | benchmark behind | variant difference `"-1.2000"` | sub `fill(trailsBy, { pct: formatPercent("1.2000", { digits: 1 }) })` (the sign moves into the verb) |
| T11 | benchmark level | variant difference `"0.0400"` | sub `levelWith` (the rule: `formatPoints(d, { digits: 1 })` has no leading `+` or `-`) |
| T12 | benchmark reasons | four variants | value `—`; sub `explorePerformanceCopy.benchmarkReasons[reason]` for `no_category_benchmark` and `benchmark_history_short`, `benchmarkReasons.history_under_3_years` and `explorePerformanceCopy.unavailable.no_prices` for the other two |
| T13 | NAV note | fixture | `ex-fund-nav-note` text = `fill(navPriceNote, { nav: formatRupees("84.21"), tenTimes: formatRupees("840") })`; the "ⓘ" sits in an `aria-hidden` element outside that text |
| T14 | NAV note, small or missing NAV | variants `nav: "0.4000"` and `nav: null` | `navPriceNoteGeneric` |
| T15 | no glance prop | the golden facts, no `glance` | none of `rank`, `riskometer`, `min_sip`, `benchmark` tiles; the NAV note still shows |
| T16 | colour never alone | fixture and T10 | no element in the band has `data-tone` on the benchmark tile (direction is carried by the verb, not colour) |
| T17 | no score | fixture | band text matches no `/\bscore\b/i`; no `[data-testid^="ex-score-"]` (the rank tile is the only rank and it obeys the switch) |
| T18 | neutral words | fixture | band text matches none of `/\b(best|worst|buy|sell|avoid|recommend\w*|good|bad)\b/i` |

The ten-times figure is string arithmetic in the builder (whole rupees of `formatRupees(nav)` with a `0` appended), never `Number()`: write that as a comment in the test above T13.

## Mount test (`ExploreFundPage.h417.mount.test.tsx`)
Copy the mock and mount of `ExploreFundPage.x4rt1.mount.test.tsx` (every tab `ready: true`). `/overview` returns `overview_glance_ready.json` with the summary's `scheme_id`. (M1) inside `#ex-fund-panel-overview`, `ex-fund-facts` holds the `rank`, `riskometer`, `min_sip`, `benchmark` tiles and `ex-fund-nav-note`; (M2) with the golden `overview.json` (rank `null`) there is no `rank` tile and the `benchmark` tile shows its reason.

## Fixture test (`fixtures/h417Fixtures.test.ts`)
`overview_glance_ready.json` and `overview_report_ready.json` pass `overviewSchema`; the glance-ready fixture's `category_rank.status` is `"ready"` and its `benchmark.status` is `"ready"`. (The golden byte-copy is already checked by `fixtures.test.ts`.)

## Copy (append exactly; mockup text pre-approved under decision 14; NEW strings need approval)
```ts
// H4-17 fund at a glance. Mockup S25 except where marked NEW.
// TODO(copy): NEW keys drafted by Claude 8 Dec, need owner approval: trailsBy, levelWith, rankReasons.*, benchmarkReasons.history_under_3_years, navPriceNoteGeneric.
export const exploreGlanceCopy = {
  rankValue: "{rank} of {peers}",
  rankBasis: "3Y return",
  rankReasons: { not_ranked: "Not ranked", history_under_3_years: "Needs 3 years of prices" },
  minSipLumpsum: "Lumpsum {amount}",
  benchmarkLabel: "Benchmark",
  beatsBy: "beats it by {pct} (3Y)",
  trailsBy: "trails it by {pct} (3Y)",
  levelWith: "level with it (3Y)",
  benchmarkReasons: { history_under_3_years: "Needs 3 years of prices" },
  navPriceNote: "A NAV of {nav} isn’t cheaper or dearer than one of {tenTimes}: it is just the price of one unit. Compare returns, not NAVs.",
  navPriceNoteGeneric: "A fund’s NAV isn’t cheap or dear: it is just the price of one unit. Compare returns, not NAVs.",
} as const;
```
Existing keys are imported, never copied: `exploreCopy.fund.rank` ("Category rank"), `.riskometer`, `.minimumSip`; `explorePerformanceCopy.benchmarkReasons`, `.unavailable.no_prices`. Mockup-derived: `rankValue`, `rankBasis`, `minSipLumpsum`, `benchmarkLabel`, `beatsBy`, `navPriceNote` (S25's "₹84" and "₹840" become placeholders; the typographic apostrophe is the mockup's). NEW: the six in the TODO line.

## Decisions already made (so you do not stop to ask)
- **Decision 14 (owner, 8 Dec):** build the four tiles and the note now; Category rank behind the rank switch like every rank; mockup wording pre-approved.
- **Which rank:** S25's sub-line "3Y return" names the basis, so the tile shows the stored 3-year-return rank (`rank_3y` of `rank_3y_total`, the nightly job's pool), not the score rank (`cat_rank`, which belongs to the score and `explore.score_visible`). The switch is `explore.rank_visible.fund_page`. If the owner prefers the score rank, it is a one-line swap in `glance.py`; list it under Open questions.
- **Which benchmark:** the Explore category benchmark used by rolling stats and the 10-year card (S14's 3Y "Difference" +3.1 equals S25's "beats it by 3.1%"; H4-18's Returns table uses the same key, so the two must agree). The label is `BENCHMARK_LABELS` (decision 8: the official index name), so S25's "Nifty 500 TRI" shows as the label we hold.
- **The existing tiles stay** (NAV, Fund size, Expense ratio, 3 year return, 52W high / low); the new ones slot in S25's order. Moving NAV into the heading as S25 draws it, the size tile's "Oct 2026" sub-line and the calculator tile are not part of this card.
- **Mockup versus payload:** the mockup wins on words, the payload on what exists. `formatRupees` rounds to whole rupees, so S25's "₹84" is `formatRupees("84.21")`.
- **No migration**; no stored value; `Decimal` on the backend, decimal strings on the wire, no float on money.
- Tokens only; no literal colour; no test uses today's date; role queries never `exact: true`.

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED per task and overall; "For Claude to run:" with the commands below and the expected result ("backend green; copy, fixture and golden byte-copy tests green; `FundFactsBand.glance.test.tsx` and the mount test red only because the band has no glance tiles yet; `FundFactsBand.test.tsx` still green"); "Decisions" (including the golden's new `glance` value and any value you chose); strings added (mockup and NEW listed separately); drift found (every name that differed from this file, every inline `OverviewResult` you found in other tests); Open questions (repeat: the rank basis, 3-year return versus score rank); `git status: unavailable in sandbox, Claude runs it` and the files you changed). Codex runs the synchronous backend tests itself, one pytest at a time, waiting up to 5 minutes before judging a run stalled. Before reporting run `git diff | grep -n "Ã¢\|â‚¬\|â€"` (or a file search of your changed files) and make it print nothing. A missing document or a wrong path is yours to work around and report, not a reason to stop.

For Claude to run (after the work):
- From `backend/` on the lane, one at a time: `python -m pytest tests/services/explore/test_glance.py tests/services/explore/test_overview.py -q`, then `python -m pytest tests/services/explore/test_report_card.py tests/services/explore/test_rolling_stats.py tests/services/explore/test_scheme_details.py -q`, then `python -m pytest tests/api/test_explore_overview.py tests/api/test_explore_rolling_stats.py -q` (expected green).
- `export MSYS_NO_PATHCONV=1; wsl.exe -d Ubuntu -- bash "/mnt/c/Users/Dell/Desktop/MVP v1/wt/docs/Docs/orchestration/wave-fe-check.sh" ex-h4-17 test src/features/explore/exploreCopy.test.ts src/features/explore/fixtures/fixtures.test.ts src/features/explore/fixtures/h417Fixtures.test.ts src/features/explore/fixtures/x4Rt1Fixtures.test.ts src/features/explore/components/FundFactsBand.test.tsx` (expected green), then the same with `src/features/explore/components/FundFactsBand.glance.test.tsx src/features/explore/ExploreFundPage.h417.mount.test.tsx src/features/explore/ExploreFundPage.x4rt1.mount.test.tsx` (expected: red only for the missing tiles; the RT1 mount test green), then `ex-h4-17 types` (expected clean apart from any inline `OverviewResult` listed under drift).
- `git -C C:/Users/Dell/lanes/unifolio-explore-h4-17 status --short` shows only the files listed above.

**Before dispatch (Claude):** (a) cut the lane: `git -C C:/Users/Dell/lanes/unifolio-explore-x4 worktree add C:/Users/Dell/lanes/unifolio-explore-h4-17 -b batch/h4-17 batch/x4`; (b) add `ex-h4-17) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-h4-17/frontend" ;;` to `Docs/orchestration/wave-fe-check.sh`; (c) H4-17 and H4-18 both append to `exploreCopy.ts`, `exploreCopy.test.ts` and `types.ts`: at merge keep every side; H4-18 does not touch `rolling_stats.py`, so the `vs_benchmark` refactor here has no conflict, and after both merge Claude adds one cross-check (glance `difference_pts` equals the Returns table's 3Y difference for the same fixture); (d) propagate this file (commit in wt/docs, copy to the candidate, merge candidate into `batch/x4`) before cutting the lane; (e) get the owner's approval of the six NEW strings before the Antigravity packet.
