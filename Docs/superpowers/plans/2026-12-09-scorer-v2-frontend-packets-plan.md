# Scorer V2: Frontend Packets Plan (Antigravity lane)

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans (the orchestrator writes packets and gates them), with the `model-orchestration` skill. Read `2026-12-09-scorer-v2-master-plan.md` first. Antigravity reads only its own packet, never this plan.

**Goal:** Every surface that ever showed a score shows the V2 score, and each one looks exactly like the approved mockup, which is drawn from the Scorer V2 build plan page ("Where the score shows") and Explore's built score card.

**Architecture:** Explore already built `ScoreCard`, `ScoreChip` and `MethodologyPage` (`frontend/src/features/explore/components/`, with `*.props.ts` contracts and `fixtures/score.json` covering the card states). This plan reuses them: the fund page, Home, Other Analytics, mobile and the PDF consume the same payload shape from the backend (SB-10) and share these components instead of drawing new ones. Only the "Fund scores" table, the Home cards and the PDF section are new components.

**Tech Stack:** React, TypeScript, Vitest; live design tokens (`Docs/orchestration/explore-mockups/token-map.md`); `wave-fe-check.sh <lane> test` in WSL for checks.

**Spec:** build plan page sections "Where the score shows" and "Fund page card" (the card drawing, the state list, the risk-diagnostics line); decisions section 12 (approved copy); Explore built files named per card.

## Global Constraints

Master plan constraints apply. Frontend-specific:

- **The mockup wins.** If the mockup, a packet sentence and an owner decision disagree, stop and report. Never invent layout.
- Copy: approved list only (below). Never change built wording elsewhere. A string not on the list is a `TODO(copy)` that Claude gets approved by the owner before merge; the worker uses the exact placeholder the packet gives.
- No literal colours, sizes or radii; live tokens only; light and dark both; the host page's one-viewport fit rule is unchanged.
- No portfolio-level score number anywhere. No V1 component is touched until SF-6.
- Shell (sidebar, top bar) is the existing one and is not rebuilt.
- With `score_visible` false the API returns `{status: "unavailable", reason: "score_off"}`: every component renders nothing for it (no empty card, no placeholder) except where the packet says otherwise.

**Copy conflict found 9 Dec, DECIDED by the owner 9 Dec: the 3 Dec wording wins everywhere. The mockups SV1 to SV5 are drawn with it and are approved.** SF-1 therefore also changes Explore's built `exploreScoreCardCopy` (and its tests, and the Explore pages that render the card) to the 3 Dec list. Earlier text of this note, kept for the record: Explore's built score card (`exploreScoreCardCopy` in `exploreCopy.ts`, owner-approved 8 Dec, later than 3 Dec) words several strings differently from the 3 Dec list (for example "Sortino ratio" not "Sortino", "Rank {rank} of {peers} in {category}", "How the score works", "Not scored: needs at least 3 years of prices."). The card component is reused, so **the built wording wins on the card and the mockups draw it**; the 3 Dec list still governs strings the card does not have (group title, count line, "Being reviewed" is replaced by the built "Score held since {date} while new data is checked.").

**Approved copy (3 Dec, decisions section 12), verbatim:** Title "Unifolio Fund Score". Bands: Excellent, Good, Average, Below Average, Weak. Rank line "Rank {r} of {n} · {category}, {plan} plans · as of {date}". Bars: Rolling returns, Beats benchmark, Market capture, Information ratio, Sortino, Valuation, Cost. States: "Provisional: under 7 years of history, scored on 3 years"; "Only {n} funds in this group"; "Not computable: {metric}, set to neutral"; "Being reviewed"; "Not scored yet: our score covers diversified equity funds for now"; "Not scored: under 3 years of history"; "Not scored: fewer than 6 funds in this group"; "Not scored: too much data missing"; "Not scored: plan type unknown"; "Scored on the Growth plan of this fund". Group title "Fund scores"; count line "{k} of {n} funds scored; {m} not scored yet". Links: "How is this calculated". Weights line "Weights 20 · 15 · 25 · 10 · 15 · 10 · 5". Chips: DATA INCOMPLETE: {metric}, PROVISIONAL, SMALL PEER GROUP. The "up 1.2 since October" line and the bar raw-value sentences are drawn in the page as **mock text**: the worker uses the wording already built in `exploreCopy.ts` / `ScoreCard.tsx` (read it; do not rewrite it).

