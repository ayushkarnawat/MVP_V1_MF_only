from datetime import date
from decimal import Decimal

from app.models.enums import AssetType
from app.models.reference import SchemeHolding
from tests.services.analytics.test_lookthrough import _scheme, _batch, _holding
from tests.services.analytics.test_asset_allocation_lookthrough import _compute


def test_debt_block_types_rating_maturity_and_credit_funds(db_session, monkeypatch):
    fund = _scheme(db_session)
    fund.sebi_category = "Debt Scheme - Corporate Bond Fund"
    batch = _batch(db_session, fund, [("Bond", None, "80", AssetType.DEBT),
        ("Cash", None, "20", AssetType.CASH_EQUIVALENT)])
    bond = db_session.query(SchemeHolding).filter_by(batch_id=batch.id, asset_type=AssetType.DEBT).one()
    bond.rating_bucket = "aa"
    bond.maturity_date = date(2027, 9, 30)
    db_session.flush()
    result = _compute(db_session, monkeypatch, [_holding(fund, "1000")]).debt
    assert result.by_type[0].key == "medium_long"
    assert result.by_type[0].value == Decimal("1000")
    assert {row.key: row.percentage for row in result.by_rating} == {"aa": Decimal("80"), "cash": Decimal("20")}
    assert sum(row.percentage for row in result.by_maturity) == Decimal("100")
    assert result.credit_funds[0].value == Decimal("800")
    assert result.credit_funds[0].percentage == Decimal("80")
    assert result.coverage.funds_total == result.coverage.funds_looked_through == 1


def test_debt_absent_for_equity_and_arbitrage(db_session, monkeypatch):
    funds = [_scheme(db_session) for _ in range(2)]
    funds[0].sebi_category = "Equity Scheme - Flexi Cap Fund"
    funds[1].sebi_category = "Hybrid Scheme - Arbitrage Fund"
    for fund in funds:
        _batch(db_session, fund, [("Cash", None, "100", AssetType.CASH_EQUIVALENT)])
    assert _compute(db_session, monkeypatch, [_holding(fund, "1000") for fund in funds]).debt is None


def _metric(db, fund, name, value):
    from app.models.reference import SchemeReportedValuation
    db.add(SchemeReportedValuation(scheme_id=fund.id, reference_period=date(2026, 9, 30),
        metric=name, value=Decimal(value), basis="not_stated", method="file_footer", source_file="fixture", page=1))
    db.flush()


def test_weighted_metrics_omit_missing_and_report_coverage(db_session, monkeypatch):
    funds = [_scheme(db_session) for _ in range(3)]
    for fund in funds:
        fund.sebi_category = "Debt Scheme - Corporate Bond Fund"
    for fund, yield_value in zip(funds[:2], ("6", "8")):
        _batch(db_session, fund, [("Bond", None, "100", AssetType.DEBT)])
        _metric(db_session, fund, "portfolio_ytm", yield_value)
    result = _compute(db_session, monkeypatch, [_holding(fund, value) for fund, value in zip(funds, ("100", "300", "600"))]).debt
    assert result.weighted_ytm == Decimal("7.5")
    assert result.coverage.funds_total == 3 and result.coverage.funds_looked_through == 2
    assert result.weighted_modified_duration is None and result.rate_shock_1pct is None


def test_rate_shock_known_answer(db_session, monkeypatch):
    fund = _scheme(db_session)
    fund.sebi_category = "Debt Scheme - Corporate Bond Fund"
    _batch(db_session, fund, [("Bond", None, "100", AssetType.DEBT)])
    _metric(db_session, fund, "modified_duration", "1.9")
    result = _compute(db_session, monkeypatch, [_holding(fund, "4300000")]).debt
    assert abs(result.rate_shock_1pct - Decimal("-81700")) <= Decimal("1")


def test_family_debt_value_equals_sum_of_members(db_session, monkeypatch):
    fund = _scheme(db_session)
    fund.sebi_category = "Debt Scheme - Liquid Fund"
    _batch(db_session, fund, [("Cash", None, "100", AssetType.CASH_EQUIVALENT)])
    family = _compute(db_session, monkeypatch, [_holding(fund, "100"), _holding(fund, "300")]).debt
    db_session.info.clear()
    first = _compute(db_session, monkeypatch, [_holding(fund, "100")]).debt
    db_session.info.clear()
    second = _compute(db_session, monkeypatch, [_holding(fund, "300")]).debt
    assert family.by_type[0].value == first.by_type[0].value + second.by_type[0].value
