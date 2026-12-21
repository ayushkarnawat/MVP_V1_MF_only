from datetime import date
from decimal import Decimal

import pytest

from app.models.enums import AssetType, SchemePlanType
from app.models.reference import SchemeHolding
from app.services.fund_page.composition import build_composition
from tests.services.fund_page.factories import add_disclosure_batch, add_scheme, make_session


@pytest.fixture
def db():
    session = make_session()
    yield session
    session.close()


def _fund(db):
    return add_scheme(db, "debt-state", "Debt Scheme - Liquid Fund", SchemePlanType.DIRECT, "DEBT")


def test_holdings_state_not_loaded_when_no_footer(db):
    result = build_composition(db, _fund(db), date(2026, 12, 16))
    assert result.holdings_state == "not_loaded"


@pytest.mark.parametrize("bucket", [None, "unrated"])
def test_holdings_state_no_ratings_when_file_has_none(db, bucket):
    fund = _fund(db)
    batch = add_disclosure_batch(db, fund, date(2026, 11, 30), [
        ("Example Bond", None, Decimal("100"), AssetType.DEBT, None),
    ])
    db.query(SchemeHolding).filter_by(batch_id=batch.id).one().rating_bucket = bucket
    db.flush()
    assert build_composition(db, fund, date(2026, 12, 16)).holdings_state == "no_ratings"


def test_holdings_state_ok(db):
    fund = _fund(db)
    batch = add_disclosure_batch(db, fund, date(2026, 11, 30), [
        ("Example Bond", None, Decimal("100"), AssetType.DEBT, None),
    ])
    row = db.query(SchemeHolding).filter_by(batch_id=batch.id).one()
    row.rating_raw = "AAA"
    row.rating_bucket = "aaa_a1plus"
    db.flush()
    assert build_composition(db, fund, date(2026, 12, 16)).holdings_state == "ok"