## Review Focus

Frontend-owned items of the master list: (4) **switch leak** per card: hidden payload renders nothing (test per card); (5) **IDCW and unknown plan** lines render exactly the approved strings (test in SF-1, SF-3). Added: **a fund with a long name or a 25-fund peer strip** must not overflow at 1280 px or 375 px (SF-1, SF-3, SF-4); **dark theme** contrast of the amber neutral bar and the band chips (SF-1, SF-3).

---

## Wave 0: Mockups (Claude, task SF-0) — gate G3

The packets are generated from mockups, so mockups come first. Output folders `Docs/orchestration/explore-mockups/SV1` to `SV5` (generated by `build_sv.py`, rendered by `render.py`, so the existing `packet_ref.py` and `make_packet.py` work unchanged), one set per surface, light and dark, built with the existing tooling (`explore-mockups/render.py`, `extract.py`, `packet_ref.py`, `token-map.md`); static HTML, no logic. The source of truth for content is the page's drawing and state list; the source for look is Explore's built `ScoreCard` and the live tokens.

| Set | Surface | States drawn (one file per state) |
|---|---|---|
| SV1 | Fund page Overview, score card | 1 ready (Good 77.7, rank 2 of 25, 7 bars); 2 provisional; 3 small peer group; 4 data incomplete (IR amber `50*`); 5 held ("Being reviewed"); 6 not scored × 5 reasons (one frame each text); 7 IDCW note; 8 risk diagnostics open |
| SV2 | Home, "Worth a look" | 1 chip beside a holding; 2 weak-fund card; 3 band-drop card |
| SV3 | Other Analytics, "Fund scores" group | 1 table, 9 funds (7 scored, 2 not scored yet); 2 long fund names; 3 empty (no held funds scored) |
| SV4 | Mobile Analytics "Your funds' scores" | 1 list, 9 funds; 2 not-scored rows |
| SV5 | PDF page "Fund scores" | 1 the page (print palette) |

- [ ] **Step 1:** Draw SV1 state 1 from the page's card drawing exactly: ring "77.7", title "Unifolio Fund Score · Good", rank line, **peer strip** (one dot per peer, this fund highlighted), seven bar rows (label left, bar, value right, the weights line below), "How is this calculated" link; then each state. The risk diagnostics block (max drawdown, up capture, down capture, alpha, beta, R², tracking error, TER against same-plan median in bps) is drawn as a closed disclosure under the card (open frame = state 8). **Owner decision O-SF1 (default shown, owner confirms in the mockup review):** under the card, not on the Risk tab.
- [ ] **Step 2:** Draw SV2 to SV5 from the surface table in the page, using the approved copy; Home card sentences are drawn with the drafted text and marked `TODO(copy)`.
- [ ] **Step 3:** Generate `.png` and `.tree.json` (`render.py`); run `test_packet_ref_strings.py`-style check that every string in the HTML is either in the approved copy or marked `TODO(copy)`.
- [ ] **Step 4: Owner review (G3).** Publish SV1 to SV5 as one artifact page (light and dark side by side) for the owner; wait for approval. Changes at this stage cost nothing; after G3 they cost a packet.

---

## Packet standard (every card, copied from the H4-18b packet's shape)

Claude generates the draft with `python Docs/orchestration/explore-mockups/make_packet.py <card-key>` after adding a CARDS entry (`sv2-<card>`), then fills the hand parts. A packet is **READY** only when: the red tests and contracts are on the lane branch (SB-17), the golden fixture is merged, G3 passed and the owner approved any composed screen. Sections, in order:

