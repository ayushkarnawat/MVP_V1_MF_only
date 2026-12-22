# backend/tests/services/analytics/test_portfolio_disclosure_writer.py
import uuid
import pytest
from functools import lru_cache
from pathlib import Path
from datetime import date
from decimal import Decimal

from app.models.enums import AssetType, DisclosureBatchStatus
from app.models.reference import DisclosureBatch, Scheme, SchemeHolding
from app.services.analytics.amfi_factsheet_client import build_families
from app.services.analytics.portfolio_disclosure_parsing import ParsedHolding, extract_zip_members, parse_workbook
from app.services.analytics.portfolio_disclosure_writer import write_disclosure_batch

_HOLDINGS = [
    ParsedHolding(
        instrument_name="HDFC Bank Ltd", isin="INE040A01034", sector_raw="Banks",
        asset_type=AssetType.EQUITY_DOMESTIC, quantity=Decimal("1000.0000"),
        market_value=Decimal("1500000.00"), pct_to_nav=Decimal("62.500"),
    ),
    ParsedHolding(
        instrument_name="Net Receivables/Payables", isin=None, sector_raw=None,
        asset_type=AssetType.CASH_EQUIVALENT, quantity=None,
        market_value=Decimal("900000.00"), pct_to_nav=Decimal("35.500"),
    ),
]  # sums to 98.0% -- within the 90-101% plausibility band


def _family(db, amc="Nippon India Mutual Fund", base="Nippon India Large Cap Fund", n_plans=2):
    schemes = [
        Scheme(id=uuid.uuid4(), name=f"{base} - Plan {i}", amc_name=amc, base_name=base,
               sebi_category="Equity Scheme - Large Cap Fund")
        for i in range(n_plans)
    ]
    db.add_all(schemes)
    db.commit()
    return build_families(schemes)[0]


def test_writes_one_batch_per_plan_variant(db_session):
    family = _family(db_session, n_plans=2)
    written = write_disclosure_batch(
        db_session, family, date(2026, 8, 31), "Nippon India Mutual Fund",
        "https://example.test/file.xls", _HOLDINGS, "EXACT", Decimal("1.0"),
    )
    db_session.commit()
    assert written == 2
    batches = db_session.query(DisclosureBatch).filter_by(as_of_date=date(2026, 8, 31)).all()
    assert len(batches) == 2
    assert all(b.status == DisclosureBatchStatus.WRITTEN for b in batches)
    for batch in batches:
        holdings = db_session.query(SchemeHolding).filter_by(batch_id=batch.id).all()
        assert len(holdings) == 2
        assert holdings[0].instrument_name == "HDFC Bank Ltd"
        assert holdings[0].asset_type == AssetType.EQUITY_DOMESTIC


def test_rerun_replaces_holdings_not_duplicates(db_session):
    family = _family(db_session, n_plans=1)
    write_disclosure_batch(
        db_session, family, date(2026, 8, 31), "Nippon India Mutual Fund",
        "https://example.test/file.xls", _HOLDINGS, "EXACT", Decimal("1.0"),
    )
    db_session.commit()
    new_holdings = [ParsedHolding(
        instrument_name="Reliance Industries Ltd", isin="INE002A01018", sector_raw="Petroleum Products",
        asset_type=AssetType.EQUITY_DOMESTIC, quantity=Decimal("500.0000"),
        market_value=Decimal("2000000.00"), pct_to_nav=Decimal("97.300"),
    )]
    write_disclosure_batch(
        db_session, family, date(2026, 8, 31), "Nippon India Mutual Fund",
        "https://example.test/file-v2.xls", new_holdings, "EXACT", Decimal("1.0"),
    )
    db_session.commit()
    batch = db_session.query(DisclosureBatch).filter_by(as_of_date=date(2026, 8, 31)).one()
    holdings = db_session.query(SchemeHolding).filter_by(batch_id=batch.id).all()
    assert len(holdings) == 1
    assert holdings[0].instrument_name == "Reliance Industries Ltd"
    assert batch.source_url == "https://example.test/file-v2.xls"
    assert batch.status == DisclosureBatchStatus.WRITTEN


