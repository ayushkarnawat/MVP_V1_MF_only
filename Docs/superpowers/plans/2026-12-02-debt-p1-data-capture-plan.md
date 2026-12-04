# Debt P1: Read the Debt Columns (W2) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax. Read `2026-12-02-debt-funds-master-plan.md` first, then `Docs/orchestration/wave-common-rules.md`. No front end in this plan.

**Goal:** Keep what fund houses already publish for every bond (rating, yield, maturity, instrument kind) and for the fund (portfolio YTM, modified and Macaulay duration, average maturity, PRC cell, riskometer), instead of throwing it away; fix N6 and N12.

**Architecture:** The disclosure parser gains debt fields on each holding and a footer reader; the writer stores them (five new nullable columns on `scheme_holdings`, new metric rows in `scheme_reported_valuation`); a factsheet reader and a computed fallback fill what the file lacks, in the order footer, then factsheet, then computed. Public files only: identical for CAS, MF Central and mixed members.

**Tech Stack:** Python 3.14, SQLAlchemy, Alembic, openpyxl and xlrd (already used), pytest.

**Spec:** `Docs/orchestration/2026-11-28-debt-funds-plan.html` v3: N6, N12, section 6 W2 (and its detail table), section 8 (database), section 11 (unknown reasons), decisions Q6, Q7, Q8.

## Global Constraints

Inherits the master plan's. Specific: the migration is additive (five nullable columns; two CHECK constraints widened, never narrowed) and unnumbered until merge; no backfill (Q8): data appears with the next monthly run; an unknown value is never stored as zero; Decimal only; precision `ytm` `Numeric(8,4)` as a percent (6.4200 means 6.42%); PRC stored as two numbers, riskometer 1 to 6 (Q7); rows without an ISIN (swaps, TREPS, receivables) are kept so a fund's lines still add to its total. Tests inject the clock and as-of dates; none depends on today's date.

## Review Focus

1. **Fraction or percent:** a yield column of 0.0642 versus 6.42 read wrong by 100x. [Task 5]
2. **A house that drops its rating column:** debt stored as unrated without anyone knowing. [Task 10]
3. **Equity rows untouched:** an equity fund's holdings, sectors and look-through are byte-identical after the change. [Task 5 parity test]
4. **A fund with a stale footer:** a footer from last month must not overwrite this month's computed values. [Task 7]
5. **The old staging link:** it still writes only `pe` and `pb` and still reads `sector_raw`. [Task 2]

**Waits for:** P0 merged (the classifier decides which funds are debt). **Base:** tag `mf-rc2` (Alembic 0069; this migration is numbered 0070 or later at merge from the ledger). **Branches:** `batch/debt-p1`, `batch/debt-p1-be`.

## File Structure

| File | Responsibility |
|---|---|
| `backend/alembic/versions/<unnumbered>_debt_p1_columns.py` (create; numbered at merge) | The columns and widened checks |
| `backend/app/models/reference.py` (modify: `SchemeHolding` ~line 318, `SchemeReportedValuation` ~175) | New columns; check strings |
| `backend/app/services/analytics/debt_ratings.py` (create) | `normalise_rating` |
| `backend/app/services/analytics/debt_instruments.py` (create) | `parse_maturity`, `instrument_kind`, PRC and riskometer encoders |
| `backend/app/services/analytics/portfolio_disclosure_parsing.py` (modify) | Header patterns, `ParsedHolding` fields, `DebtFooter`, `read_debt_footer` |
| `backend/app/services/analytics/portfolio_disclosure_writer.py` (modify: `write_disclosure_batch`, line 50) | Store holdings fields and footer metrics |
| `backend/app/services/analytics/fund_debt_layouts.py` (create) | Factsheet reader for the four debt numbers |
| `backend/app/services/analytics/amfi_factsheet_client.py` (modify: `import_reported_valuation`, line 691) | Write factsheet debt metrics |
| `backend/app/services/analytics/debt_numbers.py` (create) | Computed fallback and source priority |
| Tests: `backend/tests/services/analytics/test_debt_ratings.py`, `test_debt_instruments.py`, `test_portfolio_disclosure_parsing.py` (extend), `test_portfolio_disclosure_writer.py` (extend), `test_fund_debt_layouts.py`, `test_debt_numbers.py`; `backend/tests/test_migrations.py` (extend) | |
| `Docs/orchestration/debt-p1-fixture-map.md` (create) | Hand-checked expected values per fixture file |

