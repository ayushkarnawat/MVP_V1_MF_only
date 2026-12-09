# Cards SF-1 and SF-2; exec'd by build_sv2_cards.py (shares its constants).
COPY_NOTE_12 = (
    "**Every visible string** is produced by existing code: the Explore card's own copy (`exploreScoreCardCopy`, 3 Dec wording, merged), "
    "the new `riskDiagnosticsCopy.ts` and the payload. **If the mockup shows a sentence that none of these produces, stop and report; never type it.** "
    "Strings marked `TODO(copy)` in the mockup or in a copy file are owner-approval items: build them exactly as the copy file holds them and list each under `strings flagged NEW`."
)

cards["sv2-fs-card"] = dict(
    id="SV2-SF-1",
    title="Fund page score card: mount Explore's card and add Risk diagnostics",
    date=DATE,
    lane="sv2-fs-card",
    folder="C:\\Users\\Dell\\ag-sv2-fs-card",
    branch="sv2-fs-card",
    new_or_reuse="New folder and project (cloned by Claude from the lane, then the mockup pictures copied in)",
    cut_from=CUT + "; also needs the red-test lane `batch/sv2-rt-sf12` merged (Claude does this before cloning)",
    out="2026-12-09-sv2-sf1-fund-page-score-card-packet.md",
    draft_note=(
        "**DRAFT until the red tests of lane `batch/sv2-rt-sf12` (Codex-10) are merged into `batch/sv2`; Claude then cuts the folder and says READY.** "
        "The card itself already exists and is tested: Explore's `components/ScoreCard.tsx` (rings, peer strip, seven bars, weights line, "
        "chips, every state, the 3 Dec wording). **Your job is small: mount it on the portfolio fund page in place of the V1 card, and build the one new "
        "piece, the closed `Risk diagnostics` block under it.** You do not redraw the card."
    ),
    parent=(
        "Plan card SF-1 (`Docs/superpowers/plans/2026-12-09-scorer-v2-frontend-packets-plan.md`). Backend: the existing Explore score route "
        "`GET /explore/funds/{id}/score` (`display_only` holds the eight diagnostics). Red tests and contracts: SB-17 for SF-1, Codex-10 (handoff "
        "`Docs/orchestration/2026-12-09-sv2-codex10-rt-sf1-sf2-handoff.md`). **This card creates `individual-fund/overview/FundScoreSection.tsx` and "
        "`RiskDiagnostics.tsx`, and changes one mount line in `StatBand.tsx`. Nothing else.**"
    ),
    states=[["SV1", 1], ["SV1", 9], ["SV1", 2], ["SV1", 5], ["SV1", 8]],
    route="`/portfolio/mutual-funds/:schemeId` (the portfolio fund page, Overview tab)",
    regions=(
        "In every SV1 drawing the page frame (breadcrumb, fund header, tabs Overview / Performance / Risk, the `Existing Overview content (unchanged)` strip) is the existing page and is **not rebuilt**. Build ONLY what sits under that strip:\n\n"
        "| Part | Taken from | Rule |\n|---|---|---|\n"
        "| The score card (ring, title, rank line, change line, peer strip, seven bars, weights line, `How is this calculated`, chips, state lines) | Explore's `ScoreCard` | **not drawn by you**: render `<ScoreCard schemeId={schemeId} />` unchanged; compare your running page with SV1 states 1, 2, 5 and 8 and report any difference you cannot remove (do NOT edit the card) |\n"
        "| `Risk diagnostics` block | `riskDiagnosticsCopy.title`, `RiskDiagnostics` | a closed disclosure directly under the card; opened it lists eight rows (SV1 state 9) |\n"
        "| Rows | `riskDiagnosticsCopy.labels` and `formatDiagnostic(key, value)` | label left, value right; `—` for null |\n\n"
        "Which states you must see on the page: ready (state 1), provisional (2), held / `Being reviewed` (5), IDCW Growth twin (8), diagnostics open (9). The not-scored lines and the other states are the card's own and already tested."
    ),
    strings_note=COPY_NOTE_12 + "\n\nNew sentences in this card: the title and eight labels in `riskDiagnosticsCopy.ts` (all `TODO(copy)`, owner approval pending).",
    dom=(
        "Files: new `frontend/src/features/individual-fund/overview/FundScoreSection.tsx` exporting `FundScoreSection({ schemeId })` as `FundScoreSection.props.ts` says (read it: it is the contract and lists the test ids `fund-score-section`, `risk-diagnostics`, `risk-diagnostics-toggle`, `risk-diagnostics-row-<key>`); new `RiskDiagnostics.tsx` exporting `RiskDiagnostics({ displayOnly })` as its props file says: a real `<button type=\"button\" aria-expanded>` toggle labelled with the title, the panel closed by default, a definition-list or two-column table of the eight rows in key order. `displayOnly` empty or missing: render nothing. Unavailable payload: `FundScoreSection` renders nothing at all (not even the diagnostics).\n\n"
        "**Mount** (`StatBand.tsx`, the only edit there): replace `{mode === \"portfolio\" && <ScoreCard score={score} />}` (line ~326) with `{mode === \"portfolio\" && <FundScoreSection schemeId={...} />}` using the scheme id StatBand already has access to (the props file says where it comes from). Do not remove the V1 `ScoreCard.tsx` file or its import elsewhere; just stop using it at this mount. Keep StatBand's geometry: the card sits where the V1 card sat."
    ),
    states_table=(
        "| State | Trigger (fixture) | What shows | Reference |\n|---|---|---|---|\n"
        "| ready + diagnostics | `fixtures/score_ready_with_diagnostics.json` | the card, then `Risk diagnostics` closed | SV1 state 1 |\n"
        "| diagnostics open | click the toggle | eight rows | SV1 state 9 |\n"
        "| provisional, held, IDCW twin | the card's own states | as the card draws them | SV1 states 2, 5, 8 |\n"
        "| a diagnostic is null | `display_only` value null | `—` in that row | none |\n"
        "| unavailable | `fixtures/score_unavailable.json` | nothing | none |"
    ),
    layout_note=(
        "The card's geometry is Explore's (do not touch). The diagnostics block: full card width, the same card background and radius tokens as the score card, "
        "a header row (title left, chevron right, `▸` closed / `▾` open drawn with the icon the other disclosures on the page use), rows with a hairline between them, "
        "value right-aligned with tabular figures. Measured proportions are in the boxes below (state 9)."
    ),
    a11y=(
        "The toggle is a real button with `aria-expanded` and `aria-controls`; the focus ring is `--ui-focus`; the closed panel is not in the tab order or accessibility tree; "
        "values are text; reduced motion removes the open/close transition."
    ),
    tests=(
        "Red tests (Codex-10, to be merged): `FundScoreSection.test.tsx`, `RiskDiagnostics.test.tsx`, `StatBand.scorev2.test.tsx`; green and unchanged: `riskDiagnosticsLogic.test.ts`, `riskDiagnosticsCopy.test.ts`, "
        "Explore's `components/ScoreCard.test.tsx`, `StatBand.test.tsx`, `StatBand.explore.test.tsx`, `StatBand.debt.test.tsx`. Fixtures are in `individual-fund/overview/fixtures/` (never edit)."
    ),
    files=(
        "Allowed to create: `frontend/src/features/individual-fund/overview/FundScoreSection.tsx`, `RiskDiagnostics.tsx`. Allowed to edit: `frontend/src/features/individual-fund/overview/StatBand.tsx` (the one mount line and its import). Nothing else.\n\n"
        + FORBIDDEN_COMMON.replace("`features/explore/**` (import from it, never edit it: especially `exploreCopy.ts`, `ScoreChip.tsx`)", "`features/explore/**` (import from it, never edit it: especially `ScoreCard.tsx`, `ScoreChip.tsx`, `exploreCopy.ts`)")
        + " Also forbidden: `riskDiagnosticsLogic.ts`, `riskDiagnosticsCopy.ts` (Codex wrote them; import them)."
    ),
    commands=(
        "Only these (Ubuntu shell):\n"
        "- `wsl.exe -d Ubuntu -- env UNIFOLIO_AG_ROOT=/mnt/c/Users/Dell bash \"/mnt/c/Users/Dell/ag-sv2-fs-card/Docs/orchestration/wave-fe-check.sh\" ag-sv2-fs-card test src/features/individual-fund/overview/FundScoreSection.test.tsx src/features/individual-fund/overview/RiskDiagnostics.test.tsx src/features/individual-fund/overview/StatBand.scorev2.test.tsx` (first red, then green);\n"
        "- the same with `test src/features/individual-fund/overview src/features/explore/components/ScoreCard.test.tsx` (existing tests stay green);\n"
        "- the same with `types`, `lint src/features/individual-fund/overview`, and `build` at the end.\n"
        "No other command."
    ),
    prompt=(
        "You are the front-end builder for Unifolio (Antigravity). Open the folder C:\\Users\\Dell\\ag-sv2-fs-card (branch ag/sv2-fs-card, cloned from batch/sv2). "
        "Read this packet top to bottom (Docs/orchestration/2026-12-09-sv2-sf1-fund-page-score-card-packet.md), then FundScoreSection.props.ts, RiskDiagnostics.props.ts and their tests in "
        "frontend/src/features/individual-fund/overview (on your branch; never edit tests, *.props.ts, fixtures, riskDiagnosticsLogic.ts, riskDiagnosticsCopy.ts, any file under features/explore or exploreCopy.ts). "
        "Show the new tests failing, then create FundScoreSection.tsx and RiskDiagnostics.tsx and change the one mount in StatBand.tsx until they pass. Explore's ScoreCard is reused unchanged: do not redraw it. "
        "The mockup (SV1 states 1, 2, 5, 8 and 9) wins over every sentence here; if it and a decision disagree or a string is missing, stop and report. Tokens only; no new copy. "
        "Run only the commands in section 12 and end with the ANTIGRAVITY REPORT block from section 13 with status \"done\"."
    ),
)

