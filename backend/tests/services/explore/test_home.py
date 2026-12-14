import json
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest

from app.models.reference import NavHistory, Scheme

NOW = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)


@pytest.fixture
def market(db_session):
    rows = [
        ("Meadow Growth", "Meadow AMC", "Flexi Cap Fund", True),
        ("Meadow Bond", "Meadow AMC", "Corporate Bond Fund", True),
        ("Copper Growth", "Copper AMC", "Small Cap Fund", True),
        ("Copper Regular", "Copper AMC", "Small Cap Fund", True),
        ("Closed Growth", "Closed AMC", "Closed Category", False),
        ("Legacy Institutional", "Legacy AMC", "Legacy Category", True),
        ("Legacy Retail", "Legacy AMC", "Legacy Category", True),
        ("Copper Unclassified", "Copper AMC", "", True),
    ]
    for number, (name, house, category, active) in enumerate(rows, 1):
        db_session.add(Scheme(id=UUID(int=number), name=name, amc_name=house,
                              sebi_category=category, is_active=active))
    db_session.flush()
    db_session.add_all([
        NavHistory(scheme_id=UUID(int=number), date=date.fromisoformat(day), nav=Decimal("10"))
        for number, day in [(1, "2026-11-27"), (1, "2026-11-28"),
                            (3, "2026-11-29"), (5, "2026-11-30")]
    ])
    db_session.flush()
    return db_session


def golden():
    return json.loads((Path(__file__).parents[2] / "golden/explore/home.json").read_text())


def test_home_counts_and_latest_stored_price_match_golden(market):
    from app.services.explore.home import home
    assert home(market, now=NOW).model_dump(mode="json") == golden()


def test_home_no_prices(market):
    from app.services.explore.home import home
    market.query(NavHistory).delete()
    result = home(market, now=NOW)
    assert result.latest_price_date is None
    assert (result.fund_houses, result.categories) == (2, 3)


def test_home_empty_market(db_session):
    from app.services.explore.home import home
    result = home(db_session, now=NOW)
    assert (result.fund_houses, result.categories, result.latest_price_date) == (0, 0, None)


def test_home_no_float_or_write(market, monkeypatch):
    from app.services.explore.home import home

    def forbidden(*args, **kwargs):
        pytest.fail("Home must not write or commit")

    monkeypatch.setattr(market, "commit", forbidden)
    monkeypatch.setattr(market, "flush", forbidden)
    result = home(market, now=NOW).model_dump(mode="json")
    assert not any(isinstance(value, float) for value in result.values())
    assert not market.new and not market.dirty and not market.deleted