1. **Header:** worker Antigravity; folder `C:\Users\Dell\ag-sv2-<card>`; branch `ag/sv2-<card>` (cloned by Claude from `batch/sv2-<card>-rt` at the red-test commit); new folder and project.
2. **Status and parent:** this plan's card id; one-sentence scope; "builds only X; nothing else".
3. **Reference and "the mockup wins":** table (set, state, `.html`, `.png`, `.tree.json`); text dump command `python3 Docs/orchestration/explore-mockups/packet_ref.py <set> <state>`; the `.png` and `.tree.json` are git-ignored, Claude copies them into the worker's folder.
4. **What the user sees, top to bottom:** generated from the mockup tree (strings, elements, notes), numbered.
5. **Contracts:** the `*.props.ts` file, fixture path, api function, the host mount point (file and line to touch), and the exact list of files the worker may create or modify. Anything else is out of scope.
6. **Token map rows used** and the dark-theme notes.
7. **States and exact strings** (the card's table below).
8. **Do not:** touch V1 files, change built wording, add literal colours, rebuild the shell, add a portfolio number, add a loading spinner where the host has none.
9. **Acceptance:** targeted tests green (`wave-fe-check.sh ag-sv2-<card> test`); then the **fidelity gate block copied verbatim from the H4-18b packet's Acceptance section** (screenshots at the packet's viewports vs the mockup `.png`, light and dark, mobile 375 for SV4); the worker lists every difference it could not remove.
10. **Report format:** changed files, test counts, screenshots, differences, open questions, under 25 lines.

Claude's gate on return: Sonnet subagent gets the diff, the packet and the screenshots and answers pass/fail per section 4 line; failures go back to the same worker once. Antigravity on its fallback (usage out): Sonnet 5.5, then Gemini, then Claude does the card.

---

## Cards

### SF-1: Fund page score card (set SV1)

**Also in this card (owner decision 9 Dec):** change `exploreScoreCardCopy` in `frontend/src/features/explore/exploreCopy.ts` and the tests and fixtures that assert the old strings so the shared card uses the 3 Dec wording below ("Sortino", the full rank line with plan and date, "How is this calculated", the state lines, "Being reviewed", the weights line); the built `changeUp` / `changeDown` / `changeSame` lines, the peer-strip caption and the card sub-line stay as built. Update the owner-visible copy comment above it. Explore pages keep working with the new wording.

**Mount:** `frontend/src/features/individual-fund/overview/ScoreCard.tsx` (V1 card) is replaced by a thin wrapper rendering Explore's `components/ScoreCard` with the payload of `GET /fund-page/{schemeId}/score`; `StatBand.tsx` keeps its place and geometry. Files the worker may touch: `individual-fund/overview/ScoreCard.tsx`, `StatBand.tsx` (mount only), `ScoreCard.test.tsx`, a new `RiskDiagnostics.tsx` and its test, the fund page api hook for the score. V1's `FundScoreCard.tsx` and anything under `features/analytics/` are untouched until SF-6.

