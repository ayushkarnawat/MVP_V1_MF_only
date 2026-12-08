import ast
import json
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest
from fastapi import HTTPException
from sqlalchemy import event

from app.models.enums import AssetType, DisclosureBatchStatus, SchemePlanType
from app.models.reference import (
    DisclosureBatch, NavHistory, Scheme, SchemeAaum, SchemeHolding, SchemeHoldingHistory,
)

SID = UUID("00000000-0000-0000-0000-000000000091")
UID = UUID("00000000-0000-0000-0000-000000000001")
NOW = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
GOLDEN = Path(__file__).parents[2] / "golden/explore/aum_flows.json"
QUARTERS = ["2025-09-30", "2025-12-31", "2026-03-31", "2026-06-30", "2026-09-30"]


@pytest.fixture
def fund(db_session):
    db_session.add(Scheme(id=SID, name="Meadow Growth", amc_name="Meadow AMC",
                          sebi_category="Flexi Cap Fund", plan_type=SchemePlanType.DIRECT,
                          option_kind="growth", family_key="meadow"))
    db_session.flush()
    return db_session


@pytest.fixture
def quarterly(fund):
    for day, aum, nav in zip(QUARTERS, ["80000", "85000", "90000", "95000", "98000"],
                             ["1000", "1050", "1029", "1101.0300", "1145.0712"]):
        fund.add(SchemeAaum(scheme_id=SID, reference_period=date.fromisoformat(day), aaum_value=Decimal(aum)))
        fund.add(NavHistory(scheme_id=SID, date=date.fromisoformat(day), nav=Decimal(nav)))
    fund.flush()
    return fund


def monthly_rows(db, *, count=6, start=2026 * 12 + 3, with_nav=True):
    amounts = ["1000000000", "1050000000", "1060000000", "1100000000", "1200000000", "1250000000"]
    navs = ["1000", "1020", "1009.8", "1040.0940", "1092.0987", "1092.0987"]
    for i in range(count):
        year, month0 = divmod(start + i, 12)
        month = month0 + 1
        for j, weight in enumerate([Decimal("60"), Decimal("40")]):
            db.add(SchemeHoldingHistory(scheme_id=SID, month=date(year, month, 1),
                                       name=f"Asset {j}", weight_pct=weight,
                                       market_value=Decimal(amounts[i % 6]) * weight / 100))
        if with_nav:
            db.add(NavHistory(scheme_id=SID, date=date(year, month, monthrange(year, month)[1]),
                              nav=Decimal(navs[i % 6])))
    db.flush()


def payload(db, sid=SID):
    from app.services.explore.aum_flows import aum_flows
    return aum_flows(db, sid, now=NOW).model_dump(mode="json")


@pytest.mark.parametrize("monthly", [False, True])
def test_flow_formula(fund, quarterly, monthly):
    if monthly:
        fund.query(NavHistory).delete()
        monthly_rows(fund)
        expected = [
            ("50000000.00", "5.0000", "20000000.00", "30000000.00"),
            ("10000000.00", "0.9524", "-10500000.00", "20500000.00"),
            ("40000000.00", "3.7736", "31800000.00", "8200000.00"),
            ("100000000.00", "9.0909", "55000000.00", "45000000.00"),
            ("50000000.00", "4.1667", "0.00", "50000000.00"),
        ]
    else:
        expected = [
            ("500000000.00", "6.2500", "400000000.00", "100000000.00"),
            ("500000000.00", "5.8824", "-170000000.00", "670000000.00"),
            ("500000000.00", "5.5556", "630000000.00", "-130000000.00"),
            ("300000000.00", "3.1579", "380000000.00", "-80000000.00"),
        ]
    result = payload(fund)
    assert result["unit"] == "rupees"
    first = result["series"][0]
    assert all(first[key] is None for key in ("change", "growth_pct", "market_move", "flow"))
    assert first["flow_reason"] == "first_point"
    assert [tuple(row[key] for key in ("change", "growth_pct", "market_move", "flow"))
            for row in result["series"][1:]] == expected
    assert all(row["flow_reason"] is None for row in result["series"][1:])
    if monthly:
        assert [row["period"] for row in result["series"]] == [
            "2026-04-30", "2026-05-31", "2026-06-30", "2026-07-31", "2026-08-31", "2026-09-30"]
        assert result["latest"] == result["highest"] == {"period": "2026-09-30", "aum": "1250000000.00"}
        assert result["growth_1y_pct"] == {"value": None, "reason": "history_under_12_months"}