cards["sv2-fs-home"] = dict(
    id="SV2-SF-2",
    title="Home: score chip, weak-fund card and band-drop card",
    date=DATE,
    lane="sv2-fs-home",
    folder="C:\\Users\\Dell\\ag-sv2-fs-home",
    branch="sv2-fs-home",
    new_or_reuse="New folder and project (cloned by Claude from the lane, then the mockup pictures copied in)",
    cut_from=CUT + "; also needs the red-test lane `batch/sv2-rt-sf12` merged (Claude does this before cloning)",
    out="2026-12-09-sv2-sf2-home-score-cards-packet.md",
    draft_note=(
        "**DRAFT until the red tests of lane `batch/sv2-rt-sf12` (Codex-10) are merged into `batch/sv2`; Claude then cuts the folder and says READY.** "
        "The backend (SB-11) is merged: Home cards now come from the monthly score. **The two headlines are `TODO(copy)`: the owner has not approved them; build them from `worthCopy.ts` exactly as Codex wrote them.**"
    ),
    parent=(
        "Plan card SF-2 (`Docs/superpowers/plans/2026-12-09-scorer-v2-frontend-packets-plan.md`). Backend SB-11 (merged): card kinds `weak_fund` (with `evidence.band`, `score`, `reason_line`) and the new `band_drop` "
        "(`evidence.band`, `previous_band`, `score`, `drop_line`); examples `backend/tests/fixtures/home/worth_weak_v2.json`, `worth_band_drop.json`. Red tests and contracts: Codex-10 (handoff `Docs/orchestration/2026-12-09-sv2-codex10-rt-sf1-sf2-handoff.md`). "
        "**This card changes `home/sections/WorthALook.tsx` only (the chip, the weak-fund card and the new band-drop card). Nothing else.**"
    ),
    states=[["SV2", 1], ["SV2", 2], ["SV2", 3]],
    route="`/home` (the \"Worth a look\" section)",
    regions=(
        "The Home page frame and every other Home section are existing and untouched. Build ONLY inside `Worth a look`:\n\n"
        "| Part | Taken from | Rule |\n|---|---|---|\n"
        "| Score chip (SV2 state 1) | `scoreChip(card)` from `worthCopy.ts` (now `Score: {evidence.band}`) | the existing chip look and position on a card; uses Explore's `ScoreChip` look where the card already does |\n"
        "| Weak-fund card (state 2) | headline `weakHeadline(name)`, a `Weak` band chip, the reason line `evidence.reason_line`, an `Open fund` link | the existing card frame, spacing and link style |\n"
        "| Band-drop card (state 3) | headline `bandDropHeadline(name)`, two band chips `evidence.previous_band` → `evidence.band` with the arrow, the line `evidence.drop_line`, an `Open fund` link | same frame as the weak-fund card |\n\n"
        "Card order, the card cap and the empty state are unchanged (existing rules in the component); a `band_drop` card sorts where the backend sends it."
    ),
    strings_note=(
        "Visible strings: the two headlines and the chip word from `worthCopy.ts` (marked `TODO(copy)` by Codex), the existing `Open fund` text, and the payload's own lines (`reason_line`, `drop_line`, band words, fund name). "
        "**Never type a sentence in the component.** If the mockup shows anything else, stop and report. New sentences: the two headlines and the `band_drop` chip word (all `TODO(copy)`)."
    ),
    dom=(
        "Edit `frontend/src/features/home/sections/WorthALook.tsx` only. Use the contract `WorthScoreCards.props.ts` for the exact markup hooks (`worth-card-<kind>`, `worth-card-reason`, `worth-card-drop-line`, "
        "`worth-card-band-from`, `worth-card-band-to`, `worth-card-open-fund`). The weak-fund card reuses the current weak card's frame and `Open fund` link; the band-drop card is the same frame with the two chips and the arrow (`→` as text with `aria-hidden`, and a visually hidden `from {previous} to {band}` is NOT allowed because it is new copy: instead put the previous and current band words inside the two chips and give the pair `role=\"group\"` with `aria-label` built from the payload words joined by the arrow glyph only). "
        "The card text switch (`worthCopy.ts` around line 44) already handles the kinds (Codex wrote it); you only render. Unknown kinds keep the existing fallback."
    ),
    states_table=(
        "| State | Trigger (fixture) | What shows | Reference |\n|---|---|---|---|\n"
        "| chip | a card with the band in evidence | `Score: Good` chip | SV2 state 1 |\n"
        "| weak fund | `fixtures/worth_weak_v2.json` | headline, `Weak` chip, reason line, link | SV2 state 2 |\n"
        "| band drop | `fixtures/worth_band_drop.json` | headline, `Good` → `Average` chips, drop line, link | SV2 state 3 |\n"
        "| none or hidden | `fixtures/worth_none.json` | the existing empty behaviour (no card) | none |"
    ),
    layout_note=(
        "Same card frame, padding, radius and typography tokens as the existing Worth a look cards (read `WorthALook.tsx` and reuse its classes: do not invent). The two chips in the band-drop card sit on one line with a small arrow between them. "
        "Measured proportions are in the boxes below."
    ),
    a11y=(
        "The cards keep their current semantics (list, links); `Open fund` is a real link with the focus ring; band is a word inside each chip; the arrow is decorative (`aria-hidden`)."
    ),
    tests=(
        "Red tests (Codex-10, to be merged): `frontend/src/features/home/sections/WorthALook.scorev2.test.tsx` (`weak_card_shows_headline_reason_and_open_fund_link`, `band_drop_card_shows_previous_and_current_band_and_drop_line`, `chip_shows_score_band_word`, `no_card_when_hidden_or_none`, `band_drop_and_weak_cards_keep_existing_order_and_cap`); green and unchanged: `WorthALook.test.tsx`, `worthCopy.test.ts` and the other Home section tests. Fixtures in `home/fixtures/` (never edit)."
    ),
    files=(
        "Allowed to edit: `frontend/src/features/home/sections/WorthALook.tsx`. Nothing else.\n\n"
        + FORBIDDEN_COMMON
        + " Also forbidden: `worthCopy.ts`, `types.ts` and the Home fixtures (Codex wrote them), every other file under `features/home`."
    ),
    commands=(
        "Only these (Ubuntu shell):\n"
        "- `wsl.exe -d Ubuntu -- env UNIFOLIO_AG_ROOT=/mnt/c/Users/Dell bash \"/mnt/c/Users/Dell/ag-sv2-fs-home/Docs/orchestration/wave-fe-check.sh\" ag-sv2-fs-home test src/features/home/sections/WorthALook.scorev2.test.tsx` (first red, then green);\n"
        "- the same with `test src/features/home` (everything else in Home stays green);\n"
        "- the same with `types`, `lint src/features/home`, and `build` at the end.\n"
        "No other command."
    ),
    prompt=(
        "You are the front-end builder for Unifolio (Antigravity). Open the folder C:\\Users\\Dell\\ag-sv2-fs-home (branch ag/sv2-fs-home, cloned from batch/sv2). "
        "Read this packet top to bottom (Docs/orchestration/2026-12-09-sv2-sf2-home-score-cards-packet.md), then frontend/src/features/home/WorthScoreCards.props.ts (if it is elsewhere, the packet's section 5 says where) and WorthALook.scorev2.test.tsx "
        "(on your branch; never edit tests, *.props.ts, fixtures, worthCopy.ts, types.ts or exploreCopy.ts). Show the new tests failing, then change WorthALook.tsx until they pass: the chip, the weak-fund card and the band-drop card. "
        "The mockup (SV2 states 1 to 3) wins over every sentence here; if it and a decision disagree or a string is missing, stop and report. Tokens only; no new copy. "
        "Run only the commands in section 12 and end with the ANTIGRAVITY REPORT block from section 13 with status \"done\"."
    ),
)