**Builds (top to bottom, from the page's drawing):**
1. Ring with the score to 1 dp and the band word; title "Unifolio Fund Score".
2. Rank line "Rank {r} of {n} · {category}, {plan} plans · as of {date}", then the change phrase (Explore's built wording); no rank line for provisional funds.
3. **Peer strip:** one dot per entry in `peer_scores`, this fund's dot highlighted and labelled with its score; neutral dots in `--ui-divider`; must not overflow with 25 dots at 375 px.
4. Seven bars in the fixed order (Rolling returns, Beats benchmark, Market capture, Information ratio, Sortino, Valuation, Cost), each: label, bar 0 to 100, value; a neutral (`neutral: true`) bar is amber, value shown `50*`, with "Not computable: {metric}, set to neutral" in its expansion. Each bar expands to its raw-value sentence (Explore's built wording).
5. Weights line "Weights 20 · 15 · 25 · 10 · 15 · 10 · 5" and the link "How is this calculated" to the existing methodology route.
6. Chips row when applicable: DATA INCOMPLETE: {metric} (one per incomplete metric), PROVISIONAL, SMALL PEER GROUP.
7. Risk diagnostics disclosure (closed by default): the eight display-only metrics from `display_only`; a value of `null` shows "—".

**State table (the `state` field and what shows):**

| state | Shows |
|---|---|
| ready | items 1 to 7 |
| provisional | "Provisional: under 7 years of history, scored on 3 years", no rank line, PROVISIONAL chip |
| small_peer_group | "Only {n} funds in this group", SMALL PEER GROUP chip |
| data_incomplete | amber `50*` bar(s), "Not computable: {metric}, set to neutral" |
| held | last published score with "Being reviewed" |
| not_scored | no ring; one line by `text_key`: under 3 years / fewer than 6 funds / too much data missing / plan type unknown / "Not scored yet: our score covers diversified equity funds for now" |
| idcw_growth_twin = true | add "Scored on the Growth plan of this fund" under the title |
| unavailable | render nothing |

**Red tests Codex writes (SB-17):** `ScoreCard.test.tsx` cases per state above using `fixtures/score.json` plus new fixtures `score_idcw.json`, `score_peer25.json`; `RiskDiagnostics.test.tsx` (closed by default, null shows "—"); `test_unavailable_renders_nothing`; a copy test that every visible string is in the approved list or Explore's built copy file.

### SF-2: Home chip and the two cards (set SV2)

**Mount:** `frontend/src/features/home/sections/WorthALook.tsx`, `worthCopy.ts`, the existing `scoreChip`; fixtures `fixtures/worth_*.json`. May touch: those files, their tests, new fixtures `worth_weak_v2.json`, `worth_band_drop.json`.

**Builds:** (1) the chip shows `Score: {band}` using Explore's `ScoreChip` (existing look); (2) the weak-fund card: existing card frame, headline "{Fund} scores Weak" is **`TODO(copy)`** (owner approves), one reason line from the payload field `reason_line` (backend SB-11), link to the fund page; (3) the band-drop card: same frame, body from payload field `drop_line` (SB-11), shows previous and current band chips. Card order and cap are unchanged (existing ordering rules); no card when the API returns none.

**Red tests:** `WorthALook.test.tsx` cases for the three fixtures; `test_no_card_when_hidden`; the copy test allows only `TODO(copy)` placeholders beyond the approved list.

### SF-3: "Fund scores" group on Other Analytics (set SV3)

**Mount:** `frontend/src/features/mutual-funds/other/ScorerGroup.tsx` is rewritten as `FundScoresGroup.tsx` (old file removed in SF-6, not here: keep it unmounted); `OtherAnalyticsPage.tsx` mounts the new group where the hidden group sat and **deletes the `SHOW_FUND_QUALITY_SCORES` flag use** at that mount (the constant itself dies in SF-6). May touch: `OtherAnalyticsPage.tsx`, `otherLogic.ts` (only the group list), `types.ts` (only the new payload type), the new component, tests, the api function for `GET /analytics/fund-scores`.

**Builds:** group title "Fund scores"; the count line "{k} of {n} funds scored; {m} not scored yet" above the table; a table, one row per held fund, **sorted by score descending, not-scored rows last**, columns **Fund · Member · Band · Score · Rank · Change · Flags**: Band is the chip with the band word; Score to 1 dp; Rank "{r} of {n}"; Change "+1.2" / "−0.8" (1 dp, signed) or "—"; Flags shows the SMALL PEER GROUP / PROVISIONAL / DATA INCOMPLETE chips. A not-scored row shows the approved reason line in the Band cell and "—" in Score, Rank and Change. **Each row opens the fund page** (the Overview with the card). IDCW rows show "Scored on the Growth plan of this fund" under the fund name. No portfolio number, no total row. Long names truncate with a title tooltip; at 375 px the page uses the mobile card (SF-4), not this table.

**Red tests:** `FundScoresGroup.test.tsx`: `renders_count_line_7_of_9_with_2_not_scored_yet`; `sorts_by_score_desc_unscored_last`; `not_scored_row_shows_reason_and_dashes`; `row_click_opens_fund_page`; `idcw_row_shows_growth_note`; `renders_nothing_when_unavailable`; `no_total_or_portfolio_row`.

### SF-4: Mobile "Your funds' scores" (set SV4)

**Mount:** `frontend/src/mobile/features/analytics/MobileAnalyticsView.tsx` (the scorer section near line 185 is replaced). May touch: that file, a new `MobileFundScores.tsx`, tests, fixtures.

**Builds:** heading "Your funds' scores"; the same count line; one row per held fund sorted by score descending: fund name, band chip, score, "Rank {r} of {n}"; not-scored rows show the reason line and no chip; tap opens the fund page. Uses the same payload and the same chip component as SF-3.

**Red tests:** `MobileFundScores.test.tsx`: count line, order, not-scored row, tap target, unavailable renders nothing.

### SF-5: PDF "Fund scores" section (set SV5)

**Mount:** `frontend/src/print/` (the M4 export renderer; see `Contents.tsx` for how a section is registered). May touch: a new `print/FundScoresPage.tsx`, `Contents.tsx` (add the entry **last**), `print.css` (new section styles only), tests. **Existing pages must stay identical (image comparison rule):** the worker runs the existing print image-comparison test and reports it unchanged.

**Builds:** a last section "Fund scores" with the count line and the same table as SF-3 in print styling (no chips animation, flat colours from the print palette, rows do not split across pages, header repeats); renders nothing and is omitted from the contents when `fund_scores` is null.

**Red tests:** `FundScoresPage.test.tsx`: table rows and count line; omitted when null; `Contents.test.tsx` gains `fund_scores_entry_is_last_and_conditional`.

### SF-7: Admin "Scorer review" page (set SV6) *(added 9 Dec, owner: yes, but do not hamper the manager's Admin changes)*

**Isolation rule:** the manager is editing the built Admin site in parallel. This card creates only a NEW folder `frontend/src/admin/features/scorer-review/` (page, api, copy, css, tests) built from the existing Admin parts (`ui/DataTable`, `ui/KpiTiles`, `ui/ReasonField`, `ui/Banner`; pattern: `features/quality/QualityPage.tsx`). **It never edits an existing Admin file.** The two shared lines (the `<Route path="scorer-review" ...>` in `AdminApp.tsx` and the sidebar entry in `shell/AdminSidebar.tsx`) are added by Claude at integration, after the manager's work is merged, so there is no conflict.
**Backend:** SB-9 (`/admin/api/scorer-v2/held`, `/publish`, `/keep`; permission `scorer.review`, owner only). **Mockups:** SV6 states 1 to 3 (list, confirm with a reason, empty); all wording is new and needs the owner's approval before the build merges. **Red tests:** Codex writes them after the SB-9 routes merge (same pattern as SF-3 to SF-5), then the packet is generated.

### SF-6: Retire V1 front end (Codex, after SF-1 to SF-5 are merged)

**Delete:** `features/analytics/FundScoreCard.tsx` (+test), `ScorerSection.tsx` (+test), `AnalyticsView.tsx`, `AnalyticsWrapper`, `print/PrintAnalyticsView.tsx` and the `/print/analytics` route in `main.tsx`; `mutual-funds/other/ScorerGroup.tsx` (+test, the unmounted old file) and the `SHOW_FUND_QUALITY_SCORES` constant; the dead `FundRanking*` types in both types files and `fundRanking` on the export payload type; `FundRankingSection` stays (it renders Performance Ranking) and may be renamed; `sectionGuard.test.tsx` loses the scorer cases. **Stays:** percentile tones in `otherLogic.ts` (lines 114 to 135), Performance Ranking, Category Average Comparison.

- [ ] **Step 1:** test first: the grep test in SB-16 already covers `frontend/src`; run it red. **Step 2:** delete; run `wave-fe-check.sh ex-sv2 test` once (background); fix fallout. **Step 3:** Sonnet list check; commit.

## Whole-batch front-end check (before R2)

One full front-end run; the `dataDates.test.ts` "as of" scan allow-list updated only if a new copy file needs it (with a comment, as for `exploreCopy.ts`); browser check of every state on staging with the flag on (the manager's QA block): SV1 all eight frames, SV3 with a real household, SV4 at 375 px, the PDF export with the new last page, Explore category page score columns with the flag on and off.