def test_flows_always_labelled_estimate(quarterly):
    result = payload(quarterly)
    assert result["flows_are_estimates"] is True
    assert result["method"] == "change_minus_market_return"
    assert all(row["estimate"] is True for row in result["series"])
    assert result["biggest_outflow"]["estimate"] is True


def test_quarterly_fallback_labelled(quarterly):
    assert payload(quarterly)["basis"] == "amfi_quarterly"
    monthly_rows(quarterly, with_nav=False)
    assert payload(quarterly)["basis"] == "disclosure_monthly"
    quarterly.query(SchemeHoldingHistory).filter(SchemeHoldingHistory.month == date(2026, 4, 1)).delete()
    assert payload(quarterly)["basis"] == "amfi_quarterly"
    quarterly.query(SchemeAaum).delete()
    assert payload(quarterly)["basis"] == "disclosure_monthly"


def test_no_aum_unavailable(fund):
    assert payload(fund) == {"status": "unavailable", "reason": "no_aum"}


def test_monthly_month_with_weights_not_100_is_skipped(fund):
    monthly_rows(fund)
    fund.query(SchemeHoldingHistory).filter(SchemeHoldingHistory.month == date(2026, 5, 1)).update({"weight_pct": Decimal("40")})
    result = payload(fund)
    assert len(result["series"]) == 5
    assert result["series"][1]["period"] == "2026-06-30"
    assert result["series"][1]["flow"] == "50200000.00"


def batch(db, day, status=DisclosureBatchStatus.WRITTEN, weight="100", value="2000000000"):
    row = DisclosureBatch(scheme_id=SID, as_of_date=day, status=status, amc_name="Meadow AMC")
    db.add(row)
    db.flush()
    db.add(SchemeHolding(batch_id=row.id, instrument_name="Main asset", asset_type=AssetType.EQUITY_DOMESTIC,
                         market_value=Decimal(value), pct_to_nav=Decimal(weight)))
    db.flush()


def test_main_batch_wins_over_history_for_a_month(fund):
    monthly_rows(fund)
    batch(fund, date(2026, 6, 15), value="1900000000")
    batch(fund, date(2026, 6, 30))
    assert payload(fund)["series"][2]["aum"] == "2000000000.00"


def test_invalid_main_does_not_fall_back_to_history(fund):
    monthly_rows(fund)
    batch(fund, date(2026, 6, 30), weight="80")
    assert "2026-06-30" not in [r["period"] for r in payload(fund)["series"]]


def test_pending_batch_is_ignored(fund):
    monthly_rows(fund)
    batch(fund, date(2026, 6, 30), status=DisclosureBatchStatus.PENDING)
    assert payload(fund)["series"][2]["aum"] == "1060000000.00"


def test_gap_over_quarter_has_no_flow(quarterly):
    quarterly.query(SchemeAaum).filter(SchemeAaum.reference_period == date(2025, 12, 31)).delete()
    point = payload(quarterly)["series"][1]
    assert point["flow_reason"] == "gap_over_quarter"
    assert point["flow"] is point["market_move"] is None
    assert point["change"] == "1000000000.00"


