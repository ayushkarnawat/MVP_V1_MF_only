import json
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest
from fastapi import HTTPException

from app.models.enums import SchemePlanType
from app.models.reference import NavHistory, Scheme, SchemeAaum, SchemeTer

SID = UUID("00000000-0000-0000-0000-000000000091")
UID = UUID("00000000-0000-0000-0000-000000000001")
NOW = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)


@pytest.fixture
def fund(db_session, monkeypatch):
    # These sparse synthetic prices predate the short-history rule (history_status.py, tested on its own);
    # a depth of 1 keeps every figure here computable.
    monkeypatch.setattr("app.services.explore.history_status.DEFAULT_MIN_DEPTH", 1)
    db_session.add(Scheme(id=SID, name="Meadow Growth", amc_name="Meadow AMC",
                          sebi_category="Flexi Cap Fund", plan_type=SchemePlanType.DIRECT))
    db_session.flush()
    db_session.add_all([
        NavHistory(scheme_id=SID, date=date.fromisoformat(day), nav=Decimal(value))
        for day, value in [("2023-11-30", "10"), ("2025-11-29", "1"),
                           ("2025-11-30", "12"), ("2026-06-30", "18"),
                           ("2026-11-30", "20"), ("2026-12-01", "999")]
    ])
    db_session.add_all([
        SchemeAaum(scheme_id=SID, reference_period=date(2026, 6, 30), aaum_value=Decimal("1000")),
        SchemeAaum(scheme_id=SID, reference_period=date(2026, 9, 30), aaum_value=Decimal("1200")),
        SchemeTer(scheme_id=SID, reference_period=date(2026, 10, 1), ter_value=Decimal("0.65")),
    ])
    db_session.flush()
    return db_session


def payload(db):
    from app.services.explore.overview import overview
    return overview(db, UID, SID, now=NOW).model_dump(mode="json")


def test_facts_for_not_held_fund(fund):
    assert payload(fund) == json.loads((Path(__file__).parents[2] / "golden/explore/overview.json").read_text())


def test_report_card_unavailable_reason(fund):
    # With a published expense ratio the card now shows its cost row (round 2); the "unavailable" path needs none.
    fund.query(SchemeTer).delete()
    fund.flush()
    result = payload(fund)
    assert result["report_card"] == result["what_changed"] == result["numbers_with_context"] == {
        "status": "unavailable", "reason": "not_computed_yet",
    }


def test_52_week_range_from_prices(fund):
    facts = payload(fund)["facts"]
    assert (facts["low_52_week"], facts["high_52_week"]) == ("12.0000", "20.0000")


def test_too_new_fund_has_no_3y_return(fund):
    fund.query(NavHistory).filter(NavHistory.date < date(2025, 1, 1)).delete()
    assert payload(fund)["facts"]["return_3y_pct"] is None


def test_3y_return_matches_fund_page_day_count(fund):
    from app.services.fund_page.returns import _return_pct
    expected = _return_pct((date(2023, 11, 30), Decimal("10")),
                           (date(2026, 11, 30), Decimal("20")), annualised=True)
    assert payload(fund)["facts"]["return_3y_pct"] == expected


def test_missing_facts_are_null(fund):
    fund.query(NavHistory).delete()
    fund.query(SchemeAaum).delete()
    fund.query(SchemeTer).delete()
    assert all(value is None for value in payload(fund)["facts"].values())


def test_unknown_scheme_is_404(db_session):
    from app.services.explore.overview import overview
    with pytest.raises(HTTPException) as error:
        overview(db_session, UID, SID, now=NOW)
    assert error.value.status_code == 404