## Task list

| Task | What | Builder | Size |
|---|---|---|---|
| 0 | Lane setup | Claude | S |
| 1 | Fixture map with hand-checked values | Claude | M |
| 2 | Migration and models | Codex-BE | S |
| 3 | Rating normaliser | Codex-BE | S |
| 4 | Maturity, instrument kind, PRC and riskometer encoders | Codex-BE | S |
| 5 | Parser: headers, rows, fractions | Codex-BE | L |
| 6 | Parser: footer block | Codex-BE | M |
| 7 | Writer and source priority | Codex-BE | M |
| 8 | Factsheet reader and import | Codex-BE | L |
| 9 | Computed fallback | Codex-BE | S |
| 10 | Alert lines | Codex-BE | S |
| 11 | Verify, G1, merge | Claude | S |

### Task 1: Fixture map (Claude)

- [ ] **Step 1:** write a throwaway script (not committed) that opens each debt and arbitrage workbook in `backend/tests/fixtures/portfolio_disclosures/` (the 15 named in spec section 1: Bandhan, Canara Robeco, Mirae, LIC, Franklin, ICICI, Helios, Capitalmind, Union, Sundaram, PGIM, WhiteOak, Unifi, Tata; list those present with `ls`) and prints the header row, the rating and yield column names, three sample bond rows and any footer lines.
- [ ] **Step 2:** write `Docs/orchestration/debt-p1-fixture-map.md`: per file, the exact header text of the rating and yield columns, whether yield is a fraction or a percent, three hand-read bonds (name, rating, yield, maturity) and any footer values (portfolio YTM, modified duration, Macaulay duration, average maturity, PRC). Tasks 5 to 7 assert these values; they are the known answers. Commit the map.

### Task 2: Migration and models (Codex-BE)

**Files:** create the migration; modify `models/reference.py`; test `backend/tests/test_migrations.py`.

**Produces:** `SchemeHolding.rating_raw: str | None`, `rating_bucket: str | None`, `ytm: Decimal | None` (`Numeric(8,4)`), `maturity_date: date | None`, `instrument_kind: str | None`; `SchemeReportedValuation` metric check widened to `('pe','pb','portfolio_ytm','modified_duration','macaulay_duration','average_maturity','prc_rate_class','prc_credit_class','riskometer')` and method check widened to also allow `'file_footer','factsheet','computed'` (`basis` stays `not_stated` for debt metrics).