@pytest.mark.parametrize("age,nav,valid", [(7, "1000", True), (8, "1000", False), (0, "0", False), (0, "-1", False)])
def test_no_price_near_period_end(quarterly, age, nav, valid):
    row = quarterly.get(NavHistory, (SID, date(2025, 9, 30)))
    row.date -= timedelta(days=age)
    row.nav = Decimal(nav)
    quarterly.flush()
    point = payload(quarterly)["series"][1]
    assert point["flow_reason"] == (None if valid else "no_price_near_period_end")
    assert (point["flow"] is not None) is valid


def test_no_price_history(quarterly):
    quarterly.query(NavHistory).delete()
    assert all(r["flow_reason"] == "no_price_history" for r in payload(quarterly)["series"][1:])


def test_idcw_page_uses_growth_nav_and_family_aum(quarterly):
    quarterly.add(Scheme(id=UID, name="Meadow IDCW", amc_name="Meadow AMC", sebi_category="Flexi Cap Fund",
                         plan_type=SchemePlanType.DIRECT, option_kind="idcw_payout", family_key="meadow"))
    quarterly.flush()
    quarterly.add(NavHistory(scheme_id=UID, date=date(2026, 9, 30), nav=Decimal("2")))
    quarterly.flush()
    expected = payload(quarterly)
    expected["scheme_id"] = str(UID)
    assert payload(quarterly, UID) == expected
    quarterly.get(Scheme, SID).plan_type = SchemePlanType.REGULAR
    quarterly.flush()
    assert payload(quarterly, UID)["series"][1]["flow_reason"] == "no_price_history"


def test_growth_1y_needs_the_exact_point(quarterly):
    assert payload(quarterly)["growth_1y_pct"] == {"value": "22.5000", "reason": None}
    quarterly.get(SchemeAaum, (SID, date(2025, 9, 30))).reference_period = date(2025, 9, 29)
    quarterly.flush()
    assert payload(quarterly)["growth_1y_pct"] == {"value": None, "reason": "history_under_12_months"}


def test_biggest_outflow_none_when_all_positive(fund):
    monthly_rows(fund)
    assert payload(fund)["biggest_outflow"] is None


def test_highest_tie_takes_the_earliest(quarterly):
    quarterly.get(SchemeAaum, (SID, date(2025, 9, 30))).aaum_value = Decimal("98000")
    quarterly.flush()
    assert payload(quarterly)["highest"] == {"period": "2025-09-30", "aum": "9800000000.00"}


def test_series_capped(fund):
    for i in range(13):
        y, m = divmod(2023 * 12 + 8 + i * 3, 12)
        fund.add(SchemeAaum(scheme_id=SID, reference_period=date(y, m + 1, monthrange(y, m + 1)[1]), aaum_value=Decimal("100")))
    fund.flush()
    assert len(payload(fund)["series"]) == 12
    monthly_rows(fund, count=40, start=2023 * 12 + 2)
    result = payload(fund)
    assert result["basis"] == "disclosure_monthly"
    assert len(result["series"]) == 36


def test_aaum_multiplier_constant(quarterly, monkeypatch):
    from app.services.explore import aum_flows as module
    assert module.AAUM_STORED_TO_RUPEES == Decimal("100000")
    baseline = payload(quarterly)
    monkeypatch.setattr(module, "AAUM_STORED_TO_RUPEES", Decimal("1"))
    raw = payload(quarterly)
    for converted, stored in zip(baseline["series"], raw["series"]):
        for key in ("aum", "change", "market_move", "flow"):
            if stored[key] is not None:
                assert Decimal(converted[key]) == Decimal(stored[key]) * 100000
        assert converted["growth_pct"] == stored["growth_pct"]


def test_future_and_nonpositive_aum_ignored(quarterly):
    for day, value in [(date(2027, 3, 31), "999999"), (date(2026, 11, 30), "0"), (date(2026, 10, 31), "-1")]:
        quarterly.add(SchemeAaum(scheme_id=SID, reference_period=day, aaum_value=Decimal(value)))
    monthly_rows(quarterly, start=2027 * 12, with_nav=False)
    quarterly.flush()
    assert payload(quarterly) == json.loads(GOLDEN.read_text())


