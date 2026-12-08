# Handoff: explore-h4-rt4-news-score-tests (H4-RT4: red tests for the news card X4-24 and the score card and methodology card X4-26)
**Status:** READY (8 Dec 2026). `batch/x4` has X4-15 and X4-15b (the updates follow-up: `getFundUpdates(schemeId, kind?, signal?)`, `UpdateFilterKind`, `UpdateNewsKind`, the types `FundUpdates`, `UpdateItem`, `UpdateKindCounts`, `FundUpdatesUnavailable` (`reason` pinned to `"no_updates"`), `fundUpdatesSchema`, `fixtures/updates.json`) and the four formatters `formatRatio`, `formatPoints`, `formatCroreFromRupees`, `formatCompactCount` in `exploreFormat.ts` (this handoff uses `formatPoints`). **The score front-end types are not on `batch/x4` yet** (the backend golden `backend/tests/golden/explore/score.json` and the route `/explore/score/methodology` are): Claude adds them before cutting the lane ("Before dispatch" (a)): `getFundScore(schemeId, signal?)`, `getScoreMethodology(signal?)`, the types `FundScore` (the backend `ScoreCard`; renamed because the component has that name), `ScoreBar`, `PreviousScore`, `ScoreUnavailable` (`score_off`), `ScoreMethodology`, `MethodologySection`, `MethodologyUnavailable` (`methodology_missing`), `scoreSchema`, `methodologySchema`, `fixtures/score.json` (there is no methodology golden: tests build it by hand). The owner accepted every recommendation on 8 Dec (`decisions.md`, "8 Dec 2026 (owner: recommendations accepted for all)"), written into "Decisions already made" below; X4-26 is composed from S25's report-card style now, so **this handoff carries X4-26's layout tests too** (the earlier follow-up H4-RT4b is dropped). **Parent:** the plan `Docs/superpowers/plans/2026-12-07-explore-x4-research-depth-plan.md` (card table, acceptance line, "Global Constraints": the score card renders only when `explore.score_visible` is on and never shows v1; no AI-written text, Q22), H4-12 (`Docs/orchestration/2026-12-07-explore-h4-12-news-updates-handoff.md`) and H4-13 (`...h4-13-score-card-handoff.md`, its "Notes for Claude"), the owner's 8 Dec decisions (`decisions.md`, "8 Dec 2026: Explore owner decisions": AMC notices later as a hand-entered list, no "Cost" chip; and "8 Dec 2026 (owner: recommendations accepted for all)"), program rules `Docs/orchestration/2026-12-07-explore-common-rules.md`. **No X4 card packet exists yet:** the per-card tables here are the specification; a packet may not contradict a test. Other cards: H4-RT1 (16, 19, 22), H4-RT2 (17, 18, 21), H4-RT3 (20, 23, 25).
**Work in:** lane `C:\Users\Dell\lanes\unifolio-explore-x4-rt4`, branch `batch/x4-rt4`, **New**, cut from `batch/x4` (which has X4-15, X4-15b and the four formatters; Claude adds the score types first). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude. **Later builders:** Antigravity (X4-24 in `C:\Users\Dell\ag-explore-x4-news`, X4-26 in `...\ag-explore-x4-score` once its packet is approved), who get your tests and must make them pass without editing them.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, `Docs/orchestration/explore-mockups/token-map.md`, the plan above, the X4-15 handoff `Docs/orchestration/2026-12-08-explore-h4-15-fe-foundation-handoff.md`, **H4-RT1** `Docs/orchestration/2026-12-08-explore-h4-rt1-overview-performance-expenses-tests-handoff.md` (its "Rules for every test" apply here unchanged; read them there), H4-12 and H4-13 above, then your base: `frontend/src/features/explore/` (`types.ts` with the updates and score types, `api.ts` with `getFundUpdates`, `getFundScore`, `getScoreMethodology`, `fixtures/updates.json`, `score.json`, the fixture test of the follow-up, `exploreCopy.ts` and its test, `exploreFormat.ts`, `fundTabs.render.test.tsx`, `ExploreFundPage.tsx`, `components/ScoreChip.test.tsx` (X2-19's chip: whole digits; read only)), `frontend/src/shell/testing.tsx`, `frontend/src/lib/format.ts`, `frontend/src/features/individual-fund/components/SectionState.tsx`. Backend contracts (read-only): `backend/app/services/explore/fund_updates.py` (`UPDATE_TEXT`, the kinds, `MAX_ITEMS`, the 12-month window, `Unavailable("no_updates")`), `score_card.py` (states, `NOT_SCORED_TEXT_KEYS`, `rank_visible`, `_bars`), `methodology.py`, `backend/app/api/explore_score.py`. Mockup text: `python3 Docs/orchestration/explore-mockups/packet_ref.py S19 1`; for X4-26 `S25 1` (the report-card style it is composed from) and the Scorer V2 page `Docs/Scorer-V2/2026-12-01-scorer-v2-reconciliation-and-build-plan.html` (words only).

## Your task queue
Write the **red tests, type-only prop files and copy additions**, in this order. You write **no component implementation**. Front end only; list the exact commands under "For Claude to run:" and finish as DONE.

1. **Copy first.** Append three NEW exported objects at the end of `exploreCopy.ts`, exactly as under "Copy" below: `exploreNewsCopy`, `exploreScoreCardCopy`, `exploreMethodologyCopy`; one appended `it` each at the end of `exploreCopy.test.ts` pinning the whole object with `toEqual`.
2. **X4-24 news:** prop files and tests for `UpdatesList` and `UpdateFilters`.
3. **X4-26 score card and methodology (data, states and layout):** prop files and tests for `ScoreCard` and `MethodologyPage`.
4. **Mount points (news and score card):** `ExploreFundPage.x4rt4.mount.test.tsx`.

## Files you may create or edit (nothing else)
Under `frontend/src/features/explore/`: `components/UpdatesList.props.ts` and `.test.tsx`, `UpdateFilters.props.ts` and `.test.tsx`, `ScoreCard.props.ts` and `.test.tsx`, `MethodologyPage.props.ts` and `.test.tsx`; `ExploreFundPage.x4rt4.mount.test.tsx`; `exploreCopy.ts` and `exploreCopy.test.ts` (**append only**). **No new fixture files:** `updates.json` and `score.json` are the fixtures; every variant (including the methodology payload and one score payload per state) is built inside the test (`structuredClone` of the golden, or by hand from the type for the methodology) and passed through `checked(schema, value)` (H4-RT1's helper) with `fundUpdatesSchema`, `scoreSchema` or `methodologySchema`. Never edit another lane's test, `types.ts`, `api.ts`, `exploreFormat.ts`, `ScoreChip.*`, `features/individual-fund/overview/ScoreCard.*` (an older card reading `final_score`; yours is a new component, H4-13 note) or a golden.

## Props (one `.props.ts` each; named exports of `components/<Name>.tsx`)
- `UpdatesListProps = { schemeId: string }` (the news section: fetches `getFundUpdates`, owns the filter, renders `UpdateFilters` and the items).
- `UpdateFiltersProps = { counts: UpdateKindCounts; value: UpdateFilterKind | null; onChange: (kind: UpdateFilterKind | null) => void }`.
- `ScoreCardProps = { schemeId: string }` (fetches `getFundScore`).
- `MethodologyPageProps = Record<string, never>` (fetches `getScoreMethodology`; the route `/explore/methodology` stays unwired until the score is switched on, owner 8 Dec; behind login like every Explore page).

## Rules for every test
Exactly H4-RT1's "Rules for every test" (strings by import and `fill`, real formatters, never `exact: true` (use `name: (n: string) => n === X`), test ids as listed, reason sentences inside `ex-<prefix>-unavailable`, `—` never `0`, API order, colour never alone, api spies, `checked` variants, no today's date), with two changes: X4-24 also has "no score or rank" (one test); **X4-26 is the one card that shows a score and a rank**, and its loading and failure states render nothing (S1 below).

## X4-24 news (S19)
Test ids: `ex-news-card` (root), `ex-news-filters` (`role="group"`), `ex-news-chip` (`data-kind`, `all` for All; `aria-pressed`), `ex-news-item` (`data-kind`, `data-origin`), `ex-news-kind`, `ex-news-official`, `ex-news-headline`, `ex-news-meta`, `ex-news-read` (link), `ex-news-empty`, `ex-news-unavailable`, `ex-news-loading`, `ex-news-error`.

| # | UpdatesList / UpdateFilters state | Input | Expected |
|---|---|---|---|
| N1 | call | golden `updates.json` | `getFundUpdates(ID, undefined, AbortSignal)` |
| N2 | chips | golden | `ex-news-filters` named `filtersLabel`; six chips in order All, Manager change, Strategy, Portfolio, Regulatory, Flows (`chips.*`), All pressed; no chip named `Cost` or `Other` (owner 8 Dec) |
| N3 | empty kind | golden (`strategy: 0`) | the Strategy chip has `aria-disabled="true"`; pressing it calls neither `onChange` nor the api |
| N4 | items | golden | ten `ex-news-item` in API order; `ex-news-kind` = `kindLabels[kind]` (the `other` item reads `kindLabels.other`); `ex-news-official` only on the two items with `official: true`, text `official`; `ex-news-headline` equals the payload's `headline` exactly (no added or rewritten words: Q22) |
| N5 | news with a link | golden first item | `ex-news-meta` = `meta` with `Business Page` and `formatDate("2026-11-25")`; `ex-news-read` text `read`, `href` the payload `url`, `target="_blank"`, `rel` containing `noopener`, accessible name `readName` with the headline |
| N6 | our own updates | golden `unifolio` items | meta `meta` with the payload's `source_label` and date; no `ex-news-read` |
| N7 | filter | press `chips.portfolio` | `getFundUpdates(ID, "portfolio", AbortSignal)`; Portfolio pressed after the answer; pressing All calls with `undefined` |
| N8 | filter alone | `UpdateFilters` with the golden counts, `value: null` | pressing Flows calls `onChange("flows")`; with `value: "flows"` pressing All calls `onChange(null)`; Flows has `aria-pressed="true"` |
| N9 | filtered empty | variant `kind: "flows"`, `items: []` | `ex-news-empty` = `filteredEmpty` with `kindLabels.flows`; chips still shown |
| N10 | nothing in 12 months (no disclosure) | `{ status: "unavailable", reason: "no_updates" }` | `ex-news-unavailable` = `noUpdates`; no chips |
| N11 | colour never alone | golden | the official marker and the kind are words, not colour (N4); no `data-tone` without text |
| N12 | loading, failure, sibling, no score or rank | | per the rules |
| N13 | stale, too new, month not held | — | not applicable (no test) |

## X4-26 score card and methodology (composed from S25's report-card style, owner 8 Dec)
Flags: the backend applies them. `explore.score_visible` off gives `{ status: "unavailable", reason: "score_off" }`; `explore.rank_visible.fund_page` off gives `rank: null` with `rank_visible: false`. The front end never reads a flag itself. Test ids: `ex-score-card` (root), `ex-score-state` (`data-state`), `ex-score-value`, `ex-score-band`, `ex-score-rank`, `ex-score-note`, `ex-score-twin`, `ex-score-change`, `ex-score-asof`, `ex-score-bar` (`data-key`, `data-neutral`), `ex-score-bar-value`, `ex-score-bar-weight`, `ex-score-headline`, `ex-score-peers` (figure), `ex-score-peer` (`data-self`), `ex-score-method-link`; `ex-score-method` (page root), `ex-score-method-section` (`data-key`), `ex-score-method-version`, `ex-score-method-unavailable`, `ex-score-method-loading`, `ex-score-method-error`.

| # | ScoreCard / MethodologyPage state | Input | Expected |
|---|---|---|---|
| S1 | flag off | `{ status: "unavailable", reason: "score_off" }` | the container is empty after the answer; a sibling stays; the same for a pending promise and a rejected one (the card never draws a loading or error box: a score is never announced before it exists) |
| S2 | flag on, ready | golden `score.json` | `getFundScore(ID, AbortSignal)`; `ex-score-state` `data-state="ready"`; `ex-score-value` text `77.7` (the payload's one decimal, as Scorer V2 shows it); `ex-score-band` text `Good` (the payload's band word); `ex-score-asof` = `asOf` with `formatDate("2026-11-30")` and `2.0` |
| S3 | rank flag on | golden (`rank_visible: true`, rank 2, 25 peers, category `Large Cap`) | `ex-score-rank` = `rank` with 2, 25, `Large Cap` |
| S4 | rank flag off | variant `rank_visible: false`, `rank: null` | no `ex-score-rank`; the card's text has no match for `/\brank\b/i` |
| S5 | rank hidden by tier | variant `rank_visible: true`, `rank: null` (provisional tier) | no `ex-score-rank` |
| S6 | bars | golden | seven `ex-score-bar` in API order with `data-key` the payload key, label `barLabels[key]`, `ex-score-bar-value` the bar's `score` as sent, `ex-score-bar-weight` = `weight` with the payload weight |
| S7 | neutral bar | variant one bar `neutral: true`, `score: null` | `data-neutral="true"`, value `—`, its note `barNeutral` |
| S8 | provisional | variant `state: "provisional"` | `data-state="provisional"`, `ex-score-note` = `notes.provisional` |
| S9 | data incomplete | variant `state: "data_incomplete"`, `incomplete_metrics: ["sortino", "valuation"]` | `notes.data_incomplete` with `barLabels.sortino` and `barLabels.valuation` joined by `, ` |
| S10 | small peer group | variant `state: "small_peer_group"`, `peer_count: 8` | `notes.small_peer_group` with 8 |
| S11 | held (stale) | variant `state: "held"`, `held_since: "2026-12-31"` | `notes.held` with `formatDate("2026-12-31")`; the score shown is the payload's |
| S12 | not scored (too new and every reason) | variants `state: "not_scored"`, `score: null`, `band: null`, each `reason` / `text_key` pair of `NOT_SCORED_TEXT_KEYS` | `notScored[reason]` (keyed by the reason, e.g. `history_under_3_years`); no `ex-score-value`, `ex-score-band`, `ex-score-rank`; bar values `—` |
| S13 | IDCW reads the Growth twin | variant `idcw_growth_twin: true` | `ex-score-twin` = `growthTwin`; absent on the golden |
| S14 | change | golden (`change` `1.2`, previous as of `2026-10-31`) | `ex-score-change` = `changeUp` with `formatPoints("1.2", { digits: 1 })` and `formatDate("2026-10-31")`; `-0.8` gives `changeDown` with `formatPoints("0.8", { digits: 1 })`; `0.0` gives `changeSame`; `change: null` gives no element |
| S15 | never v1, no advice | golden | text matches none of `/\bv1\b/i`, `/\b(buy|sell|recommend\w*|best|invest now)\b/i` |
| S16 | no disclosure, month not held | — | not applicable (no test) |
| Q1 | methodology ready | hand-built `{ status: "ready", methodology_version: "2.0", sections: [two sections] }` | `getScoreMethodology(AbortSignal)`; one h1 `methodTitle`; `ex-score-method-version` = `methodVersion` with 2.0; two `ex-score-method-section` in order, each a heading with its `title` and one paragraph per `paragraphs` entry, text exactly as sent |
| Q2 | methodology missing | `{ status: "unavailable", reason: "methodology_missing" }` | `ex-score-method-unavailable` = `methodMissing` |
| Q3 | loading, failure | | `ex-score-method-loading`, `ex-score-method-error` with Retry (the page, unlike the card, states its own state) |

**Layout (S25's report-card style: a titled card, one row per part with label, line and value, a neutral footnote; contract tests, never a coordinate):**

| # | ScoreCard layout | Input | Expected |
|---|---|---|---|
| L1 | card frame | golden | `ex-score-card` is a `section` named by its heading `cardTitle`; sub `cardSub` with `Large Cap` (the payload's `category`); `ex-score-asof` inside the card |
| L2 | score and band together | golden | `ex-score-value` and `ex-score-band` both inside `ex-score-headline`; the band is a word next to the number, never colour alone; the value is `77.7` (one decimal), so the card does not render X2-19's `ScoreChip` (whole digits) |
| L3 | bars as rows | golden | each `ex-score-bar` holds, in this order, its label, `ex-score-bar-weight` and one `role="meter"` named `barLabels[key]` with `aria-valuemin="0"`, `aria-valuemax="100"` and `aria-valuenow` the bar's `score` as a number (`91.7` for `rolling_returns`), followed by `ex-score-bar-value`; a neutral bar (S7 variant) has no meter |
| L4 | peer distribution | golden (`rank_visible: true`, 25 `peer_scores`) | figure `ex-score-peers`, `role="img"` named `peersChartName` with 25 and `Large Cap`; 25 `ex-score-peer` in payload order; exactly one with `data-self="true"`, the entry equal to the payload `score` (`77.7`; if several are equal, the last); figcaption `peersCaption` |
| L5 | no distribution without a visible rank | variants S4 (`rank_visible: false`) and S5 (`rank: null`), and every S12 not-scored variant | no `ex-score-peers` (the marks would show the place) |
| L6 | methodology link | golden | link `ex-score-method-link`, text `methodLink`, `href` `/explore/methodology` (the route is wired by Claude when the score is switched on; the card renders only then) |
| L7 | page frame | Q1 input | `ex-score-method` holds the one h1, the version line, then the sections in order; no `ex-score-card` on the page |

## Mount point (`ExploreFundPage.x4rt4.mount.test.tsx`)
Copy the mock and mount of `fundTabs.render.test.tsx` with **every tab `ready: true`**; stub `/updates` with `updates.json` and `/score` with `score.json`. Proofs: (M1) press the tab named `exploreCopy.tabs.news`: `#ex-fund-panel-news` contains `ex-news-card`; (M2) the score card sits on the Overview: `#ex-fund-panel-overview` contains `ex-score-card`; (M3) with `/score` returning `{ status: "unavailable", reason: "score_off" }` the Overview has no `ex-score-card` and still shows `exploreCopy.fund.glance`. Its order after the report card and the "Key numbers against similar funds" row (H4-RT1) is asserted by Claude at X4 integration, because that ready-overview fixture is H4-RT1's.

## Copy (append exactly; NEW strings are owner-approved 8 Dec, except the five layout keys marked below)
```ts
// X4-24 news. Mockup S19 except where marked NEW. The headlines are sent by the backend (H4-12 templates, owner approves them with this packet).
// NEW keys drafted by Claude 8 Dec, owner-approved 8 Dec: filtersLabel, kindLabels.other, readName, filteredEmpty, noUpdates.
export const exploreNewsCopy = {
  filtersLabel: "Filter updates",
  chips: { all: "All", manager_change: "Manager change", strategy: "Strategy", portfolio: "Portfolio", regulatory: "Regulatory", flows: "Flows" },
  kindLabels: { manager_change: "Manager change", strategy: "Strategy", portfolio: "Portfolio", regulatory: "Regulatory", flows: "Flows", other: "Other" },
  official: "Official",
  meta: "{source} · {date}",
  read: "Read →",
  readName: "Read “{headline}” at the source",
  filteredEmpty: "No {kind} updates in the last 12 months.",
  noUpdates: "No news or updates for this fund in the last 12 months.",
} as const;

// X4-26 score card. NEW, drafted by Claude 8 Dec, owner-approved 8 Dec (composed from S25; counsel reads the band words before the commercial launch).
// TODO(copy): the layout keys cardTitle, cardSub, peersChartName, peersCaption, methodLink were added after the 8 Dec approval; the owner approves them with the X4-26 packet.
export const exploreScoreCardCopy = {
  cardTitle: "Unifolio Fund Score",
  cardSub: "vs similar {category} funds",
  peersChartName: "Scores of the {peers} funds in {category}, this fund marked",
  peersCaption: "Each mark is one fund in the same category and plan. The highlighted mark is this fund.",
  methodLink: "How the score works",
  asOf: "Score as of {date} · method {version}",
  rank: "Rank {rank} of {peers} in {category}",
  barLabels: {
    rolling_returns: "Rolling returns", beats_benchmark: "Beats benchmark", market_capture: "Market capture",
    information_ratio: "Information ratio", sortino: "Sortino ratio", valuation: "Valuation", cost: "Cost",
  },
  weight: "{weight}% weight",
  barNeutral: "Neutral: not enough data for this part.",
  notes: {
    provisional: "Provisional score: some figures are still settling.",
    data_incomplete: "Some data is missing: {metrics}.",
    small_peer_group: "Compared with a small group of {n} funds.",
    held: "Score held since {date} while new data is checked.",
  },
  notScored: {
    plan_unknown: "Not scored: we do not know whether this is a Direct or Regular plan.",
    out_of_scope: "Not scored: the score covers only some fund categories.",
    small_group: "Not scored: too few similar funds to compare.",
    history_under_3_years: "Not scored: needs at least 3 years of prices.",
    no_published_score: "Not scored yet.",
  },
  growthTwin: "Score of the Growth option of this fund.",
  changeUp: "▲ {change} since {date}",
  changeDown: "▼ {change} since {date}",
  changeSame: "= unchanged since {date}",
} as const;

// X4-26 methodology page. NEW, drafted by Claude 8 Dec, owner-approved 8 Dec. The section text comes from backend/app/content/explore_score_methodology.md (Claude drafts it; the owner reviews it before staging).
export const exploreMethodologyCopy = {
  methodTitle: "How the Unifolio Fund Score works",
  methodVersion: "Method version {version}",
  methodMissing: "The method description is not available right now.",
} as const;
```
In the report, list mockup and NEW strings separately (everything in the two X4-26 exports is NEW).

## Decisions already made (so you do not stop to ask)
- **Copy lives in new exports;** existing keys (`exploreCopy.tabs.news`) are imported, never copied. `notScored` is keyed by the backend `reason` (the `text_key` is `not_scored.<reason>`; S12 asserts both agree).
- **News:** the chips come from `kind_counts`, the OFFICIAL marker from `official`, the link from `url` (H4-12); filtering is a new request (`?kind=`), never a client-side filter; "Other" items appear only under All; AMC notices and addenda come later as a hand-entered list (owner 8 Dec), so nothing here names them. The mockup's upper-case kind and OFFICIAL labels are a style (`text-transform`), so the copy is in sentence case and the tests compare text content.
- **Score card hides itself:** loading, failure and `score_off` all render nothing (S1): the score is off by default and its absence must not be visible; the methodology page, a page of its own, shows its loading and failure states (Q3).
- **Score value:** the card shows the payload's one decimal (`77.7`), not X2-19's `ScoreChip` whole digits; the plan's "`BandChip` reuse from X2-19" names a chip X2-19 did not build (X2-19 built `ScoreChip`): so it does not reuse `ScoreChip` (L2).
- **Base names:** the updates names above are on `batch/x4`; the score names are added by Claude before the lane is cut. If any name differs from this file, use the real one and list it under drift; if the score types are absent, still write the tests from this file and the golden `backend/tests/golden/explore/score.json` and name every guessed type under drift.
- Tokens only; no literal colour. No test may use today's date.
- **Q1 decided (owner 8 Dec), X4-26 composition:** composed from S25's report-card style now (score and band, seven bars with weights, state note, change line, rank and peer marks only when the flag allows); the layout tests L1 to L7 and the mount proofs M2, M3 are in this handoff.
- **Q2 decided (owner 8 Dec), methodology page:** behind login, like every Explore page, until the commercial launch review; the route stays unwired until the score is switched on.
- **Q3 decided (owner 8 Dec), `no_published_score`:** "Not scored yet." as written.
- **Q4 decided (owner 8 Dec):** every NEW string in this file is approved as written (except the five layout keys marked in the copy block), and the score card renders nothing while loading or on failure (S1).

## Report
End with the CODEX REPORT block (DONE / PARTIAL / BLOCKED; "For Claude to run:" with the commands below and the expected failure ("every component and mount test fails because the component files do not exist; the copy tests pass"); "Decisions"; strings added (mockup and NEW separately); drift found, including the follow-up type names). `git status: unavailable in sandbox, Claude runs it` if so; the encoding check `git diff | grep -n "Ã¢\|â‚¬\|â€"` (or a file search) prints nothing. A missing document or a wrong path is yours to work around and report.

For Claude to run (after the work):
- `export MSYS_NO_PATHCONV=1; wsl.exe -d Ubuntu -- bash "/mnt/c/Users/Dell/Desktop/MVP v1/wt/docs/Docs/orchestration/wave-fe-check.sh" ex-x4-rt4 test src/features/explore/exploreCopy.test.ts` (expected green), then the same with `src/features/explore/ExploreFundPage.x4rt4.mount.test.tsx src/features/explore/components/UpdatesList.test.tsx src/features/explore/components/UpdateFilters.test.tsx src/features/explore/components/ScoreCard.test.tsx src/features/explore/components/MethodologyPage.test.tsx` (expected: red only for the missing components), then `ex-x4-rt4 types` (expected: only missing-module errors).
- `git -C C:/Users/Dell/lanes/unifolio-explore-x4-rt4 status --short` shows only the files listed above.

**Before dispatch (Claude):** (a) add the score front-end types, `getFundScore`, `getScoreMethodology` and `fixtures/score.json` (byte copy of the golden) on `batch/x4` with the H4-15 pattern and a fixture test, `check_wire.py` clean; (b) cut the lane: `git -C C:/Users/Dell/lanes/unifolio-explore-x4 worktree add C:/Users/Dell/lanes/unifolio-explore-x4-rt4 -b batch/x4-rt4 batch/x4`; (c) the lane `ex-x4-rt4` in `wave-fe-check.sh`, the updates follow-up and the four formatters are already in place (8 Dec); (d) the X4-26 packet follows this file's L1 to L7 and shows the five new layout strings to the owner; (e) at merge keep every side of `exploreCopy.ts` and `exploreCopy.test.ts`; (f) propagate this file (commit in wt/docs, copy to the candidate, merge candidate into `batch/x4`) before cutting the lane.
