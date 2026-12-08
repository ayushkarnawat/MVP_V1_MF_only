import uuid
from datetime import date
from decimal import Decimal

import pytest

from app.models.enums import AssetType, DisclosureBatchStatus
from app.models.reference import DisclosureBatch, Scheme, SchemeHolding, SchemeHoldingHistory
from app.services.analytics.holdings_history import (
    HoldingRow, MonthRef, history_from, holdings_for_month, months_available,
)


@pytest.fixture
def scheme(db_session):
    row = Scheme(name="Example fund", amc_name="Example AMC", sebi_category="Debt")
    db_session.add(row)
    db_session.flush()
    return row


def add_main(db, scheme_id, day, name="Main bond", status=DisclosureBatchStatus.WRITTEN):
    batch = DisclosureBatch(scheme_id=scheme_id, as_of_date=day, amc_name="Example AMC", status=status)
    db.add(batch)
    db.flush()
    db.add(SchemeHolding(
        batch_id=batch.id, instrument_name=name, isin="TEST00000001", sector_raw="Finance",
        asset_type=AssetType.CASH_EQUIVALENT, pct_to_nav=Decimal("1.234"),
        quantity=Decimal("12.3456"), market_value=Decimal("123.45"),
    ))
    db.flush()


def add_history(db, scheme_id, month, name="Archived bond"):
    db.add(SchemeHoldingHistory(
        scheme_id=scheme_id, month=month, isin=None, name=name, sector=None,
        weight_pct=Decimal("2.345"), shares=None, market_value=Decimal("234.56"),
    ))
    db.flush()


def test_recent_month_reads_main(db_session, scheme):
    add_main(db_session, scheme.id, date(2026, 9, 30))
    add_history(db_session, scheme.id, date(2026, 9, 1))
    assert holdings_for_month(db_session, scheme.id, date(2026, 9, 1)) == [HoldingRow(
        isin="TEST00000001", name="Main bond", sector="Finance", weight_pct=Decimal("1.234"),
        shares=Decimal("12.3456"), market_value=Decimal("123.45"),
    )]


def test_old_month_reads_history(db_session, scheme):
    add_history(db_session, scheme.id, date(2024, 3, 1))
    assert holdings_for_month(db_session, scheme.id, date(2024, 3, 31)) == [HoldingRow(
        isin=None, name="Archived bond", sector=None, weight_pct=Decimal("2.345"),
        shares=None, market_value=Decimal("234.56"),
    )]


def test_missing_month_returns_none(db_session, scheme):
    add_main(db_session, scheme.id, date(2026, 9, 30), status=DisclosureBatchStatus.FAILED)
    assert holdings_for_month(db_session, scheme.id, date(2026, 9, 1)) is None
    add_history(db_session, scheme.id, date(2024, 3, 1))
    assert holdings_for_month(db_session, uuid.uuid4(), date(2024, 3, 1)) is None
    assert months_available(db_session, uuid.uuid4()) == []
    assert history_from(db_session, uuid.uuid4()) is None


def test_months_available_merges_sources_without_duplicates(db_session, scheme):
    add_main(db_session, scheme.id, date(2026, 9, 15), name="Earlier main bond")
    add_main(db_session, scheme.id, date(2026, 9, 30))
    add_history(db_session, scheme.id, date(2026, 9, 1))
    add_history(db_session, scheme.id, date(2026, 2, 1))
    add_main(db_session, scheme.id, date(2026, 8, 31))
    assert months_available(db_session, scheme.id) == [
        MonthRef(month=date(2026, 9, 1), source="main"),
        MonthRef(month=date(2026, 8, 1), source="main"),
        MonthRef(month=date(2026, 2, 1), source="history"),
    ]
    assert [row.name for row in holdings_for_month(db_session, scheme.id, date(2026, 9, 1))] == ["Main bond"]


def test_history_from_returns_earliest(db_session, scheme):
    assert history_from(db_session, scheme.id) is None
    add_main(db_session, scheme.id, date(2026, 9, 30))
    assert history_from(db_session, scheme.id) == date(2026, 9, 1)
    add_history(db_session, scheme.id, date(2024, 3, 1))
    assert history_from(db_session, scheme.id) == date(2024, 3, 1)


def test_no_float_in_rows(db_session, scheme):
    add_main(db_session, scheme.id, date(2026, 9, 30))
    add_history(db_session, scheme.id, date(2024, 3, 1))
    for month in (date(2026, 9, 1), date(2024, 3, 1)):
        for row in holdings_for_month(db_session, scheme.id, month):
            for value in (row.weight_pct, row.shares, row.market_value):
                assert value is None or isinstance(value, Decimal)
