"""Writes packet_cards_sv2.json: the three Antigravity cards for Scorer V2 (SF-3, SF-4, SF-5). Then: python make_packet.py <key>."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATE = "9 Dec 2026"
CUT = "batch/sv2 (merge 50a604f6 or later: the route, goldens, the 3 Dec card wording and the red tests are all there)"

COPY_NOTE = (
    "**Every visible string** comes from one of three places, never typed in a component: (1) `fundScoresCopy` and "
    "`fundScoresColumns` in `frontend/src/features/fund-scores/fundScoresLogic.ts` (group title, mobile heading, the seven "
    "column labels); (2) the helpers in the same file (`countLine`, `rankText`, `mobileRankText`, `changeText`, "
    "`notScoredLine`, `flagChips`); (3) the payload itself (fund names, member names, band words, scores) and "
    "`exploreScoreCardCopy` from `features/explore/exploreCopy.ts` for the not-scored reasons and the line "
    "`Scored on the Growth plan of this fund`. The approved 3 Dec wording is already there. **If the mockup shows a "
    "sentence that none of these produces, stop and report; never type it.** Money and ratios are decimal strings from the "
    "payload; do not `Number()` them (the only allowed `Number()` is none: this card draws no chart)."
)

TOKENS_NOTE = (
    "Colours, sizes and spacing come from tokens only (role table in `token-map.md`). The band is drawn as in the mockup: a small rounded **pill** holding the band word from the payload (`data-testid=\"score-band-pill\"`); "
    "it is a tiny presentational element you write inside the card's own file. **Explore's `ScoreChip` (the numeric ring) is NOT used here.** Pill colours: Excellent, Good, Average, Below Average and Weak map to the positive, soft-positive, neutral, warn and negative tokens "
    "(see `token-map.md`); if a band has no token, list it under `tokens escalated`, never a hex."
)

SHARED_TESTS = (
    "Shared tests that are already green and must stay green: `frontend/src/features/fund-scores/fundScoresLogic.test.ts`, "
    "`fundScoresCopy.test.ts`, `api.test.ts`. Fixtures (byte copies of the backend goldens; never edit): "
    "`features/fund-scores/fixtures/fund_scores.json` (7 of 9 scored), `fund_scores_hidden.json`, and the hand-built "
    "`fund_scores_long_names.json`. Types: `features/fund-scores/types.ts` (read-only)."
)

FORBIDDEN_COMMON = (
    "Forbidden: every test file (`*.test.*`), every `*.props.ts`, every fixture, `features/fund-scores/**`, "
    "`features/explore/**` (import from it, never edit it: especially `exploreCopy.ts`, `ScoreChip.tsx`), the V1 score "
    "files (`ScorerGroup.tsx`, `ScorerSection.tsx`, `FundScoreCard.tsx`, `SHOW_FUND_QUALITY_SCORES` stays declared; they are "
    "removed in a later task), `frontend/src/components/**`, `frontend/src/shell/**`, `frontend/src/lib/**`, "
    "`frontend/src/styles/**`, `frontend/package.json`, `backend/**`. A file you need outside the list is reported, not edited. "
    "**One exception to the test rule:** an EXISTING test that asserts the old V1 scorer section you replace (for example the line in `MobileAnalyticsView.test.tsx` that expects `Fund Quality Scorer & Composite Ratings`, or an `OtherAnalyticsPage` test that counts the hidden scorer group) may be edited ONLY to remove or redirect that one assertion; list each in your report. New red tests and contracts stay untouchable. "
    "**If `wsl.exe` cannot run from your sandbox, do not stop:** finish the build, state `tests: not run (WSL unavailable)` in the report and Claude runs them against your folder."
)


def card(key, **kw):
    return key, kw


cards = {}

# ---------------------------------------------------------------- SF-3
cards["sv2-fs-table"] = dict(
    id="SV2-SF-3",
    title='"Fund scores" group on Other Analytics (the table)',
    date=DATE,
    lane="sv2-fs-table",
    folder="C:\\Users\\Dell\\ag-sv2-fs-table",
    branch="sv2-fs-table",
    new_or_reuse="New folder and project (cloned by Claude from the lane, then the mockup pictures copied in)",
    cut_from=CUT,
    out="2026-12-09-sv2-sf3-fund-scores-table-packet.md",
    draft_note=(
        "READY once Claude has cloned `batch/sv2` into the folder above and copied the three SV3 pictures and trees in. "
        "The red tests, the contract (`FundScoresGroup.props.ts`), the shared module, the fixtures and the backend route "
        "`GET /analytics/fund-scores` are all on the branch. The owner approved the SV3 mockups and the 3 Dec wording on 9 Dec."
    ),
    parent=(
        "Plan card SF-3 (`Docs/superpowers/plans/2026-12-09-scorer-v2-frontend-packets-plan.md`). Backend: SB-10 "
        "`GET /analytics/fund-scores` (merged; goldens `backend/tests/golden/scorer_v2/fund_scores.json` and "
        "`fund_scores_hidden.json`). Red tests and contract: SB-17, Codex-9 (merged). **This card builds one new component, "
        "`features/mutual-funds/other/FundScoresGroup.tsx`, and mounts it in `OtherAnalyticsPage.tsx` in the place where the "
        "hidden V1 scorer group sits. Nothing else.**"
    ),
    states=[["SV3", 1], ["SV3", 2], ["SV3", 3]],
    route="`/portfolio/mutual-funds/other-analytics` (Other Analytics, desktop, 768 px and wider; below that the mobile list SF-4 is shown by the existing mobile view)",
    regions=(
        "Build ONLY the card titled `Fund scores` (everything below the page heading `Other Analytics` in the drawing). The "
        "shell (sidebar, top bar), the breadcrumb and the page heading are the existing ones.\n\n"
        "| Part | Taken from | Rule |\n|---|---|---|\n"
        "| Group title | `fundScoresCopy.groupTitle` | the existing `Group` wrapper in `OtherAnalyticsPage.tsx` draws the card and title; you render its children (see section 5) |\n"
        "| Count line | `countLine(data.counts)` | above the table, muted note style |\n"
        "| Table | one row per `data.rows` entry sorted immutably (copy first, never mutate the prop): score descending, rows without a score last, ties by `fund_name` then `scheme_id` (the test renders reversed rows and expects this order) | seven columns, labels from `fundScoresColumns` |\n"
        "| Fund cell | `row.fund_name` as a button | truncates with `title` = full name, `min-width:0`; under it, only when `row.idcw_growth_twin`, the line `exploreScoreCardCopy.growthTwin` |\n"
        "| Member | `row.member` | plain text |\n"
        "| Band | a small coloured **pill** holding `row.band` (`data-testid=\"score-band-pill\"`), as the mockup draws it; **not** Explore's numeric ring `ScoreChip` | a not-scored row shows `notScoredLine(row.text_key)` here and no pill |\n"
        "| Score | `row.score` string, 1 dp | `—` when null |\n"
        "| Rank | `rankText(row)` | `—` when null |\n"
        "| Change | `changeText(row)` | positive uses the positive token, negative the negative token, `—` neutral; sign is words and symbol, never colour alone |\n"
        "| Flags | `flagChips(row)` | one small chip per flag, warn tokens |\n\n"
        "No total row, no portfolio-level number, no heading other than the group title."
    ),
    strings_note=COPY_NOTE + "\n\nNew sentences in this card: **none**.",
    dom=(
        "Files: new `frontend/src/features/mutual-funds/other/FundScoresGroup.tsx` exporting `FundScoresGroup({ data, onOpenFund })` "
        "exactly as `FundScoresGroup.props.ts` says (read it: it is the contract and lists every `data-testid`). A semantic "
        "`<table>` with `<caption>` (visually hidden is fine; text = `fundScoresCopy.groupTitle`), `<th scope=\"col\">` headers, "
        "one `<tr>` per row. Test ids: `fund-scores-group` (root), `fund-scores-count`, `fund-scores-table`; per row "
        "`fund-scores-row-<scheme_id>`, `fund-scores-name-<scheme_id>` (the button), `-member-`, `-band-`, `-score-`, `-rank-`, "
        "`-change-`, `-flags-`, `-growth-` (the IDCW line). The fund-name button calls `onOpenFund(row.scheme_id)`; there is no "
        "other click target. When `data.status` is not `\"ready\"` render **nothing at all** (return `null`).\n\n"
        "**Mount** (`OtherAnalyticsPage.tsx`, the only edit there): replace the `{SHOW_FUND_QUALITY_SCORES && (<Group id=\"scorer\" ...><ScorerGroup /></Group>)}` "
        "block with an unconditional `<Group id=\"scorer\" index={1} title={fundScoresCopy.groupTitle} description=...>` holding "
        "`<FundScoresGroup data={...} onOpenFund={...} />`. Fetch with `fetchFundScores(scope)` from `@/features/fund-scores/api` "
        "using the same loading and error pattern as the neighbouring groups in that file and the scope the page already has; "
        "while loading or on error show what the neighbours show; when the payload is `unavailable` the **whole Group is omitted** "
        "(not an empty card) and the `index` of the groups below stays continuous (they used `SHOW_FUND_QUALITY_SCORES ? 2 : 1`; "
        "make it depend on whether this group is shown). The `description` is a sentence the owner has not approved: **leave it "
        "out** (pass no description if `Group` allows, else an empty string) and flag it under `strings flagged NEW`. "
        "`onOpenFund` navigates to `/explore/funds/${schemeId}` with the router's `navigate` (the Explore fund page, where the "
        "score card lives). Do **not** delete the `SHOW_FUND_QUALITY_SCORES` constant or the `ScorerGroup` import file; just stop "
        "using them at this mount (a later task removes them)."
    ),
    states_table=(
        "| State | Trigger (fixture) | What shows | Reference |\n|---|---|---|---|\n"
        "| ready, mixed | `fund_scores.json` | 7 of 9 funds scored; 2 not scored yet; 9 rows, scored first by score descending, then the two not-scored rows | SV3 state 1 |\n"
        "| long names | `fund_scores_long_names.json` | names truncate with a tooltip; nothing overflows the card or wraps the table out of its column | SV3 state 2 |\n"
        "| none scored | a payload with `counts` 0 of 2 and two not-scored rows | the count line `0 of 2 funds scored; 2 not scored yet` and two rows with the reason and dashes | SV3 state 3 |\n"
        "| IDCW | a row with `idcw_growth_twin: true` | the line `Scored on the Growth plan of this fund` under the fund name | not drawn: text from the helper |\n"
        "| hidden | `fund_scores_hidden.json` (`unavailable`, `score_off`) | nothing; the group is not in the page | none |\n"
        "| loading, error | the page's existing states | as the neighbouring groups | none |"
    ),
    layout_note=(
        "Measured at 1440 px from SV3 state 1. The table fills the card width; the Fund column takes the free space and the "
        "other six are content-width with `white-space:nowrap`; row height and cell padding come from the same tokens the other "
        "Other Analytics tables use (read `CostValuationGroup.tsx` and copy its table styling, **do not invent new CSS**). "
        "Numbers in Score, Rank and Change are right-aligned with tabular figures; text is left-aligned. Dark mode is correct when "
        "every colour is a token. The boxes below are for proportions only."
    ),
    a11y=(
        "Real `<table>`; `th scope=\"col\"`; the fund name is a real `<button>` (accessible name = the fund name) with the "
        "`--ui-focus` ring and the table's tab order is the visual order; the row is not itself a button. A not-scored row's reason "
        "is text, not an icon. Colour never carries meaning alone: the band is a word, the change has a sign. `prefers-reduced-motion` "
        "removes transitions. The truncated name keeps its full text in `title`."
    ),
    tests=(
        "Red tests (Codex-9, merged): `frontend/src/features/mutual-funds/other/FundScoresGroup.test.tsx` (the 7 plan cases plus "
        "`renders_nothing_when_unavailable`): `renders_count_line_7_of_9_with_2_not_scored_yet`, `sorts_by_score_desc_unscored_last`, "
        "`not_scored_row_shows_reason_and_dashes`, `row_click_opens_fund_page`, `idcw_row_shows_growth_note`, "
        "`renders_nothing_when_unavailable`, `no_total_or_portfolio_row`. Contract: `FundScoresGroup.props.ts`.\n\n" + SHARED_TESTS
    ),
    files=(
        "Allowed to create: `frontend/src/features/mutual-funds/other/FundScoresGroup.tsx`. Allowed to edit: "
        "`frontend/src/features/mutual-funds/other/OtherAnalyticsPage.tsx` (the scorer block and its group-index arithmetic only), "
        "`frontend/src/features/mutual-funds/other/otherLogic.ts` (only if the group list there needs the title; otherwise untouched). "
        "Nothing else.\n\n" + FORBIDDEN_COMMON
    ),
    commands=(
        "Only these, from the Ubuntu shell (the lane name resolves through the existing `ag-*` rule; the env variable points it at this "
        "laptop's folder):\n"
        "- `wsl.exe -d Ubuntu -- env UNIFOLIO_AG_ROOT=/mnt/c/Users/Dell bash \"/mnt/c/Users/Dell/ag-sv2-fs-table/Docs/orchestration/wave-fe-check.sh\" ag-sv2-fs-table test src/features/mutual-funds/other/FundScoresGroup.test.tsx` (first to show the 7 tests failing, then green);\n"
        "- the same with `test src/features/fund-scores src/features/mutual-funds/other` (shared tests and the neighbouring groups stay green);\n"
        "- the same with `types`, `lint src/features/mutual-funds/other`, and `build` at the end.\n"
        "No other command; no full suite."
    ),
    prompt=(
        "You are the front-end builder for Unifolio (Antigravity). Open the folder C:\\Users\\Dell\\ag-sv2-fs-table (branch ag/sv2-fs-table, "
        "cloned from batch/sv2). Read this packet top to bottom (Docs/orchestration/2026-12-09-sv2-sf3-fund-scores-table-packet.md), then "
        "frontend/src/features/mutual-funds/other/FundScoresGroup.props.ts and FundScoresGroup.test.tsx and the shared module "
        "frontend/src/features/fund-scores (they are on your branch; never edit tests, *.props.ts files, fixtures, the fund-scores folder "
        "or exploreCopy.ts). Show the 7 tests failing, then create FundScoresGroup.tsx and mount it in OtherAnalyticsPage.tsx as section 5 "
        "says, until they pass. The mockup (SV3 states 1 to 3) wins over every sentence in this packet; if it and a decision disagree, or a "
        "string or field is missing, stop and report. No literal colours, sizes or spacing: tokens only; no new copy: every string comes "
        "from the helpers and copy objects named in section 4. Run only the commands in section 12 and end with the ANTIGRAVITY REPORT "
        "block from section 13 with status \"done\"."
    ),
)

# ---------------------------------------------------------------- SF-4
cards["sv2-fs-mobile"] = dict(
    id="SV2-SF-4",
    title='Mobile "Your funds\u2019 scores"',
    date=DATE,
    lane="sv2-fs-mobile",
    folder="C:\\Users\\Dell\\ag-sv2-fs-mobile",
    branch="sv2-fs-mobile",
    new_or_reuse="New folder and project (cloned by Claude from the lane, then the mockup pictures copied in)",
    cut_from=CUT,
    out="2026-12-09-sv2-sf4-mobile-fund-scores-packet.md",
    draft_note=(
        "READY once Claude has cloned `batch/sv2` and copied the SV4 pictures in. Red tests, contract "
        "(`MobileFundScores.props.ts`), shared module and the route are on the branch. The owner approved SV4 and the wording on 9 Dec."
    ),
    parent=(
        "Plan card SF-4 (`Docs/superpowers/plans/2026-12-09-scorer-v2-frontend-packets-plan.md`). Same payload, helpers and chip as SF-3 "
        "(a separate card, built in parallel by another folder: do not touch `FundScoresGroup.tsx`; the contract type "
        "`MobileFundScoresProps` equals `FundScoresGroupProps`). **This card builds one new component, "
        "`mobile/features/analytics/MobileFundScores.tsx`, and mounts it in `MobileAnalyticsView.tsx` in place of the V1 scorer section. Nothing else.**"
    ),
    states=[["SV4", 1], ["SV4", 2]],
    route="the mobile Analytics view (375 px wide; the existing mobile analytics route)",
    regions=(
        "Build ONLY the card with the heading `Your funds\u2019 scores` (everything below the `Analytics` page title in the drawing).\n\n"
        "| Part | Taken from | Rule |\n|---|---|---|\n"
        "| Heading | `fundScoresCopy.mobileHeading` | card title |\n"
        "| Count line | `countLine(data.counts)` | muted note under the heading |\n"
        "| One list item per `data.rows` entry | sorted immutably as in SF-3: score descending, no-score rows last, ties by `fund_name` then `scheme_id` (copy first, never mutate the prop) | a semantic `<ul>`/`<li>` |\n"
        "| Left: fund name | `row.fund_name` as a button | bold, small, truncates with `title`; under it `mobileRankText(row)` (`Rank 1 of 23`) as a note; for an IDCW row `exploreScoreCardCopy.growthTwin` |\n"
        "| Right: band and score | the band **pill** (`data-testid=\"score-band-pill\"`, the word only), then `row.score` bold | a not-scored row shows `notScoredLine(row.text_key)` and **no pill** and no score |\n\n"
        "No total, no portfolio number, no flags column (flags are desktop and PDF only)."
    ),
    strings_note=COPY_NOTE + "\n\nNew sentences in this card: **none**.",
    dom=(
        "Files: new `frontend/src/mobile/features/analytics/MobileFundScores.tsx` exporting `MobileFundScores({ data, onOpenFund })` "
        "exactly as `MobileFundScores.props.ts` says (it lists every `data-testid`). Test ids: `mobile-fund-scores` (root, a `section` with "
        "`aria-labelledby`), `mobile-fund-scores-count`, `mobile-fund-scores-list`; per item `mobile-fund-scores-row-<scheme_id>`, "
        "`-name-`, `-band-`, `-score-`, `-rank-`, `-growth-`. The name is a real `<button>` calling `onOpenFund(row.scheme_id)`; the whole "
        "row's tap area is at least the same height as the neighbouring mobile rows. Non-ready payload: render nothing (`null`).\n\n"
        "**Mount** (`MobileAnalyticsView.tsx`, the only edit there): replace the `Section 4: Scorer` block (`<ScorerSection ... />`, near "
        "line 185) with `<MobileFundScores data={...} onOpenFund={...} />` fed by `fetchFundScores(scope)` from `@/features/fund-scores/api` "
        "with the same scope, loading and error pattern as the sections around it. `onOpenFund` navigates to `/explore/funds/${schemeId}`. "
        "Remove only the now-unused scorer state and handlers **in that file** (`scoreSummary`, `scoreLoading`, `handleOpenScoreModal` and "
        "their imports) if nothing else in the file uses them; if something does, leave it and report. Do not delete any other file."
    ),
    states_table=(
        "| State | Trigger (fixture) | What shows | Reference |\n|---|---|---|---|\n"
        "| ready, mixed | `fund_scores.json` | count line, seven scored rows then two not-scored rows | SV4 state 1 |\n"
        "| none scored | a payload with 0 of 2 | count line `0 of 2 funds scored; 2 not scored yet`, two reason rows, no chips | SV4 state 2 |\n"
        "| IDCW | `idcw_growth_twin: true` | growth line under the name | text from the helper |\n"
        "| hidden | `fund_scores_hidden.json` | nothing at all (the section is absent) | none |\n"
        "| loading, error | as the neighbouring sections | as the neighbours | none |"
    ),
    layout_note=(
        "Measured at 375 px from SV4 state 1: the card has the same inner padding as the other mobile analytics cards; each item is a "
        "flex row (`justify-content:space-between`, vertical centre, a hairline divider between items); the left block takes the free "
        "width with `min-width:0` and truncates the name; the right block is content-width and right-aligned. **No horizontal scroll at "
        "375 px**; check a 40-character fund name (`fund_scores_long_names.json`). Copy the row spacing and divider tokens from the "
        "neighbouring mobile list sections, do not invent CSS."
    ),
    a11y=(
        "Semantic list; the fund name is a real button with the `--ui-focus` ring; band is a word beside the chip; reduced motion removes "
        "transitions; the section has an accessible name from its heading; truncated names keep the full text in `title`."
    ),
    tests=(
        "Red tests (Codex-9, merged): `frontend/src/mobile/features/analytics/MobileFundScores.test.tsx` (count line, order, not-scored "
        "row, tap target, unavailable renders nothing, and the shared-logic cases). Contract: `MobileFundScores.props.ts`.\n\n" + SHARED_TESTS
    ),
    files=(
        "Allowed to create: `frontend/src/mobile/features/analytics/MobileFundScores.tsx`. Allowed to edit: "
        "`frontend/src/mobile/features/analytics/MobileAnalyticsView.tsx` (the scorer block and the scorer-only state it needs). Nothing else.\n\n"
        + FORBIDDEN_COMMON + " Also forbidden: `FundScoresGroup.tsx` and `OtherAnalyticsPage.tsx` (SF-3's files)."
    ),
    commands=(
        "Only these (Ubuntu shell):\n"
        "- `wsl.exe -d Ubuntu -- env UNIFOLIO_AG_ROOT=/mnt/c/Users/Dell bash \"/mnt/c/Users/Dell/ag-sv2-fs-mobile/Docs/orchestration/wave-fe-check.sh\" ag-sv2-fs-mobile test src/mobile/features/analytics/MobileFundScores.test.tsx` (first red, then green);\n"
        "- the same with `test src/mobile/features/analytics src/features/fund-scores` (existing mobile analytics tests stay green);\n"
        "- the same with `types`, `lint src/mobile/features/analytics`, and `build` at the end.\n"
        "No other command."
    ),
    prompt=(
        "You are the front-end builder for Unifolio (Antigravity). Open the folder C:\\Users\\Dell\\ag-sv2-fs-mobile (branch ag/sv2-fs-mobile, "
        "cloned from batch/sv2). Read this packet top to bottom (Docs/orchestration/2026-12-09-sv2-sf4-mobile-fund-scores-packet.md), then "
        "frontend/src/mobile/features/analytics/MobileFundScores.props.ts and MobileFundScores.test.tsx and the shared module "
        "frontend/src/features/fund-scores (on your branch; never edit tests, *.props.ts, fixtures, the fund-scores folder or exploreCopy.ts). "
        "Show the tests failing, then create MobileFundScores.tsx and mount it in MobileAnalyticsView.tsx as section 5 says, until they pass. "
        "The mockup (SV4 states 1 and 2) wins over every sentence here; if it and a decision disagree or a string is missing, stop and report. "
        "Tokens only; no new copy; no horizontal scroll at 375 px. Run only the commands in section 12 and end with the ANTIGRAVITY REPORT "
        "block from section 13 with status \"done\"."
    ),
)

# ---------------------------------------------------------------- SF-5
cards["sv2-fs-print"] = dict(
    id="SV2-SF-5",
    title='PDF "Fund scores" section',
    date=DATE,
    lane="sv2-fs-print",
    folder="C:\\Users\\Dell\\ag-sv2-fs-print",
    branch="sv2-fs-print",
    new_or_reuse="New folder and project (cloned by Claude from the lane, then the mockup picture copied in)",
    cut_from=CUT,
    out="2026-12-09-sv2-sf5-pdf-fund-scores-packet.md",
    draft_note=(
        "READY once Claude has cloned `batch/sv2` and copied the SV5 picture in. Red tests, contract (`FundScoresPage.props.ts`), "
        "the shared module and the optional `fund_scores` field on the export payload type are on the branch. **The backend part that "
        "fills `fund_scores` in the export payload is a later task (SB-13): until then the payload field is absent, so this section is "
        "omitted from every PDF; that is correct.**"
    ),
    parent=(
        "Plan card SF-5 (`Docs/superpowers/plans/2026-12-09-scorer-v2-frontend-packets-plan.md`). The M4 PDF export renderer lives in "
        "`frontend/src/print/`. **This card builds one new component, `print/FundScoresPage.tsx`, registers it as the LAST section in "
        "`Contents.tsx` and mounts it in `PrintReport.tsx`. Existing pages must stay identical** (the existing print image-comparison "
        "tests are the proof; run them and report them unchanged)."
    ),
    states=[["SV5", 1]],
    route="no route: the last section of the print route's report (A4 portrait, 794 px page width in the drawing; page 12 in the drawing is only an example number)",
    regions=(
        "Build ONLY the section body: the heading `Fund scores`, the count line and the table. The running header (`Portfolio report`, "
        "`Page 12`) is the existing one (`RunningHeader.tsx`) and is not rebuilt.\n\n"
        "| Part | Taken from | Rule |\n|---|---|---|\n"
        "| Heading | `fundScoresCopy.groupTitle` | use the existing `SectionHeading`/`TabHeading` pattern the other sections use, with its marker (`[[sec:fund-scores]]`, same convention as `[[sec:notes]]`) |\n"
        "| Count line | `countLine(data.counts)` | muted |\n"
        "| Table | the same seven columns and rules as SF-3 (`fundScoresColumns`, payload order, helpers) | print styling: flat colours from the print palette, no animation, no buttons (the fund name is plain text), `thead` repeats on every page, `tr` never splits across pages |\n"
        "| Band | the same flat band **pill** (`data-testid=\"score-band-pill\"`) in the print palette | a not-scored row shows the reason, no pill |\n"
        "| Flags | `flagChips(row)` | flat chips |\n\n"
        "No total, no portfolio number."
    ),
    strings_note=COPY_NOTE + "\n\nNew sentences in this card: **none**.",
    dom=(
        "Files: new `frontend/src/print/FundScoresPage.tsx` exporting `FundScoresPage({ data })` as `FundScoresPage.props.ts` says (it lists "
        "every `data-testid`): `print-fund-scores`, `print-fund-scores-count`, `print-fund-scores-table`, per row "
        "`print-fund-scores-{row,name,member,band,score,rank,change,flags,growth}-<scheme_id>`. `data` of `null`, `undefined` or a non-ready "
        "payload renders nothing and no marker. A semantic table with `th scope=\"col\"`.\n\n"
        "**Contents** (`Contents.tsx`): add the optional `fund_scores` prop and one **final** entry titled `Fund scores` (after Notes) only "
        "when the payload is ready; null, omitted or hidden leaves the entries exactly as today (the new test "
        "`fund_scores_entry_is_last_and_conditional` pins this; read how the other entries are registered first and copy the pattern). "
        "**Mount** (`PrintReport.tsx`): after the Notes block, render `<FundScoresPage data={payload.fund_scores} />` when "
        "`payload.fund_scores` is ready, wrapped in the same `data-print-*` wrapper and `[[sec:...]]` marker convention the Notes block uses, and "
        "pass `fund_scores` to the Contents call. **Print palette:** reuse the `--print-*` tokens listed in the contract; add the section's "
        "few styles to `print.css`-equivalent file the other pages use (find it; new rules only, never edit existing ones)."
    ),
    states_table=(
        "| State | Trigger | What shows | Reference |\n|---|---|---|---|\n"
        "| ready | `fund_scores.json` as `data` | heading, count line, the nine-row table | SV5 state 1 |\n"
        "| omitted | `null`, `undefined` or the hidden payload | nothing, and no Contents entry | none |\n"
        "| long table | more rows than one page | rows never split; the header row repeats on the next page | print rule |"
    ),
    layout_note=(
        "Measured from SV5 state 1 (page width 794 px, 36 px page padding): the table spans the content width; same column order as the "
        "desktop table; numbers right-aligned; font sizes from the print type scale used by `NotesPage.tsx` and the other print tables "
        "(copy their table CSS, do not invent). The drawing is light only: print has no dark mode."
    ),
    a11y=(
        "Semantic table with column headers (the PDF is tagged by the renderer); no interactive controls; band is a word beside the flat chip; "
        "colour is never the only carrier (signed change, words)."
    ),
    tests=(
        "Red tests (Codex-9, merged): `frontend/src/print/FundScoresPage.test.tsx` (table rows and count line; omitted when null) and "
        "`frontend/src/print/Contents.test.tsx` (`fund_scores_entry_is_last_and_conditional`). Existing print tests that must stay green and "
        "**unchanged**: every other `print/*.test.tsx`, including the image-comparison (assembly) tests; report their result. Contract: "
        "`FundScoresPage.props.ts`.\n\n" + SHARED_TESTS
    ),
    files=(
        "Allowed to create: `frontend/src/print/FundScoresPage.tsx` (and one new CSS file or new rules in the print stylesheet the other pages use). "
        "Allowed to edit: `frontend/src/print/Contents.tsx` (the optional prop and the last entry), `frontend/src/print/PrintReport.tsx` (the one mount "
        "after Notes and passing the prop). Nothing else.\n\n" + FORBIDDEN_COMMON
        + " Also forbidden: every other `print/*` component and stylesheet rule that exists today."
    ),
    commands=(
        "Only these (Ubuntu shell):\n"
        "- `wsl.exe -d Ubuntu -- env UNIFOLIO_AG_ROOT=/mnt/c/Users/Dell bash \"/mnt/c/Users/Dell/ag-sv2-fs-print/Docs/orchestration/wave-fe-check.sh\" ag-sv2-fs-print test src/print/FundScoresPage.test.tsx src/print/Contents.test.tsx` (first red, then green);\n"
        "- the same with `test src/print src/features/fund-scores` (all existing print tests stay green and unchanged);\n"
        "- the same with `types`, `lint src/print`, and `build` at the end.\n"
        "No other command."
    ),
    prompt=(
        "You are the front-end builder for Unifolio (Antigravity). Open the folder C:\\Users\\Dell\\ag-sv2-fs-print (branch ag/sv2-fs-print, "
        "cloned from batch/sv2). Read this packet top to bottom (Docs/orchestration/2026-12-09-sv2-sf5-pdf-fund-scores-packet.md), then "
        "frontend/src/print/FundScoresPage.props.ts, FundScoresPage.test.tsx, the new case in Contents.test.tsx and the shared module "
        "frontend/src/features/fund-scores (on your branch; never edit tests, *.props.ts, fixtures, the fund-scores folder or exploreCopy.ts). "
        "Show the tests failing, then create FundScoresPage.tsx, register it last in Contents.tsx and mount it in PrintReport.tsx as section 5 "
        "says, until they pass, with every existing print test still green and unchanged. The mockup (SV5 state 1) wins over every sentence "
        "here; if it and a decision disagree or a string is missing, stop and report. Print tokens only; no new copy. Run only the commands in "
        "section 12 and end with the ANTIGRAVITY REPORT block from section 13 with status \"done\"."
    ),
)

exec((HERE / "sv2_cards_sf12.py").read_text(encoding="utf-8"))

out = HERE / "packet_cards_sv2.json"
out.write_text(json.dumps(cards, indent=1, ensure_ascii=False), encoding="utf-8")
print("wrote", out, list(cards))
