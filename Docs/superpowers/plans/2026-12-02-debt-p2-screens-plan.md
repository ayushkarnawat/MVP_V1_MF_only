# Debt P2: Debt Fund Page and "Your Debt" (W3, W4) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax. Read `2026-12-02-debt-funds-master-plan.md` first, then `Docs/orchestration/wave-common-rules.md`. Packets follow `2026-12-01-mf-antigravity-packet-standard.md` with the debt reference in `Docs/orchestration/debt-mockups/`.

**Goal:** A debt fund's page shows what a debt investor looks for (yield, duration, maturity, credit quality, bond holdings) instead of three empty equity cards, and the Allocation tab gets a "Your debt" card for the whole family (fixes N5).

**Architecture:** Additive fields on the existing composition and look-through responses, built from the P1 data; two front-end groups of components drawn from the mockups. The equity fund page is unchanged. Every number says where it comes from and every unknown says why.

**Tech Stack:** FastAPI, SQLAlchemy, Pydantic, pytest; React, TypeScript, Vitest, tokens, lucide-react.

**Spec:** `Docs/orchestration/2026-11-28-debt-funds-plan.html` v3: N5, N13 (note), sections 6 W3 and W4 (with detail tables), 9 mockups `FP`, `AL`, `UK`, 11 (unknown reasons), decisions Q16, Q25, Q26, Q43.

## Global Constraints

Inherits the master plan's. Specific: old composition fields stay and an equity fund's response is unchanged (contract test); the rate estimate is labelled "an estimate, not a forecast" and uses modified duration only (Q16); a debt fund's score card reads "Not scored yet" with the 3 Dec wording above (Q25; Scorer V2.0 does not score debt); weighted numbers are value-weighted over funds that have the number, with the coverage shown ("8 of 9 debt funds"); "Your debt" is hidden, not zero, for a member with no debt funds; the standard line and the "Data as on" strip appear as on every analytics screen; no new dependency; phone UI out of scope. Front-end fixtures are wire samples captured from the real routes (master Task M5), never invented shapes, and every API path is checked by `check_wire.py` (MF release problems 4 and 7).

## Review Focus

1. **Partial data shown as complete:** a month whose file is late. [Tasks 4, 7: each card states its date and source]
2. **Weights that lie:** a weighted YTM that ignores funds with no yield. [Task 7]
3. **Family equals members:** the debt total of the family is the sum of the members. [Task 7]
4. **Equity pages unchanged:** the composition response for an equity fund is identical field for field. [Task 3]
5. **A debt fund with no portfolio file at all** (FMP, ETF, FoF; about 9% covered): calm state with the reason, not an error. [Tasks 4, 8]

**Waits for:** P1 merged and P0 merged. It is built on wire samples and fixtures (Q1 releases everything together and Q8 fills data from the first monthly run after the release, so there is no real data to wait for; a wait would stall the build). **Base:** tag `mf-rc2`. **Q43:** this plan merges before Explore Phase 1 ships. **Branches:** `batch/debt-p2`, `-be`, `-rt`, clones `ag/debt-p2-fund`, `ag/debt-p2-states`, `ag/debt-p2-alloc`.

## File Structure

| File | Responsibility |
|---|---|
| `backend/app/services/fund_page/schemas.py` (modify) | Additive response models |
| `backend/app/services/fund_page/composition.py` (modify: `build_composition` line 158; new `debt_composition.py` for the debt builders) | `kind`, `debt_profile`, allocations, bond top 10 |
| `backend/app/services/fund_page/debt_copy.py` (create) | The reason sentences (one copy file; the front end mirrors it) |
| `backend/app/services/analytics/asset_allocation_lookthrough.py`, `schemas.py` (modify) | The `debt` look-through block |
| `backend/app/api/fund_page.py:153` (modify only if the response model needs the new type) | Route unchanged |
| Tests under `backend/tests/services/fund_page/` and `backend/tests/services/analytics/` | See tasks |
| `frontend/src/features/individual-fund/` (`types.ts`, `api.ts`, `fundCopy.ts`, `OverviewPage.tsx`, `overview/TopHoldings.tsx`, `overview/FundAllocation.tsx`, `overview/StatBand.tsx`, new `overview/DebtProfileBand.tsx`, `CreditQualityBar.tsx`, `MaturityLadder.tsx`, `NotScoredCard.tsx`) | Fund page |
| `frontend/src/features/mutual-funds/allocation/` (`AllocationPage.tsx` modify; new `DebtCard.tsx`, `DebtDrill.tsx`; `types.ts`) | "Your debt" |
| `frontend/src/features/mutual-funds/guards.test.ts` | File count (Claude bumps) |