@pytest.mark.parametrize("monthly", [False, True])
def test_family_source_most_rows_tie_and_page_precedence(fund, monthly):
    small, large, inactive = [UUID(int=n) for n in (2, 3, 4)]
    for sid in (small, large, inactive):
        fund.add(Scheme(id=sid, name="Meadow variant", amc_name="Meadow AMC",
                        sebi_category="Flexi Cap Fund", option_kind="growth", family_key="meadow",
                        plan_type=SchemePlanType.REGULAR, is_active=sid != inactive))
    fund.flush()
    def add(sid, month, amount):
        if monthly:
            fund.add(SchemeHoldingHistory(scheme_id=sid, month=date(2026, month, 1),
                                         name="Asset", weight_pct=Decimal("100"), market_value=Decimal(amount)))
        else:
            fund.add(SchemeAaum(scheme_id=sid, reference_period=date(2026, month, 30), aaum_value=Decimal(amount)))
        fund.flush()
    add(small, 6, "100")
    add(large, 6, "200")
    add(large, 9, "300")
    for month in (3, 6, 9):
        add(inactive, month, "999")
    scale = Decimal("1") if monthly else Decimal("100000")
    assert Decimal(payload(fund)["latest"]["aum"]) == 300 * scale
    add(small, 9, "400")
    assert Decimal(payload(fund)["latest"]["aum"]) == 400 * scale
    add(SID, 6, "50")
    assert Decimal(payload(fund)["latest"]["aum"]) == 50 * scale
    fund.query(SchemeHoldingHistory if monthly else SchemeAaum).filter_by(scheme_id=SID).delete()
    fund.get(Scheme, SID).family_key = None
    fund.flush()
    assert payload(fund) == {"status": "unavailable", "reason": "no_aum"}


def test_one_grouped_aggregate_per_holdings_table(fund):
    monthly_rows(fund)
    batch(fund, date(2026, 6, 30))
    statements = []
    def capture(_conn, _cursor, statement, *_):
        statements.append(statement.lower())
    engine = fund.get_bind()
    event.listen(engine, "before_cursor_execute", capture)
    try:
        payload(fund)
    finally:
        event.remove(engine, "before_cursor_execute", capture)
    for table in ("scheme_holdings_history", "scheme_holdings "):
        reads = [sql for sql in statements if table in sql]
        assert len(reads) == 1
        assert "sum(" in reads[0] and "group by" in reads[0]


def test_unknown_scheme_404(fund):
    from app.services.explore.aum_flows import aum_flows
    with pytest.raises(HTTPException) as error:
        aum_flows(fund, UID, now=NOW)
    assert error.value.status_code == 404
    assert error.value.detail == "Scheme not found."


def test_no_float_and_no_write(quarterly):
    from app.services.explore import aum_flows as module
    flushes = []
    def before_flush(db, *_):
        flushes.append((list(db.new), list(db.dirty), list(db.deleted)))
    event.listen(quarterly, "before_flush", before_flush)
    try:
        result = payload(quarterly)
        quarterly.flush()
        assert not flushes
        assert not quarterly.new and not quarterly.dirty and not quarterly.deleted
    finally:
        event.remove(quarterly, "before_flush", before_flush)
    def check(value):
        assert not isinstance(value, float)
        if isinstance(value, dict):
            for item in value.values():
                check(item)
        elif isinstance(value, list):
            for item in value:
                check(item)
    check(result)
    source = Path(module.__file__).read_text()
    assert "float" not in source
    assert not any(isinstance(n, ast.Constant) and isinstance(n.value, float) for n in ast.walk(ast.parse(source)))


def test_golden_payload(quarterly):
    assert payload(quarterly) == json.loads(GOLDEN.read_text())
