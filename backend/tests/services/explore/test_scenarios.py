import json
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest
from fastapi import HTTPException
from sqlalchemy import event

from app.models.reference import NavHistory, Scenario, ScenarioSchemeResult, Scheme
from app.services.explore import scenarios

NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
F = UUID(int=100)
GOLDEN = Path(__file__).resolve().parents[2] / "golden/explore/scenarios.json"


def fund(db, number=100, first=date(2015, 3, 2)):
    value = Scheme(id=UUID(int=number), name=f"Example Fund {number}",
                   amc_name="Example Mutual Fund", sebi_category="Flexi Cap")
    db.add(value)
    db.flush()
    if first:
        db.add(NavHistory(scheme_id=value.id, date=first, nav=Decimal("10")))
        db.flush()
    return value.id


def scenario(db, n, name, start, end=None, kind="CRASH", **kwargs):
    row = Scenario(id=UUID(int=n), name=name, description="Invented scenario",
                   start_date=start, end_date=end, scenario_type=kind, **kwargs)
    db.add(row)
    db.flush()
    return row


def stored(db, n, pct, proxied=False, basis=None, scheme=F, computed_at=NOW):
    row = ScenarioSchemeResult(scheme_id=scheme, scenario_id=UUID(int=n),
        pct_change=Decimal(pct) if pct is not None else None, is_proxied=proxied,
        proxy_basis=basis, computed_at=computed_at)
    db.add(row)
    db.flush()
    return row


@pytest.fixture
def samples(db_session):
    db = db_session
    fund(db)
    scenario(db, 1, "Example crash A", date(2020, 1, 20), date(2020, 3, 31), display_rank=1)
    scenario(db, 2, "Example crash B", date(2008, 1, 1), date(2008, 10, 31))
    scenario(db, 3, "Example rally C", date(2020, 3, 23), date(2021, 10, 31), "BULL_RUN")
    scenario(db, 4, "Example rate cycle D", date(2022, 5, 4), date(2023, 2, 8), "POLICY_RATE")
    scenario(db, 5, "Example hypothetical E", None, kind="HYPOTHETICAL")
    scenario(db, 6, "Example crash A phase 1", date(2020, 1, 20), date(2020, 2, 20), parent_scenario_id=UUID(int=1))
    scenario(db, 7, "Example gold rally G", date(2024, 1, 1), kind="BULL_RUN", is_ongoing=True)
    scenario(db, 8, "Example stored null H", date(2019, 6, 1), date(2019, 11, 30))
    for args in [(1, "-23.45"), (2, "5.00", True, "category_average:Flexi Cap"),
                 (3, "40.00", True, "asset_class_average:Equity"), (6, "-10.00"),
                 (7, "12.30"), (8, None, True, "no_comparable_data")]:
        stored(db, *args)


def result(db, scheme=F):
    return scenarios.scenarios_for_fund(db, scheme)


def rows(db):
    return {r.scenario_id.int: r for r in result(db).rows}


def test_rows_equal_stored_results(db_session, samples):
    data = rows(db_session)
    assert (data[1].status, data[1].pct, data[1].reason) == ("ok", "-23.45", None)
    assert (data[7].status, data[7].pct, data[7].end_date, data[7].is_ongoing) == ("ok", "12.30", None, True)
    assert result(db_session).computed_at == NOW


def test_scenario_before_launch_unavailable(db_session, samples):
    row = rows(db_session)[2]
    assert (row.status, row.reason, row.pct) == ("unavailable", "fund_not_existing", None)
    assert row.is_proxied and row.proxy_basis == "category_average:Flexi Cap"
    q = fund(db_session, 101, date(2006, 5, 2))
    scenario(db_session, 9, "Example 2003", date(2003, 1, 1))
    assert next(r for r in result(db_session, q).rows if r.scenario_id.int == 9).reason == "fund_not_existing"


