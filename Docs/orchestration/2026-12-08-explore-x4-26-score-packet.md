# Antigravity packet X4-26: Unifolio Fund Score card on the Overview, and the methodology page (composed from S25's report card)

**READY** (8 Dec 2026). Cut from `batch/x4` at `98d5af7f` or later (the X4-15c score types and the backend X4-14 are merged there too). **COMPOSED SCREEN (packet standard, OD-5): no mockup draws the score card or the methodology page.** Claude composed the card from S25's "Fund report card" (state 1), the S25 NAV hero line and the S25 "Category rank" tile, as described in section 3, and the owner approved the composition on 8 Dec ("compose from S25 now", H4-RT4 Q1). The red tests are merged on `batch/x4` (H4-RT4: commit `acd0ec71`, merge `98d5af7f`; the layout tests L1 to L7 in `ScoreCard.test.tsx` and `MethodologyPage.test.tsx` are the specification of the layout), `exploreScoreCardCopy` and `exploreMethodologyCopy` exist with exact-match tests, and the owner approved every NEW string on 8 Dec, including the five layout strings `cardTitle`, `cardSub`, `peersChartName`, `peersCaption` and `methodLink` (second approval, same day). **This card builds two components and one mount:** `ScoreCard` (mounted in the Overview panel) and the `MethodologyPage` component. **The route `/explore/methodology` and its wiring are Claude's, not this card's** (the route stays unwired until the score is switched on; owner, 8 Dec). The whole feature is behind the backend flag `explore.score_visible` (off by default): while it is off the card renders nothing at all. No other card is a send condition.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x4-score`. Branch: `ag/x4-score`. New folder and project. Cut from `batch/x4`.