def test_marks_batch_failed_when_disclosed_weight_sum_is_implausible(db_session):
    family = _family(db_session, n_plans=1)
    low_sum_holding = [ParsedHolding(
        instrument_name="HDFC Bank Ltd", isin="INE040A01034", sector_raw="Banks",
        asset_type=AssetType.EQUITY_DOMESTIC, quantity=Decimal("1000.0000"),
        market_value=Decimal("1500000.00"), pct_to_nav=Decimal("2.500"),
    )]  # a lone 2.5% holding -- the kind of total a missed header/terminator would produce
    write_disclosure_batch(
        db_session, family, date(2026, 8, 31), "Nippon India Mutual Fund",
        "https://example.test/file.xls", low_sum_holding, "EXACT", Decimal("1.0"),
    )
    db_session.commit()
    batch = db_session.query(DisclosureBatch).filter_by(as_of_date=date(2026, 8, 31)).one()
    assert batch.status == DisclosureBatchStatus.FAILED
    # the holdings are still written -- FAILED flags the batch for review, it doesn't
    # hide the data that was actually parsed.
    assert db_session.query(SchemeHolding).filter_by(batch_id=batch.id).count() == 1


@pytest.mark.parametrize("weight,status", [("90", DisclosureBatchStatus.WRITTEN),
                                          ("101", DisclosureBatchStatus.WRITTEN),
                                          ("101.001", DisclosureBatchStatus.FAILED)])
def test_sum_check_boundaries(db_session, weight, status):
    from dataclasses import replace
    family = _family(db_session, n_plans=1)
    write_disclosure_batch(db_session, family, date(2026, 9, 30), family.amc_name,
                           "https://example.test/file.xls", [replace(_HOLDINGS[0], pct_to_nav=Decimal(weight))],
                           "EXACT", Decimal(1))
    assert db_session.query(DisclosureBatch).one().status is status


def test_parse_errors_prevent_written_and_successful_retry_clears_old_archive(db_session):
    family = _family(db_session, n_plans=1)
    args = (db_session, family, date(2026, 9, 30), family.amc_name, "https://example.test/file.xls",
            _HOLDINGS, "EXACT", Decimal(1))
    write_disclosure_batch(*args, parse_errors=[{"error": "bad row"}])
    batch = db_session.query(DisclosureBatch).one()
    assert batch.status is DisclosureBatchStatus.FAILED
    batch.raw_file_reference = "s3://archive/failed/file.xls"
    db_session.commit()
    write_disclosure_batch(*args)
    assert batch.status is DisclosureBatchStatus.WRITTEN
    assert batch.parse_errors is None
    assert batch.raw_file_reference is None


@pytest.mark.parametrize("sum_weight,total,status", [
    ("98.5", "100", DisclosureBatchStatus.WRITTEN),
    ("98.499", "100", DisclosureBatchStatus.FAILED),
    ("101.5", "100", DisclosureBatchStatus.WRITTEN),
    ("101.501", "100", DisclosureBatchStatus.FAILED),
    ("20", "100", DisclosureBatchStatus.FAILED),
    ("50", "50", DisclosureBatchStatus.FAILED),
])
def test_fix_h2_declared_total_is_reconciled_without_changing_rows(db_session, sum_weight, total, status):
    from dataclasses import replace
    family = _family(db_session, n_plans=1)
    holdings = [replace(_HOLDINGS[0], pct_to_nav=Decimal(sum_weight))]
    write_disclosure_batch(db_session, family, date(2026, 9, 30), family.amc_name,
                           "https://example.test/file.xls", holdings, "EXACT", Decimal(1),
                           declared_total=Decimal(total))
    batch = db_session.query(DisclosureBatch).one()
    assert batch.status is status
    assert sorted(h.pct_to_nav for h in db_session.query(SchemeHolding).all()) == sorted(h.pct_to_nav for h in holdings)


