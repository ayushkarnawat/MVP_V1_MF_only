# Debt P0: One Classifier (W1) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax. Read `2026-12-02-debt-funds-master-plan.md` first (constraints, decisions table, ownership, lanes, fidelity gate), then `Docs/orchestration/wave-common-rules.md`.

**Goal:** Replace the three separate "is this fund debt?" decisions with one module, so a fund gets one class, debt type, tax class and reason on every screen, and fix findings N1, N2, N3, N4, N7, N8, N14.

**Architecture:** A pure function `classify_fund(...)` (no database) maps the AMFI category heading and scheme name to a `FundClass`. The three old helpers become wrappers over it, then the Holdings table and the Allocation card read its new fields. A golden test over today's AMFI file guards against silent misfiles.

**Tech Stack:** Python 3.14, FastAPI, SQLAlchemy, pytest; React, TypeScript, Vitest.

**Spec:** `Docs/orchestration/2026-11-28-debt-funds-plan.html` v3: section 2 (N1-N4, N7, N8, N14), section 4 (category map), section 5 (debt types), section 6 W1, section 10 (tax classes), decisions Q2-Q5, Q23, Q24, Q35, Q36, Q44.

## Global Constraints

Inherits the master plan's. Specific: eight debt types exactly as section 5 (Overnight & liquid, Money market, Short term, Medium & long, Government, Credit risk, Target maturity, Fixed maturity); asset classes Equity, Debt, Hybrid, Arbitrage, Gold, Silver, Overseas, Other; `canonical_category()` changes are additive only (Q44); no new database column (Q5); user-visible words are the ones in mockup states `HT:2` and `AL:2, AL:3`, with the three new strings flagged in Task 9.

## Review Focus