## 1. Status and parent
Plan card X4-26 (`Docs/superpowers/plans/2026-12-07-explore-x4-research-depth-plan.md`, "Antigravity packet cards"; the plan row names `BandChip` from X2-19, but X2-19 built `ScoreChip` (whole digits), which this card does **not** reuse because the score here has one decimal), test id prefix `ex-score-`. Backend merged on `batch/x4`: X4-14 / H4-13 `GET /explore/funds/{scheme_id}/score` (`backend/app/services/explore/score_card.py`; flags applied by the backend: `explore.score_visible` off gives `{ status: "unavailable", reason: "score_off" }`, `explore.rank_visible.fund_page` off gives `rank: null` and `rank_visible: false`; the front end never reads a flag) and `GET /explore/score/methodology` (`methodology.py`, text from `backend/app/content/explore_score_methodology.md`, which Claude drafts and the owner reviews before staging). Foundation (merged, read-only): types `FundScore` (the backend `ScoreCard`, renamed because the component has that name), `ScoreBar`, `PreviousScore`, `ScoreUnavailable`, `ScoreMethodology`, `MethodologySection`, `MethodologyUnavailable`, `NotScoredReason`, schemas `scoreSchema` and `methodologySchema`, api `getFundScore(schemeId, signal?)` and `getScoreMethodology(signal?)`, fixture `fixtures/score.json` (byte copy of the backend golden; there is no methodology golden: the tests build it by hand), formatter `formatPoints` in `exploreFormat.ts`. Test specification: handoff H4-RT4 (`Docs/orchestration/2026-12-08-explore-h4-rt4-news-score-tests-handoff.md`, "X4-26", S1 to S16, Q1 to Q3, L1 to L7, M2, M3); if this packet and a test disagree, the test wins and you report it. **Out of this card:** the route and its wiring, the backend text file, turning the flag on, any v1 score, the older `features/individual-fund/overview/ScoreCard.tsx` (it reads `final_score`; yours is a new component of the same name in another folder: never import or edit it), the score chip on list pages (X2-19), the Overview's other cards and their order (Claude asserts the order at integration).

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S25 | 1 | `Docs/orchestration/explore-mockups/S25/01-overview-layered-instead-of-switched.html` | `Docs/orchestration/explore-mockups/S25/01-overview-layered-instead-of-switched.png` | `Docs/orchestration/explore-mockups/S25/01-overview-layered-instead-of-switched.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: the card is a block inside the Overview panel of `/explore/funds/:schemeId` (no route of its own); the methodology page is the component for the route `/explore/methodology` (behind login like every Explore page; **Claude wires the route**). Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

**Composition rule (OD-5).** No drawing contains the card. It is built from five regions of S25 state 1, read as follows. Everything else in S25 (the fund header, the tabs, the "Fund at a glance" card, the numbers tiles, "Fit with your portfolio", "What changed this month", the tags, the shell) belongs to other cards and is not built.

| Part | Taken from | How |
|---|---|---|
| Card frame and heading row | S25: the card "Fund report card" (`div.m-card` > `div.m-ch` with `h3` "Fund report card" and `span.m-sub` "vs similar funds") | a `section` card: h3 `cardTitle`; sub-line `cardSub` ("vs similar {category} funds") |
| Score and band | S25: the "Fund at a glance" hero line (`div` flex, gap 14px, baseline: a big number `font:700 24px 'DM Sans'`, then a small `b.m-pos` line) | the headline: the score as a big number (one decimal, as sent), then the band as a word chip, then the change line (`▲ +1.2 since 31 Oct 2026`) |
| Seven rows | S25: `table.m-t` of the report card: one row per part, the label on the left, a line of explanation, the value on the right in bold, hairline dividers, 25 px rows | seven rows, one per bar: label, weight (`20% weight`), a thin meter, the value on the right in bold |
| State note | S25: `p.m-note.nw` (a grey-tinted rounded note box, `--a-card` fill, 8 px radius) | one note box for every state other than a plain ready score (provisional, incomplete, small group, held, every not-scored reason) |
| Rank line | S25: the tile "Category rank / 1 of 44" | one caption line "Rank 2 of 25 in Large Cap", only when the backend allows the rank |
| Foot | S25: `p.m-note` under the report-card table ("... not advice. How tags are set", the link bold, colour `--a-postext`) | the score date and method version, and the link "How the score works" (bold, `--pos-text`) to the methodology page |
| Peer marks | **Composed, no drawing** (the owner approved a plain strip, 8 Dec) | one horizontal strip of small marks, one per fund of the same category and plan, this fund's mark larger and filled, with a one-sentence caption |

None of S25's words is used: every visible string is NEW wording from `exploreScoreCardCopy` and `exploreMethodologyCopy` (section 4). The drawing's tag words ("Above avg", "High", "Very High", "Large", "7 yrs") and its "Neutral descriptions from comparison with similar funds, not advice." are **not built** (they belong to the old report card, X4-16).

**What the user sees, top to bottom (one card):**

1. Heading row: h3 "Unifolio Fund Score" and, on the right, "vs similar Large Cap funds" (omitted when the category is null).
2. Headline: the score (for example `77.7`), the band word (for example `Good`), the change line (for example `▲ +1.2 since 31 Oct 2026`) when the payload has one.
3. The rank line "Rank 2 of 25 in Large Cap" when the backend allows it.
4. The state note box, when the state calls for one; the Growth-twin sentence when the backend marks an IDCW fund.
5. Seven bar rows, always in the API's order: label, weight, meter, value.
6. The peer strip and its caption, only when the rank is allowed (same rule as the rank line).
7. The foot: "Score as of 30 Nov 2026 · method 2.0" and the link "How the score works".

**Nothing is drawn while loading, on failure or when the score is off.** The card returns `null` (an empty slot, no skeleton, no error box, no text): the score is off by default and its absence must not be visible, and a score is never announced before it exists. This is the one Explore card that hides its own loading and failure (owner, 8 Dec, H4-RT4 S1).

**Not built, render nothing for:** colour-coded bands or any judgement colour on the band, a "best", "buy", "sell", "recommend" or "invest now" word, the old v1 score or the word "v1", a chart of the score over time, the other fund's name in the peer strip, ticks or axis numbers on the strip (no copy for them), a tooltip.

### S25 state 1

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
Explore › Flexi Cap ›
Meridian Flexi Cap Fund
ME
Meridian Flexi Cap Fund
Direct
Growth
Flexi Cap
Meridian Mutual Fund
✓ You already hold this fund
★ In watchlist
+ Compare (1 of 3)
✎ Note
Overview
Portfolio
Performance
Risk
AUM & Flows
Fund Manager
Expenses
News
Scheme Details
Fund at a glance
as of 20 Nov 2026
₹84.21
▲ 0.84% today
NAV
i
In simple words.
Invests in companies of any size across India, with no fixed split between large, mid and small. Its returns move with the stock market, so values can fall a lot in some years.
ⓘ A NAV of ₹84 isn’t cheaper or dearer than one of ₹840: it is just the price of one unit. Compare returns, not NAVs.
Fund size
₹98,120 Cr
Oct 2026
Expense ratio
0.63%
Direct plan
Category rank
1 of 44
3Y return
Riskometer
Very High
Oct 2026
52W high / low
88.9 / 71.4
5% below high
Min SIP
₹100
Lumpsum ₹500
₹5,000 a month since launch
₹22.6 L
invested ₹8.3 L · open calculator
Benchmark
Nifty 500 TRI
beats it by 3.1% (3Y)
Fund report card
vs similar funds
Returns
Better than 82% of flexi cap funds (3Y)
Above avg
Consistency
Beat its benchmark in 7 of 10 rolling 3Y periods
High
Risk
Very High on the SEBI riskometer
Very High
Cost
Cheaper than 61% of similar funds
Average
Fund size
Among the largest in its category
Large
Manager
Managing this fund for 7 years
7 yrs
Neutral descriptions from comparison with similar funds, not advice.
How tags are set
Fit with your portfolio
Family Combined
You already hold this fund (Rahul, Priya).
18%
of its stocks overlap with the rest of your funds.
What changed this month
Oct 2026 vs Sep 2026
+ 3 new stocks
− 2 stocks exited
▲ Banking exposure up
▼ IT exposure down
= Same fund manager
= Expense ratio unchanged
Every tab follows the same order: the plain answer first, then charts, then full tables behind “Show all”. No Simple/Detailed switch.

Elements:
div.m-wrap |
div.m-app.h780 |
div | display:flex; gap:10px; min-width:0
div.m-side |
span |
span |
span.on.nw |
span |
span |
span.off |
span.off |
div | flex:1; min-width:0
div.m-topbar |
span.m-in.sp | flex:1; max-width:240px; display:flex; gap:6px; align-items:center
span.m-sic |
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
span.m-pill |
span.m-pill.nw | background:var(--a-posbg); color:var(--a-postext)
div | display:flex; gap:6px
span.m-btn.ol.nw |
span.m-btn.ol |
span.m-btn.ol.nw |
div.m-tabs |
div.m-tl |
span.m-tp.on |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
div.m-two | grid-template-columns:minmax(0,1.5fr) minmax(0,1fr); margin-bottom:10px
div |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div | display:flex; gap:14px; align-items:baseline
div | font:700 24px 'DM Sans'
b.m-pos | font-size:11px
span.m-note |
span.m-ico |
p | font-size:10.5px; margin:6px 0
b |
p.m-note.nw | background:var(--a-card); padding:6px 8px; border-radius:8px
div.m-tiles4 | margin-top:8px
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
small |
div.m-tile |
small |
b |
small |
div.m-tile.nw |
small |
b.m-pos |
small |
div.m-tile |
small |
b |
small |
div |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
table.m-t |
tr |
td |
td |
td.r |
b |
tr |
td |
td |
td.r |
b |
tr |
td |
td |
td.r |
b |
tr |
td |
td |
td.r |
b |
tr |
td |
td |
td.r |
b |
tr |
td |
td |
td.r |
b |
p.m-note | margin-top:6px
a | color:var(--a-postext); font-weight:700
div.m-card.nw | margin-top:8px
div.m-ch |
h3 |
span.m-sub |
p | font-size:10.5px; margin:0
b |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div | display:flex; gap:6px; flex-wrap:wrap
span.m-fchip |
span.m-fchip | background:var(--a-negbg); color:var(--a-negtext)
span.m-fchip |
span.m-fchip | background:var(--a-negbg); color:var(--a-negtext)
span.m-fchip | background:var(--a-card); color:var(--a-mut)
span.m-fchip | background:var(--a-card); color:var(--a-mut)
p.m-note | margin-top:8px

Notes:
```