## Task list

| Task | What | Builder | Size |
|---|---|---|---|
| 0 | Lane setup; mockup reference | Claude | S |
| 1 | Response models | Codex-BE | S |
| 2 | Debt profile builder | Codex-BE | M |
| 3 | Kind switch and bond top 10 | Codex-BE | M |
| 4 | Allocations and reason states | Codex-BE | M |
| 5 | Not-scored reason | Codex-BE | S |
| 6 | Debt look-through block | Codex-BE | M |
| 7 | Weighting and coverage | Codex-BE | S |
| 8 | Fund page: foundation and red tests | Codex-RT | M |
| 9 | Fund page cards (packet) | Antigravity (ag/debt-p2-fund) | L |
| 10 | Fund page states, tabs, score card (packet) | Antigravity (ag/debt-p2-states) | M |
| 11 | "Your debt": foundation and red tests | Codex-RT | S |
| 12 | "Your debt" card and drill (packet) | Antigravity (ag/debt-p2-alloc) | M |
| 13 | Print check, gates, merge | Claude | S |

### Task 1: Response models (Codex-BE)

**Produces** (Pydantic, `schemas.py`): `DebtProfileOut(ytm: Decimal | None, modified_duration: Decimal | None, macaulay_duration: Decimal | None, average_maturity: Decimal | None, prc_rate_class: int | None, prc_credit_class: int | None, riskometer: int | None, basis: dict[str, Literal["file_footer","factsheet","computed"] | None], as_of: dict[str, date | None])`; `AllocationRowOut(key: str, label: str, percentage: Decimal)`; `DebtBondRowOut(instrument_name: str, rating: str | None, rating_bucket: str | None, instrument_kind: str | None, ytm: Decimal | None, maturity_date: date | None, percentage: Decimal)`; `StateNoteOut(card: str, reason: str, sentence: str)`; `CompositionResponse` gains `kind: Literal["equity","debt","hybrid"] = "equity"`, `debt_profile: DebtProfileOut | None = None`, `allocation_rating`, `allocation_instrument`, `allocation_maturity: list[AllocationRowOut] = []`, `bond_top10: list[DebtBondRowOut] = []`, `state_notes: list[StateNoteOut] = []`.