@pytest.mark.parametrize("equity,derivative,cash,status", [
    ("66", "-66", "34", DisclosureBatchStatus.WRITTEN),       # DSP/Edelweiss: shorts are memo; long equity + cash = 100
    ("113.3", "-13.3", "0", DisclosureBatchStatus.WRITTEN),   # Axis: shorts are netted into NAV (signed sum = 100)
    ("80", "-5", "0", DisclosureBatchStatus.FAILED),          # a dropped section shortens both bases
    ("0", "-79.8", "100.4", DisclosureBatchStatus.FAILED),    # netted-futures fund with its equity section dropped
])
def test_declared_total_reconciles_on_either_derivative_basis(db_session, equity, derivative, cash, status):
    from dataclasses import replace
    family = _family(db_session, n_plans=1)
    holdings = [replace(_HOLDINGS[0], pct_to_nav=Decimal(equity)),
                replace(_HOLDINGS[1], asset_type=AssetType.DERIVATIVE, pct_to_nav=Decimal(derivative)),
                replace(_HOLDINGS[1], pct_to_nav=Decimal(cash))]
    write_disclosure_batch(db_session, family, date(2026, 9, 30), family.amc_name,
                           "https://example.test/file.xls", holdings, "EXACT", Decimal(1),
                           declared_total=Decimal(100))
    assert db_session.query(DisclosureBatch).one().status is status


def test_declared_total_cannot_make_an_empty_parse_written(db_session):
    family = _family(db_session, n_plans=1)
    write_disclosure_batch(db_session, family, date(2026, 9, 30), family.amc_name,
                           "https://example.test/file.xls", [], "EXACT", Decimal(1),
                           declared_total=Decimal(100))
    assert db_session.query(DisclosureBatch).one().status is DisclosureBatchStatus.FAILED


@lru_cache(maxsize=1)
def _uti_sheets():
    path = Path(__file__).resolve().parents[2] / "fixtures" / "portfolio_disclosures" / "uti-consolidated_asof_2026-09-30.zip"
    data = next(data for name, data in extract_zip_members(path.read_bytes()) if name.startswith("Sebi Exposure"))
    return {s.sheet_name: s for s in parse_workbook(data)}


@pytest.mark.parametrize("code", ["176", "747", "748"])
def test_allowlisted_real_source_totals_still_fail_the_writer_band(db_session, code):
    sheet = _uti_sheets()[f"EXPOSURE:{code}"]
    assert sheet.holdings
    family = _family(db_session, n_plans=1)
    write_disclosure_batch(db_session, family, date(2026, 9, 30), family.amc_name,
                           "https://example.test/uti.zip", sheet.holdings, "EXACT", Decimal(1),
                           declared_total=sheet.declared_total)
    batch = db_session.query(DisclosureBatch).one()
    assert batch.status is DisclosureBatchStatus.FAILED
    assert db_session.query(SchemeHolding).filter_by(batch_id=batch.id).count() == len(sheet.holdings)


def test_f5_failed_reparse_keeps_written_rows(db_session):
    from dataclasses import replace
    family = _family(db_session, n_plans=1)
    args = (db_session, family, date(2026, 9, 30))
    write_disclosure_batch(*args, "Old AMC", "https://example.test/old.xls", _HOLDINGS, "EXACT", Decimal(1))
    db_session.commit()
    old = db_session.query(DisclosureBatch).one()
    batch_id = old.id
    write_disclosure_batch(*args, "Correct AMC", "https://example.test/new.xls",
                           [replace(_HOLDINGS[0], pct_to_nav=Decimal(2))], "EXACT", Decimal(1),
                           declared_total=Decimal(100))
    db_session.commit()
    batch = db_session.query(DisclosureBatch).one()
    assert batch.id == batch_id
    assert batch.amc_name == "Old AMC"
    assert batch.status is DisclosureBatchStatus.WRITTEN
    assert batch.source_url == "https://example.test/old.xls"
    assert db_session.query(SchemeHolding).filter_by(batch_id=batch.id).count() == len(_HOLDINGS)
    from app.services.analytics.portfolio_disclosure_writer import batch_failed
    assert batch_failed(batch)