## 4. Every string, verbatim

All strings by key in `exploreCopy.ts` (read-only for you). **The strings come from two exported objects at the end of `exploreCopy.ts` (not namespaces of `exploreCopy`): `exploreScoreCardCopy` and `exploreMethodologyCopy`, merged by H4-RT4 with exact-match tests; read the file for the exact text. Never type a string literal into a component.** The only literal allowed is the dash `—` where a rule below says so (a symbol, not copy) and the glyphs inside the change-line keys (they are part of the copy).

**No drawing contains any of these strings: every key is NEW wording, owner-approved on 8 Dec** (the five layout keys in a second approval the same day; counsel reads the band words before the commercial launch).

**`exploreScoreCardCopy`:** `cardTitle` "Unifolio Fund Score"; `cardSub` "vs similar {category} funds"; `peersChartName` "Scores of the {peers} funds in {category}, this fund marked" (the accessible name of the strip, never drawn); `peersCaption` "Each mark is one fund in the same category and plan. The highlighted mark is this fund."; `methodLink` "How the score works"; `asOf` "Score as of {date} · method {version}"; `rank` "Rank {rank} of {peers} in {category}"; `barLabels` (the seven names by key: `rolling_returns` "Rolling returns", `beats_benchmark`, `market_capture`, `information_ratio`, `sortino`, `valuation`, `cost`); `weight` "{weight}% weight"; `barNeutral` "Neutral: not enough data for this part."; `notes.provisional`, `notes.data_incomplete` ("Some data is missing: {metrics}."), `notes.small_peer_group` ("Compared with a small group of {n} funds."), `notes.held` ("Score held since {date} while new data is checked."); `notScored.plan_unknown`, `out_of_scope`, `small_group`, `history_under_3_years`, `no_published_score` ("Not scored yet."), keyed by the payload's `reason`; `growthTwin` "Score of the Growth option of this fund."; `changeUp` "▲ {change} since {date}", `changeDown` "▼ {change} since {date}", `changeSame` "= unchanged since {date}".