@pytest.mark.parametrize("first", [date(2006, 4, 3), date(2006, 4, 30)])
def test_pre_2006_first_nav_is_no_data_not_not_existing(db_session, first):
    fund(db_session, first=first)
    scenario(db_session, 9, "Example 2003", date(2003, 1, 1))
    assert result(db_session).rows[0].reason == "no_data"


def test_proxied_row_is_estimated_and_carries_basis(db_session, samples):
    row = rows(db_session)[3]
    assert (row.status, row.pct, row.is_proxied, row.proxy_basis, row.reason) == (
        "estimated", "40.00", True, "asset_class_average:Equity", None)


def test_stored_null_is_no_data(db_session, samples):
    row = rows(db_session)[8]
    assert (row.status, row.reason, row.pct, row.proxy_basis) == ("unavailable", "no_data", None, "no_comparable_data")


def test_missing_row_is_no_data(db_session, samples):
    row = rows(db_session)[4]
    assert (row.status, row.reason, row.pct, row.is_proxied, row.proxy_basis) == ("unavailable", "no_data", None, False, None)


def test_hypothetical_and_phases_not_listed(db_session, samples):
    assert set(rows(db_session)) == {1, 2, 3, 4, 7, 8}


def test_order(db_session, samples):
    assert [r.scenario_id.int for r in result(db_session).rows] == [1, 7, 4, 3, 8, 2]


def test_order_name_and_id_tiebreak(db_session):
    fund(db_session)
    for n, name in [(3, "Z Example"), (2, "A Example"), (1, "B Example")]:
        scenario(db_session, n, name, date(2020, 1, 1))
    assert [r.scenario_id.int for r in result(db_session).rows] == [2, 1, 3]


def test_fund_without_any_data_still_lists_every_scenario(db_session, samples):
    no_data = fund(db_session, 101, None)
    value = result(db_session, no_data)
    assert len(value.rows) == 6 and value.computed_at is None
    assert all(r.status == "unavailable" and r.reason == "no_data" for r in value.rows)
    launched = fund(db_session, 102)
    assert next(r for r in result(db_session, launched).rows if r.scenario_id.int == 2).reason == "fund_not_existing"


def test_negative_zero_never_printed(db_session):
    fund(db_session)
    scenario(db_session, 1, "Example zero", date(2020, 1, 1))
    stored(db_session, 1, "-0.00")
    assert result(db_session).rows[0].pct == "0.00"


def test_unknown_scheme_404(db_session):
    with pytest.raises(HTTPException) as error:
        result(db_session)
    assert error.value.status_code == 404


def record_reads(db, call):
    statements = []
    def record(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)
    engine = db.get_bind()
    event.listen(engine, "before_cursor_execute", record)
    try:
        call()
    finally:
        event.remove(engine, "before_cursor_execute", record)
    return statements


def test_no_write(db_session, samples):
    statements = record_reads(db_session, lambda: result(db_session))
    assert statements and all(s.lstrip().upper().startswith("SELECT") for s in statements)
    assert not db_session.new and not db_session.dirty and not db_session.deleted


def test_read_count_is_fixed(db_session):
    fund(db_session)
    for n in range(1, 4):
        scenario(db_session, n, f"Example scenario {n}", date(2020, 1, n))
    db_session.expunge_all()
    small = record_reads(db_session, lambda: result(db_session))
    for n in range(4, 9):
        scenario(db_session, n, f"Example scenario {n}", date(2020, 1, n))
    db_session.expunge_all()
    large = record_reads(db_session, lambda: result(db_session))
    assert len(small) == len(large) == 4


def test_computed_at_is_newest(db_session, samples):
    later = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
    db_session.get(ScenarioSchemeResult, (UUID(int=8), F)).computed_at = later
    db_session.flush()
    assert result(db_session).computed_at == later


def test_golden_payload(db_session, samples):
    assert result(db_session).model_dump(mode="json") == json.loads(GOLDEN.read_text())