@pytest.mark.parametrize("failure", ["weights", "sheet", "empty"])
def test_f5_good_then_bad_keeps_the_good_rows(db_session, failure):
    from dataclasses import replace
    from app.models.reference import SchemeReportedValuation
    family = _debt_write(db_session)
    db_session.commit()
    batches = db_session.query(DisclosureBatch).all()
    before = [(b.id, b.amc_name, b.source_url, b.written_at, b.match_method,
               b.match_confidence, b.raw_file_reference) for b in batches]
    holding_ids = {h.id for h in db_session.query(SchemeHolding)}
    valuations = {(v.id, v.value, v.method, v.source_file, v.parsed_at)
                  for v in db_session.query(SchemeReportedValuation)}
    prior_errors = [{"kept_previous": True, "failed_source_url": "https://example.test/prior.xls"}]
    for batch in batches:
        batch.parse_errors = prior_errors
    errors = [{"error": "sheet"}] if failure == "sheet" else None
    holdings = ([] if failure == "empty" else
                [replace(_HOLDINGS[0], pct_to_nav=Decimal(40))] if failure == "weights" else _HOLDINGS)
    written = write_disclosure_batch(db_session, family, date(2026, 9, 30), "Changed AMC",
        "https://example.test/bad.xls", holdings, "FUZZY", Decimal("0.8"), parse_errors=errors)
    db_session.commit()
    assert written == 0
    assert all(b.status is DisclosureBatchStatus.WRITTEN for b in batches)
    assert [(b.id, b.amc_name, b.source_url, b.written_at, b.match_method,
             b.match_confidence, b.raw_file_reference) for b in batches] == before
    assert {h.id for h in db_session.query(SchemeHolding)} == holding_ids
    assert {(v.id, v.value, v.method, v.source_file, v.parsed_at)
            for v in db_session.query(SchemeReportedValuation)} == valuations
    expected = list(errors or [])
    if failure != "sheet":
        expected.append({"error": "weights", "our_total": "40" if failure == "weights" else "0",
                         "file_total": None, "rule": "90-101"})
    expected.append({"kept_previous": True, "failed_source_url": "https://example.test/bad.xls"})
    from app.services.analytics.portfolio_disclosure_writer import batch_failed
    assert all(b.parse_errors == expected and batch_failed(b) for b in batches)
    assert prior_errors == [{"kept_previous": True, "failed_source_url": "https://example.test/prior.xls"}]
    assert errors == ([{"error": "sheet"}] if failure == "sheet" else None)


def test_f5_bad_then_good_saves_the_good_rows(db_session):
    family = _family(db_session, n_plans=1)
    args = (db_session, family, date(2026, 9, 30), family.amc_name)
    write_disclosure_batch(*args, "https://example.test/bad.xls", [], "EXACT", Decimal(1))
    batch = db_session.query(DisclosureBatch).one()
    batch_id = batch.id
    assert batch.status is DisclosureBatchStatus.FAILED
    write_disclosure_batch(*args, "https://example.test/good.xls", _HOLDINGS, "EXACT", Decimal(1))
    assert batch.id == batch_id and batch.status is DisclosureBatchStatus.WRITTEN
    assert batch.parse_errors is None
    assert db_session.query(SchemeHolding).filter_by(batch_id=batch.id).count() == len(_HOLDINGS)


def test_f5_good_then_better_replaces(db_session):
    from dataclasses import replace
    family = _family(db_session, n_plans=1)
    args = (db_session, family, date(2026, 9, 30), family.amc_name)
    write_disclosure_batch(*args, "https://example.test/good.xls", _HOLDINGS, "EXACT", Decimal(1))
    better = [replace(_HOLDINGS[0], pct_to_nav=Decimal(100))]
    assert write_disclosure_batch(*args, "https://example.test/better.xls", better, "EXACT", Decimal(1)) == 1
    batch = db_session.query(DisclosureBatch).one()
    assert batch.source_url == "https://example.test/better.xls"
    assert batch.parse_errors is None
    assert db_session.query(SchemeHolding).filter_by(batch_id=batch.id).one().pct_to_nav == Decimal(100)
    from app.services.analytics.portfolio_disclosure_writer import batch_failed
    assert not batch_failed(batch)