**`exploreMethodologyCopy`:** `methodTitle` "How the Unifolio Fund Score works" (the page's one h1); `methodVersion` "Method version {version}"; `methodMissing` "The method description is not available right now."

**Fill rules (the tests pin them):** `{date}` is `formatDate(...)` from `@/lib/format`; the score, each bar's value and its weight are the payload's decimal strings **as sent** (`77.7`, `91.7`, `100.0`, `20`); `{change}` is `formatPoints(value, { digits: 1 })` from `exploreFormat.ts` (see Open point 1 about the sign); `{metrics}` is the `barLabels` of the payload's `incomplete_metrics`, joined by `, `; `{category}` is the payload's `category` as sent; `{version}` is the payload's `methodology_version` (the card) or the page's `methodology_version`; `{peers}` is `peer_count` in the rank line and the number of marks drawn in the strip name. The band word is the payload's `band` as sent (`Excellent`, `Good`, `Average`, `Below Average`, `Weak`). The methodology section titles and paragraphs are text as sent.

**Existing keys reused:** none needed (the page's loading and error states take `exploreMethodologyCopy.methodTitle` as their `label`). The Retry button and the error wording come from the shared `SectionState`.

**NEW key requests: none.** A string you need that has no key is left out and listed under "strings flagged NEW".

## 5. DOM, test ids, buttons, roles

Files (under `frontend/src/features/explore/`): `components/ScoreCard.tsx` (named export `ScoreCard`, props exactly `ScoreCardProps` from the read-only `ScoreCard.props.ts`: `{ schemeId: string }`) and `components/MethodologyPage.tsx` (named export `MethodologyPage`, props exactly `MethodologyPageProps`: none). Import `SectionState` from `@/features/individual-fund/components/SectionState` for the page only.

### ScoreCard

**Fetch.** It calls `getFundScore(schemeId, signal)` from `api.ts` **directly** (the tests spy on `api.getFundScore` and check `(id, AbortSignal)`), with its own `AbortController` per `schemeId`. A new `schemeId` aborts the old call, **clears the old score at once** (never show another fund's score while the new one loads) and refetches. Pending, rejected and `{ status: "unavailable", reason: "score_off" }` all give `return null`: nothing at all in the slot (the test checks `toBeEmptyDOMElement`).

**Frame (L1).** Root `section` (`ex-score-card`), named by its heading: `aria-labelledby` the id of the h3 whose text is exactly `cardTitle` (the test finds `role="region"` by that name). Card look: `--ui-elevated` background, `1px solid var(--ui-border)`, radius `--radius-lg`, padding `--space-4`, a vertical stack with `gap: var(--space-3)`; give the section `margin-top: var(--space-4)` so it sits apart from the card above it when mounted after it (the mount is a sibling, section 5). Heading row: flex, space-between, baseline, wrap: h3 (`--type-h2-size`, display font, `--ui-text`) and the sub-line `span` (caption, `--ui-text-muted`) with exactly `cardSub` filled with `category`; **no sub-line when `category` is null**. The state wrapper `div` (`ex-score-state`, `data-state` = the payload's `state`: `ready`, `held`, `provisional`, `data_incomplete`, `small_peer_group` or `not_scored`) holds everything under the heading row and is rendered for every state; the foot is inside the card.

**Headline (L2).** Only when `score` is not null. A flex baseline row (`ex-score-headline`, gap `--space-3`, wrap) holding, in this order: `ex-score-value` (a `span`, text exactly the payload's `score`, display font, `--type-display-size`, `--ui-text`), `ex-score-band` (a `span` chip, text exactly the payload's `band`, caption size bold, `--ui-card` background, `1px solid var(--ui-border)`, `--ui-text` text, pill radius: **one neutral look for every band, no colour per band**; Open point 2) and, when the change line shows, `ex-score-change`. **Do not render `ScoreChip`** (whole digits) and no element with `data-testid="ex-score-chip"`. A `held` score still shows its sent score and band. A null `score` renders no headline, no value and no band.

**Change line (S14).** Only when `change` is not null **and** `previous` is not null (its `as_of` is the date): `ex-score-change`, a `span` with `data-tone` (`up`, `down` or `same`) and exactly: `changeUp` when the change is above zero, filled with `formatPoints(change, { digits: 1 })`; `changeDown` when below zero, filled with `formatPoints(<the value without its minus sign>, { digits: 1 })` (the test builds exactly this: `"-0.8"` is filled as `formatPoints("0.8", { digits: 1 })`); `changeSame` when it is zero (`"0.0"`), filled with `formatPoints("0.0", { digits: 1 })`. `{date}` is `formatDate(previous.as_of)`. Tones: up `--pos-text`, down `--neg-text`, same `--ui-text-muted`; the glyph and the words carry the meaning (every `data-tone` node must have text containing one of `+ - ▲ ▼ = ≠`). Compare the change as text (`startsWith("-")`, all-zero digits), never by turning money or scores into floats for display. Weight bold, caption size. Hidden when `change` is null.

**Rank line (S3, S4, S5).** `ex-score-rank`, a `p` in caption size, `--ui-text-muted`, text exactly `rank` filled with `rank`, `peer_count` and `category`. Shown only when `rank_visible` is true **and** `rank` is not null **and** `peer_count` and `category` are not null. When the backend hides the rank (`rank_visible: false`, or `rank: null` as for a provisional tier) there is no `ex-score-rank` and **the card's text contains the word "rank" nowhere**.

**State note (S8 to S12).** One note box (`ex-score-note`, a `p`; `--ui-card` background, radius `--radius-sm`, padding `--space-2` `--space-3`, caption size, `--ui-text-muted`) with exactly: `notes.provisional` for `provisional`; `notes.data_incomplete` filled with the metrics for `data_incomplete` (a key with no label in `barLabels` is skipped; with none left, no note); `notes.small_peer_group` filled with `peer_count` for `small_peer_group`; `notes.held` filled with `formatDate(held_since)` for `held` (no note when `held_since` is null); `notScored[reason]` for `not_scored` (an unknown or null `reason` falls back to `notScored.no_published_score`). A plain `ready` score has no note. A not-scored fund has **no** `ex-score-value`, `ex-score-band` or `ex-score-rank`, but still shows the seven rows and the foot link.

**Growth twin (S13).** When `idcw_growth_twin` is true: `ex-score-twin`, a `p` (caption, `--ui-text-muted`) with exactly `growthTwin`. Absent otherwise.

**Seven bar rows (S6, S7, L3).** One `div` per entry of `bars`, **in the API's order, never sorted** (`ex-score-bar`, `data-key` = the bar's `key`, `data-neutral` = `"true"` or `"false"`), laid out as a row of four columns (the label column grows; the meter column is as wide as the table's middle column in S25; the value column is right-aligned) with a hairline `1px solid var(--ui-divider)` between rows (none under the last) and row height as in S25 (about 25 px in the drawing, the live row from the label's line height plus `--space-2` above and below). Children **in exactly this DOM order**: (1) the label `span`, text exactly `barLabels[key]` (the only element in the row with that text); (2) `ex-score-bar-weight`, text exactly `weight` filled with the payload `weight`; (3) the meter: a `div` with `role="meter"`, `aria-label` exactly `barLabels[key]`, `aria-valuemin="0"`, `aria-valuemax="100"`, `aria-valuenow` = `String(Number(bar.score))` (the test compares exactly that: `91.7` gives `91.7`, `100.0` gives `100`; this is the one place the string becomes a number, for the attribute only), a track (`--ui-divider`, pill radius, thin) with a fill whose width is the sent `score` followed by `%` (built as text, no arithmetic), filled in `--pos`; (4) `ex-score-bar-value`, a `span`, text exactly the bar's `score` as sent, bold, right-aligned. **A neutral bar** (`neutral: true`, whatever its `score` says) and **any bar whose `score` is null** show the dash `—` in `ex-score-bar-value` and **no meter element** (the test checks `queryByRole("meter")` is null); a neutral bar also shows `barNeutral` as a caption line under the row's label; a null score that is not neutral (the not-scored states) shows the dash and no neutral sentence. The weight is always shown.

**Peer strip (S3, L4, L5).** Only when the rank line shows (same three conditions) **and** `peer_scores` is not empty; otherwise no `ex-score-peers` at all (the marks would show the fund's place). A `figure` (`ex-score-peers`) holding, in this order, one `div` with `role="img"` and `aria-label` exactly `peersChartName` filled with the number of marks and the category, and a `figcaption` with exactly `peersCaption`. Inside the `role="img"` div (a track, relative, a thin pill in `--ui-divider`) are one `span` per entry of `peer_scores`, **in the payload's order, never sorted** (`ex-score-peer`, `data-self` `"true"` or `"false"`), each positioned along the track by its own score (`left` as the sent score percent; marks are circles with `999px` radius, size from `--space-2` and `--space-3`). **Exactly one mark is this fund's: the entry at `peer_scores.lastIndexOf(score)`** (string equality on the sent values; with several equal entries, the last one); it is larger and filled `--pos`, the others `--ui-text-muted` at reduced opacity. The test moves the fund's own entry around the array and expects its mark to move, so never sort and never find the mark by value order.

**Foot (L1, L6).** A flex line (wrap, gap `--space-3`, caption size): `ex-score-asof`, a `p`, text exactly `asOf` filled with `formatDate(score_as_of)` and `methodology_version` (**omit it when `score_as_of` or `methodology_version` is null**, as in every not-scored state), then the method link `ex-score-method-link`: `AppLink` from `@/shell/nav/AppLink` (as `TryInWhatIfLink` does) to `/explore/methodology`, text exactly `methodLink`, so the rendered `a` has `href="/explore/methodology"`; bold, `--pos-text` (S25's `a`), focus ring `--ui-focus`. The foot is inside the card.

**Never:** the card text must match none of `/\bv1\b/i` and `/\b(buy|sell|recommend\w*|best|invest now)\b/i`; no AI or computed prose of your own; no number other than the payload's strings.

### MethodologyPage

Root `div` (`ex-score-method`, a vertical stack, `gap: var(--space-4)`), **always rendered**, holding **one** `h1` (exactly `methodTitle`, the page's only h1, `--type-h1-size`, display font) and then, by state: **ready** a `p` (`ex-score-method-version`, exactly `methodVersion` filled with `methodology_version`, caption, `--ui-text-muted`) and one `section` per entry of `sections` in the API's order (`ex-score-method-section`, `data-key` = the section's `key`): an `h2` with exactly the section's `title` (`--type-h2-size`) and one `p` per entry of `paragraphs`, **text exactly as sent, rendered as text, never as markup** (a paragraph containing `<em>` shows the characters; there is no `em` element on the page; the section holds no other `p`). Section look: `--ui-elevated` card, `1px solid var(--ui-border)`, `--radius-lg`, padding `--space-4`; paragraphs `--ui-text-muted` body size with `--space-3` between them. DOM order: h1, version line, sections. The page never contains `ex-score-card` (it embeds no card). **unavailable** (`methodology_missing`): a `p` (`ex-score-method-unavailable`) with exactly `methodMissing`, no version line, no sections. **Loading:** a `div` (`ex-score-method-loading`) wrapping `SectionState status="loading" label={methodTitle}`; **failure:** a `div` (`ex-score-method-error`) wrapping `SectionState status="error" label={methodTitle} onRetry={...}` (its `role="alert"` and `Retry` button inside; Retry refetches). Unlike the card, the page states its own loading and failure. It calls `getScoreMethodology(signal)` once on mount with an `AbortController`.

### The mount (this card, `ExploreFundPage.tsx`)

In the panel loop, the panel whose `tab.key` is `"overview"` renders `<ScoreCard schemeId={schemeId} />` as a **sibling after** the existing `SectionState` block (wrap the two in a fragment; do not move or re-indent anything inside the existing block more than the wrapper needs). Because the card renders nothing while the score is off, the Overview is unchanged then (the test checks the "Fund at a glance" heading stays). The card's place relative to the report card and the "key numbers against similar funds" row of X4-16 is **asserted and fixed by Claude at integration**, not by this card. Keep the edit minimal (one import and one branch): the other X4 cards and Claude's integration step also edit this file. Do not touch `fundTabs.ts`. **No route, no `AppLink` target file, no router edit: the route `/explore/methodology` is Claude's.**

**Test ids:** `ex-score-card`, `ex-score-state`, `ex-score-value`, `ex-score-band`, `ex-score-rank`, `ex-score-note`, `ex-score-twin`, `ex-score-change`, `ex-score-asof`, `ex-score-bar`, `ex-score-bar-value`, `ex-score-bar-weight`, `ex-score-headline`, `ex-score-peers`, `ex-score-peer`, `ex-score-method-link`; page: `ex-score-method`, `ex-score-method-section`, `ex-score-method-version`, `ex-score-method-unavailable`, `ex-score-method-loading`, `ex-score-method-error`.

**Payload** (`FundScore`, golden `backend/tests/golden/explore/score.json`, byte copy in `fixtures/score.json`): `status "ready", scheme_id, basis_scheme_id, idcw_growth_twin, as_of, computed_at, state, reason, text_key, score, band, score_as_of, methodology_version, category, plan, rank, rank_visible, peer_count, peer_scores[], flags[], incomplete_metrics[], held_since, previous { as_of, score, band } | null, change, bars[ { key, score, raw, weight, neutral } ], display_only {}`. The golden is the Nippon example: score `77.7`, band `Good`, rank 2 of 25 in Large Cap, change `1.2` since 31 Oct 2026, seven bars. `raw` and `display_only` are **not shown** (Open point 3). A field this packet names that is missing from the payload: stop and report.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| flag off | `{ status: "unavailable", reason: "score_off" }` | **nothing** (empty slot), sibling untouched | none |
| pending / failed | pending or rejected call | **nothing** (empty slot), sibling untouched | none |
| ready | `fixtures/score.json` (golden) | card "Unifolio Fund Score", sub-line "vs similar Large Cap funds", `77.7` and `Good`, "▲ +1.2 since 31 Oct 2026", "Rank 2 of 25 in Large Cap", seven rows, the strip of 25 marks, "Score as of 30 Nov 2026 · method 2.0" and the link | composed from S25 |
| the request | mount | `getFundScore(schemeId, AbortSignal)` | none |
| rank flag off | variant `rank_visible: false`, `rank: null` | no rank line, no strip, no "rank" word anywhere in the card | none |
| rank hidden by tier | variant `rank: null` with the flag on (provisional) | no rank line, no strip | none |
| neutral bar | variant `bars[0].neutral: true`, `score: null` | dash, "Neutral: not enough data for this part.", no meter | S25 table row |
| provisional | variant `state: "provisional"` | note "Provisional score: some figures are still settling."; score and band shown | S25 note box |
| data incomplete | variant `incomplete_metrics: ["sortino", "valuation"]` | note "Some data is missing: Sortino ratio, Valuation." | S25 note box |
| small peer group | variant `peer_count: 8` | note "Compared with a small group of 8 funds." | S25 note box |
| held | variant `held_since: "2026-12-31"` | note "Score held since 31 Dec 2026 while new data is checked."; the sent score still shows | S25 note box |
| not scored | variants for the five reasons (`plan_unknown`, `out_of_scope`, `small_group`, `history_under_3_years`, `no_published_score`) | the reason's sentence; no value, band, rank or strip; seven rows with dashes and no meter; no sub-line, no "Score as of" line; the foot link stays | S25 note box |
| IDCW | variant `idcw_growth_twin: true` | "Score of the Growth option of this fund."; absent on the golden | none |
| change | `"1.2"`, `"-0.8"`, `"0.0"`, `null` | up line, down line, unchanged line, no line | none |
| methodology ready | hand-built `{ status: "ready", methodology_version: "2.0", sections: [two] }` | the one h1, "Method version 2.0", the two sections with their paragraphs as plain text | none |
| methodology missing | `{ status: "unavailable", reason: "methodology_missing" }` | h1 and "The method description is not available right now." | none |
| methodology loading / failed | pending / rejected call | state inside the page with Retry; the sibling stays | none |
| mount | `ExploreFundPage` with `/score` answered | `ex-score-card` inside `#ex-fund-panel-overview`; with `score_off` none there and "Fund at a glance" still shows | none |

**Owner decisions, all taken on 8 Dec:** the composition from S25 (H4-RT4 Q1); the methodology page is behind login and its route stays unwired until the score is switched on (Q2); "Not scored yet." as written (Q3); every NEW string approved as written and the card renders nothing while loading or on failure (Q4); the five layout strings approved as drafted (second round).

**Open points (decisions of this packet and regions with no data; nothing here blocks the card):**
1. **The sign in the change line (for Claude, may need a test change).** The tests fill the line with `formatPoints(value, { digits: 1 })`, whose default is signed, so the lines read "▲ +1.2 since 31 Oct 2026" and "▼ +0.8 since 31 Oct 2026" (the down line gets a plus because the test builds it from the value without its minus sign, and the copy already carries the arrow). The test wins, so build exactly this and report the doubled sign; the clean fix is one `signed: false` in the test and in the component, a Claude call. A zero change reads "= unchanged since 31 Oct 2026".
2. **One neutral look for every band.** The packet draws the band word in a neutral chip, with no colour per band (a colour per band would read as a recommendation; counsel reads the band words before the commercial launch). If the owner wants tints later, it is one style change.
3. **`raw` and `display_only` are not shown.** The payload carries each bar's raw metric and display-only figures (max drawdown, up and down capture); no approved wording or drawing exists for them, so nothing renders for them (hidden, not built).
4. **No axis on the peer strip.** The strip has no ticks or numbers (no copy key); its caption and accessible name carry the meaning. Hidden, not built.
5. **Methodology page line length.** No token exists for a reading measure, so the page uses the shell's content column width as it comes. Named difference; if it reads too wide, Claude sets it at integration.
6. **Where the card sits on the Overview** is fixed by Claude at integration (after the report card and the numbers row of X4-16); this card mounts it after the existing Overview block.
7. **Plan row name.** The plan names `BandChip`; X2-19 built `ScoreChip` with whole digits, so neither is reused.

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Composed screen, so no measured box of its own: use S25's boxes unchanged where the table below shows them. **The report card** (`m-card` at x 918, 489 px wide) gives the frame: radius 18 px (`--radius-lg`), 1 px hairline border, white fill (`--ui-elevated`), padding about 13 x 15 px (`--space-4`), the heading row 15 px high; its `table.m-t` rows are about 25 px high with a hairline divider and the value right-aligned, bold. **The hero line** (the NAV card at x 175) gives the score: a 24 px DM Sans bold number (role: display) with a small bold line beside it (the change line). **The tile** (`m-tile`, 98 x 85, radius 14 px) is only a reference for the rank line's rhythm (label above, value below); the rank line is plain caption text. The state note is the drawing's `m-note nw` box: 410 px wide, 39 px high, 8 px radius (`--radius-sm`), grey fill (`--ui-card`), caption text. Between this card and its neighbours use `--space-4`; inside the card use `--space-3` between blocks and `--space-2` inside a row. Type by role (token map section 7), never by size. Desktop only. The methodology page is plain: one h1, a version line and one card per section.

### S25 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-two | 175 | 244 | 1232 | 336 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tiles4 | 175 | 413 | 733 | 166 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 175 | 244 | 733 | 160 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card | 918 | 244 | 489 | 219 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-t | 934 | 281 | 700 | 149 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 175 | 590 | 1232 | 68 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-side | 33 | 59 | 132 | 635 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-tabs | 175 | 194 | 1232 | 38 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 16px |
| m-card nw | 918 | 473 | 489 | 66 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 499 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 838 | 518 | 37 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 604 | 1200 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-note nw | 191 | 351 | 410 | 39 | 9.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 8px |
| m-tl | 182 | 201 | 600 | 24 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-note | 175 | 668 | 410 | 27 | 9.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-tags | 221 | 160 | 453 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 258 | 701 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tile | 281 | 413 | 98 | 85 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 493 | 413 | 98 | 85 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 704 | 413 | 98 | 85 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 175 | 413 | 98 | 85 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 387 | 413 | 98 | 85 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |
| m-tile | 599 | 413 | 98 | 85 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 14px |

## 9. Accessibility and keyboard

Every control is a real button or link with a visible label or `aria-label`; the focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. Colour is never the only signal: every state is also words (a glyph is not enough on its own). The score card is a named region (`section` labelled by its heading). The band and the change are words and glyphs, never colour alone. Each bar is a `role="meter"` named with its label, with `aria-valuemin` 0, `aria-valuemax` 100 and `aria-valuenow` the score; a bar with no score has no meter and shows the dash as text (the dash is exposed as text, not as an empty cell). The peer strip is one `role="img"` named "Scores of the 25 funds in Large Cap, this fund marked" with a visible caption; the marks inside are not separately announced (the figure has no text alternative per mark; the rank line carries the fund's place in words). The method link is a real link with visible text. The methodology page has exactly one h1 with section h2s in order; its loading region is `role="status"` and its error region `role="alert"` (the shared `SectionState`); paragraphs are plain text.

## 10. Red tests and fixtures

Red tests (Codex, handoff H4-RT4, **merged on `batch/x4`**, commit `acd0ec71`, merge `98d5af7f`): `components/ScoreCard.test.tsx` (data, every state and the layout tests L1 to L6), `components/MethodologyPage.test.tsx` (Q1 to Q3 and L7), the score proofs (M2, M3) of `ExploreFundPage.x4rt4.mount.test.tsx`, and the `exploreScoreCardCopy` and `exploreMethodologyCopy` cases of `exploreCopy.test.ts`. Contracts (read-only): `components/ScoreCard.props.ts`, `components/MethodologyPage.props.ts`. Fixture: only `fixtures/score.json` (the golden copy); every variant (one per state and per not-scored reason, rank off, a neutral bar, the Growth twin, each change value, a moved self entry) is built inside the test from the golden and checked with `scoreSchema`; the methodology payload is hand-built in the test and checked with `methodologySchema`.

**The layout tests are the specification of the layout:** L1 the card is a `section` named by its heading with the sub-line and the date inside; L2 score and band both inside `ex-score-headline`, value `77.7`, and no `ex-score-chip`; L3 each bar holds label, weight, one `role="meter"` named with the label (`aria-valuemin` 0, `aria-valuemax` 100, `aria-valuenow` the number) and the value, in that DOM order; L4 the strip is a `figure` with a `role="img"` named from `peersChartName`, 25 marks in payload order, exactly one `data-self="true"` at `peer_scores.lastIndexOf(score)` (the test also moves the self entry and reverses the array), and the caption; L5 no strip for rank off, rank null or any not-scored variant; L6 the link `ex-score-method-link` with `href="/explore/methodology"`; L7 the page holds the one h1, the version line, then the sections in order, and no card.

Other named proofs: pending, failed and off all leave the slot empty and the sibling in place; the rank appears only when the backend allows it and the card text has no "rank" word when it does not; every not-scored reason gives its sentence, matches its `text_key`, and shows no value, band or rank while the seven bars show dashes; a neutral bar has a dash, the neutral sentence and no meter; each note is the exact text for its state; the Growth twin sentence only when marked; the change line for up, down, unchanged and absent; no "v1" and no advice word; a new scheme id refetches. The mount tests: M2 `ex-score-card` is inside `#ex-fund-panel-overview`; M3 with the score off the Overview has no card and still shows `exploreCopy.fund.glance`. Methodology: the call is `getScoreMethodology(AbortSignal)`; the sections render as text (an `<em>` stays characters); the missing, loading and failure states and the Retry refetch.

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/explore/components/ScoreCard.tsx`, `frontend/src/features/explore/components/MethodologyPage.tsx`. Allowed to edit: `frontend/src/features/explore/ExploreFundPage.tsx` (the mount only, section 5: one import and the Overview branch). Allowed: only the files named in this section. Forbidden: everything else, in particular **every red-test file and every `*.props.ts` contract** (`components/ScoreCard.test.tsx`, `components/MethodologyPage.test.tsx`, `components/ScoreCard.props.ts`, `components/MethodologyPage.props.ts`, `ExploreFundPage.x4rt4.mount.test.tsx`, `exploreCopy.test.ts`), `exploreCopy.ts` (the two score objects are there: import them, never edit them), `types.ts`, `api.ts`, `exploreFormat.ts`, `fundTabs.ts`, **the route and router files and everything under `frontend/src/shell/**`** (the route `/explore/methodology` is Claude's), `components/ScoreChip.tsx` and its tests, `frontend/src/features/individual-fund/**` (including the older `overview/ScoreCard.tsx`; import `SectionState` only), `components/OverviewTab.tsx` and the other Overview cards (X4-16), `SortableTable` and the other shared pieces, `useExploreSection.ts` and the other foundation files, `backend/**` (including the methodology text file), the fixtures, and any existing screen or other card's component. A file you need outside the list is reported, not edited.

## 12. Commands

Only `wave-fe-check.sh ag-explore-x4-score test src/features/explore`, `types`, `lint src/features/explore`, and `build` at the end. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X4-26
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x4-score (branch ag/x4-score, cut from batch/x4). Read this packet top to bottom, then the red tests listed in section 10 (they are already on your branch; never edit them or any *.props.ts file; the layout tests L1 to L7 are the specification of the layout). This card is COMPOSED from named S25 regions (section 3): build exactly the composition the owner approved, nothing more. Show the tests failing, build only the allowed files until they pass (ScoreCard.tsx, MethodologyPage.tsx, and in ExploreFundPage.tsx only the Overview mount; never the route, never fundTabs.ts), run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. The mockup wins over every sentence in the packet where a mockup exists; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only. Every visible string comes from exploreScoreCardCopy or exploreMethodologyCopy by key: never type a string literal into a component; a string with no key is left out and reported. The card renders nothing while loading, on failure and when the score is off. Scores, weights and changes are the payload's strings: never recompute a score.
```

## Appendix A. Reference markup (verbatim, light)

### S25 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; Flexi Cap &rsaquo; <b>Meridian Flexi Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">ME</i><div><h1 style="font-size:16px">Meridian Flexi Cap Fund</h1><div class="m-tags"><span class="m-pill">Direct</span><span class="m-pill">Growth</span><span class="m-pill">Flexi Cap</span><span class="m-pill">Meridian Mutual Fund</span><span class="m-pill nw" style="background:var(--a-posbg);color:var(--a-postext)">&#10003; You already hold this fund</span></div></div></div><div style="display:flex;gap:6px"><span class="m-btn ol nw">&#9733; In watchlist</span><span class="m-btn ol">+ Compare (1 of 3)</span><span class="m-btn ol nw">&#9998; Note</span></div></div><div class="m-tabs"><div class="m-tl"><span class="m-tp on">Overview</span><span class="m-tp">Portfolio</span><span class="m-tp">Performance</span><span class="m-tp">Risk</span><span class="m-tp">AUM &amp; Flows</span><span class="m-tp">Fund Manager</span><span class="m-tp">Expenses</span><span class="m-tp">News</span><span class="m-tp">Scheme Details</span></div></div>
<div class="m-two" style="grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);margin-bottom:10px"><div>
<div class="m-card"><div class="m-ch"><h3>Fund at a glance</h3><span class="m-sub">as of 20 Nov 2026</span></div>
<div style="display:flex;gap:14px;align-items:baseline"><div style="font:700 24px 'DM Sans'">&#8377;84.21</div><b class="m-pos" style="font-size:11px">&#9650; 0.84% today</b><span class="m-note">NAV <span class="m-ico" title="info">i</span></span></div>
<p style="font-size:10.5px;margin:6px 0"><b>In simple words.</b> Invests in companies of any size across India, with no fixed split between large, mid and small. Its returns move with the stock market, so values can fall a lot in some years.</p>
<p class="m-note nw" style="background:var(--a-card);padding:6px 8px;border-radius:8px">&#9432; A NAV of &#8377;84 isn&rsquo;t cheaper or dearer than one of &#8377;840: it is just the price of one unit. Compare returns, not NAVs.</p></div>
<div class="m-tiles4" style="margin-top:8px"><div class="m-tile"><small>Fund size</small><b>&#8377;98,120 Cr</b><small>Oct 2026</small></div><div class="m-tile"><small>Expense ratio</small><b>0.63%</b><small>Direct plan</small></div><div class="m-tile"><small>Category rank</small><b>1 of 44</b><small>3Y return</small></div><div class="m-tile"><small>Riskometer</small><b>Very High</b><small>Oct 2026</small></div><div class="m-tile"><small>52W high / low</small><b>88.9 / 71.4</b><small>5% below high</small></div><div class="m-tile"><small>Min SIP</small><b>&#8377;100</b><small>Lumpsum &#8377;500</small></div><div class="m-tile nw"><small>&#8377;5,000 a month since launch</small><b class="m-pos">&#8377;22.6 L</b><small>invested &#8377;8.3 L &middot; open calculator</small></div><div class="m-tile"><small>Benchmark</small><b>Nifty 500 TRI</b><small>beats it by 3.1% (3Y)</small></div></div></div>
<div><div class="m-card"><div class="m-ch"><h3>Fund report card</h3><span class="m-sub">vs similar funds</span></div><table class="m-t">
<tr><td>Returns</td><td>Better than 82% of flexi cap funds (3Y)</td><td class="r"><b>Above avg</b></td></tr><tr><td>Consistency</td><td>Beat its benchmark in 7 of 10 rolling 3Y periods</td><td class="r"><b>High</b></td></tr><tr><td>Risk</td><td>Very High on the SEBI riskometer</td><td class="r"><b>Very High</b></td></tr><tr><td>Cost</td><td>Cheaper than 61% of similar funds</td><td class="r"><b>Average</b></td></tr><tr><td>Fund size</td><td>Among the largest in its category</td><td class="r"><b>Large</b></td></tr><tr><td>Manager</td><td>Managing this fund for 7 years</td><td class="r"><b>7 yrs</b></td></tr></table>
<p class="m-note" style="margin-top:6px">Neutral descriptions from comparison with similar funds, not advice. <a style="color:var(--a-postext);font-weight:700">How tags are set</a></p></div>
<div class="m-card nw" style="margin-top:8px"><div class="m-ch"><h3>Fit with your portfolio</h3><span class="m-sub">Family Combined</span></div><p style="font-size:10.5px;margin:0">You already hold this fund (Rahul, Priya). <b>18%</b> of its stocks overlap with the rest of your funds.</p></div></div></div>
<div class="m-card"><div class="m-ch"><h3>What changed this month</h3><span class="m-sub">Oct 2026 vs Sep 2026</span></div><div style="display:flex;gap:6px;flex-wrap:wrap"><span class="m-fchip">+ 3 new stocks</span><span class="m-fchip" style="background:var(--a-negbg);color:var(--a-negtext)">&minus; 2 stocks exited</span><span class="m-fchip">&#9650; Banking exposure up</span><span class="m-fchip" style="background:var(--a-negbg);color:var(--a-negtext)">&#9660; IT exposure down</span><span class="m-fchip" style="background:var(--a-card);color:var(--a-mut)">= Same fund manager</span><span class="m-fchip" style="background:var(--a-card);color:var(--a-mut)">= Expense ratio unchanged</span></div></div>
<p class="m-note" style="margin-top:8px">Every tab follows the same order: the plain answer first, then charts, then full tables behind &ldquo;Show all&rdquo;. No Simple/Detailed switch.</p></div></div></div></div></div><p class="m-disc">Fund names and prices are made up. In the app each fund house shows its official logo. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p>
```