- [ ] **Step 1: Write failing tests** `test_composition_response_old_fields_unchanged_for_equity_fund` (field-by-field equality with a stored golden JSON of today's response for an equity fixture), `test_new_fields_default_empty`.
- [ ] **Step 2 to 5:** run (FAIL), add the models, run (PASS), commit `schemas.py` and the test.

### Task 2: Debt profile builder (Codex-BE)

**Produces** `build_debt_profile(db: Session, scheme: Scheme, as_of: date) -> DebtProfileOut` in `debt_composition.py`: reads the newest `scheme_reported_valuation` row per metric by period, preferring `method` in the order `file_footer`, `factsheet`, `computed`; maps `method` to the API's `basis`; PRC and riskometer as stored numbers.

- [ ] **Step 1: Write failing tests:** `test_profile_prefers_footer_over_factsheet`, `test_profile_basis_per_metric_mixed` (YTM computed, durations from factsheet), `test_profile_unknown_metric_is_none_not_zero`, `test_profile_uses_newest_period_per_metric`.
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 3: Kind switch and bond top 10 (Codex-BE)

**Modify** `build_composition`: `kind` from `classify_fund(...)` (Equity, Gold, Silver, Overseas and Other stay `equity`; Debt and Arbitrage are `debt`; Hybrid is `hybrid`); for `debt` and `hybrid` add `bond_top10` from the newest batch's debt rows (rating, kind, yield, maturity, percentage), `debt_profile`; equity tabs (market cap, sector) stay for `hybrid` and are empty for `debt`.

- [ ] **Step 1: Write failing tests:** `test_debt_fund_kind_debt_and_top10_are_bonds`, `test_hybrid_has_both_equity_tabs_and_debt_profile`, `test_equity_fund_kind_equity_and_no_debt_fields`, `test_arbitrage_fund_kind_debt`, `test_top10_sorted_by_percentage_then_name`.
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 4: Allocations and reason states (Codex-BE)

**Produces** `rating_allocation(rows) -> list[AllocationRowOut]` (keys `sovereign, aaa_a1plus, aa, a_and_below, unrated, cash`), `instrument_allocation(rows)` (kinds from P1), `maturity_allocation(rows, as_of, debt_type)` (years buckets Under 1, 1 to 3, 3 to 5, 5 to 10, Over 10, Cash and TREPS; days buckets Under 30 days, 30 to 91 days, Over 91 days, Cash and TREPS for `OVERNIGHT_LIQUID` and `MONEY_MARKET`); `debt_state_notes(...) -> list[StateNoteOut]` with reasons `file_late`, `no_footer`, `no_file_for_type`, `no_rating_in_file`, `low_confidence_class`, and `price_unavailable` where a card cannot be built. Sentences come from `debt_copy.py` (the six fixed sentences of spec section 11).

- [ ] **Step 1: Write failing tests:** `test_rating_allocation_sums_to_100`, `test_unrated_rows_counted_with_share`, `test_liquid_fund_uses_days_buckets`, `test_medium_fund_uses_year_buckets`, `test_rows_without_maturity_go_to_unknown_bucket_and_note` (spec: year-only maturities have no date), `test_file_late_note_names_the_batch_date`, `test_no_file_for_type_note_for_fmp_with_no_batch`, `test_reason_sentences_match_spec_section_11` (exact strings).
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 5: Not-scored reason (Codex-BE)

**Modify** the score route's response (`ScoreResponse`, find with `rg "class ScoreResponse" backend/app`): additive `not_scored_reason: str | None = None`, set to `"diversified_equity_only"` for debt and arbitrage funds; the existing score for equity funds is unchanged.

- [ ] **Step 1: Write failing tests:** `test_debt_fund_has_not_scored_reason`, `test_equity_fund_score_response_unchanged`.
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 6: Debt look-through block (Codex-BE)

**Produces** in `analytics/schemas.py`: `DebtLookThrough(by_type: list[DebtTypeRow], by_rating: list[AllocationRowOut], weighted_ytm: Decimal | None, weighted_modified_duration: Decimal | None, rate_shock_1pct: Decimal | None, coverage: DebtCoverage)` with `DebtTypeRow(key: str, label: str, value: Decimal, percentage: Decimal, funds: list[...])` and `DebtCoverage(funds_total: int, funds_looked_through: int)`; `AssetAllocationSummary.debt: DebtLookThrough | None = None`, filled by `compute_asset_allocation` for the selected members' debt funds (classes Debt; Arbitrage excluded, it has its own slice).

- [ ] **Step 1: Write failing tests** in `test_asset_allocation_lookthrough.py`: `test_debt_block_by_type_uses_classifier_debt_types`, `test_debt_block_absent_when_no_debt_funds`, `test_by_rating_from_look_through_rows`.
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 7: Weighting and coverage (Codex-BE)

`weighted_ytm` and `weighted_modified_duration` are value-weighted over debt funds that have the number; `rate_shock_1pct = -(weighted_modified_duration / 100) * debt_value` (rupees, an estimate, Q16); `coverage.funds_looked_through` counts debt funds with a batch.

- [ ] **Step 1: Write failing tests:** `test_weighted_ytm_ignores_funds_without_yield_and_states_coverage` (3 funds, one without: weights over the two; coverage 2 of 3), `test_rate_shock_known_answer` (modified duration 1.9 on 43.0 L gives about 81,700: `Decimal("-81700")` within one rupee), `test_family_debt_value_equals_sum_of_members`, `test_no_duration_at_all_gives_none_not_zero`.
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 8: Fund page foundation and red tests (Codex-RT)

**Files:** types (`individual-fund/types.ts`: the Task 1 shapes), API (`api.ts` reads the new fields), copy (`fundCopy.ts`: every string below), fixtures (`fixtures/debtFund.ts`: Alpha Corporate Bond Fund, Beacon Liquid Fund, one partial-data fund, one with no file; invented numbers of the mockup), red tests next to each component.

**Strings (verbatim from `FP` and `UK`; marked new are owner-flagged):** card titles `Debt profile`, `Credit quality`, `Maturity ladder`, `Top holdings`; ladder subtitle `When the fund's bonds pay back`; credit subtitle `Share of the fund`; profile labels `Portfolio YTM`, `Mod. duration`, `Macaulay duration`, `Avg maturity`, `Risk class (PRC)`, `Riskometer`; the PRC line `PRC B-III: moderate interest-rate risk, relatively high credit risk allowed by the scheme rules (the limit, not what it holds now).` (shape with the cell and the two words from data); score card `Not scored yet.` with `Our score covers diversified equity funds for now; parts like P/E and benchmark capture do not apply to bonds. A debt score is planned.` (changed 3 Dec for Scorer V2.0, which scores diversified equity funds only); allocation tabs `Rating`, `Instrument`, `Maturity`; table headers `Instrument`, `Rating`, `Type`, `Yield`, `Matures`, `% of fund`; `All 64 holdings` (count from data); chips `Computed`, `Factsheet`; the six reason sentences of spec section 11; stat band cells `YTM` and `Mod. duration` (new).

- [ ] **Step 1: Write failing tests** (`fireEvent` only): `DebtProfileBand` `shows six cells with values and a basis chip per metric` (`debt-fund-profile-band`, `debt-fund-profile-cell`, `debt-fund-basis-chip`), `unknown cell shows its reason sentence`; `CreditQualityBar` `renders a stacked bar and legend that sum to 100` (`debt-fund-credit-bar`); `MaturityLadder` `uses day labels for a liquid fund` and `year labels otherwise` (`debt-fund-ladder-row`); `TopHoldings` `shows bond columns for a debt fund and equity columns otherwise` (`debt-fund-bond-table`); `FundAllocation` `shows Rating Instrument Maturity tabs for a debt fund`; `OverviewPage` `chooses debt cards by kind and leaves an equity fund unchanged`; `NotScoredCard` `shows Not scored yet and the reason`; `partial data state shows the late-file banner with the date` (`debt-fund-late-banner`).
- [ ] **Step 2:** run `wave-fe-check.sh debt-p2-rt test src/features/individual-fund`; expect FAIL. **Step 3:** commit.

### Task 9: Fund page cards (Antigravity packet card, `ag/debt-p2-fund`)

**Reference:** `FP/02-proposed-top-of-page` (stat band with YTM and Mod. duration in the info colour; chart column; Top holdings as bonds; right column Debt profile, Credit quality, Maturity ladder) and `FP/04-proposed-liquid-fund` (money-market content: CP, CD and T-bill rows, day ladder, Sharpe hidden is P3). Route `/funds/<id>`. **Regions (read from the mockup functions `debtProfile`, `creditCard`, `ladder`, `bondHoldings`):** Debt profile card: header row with `h3` title and a right-aligned `xs` basis line ("From the fund house's portfolio file, 31 Oct 2026"), then a 3-column grid with 14px row and 18px column gaps, each cell an eyebrow label over a `mid` value at 18px; the PRC explanation `xs` line below for non-liquid funds. Credit quality: header row, a 14px-high stacked bar (radius 7) and a legend row of dot, label and bold percent. Maturity ladder: header, then rows of label left and value right over an 8px bar. Top holdings: a card with 8px/20px padding, header row with "All N holdings" link at the right, a six-column table with rating chips (info for SOV, warn for AA, positive otherwise). **Files allowed:** the four new components, `StatBand.tsx`, `TopHoldings.tsx`, `OverviewPage.tsx`, their CSS and tests' fixtures. **Test ids:** from Task 8. **Gate:** master Task M3.

- [ ] **Step 1:** Antigravity shows the Task 8 tests failing, builds, runs `wave-fe-check.sh ag-debt-p2-fund test|types|lint`. **Step 2:** Claude merges and runs the fidelity gate. **Step 3:** commit.

### Task 10: States, tabs and the score card (Antigravity packet card, `ag/debt-p2-states`)

**Reference:** `FP/03-proposed-lower-half` (allocation tabs Rating, Instrument, Maturity; the score card; Investment details with a Debt type row), `FP/05-proposed-late-or-partial-data` and `UK/01-a-fund-with-partial-data` (late banner, "Where each number comes from" card, the unknown-and-why rows, the low-confidence chip `Debt · from the name`), `UK/02-a-matured-plan-with-no-price` is P5's. **Allowed files:** `FundAllocation.tsx`, `NotScoredCard.tsx`, `InvestmentDetails.tsx`, `DebtStateNotes.tsx` (new), CSS, fixtures. **Test ids:** `debt-fund-allocation-tab`, `debt-fund-not-scored`, `debt-fund-state-row`.

- [ ] **Step 1 to 3:** as Task 9 (tests failing first, build, fidelity gate, commit).

### Task 11: "Your debt" foundation and red tests (Codex-RT)

**Files:** `mutual-funds/types.ts` (the `DebtLookThrough` shapes), copy, fixtures (`fixtures/yourDebt.ts`: the mockup's 9 funds, 6 types, 8 of 9 looked through), red tests. **Strings (verbatim from `AL`):** card title `Your debt`; subtitle `₹43.0 L across 9 funds · look-through of 8 (1 FMP file missing)` (numbers from data); view switch `Debt type`, `Credit quality`, `Maturity`; tiles `Weighted YTM`, `Weighted mod. duration`, `AAA & sovereign`, `If rates rise 1%`; note `The rate estimate uses each fund's modified duration; it ignores convexity and credit moves and is not a forecast.`; drill title `Your debt · Credit quality`; drill table `AA and below, by fund`, `Debt type`, `Your money in AA or lower`, `Share of fund`.

- [ ] **Step 1: Write failing tests:** `DebtCard` `shows four tiles and the by-type bars` (`debt-card`, `debt-card-tile`, `debt-card-bar`), `rate estimate tile is negative and labelled`, `view switch changes the bars`, `hidden when the member has no debt funds`, `coverage text names missing files`; `DebtDrill` `lists funds holding AA or lower in rupees` (`debt-drill-table`).
- [ ] **Step 2:** run `wave-fe-check.sh debt-p2-rt test src/features/mutual-funds/allocation`; expect FAIL. **Step 3:** commit.

### Task 12: "Your debt" card and drill (Antigravity packet card, `ag/debt-p2-alloc`)

**Reference:** `AL/02-proposed` (the card beside the asset-class card, 1fr and 1.25fr columns) and `AL/04-proposed-credit-drill`. Route `/portfolio/mutual-funds/allocation`. **Regions (from `debtCard`, `debtDrill`):** header with title, `xs` subtitle and a three-option segmented control; a four-tile grid (12px gap, each tile a bordered 12px-radius box with an eyebrow and a 19px value, the last tile in the negative colour); horizontal bars for the six types; the `xs` note. **Allowed files:** `AllocationPage.tsx` (one slot), new `DebtCard.tsx`, `DebtDrill.tsx`, CSS, fixtures. **Gate:** master Task M3.

- [ ] **Step 1 to 3:** as Task 9.

### Task 13: Print check, gates and merge (Claude)

- [ ] **Step 1:** confirm the new cards are in the Export print groups (`frontend/src/print/**`, `pageSections.ts`): print the fund page and the Allocation tab for a debt household; if a card is missing, write a small Antigravity packet for the print group (MF plans own section ids: coordinate, do not edit MF files).
- [ ] **Step 2:** run the full affected sets, `tsc -b`, `oxlint`, `build`, guards (bump the file count); G1 on Tasks 1 to 7; G2 and fidelity on Tasks 9, 10, 12; merge into `batch/debt-candidate`. **Step 3: Wiring audit:** the composition and look-through routes answer with the new fields on the candidate (a real call, not a unit test); each new component is mounted on its page (a screenshot per state); the Export print groups include the new cards; `check_wire.py` is clean; no test uses a fixed current date.

## QA rows

Rows 1 and 2 need real bond data: run them after the first monthly portfolio run following the release (Q8). Before it, QA checks the "no file yet" and "file late" states and the equity pages.

1. A corporate bond fund and a liquid fund: YTM and duration in the stat band; Debt profile, Credit quality, Maturity ladder, bond top holdings; the liquid fund uses days.
2. A fund whose October file is late: the banner names 30 Sep and each number says where it comes from.
3. A debt fund shows "Not scored yet"; an equity fund's page is unchanged.
4. The Allocation tab shows "Your debt" with the coverage line; the member view and the family view agree; the credit drill lists funds holding AA or lower.
5. A member with no debt funds sees no "Your debt" card.

## Conflicts to resolve with the owner

1. The mockup's `FP:2` puts Top holdings under the chart; confirm the new "YTM" and "Mod. duration" stat-band cells (strings not in today's app) are approved copy.
2. The mockup caps the ladder at six rows for year funds and four for day funds; funds with no maturity dates (year-only bonds, see P1) need an "unknown" row the mockup does not draw. The plan adds a quiet `Date not given` row; confirm.
3. `rate_shock_1pct` ignores convexity by decision (Q16); the tile label is `If rates rise 1%` as drawn.

## Self-review

Spec coverage: W3 is Tasks 1 to 5, 8 to 10; W4 is Tasks 6, 7, 11, 12; N5 is closed by Tasks 3 and 9; Q16, Q25, Q26 are applied; the unknown-reason sentences are one copy file mirrored in the front-end copy. Names used by later plans (`DebtLookThrough`, `DebtProfileOut`, `debt_state_notes`) are defined once here.