@pytest.mark.parametrize("declared,rule", [(Decimal("100.0"), "declared±1.5"), (None, "90-101")])
def test_f9_failed_fund_stores_both_totals(db_session, declared, rule):
    from dataclasses import replace
    family = _family(db_session, n_plans=1)
    errors = [{"error": "sheet"}]
    write_disclosure_batch(db_session, family, date(2026, 9, 30), family.amc_name,
        "https://example.test/bad.xls", [replace(_HOLDINGS[0], pct_to_nav=Decimal("88.4"))],
        "EXACT", Decimal(1), parse_errors=errors, declared_total=declared)
    batch = db_session.query(DisclosureBatch).one()
    assert batch.status is DisclosureBatchStatus.FAILED
    assert batch.parse_errors == [{"error": "sheet"}, {"error": "weights", "our_total": "88.4",
        "file_total": "100.0" if declared is not None else None, "rule": rule}]
    assert errors == [{"error": "sheet"}]
    from app.services.analytics.portfolio_disclosure_writer import batch_failed
    assert batch_failed(batch)


def test_f9_good_fund_stores_nothing(db_session):
    family = _family(db_session, n_plans=1)
    write_disclosure_batch(db_session, family, date(2026, 9, 30), family.amc_name,
        "https://example.test/good.xls", _HOLDINGS, "EXACT", Decimal(1))
    batch = db_session.query(DisclosureBatch).one()
    assert batch.parse_errors is None
    from app.services.analytics.portfolio_disclosure_writer import batch_failed
    assert not batch_failed(batch)


def _debt_write(db, *, footer=None, period=date(2026, 9, 30), family=None):
    from dataclasses import replace
    from app.services.analytics.debt_ratings import RatingBucket
    family = family or _family(db, base="Example Corporate Bond Fund", n_plans=2)
    for scheme in family.schemes:
        scheme.sebi_category = "Debt Scheme - Corporate Bond Fund"
    holding = replace(_HOLDINGS[0], asset_type=AssetType.DEBT, pct_to_nav=Decimal(100),
                      rating_raw="CRISIL AAA", rating_bucket=RatingBucket.AAA_A1PLUS,
                      ytm=Decimal("6.42"), maturity_date=date(2030, 5, 10), instrument_kind="bond")
    write_disclosure_batch(db, family, period, family.amc_name, "https://example.test/debt.xlsx",
                           [holding], "EXACT", Decimal(1), footer=footer)
    return family


def test_holding_columns_written(db_session):
    _debt_write(db_session)
    for row in db_session.query(SchemeHolding):
        assert (row.rating_raw, row.rating_bucket, row.ytm, row.maturity_date, row.instrument_kind) == (
            "CRISIL AAA", "aaa_a1plus", Decimal("6.4200"), date(2030, 5, 10), "bond")


def test_fortnightly_two_batches_use_newest(db_session):
    from app.models.reference import SchemeReportedValuation
    from app.services.fund_page.debt_composition import build_debt_profile
    family = _debt_write(db_session, period=date(2026, 9, 15))
    _debt_write(db_session, family=family, period=date(2026, 9, 30))
    rows = db_session.query(SchemeReportedValuation).filter_by(
        scheme_id=family.schemes[0].id, reference_period=date(2026, 9, 30)).all()
    assert {row.metric: row.method for row in rows} == {
        "portfolio_ytm": "computed", "average_maturity": "computed"}
    profile = build_debt_profile(db_session, family.schemes[0], date(2026, 10, 5))
    assert profile.ytm == Decimal("6.42")
    assert profile.as_of["ytm"] == date(2026, 9, 30)
    assert profile.average_maturity == (Decimal((date(2030, 5, 10) - date(2026, 9, 30)).days) / Decimal(365)).quantize(Decimal('0.0001'))


def test_footer_metrics_written_with_method_file_footer(db_session):
    from app.models.reference import SchemeReportedValuation
    from app.services.analytics.portfolio_disclosure_parsing import DebtFooter
    _debt_write(db_session, footer=DebtFooter(portfolio_ytm=Decimal("6.42"),
        modified_duration=Decimal("2.5"), macaulay_duration=Decimal("2.7"), average_maturity=Decimal(3)))
    rows = db_session.query(SchemeReportedValuation).all()
    assert len(rows) == 8
    assert {r.metric for r in rows} == {"portfolio_ytm", "modified_duration", "macaulay_duration", "average_maturity"}
    assert all((r.method, r.basis, r.page, r.reference_period, r.source_file) == (
        "file_footer", "not_stated", 0, date(2026, 9, 30), "https://example.test/debt.xlsx") for r in rows)