1. **A fund in no master** (unlisted or closed, category "Unclassified" or a coarse type like "DEBT"): never silently Debt; name rules, `low_confidence=True`. [Task 3]
2. **An AMFI heading not in the table:** class Other, source `unknown_heading`, one alert line, never a crash. [Task 2]
3. **Old behaviour preserved where nothing was wrong:** every AMFI row whose old and new 4-bucket answers differ must be in the reviewed intended-change list. [Task 6]
4. **Same fund, two spellings** (Franklin's old Low Duration and the new Ultra Short to Short Term): one class and one peer group. [Tasks 2 and 5]
5. **Speed:** classifying all 14,486 rows takes under 2 seconds and uses no database. [Task 2]
6. **The MF code already built on today's rules:** its Mix and X-Ray top 3 must be exactly as built (owner, 4 Dec); Plugging into the built MF code must not break anything: every MF test stays green except tests a plan names for an intended change (and the owner has said yes to); any other failure stops the task. [Task 6b]

**Waits for:** nothing. **Base:** tag `mf-rc2` (Alembic 0069; no migration here). **Branches:** `batch/debt-p0`, `batch/debt-p0-be`, `batch/debt-p0-rt`, clone `ag/debt-p0` (master plan rules).

## File Structure

| File | Responsibility |
|---|---|
| `backend/app/services/fund_classification.py` (create) | Enums, `FundClass`, `classify_fund`, `legacy_bucket`, `scenario_bucket`, the category and name tables |
| `backend/app/services/dashboard/allocation_labels.py` (modify) | `asset_class_bucket(sebi_category, scheme_name="")` wrapper |
| `backend/app/services/analytics/scenario_asset_class.py` (modify) | `underlying_asset_class` wrapper over `scenario_bucket` |
| `backend/app/services/analytics/scheme_universe.py:168` (modify) | `canonical_category` 2026 aliases |
| `backend/app/services/analytics/asset_allocation_lookthrough.py:33, 60-85` (modify) | Arbitrage by class; own `arbitrage` slice in the cash-like variant |
| Callers (modify, pass the scheme name): `services/dashboard/allocation.py:41`, `dashboard/holdings.py:278, 318`, `home/allocation.py:161`, `search/index.py:69`, `fund_page/benchmark_select.py:13`, `fund_page/risk.py:194`, `analytics/benchmark_selection.py:140, 147, 179` | One answer everywhere |
| MF code in `mf-rc2` (Task 6b): X-Ray (`services/analytics/fund_xray.py`) and the Mix (`services/dashboard/synopsis.py`) are **not changed**; every other caller found by `rg "asset_class_bucket\|underlying_asset_class" backend/app` after cutting from `mf-rc2` is switched to the wrapper | Same single answer where the plan wants it, nothing broken |
| `backend/app/services/dashboard/schemas.py:77, 109` (modify) | Row fields `debt_type`, `class_source`, `low_confidence` (additive) |
| `backend/scripts/classification_report.py` (create) | Before and after report |
| `backend/tests/fixtures/classification/amfi_rows_2026-11-28.tsv`, `golden_classes.tsv` (create) | Golden test data |
| `backend/tests/services/test_fund_classification.py`, `test_fund_classification_golden.py` (create) | Tests |
| `frontend/src/features/mutual-funds/overview/HoldingsTable.tsx`, `allocation/AssetClassCard.tsx` (modify) and their copy and fixtures | Chips and the arbitrage default |

## Task list

| Task | What | Builder | Size |
|---|---|---|---|
| 0 | Lane setup | Claude | S |
| 1 | AMFI fixture and golden table scaffold | Claude | S |
| 2 | Types, category table, debt types, speed | Codex-BE | M |
| 3 | Wrapper rules (index funds, ETFs, FoFs, name fallback, low confidence) | Codex-BE | M |
| 4 | Look-through asset mix for generic funds | Codex-BE | S |
| 5 | `canonical_category` aliases | Codex-BE | S |
| 6 | Switch the callers; legacy parity | Codex-BE | M |
| 6b | Guard the built MF seams (X-Ray, Mix unchanged) | Codex-BE | S |
| 7 | Arbitrage by class; own slice | Codex-BE | M |
| 8 | Holdings row fields | Codex-BE | S |
| 9 | Front end: copy, fixtures, red tests | Codex-RT | S |
| 10 | Front end: Holdings chip, Allocation default (packet) | Antigravity | S |
| 11 | Before and after report | Codex-BE | S |
| 12 | Golden review, merge, gates | Claude | S |

### Task 1: AMFI fixture and golden scaffold (Claude)

- [ ] **Step 1:** download `https://portal.amfiindia.com/spages/NAVAll.txt` (the address `SchemeUniverseClient` already uses); write `amfi_rows_2026-11-28.tsv` (columns: `heading`, `scheme_name`, `plan_option`), one row per series (expect 14,486 rows, 113 headings).
- [ ] **Step 2:** commit the fixture only. The expected table `golden_classes.tsv` is generated in Task 12 from the finished classifier and reviewed heading by heading against spec section 4.

### Task 2: Types and the category table (Codex-BE)

**Files:** Create `fund_classification.py`; Test `backend/tests/services/test_fund_classification.py`.

**Interfaces - Produces:**
```python
class AssetClass(StrEnum): EQUITY="equity"; DEBT="debt"; HYBRID="hybrid"; ARBITRAGE="arbitrage"; GOLD="gold"; SILVER="silver"; OVERSEAS="overseas"; OTHER="other"
class DebtType(StrEnum): OVERNIGHT_LIQUID="overnight_liquid"; MONEY_MARKET="money_market"; SHORT_TERM="short_term"; MEDIUM_LONG="medium_long"; GOVERNMENT="government"; CREDIT_RISK="credit_risk"; TARGET_MATURITY="target_maturity"; FIXED_MATURITY="fixed_maturity"
class ClassSource(StrEnum): CATEGORY="category"; NAME="name"; LOOK_THROUGH="look_through"; OVERRIDE="override"; UNKNOWN_HEADING="unknown_heading"
@dataclass(frozen=True)
class FundClass: asset_class: AssetClass; debt_type: DebtType | None; tax_class: str; source: ClassSource; low_confidence: bool
def classify_fund(sebi_category: str | None, scheme_name: str = "", *, mix: "LookThroughMix | None" = None, override: FundClass | None = None) -> FundClass
```
`tax_class` is one of `equity_oriented`, `specified`, `other_debt`, `hybrid`, `fof`, `gold`, `international`, `other` (the MF contracts' `TaxClass` values); P5 refines it with dates, here it is the category-rule answer.

- [ ] **Step 1: Write failing tests** `test_every_section4_heading_lands_where_the_table_says` (table-driven from the 26 rows of spec section 4, both heading spellings where AMFI uses two), `test_overnight_and_liquid_are_overnight_liquid`, `test_ultra_short_to_short_term_and_old_low_duration_are_both_short_term` (N4), `test_gilt_and_10y_gilt_are_government`, `test_credit_risk_is_not_corporate_bond`, `test_fmp_and_close_ended_income_are_fixed_maturity` (N7), `test_arbitrage_is_own_class_taxed_equity_oriented`, `test_equity_savings_is_hybrid_not_equity` (N2), `test_unknown_heading_is_other_with_source_unknown_heading`, `test_classify_14486_rows_under_two_seconds`.
- [ ] **Step 2:** run `pytest backend/tests/services/test_fund_classification.py -v` (Claude runs; Codex tries once). Expected: FAIL, `ModuleNotFoundError: fund_classification`.
- [ ] **Step 3:** implement the module: the heading table as data (a dict from canonical heading, via `canonical_category`, to `(AssetClass, DebtType | None, tax_class)`), unknown heading handling (source `unknown_heading`, class Other, `logger.warning("CLASS_UNKNOWN_HEADING heading=%r", ...)`). No database, no I/O.
- [ ] **Step 4:** run the tests; expect PASS. **Step 5:** commit `fund_classification.py` and the test file.

### Task 3: Wrappers and the fallback by name (Codex-BE)

**Consumes:** Task 2. **Produces:** the same `classify_fund`, now handling the generic headings. Rules (move the regexes from `scenario_asset_class.py:46-56` into the new module; do not delete the old ones until Task 6): AMFI files debt index funds, ETFs and FoFs under generic headings (`Other Scheme - Index Funds`, `Other Scheme - Other ETFs`, `Other Scheme - FoF Domestic`), so the scheme name decides; target-maturity, CRISIL-IBX and BHARAT Bond names are `TARGET_MATURITY`; gilt and 1D-rate ETFs are `GOVERNMENT` and `OVERNIGHT_LIQUID`; bare `Gilt` and `Income` headings are Debt (`Income` with a series or "FMP" name is `FIXED_MATURITY`); a FoF of a debt fund plus an arbitrage fund (N14) is Debt with `low_confidence=True` and no debt type.

- [ ] **Step 1: Write failing tests:** `test_debt_index_fund_under_generic_heading_is_debt_target_maturity` (N3, name "Delta CRISIL-IBX Gilt Apr 2029 Index Fund"), `test_nifty_psu_bank_etf_stays_equity`, `test_liquid_etf_is_overnight_liquid`, `test_income_plus_arbitrage_fof_is_debt_low_confidence` (N14), `test_domestic_fof_with_no_hint_is_other_low_confidence`, `test_unclassified_coarse_type_uses_name_and_is_low_confidence` (statement types "DEBT", "EQUITY", "Unclassified"), `test_children_fund_without_mix_is_hybrid_low_confidence_by_plan_name` (Q24).
- [ ] **Step 2:** run, expect FAIL on the new cases. **Step 3:** implement. **Step 4:** run, expect PASS. **Step 5:** commit.

### Task 4: Look-through asset mix (Codex-BE)

**Produces:** `@dataclass class LookThroughMix: equity_pct: Decimal; debt_pct: Decimal; arbitrage_pct: Decimal; as_of: date` and `look_through_mix(db: Session, scheme_id: uuid.UUID) -> LookThroughMix | None` in `fund_classification.py` (reads the newest `DisclosureBatch` and its `SchemeHolding.asset_type` shares; `None` when no batch). `classify_fund(..., mix=...)` uses it only for generic headings (children's, retirement, life cycle, sectoral debt, interval funds, FoFs): equity share at least 65 is Equity-oriented hybrid, debt share at least 65 is Debt, otherwise Hybrid; source `look_through`.

- [ ] **Step 1: Write failing tests** `test_retirement_fund_with_equity_mix_is_hybrid_equity_oriented_via_look_through`, `test_retirement_income_plan_with_debt_mix_is_debt_via_look_through`, `test_no_batch_returns_none`, `test_mix_ignored_for_specific_headings` (a liquid fund with a stale equity row stays Debt).
- [ ] **Step 2 to 5:** run (fail), implement `look_through_mix` over the existing models, run (pass), commit.

### Task 5: `canonical_category` aliases (Codex-BE)

**Modify** `scheme_universe.py` `_CATEGORY_ALIASES` (additive): Low Duration to Ultra Short to Short Term; Floater to Floating Interest Rates; the new Sectoral Debt Fund; the Duration to Term renames not yet present.

- [ ] **Step 1: Write failing tests** in `backend/tests/services/analytics/test_scheme_universe.py`: `test_low_duration_and_ultra_short_to_short_term_share_one_peer_group`, `test_floater_alias`, `test_existing_aliases_unchanged` (every key of the current alias table still maps as before), `test_adjacent_categories_never_merged` (Gilt and 10-year Gilt are two keys, Medium and Short Duration are two keys: only renames are aliased, never merges, as decided 3 Dec for Scorer V2).
- [ ] **Step 2 to 5:** run, add aliases, run, commit.

### Task 6: Switch the callers; legacy parity (Codex-BE)

**Owner decision 4 Dec (after Codex's parity run on the 14,492-row fixture):** all 1,370 legacy bucket changes the gate found are approved as intended: Other to Equity for equity index funds, equity ETFs, domestic FoFs by their underlying, ELSS and the old bare "Growth" plans; Other to Debt for debt index funds, debt ETFs, debt FoFs and bare Gilt; Other to Hybrid for retirement, children's, life cycle and hybrid FoFs; Debt to Hybrid for the four "Income" rows with Hybrid in the name. The allowed-changes file is extended by heading pattern and (old, new) pair; any other difference still fails the gate.

**Interfaces - Produces:** `legacy_bucket(fc: FundClass) -> Literal["Equity","Debt","Hybrid","Other"]` (Equity for EQUITY; Debt for DEBT; Hybrid for HYBRID and ARBITRAGE; Other for the rest); `scenario_bucket(fc: FundClass) -> str` returning the nine existing scenario buckets (arbitrage stays `Debt-short` until P4). `asset_class_bucket(sebi_category: str, scheme_name: str = "") -> str` and `underlying_asset_class(sebi_category: str, scheme_name: str = "") -> str` keep their names and become one-line wrappers; every caller in the File Structure table passes `scheme.name`.

- [ ] **Step 1: Write failing tests:** `test_legacy_parity_every_amfi_row_matches_old_buckets_except_listed_changes` (loads the fixture; the allowed-differences list is a data file `intended_changes.tsv` built from the bold rows of spec section 4: Equity Savings Equity to Hybrid, debt index funds and ETFs Other to Debt, bare Gilt Other to Debt, Life Cycle Other to Hybrid, Children's and Retirement by look-through, Low Duration old heading Debt-long to Debt-short; any other difference fails and prints the fund), `test_callers_pass_scheme_name` (a debt index fund shows Debt in `holdings.py`, `home/allocation.py`, search and the benchmark picker), `test_no_module_outside_classifier_decides_debt` (guard: greps `backend/app` for `"debt" in category` outside the classifier and the two wrappers).
- [ ] **Step 2 to 5:** run (fail), implement the wrappers and caller edits, run the existing tests of every touched module plus the new ones (Claude runs), commit.

### Task 6b: Guard the built MF seams (Codex-BE)

The MF release shipped on today's rules. The owner decided on 4 Dec that **X-Ray's top 3 and the Overview Mix stay exactly as built**, and that nothing may break. This task changes no MF code; it proves the classifier work did not move them.

- [ ] **Step 1: Write failing-then-green guard tests** (extend the MF X-Ray and synopsis tests in `backend/tests/services/analytics/` and `backend/tests/services/dashboard/`): `test_xray_top3_identical_before_and_after_classifier` (golden for three households: pure equity, equity plus arbitrage plus Equity Savings, equity plus debt), `test_is_equity_oriented_unchanged_for_every_amfi_heading` (the new classifier is never consulted), `test_mix_for_band_unchanged_arbitrage_stays_in_equity`, `test_mix_has_four_slices`.
- [ ] **Step 2:** run the X-Ray, synopsis and tax-class tests on `mf-rc2` first and record the green baseline; run again after Tasks 2 to 7 and 8; **any difference stops the task** and goes to the owner. **Step 3:** commit the guard tests only.

### Task 7: Arbitrage by class; own slice (Codex-BE)

**Modify** `asset_allocation_lookthrough.py`: `arbitrage = {sid ... if classify_fund(scheme.sebi_category, scheme.name).asset_class is AssetClass.ARBITRAGE}`; in the `variant(True)` branch the arbitrage funds' whole value goes to a new class `key="arbitrage"` (not into `debt`); `variant(False)` unchanged; `arbitrage_funds` lists them.

- [ ] **Step 1:** rewrite `test_asset_arbitrage_whole_value_toggle_only_exact_category` in `backend/tests/services/analytics/test_asset_allocation_lookthrough.py` (it asserts the real spelling is not matched; that assertion is wrong) and add: `test_real_amfi_arbitrage_heading_matches` (both "Hybrid Scheme - Arbitrage Fund" and "Hybrid Schemes - Arbitrage Fund"), `test_cash_like_variant_has_own_arbitrage_class_and_debt_unchanged`, `test_as_disclosed_variant_unchanged`, `test_no_arbitrage_funds_variants_equal`, `test_variant_values_sum_to_included_value`.
- [ ] **Step 2 to 5:** run (fail), implement, run, commit.

### Task 8: Holdings row fields (Codex-BE)

**Modify** `dashboard/schemas.py` (the holdings row models at lines 77 and 109): add `debt_type: str | None = None`, `class_source: str = "category"`, `low_confidence: bool = False`; `holdings.py` fills them from `classify_fund`. Old fields and values unchanged.

- [ ] **Step 1: Write failing tests** in `backend/tests/services/dashboard/test_holdings*.py` style (find the existing file with `rg "asset_class" backend/tests/services/dashboard`): `test_row_carries_debt_type_and_source`, `test_old_row_fields_unchanged`, `test_low_confidence_flag_for_name_decided_class`.
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 9: Front-end foundation and red tests (Codex-RT)

**Files:** types in `frontend/src/features/mutual-funds/types.ts` (add `debt_type?`, `class_source?`, `low_confidence?` to the holdings row at line 66; the arbitrage class key); copy in the allocation and overview copy files; fixtures `fixtures/classification.ts` (the mockup's invented funds: Beacon Liquid Fund, Alpha Corporate Bond Fund, Echo Equity Savings Fund, Delta CRISIL-IBX Gilt Apr 2029 Index Fund, Gamma FMP Series 312); red tests next to the components.

**Strings (verbatim from the mockup; the three marked new are owner-flagged):** column header `Class · type` (new); chip text per row from data; legend slice `Arbitrage (cash-like)` (new); switch label `Show arbitrage as disclosed equity` (replaces today's `Treat arbitrage funds as cash-like`, Q2). Hover title on a chip when `low_confidence`: `Decided from the fund's name` (new).

- [ ] **Step 1: Write failing tests** (`fireEvent` only): `HoldingsTable.test.tsx` `renders class chip and type text for a debt index fund` (`data-testid="debt-holdings-class-chip"`, `debt-holdings-type-text`), `shows Hybrid chip with warn colour class for Equity Savings`, `low confidence chip has the name title`, `old Category column no longer shown`; `AssetClassCard.test.tsx` `defaults to the cash-like variant when arbitrage funds exist` (`debt-alloc-arbitrage-slice` present, `arbitrage-toggle` unchecked and labelled `Show arbitrage as disclosed equity`), `checking the switch shows the as-disclosed variant and removes the slice`, `no arbitrage funds shows no switch and no slice`.
- [ ] **Step 2:** run `wave-fe-check.sh debt-p0-rt test src/features/mutual-funds/overview src/features/mutual-funds/allocation`; expect FAIL. **Step 3:** commit types, copy, fixtures and tests.

### Task 10: Holdings chip and Allocation default (Antigravity packet card)

**Reference:** set `HT` state 2 (`HT/02-proposed.html`, `.png`, `.dark.png`, `.tree.json`) for the table, columns Fund, Class · type, Current value, Gain/Loss, XIRR; the Status column of that state belongs to P5 and is not built here. Set `AL` states 2 and 3 (`AL/02-proposed.html`, `AL/03-proposed-arbitrage-as-disclosed-equity.html`) for the card. Routes `/portfolio/mutual-funds` and `/portfolio/mutual-funds/allocation`.

**Regions (read from the reference markup):** Class cell: a `chip` (info colour for Debt, warn colour for Hybrid) followed by the type as `xs` body text, 6px gap. Allocation card: the donut legend gains the cyan-teal `Arbitrage (cash-like)` row; the header row holds the title and, at the right, the switch with the label and an off-state `sw`.

**States:** `HT:2` shows all seven rows; `AL:2` default (switch off, slice shown); `AL:3` switch on (slice gone, arbitrage inside Equity). **Test ids:** `debt-holdings-class-chip`, `debt-holdings-type-text`, `debt-alloc-arbitrage-slice`, `arbitrage-toggle` (existing). **Allowed files:** `HoldingsTable.tsx`, `AssetClassCard.tsx`, their CSS and copy files. **Forbidden:** everything else, `backend/**`, any existing string not named above. **Gate:** master Task M3 (1440x810, 1280x600, 1536x730, light and dark).

- [ ] **Step 1:** Antigravity shows the Task 9 tests failing, builds, runs `wave-fe-check.sh ag-debt-p0 test|types|lint`. **Step 2:** Claude merges, runs the fidelity gate, sends the exact difference list until empty. **Step 3:** commit (Claude).

### Task 11: Before and after report (Codex-BE)

**Create** `backend/scripts/classification_report.py`: `main(argv: list[str]) -> int` writes `classification_report.md` comparing, per AMFI heading and for each synthetic household in `Docs/CAS Files/synthetic/`, the old and new asset-class bucket, listing every fund that changes with its reason. Test `backend/tests/scripts/test_classification_report.py::test_report_lists_every_changed_fund_once`.

- [ ] **Step 1 to 5:** failing test, run, implement, run, commit.

### Task 12: Golden review, merge and gates (Claude)

- [ ] **Step 1:** generate `golden_classes.tsv` from the classifier; review it heading by heading against spec section 4; fix any wrong class by editing the table, not the golden file; commit it with `test_fund_classification_golden.py::test_every_row_matches_the_golden_file` and `::test_golden_file_covers_every_fixture_row`.
- [ ] **Step 2:** run the full affected back-end and front-end sets, `npx tsc -b`, `npx oxlint`, `npm run build`, the guards; G1 review of Tasks 2 to 8; G2 and the fidelity gate for Task 10.
- [ ] **Step 3:** attach the Task 11 report to the QA for the owner; merge into `batch/debt-candidate`.

### Task 13: Wiring audit (Claude)

- [ ] **Step 1:** on the candidate, prove: the holdings API carries `debt_type`, `class_source` and `low_confidence`; `rg` finds no module outside the classifier and its wrappers that decides debt; the arbitrage variant has the `arbitrage` class; the X-Ray top 3 and the Overview are unchanged for an equity-only household (golden); a Postgres run of the touched tests; no test uses a fixed current date; `check_wire.py` is clean.

## QA rows (for the one debt QA round)

1. A family with an Equity Savings fund: the donut shows it under Hybrid, not Equity; Holdings chip reads `Hybrid`.
2. A debt index fund and a gilt ETF: chip `Debt`, type `Target maturity` / `Government`; no longer "Other".
3. A family with an arbitrage fund: Allocation shows the `Arbitrage (cash-like)` slice by default; the switch shows it as equity; no switch when there is no arbitrage fund.
4. Franklin Low Duration (old heading) and an Ultra Short to Short Term fund: same type, one peer group in category ranking.
5. A fund in no master: chip shows `Debt` or `Other` with the "Decided from the fund's name" hover.

## Conflicts to resolve with the owner

1. The `scenario_bucket` wrapper keeps arbitrage as `Debt-short` until P4; confirm it is acceptable that scenarios and the Allocation card disagree about arbitrage for that interval.
2. The "Classes changed" list (Q40) needs a record of the previous class; the spec says no new tables. The plan puts it in P3 as a small log table (a second migration); confirm.
3. Class overrides (Q33) have no storage yet; P3 stores them as dated `app_settings` rows unless you prefer a table.
4. The mockup draws Hybrid chips in the warn colour and Debt in the info colour; confirm those colour meanings are final (they are read from the mockup).
5. **Decided 4 Dec (owner, my recommendation accepted): the Overview Mix stays at four slices** and arbitrage stays inside equity there; the own "Arbitrage (cash-like)" slice lives on the Allocation card only.
6. **Decided 4 Dec (owner): X-Ray's top 3 stays as the MF plan built it,** so Q36 is superseded for X-Ray and Task 6b only guards it.
7. **Q35's premise changed by events:** 01, 07 and 08 were built first (the 2 Dec stopgap). Only the tax class (P5) plugs into the classifier, and **nothing may break**: every MF test stays green except tests named for an intended change.

## Self-review

Spec coverage: N1 to N4, N7, N8, N14 map to Tasks 2 to 8; Q2 to Q5, Q23, Q24, Q35, Q36, Q44 are applied or deferred by name. Types are defined once in Task 2 and reused unchanged in Tasks 3, 4, 6, 7 and 8.
