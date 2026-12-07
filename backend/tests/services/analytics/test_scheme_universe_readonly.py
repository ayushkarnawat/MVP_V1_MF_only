from datetime import date
from decimal import Decimal
from unittest.mock import patch
from uuid import uuid4

import pytest

from app.models.enums import SchemePlanType
from app.models.reference import NavHistory, Scheme, SchemeTer
from app.services.analytics import scheme_universe
from app.services.explore.peer_rule import PoolRow


CATEGORY = "Equity Scheme - Mid Cap Fund"


def _scheme(**changes):
    values = dict(
        id=uuid4(), amfi_code="900001", name="Invented Mid Cap - Direct Growth",
        amc_name="Invented Mutual Fund", sebi_category=CATEGORY,
        plan_type=SchemePlanType.DIRECT, family_key="invented:mid cap",
        option_kind="growth",
    )
    return Scheme(**(values | changes))


@pytest.mark.parametrize("pending", [False, True])
def test_load_pool_does_not_write(db_session, pending):
    saved = _scheme()
    db_session.add(saved)
    db_session.commit()
    saved_id = saved.id
    if pending:
        saved.name = "Pending rename"
        db_session.add(_scheme(amfi_code="900002"))
    before_new, before_dirty = set(db_session.new), set(db_session.dirty)
    db_session.autoflush = True
    with patch.object(db_session, "commit") as commit, \
         patch.object(db_session, "flush", wraps=db_session.flush) as flush, \
         patch.object(scheme_universe.scheme_universe_client, "_get_rows") as network:
        rows = scheme_universe.load_pool(db_session, CATEGORY, "direct")
    assert [row.scheme_id for row in rows] == [saved_id]
    assert set(db_session.new) == before_new
    assert set(db_session.dirty) == before_dirty
    commit.assert_not_called()
    flush.assert_not_called()
    network.assert_not_called()


def test_pool_rows_have_prices_and_ter_keys(db_session):
    growth = _scheme()
    income = _scheme(amfi_code="900002", option_kind="idcw_payout")
    empty = _scheme(amfi_code=None, family_key=None, option_kind=None)
    regular = _scheme(amfi_code="900003", plan_type=SchemePlanType.REGULAR)
    other = _scheme(amfi_code="900004", sebi_category="Equity Schemes - Mid Cap Fund")
    db_session.add_all([growth, income, empty, regular, other])
    db_session.flush()
    db_session.add_all([
        NavHistory(scheme_id=growth.id, date=day, nav=Decimal("12.3456"))
        for day in (date(2026, 12, 4), date(2020, 1, 2), date(2024, 5, 6))
    ] + [
        NavHistory(scheme_id=income.id, date=date(2026, 11, 30), nav=Decimal("10")),
        SchemeTer(scheme_id=growth.id, reference_period=date(2026, 11, 1), ter_value=Decimal("0.45")),
    ])
    db_session.commit()

    rows = scheme_universe.load_pool(db_session, CATEGORY, "direct")
    assert all(isinstance(row, PoolRow) for row in rows)
    by_id = {row.scheme_id: row for row in rows}
    assert set(by_id) == {growth.id, income.id, empty.id}
    row = by_id[growth.id]
    assert row.amfi_code == growth.amfi_code
    assert row.fund_key == growth.family_key == by_id[income.id].fund_key
    assert row.plan_type == "direct"
    assert row.option_kind == "growth"
    assert row.nav_date == date(2026, 12, 4)
    assert row.history_days == (date(2026, 12, 4) - date(2020, 1, 2)).days
    assert not row.is_legacy_class
    assert db_session.get(SchemeTer, (row.scheme_id, date(2026, 11, 1))).ter_value == Decimal("0.45")
    assert by_id[income.id].history_days == 0
    assert by_id[income.id].option_kind == "idcw_payout"
    assert by_id[empty.id].nav_date is None
    assert by_id[empty.id].history_days == 0
    assert by_id[empty.id].fund_key == str(empty.id)
    assert by_id[empty.id].option_kind == "other"
    assert scheme_universe.load_pool(db_session, "Unknown category", "direct") == []
    assert [r.scheme_id for r in scheme_universe.load_pool(db_session, CATEGORY, "regular")] == [regular.id]


@pytest.mark.parametrize("label", ["INSTITUTIONAL", "Retail"])
def test_pool_marks_existing_legacy_classes(db_session, label):
    scheme = _scheme(name=f"Invented {label} Plan Growth")
    db_session.add(scheme)
    db_session.commit()
    assert scheme_universe.load_pool(db_session, CATEGORY, "direct")[0].is_legacy_class