def test_prc_written_as_two_numbers(db_session):
    from app.models.reference import SchemeReportedValuation
    from app.services.analytics.portfolio_disclosure_parsing import DebtFooter
    _debt_write(db_session, footer=DebtFooter(prc_cell="B-III", riskometer="Moderately High"))
    # Computed YTM and average maturity are now also present (full coverage, no footer value).
    assert {r.metric: r.value for r in db_session.query(SchemeReportedValuation)
            if r.method == "file_footer"} == {
        "prc_rate_class": Decimal(3), "prc_credit_class": Decimal(2), "riskometer": Decimal(4)}


def test_factsheet_value_does_not_overwrite_footer(db_session):
    from app.models.reference import SchemeReportedValuation
    from app.services.analytics.amfi_factsheet_client import import_reported_valuation
    from app.services.analytics.fund_debt_layouts import DebtReading
    from app.services.analytics.portfolio_disclosure_parsing import DebtFooter
    family = _debt_write(db_session, footer=DebtFooter(portfolio_ytm=Decimal("6.42")))
    reading = DebtReading(heading=family.base_name, ytm=Decimal(7), modified_duration=None,
        macaulay_duration=None, average_maturity=None, page=2, source_file="factsheet.pdf")
    import_reported_valuation(db_session, family.amc_name, [reading], date(2026, 9, 30))
    ytm_rows = db_session.query(SchemeReportedValuation).filter_by(metric="portfolio_ytm").all()
    assert ytm_rows and all(r.value == Decimal("6.42") and r.method == "file_footer" for r in ytm_rows)


def test_footer_overwrites_computed(db_session):
    from app.models.reference import SchemeReportedValuation
    from app.services.analytics.portfolio_disclosure_parsing import DebtFooter
    family = _debt_write(db_session)
    # The writer already stored a computed YTM; make it differ so the overwrite is visible.
    for row in db_session.query(SchemeReportedValuation).filter_by(metric="portfolio_ytm"):
        assert row.method == "computed"
        row.value = Decimal(7)
    db_session.flush()
    _debt_write(db_session, family=family, footer=DebtFooter(portfolio_ytm=Decimal("6.42")))
    ytm_rows = db_session.query(SchemeReportedValuation).filter_by(metric="portfolio_ytm").all()
    assert ytm_rows and all(r.value == Decimal("6.42") and r.method == "file_footer" for r in ytm_rows)


def test_rewriting_same_batch_is_idempotent(db_session):
    from app.models.reference import SchemeReportedValuation
    from app.services.analytics.portfolio_disclosure_parsing import DebtFooter
    footer = DebtFooter(portfolio_ytm=Decimal("6.42"))
    family = _debt_write(db_session, footer=footer)
    _debt_write(db_session, family=family, footer=footer)
    # Per plan variant: the footer YTM plus the computed average maturity.
    assert db_session.query(SchemeReportedValuation).count() == 4
    assert db_session.query(SchemeHolding).count() == 2
    # A newer batch without a footer must not carry September's footer values forward
    # (only its own computed values exist).
    _debt_write(db_session, family=family, period=date(2026, 10, 31))
    assert {r.method for r in db_session.query(SchemeReportedValuation).filter_by(
        reference_period=date(2026, 10, 31))} == {"computed"}


def test_equity_batch_writes_no_debt_rows(db_session):
    from app.models.reference import SchemeReportedValuation
    from app.services.analytics.portfolio_disclosure_parsing import DebtFooter
    family = _family(db_session)
    write_disclosure_batch(db_session, family, date(2026, 9, 30), family.amc_name,
        "equity.xlsx", _HOLDINGS, "EXACT", Decimal(1), footer=DebtFooter(portfolio_ytm=Decimal(6)))
    assert db_session.query(SchemeReportedValuation).count() == 0


def test_reparse_without_footer_removes_old_footer_values(db_session):
    from app.models.reference import SchemeReportedValuation
    from app.services.analytics.portfolio_disclosure_parsing import DebtFooter
    family = _debt_write(db_session, footer=DebtFooter(portfolio_ytm=Decimal(6)))
    _debt_write(db_session, family=family)
    # Old footer values are gone; only the computed fallback remains.
    assert {r.method for r in db_session.query(SchemeReportedValuation)} == {"computed"}