- [ ] **Step 1: Write failing tests:** `test_upgrade_adds_five_nullable_columns_and_keeps_rows`, `test_old_pe_pb_rows_still_insert_and_read`, `test_debt_metric_row_inserts_with_method_file_footer`, `test_unknown_metric_still_rejected`, `test_downgrade_removes_columns` (in `backend/tests/test_migrations.py`, same fixtures style as migration 0047's test).
- [ ] **Step 2:** run `pytest backend/tests/test_migrations.py -k debt_p1 -v` (Claude runs; Codex tries once); expect FAIL, no such column.
- [ ] **Step 3:** write the migration in the dialect-aware style of `0047_scheme_reported_valuation.py` (drop and recreate the two CHECK constraints; SQLite through batch mode); update the models and their `CheckConstraint` strings to match.
- [ ] **Step 4:** run; expect PASS. **Step 5:** commit the migration, the model and the test. Also update the head literal in `backend/tests/test_migrations.py` as the MF lanes did, add `backend/tests/functional_postgres/test_debt_p1_columns_pg.py` (applies the migration on Postgres and writes one footer row; seeds any reference row it needs), and list it in the ledger's Postgres-only section.

### Task 3: Rating normaliser (Codex-BE)

**Produces:** `class RatingBucket(StrEnum): SOVEREIGN="sovereign"; AAA_A1PLUS="aaa_a1plus"; AA="aa"; A_AND_BELOW="a_and_below"; UNRATED="unrated"` and `def normalise_rating(raw: str | None) -> RatingBucket` in `debt_ratings.py`.

- [ ] **Step 1: Write failing tests** (table-driven, `test_normalise_rating`): `"CRISIL AAA"`, `"[ICRA]AAA"`, `"IND AAA(CE)"`, `"CARE AAA (SO)"`, `"[ICRA]A1+"`, `"CRISIL A1+"` map to `AAA_A1PLUS`; `"SOV"`, `"Sovereign"` to `SOVEREIGN`; `"IND AA+(CE)"`, `"CRISIL AA-"`, `"ICRA AA"` to `AA`; `"CRISIL A+"`, `"ICRA A"`, `"BWR BBB"`, `"CARE A2"`, `"ICRA D"` to `A_AND_BELOW`; `None`, `""`, `"NA"`, `"Unrated"` to `UNRATED`; `"Equity Shares"` (an industry text, not a rating) to `UNRATED`.
- [ ] **Step 2 to 5:** run (FAIL, not defined), implement (strip agency prefixes and suffixes then match the grade), run (PASS), commit.

### Task 4: Encoders (Codex-BE)

**Produces** in `debt_instruments.py`: `parse_maturity(name: str) -> date | None`; `instrument_kind(name: str, section: str | None) -> str` returning one of `gsec, sdl, tbill, cp, cd, ncd, bond, ptc, treps, cash, other_debt`; `prc_cell_to_numbers(cell: str) -> tuple[int, int] | None` (rate class I, II, III to 1 to 3; credit class A, B, C to 1 to 3); `riskometer_to_number(text: str) -> int | None` (Low 1, Low to Moderate 2, Moderate 3, Moderately High 4, High 5, Very High 6).

- [ ] **Step 1: Write failing tests:** `test_parse_maturity_formats` (also `"5.74% GOI (MD 15/11/2026)"` gives 2026-11-15; `"7.50% Tamil Nadu SDL (24-Apr-2031)"` gives 2031-04-24; `"7.68% IRFC (24/11/2026)"` gives 2026-11-24; `"CD 12-Dec-2026"` gives 2026-12-12; `"GOI 2033"` gives `None`, year only; `"7.55% REC Ltd 10 May 2030"` gives 2030-05-10); `test_instrument_kind_names` (also `"91 Days Tbill (MD 08/10/2026)"` and `"364 Days Treasury Bills"` tbill; `"7.58% Gujarat SDL (MD 29/11/2026)"` and `"7.50% Tamil Nadu SDL (24-Apr-2031)"` sdl; `"7.30% Government of India"` and `"5.74% GOI (MD 15/11/2026)"` gsec; `"91 Day T-Bill"` tbill; `"Punjab National Bank CD"` cd; `"Reliance Retail Ventures CP"` cp; `"7.18% GOI 2033"` gsec; `"State Development Loan"` sdl; `"7.55% REC Ltd"` bond; `"8.04% Sundaram Finance NCD"` ncd; `"TREPS"` treps; `"Net Receivables / (Payables)"` cash); `test_prc_cell` (`"A-I"` gives (1, 1); `"B-III"` gives (3, 2); `"C-II"` gives (2, 3)); `test_riskometer_levels`.
- [ ] **Step 2 to 5:** run, implement (regex tables), run, commit.

### Task 5: Parser headers and rows (Codex-BE)

**Modify** `portfolio_disclosure_parsing.py`: `_HEADER_PATTERNS` gains `ytm` (header patterns seen: "YTM", "YTM %", "Yield %", "% Yield", "Yield to Maturity (YTM)", "Yield of the instrument") and `rating` (a dedicated "Rating" column when a sheet has both Industry and Rating); `ParsedHolding` gains defaulted fields `rating_raw: str | None = None`, `rating_bucket: RatingBucket | None = None`, `ytm: Decimal | None = None`, `maturity_date: date | None = None`, `instrument_kind: str | None = None`. For rows whose `asset_type` is `DEBT` or `CASH_EQUIVALENT`, `rating_raw` takes the Industry/Rating cell (or the dedicated Rating column); `sector_raw` is unchanged (additive). The yield column is read as a fraction when every value in that column is below 1 (my call, decided by the column's own values) and as a percent otherwise, stored as a percent.

- [ ] **Step 1: Write failing tests** in `test_portfolio_disclosure_parsing.py`: `test_ytm_header_variants_find_the_column` (parametrised over the twelve header texts seen in the fixtures: `YTM`, `YTM %`, `YTM (%)*`, `YTM~`, `Yield`, `Yield %`, `% Yield`, `Yield to Maturity (YTM)`, `Yield of the instrument`, `% Yield` with trailing notes, and the two columns that must NOT be read as the yield: `Yield to Call @` and `YTC %` (see `test_yield_to_call_column_never_used_as_ytm`)), `test_yield_fraction_column_is_scaled_to_percent` (0.0642 gives 6.4200), `test_yield_percent_column_kept` (6.42 gives 6.4200), `test_debt_row_rating_goes_to_rating_raw_and_bucket`, `test_equity_fund_rows_identical_to_before` (parity: parse an equity fixture with old and new code paths, compare field by field), `test_money_market_rows_get_instrument_kind_not_cash` (CP, CD, T-bill rows), `test_rows_without_isin_kept_as_other_instruments`, plus one known-answer test per fixture in `debt-p1-fixture-map.md` (`test_fixture_<house>_known_bonds`, assertions copied from the map).
- [ ] **Step 2:** run the parsing tests; expect FAIL on the new cases only. **Step 3:** implement. **Step 4:** run all of `test_portfolio_disclosure_parsing.py`; expect PASS. **Step 5:** commit.

### Task 6: Footer block (Codex-BE)

**Produces:** `@dataclass(frozen=True) class DebtFooter: portfolio_ytm: Decimal | None; modified_duration: Decimal | None; macaulay_duration: Decimal | None; average_maturity: Decimal | None; prc_cell: str | None; riskometer: str | None` and `read_debt_footer(rows: list[list]) -> DebtFooter | None` (scans the rows after the last holding for the labels; durations and maturity in years); `ParsedSheet.footer: DebtFooter | None = None`.

- [ ] **Step 1: Write failing tests:** `test_footer_read_for_canara_robeco_fixture` and `test_footer_read_for_unifi_fixture` (values from the fixture map), `test_no_footer_returns_none`, `test_footer_labels_case_and_spacing_insensitive`, `test_days_converted_to_years_when_unit_is_days` (liquid-fund footers print `1 Day`, `62.2` days), `test_footer_value_with_unit_text` (`4.22 Years`, `9 Years`, `0.00 years`), `test_footer_label_and_value_in_one_cell` (`(8) Annualised Portfolio YTM : 5.06%`), `test_footer_ytm_scale_independent_of_row_yield_scale` (Canara Robeco rows print percent while its footer prints the fraction `0.0642`; LIC rows print fractions while its footer prints `7.25`: fraction when below 1, percent otherwise), `test_footer_on_every_sheet_of_a_multi_sheet_file` (Sundaram, LIC, Bandhan).
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 7: Writer and source priority (Codex-BE)

**Modify** `write_disclosure_batch` (line 50): write the five holding columns; write footer metrics as `SchemeReportedValuation` rows with `method="file_footer"`, `basis="not_stated"`, `reference_period` = the batch's as-of date, `source_file` = the batch file, `page=0` (the table's `page` is not null and xlsx files have no page); `prc_cell` becomes `prc_rate_class` and `prc_credit_class`, `riskometer` becomes a number. **Produces** `metric_priority = ("file_footer", "factsheet", "computed")`: a lower-priority row never overwrites a higher one for the same scheme, period and metric.

- [ ] **Step 1: Write failing tests** in `test_portfolio_disclosure_writer.py`: `test_holding_columns_written`, `test_footer_metrics_written_with_method_file_footer`, `test_prc_written_as_two_numbers`, `test_factsheet_value_does_not_overwrite_footer`, `test_footer_overwrites_computed`, `test_rewriting_same_batch_is_idempotent`, `test_equity_batch_writes_no_debt_rows`.
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 8: Factsheet reader and import (Codex-BE)

**Produces** in `fund_debt_layouts.py`: `@dataclass(frozen=True) class DebtReading: heading: str; ytm: Decimal | None; modified_duration: Decimal | None; macaulay_duration: Decimal | None; average_maturity: Decimal | None; page: int; source_file: str = ""` and `read_debt_numbers(layout: str, pages: list[str], boxes=None) -> list[DebtReading]`, following `read_valuation` in `fund_valuation_layouts.py` (same layout names, same heading matching). `import_reported_valuation` (line 691) writes the readings as `method="factsheet"` rows with `page` from the reading.

- [ ] **Step 1: Write failing tests** in `test_fund_debt_layouts.py`: one known-answer test per factsheet fixture that prints the words (`abakkus.txt`, `absl_headings.txt`, `axis_snapshot.txt`, `canara.txt`, `capitalmind.txt`, `dsp.txt`, `groww.txt`; values copied from the fixture map written in Task 1), `test_unlabelled_house_returns_empty`, `test_label_variants` (Macaulay Duration, Modified Duration, Average Maturity, Yield to Maturity, YTM); and in `test_amfi_factsheet_client.py` `test_import_writes_factsheet_debt_rows` and `test_import_leaves_pe_pb_logic_unchanged`.
- [ ] **Step 2 to 5:** run, implement (house-specific labels only, as the existing reader), run, commit. Houses not listed are added as their factsheets are checked; the coverage count goes in the report.

### Task 9: Computed fallback (Codex-BE)

**Produces** in `debt_numbers.py`: `computed_debt_numbers(db: Session, holdings: list[SchemeHolding], as_of: date) -> dict[str, Decimal]` (`db` is needed only for `get_setting`; the caller passes the holdings of one chosen batch; choosing the newest eligible batch and storing the computed row belong to the writer integration, Task 10; decided 4 Dec after the Codex-3 Task 9 report) returning `portfolio_ytm` (value-weighted over rows with a yield) and `average_maturity` in years (value-weighted over rows with a maturity date), only when at least 60% of the fund's value has the needed field (the 60% is a setting `debt.computed_min_coverage`, default 0.6, read with `get_setting` and registered once with `register_setting_spec("debt.computed_min_coverage", SettingSpec("decimal", 0, 1, "0.6"))`, guarded against `setting_spec_exists`); stored with `method="computed"`.

- [ ] **Step 1: Write failing tests:** `test_weighted_ytm_over_rows_with_yield`, `test_average_maturity_years_from_dates`, `test_below_coverage_returns_empty`, `test_fortnightly_two_batches_use_newest`.
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 10: Alert lines (Codex-BE)

**Produces** `debt_file_alerts(previous_rows: list[SchemeHolding], new_rows: list[SchemeHolding], house: str) -> list[str]`: `"DEBT_FILE_NO_RATING_COLUMN house=<house>"` when the previous batch had rating values on debt rows and the new one has none; `"DEBT_FOOTER_MISSING_MANY house=<house> share=<pct>"` when more than half of a house's debt funds lack a footer. The disclosure job logs each line, so the MF N2 layer 2 emails them.

- [ ] **Step 1: Write failing tests:** `test_alert_when_rating_column_disappears`, `test_no_alert_when_rating_still_present`, `test_footer_missing_alert_threshold`.
- [ ] **Step 2 to 5:** run, implement, wire into the disclosure job's summary (the existing `*_ALERT` log path), run, commit; extend `deploy/leapswitch/tests/test-run-job.sh` with a debt line to prove the MF alert layer emails it.

### Task 11: Verify, review, merge (Claude)

- [ ] **Step 1:** run the full affected set (`backend/tests/services/analytics/`, `test_migrations.py`); G1 review; number the migration at merge from `Docs/orchestration/mf-migration-ledger.md` and add the ledger row.
- [ ] **Step 2:** a dry run of the new parser over all fixture files; record coverage (files with ratings, with yield, with footer, factsheet houses read) in the plan's execution log; merge into `batch/debt-candidate`.
- [ ] **Step 3: Wiring audit:** the migration applies up, down, up on a copy; the disclosure job writes the new columns on a real file; the alert line reaches the alert email path; the Postgres test passed; no test uses a fixed current date.

## QA rows

1. After the first monthly run, one debt fund's holdings carry rating, yield and maturity; an equity fund's holdings are unchanged.
2. A fund with a footer shows its four numbers; one without shows them computed or unknown with a reason (P2 screens).
3. Disclosing a month where a house's file has no rating column sends an ATTENTION email naming the house.

## Conflicts to resolve with the owner

1. **Q6 says reuse `scheme_reported_valuation` with no schema change, but the table has CHECK constraints** (`metric IN ('pe','pb')`, method and basis lists). The migration widens them (additive). The spec says the origin goes in `basis`; the constraint reserves `basis` for trailing or forward, so the plan stores the origin in `method` and the API calls it `basis`.
2. **Year-only maturities** ("GOI 2033") are stored as no date: inventing a day would put false precision in the maturity ladder. The cost is a gap in the ladder for such bonds; the P2 coverage line says how many rows have a date. Decide whether to store mid-year instead.
3. **The `page` column is not null,** so footer metrics from workbooks store page 0.
4. **Factsheet coverage is the seven houses whose fixtures print the words**; other houses are added when their factsheets are checked.

## Self-review

Spec coverage: N6 and N12 are Tasks 3 to 7; the footer, factsheet and computed order is Tasks 7 to 9; Q6, Q7, Q8 are applied; the alert lines are Task 10. Names defined here (`DebtFooter`, `RatingBucket`, `DebtReading`, `metric_priority`) are the only ones P2 and P4 consume.
